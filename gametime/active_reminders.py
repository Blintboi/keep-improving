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
        self.session=uuid.uuid4().hex
        row=store.db.execute('SELECT value FROM settings WHERE key=?',(KEY,)).fetchone()
        if row:
            try:
                data=json.loads(row[0])
                if data['day']==day:
                    self.elapsed={k:float(v) for k,v in data['elapsed'].items() if 0<=v<=90000}
                    self.session=data['session']
                    self.saved_at=float(data['at'])
            except (KeyError,ValueError,TypeError,AttributeError):
                self.elapsed={}

    def flush(self):
        if self.previous is None:return
        self.saved_at=self.previous.wall.timestamp()
        data=dict(day=self.day,session=self.session,at=self.saved_at,elapsed=self.elapsed)
        with self.store.db:
            self.store.db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',(KEY,json.dumps(data)))

    def advance(self,settings,rules,current):
        seconds=timeout(settings)
        now=current.wall.timestamp()
        previous=self.previous
        self.previous=current
        if not current.interactive or seconds and current.idle_seconds>=seconds:
            if self.elapsed:
                self.elapsed.clear()
                self.session=uuid.uuid4().hex
                self.flush()
            return {}

        delta=0
        if previous is not None:
            wall=now-previous.wall.timestamp()
            awake=current.awake-previous.awake
            # A suspended PC, a long gap or a clock adjustment cannot earn time.
            if (not previous.interactive or awake<0 or abs(wall-awake)>2 or
                    seconds and wall+previous.idle_seconds-current.idle_seconds>=seconds):
                self.elapsed.clear()
                self.session=uuid.uuid4().hex
            elif 0<awake<=5:
                delta=awake
        elif self.saved_at is not None and not 0<=now-self.saved_at<(seconds or 300):
            self.elapsed.clear()
            self.session=uuid.uuid4().hex

        before=self.elapsed
        self.elapsed={}
        due={}
        for ident,rule in rules.items():
            if self.weekday not in rule['days']:continue
            duration=rule['active_minutes']*60
            elapsed=before[ident]+delta if ident in before else 0
            self.elapsed[ident]=elapsed
            number=int(elapsed//duration)
            if number:
                key='scheduled:'+ident+':active'
                if rule['repeat']:key+=':'+self.session+':'+str(duration)+':'+str(number)
                due[ident]=key
        if self.saved_at is None or now-self.saved_at>=30 or before.keys()!=self.elapsed.keys():
            self.flush()
        return due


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
    return timer.advance(app.settings,app._active_rules,current)
