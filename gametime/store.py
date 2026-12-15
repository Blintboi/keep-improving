from dataclasses import asdict
from datetime import date, datetime, timedelta
import json
from pathlib import Path
import sqlite3
import logging
from .model import Game, Settings, norm, LAUNCHER_SOURCES, epic_title
from .secrets import PREFIX,protect,unprotect
from .launcher_defs import PLATFORM_SOURCES

log=logging.getLogger(__name__)


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.db = sqlite3.connect(str(path), timeout=5)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("PRAGMA secure_delete=ON")
        self.credentials_unavailable=False; self._unavailable_credential=''; self._secret_migrated=False
        self._budget_pruned_day = None
        self._game_titles = {}
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS focus_completions (day TEXT PRIMARY KEY, rounds INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS focus_finished (at REAL NOT NULL);
            CREATE INDEX IF NOT EXISTS focus_finished_at ON focus_finished(at);
            CREATE TABLE IF NOT EXISTS games (
              id TEXT PRIMARY KEY, name TEXT NOT NULL, source TEXT NOT NULL,
              root TEXT NOT NULL, metadata TEXT NOT NULL, installed INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS usage (
              day TEXT NOT NULL, game_id TEXT NOT NULL, seconds REAL NOT NULL,
              PRIMARY KEY(day, game_id));
            CREATE TABLE IF NOT EXISTS budget_usage (
              day TEXT NOT NULL, game_id TEXT NOT NULL, seconds REAL NOT NULL,
              PRIMARY KEY(day, game_id));
            CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS overrides (game_id TEXT PRIMARY KEY, enabled INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS rules (path TEXT PRIMARY KEY, game_id TEXT);
            CREATE TABLE IF NOT EXISTS alerts (day TEXT NOT NULL, key TEXT NOT NULL,
              PRIMARY KEY(day, key));
            CREATE TABLE IF NOT EXISTS game_preferences (game_id TEXT PRIMARY KEY, hidden INTEGER NOT NULL);
            PRAGMA user_version=2;
        """)
        # Old Epic index rows can outlive both the game and its manifest. Repair only
        # identifier-shaped titles. Keep the primary key, usage and user rules intact.
        legacy=self.db.execute("""SELECT id,name,root FROM games WHERE source='Epic'
            AND name=substr(id,6) AND length(name) IN (32,36)
            AND name NOT GLOB '*[^a-fA-F0-9-]*'""").fetchall()
        if legacy:
            with self.db:
                self.db.executemany("UPDATE games SET name=? WHERE id=? AND name=?",
                                    [(epic_title(name,root),gid,name) for gid,name,root in legacy])
        self.tracking_started_on()
        from .activity_sessions import initialize
        with self.db:initialize(self.db)
        from .todos import schema as todo_schema
        with self.db:todo_schema(self.db)

    def tracking_started_on(self):
        """Preserve the profile's first installation day, including legacy history."""
        row = self.db.execute("SELECT value FROM settings WHERE key='tracking_started_on'").fetchone()
        try:
            started = date.fromisoformat(row[0])
        except (TypeError, ValueError):
            try:
                info = self.path.stat()
                started = datetime.fromtimestamp(getattr(info, 'st_birthtime', info.st_ctime)).date()
            except OSError:
                started = date.today()
        # Restored/imported old history must retain its original recording period.
        earliest = self.db.execute("SELECT MIN(day) FROM usage WHERE seconds>0").fetchone()[0]
        if earliest:
            try:
                started = min(started, date.fromisoformat(earliest))
            except ValueError:
                pass
        value = started.isoformat()
        if not row or row[0] != value:
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO settings VALUES ('tracking_started_on',?)", (value,))
        return value

    def settings(self):
        from .preferences_sync import identity
        device=identity(self)
        row = self.db.execute("SELECT value FROM settings WHERE key='config'").fetchone()
        if not row:
            return Settings(game_budget_enabled=False,budget_setup_completed=False,scope_device=device)
        config = json.loads(row[0])
        # Accept old profiles without retaining the retired category-wide filter.
        config.pop("exclude_chess", None)
        # Folder identifiers were short routing labels, never internet secrets.
        # Keep the old group's cached history but require opting into a new code.
        if 'statistics_sync_folder' in config:
            config.pop('statistics_sync_folder')
            config['statistics_sync_enabled'] = False
        credential=config.get('statistics_sync_group','')
        if credential.startswith(PREFIX):
            try:
                config['statistics_sync_group']=unprotect(credential)
                self.credentials_unavailable=False; self._unavailable_credential=''
            except (OSError,ValueError):
                self.credentials_unavailable=True; self._unavailable_credential=credential
                config['statistics_sync_group']=''; config['statistics_sync_enabled']=False
        config['scope_device']=device
        settings=Settings(**config)
        if credential and not credential.startswith(PREFIX):
            self.save_settings(settings); self._secret_migrated=True
        return settings

    def save_settings(self, settings):
        from .preferences_sync import identity
        settings.scope_device=identity(self)
        settings.validate()
        config=asdict(settings); credential=settings.statistics_sync_group
        if credential:
            current=self.db.execute("SELECT value FROM settings WHERE key='config'").fetchone()
            saved=json.loads(current[0]).get('statistics_sync_group','') if current else ''
            try: reuse=saved.startswith(PREFIX) and unprotect(saved)==credential
            except (OSError,ValueError): reuse=False
            config['statistics_sync_group']=saved if reuse else protect(credential)
            self.credentials_unavailable=False; self._unavailable_credential=''
        elif self._unavailable_credential:
            config['statistics_sync_group']=self._unavailable_credential
        from .device_sharing import schema,observe
        schema(self)
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO settings VALUES ('config',?)",
                            (json.dumps(config, ensure_ascii=False),))
            observe(self,settings)
        self.observe_preferences(settings)

    def overview_view(self):
        """Local view choices; independent of editable and synchronized settings."""
        defaults={'combine':False,'category':'all','period':'week','scope':'all',
                  'detail_scope':'all','custom_start':'','custom_end':'','selected_day':'','search':'','sort':'time_desc','chart_metric':'time'}
        row=self.db.execute("SELECT value FROM settings WHERE key='overview_view'").fetchone()
        try: value=json.loads(row[0]) if row else {}
        except (TypeError,ValueError): value={}
        if not isinstance(value,dict): value={}
        if type(value.get('combine')) is bool: defaults['combine']=value['combine']
        if value.get('category') in ('all','games','apps','websites'): defaults['category']=value['category']
        if value.get('chart_metric') in ('time','sessions'): defaults['chart_metric']=value['chart_metric']
        if value.get('period') in ('today','yesterday','week','month','calendar','custom'): defaults['period']=value['period']
        if value.get('sort') in ('time_desc','time_asc','sessions_desc','sessions_asc'):defaults['sort']=value['sort']
        for name in ('scope','detail_scope'):
            item=value.get(name)
            if isinstance(item,str) and 0<len(item)<=128 and '\0' not in item: defaults[name]=item
        search=value.get('search')
        if isinstance(search,str) and len(search)<=32767 and '\0' not in search: defaults['search']=search
        day=value.get('selected_day')
        try:
            if isinstance(day,str) and day and date.fromisoformat(day).isoformat()==day: defaults['selected_day']=day
        except ValueError: pass
        try:
            start,end=value.get('custom_start',''),value.get('custom_end','')
            from .statistics import date_range
            date_range(start,end)
            defaults.update(custom_start=start,custom_end=end)
        except (ValueError,TypeError):
            if defaults['period']=='custom': defaults['period']='week'
        return defaults

    def save_overview_view(self,**changes):
        value=self.overview_view(); value.update(changes)
        raw=json.dumps(value,ensure_ascii=False,separators=(',',':'))
        with self.db:
            self.db.execute("INSERT INTO settings (key,value) VALUES ('overview_view',?) "
                            "ON CONFLICT(key) DO UPDATE SET value=excluded.value WHERE value!=excluded.value",(raw,))

    def observe_preferences(self,settings=None):
        """Only active linked profiles maintain a local preference revision."""
        settings=settings or self.settings()
        if not settings.statistics_sync_enabled or len(settings.statistics_sync_group)!=32: return
        try:
            from .preferences_sync import identity,observe
            observe(self,settings.statistics_sync_group,identity(self))
        except (OSError,ValueError,sqlite3.Error):
            log.warning('Could not record settings for synchronization',exc_info=True)

    def checkpoint_credentials(self):
        if self._secret_migrated:
            self.db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
            self._secret_migrated=False

    def client_cache(self):
        from .clients import decode_client_cache
        row=self.db.execute("SELECT value FROM settings WHERE key='launcher_clients'").fetchone()
        if not row: return None
        try: return decode_client_cache(json.loads(row[0]))
        except (ValueError,TypeError,KeyError): return None

    def save_client_cache(self,clients):
        value=json.dumps({'version':1,'clients':[asdict(client) for client in clients]},ensure_ascii=False)
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO settings VALUES ('launcher_clients',?)",(value,))

    def account_session(self):
        from .statistics_auth import validate_session
        row=self.db.execute("SELECT value FROM settings WHERE key='statistics_auth_session'").fetchone()
        if not row: return None
        try: return validate_session(json.loads(unprotect(row[0])))
        except (OSError,ValueError,TypeError): return None

    def save_account_session(self,session):
        from .statistics_auth import validate_session
        with self.db:
            if session is None: self.db.execute("DELETE FROM settings WHERE key='statistics_auth_session'")
            else:
                value=protect(json.dumps(validate_session(session),separators=(',',':')))
                self.db.execute("INSERT OR REPLACE INTO settings VALUES ('statistics_auth_session',?)",(value,))

    def pending_connection(self,value=None,*,clear=False):
        if value is not None or clear:
            with self.db:
                if clear: self.db.execute("DELETE FROM settings WHERE key='statistics_pending_connection'")
                else:
                    if not isinstance(value,str) or len(value)!=32 or any(ch not in '0123456789abcdef' for ch in value): raise ValueError('Invalid connection code.')
                    self.db.execute("INSERT OR REPLACE INTO settings VALUES ('statistics_pending_connection',?)",(protect(value),))
        row=self.db.execute("SELECT value FROM settings WHERE key='statistics_pending_connection'").fetchone()
        if not row: return ''
        try: return unprotect(row[0])
        except (OSError,ValueError): return ''

    def games(self, installed_only=False):
        sql = "SELECT id,name,source,root,metadata,installed FROM games"
        if installed_only:
            sql += " WHERE installed=1"
        return [Game(*row) for row in self.db.execute(sql)]

    def game_title(self,gid):
        # Retired games are missing from the live catalog. Cache only the requested names.
        if gid not in self._game_titles:
            row=self.db.execute("SELECT name FROM games WHERE id=?",(gid,)).fetchone()
            self._game_titles[gid]=row[0] if row else None
        return self._game_titles[gid]

    def upsert(self, games):
        self._game_titles.clear()
        with self.db:
            self.db.executemany("INSERT OR REPLACE INTO games VALUES (?,?,?,?,?,?)",
                                [(g.id, g.name, g.source, g.root, g.metadata, int(g.installed)) for g in games])

    def reconcile(self, games, scope):
        """Only a successfully enumerated source/scope may retire old entries."""
        old = self.games(True)
        aliases = {}
        with self.db:
            for prior in old:
                if scope(prior):
                    self.db.execute("UPDATE games SET installed=0 WHERE id=?", (prior.id,))
            for game in games:
                for prior in old:
                    if (prior.id != game.id and norm(prior.root) == norm(game.root)
                            and (prior.id.startswith("pending:") or
                                 (prior.source in {"Kézi", "Games"} and game.source in LAUNCHER_SOURCES) or
                                 (prior.source == game.source and game.source in PLATFORM_SOURCES))):
                        self._merge(prior.id, game.id)
                        aliases[prior.id] = game.id
            self.upsert(games)
        return aliases

    def _merge(self, old_id, new_id):
        from .activity_sessions import record
        for start,finish,day in list(self.db.execute("SELECT start,finish,day FROM activity_sessions WHERE kind='game' AND key=?",(old_id,))):
            record(self.db,'game',new_id,start,finish,day)
        self.db.execute("DELETE FROM activity_sessions WHERE kind='game' AND key=?",(old_id,))
        row=self.db.execute("SELECT value FROM settings WHERE key='config'").fetchone()
        if row:
            config=json.loads(row[0]); changed=False
            for field in ('game_overlays', 'game_limits'):
                values=config.get(field,{})
                if old_id in values:
                    value=values.pop(old_id)
                    if field == 'game_limits': values[new_id]=min(value,values.get(new_id,value))
                    else: values.setdefault(new_id,value)
                    changed=True
            if config.get('wellbeing_rules'):
                from .wellbeing import remap_rules
                config['wellbeing_rules']=remap_rules(config['wellbeing_rules'],{old_id:new_id}); changed=True
            plans=config.get('restriction_plans',{})
            if 'game:'+old_id in plans:
                plans.setdefault('game:'+new_id,plans.pop('game:'+old_id)); changed=True
            resets=config.get('budget_reset_overrides',{})
            if 'game:'+old_id in resets:
                resets.setdefault('game:'+new_id,resets.pop('game:'+old_id)); changed=True
            if config.get('budget_unlocks'):
                from .budget_unlock import remap
                remap(config['budget_unlocks'],{old_id:new_id}); changed=True
            for field in ('budget_active_days','budget_usage_limits','budget_switches','budget_unlocks'):
                values=config.get(field,{})
                if 'game:'+old_id in values:
                    values.setdefault('game:'+new_id,values.pop('game:'+old_id)); changed=True
            if changed: self.db.execute("UPDATE settings SET value=? WHERE key='config'",(json.dumps(config,ensure_ascii=False),))
        if self.db.execute("SELECT 1 FROM sqlite_master WHERE name='restriction_state'").fetchone():
            from .restriction_policy import remap_state
            remap_state(self.db,'game:'+old_id,'game:'+new_id)
        preferred = self.launch_executable(old_id)
        if preferred and not self.launch_executable(new_id):
            self.db.execute("INSERT INTO settings VALUES (?,?)", ('launch_exe:' + new_id, preferred))
        self.db.execute("DELETE FROM settings WHERE key=?", ('launch_exe:' + old_id,))
        if self.db.execute("SELECT 1 FROM sqlite_master WHERE name='wellbeing_usage'").fetchone():
            rows=list(self.db.execute('SELECT day,app,site,seconds FROM wellbeing_usage WHERE game_id=?',(old_id,)))
            self.db.executemany('INSERT INTO wellbeing_usage VALUES (?,?,?,?,?) ON CONFLICT(day,game_id,app,site) '
                                'DO UPDATE SET seconds=seconds+excluded.seconds',[(day,new_id,app,site,seconds) for day,app,site,seconds in rows])
            self.db.execute('DELETE FROM wellbeing_usage WHERE game_id=?',(old_id,))
        if self.db.execute("SELECT 1 FROM sqlite_master WHERE name='independent_budget_usage'").fetchone():
            remapped={prefix+old_id:prefix+new_id for prefix in ('quota:game:','unmetered:game:')}
            for old_key,new_key in remapped.items():
                clock=self.db.execute('SELECT minute FROM independent_budget_clock WHERE budget=?',(old_key,)).fetchone()
                if clock:
                    self.db.execute('INSERT OR IGNORE INTO independent_budget_clock VALUES (?,?)',(new_key,clock[0]))
                    self.db.execute('DELETE FROM independent_budget_clock WHERE budget=?',(old_key,))
            rows=list(self.db.execute('SELECT budget,day,item,seconds FROM independent_budget_usage'))
            for budget,day,item,seconds in rows:
                new_budget=remapped.get(budget,budget)
                if budget.startswith(('quota:','unmetered:')): new_item=new_id if item==old_id else item
                else:
                    from .media_history import remap_item
                    new_item=remap_item(item,old_id,new_id)
                if (new_budget,new_item)==(budget,item): continue
                self.db.execute('DELETE FROM independent_budget_usage WHERE budget=? AND day=? AND item=?',(budget,day,item))
                self.db.execute('INSERT INTO independent_budget_usage VALUES (?,?,?,?) ON CONFLICT(budget,day,item) DO UPDATE SET seconds=seconds+excluded.seconds',(new_budget,day,new_item,seconds))
        if self.db.execute("SELECT 1 FROM sqlite_master WHERE name='media_budget_usage'").fetchone():
            from .media_history import remap_item
            for day,item,seconds in list(self.db.execute('SELECT day,item,seconds FROM media_budget_usage')):
                new_item=remap_item(item,old_id,new_id)
                if new_item==item:continue
                self.db.execute('DELETE FROM media_budget_usage WHERE day=? AND item=?',(day,item))
                self.db.execute('INSERT INTO media_budget_usage VALUES (?,?,?) ON CONFLICT(day,item) DO UPDATE SET seconds=seconds+excluded.seconds',(day,new_item,seconds))
        for table in ('usage', 'budget_usage'):
            rows = list(self.db.execute(f"SELECT day,seconds FROM {table} WHERE game_id=?", (old_id,)))
            self.db.executemany(f"INSERT INTO {table} VALUES (?,?,?) ON CONFLICT(day,game_id) "
                                "DO UPDATE SET seconds=seconds+excluded.seconds",
                                [(day, new_id, seconds) for day, seconds in rows])
            self.db.execute(f"DELETE FROM {table} WHERE game_id=?", (old_id,))
        self.db.execute("UPDATE OR IGNORE overrides SET game_id=? WHERE game_id=?", (new_id, old_id))
        self.db.execute("UPDATE OR IGNORE game_preferences SET game_id=? WHERE game_id=?", (new_id, old_id))
        self.db.execute("UPDATE rules SET game_id=? WHERE game_id=?", (new_id, old_id))
        self.db.execute("UPDATE games SET installed=0 WHERE id=?", (old_id,))

    def totals(self, day):
        return dict(self.db.execute("SELECT game_id,seconds FROM usage WHERE day=?", (str(day),)))

    def history(self, start, end):
        """Recorded time includes hidden, excluded and removed games, even orphans."""
        return list(self.db.execute(
            "SELECT u.day,u.game_id,COALESCE(g.name,u.game_id),COALESCE(g.source,''),u.seconds "
            "FROM usage u LEFT JOIN games g ON g.id=u.game_id "
            "WHERE u.day>=? AND u.day<=? AND u.seconds>0 ORDER BY u.day,u.game_id",
            (str(start), str(end))))

    def launch_executable(self, game_id):
        row = self.db.execute("SELECT value FROM settings WHERE key=?", ('launch_exe:' + game_id,)).fetchone()
        return row[0] if row else ""

    def launch_executables(self):
        return {key[len('launch_exe:'):]:value for key,value in
                self.db.execute("SELECT key,value FROM settings WHERE key GLOB 'launch_exe:*'")}

    def set_launch_executable(self, game_id, path):
        # Callers also record the exact tracking rule; never interpret command text.
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO settings VALUES (?,?)", ('launch_exe:' + game_id, str(path)))

    def add_usage(self, entries, budget_entries=None, independent_entries=None, sessions=None):
        with self.db:
            if sessions is not None:sessions.write()
            if independent_entries:
                self.db.executemany('''INSERT INTO independent_budget_usage VALUES (?,?,?,?)
                    ON CONFLICT(budget,day,item) DO UPDATE SET seconds=seconds+excluded.seconds''',
                    [(*key,seconds) for key,seconds in independent_entries.items()])
            self.db.executemany("INSERT INTO usage VALUES (?,?,?) ON CONFLICT(day,game_id) "
                                "DO UPDATE SET seconds=seconds+excluded.seconds",
                                [(day, gid, seconds) for (day, gid), seconds in entries.items()])
            if budget_entries:
                self.db.executemany("INSERT INTO budget_usage VALUES (?,?,?) ON CONFLICT(day,game_id) "
                                    "DO UPDATE SET seconds=seconds+excluded.seconds",
                                    [(day, gid, seconds) for (day, gid), seconds in budget_entries.items()])
                # Only current/recent quota periods are needed; history lives in usage.
                latest = max(day for day, gid in budget_entries)
                if self._budget_pruned_day != latest:
                    oldest = (date.fromisoformat(latest) - timedelta(days=2)).isoformat()
                    self.db.execute('DELETE FROM budget_usage WHERE day < ?', (oldest,))
                    self._budget_pruned_day = latest

    def budget_clock(self):
        row = self.db.execute("SELECT value FROM settings WHERE key='budget_clock'").fetchone()
        return json.loads(row[0]) if row else None

    def budget_totals(self, day):
        return dict(self.db.execute('SELECT game_id,seconds FROM budget_usage WHERE day=?', (str(day),)))

    def reset_budget_clock(self, clock, revision, day, totals, alert_keys):
        with self.db:
            self.db.execute('DELETE FROM budget_usage')
            self.db.executemany('INSERT INTO budget_usage VALUES (?,?,?)', [(str(day), gid, seconds) for gid, seconds in totals.items()])
            self.db.execute("INSERT OR REPLACE INTO settings VALUES ('budget_clock',?)", (json.dumps({'minutes':clock,'revision':revision}),))
            self.db.executemany('INSERT OR IGNORE INTO alerts VALUES (?,?)', [(str(day), key) for key in alert_keys])

    def overrides(self):
        return {key: bool(val) for key, val in self.db.execute("SELECT * FROM overrides")}

    def hidden_ids(self):
        return {gid for gid, hidden in self.db.execute("SELECT * FROM game_preferences") if hidden}

    def set_hidden(self, gid, hidden):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO game_preferences VALUES (?,?)", (gid, int(hidden)))
        self.observe_preferences()

    def set_enabled(self, gid, enabled):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO overrides VALUES (?,?)", (gid, int(enabled)))
        self.observe_preferences()

    def rules(self):
        return dict(self.db.execute("SELECT path,game_id FROM rules"))

    def set_rule(self, path, gid):
        with self.db:
            old = self.db.execute("SELECT game_id FROM rules WHERE path=?", (norm(path),)).fetchone()
            if old and old[0] != gid:
                self._forget_launch_rule(path, old[0])
            self.db.execute("INSERT OR REPLACE INTO rules VALUES (?,?)", (norm(path), gid))

    def delete_rule(self, path):
        with self.db:
            old = self.db.execute("SELECT game_id FROM rules WHERE path=?", (norm(path),)).fetchone()
            if old:
                self._forget_launch_rule(path, old[0])
            self.db.execute("DELETE FROM rules WHERE path=?", (norm(path),))

    def _forget_launch_rule(self, path, gid):
        if gid and norm(self.launch_executable(gid)) == norm(path):
            self.db.execute("DELETE FROM settings WHERE key=?", ('launch_exe:' + gid,))

    def alert_keys(self, day):
        return {r[0] for r in self.db.execute("SELECT key FROM alerts WHERE day=?", (str(day),))}

    def mark_alert(self, day, keys):
        with self.db:
            self.db.executemany("INSERT OR IGNORE INTO alerts VALUES (?,?)", [(str(day), k) for k in keys])

    def close(self):
        self.db.close()
