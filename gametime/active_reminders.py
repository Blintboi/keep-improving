"""Local time at this computer, independent of applications and budget membership."""
from datetime import date
import json
import uuid
from .idle_tracking import timeout

KEY='active_pc_reminders_v1'


class ActiveReminders:
    """Track only enabled rules. Use the same input/media sample as the tracker."""
    def __init__(self,store,day):
        self.store=store
        self.day=day
        self.weekday=date.fromisoformat(day).weekday()
        self.previous=None
        self.saved_at=None
        self.elapsed={}
        self.sessions={}
        row=store.db.execute('SELECT value FROM settings WHERE key=?',(KEY,)).fetchone()
        if row:
            try:
                data=json.loads(row[0])
                if data['day']==day:
                    self.elapsed={k:float(v) for k,v in data['elapsed'].items() if 0<=v<=90000}
                    # 2.50.30 used one session for the entire computer.
                    self.sessions={key:data.get('sessions',{}).get(key,data.get('session')) for key in self.elapsed}
                    if not all(isinstance(value,str) and value for value in self.sessions.values()):raise ValueError()
                    self.saved_at=float(data['at'])
            except (KeyError,ValueError,TypeError,AttributeError):
                self.elapsed={}

    def flush(self):
        if self.previous is None:return
        self.saved_at=self.previous.wall.timestamp()
        data=dict(day=self.day,sessions={k:self.sessions[k] for k in self.elapsed},at=self.saved_at,elapsed=self.elapsed)
        with self.store.db:
            self.store.db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',(KEY,json.dumps(data)))

    def advance(self,settings,rules,current,foreground=None):
        seconds=timeout(settings)
        now=current.wall.timestamp()
        previous=self.previous
        self.previous=current
        if not current.interactive or seconds and current.idle_seconds>=seconds:
            if self.elapsed:
                self.elapsed.clear()
                self.flush()
            return {}

        reset=False
        delta=0
        if previous is not None:
            wall=now-previous.wall.timestamp()
            awake=current.awake-previous.awake
            # A suspended PC, a long gap or a clock adjustment cannot earn time.
            if (not previous.interactive or awake<0 or abs(wall-awake)>2 or
                    seconds and wall+previous.idle_seconds-current.idle_seconds>=seconds):
                reset=True
            elif 0<awake<=5:
                delta=awake
        elif self.saved_at is not None and not 0<=now-self.saved_at<(seconds or 300):
            reset=True

        before={} if reset else self.elapsed
        sessions=self.sessions
        self.elapsed={}
        self.sessions={}
        due={}
        for ident,rule in rules.items():
            if self.weekday not in rule['days']:continue
            if rule.get('away') and foreground:
                from .wellbeing import applies
                if applies(rule['away'],foreground,boundaries=settings.budget_site_boundaries):
                    # Dropping just this rule clears pending alerts and starts a
                    # fresh interval on return, even if media is still playing.
                    continue
            self.sessions[ident]=sessions[ident] if ident in before else uuid.uuid4().hex
            duration=rule['active_minutes']*60
            elapsed=before[ident]+delta if ident in before else 0
            self.elapsed[ident]=elapsed
            number=int(elapsed//duration)
            if number:
                key='scheduled:'+ident+':active'
                if rule['repeat']:key+=':'+self.sessions[ident]+':'+str(duration)+':'+str(number)
                due[ident]=key
        if (reset or before.keys()!=self.elapsed.keys()
                or self.elapsed and (self.saved_at is None or now-self.saved_at>=30)):
            self.flush()
        return due


def countdowns(app,wall,*,active=False):
    """Project the scheduler's last sample without advancing or persisting it."""
    timer=getattr(app,'_active_reminders',None)
    if not timer or not timer.elapsed or app._notification_rule_source is not app.settings:
        return []
    from .quota import current_day
    from .timer_view import TimerView
    if timer.day!=current_day(app.settings,wall).isoformat():return []
    waiting={item['id'] for _,item in app._scheduled_pending if item['trigger']=='active_pc'}
    events=[]
    for ident,elapsed in timer.elapsed.items():
        rule=app._active_rules[ident]
        key='scheduled:'+ident
        if not rule['repeat'] and key+':active' in app._scheduled_delivered:continue
        interval=rule['active_minutes']*60
        remaining=0 if ident in waiting else interval-elapsed%interval
        events.append(TimerView(key,rule['title'],'reminder',remaining,active=active))
    return events


def foreground_activity(app,current):
    """Reuse the focused tab observation. Background tabs and audio cannot match."""
    kinds=app._reminder_away_kinds
    if not kinds or not current.interactive or not current.path:return None
    from .activity_identity import app_identity
    from .focus import BROWSERS,BROWSER_IDLE
    name=app_identity(current.path)
    site=''
    if 'site' in kinds and name in BROWSERS and app.browser_bridge:
        site=app.browser_bridge.website(current.path)
        if site==BROWSER_IDLE:site=''
    game=app.catalog.resolve(current.path) if 'game' in kinds else None
    return (game.id if game else '',name,site)


def advance(app,current,day):
    timer=getattr(app,'_active_reminders',None)
    if not app._active_rules:
        if timer is not None:
            timer.elapsed.clear()
            timer.flush()
            app._active_reminders=None
        return {}
    if timer is None or timer.day!=day:
        timer=app._active_reminders=ActiveReminders(app.store,day)
    return timer.advance(app.settings,app._active_rules,current,foreground_activity(app,current))
