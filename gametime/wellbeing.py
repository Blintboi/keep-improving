"""Local daily budgets over foreground intervals and opt-in background audio.

One row describes one foreground interval (game, executable and optional host).
Matching a browser and its website therefore never charges a group twice.
Parallel audio records retain the foreground atom to conserve shared seconds.
History uses the statistics day; each budget can use its own day boundary.
"""
from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta
import math
import json
import ntpath
import os
import re

from .focus import app_key, domain, BROWSERS, SHELLS, BROWSER_IDLE
from .activity_identity import app_identity,is_idle_app
from .website_identity import budget_site_matches
from .tracker import day_slices
from .quota import current_day,period_day
from . import budget_access

CATEGORIES=('games','apps','sites')


def target(kind,value):
    if not isinstance(value,str) or not value or '\0' in value:
        raise ValueError('Choose a valid budget member.')
    if kind=='category':
        if value not in CATEGORIES: raise ValueError('Choose a valid budget member.')
    elif kind=='game':
        if len(value)>2048: raise ValueError('Choose a valid budget member.')
    elif kind=='android':
        if len(value)>255 or not re.fullmatch(r'[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+',value):
            raise ValueError('Choose a valid budget member.')
    elif kind=='app':
        from .activity_identity import valid_app_path
        value=app_key(value)
        if not valid_app_path(value):
            raise ValueError('Choose an application executable (.exe).')
    elif kind=='site': value=domain(value)
    else: raise ValueError('Choose a valid budget member.')
    return {'kind':kind,'value':value}


def with_rule(rules,rule):
    """Update an existing row in place in the list order. Append only new budgets."""
    result=list(rules)
    for index,previous in enumerate(result):
        if previous['id']==rule['id']:
            result[index]=rule
            break
    else:result.append(rule)
    return result


def validate_rules(rules):
    if not isinstance(rules,list) or len(rules)>100: raise ValueError('Use at most 100 budgets.')
    ids=set()
    for rule in rules:
        if not isinstance(rule,dict) or set(rule)!={'id','name','members','seconds','enabled','enforce','overlay'}:
            raise ValueError('Invalid budget.')
        if not isinstance(rule['id'],str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',rule['id']) or rule['id'] in ids:
            raise ValueError('Invalid budget.')
        ids.add(rule['id'])
        if not isinstance(rule['name'],str) or not rule['name'].strip() or len(rule['name'])>80 or '\0' in rule['name']:
            raise ValueError('Give the budget a name (up to 80 characters).')
        value=rule['seconds']
        if type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=86400:
            raise ValueError('Choose a daily limit between 0 and 1440 minutes.')
        if any(type(rule[key]) is not bool for key in ('enabled','enforce','overlay')): raise ValueError('Invalid budget.')
        if not isinstance(rule['members'],list) or not 1<=len(rule['members'])<=200:
            raise ValueError('Choose between 1 and 200 members for a shared budget.')
        seen=set()
        for member in rule['members']:
            if not isinstance(member,dict) or set(member)!={'kind','value'}: raise ValueError('Choose a valid budget member.')
            normalized=target(member['kind'],member['value'])
            pair=(normalized['kind'],normalized['value'])
            if normalized!=member or pair in seen: raise ValueError('Choose distinct, valid budget members.')
            seen.add(pair)
    return rules


def applies(members,atom,*,budget='',boundaries=()):
    if atom is None: return False
    if isinstance(atom,dict):
        return not applies(members,atom.get('foreground'),budget=budget,boundaries=boundaries) and any(applies(members,item,budget=budget,boundaries=boundaries) for item in atom.get('media',()))
    game,app,site=atom
    if '\0' in site:
        site,*excluded=site.split('\0')
        if budget and budget in excluded: return False
    for member in members:
        kind,value=member['kind'],member['value']
        if kind=='game' and game==value: return True
        if kind=='app' and app and app_identity(app)==app_identity(value): return True
        if kind=='site' and site and budget_site_matches(site,value,boundaries): return True
        if kind=='category' and ((value=='games' and game) or (value=='apps' and app and not game) or (value=='sites' and site)):
            return True
    return False


def tagged_atom(atom, redirect, exemptions):
    if not atom:return atom
    excluded=dict.fromkeys(k for k in (redirect,*exemptions) if isinstance(k,str) and k and '\0' not in k)
    return (atom[0],atom[1],'\0'.join((atom[2],*excluded))) if excluded else atom


def remap_rules(rules,aliases):
    from copy import deepcopy
    rules=deepcopy(rules)
    for rule in rules:
        members=[]
        for member in rule['members']:
            if member['kind']=='game': member['value']=aliases.get(member['value'],member['value'])
            if member not in members: members.append(member)
        rule['members']=members
    return rules


def counter_settings(settings,rule):
    from dataclasses import replace
    return replace(settings,overlay_enabled=rule['overlay'],**settings.counter_overlays.get(rule['id'],{}))


@dataclass(frozen=True)
class BudgetState:
    rule: dict
    used: float
    usage_limit: bool = True
    clock_remaining: float = math.inf

    @property
    def remaining(self): return min(max(0,self.rule['seconds']-self.used) if self.usage_limit else math.inf,self.clock_remaining)
    @property
    def warning(self): return self.remaining<=(min(600,self.rule['seconds']/5) if self.usage_limit else 600)


class Wellbeing:
    def __init__(self,store,catalog,focus):
        self.store,self.catalog,self.focus=store,catalog,focus
        from .continuity_ledger import Coverage
        self.coverage=Coverage(store.db,'wellbeing')
        store.db.execute('''CREATE TABLE IF NOT EXISTS wellbeing_usage (
            day TEXT NOT NULL, game_id TEXT NOT NULL, app TEXT NOT NULL, site TEXT NOT NULL,
            seconds REAL NOT NULL, PRIMARY KEY(day,game_id,app,site))''')
        from .media_history import initialize
        initialize(store.db)
        self.media_atoms={};self.media_pending=defaultdict(float)
        self.previous=None; self.current=None; self.pending=defaultdict(float)
        self.current_redirect=''
        self.day=None; self.atoms={}; self.totals={}; self.source=None; self.rules=[]
        self.last_flush=None; self.revision=0
        from .budget_periods import BudgetPeriods
        self.periods=BudgetPeriods(store); self.custom_markers={}
        for key in tuple(self.periods.clocks):
            if not key.startswith('quota:') and key not in catalog.settings.budget_reset_overrides:
                self.periods.forget_clock(key)
        row=store.db.execute("SELECT value FROM settings WHERE key='wellbeing_day_start'").fetchone()
        self.day_start_minute=json.loads(row[0]) if row else 0

    def change_clock(self,wall,minute):
        self.flush()
        old_day=period_day(wall,(self.day_start_minute,)*7).isoformat()
        new_day=period_day(wall,(minute,)*7).isoformat()
        rows=list(self.store.db.execute('SELECT game_id,app,site,seconds FROM wellbeing_usage WHERE day=?',(old_day,)))
        from .media_history import budget_items
        media=budget_items(self.store.db,old_day)
        overrides=self.catalog.settings.budget_reset_overrides
        keys=[key for key in self.store.alert_keys(old_day) if key.startswith('wellbeing:') and key.split(':',2)[1] not in overrides]
        with self.store.db:
            self.store.db.execute('DELETE FROM wellbeing_usage')
            self.store.db.execute('DELETE FROM media_budget_usage')
            self.store.db.executemany('INSERT INTO media_budget_usage VALUES (?,?,?)',[(new_day,key,seconds) for key,seconds in media.items()])
            self.store.db.executemany('INSERT INTO wellbeing_usage VALUES (?,?,?,?,?)',[(new_day,*row) for row in rows])
            self.store.db.execute("INSERT OR REPLACE INTO settings VALUES ('wellbeing_day_start',?)",(json.dumps(minute),))
        if keys: self.store.mark_alert(new_day,keys)
        self.day_start_minute=minute; self.day=None; self.source=None; self.previous=None; self.current=None

    def configure(self,wall):
        if self.day_start_minute!=self.catalog.settings.budget_reset_minute:
            self.change_clock(wall,self.catalog.settings.budget_reset_minute)
        source=self.catalog.settings.wellbeing_rules
        day=current_day(self.catalog.settings,wall).isoformat()
        if self.day!=day:
            self.flush(); self.day=day
            self.atoms={(game,app,site):seconds for game,app,site,seconds in self.store.db.execute(
                'SELECT game_id,app,site,seconds FROM wellbeing_usage WHERE day=?',(day,)) if not is_idle_app(app)}
            with self.store.db:
                self.store.db.execute('DELETE FROM wellbeing_usage WHERE day<?',((current_day(self.catalog.settings,wall)-timedelta(days=8)).isoformat(),))
            from .media_history import budget_items
            self.media_atoms=budget_items(self.store.db,day)
            with self.store.db:self.store.db.execute('DELETE FROM media_budget_usage WHERE day<?',((current_day(self.catalog.settings,wall)-timedelta(days=8)).isoformat(),))
            self.source=None
        if source is not self.source:
            self.source=source; self.rules=[rule for rule in source if rule['enabled']]
            self.totals={rule['id']:self.local_total(rule) for rule in source}
            self.custom_markers.clear()
            self.revision+=1
        overrides=self.catalog.settings.budget_reset_overrides
        for rule in source:
            key=rule['id']
            if key not in overrides:
                if key in self.custom_markers:
                    self.totals[key]=self.local_total(rule)
                    self.custom_markers.pop(key,None)
                continue
            minute=overrides[key]; day=self.periods.day(wall,minute); marker=(minute,day)
            if self.custom_markers.get(key)!=marker:
                def seed(): return self.ledger_items()
                values=self.periods.totals(key,minute,wall,seed,marker_key=key,
                                           previous_day=current_day(self.catalog.settings,wall).isoformat())
                self.totals[key]=sum(seconds for item,seconds in values.items() if applies(rule['members'],json.loads(item),budget=key,boundaries=self.catalog.settings.budget_site_boundaries))
                self.custom_markers[key]=marker
                self.revision+=1

    def ledger_items(self):
        return {**{json.dumps(atom,ensure_ascii=False):seconds for atom,seconds in self.atoms.items()},**self.media_atoms}

    def local_total(self,rule):
        return sum(seconds for item,seconds in self.ledger_items().items() if applies(rule['members'],json.loads(item),budget=rule['id'],boundaries=self.catalog.settings.budget_site_boundaries))

    def credit_media(self,start,end,seconds,foreground,media):
        self.configure(start)
        atom=dict(foreground=foreground,media=media);item=json.dumps(atom,ensure_ascii=False)
        overrides=self.catalog.settings.budget_reset_overrides
        for rule in self.source:
            key=rule['id']
            if key not in overrides:continue
            minute=overrides[key];marker=self.custom_markers[key]
            self.periods.credit(key,minute,item,start,end,seconds,self.ledger_items)
            if applies(rule['members'],atom,budget=key,boundaries=self.catalog.settings.budget_site_boundaries):
                for day,amount in day_slices(start,end,seconds,minute):
                    if day==marker[1]:self.totals[key]+=amount
        for day,amount in day_slices(start,end,seconds,self.day_start_minute):
            self.configure(start if day==current_day(self.catalog.settings,start).isoformat() else end)
            self.media_atoms[item]=self.media_atoms.get(item,0)+amount;self.media_pending[day,item]+=amount
            for rule in self.rules:
                if rule['id'] not in overrides and applies(rule['members'],atom,budget=rule['id'],boundaries=self.catalog.settings.budget_site_boundaries):self.totals[rule['id']]+=amount
            self.revision+=1
        self.configure(end)

    def atom(self,sample,website=''):
        if not sample.interactive or not sample.path or not sample.identity or sample.identity.startswith(str(os.getpid())+':'): return None
        app=app_key(sample.path); filename=ntpath.basename(app)
        if filename in SHELLS or filename in BROWSERS and website==BROWSER_IDLE or self.focus.settings.app_excluded(app): return None
        game=self.catalog.resolve(app)
        # Browser/helper filtering belongs to games, not to general applications.
        from .model import helper
        if not game and (app in self.catalog.rules or not helper(app)) and self.catalog.explicitly_ignored(app): return None
        if not game and not self.focus.settings.tracking: return None
        return (game.id if game else '',app,website if filename in BROWSERS and self.focus.settings.tracking else '')

    def tick(self,sample,website='',redirect_budget=''):
        from .idle_tracking import allows_interval,timeout
        if self.day_start_minute!=self.catalog.settings.budget_reset_minute: self.configure(sample.wall)
        atom=self.atom(sample,website); previous=self.previous
        tagged=tagged_atom(atom,redirect_budget,sample.exempt_budgets)
        self.previous=(sample,tagged); self.current=(sample,atom); self.current_redirect=redirect_budget
        if previous:
            prev,old=previous; delta=sample.awake-prev.awake; wall=sample.wall.timestamp()-prev.wall.timestamp()
            if 0<delta<=3 and wall>0 and abs(wall-delta)<=1.5: self.coverage.record(prev.wall.timestamp(),sample.wall.timestamp())
            if old and self.atom(prev,old[2].split('\0',1)[0]) and sample.interactive and 0<delta<=3 and wall>0 and abs(wall-delta)<=1.5 and allows_interval(prev,sample,timeout(self.catalog.settings)):
                self.configure(prev.wall)
                overrides=self.catalog.settings.budget_reset_overrides
                item=json.dumps(old,ensure_ascii=False)
                for rule in self.source:
                    key=rule['id']
                    if key not in overrides: continue
                    minute=overrides[key]; marker=self.custom_markers[key]
                    seed=lambda: self.ledger_items()
                    self.periods.credit(key,minute,item,prev.wall,sample.wall,delta,seed)
                    if applies(rule['members'],old,budget=key,boundaries=self.catalog.settings.budget_site_boundaries):
                        for day,seconds in day_slices(prev.wall,sample.wall,delta,minute):
                            if day==marker[1]: self.totals[key]+=seconds
                for day,seconds in day_slices(prev.wall,sample.wall,delta,self.day_start_minute):
                    instant=prev.wall if day==current_day(self.catalog.settings,prev.wall).isoformat() else sample.wall
                    self.configure(instant)
                    self.atoms[old]=self.atoms.get(old,0)+seconds
                    self.pending[(day,*old)]+=seconds
                    for rule in self.rules:
                        if rule['id'] not in overrides and applies(rule['members'],old,budget=rule['id'],boundaries=self.catalog.settings.budget_site_boundaries): self.totals[rule['id']]+=seconds
                    self.revision+=1
        self.configure(sample.wall)
        if self.last_flush is None: self.last_flush=sample.awake
        if sample.awake-self.last_flush>=10: self.flush(); self.last_flush=sample.awake

    def states(self,wall,atom=None,exclude=''):
        self.configure(wall)
        from .device_sharing import remote_seconds
        return [BudgetState(rule,self.totals.get(rule['id'],0)+remote_seconds(self.store,self.catalog.settings,rule['id'],wall),budget_access.usage_enabled(self.catalog.settings,rule['id']),
                            budget_access.clock_remaining(self.catalog.settings,rule['id'],wall)) for rule in self.rules
                if rule['id']!=exclude and budget_access.active(self.catalog.settings,rule['id'],wall) and (atom is None or applies(rule['members'],atom,boundaries=self.catalog.settings.budget_site_boundaries))]

    def active(self):
        if not self.current or not self.current[1]: return []
        sample,atom=self.current
        return [state for state in self.states(sample.wall,atom,exclude=self.current_redirect)
                if state.rule['id'] not in sample.exempt_budgets]

    def remap(self,aliases):
        # The caller flushes before Store migrates the ledger atomically.
        if not aliases: return
        for name in ('previous','current'):
            value=getattr(self,name)
            if value and value[1]:
                sample,(game,app,site)=value
                setattr(self,name,(sample,(aliases.get(game,game),app,site)))
        self.day=None; self.source=None
        self.periods.cache.clear(); self.custom_markers.clear()
        self.periods.clocks=dict(self.store.db.execute('SELECT budget,minute FROM independent_budget_clock'))

    def policy(self,base,wall,delegated=()):
        from .restriction_policy import legacy_active
        policy=dict(base); blocked=list(base['block']) if base['active'] else []; all_sites=bool(base['active'] and base.get('mode')=='allowlist')
        for state in self.states(wall):
            if state.rule['id'] in delegated: continue
            if not legacy_active(self.catalog.settings.restriction_plans,state.rule['id']): continue
            if not state.usage_limit or state.used<state.rule['seconds'] or not state.rule['enforce']: continue
            from .session_choices import purpose_limit
            if purpose_limit(self.catalog.settings.restriction_plans,state.rule['id'],state.rule['seconds'],'site'): continue
            for member in state.rule['members']:
                if member['kind']=='site': blocked.append(member['value'])
                if member=={'kind':'category','value':'sites'}: all_sites=True
        if self.catalog.settings.budget_site_boundaries:
            policy['site_boundaries']=sorted(self.catalog.settings.budget_site_boundaries)
        if 'wide_block' in base or self.catalog.settings.budget_site_boundaries:
            policy['wide_block']=list(base.get('wide_block',base['block'])) if base['active'] else []
        if blocked or all_sites:
            policy.update(active=True,block=list(dict.fromkeys(blocked)),mode='allowlist' if all_sites else 'blocklist',
                          allow=[],remaining=max(base['remaining'],30))
        return policy

    def flush(self):
        if not self.pending and not self.media_pending and not self.periods.pending and not self.coverage.pending: return
        with self.store.db:
            self.periods.write_pending()
            self.store.db.executemany('INSERT INTO media_budget_usage VALUES (?,?,?) ON CONFLICT(day,item) DO UPDATE SET seconds=seconds+excluded.seconds',[(*key,value) for key,value in self.media_pending.items()])
            self.store.db.executemany('''INSERT INTO wellbeing_usage VALUES (?,?,?,?,?)
                ON CONFLICT(day,game_id,app,site) DO UPDATE SET seconds=seconds+excluded.seconds''',
                [(*key,value) for key,value in self.pending.items()])
            self.coverage.write()
        self.pending.clear();self.media_pending.clear()
        self.periods.pending.clear()
        self.coverage.clear()
