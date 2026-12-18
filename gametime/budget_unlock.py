"""Daily prerequisites. Count completed work intervals and the union of foreground sessions."""
from datetime import timedelta
import ntpath
import re
from .quota import budget_day, budget_minute, reset_at
from .wellbeing import applies, target

MAX_CONDITIONS = 8


def validate_rule(rule):
    def require(ok):
        if not ok:
            raise ValueError('Invalid unlock condition.')
    from .unlock_cycle import valid
    require(isinstance(rule,dict) and set(rule)-{'repeat','consumption'}=={'mode','conditions'} and rule['mode'] in ('all','any'))
    require('repeat' not in rule or valid(rule['repeat']))
    if 'consumption' in rule:
        require(rule.get('repeat','').startswith('choice:') and rule['consumption'] in ('activity','shared'))
    items=rule['conditions']
    require(isinstance(items,list) and 1<=len(items)<=MAX_CONDITIONS)
    seen=set()
    for c in items:
        require(isinstance(c,dict) and set(c)=={'id','kind','amount','members'})
        require(isinstance(c['id'],str) and re.fullmatch('[a-f0-9]{32}',c['id']) and c['id'] not in seen)
        seen.add(c['id'])
        require(c['kind'] in ('rounds','time') and type(c['amount']) is int
                and 1<=c['amount']<=(100 if c['kind']=='rounds' else 1440))
        members=c['members']
        require(isinstance(members,list) and (not members if c['kind']=='rounds' else 1<=len(members)<=200))
        unique=set()
        for m in members:
            require(isinstance(m,dict) and set(m)=={'kind','value'} and target(m['kind'],m['value'])==m)
            unique.add((m['kind'],m['value']))
        require(len(unique)==len(members))


def remap(rules,aliases):
    from .wellbeing import remap_rules
    for rule in rules.values():
        rule['conditions']=remap_rules(rule['conditions'],aliases)


def needed(c):
    return c['amount'] * (60 if c['kind']=='time' else 1)


def fulfilled(rule,values):
    return (all if rule['mode']=='all' else any)(
        values.get(c['id'],0)>=needed(c) for c in rule['conditions'])


def member_label(app,member):
    kind,value=member['kind'],member['value']
    if kind=='game':
        game=getattr(getattr(app,'catalog',None),'games',{}).get(value)
        return game.name if game else app.store.game_title(value) or app.t('Removed game')
    if kind=='category':
        return app.t({'apps':'All applications','games':'All games','sites':'All websites'}[value])
    return ntpath.basename(value) if kind=='app' else value


def summary(rule,plan,t,*,compact=False):
    """Describe the configured target even when it is already unlocked."""
    from .unlock_cycle import target,separate
    repeat=rule.get('repeat','')
    detail=t('Once per budget day')
    if repeat=='break':
        detail=t('After each break')
    elif repeat:
        detail=t('Before each selection')
        for step in (plan or {}).get('steps',()):
            identity=target(rule,step['id'])
            for option in step.get('session_choice',{}).get('options',()):
                if identity and option['id']==identity:
                    detail=option['label'] if compact else str(t('Before each selection'))+' · '+option['label']
                    if not compact:
                        detail+=' · '+str(t('Once per member' if separate(rule,step['session_choice']) else 'Once for the whole budget'))
    items=rule['conditions']
    if len(items)!=1:
        amount=t('All conditions' if rule['mode']=='all' else 'Any condition')
    else:
        c=items[0]
        unit='{count} Pomodoro' if c['amount']==1 else '{count} Pomodoros'
        amount=t(unit if c['kind']=='rounds' else '{count} min',count=c['amount'])
    return str(amount)+' · '+str(detail)


def caption(c,hu,name=None):
    if c['kind']=='rounds':
        return 'Pomodoro'
    if name is None:
        categories={'apps':'Alkalmazások','games':'Játékok','sites':'Weboldalak'} if hu else {}
        def name(m):
            return categories.get(m['value'],ntpath.basename(m['value'])) if m['kind']=='category' else ntpath.basename(m['value'])
    return ', '.join(str(name(m)) for m in c['members'][:2])+(' +'+str(len(c['members'])-2) if len(c['members'])>2 else '')


def message(rule,values,hu,name=None):
    if fulfilled(rule,values):return ''
    pending=[]
    for c in rule['conditions']:
        value=values.get(c['id'],0)
        if value>=needed(c):continue
        unit=('perc' if hu else 'min') if c['kind']=='time' else ('kör' if hu else 'round' if c['amount']==1 else 'rounds')
        done=int(value//60 if c['kind']=='time' else value)
        pending.append(f"{caption(c,hu,name)} · {done}/{c['amount']} {unit}")
    return ((' vagy ' if hu else ' or ') if rule['mode']=='any' else ' + ').join(pending)


def matching_intervals(rows,members,start,end,boundaries,resolve):
    intervals=[]
    for kind,key,left,right,*_ in rows:
        if right<=start or left>=end or kind not in ('game','app','site'):continue
        atom=(key if kind=='game' else resolve(key) if kind=='app' else '',key if kind=='app' else '',key if kind=='site' else '')
        if applies(members,atom,boundaries=boundaries):
            intervals.append((max(start,left),min(end,right)))
    return intervals


def union_seconds(intervals,start):
    cursor=start;total=0.
    for left,right in sorted(intervals):
        total+=max(0,right-max(cursor,left))
        cursor=max(cursor,right)
    return total


def local(store,settings,key,rule,wall,pending=(),catalog=None,*,stamp=0):
    day=budget_day(settings,key,wall);minute=budget_minute(settings,key)
    start=reset_at(day,minute,wall).timestamp()
    end=reset_at(day+timedelta(days=1),minute,wall).timestamp()
    if stamp:start=max(start,stamp/1000)
    db=store.db
    rounds=0;values={}
    if any(c['kind']=='rounds' for c in rule['conditions']):
        rounds=db.execute('SELECT count(*) FROM focus_finished WHERE at>=? AND at<?',(start+(.001 if stamp else 0),end)).fetchone()[0]
        if not stamp and minute==settings.budget_reset_minute:
            # Earlier clients only kept daily totals. Never apply a whole
            # statistics day to a budget with a different renewal boundary.
            old=db.execute('SELECT rounds FROM focus_completions WHERE day=?',(str(day),)).fetchone()
            if old:rounds=max(rounds,old[0])
    if any(c['kind']=='time' for c in rule['conditions']):
        revision=db.execute("SELECT value FROM settings WHERE key='session_revision'").fetchone()
        marker=(start,end,revision[0] if revision else None)
        cache=getattr(store,'_unlock_sessions',{})
        if marker not in cache:
            if len(cache)>=8:cache.clear()
            cache[marker]=list(db.execute('SELECT kind,key,start,finish FROM activity_sessions WHERE finish>? AND start<?',(start,end)))
            store._unlock_sessions=cache
        boundaries=settings.budget_site_boundaries
        resolved={}
        def resolve(path):
            nonlocal catalog
            if path not in resolved:
                if catalog is None:
                    from .model import Catalog
                    catalog=Catalog(settings,store.games(True),store.overrides(),store.rules())
                game=catalog.resolve(path)
                resolved[path]=game.id if game else ''
            return resolved[path]
    for c in rule['conditions']:
        if c['kind']=='rounds':
            values[c['id']]=rounds
            continue
        def match(rows):
            return matching_intervals(rows,c['members'],start,end,boundaries,resolve)
        # Re-evaluate long histories only on flush, import or a rule edit.
        matches=getattr(store,'_unlock_matches',{})
        signature=(marker,id(settings),c['id'],tuple((m['kind'],m['value']) for m in c['members']))
        if signature not in matches:
            if len(matches)>=256:matches.clear()
            matches[signature]=match(cache[marker])
            store._unlock_matches=matches
        values[c['id']]=union_seconds(matches[signature]+match(pending),start)
    return values


def progress(app,key,rule,wall,*,activity=None):
    from . import device_scopes as scopes
    s=app.settings;store=app.store
    pending=[row for owner in (app.focus,app.tracker) for row in getattr(getattr(owner,'sessions',None),'pending',())]
    from .unlock_cycle import start
    stamp=start(store,s,key,rule,wall)
    if activity and stamp and rule.get('repeat','').startswith('choice:'):
        from .unlock_cycle import member_cycles
        from .shared_choices import peer_subjects
        _,cycles=member_cycles(store,s,key,rule,wall)
        stamp=max(cycles.get(subject,0) for subject in peer_subjects(s,key,activity))
    values=local(store,s,key,rule,wall,pending,getattr(app,"catalog",None),stamp=stamp)
    scope=s.budget_devices.get(key)
    if scope and scope.get('accounting','shared')=='shared' and s.statistics_sync_enabled and s.statistics_sync_group:
        conn=scopes.connection(s.statistics_sync_group)
        from .device_sharing import schema
        schema(store)
        args=(conn,key,str(budget_day(s,key,wall)),budget_minute(s,key))
        if rule.get('repeat'):
            peers=dict(store.db.execute("""SELECT p.device,p.stamp FROM unlock_peer p
                JOIN device_rule_alias a ON p.connection=a.connection AND p.id=a.id
                WHERE a.connection=? AND a.kind='budget' AND a.native=? AND p.day=? AND p.minute=? AND p.reason=?""",
                (*args,rule['repeat'])))
        for device,cid,value in store.db.execute("""SELECT p.device,p.condition,p.amount FROM unlock_progress p
                JOIN device_rule_alias a ON p.connection=a.connection AND p.id=a.id
                WHERE a.connection=? AND a.kind='budget' AND a.native=? AND p.day=? AND p.minute=?""",args):
            # Additional subtotals are keyed by cutoff. Use exactly one
            # bucket per origin, never an old daily total after consumption.
            if rule.get('repeat') and peers.get(device,0)!=stamp:
                if not activity or not cid.startswith(str(stamp)+'#'):continue
                cid=cid.partition('#')[2]
            if cid in values and device!=s.scope_device and scopes.applies(scope,s,device):values[cid]+=value
    return values


def locked(app,key,wall):
    rule=app.settings.budget_unlocks.get(key)
    if not rule or rule.get('repeat','').startswith('choice:'):return ''
    return message(rule,progress(app,key,rule,wall),app.settings.language=='hu',lambda m:member_label(app,m))
