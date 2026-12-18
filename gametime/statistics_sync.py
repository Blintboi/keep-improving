"""Per-computer statistics snapshots and the separate local import cache.

SQLite stays local. Only each computer's own cumulative daily measurements are
published; imported snapshots are never republished or added to local history.
The retained folder worker also supplies the cancellable queue used by HTTPS.
"""
from datetime import date,timedelta
import hashlib
import json
import math
import ntpath
import os
from pathlib import Path
from queue import Queue, Empty, Full
import re
import socket
import threading
import time
import unicodedata
import uuid

FORMAT = 'GameTimeMonitor.statistics.v1'
MAX_BYTES = 16 * 1024 * 1024
MAX_ROWS = 100_000
MAX_DEVICES = 100
ID = re.compile(r'[0-9a-f]{32}')
GROUP = re.compile(r'(?:[0-9a-f]{12}|[0-9a-f]{32})')


def group_code(value):
    return value.replace('-', '').replace(' ', '').lower()


def display_code(value):
    return '-'.join(value[i:i+4].upper() for i in range(0, len(value), 4))

def local_group(group):
    if not group or group.startswith('local-v1:'): return group
    return 'local-v1:'+hashlib.sha256(('GameTimeMonitor/local-group/v1\0'+group).encode()).hexdigest()


def computer_name():
    return socket.gethostname()[:80] or 'Computer'


def game_key(gid, name, source):
    if source in ('Steam', 'Epic', 'Ubisoft', 'Riot', 'Minecraft') and not gid.startswith('pending:'):
        return gid
    if name == gid:
        return 'unknown:' + hashlib.sha256(gid.encode()).hexdigest()
    title = ' '.join(unicodedata.normalize('NFKC', name).casefold().split())
    return 'title:' + hashlib.sha256((source+'\0'+title).encode()).hexdigest()


def validate_snapshot(value, group):
    try:
        if not isinstance(value, dict) or value['format'] != FORMAT or value['group'] != group:
            raise ValueError()
        if not GROUP.fullmatch(group) or not ID.fullmatch(value['device']):
            raise ValueError()
        if not isinstance(value['name'], str) or not 1 <= len(value['name']) <= 80:
            raise ValueError()
        revision = value['revision']
        if type(revision) is not int or not 0 < revision < 2**63:
            raise ValueError()
        if date.fromisoformat(value['started']).isoformat() != value['started']:
            raise ValueError()
        rows = value['rows']
        if not isinstance(rows, list) or len(rows) > MAX_ROWS:
            raise ValueError()
        seen = set()
        for row in rows:
            if not isinstance(row, (list, tuple)) or len(row) != 5:
                raise ValueError()
            day, gid, name, source, seconds = row
            if date.fromisoformat(day).isoformat() != day:
                raise ValueError()
            if not all(isinstance(text, str) and len(text) <= limit for text, limit in ((gid, 512), (name, 512), (source, 80))):
                raise ValueError()
            if not gid or not name or type(seconds) not in (int, float) or not math.isfinite(seconds) or not 0 < seconds <= 172800:
                raise ValueError()
            key = (day, gid)
            if key in seen:
                raise ValueError()
            seen.add(key)
        if 'background_activity' in value:
            from .media_history import validate_background
            validate_background(value['background_activity'],value.get('activity',[]))
        if 'preferences' in value:
            from .preferences_sync import validate
            validate(value['preferences'])
        if 'android_apps' in value:
            from .android_activities import validate
            validate(value['android_apps'])
        if 'focus_rounds' in value:
            from .companion_sync import validate_focus
            validate_focus(value['focus_rounds'])
        if 'sessions' in value:
            from .activity_sessions import validate as validate_sessions
            validate_sessions(value['sessions'])
        if 'companion' in value:
            from .companion_sync import validate
            validate(value['companion'])
        if 'remote_commands' in value:
            from .companion_commands import validate
            validate(value['remote_commands'])
        if 'scoped_rules' in value:
            from .device_sharing import validate
            validate(value['scoped_rules'])
        if 'scoped_rules_v2' in value:
            from .device_sharing import validate
            validate(value['scoped_rules_v2'])
        if 'opening_counts' in value:
            from .shared_choices import validate
            validate(value['opening_counts'])
        if any(k in value for k in ('budget_unlocks','unlock_progress','unlock_repeats','unlock_cycles','unlock_members','unlock_consumption')):
            from .unlock_sync import restore
            restore(value['scoped_rules_v2'],value)
        if 'choice_time' in value or 'choice_focus' in value:
            from .device_sharing import join_choice_time
            if not isinstance(value.get('choice_focus',{}),dict):raise ValueError()
            join_choice_time(value['scoped_rules_v2'],value.get('choice_time',{}),focus=value.get('choice_focus',{}))
        if 'todos' in value or 'todo_recurrence' in value:
            from .todos import snapshot_records
            snapshot_records(value)
        if 'budget_clocks' in value or 'budget_usage' in value:
            clocks=value['budget_clocks']; usage=value['budget_usage']
            if not isinstance(clocks,list) or len(clocks)>2200 or not isinstance(usage,list) or len(usage)>MAX_ROWS: raise ValueError()
            seen_clocks=set(); seen_rows=set()
            for row in clocks:
                if not isinstance(row,(list,tuple)) or len(row)!=2: raise ValueError()
                budget,minute=row
                if (not isinstance(budget,str) or not 1<=len(budget)<=530 or '\0' in budget
                        or not (budget=='shared-games' or budget.startswith('game:'))
                        or type(minute) is not int or not 0<=minute<1440 or budget in seen_clocks): raise ValueError()
                seen_clocks.add(budget)
            for row in usage:
                if not isinstance(row,(list,tuple)) or len(row)!=4: raise ValueError()
                budget,day,gid,seconds=row
                if (budget not in seen_clocks or date.fromisoformat(day).isoformat()!=day
                        or not isinstance(gid,str) or not 1<=len(gid)<=512 or '\0' in gid
                        or type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=172800
                        or (budget,day,gid) in seen_rows): raise ValueError()
                seen_rows.add((budget,day,gid))
        if 'activity' in value:
            if date.fromisoformat(value['activity_started']).isoformat() != value['activity_started']:
                raise ValueError()
            activity = value['activity']
            if not isinstance(activity, list) or len(activity) > MAX_ROWS:
                raise ValueError()
            seen_activity = set()
            for row in activity:
                if not isinstance(row, (list, tuple)) or len(row) != 5:
                    raise ValueError()
                day, kind, key, name, seconds = row
                if (date.fromisoformat(day).isoformat() != day or kind not in ('app', 'site')
                        or not isinstance(key, str) or not 1 <= len(key) <= 512
                        or not isinstance(name, str) or not 1 <= len(name) <= 512
                        or type(seconds) not in (int, float) or not math.isfinite(seconds)
                        or not 0 < seconds <= 172800 or (day, kind, key) in seen_activity):
                    raise ValueError()
                seen_activity.add((day, kind, key))
    except (KeyError, TypeError, ValueError, OverflowError):
        raise ValueError('Invalid statistics file.') from None
    return value


class StatisticsData:
    """GUI-thread repository; remote data is separate from tracked usage."""
    def __init__(self, store, focus=None):
        self.store, self.focus = store, focus
        from .shared_choices import schema
        schema(store.db)
        store.db.executescript('''
            CREATE TABLE IF NOT EXISTS statistics_devices (
              group_id TEXT NOT NULL, device_id TEXT NOT NULL, name TEXT NOT NULL,
              revision INTEGER NOT NULL, started TEXT NOT NULL,
              PRIMARY KEY(group_id, device_id));
            CREATE TABLE IF NOT EXISTS statistics_remote (
              group_id TEXT NOT NULL, device_id TEXT NOT NULL, day TEXT NOT NULL,
              game_id TEXT NOT NULL, name TEXT NOT NULL, source TEXT NOT NULL,
              seconds REAL NOT NULL,
              PRIMARY KEY(group_id, device_id, day, game_id));
            CREATE TABLE IF NOT EXISTS statistics_activity (
              group_id TEXT NOT NULL, device_id TEXT NOT NULL, day TEXT NOT NULL,
              kind TEXT NOT NULL, item_key TEXT NOT NULL, name TEXT NOT NULL,
              seconds REAL NOT NULL,
              PRIMARY KEY(group_id, device_id, day, kind, item_key));
            CREATE TABLE IF NOT EXISTS statistics_activity_devices (
              group_id TEXT NOT NULL, device_id TEXT NOT NULL, started TEXT NOT NULL,
              PRIMARY KEY(group_id, device_id));
            CREATE TABLE IF NOT EXISTS statistics_remote_budget_clock (
              group_id TEXT NOT NULL, device_id TEXT NOT NULL, budget TEXT NOT NULL, minute INTEGER NOT NULL,
              PRIMARY KEY(group_id,device_id,budget));
            CREATE TABLE IF NOT EXISTS statistics_remote_budget_usage (
              group_id TEXT NOT NULL, device_id TEXT NOT NULL, budget TEXT NOT NULL, day TEXT NOT NULL,
              game_id TEXT NOT NULL, seconds REAL NOT NULL,
              PRIMARY KEY(group_id,device_id,budget,day,game_id));
            CREATE TABLE IF NOT EXISTS statistics_focus (
              group_id TEXT NOT NULL,device_id TEXT NOT NULL,day TEXT NOT NULL,rounds INTEGER NOT NULL,
              PRIMARY KEY(group_id,device_id,day));
        ''')
        self._migrate_group_labels()
        store.checkpoint_credentials()
        from .device_sharing import schema
        schema(store)
        row = store.db.execute("SELECT value FROM settings WHERE key='statistics_sync_not_before'").fetchone()
        try: delay = min(86400, max(0, float(row[0])-time.time())) if row else 0
        except (ValueError, TypeError): delay = 0
        # Re-evaluate the retired daily limit once; the service retains its guards.
        if not store.db.execute("SELECT 1 FROM settings WHERE key='responsive_sync_v1'").fetchone():
            delay=min(delay,15)
            with store.db:
                store.db.execute("INSERT INTO settings VALUES ('responsive_sync_v1','1')")
                store.db.execute("INSERT OR REPLACE INTO settings VALUES ('statistics_sync_not_before',?)",(str(time.time()+delay),))
        self._sync_not_before = time.monotonic()+delay

    def sync_delay(self):
        return max(0, self._sync_not_before-time.monotonic())

    def defer_sync(self, seconds):
        """Cache the guard in memory and retain it across restarts/code changes."""
        delay = min(86400, max(self.sync_delay(), seconds))
        self._sync_not_before = time.monotonic()+delay
        with self.store.db:
            self.store.db.execute("INSERT OR REPLACE INTO settings VALUES ('statistics_sync_not_before',?)",
                                  (str(time.time()+delay),))

    def _migrate_group_labels(self):
        # Routing labels and snapshot-state keys must not duplicate the secret.
        groups={row[0] for row in self.store.db.execute('SELECT group_id FROM statistics_devices UNION SELECT group_id FROM statistics_remote') if GROUP.fullmatch(row[0])}
        migrated=bool(groups)
        with self.store.db:
            for group in groups:
                label=local_group(group)
                for identity,revision in self.store.db.execute('SELECT device_id,revision FROM statistics_devices WHERE group_id=?',(group,)).fetchall():
                    current=self.store.db.execute('SELECT revision FROM statistics_devices WHERE group_id=? AND device_id=?',(label,identity)).fetchone()
                    if current and current[0]>=revision:
                        self.store.db.execute('DELETE FROM statistics_remote WHERE group_id=? AND device_id=?',(group,identity))
                        self.store.db.execute('DELETE FROM statistics_devices WHERE group_id=? AND device_id=?',(group,identity))
                    else:
                        self.store.db.execute('DELETE FROM statistics_remote WHERE group_id=? AND device_id=?',(label,identity))
                        self.store.db.execute('DELETE FROM statistics_devices WHERE group_id=? AND device_id=?',(label,identity))
                        self.store.db.execute('UPDATE statistics_devices SET group_id=? WHERE group_id=? AND device_id=?',(label,group,identity))
                self.store.db.execute('UPDATE OR IGNORE statistics_remote SET group_id=? WHERE group_id=?',(label,group))
                self.store.db.execute('DELETE FROM statistics_remote WHERE group_id=?',(group,))
            for key,value in self.store.db.execute("SELECT key,value FROM settings WHERE key LIKE 'statistics_snapshot:%'").fetchall():
                group=key.partition(':')[2]
                if GROUP.fullmatch(group):
                    migrated=True
                    new_key='statistics_snapshot:'+local_group(group)
                    current=self.store.db.execute('SELECT value FROM settings WHERE key=?',(new_key,)).fetchone()
                    if not current or json.loads(current[0])['revision']<json.loads(value)['revision']:
                        self.store.db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',(new_key,value))
                    self.store.db.execute('DELETE FROM settings WHERE key=?',(key,))
            if migrated: self.store._secret_migrated=True

    def device_id(self):
        from .preferences_sync import identity
        return identity(self.store)

    def local_rows(self, start='0001-01-01', end='9999-12-31'):
        grouped = {}
        for day, gid, name, source, seconds in self.store.history(start, end):
            key = (day, game_key(gid, name, source))
            grouped.setdefault(key, [day, key[1], name, source, 0.0])[4] += seconds
        return sorted(grouped.values())

    def snapshot(self, group, name):
        value = dict(format=FORMAT, group=group, device=self.device_id(),
                     name=name or computer_name(), started=self.store.tracking_started_on(), rows=self.local_rows())
        settings=self.store.settings()
        from .companion_sync import focus_rows
        value['focus_rounds']=focus_rows(self.store)
        if settings.statistics_sync_enabled and settings.statistics_sync_group==group:
            from .todos import Todos
            value.update(Todos(self.store,group).snapshot())
            from .device_sharing import snapshot as shared_snapshot,legacy_payload,split_choice_time,choice_options
            focus_choices={}
            value['scoped_rules_v2'],exemptions=split_choice_time(shared_snapshot(self.store,settings),focus_choices)
            if any(any(choice_options(r)) for r in value['scoped_rules_v2']['records'].values()):
                value['choice_time']=exemptions
                value['choice_focus']=focus_choices
            from .unlock_sync import export
            export(self.store,settings,value)
            value['scoped_rules']=legacy_payload(value['scoped_rules_v2'])
            from .shared_choices import local_snapshot as opening_counts
            value['opening_counts']=opening_counts(self.store.db,settings)
            from .companion_sync import snapshot as companion_snapshot
            value['companion']=companion_snapshot(self.store,self.focus)
            exists=self.store.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='independent_budget_clock'").fetchone()
            if exists:
                games={game.id:game_key(game.id,game.name,game.source) for game in self.store.games()}
                selected={}; clocks=[]; grouped={}; portable_clocks={}
                for local,minute in self.store.db.execute("SELECT budget,minute FROM independent_budget_clock WHERE budget LIKE 'quota:%'"):
                    key=local[6:]
                    if settings.budget_reset_overrides.get(key)!=minute: continue
                    if key=='shared-games': portable=key
                    elif key.startswith('game:') and key[5:] in games: portable='game:'+games[key[5:]]
                    else: continue
                    if portable in portable_clocks and portable_clocks[portable]!=minute: continue
                    selected[local]=portable
                    if portable not in portable_clocks:
                        portable_clocks[portable]=minute; clocks.append([portable,minute])
                since=(date.today()-timedelta(days=8)).isoformat()
                for local,day,gid,seconds in self.store.db.execute("""SELECT q.budget,q.day,q.item,q.seconds-COALESCE(e.seconds,0)
                        FROM independent_budget_usage q LEFT JOIN independent_budget_usage e
                        ON e.budget='unmetered:'||substr(q.budget,7) AND e.day=q.day AND e.item=q.item
                        WHERE q.budget LIKE 'quota:%' AND q.day>=?""",(since,)):
                    if local not in selected or gid not in games or seconds<=0: continue
                    identity=(selected[local],day,games[gid]); grouped[identity]=grouped.get(identity,0)+seconds
                value['budget_clocks']=sorted(clocks)
                value['budget_usage']=[[*key,seconds] for key,seconds in sorted(grouped.items())]
            if self.focus:
                self.focus.flush()
                value['activity_started'] = self.focus.started_on
                value['activity'] = sorted(
                    [[day, kind, item[len(prefix):], title, seconds]
                     for kind, category, prefix in (('app', 'apps', 'activity:app:'), ('site', 'websites', 'activity:site:'))
                     for day, item, title, source, seconds in self.focus.history('0001-01-01', '9999-12-31', category)])
                from .media_history import background_rows
                activity={(day,kind,item):seconds for day,kind,item,title,seconds in value['activity']}
                background=[[*key,min(seconds,activity[key])] for key,seconds in background_rows(self.store.db).items() if key in activity and seconds>0]
                if background:value['background_activity']=sorted(background)
            from .preferences_sync import read,key,observe,initialized_key
            state=read(self.store,key(group))
            if not self.store.db.execute('SELECT 1 FROM settings WHERE key=?',(initialized_key(group),)).fetchone():
                state=observe(self.store,group,value['device'])
            if state: value['preferences']=state
        from .activity_sessions import local_snapshot
        value['sessions']=local_snapshot(self.store,portable=True)
        digest = hashlib.sha256(json.dumps(value, ensure_ascii=False, allow_nan=False).encode()).hexdigest()
        key = 'statistics_snapshot:' + local_group(group)
        row = self.store.db.execute('SELECT value FROM settings WHERE key=?', (key,)).fetchone()
        old = json.loads(row[0]) if row else {}
        revision = old.get('revision', 0)
        if old.get('digest') != digest:
            revision = max(revision+1, time.time_ns())
            with self.store.db:
                self.store.db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',
                                      (key, json.dumps(dict(digest=digest, revision=revision))))
        value['revision'] = revision
        return validate_snapshot(value, group)

    def ingest(self, value, group):
        validate_snapshot(value, group)
        if value['device'] == self.device_id():
            return False
        key = (local_group(group), value['device'])
        old = self.store.db.execute('SELECT revision FROM statistics_devices WHERE group_id=? AND device_id=?', key).fetchone()
        if old and old[0] >= value['revision']:
            return False
        from .todos import Todos,snapshot_records
        tasks=Todos(self.store,group) if 'todos' in value else None
        with self.store.db:
            from .shared_choices import accept
            if 'opening_counts' in value:
                accept(self.store.db,*key,value['opening_counts'])
            if tasks is not None: tasks.merge(snapshot_records(value))
            self.store.db.execute('INSERT OR REPLACE INTO statistics_devices VALUES (?,?,?,?,?)',
                                  (*key, value['name'], value['revision'], value['started']))
            background_key='statistics_background:'+key[0]+':'+key[1]
            if 'android_apps' in value:
                self.store.db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',
                    ('statistics_android_catalog:'+key[0]+':'+key[1],json.dumps(value['android_apps'],ensure_ascii=False)))
            self.store.db.execute('DELETE FROM settings WHERE key=?',(background_key,))
            if value.get('background_activity'):self.store.db.execute('INSERT INTO settings VALUES (?,?)',(background_key,json.dumps(value['background_activity'])))
            session_key='statistics_sessions:'+key[0]+':'+key[1]
            self.store.db.execute('DELETE FROM settings WHERE key=?',(session_key,))
            if 'sessions' in value:self.store.db.execute('INSERT INTO settings VALUES (?,?)',(session_key,json.dumps(value['sessions'])))
            if 'scoped_rules' in value or 'scoped_rules_v2' in value:
                from .device_sharing import merge
                from .device_sharing import join_choice_time
                payload=value.get('scoped_rules_v2',value.get('scoped_rules'))
                if 'choice_time' in value or 'choice_focus' in value:
                    payload=join_choice_time(payload,value.get('choice_time',{}),focus=value.get('choice_focus',{}))
                from .unlock_sync import restore,accept
                if 'budget_unlocks' in value:payload=restore(payload,value)
                merge(self.store,group,value['device'],payload,legacy_choice_time='choice_time' not in value,legacy_unlock='budget_unlocks' not in value,legacy_repeat='unlock_repeats' not in value,
                      legacy_consumption='unlock_consumption' not in value,legacy_choice_focus='choice_focus' not in value)
                if 'budget_unlocks' in value:accept(self.store,group,value['device'],value.get('unlock_progress',[]),value)
            self.store.db.execute('DELETE FROM statistics_remote WHERE group_id=? AND device_id=?', key)
            self.store.db.executemany('INSERT INTO statistics_remote VALUES (?,?,?,?,?,?,?)',
                                     [(*key, *row) for row in value['rows']])
            self.store.db.execute('DELETE FROM statistics_focus WHERE group_id=? AND device_id=?',key)
            self.store.db.executemany('INSERT INTO statistics_focus VALUES (?,?,?,?)',[(*key,*row) for row in value.get('focus_rounds',[])])
            self.store.db.execute('DELETE FROM statistics_remote_budget_clock WHERE group_id=? AND device_id=?',key)
            self.store.db.execute('DELETE FROM statistics_remote_budget_usage WHERE group_id=? AND device_id=?',key)
            if 'budget_clocks' in value:
                self.store.db.executemany('INSERT INTO statistics_remote_budget_clock VALUES (?,?,?,?)',
                                          [(*key,*row) for row in value['budget_clocks']])
                self.store.db.executemany('INSERT INTO statistics_remote_budget_usage VALUES (?,?,?,?,?,?)',
                                          [(*key,*row) for row in value['budget_usage']])
            if 'activity' in value:
                self.store.db.execute('INSERT OR REPLACE INTO statistics_activity_devices VALUES (?,?,?)', (*key, value['activity_started']))
                self.store.db.execute('DELETE FROM statistics_activity WHERE group_id=? AND device_id=?', key)
                self.store.db.executemany('INSERT INTO statistics_activity VALUES (?,?,?,?,?,?,?)',
                                          [(*key, *row) for row in value['activity']])
            if 'remote_commands' in value:
                from .companion_commands import stage
                stage(self.store,group,self.device_id(),value['device'],value['remote_commands'],transaction=False)
        if 'preferences' in value:
            from .preferences_sync import stage
            stage(self.store,group,value['preferences'])
        self.store.statistics_revision = getattr(self.store, 'statistics_revision', 0) + 1
        return True

    def devices(self, group):
        return list(self.store.db.execute('SELECT device_id,name,started FROM statistics_devices WHERE group_id=? ORDER BY name,device_id', (local_group(group),)))

    def completed_focus_on(self,day,group):
        from .companion_sync import focus_rows
        local=sum(count for when,count in focus_rows(self.store) if when==str(day))
        remote=self.store.db.execute('SELECT COALESCE(SUM(rounds),0) FROM statistics_focus WHERE group_id=? AND day=?',(local_group(group),str(day))).fetchone()[0]
        return local+int(remote)

    def device_aliases(self, group):
        """Local display preferences, scoped to the connection, never exported."""
        if not isinstance(group,str) or not GROUP.fullmatch(group): return {}
        prefix='statistics_device_alias:'+local_group(group)+':'
        rows=self.store.db.execute('SELECT key,value FROM settings WHERE key LIKE ?', (prefix+'%',))
        return {key[len(prefix):]:value for key,value in rows
                if ID.fullmatch(key[len(prefix):]) and isinstance(value,str) and 1<=len(value)<=80}

    def set_device_alias(self, group, identity, name):
        if (not isinstance(group,str) or not GROUP.fullmatch(group)
                or not isinstance(identity,str) or not ID.fullmatch(identity)
                or not isinstance(name,str) or not 1<=len(name.strip())<=80):
            raise ValueError('Enter a computer name.')
        key='statistics_device_alias:'+local_group(group)+':'+identity
        with self.store.db:
            known=self.store.db.execute('SELECT 1 FROM statistics_devices WHERE group_id=? AND device_id=?', (local_group(group),identity)).fetchone()
            if not known: raise ValueError('Unknown computer.')
            current=self.store.db.execute('SELECT value FROM settings WHERE key=?', (key,)).fetchone()
            name=name.strip()
            if current and current[0]==name: return False
            self.store.db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)', (key,name))
        return True

    def revisions(self, group):
        return {identity: str(revision) for identity, revision in self.store.db.execute(
            'SELECT device_id,revision FROM statistics_devices WHERE group_id=?', (local_group(group),))}

    def history(self, start, end, group, scope='all'):
        rows = self.local_rows(start, end) if scope in ('all', 'local') else []
        if group and scope != 'local':
            sql = 'SELECT day,game_id,name,source,seconds FROM statistics_remote WHERE group_id=? AND day>=? AND day<=?'
            args = [local_group(group), str(start), str(end)]
            if scope != 'all':
                sql += ' AND device_id=?'; args.append(scope)
            rows += list(self.store.db.execute(sql, args))
        return rows

    def history_by_computer(self, start, end, group, scope='all', local_name=''):
        """Retain each row's origin for display without changing exports."""
        rows = [(*row, 'local', local_name or computer_name()) for row in self.local_rows(start, end)] if scope in ('all', 'local') else []
        if group and scope != 'local':
            sql = '''SELECT r.day,r.game_id,r.name,r.source,r.seconds,r.device_id,d.name
                     FROM statistics_remote r JOIN statistics_devices d
                     ON d.group_id=r.group_id AND d.device_id=r.device_id
                     WHERE r.group_id=? AND r.day>=? AND r.day<=?'''
            args = [local_group(group), str(start), str(end)]
            if scope != 'all':
                sql += ' AND r.device_id=?'; args.append(scope)
            rows += list(self.store.db.execute(sql, args))
        return rows

    def session_data(self,group,scope='all'):
        from .activity_sessions import local_snapshot
        result={'local':local_snapshot(self.store,portable=True)} if scope in ('all','local') else {}
        for device,name,started in self.devices(group):
            if scope not in ('all',device):continue
            row=self.store.db.execute('SELECT value FROM settings WHERE key=?',('statistics_sessions:'+local_group(group)+':'+device,)).fetchone()
            if row:result[device]=json.loads(row[0])
        return result

    def started_on(self, group, scope='all'):
        dates = [self.store.tracking_started_on()] if scope in ('all', 'local') else []
        dates += [started for identity, name, started in self.devices(group) if scope == 'all' or scope == identity]
        return min(dates) if dates else self.store.tracking_started_on()

    def activity_started_on(self, group, scope='all'):
        dates = [self.focus.started_on] if self.focus and scope in ('all', 'local') else []
        if group and scope != 'local':
            sql = 'SELECT device_id,started FROM statistics_activity_devices WHERE group_id=?'
            dates += [started for identity, started in self.store.db.execute(sql, (local_group(group),))
                      if scope == 'all' or scope == identity]
        return min(dates) if dates else self.store.tracking_started_on()

    def activity_history_by_computer(self, start, end, group, scope='all', category='all', local_name=''):
        """Return local and imported daily activity without republishing imports."""
        from .activity_identity import is_idle_app
        rows = [(*row, 'local', local_name or computer_name())
                for row in self.focus.history(start, end, category)] if self.focus and scope in ('all', 'local') else []
        if not group or scope == 'local': return rows
        sql = '''SELECT a.day,a.kind,a.item_key,a.name,a.seconds,a.device_id,d.name
                 FROM statistics_activity a JOIN statistics_devices d
                 ON a.group_id=d.group_id AND a.device_id=d.device_id
                 WHERE a.group_id=? AND a.day>=? AND a.day<=?'''
        group_id = local_group(group)
        args = [group_id, str(start), str(end)]
        if scope != 'all': sql += ' AND a.device_id=?'; args.append(scope)
        by_device = {}
        android_devices = set()
        for day, kind, item, name, seconds, identity, device_name in self.store.db.execute(sql, args):
            if kind == 'app':
                # Android already applies its own measurement policy. Windows'
                # executable-path filter rejects package IDs and hid all phone apps.
                is_android=len(item)<=263 and re.fullmatch(r'android:[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+',item)
                if is_android: android_devices.add(identity)
                if not is_android and (is_idle_app(item) or self.focus and self.focus.settings.app_excluded(item)):
                    continue
            by_device.setdefault((identity, device_name), []).append((day, kind, item, name, seconds))
        for (identity, device_name), items in by_device.items():
            apps = [(day, 'activity:app:'+item, name, 'Application', seconds) for day, kind, item, name, seconds in items if kind == 'app']
            sites = [(day, 'activity:site:'+item, name, 'Website', seconds) for day, kind, item, name, seconds in items if kind == 'site']
            if category == 'apps': selected = apps
            elif category == 'websites': selected = sites
            elif category == 'all':
                from .media_history import combined_history
                row=self.store.db.execute('SELECT value FROM settings WHERE key=?',('statistics_background:'+local_group(group)+':'+identity,)).fetchone()
                background={(day,kind,key):seconds for day,kind,key,seconds in json.loads(row[0])} if row else {}
                suffix = group_id+':'+identity
                # A phone can report website time before it has an app-usage row.
                android_brave = bool(sites) and (identity in android_devices or self.store.db.execute(
                    'SELECT 1 FROM settings WHERE key=?',('statistics_android_catalog:'+suffix,)).fetchone() is not None)
                selected=combined_history(apps,sites,background,android_brave=android_brave)
            else: selected = []
            rows.extend((*row, identity, device_name) for row in selected)
        return rows


class SyncWorker:
    """Bounded background file I/O; never touches SQLite, widgets or launchers."""
    failure_message = 'The shared folder is unavailable. Sync will retry automatically.'
    def failure_warning(self,error): return self.failure_message
    def __init__(self):
        self.jobs = Queue(maxsize=1)
        self.results = Queue()
        self.thread = None
        self.stopping = threading.Event()
        self.generation = 0

    def cancel(self):
        self.generation += 1
        while True:
            try: self.jobs.get_nowait()
            except Empty: break

    def request(self, folder, group, snapshot):
        if self.stopping.is_set(): return False
        token = (folder, group, self.generation)
        try:
            self.jobs.put_nowait((token, snapshot))
        except Full:
            return False
        if self.thread is None:
            self.thread = threading.Thread(target=self.run, name='statistics-sync', daemon=True)
            self.thread.start()
        return True

    def current(self, token):
        return not self.stopping.is_set() and token[2] == self.generation

    def exchange(self, token, snapshot):
        folder, group, generation = token
        validate_snapshot(snapshot, group)
        root = Path(folder)
        if not root.is_dir():
            raise OSError('The shared folder is unavailable. Sync will retry automatically.')
        directory = root / 'GameTimeMonitor-statistics' / group
        directory.mkdir(parents=True, exist_ok=True)
        if not directory.resolve().is_relative_to(root.resolve()):
            raise OSError('The shared folder is unavailable. Sync will retry automatically.')
        if not self.current(token):
            return [], ''
        content = json.dumps(snapshot, ensure_ascii=False, allow_nan=False).encode('utf-8')
        if len(content) > MAX_BYTES:
            raise ValueError('Statistics history is too large to synchronize.')
        destination = directory / (snapshot['device'] + '.json')
        # Publish a complete file atomically; never truncate a live snapshot.
        temporary = directory / ('.' + snapshot['device'] + '-' + uuid.uuid4().hex + '.tmp')
        try:
            if destination.is_symlink() or not destination.is_file() or destination.stat().st_size > MAX_BYTES or destination.read_bytes() != content:
                temporary.write_bytes(content)
                if self.current(token):
                    os.replace(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)
        values, warning, bytes_read = [], '', 0
        for index, path in enumerate(directory.iterdir()):
            if not self.current(token):
                break
            if index >= MAX_DEVICES * 4:
                warning = 'Some computer data could not be read. Sync will retry automatically.'; break
            if path.suffix != '.json' or not ID.fullmatch(path.stem) or path.stem == snapshot['device']:
                continue
            try:
                if path.is_symlink() or path.stat().st_size > MAX_BYTES:
                    raise ValueError()
                with path.open('rb') as stream:
                    raw = stream.read(MAX_BYTES+1)
                if len(raw) > MAX_BYTES:
                    raise ValueError()
                bytes_read += len(raw)
                if bytes_read > 64 * 1024 * 1024:
                    warning = 'Some computer data could not be read. Sync will retry automatically.'; break
                value = validate_snapshot(json.loads(raw.decode('utf-8-sig')), group)
                if value['device'] != path.stem:
                    raise ValueError()
                values.append(value)
                if len(values) >= MAX_DEVICES:
                    break
            except (OSError, ValueError, UnicodeError, RecursionError):
                warning = 'Some computer data could not be read. Sync will retry automatically.'
        return values, warning

    def run(self):
        while not self.stopping.is_set():
            job=self.jobs.get()
            if job is None: break
            token,snapshot=job
            if not self.current(token):
                continue
            try:
                values, warning = self.exchange(token, snapshot)
            except (OSError, ValueError) as error:
                values, warning = [], self.failure_warning(error)
            if self.current(token):
                self.results.put((token, values, warning))

    def close(self):
        self.stopping.set()
        try: self.jobs.put_nowait(None)
        except Full: pass
        if self.thread:
            self.thread.join(timeout=.25)
