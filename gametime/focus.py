"""Local activity history, optional background audio time and Pomodoro state."""
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import date,datetime
import json
import math
import ntpath
import re
import uuid

from .tracker import day_slices
from .activity_identity import is_idle_app
from .quota import period_day
from .website_identity import domain

BROWSERS = {'brave.exe': 'brave', 'chrome.exe': 'chrome', 'msedge.exe': 'edge',
            'firefox.exe': 'firefox', 'vivaldi.exe': 'vivaldi', 'opera.exe': 'opera'}
BROWSER_IDLE = '__brave_newtab_idle__'
SHELLS = {'explorer.exe', 'shellexperiencehost.exe', 'startmenuexperiencehost.exe',
          'searchhost.exe', 'lockapp.exe', 'applicationframehost.exe'}


def app_key(path):
    return ntpath.normcase(ntpath.normpath(path)) if path else ''


def matches(host, rule):
    return host == rule or host.endswith('.' + rule)


@dataclass
class FocusSettings:
    tracking: bool = True
    work: int = 25
    short_break: int = 5
    long_break: int = 15
    rounds: int = 4
    block_apps: list = field(default_factory=list)
    block_groups: list = field(default_factory=list)
    block_sites: list = field(default_factory=list)
    excluded_apps: list = field(default_factory=list)
    included_apps: list = field(default_factory=list)

    def validate(self):
        if (not isinstance(self.block_groups,list) or len(self.block_groups)>200 or
                any(not isinstance(value,str) or not (value in ('games','apps','sites') or re.fullmatch(r'budget:[A-Za-z0-9_-]{1,80}',value)) for value in self.block_groups)):
            raise ValueError('Invalid application group.')
        self.block_groups=list(dict.fromkeys(self.block_groups))
        if type(self.tracking) is not bool:
            raise ValueError('Invalid focus settings.')
        if type(self.work) is not int or not 1<=self.work<=240:
            raise ValueError('Set a focus duration from 1 to 240 minutes.')
        for key, maximum in (('work', 240), ('short_break', 60), ('long_break', 120), ('rounds', 12)):
            value = getattr(self, key)
            if type(value) is not int or not (1 if key=='work' else 0) <= value <= maximum:
                raise ValueError('Invalid focus settings.')
        for key in ('block_apps', 'block_sites', 'excluded_apps', 'included_apps'):
            items = getattr(self, key)
            if not isinstance(items, list) or len(items) > 200:
                raise ValueError('Use at most 200 entries in each focus list.')
            normalized = []
            for value in items:
                if not isinstance(value, str) or not value.strip() or len(value) > 2048:
                    raise ValueError('Invalid focus settings.')
                if key.endswith('sites'):
                    value = domain(value)
                else:
                    value = app_key(value.strip())
                    if not ntpath.isabs(value) or not value.endswith('.exe'):
                        raise ValueError('Choose an application executable (.exe).')
                if value not in normalized: normalized.append(value)
            setattr(self, key, normalized)
        return self

    def app_blocked(self, path, game_id=None, rules=()):
        key = app_key(path)
        if not key or ntpath.basename(key) in SHELLS: return False
        if key in self.block_apps: return True
        if game_id is None: return False
        if self.app_excluded(key): return False
        if 'games' in self.block_groups and game_id: return True
        if 'apps' in self.block_groups and not game_id: return True
        if self.block_groups:
            from .wellbeing import applies
            return any('budget:'+rule['id'] in self.block_groups and applies(rule['members'],(game_id,key,'')) for rule in rules)
        return False

    def site_rules(self,rules=()):
        sites=list(self.block_sites); all_sites='sites' in self.block_groups
        for rule in rules:
            if 'budget:'+rule['id'] not in self.block_groups: continue
            for member in rule['members']:
                if member['kind']=='site': sites.append(member['value'])
                elif member=={'kind':'category','value':'sites'}: all_sites=True
        return all_sites,list(dict.fromkeys(sites))

    def site_blocked(self, host, rules=()):
        all_sites,sites=self.site_rules(rules)
        if not host:return False
        if all_sites or any(matches(host,item) for item in self.block_sites):return True
        grouped=[site for site in sites if site not in self.block_sites]
        if not grouped:return False
        from .website_identity import budget_site_boundaries,budget_site_matches
        boundaries=budget_site_boundaries(rules)
        return any(budget_site_matches(host,item,boundaries) for item in grouped)

    def app_excluded(self, path):
        from .activity_identity import automatic_exclusion,valid_app_path
        key=app_key(path)
        return not valid_app_path(key) or key in self.excluded_apps or (automatic_exclusion(key) and key not in self.included_apps)


class Focus:
    """Single GUI-thread owner. Buffer writes; browser bridge owns no database handle."""
    def __init__(self, store):
        self.store = store
        from .media_history import initialize
        initialize(store.db);self.background_pending=defaultdict(float)
        from .activity_sessions import Sessions
        self.sessions=Sessions(store)
        from .continuity_ledger import Coverage
        self.coverage=Coverage(store.db,'activity')
        self.timer_coverage=Coverage(store.db,'timer')
        store.db.executescript('''
            CREATE TABLE IF NOT EXISTS activity_items (
                kind TEXT NOT NULL, key TEXT NOT NULL, name TEXT NOT NULL,
                PRIMARY KEY(kind,key));
            CREATE TABLE IF NOT EXISTS activity_usage (
                day TEXT NOT NULL, kind TEXT NOT NULL, key TEXT NOT NULL, seconds REAL NOT NULL,
                PRIMARY KEY(day,kind,key));
        ''')
        config = self._load('focus_config', {})
        # Retire allowlists without changing existing blacklist entries or timer preferences.
        for key in ('mode', 'allow_apps', 'allow_sites'): config.pop(key, None)
        self.settings = FocusSettings(**config).validate()
        self.day_start_minute=store.settings().budget_reset_minute
        earliest = store.db.execute('SELECT MIN(day) FROM activity_usage').fetchone()[0]
        self.started_on = self._load('activity_started_on', earliest or self.day(datetime.now().astimezone()).isoformat())
        self._started_dirty=False
        with store.db: self._save('activity_started_on', self.started_on)
        state = self._load('focus_timer', {})
        self.continuity_token=state.get('continuity_token') or uuid.uuid4().hex
        self.continuity_running=state.get('continuity_running') is True
        self.timer_last_wall=None
        self.timer_coverage.kind='timer:'+self.continuity_token
        self.phase = state.get('phase', 'focus')
        if self.phase not in ('focus', 'short_break', 'long_break'): self.phase = 'focus'
        self.remaining = float(state.get('remaining', self.settings.work * 60))
        if not math.isfinite(self.remaining) or not 0 <= self.remaining <= 14400:
            self.remaining = self.settings.work * 60
        if self.phase!='focus' and self.remaining==0:
            self.phase='focus'; self.remaining=self.settings.work*60
        self.round = max(0, min(10000, int(state.get('round', 0))))
        self.completed_rounds=int(store.db.execute('SELECT COALESCE(SUM(rounds),0) FROM focus_completions').fetchone()[0])
        self._daily_completed={}
        self.running = False  # Explicitly resume after restart, never surprise the user with restrictions.
        self.previous = None
        self.last_awake = None
        self.last_flush = None
        self.pending = defaultdict(float)
        self.items = {}
        self._known_items=set(store.db.execute('SELECT kind,key FROM activity_items'))
        self.revision = 0
        self.notice = ''
        self._dirty = False

    def _load(self, key, default):
        row = self.store.db.execute('SELECT value FROM settings WHERE key=?', (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def excluded_paths(self):
        paths=set(self.settings.excluded_apps)
        paths.update(key for (key,) in self.store.db.execute("SELECT key FROM activity_items WHERE kind='app'") if self.settings.app_excluded(key))
        return sorted(paths)

    def tracked_app_paths(self):
        from .activity_identity import app_identity,valid_app_path,is_idle_app
        values=defaultdict(set)
        paths=(path for (path,) in self.store.db.execute("SELECT key FROM activity_items WHERE kind='app'"))
        from itertools import chain
        for path in chain(paths,self.settings.excluded_apps,self.settings.included_apps):
            if ntpath.isabs(path) and valid_app_path(path) and not is_idle_app(path):
                values[app_identity(path)].add(app_key(path))
        return values

    def app_tracking_settings(self,key,enabled,*,known_only=False,paths=None):
        from dataclasses import replace
        from .activity_identity import app_identity
        identity=app_identity(key)
        paths=sorted(self.tracked_app_paths().get(identity,())) if paths is None else sorted(paths)
        if not paths and not known_only and ntpath.isabs(key):paths=[app_key(key)]
        if not paths:raise ValueError('No applications detected yet. Use the computer with activity tracking enabled, or choose an executable.')
        excluded=[path for path in self.settings.excluded_apps if app_identity(path)!=identity]
        included=[path for path in self.settings.included_apps if app_identity(path)!=identity]
        (included if enabled else excluded).extend(paths)
        return replace(self.settings,excluded_apps=excluded,included_apps=included)

    def set_app_tracking(self,key,enabled):
        self.configure(self.app_tracking_settings(key,enabled))

    def _save(self, key, value):
        self.store.db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)', (key, json.dumps(value)))

    def day(self,wall): return period_day(wall,(self.day_start_minute,)*7)

    def configure_day_start(self,minute):
        if minute==self.day_start_minute: return
        self.flush(); self.previous=None; self.day_start_minute=minute

    @property
    def restricting(self):
        return self.running and self.phase == 'focus'

    @property
    def finished(self):
        return not self.running and self.phase=='focus' and self.remaining==0

    def completed_on(self,day):
        day=str(day)
        if day not in self._daily_completed:
            row=self.store.db.execute('SELECT rounds FROM focus_completions WHERE day=?',(day,)).fetchone()
            self._daily_completed={day:int(row[0]) if row else 0}
        return self._daily_completed[day]

    def configure(self, settings):
        settings.validate()
        previous_settings=self.settings
        self.flush()
        self.previous = None
        old_duration = getattr(self.settings, 'work' if self.phase == 'focus' else self.phase) * 60
        if not self.running and self.remaining == old_duration:
            self.remaining = getattr(settings, 'work' if self.phase == 'focus' else self.phase) * 60
        self.settings = settings
        if not self.running and self.phase!='focus' and self.remaining==0:
            self.phase='focus'; self.remaining=settings.work*60
            self.notice='Focus complete. Start the next focus session when ready.'
        with self.store.db: self._save('focus_config', asdict(settings))
        if previous_settings!=settings: self.store.observe_preferences()
        self.revision += 1
        self._dirty = True
        self.flush()

    def start(self, awake):
        if not self.running: self._new_continuity(True)
        if self.finished:
            self.remaining=self.settings.work*60; self.round=0
        self.running = True
        self.last_awake = awake
        self.notice = ''
        self._dirty = True
        self.flush()

    def pause(self, awake):
        self.advance(awake)
        self.running = False
        self._new_continuity(False)
        self._dirty = True
        self.flush()

    def stop(self):
        self._new_continuity(False)
        self.running = False
        self.phase = 'focus'
        self.remaining = self.settings.work * 60
        self.round = 0
        self.notice = ''
        self._dirty = True
        self.flush()

    def _new_continuity(self,running):
        self.flush()
        self.continuity_token=uuid.uuid4().hex; self.continuity_running=running
        self.timer_coverage.kind='timer:'+self.continuity_token
        self.timer_last_wall=datetime.now().astimezone()

    def advance(self, awake, wall=None, *, persist=True, record=True):
        delta = 0 if self.last_awake is None else max(0, awake - self.last_awake)
        self.last_awake = awake
        current_wall=wall or datetime.now().astimezone()
        previous_wall=self.timer_last_wall; self.timer_last_wall=current_wall
        if not self.running: return
        if record and previous_wall and delta>0 and abs(current_wall.timestamp()-previous_wall.timestamp()-delta)<1.5:
            self.timer_coverage.record(previous_wall.timestamp(),current_wall.timestamp())
        self.remaining = max(0, self.remaining - delta)
        self._dirty = True
        if self.remaining > 0: return
        if self.phase == 'focus':
            self.round += 1
            day = str(self.day(wall or datetime.now().astimezone()))
            # The completion, checkpoint and covered interval share the flush
            # transaction, so a crash cannot persist just the completed round.
            self.store.db.execute('INSERT INTO focus_completions VALUES (?,1) '
                                  'ON CONFLICT(day) DO UPDATE SET rounds=rounds+1', (day,))
            self.store.db.execute('DELETE FROM focus_finished WHERE at<?',(current_wall.timestamp()-3*86400,))
            self.store.db.execute('INSERT INTO focus_finished VALUES (?)',(current_wall.timestamp(),))
            self.completed_rounds+=1
            self._daily_completed.pop(day,None)
            if self.settings.rounds==0:
                # Zero repetitions is one complete work interval, without a break.
                self.running=False; self.notice='Focus session complete.'
            else:
                self.phase = 'long_break' if self.round % self.settings.rounds == 0 else 'short_break'
                self.remaining = getattr(self.settings, self.phase) * 60
                self.notice = 'Focus complete. Time for a break.'
                if self.remaining==0:
                    # Skip a disabled break, then wait for an explicit new start.
                    self.phase='focus'; self.remaining=self.settings.work*60; self.running=False
                    self.notice='Focus complete. Start the next focus session when ready.'
        else:
            self.phase = 'focus'
            self.remaining = self.settings.work * 60
            self.running = False
            self.notice = 'Break complete. Start the next focus session when ready.'
        self.continuity_running=self.running
        if persist: self.flush()

    def tick(self, sample, website='',idle_timeout=0):
        from .idle_tracking import allows_interval
        self.advance(sample.awake, sample.wall)
        previous = self.previous
        self.previous = (sample, website)
        if self.settings.tracking and sample.interactive and sample.path:
            from .activity_identity import automatic_exclusion
            key=app_key(sample.path)
            if automatic_exclusion(key) and ('app',key) not in self._known_items:
                self._known_items.add(('app',key));self.items['app',key]=ntpath.basename(sample.path);self._dirty=True
        if previous:
            prev=previous[0]; delta=sample.awake-prev.awake; wall=sample.wall.timestamp()-prev.wall.timestamp()
            if 0<delta<=3 and wall>0 and abs(wall-delta)<=1.5:
                self.coverage.record(prev.wall.timestamp(),sample.wall.timestamp())
        if previous and self.settings.tracking:
            prev, prev_site = previous
            delta = sample.awake - prev.awake
            wall = sample.wall.timestamp() - prev.wall.timestamp()
            if (0 < delta <= 3 and wall > 0 and abs(wall - delta) <= 1.5 and prev.interactive
                    and sample.interactive and prev.path and prev.identity and allows_interval(prev,sample,idle_timeout)):
                key = app_key(prev.path)
                if (not is_idle_app(key) and not self.settings.app_excluded(key)
                        and not (prev_site==BROWSER_IDLE and ntpath.basename(key) in BROWSERS)):
                    self._credit('app', key, ntpath.basename(prev.path), prev.wall, sample.wall, delta)
                    # Website totals are a breakdown of browser time, not additional screen time.
                    if prev_site and ntpath.basename(key) in BROWSERS:
                        self._credit('site', prev_site, prev_site, prev.wall, sample.wall, delta)
                    elif ntpath.basename(key) in BROWSERS:
                        self.sessions.credit('browser','other',prev.wall.timestamp(),sample.wall.timestamp(),self.day(prev.wall))
        if self.last_flush is None: self.last_flush = sample.awake
        if sample.awake - self.last_flush >= 10:
            self.flush()
            self.last_flush = sample.awake

    def _credit(self, kind, key, name, start, end, seconds,background=False):
        self.items[(kind, key)] = name
        if not background:self.sessions.credit(kind,key,start.timestamp(),end.timestamp(),self.day(start))
        for day, amount in day_slices(start, end, seconds,self.day_start_minute):
            self.pending[(day, kind, key)] += amount
            if background:self.background_pending[(day,kind,key)]+=amount
            if day<self.started_on: self.started_on=day; self._started_dirty=True
        self.revision += 1

    def flush(self):
        if not self.pending and not self._dirty and not self.coverage.pending and not self.timer_coverage.pending: return
        with self.store.db:
            self.store.db.executemany('INSERT OR IGNORE INTO activity_items VALUES (?,?,?)',
                                     [(kind, key, name) for (kind, key), name in self.items.items()])
            self.store.db.executemany('INSERT INTO activity_usage VALUES (?,?,?,?) ON CONFLICT(day,kind,key) '
                                     'DO UPDATE SET seconds=seconds+excluded.seconds',
                                     [(*key, value) for key, value in self.pending.items()])
            self.store.db.executemany('INSERT INTO media_activity_usage VALUES (?,?,?,?) ON CONFLICT(day,kind,key) DO UPDATE SET seconds=seconds+excluded.seconds',[(*key,seconds) for key,seconds in self.background_pending.items()])
            self.save_timer()
            self.coverage.write(); self.timer_coverage.write()
            self.sessions.write()
            if self._started_dirty: self._save('activity_started_on',self.started_on)
        self._started_dirty=False
        self.pending.clear();self.background_pending.clear()
        self.items.clear()
        self._dirty = False
        self.coverage.clear(); self.timer_coverage.clear()
        self.sessions.clear()

    def save_timer(self):
        self._save('focus_timer', {'phase':self.phase,'remaining':self.remaining,'round':self.round,
                   'continuity_token':self.continuity_token,'continuity_running':self.running or self.continuity_running})

    def usage(self, day):
        rows = {(kind, key): [name, seconds] for kind, key, name, seconds in self.store.db.execute(
            'SELECT u.kind,u.key,i.name,u.seconds FROM activity_usage u '
            'JOIN activity_items i ON i.kind=u.kind AND i.key=u.key WHERE u.day=?', (str(day),))
                if kind!='app' or not (is_idle_app(key) or self.settings.app_excluded(key))}
        for (pending_day, kind, key), seconds in self.pending.items():
            if pending_day != str(day) or kind=='app' and (is_idle_app(key) or self.settings.app_excluded(key)): continue
            row = rows.setdefault((kind, key), [self.items.get((kind, key), key), 0])
            row[1] += seconds
        return [(kind, key, name, seconds) for (kind, key), (name, seconds) in rows.items()]

    def policy(self,rules=()):
        # Keep the wire shape compatible with already paired 2.29 browser extensions.
        all_sites,sites=self.settings.site_rules(rules)
        return {'active': self.restricting, 'tracking': self.settings.tracking, 'mode': 'allowlist' if all_sites else 'blocklist',
                'allow': [], 'block': sites,
                **({'wide_block':list(self.settings.block_sites)} if any(x.startswith('budget:') for x in self.settings.block_groups) else {}),
                'remaining': math.ceil(self.remaining) if self.restricting else 0}

    def history(self, start, end, category):
        """Local statistics. All splits browser time into sites plus an unclassified remainder."""
        from .model import within, norm, blocked
        games = self.store.games()
        games_root = self.store.settings().games_root
        game_ids = {game.id for game in games}
        rules = self.store.rules()
        def is_game(path):
            if blocked(path): return False
            if rules.get(norm(path)) in game_ids: return True
            if ntpath.basename(path) in ('java.exe', 'javaw.exe') and any(game.source == 'Minecraft' for game in games):
                from .minecraft import is_runtime
                if is_runtime(path): return True
            return any(game.source != 'Kézi' and within(path, game.root) and
                       not (game.source == 'Games' and norm(game.root) == norm(games_root)
                            and norm(ntpath.dirname(path)) != norm(game.root)) for game in games)
        # Resolve each executable once per visible report, never during hidden ticks.
        rows = list(self.store.db.execute(
            'SELECT u.day,u.kind,u.key,i.name,u.seconds FROM activity_usage u '
            'JOIN activity_items i ON i.kind=u.kind AND i.key=u.key WHERE u.day>=? AND u.day<=?', (str(start), str(end))))
        rows=[row for row in rows if row[1]!='app' or not is_idle_app(row[2])]
        game_paths = {key for key in {row[2] for row in rows if row[1]=='app'} if is_game(key)}
        apps = [(day, 'activity:app:' + key, name, 'Application', seconds)
                for day, kind, key, name, seconds in rows if kind == 'app' and key not in game_paths
                and not self.settings.app_excluded(key)]
        sites = [(day, 'activity:site:' + key, name, 'Website', seconds)
                 for day, kind, key, name, seconds in rows if kind == 'site']
        if category == 'apps': return apps
        if category == 'websites': return sites
        if category != 'all': return []
        from .media_history import background_rows,combined_history
        return combined_history(apps,sites,background_rows(self.store.db,start,end))

    def close(self):
        self.flush()
