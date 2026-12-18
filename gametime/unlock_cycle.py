"""Durable lower bounds for repeatable prerequisites, independent of daily usage."""
import re
from . import device_scopes as scopes
from .quota import budget_day,budget_minute


def valid(value):
    return isinstance(value,str) and (value=='break' or
        bool(re.fullmatch(r'choice:[a-zA-Z0-9_-]{1,64}:[a-zA-Z0-9_-]{1,64}',value)))


def schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS unlock_cycle (
        budget TEXT,day TEXT,minute INTEGER,reason TEXT,stamp INTEGER NOT NULL,
        PRIMARY KEY(budget,day,minute,reason))""")
    db.execute("""CREATE TABLE IF NOT EXISTS unlock_peer (
        connection TEXT,id TEXT,day TEXT,minute INTEGER,reason TEXT,device TEXT,stamp INTEGER NOT NULL,
        PRIMARY KEY(connection,id,day,minute,reason,device))""")


def reset(db,settings,key,day,reason,stamp):
    rule=settings.budget_unlocks.get(key,{})
    if rule.get('repeat')!=reason:return
    schema(db)
    db.execute("""INSERT INTO unlock_cycle VALUES (?,?,?,?,?)
          ON CONFLICT(budget,day,minute,reason) DO UPDATE SET stamp=max(stamp,excluded.stamp)""",
          (key,day,budget_minute(settings,key),reason,stamp))


def start(store,s,key,rule,wall):
    """Use the newest reset in the selected device scope. Never add stale totals."""
    reason=rule.get('repeat')
    if not reason:return 0
    day=str(budget_day(s,key,wall));minute=budget_minute(s,key)
    db=store.db
    if not getattr(store,'_cycle_schema',False):
        schema(db);store._cycle_schema=True
    row=db.execute('SELECT stamp FROM unlock_cycle WHERE budget=? AND day=? AND minute=? AND reason=?',
                   (key,day,minute,reason)).fetchone()
    stamp=row[0] if row else 0
    scope=s.budget_devices.get(key)
    if scope and scope.get('accounting','shared')=='shared' and s.statistics_sync_enabled and s.statistics_sync_group:
        conn=scopes.connection(s.statistics_sync_group)
        from .device_sharing import schema as shared_schema
        shared_schema(store)
        for device,value in db.execute("""SELECT p.device,p.stamp FROM unlock_peer p JOIN device_rule_alias a
            ON p.connection=a.connection AND p.id=a.id WHERE a.connection=? AND a.kind='budget'
            AND a.native=? AND p.day=? AND p.minute=? AND p.reason=?""",(conn,key,day,minute,reason)):
            if device!=s.scope_device and scopes.applies(scope,s,device):stamp=max(stamp,value)
    return stamp


def separate(rule,spec):
    return rule.get('consumption',spec.get('allocation','shared'))=='activity'


def member_cycles(store,s,key,rule,wall):
    """Recover the current day's member boundaries from existing choice receipts.

    Keep the global cutoff for shared mode and old readers. Each origin sends
    only its own receipts, with progress measured at every known cutoff.
    """
    from .shared_choices import subject_key
    reason=rule['repeat']
    _,step,option=reason.split(':')
    day=str(budget_day(s,key,wall));minute=budget_minute(s,key)
    db=store.db
    own={}
    row=db.execute('SELECT stamp FROM unlock_cycle WHERE budget=? AND day=? AND minute=? AND reason=?',
                   (key,day,minute,reason)).fetchone()
    if row and db.execute("SELECT 1 FROM sqlite_master WHERE name='session_choices'").fetchone():
        for activity,at in db.execute("""SELECT activity,MAX(at) FROM session_choices
            WHERE budget=? AND step=? AND day=? AND choice=? AND at<? GROUP BY activity""",
            (key,step,day,option,(row[0]+1)/1000)):
            if activity:own[subject_key(activity)]=int(at*1000)
    latest=own.copy()
    scope=s.budget_devices.get(key)
    if scope and scope.get('accounting','shared')=='shared' and s.statistics_sync_enabled and s.statistics_sync_group:
        conn=scopes.connection(s.statistics_sync_group)
        args=(conn,key,day,minute)
        # A legacy peer can echo our global cutoff. It is not evidence that
        # the peer spent the same credit on every other site.
        peers={}
        for device,label,stamp in db.execute("""SELECT p.device,p.reason,p.stamp FROM unlock_peer p
            JOIN device_rule_alias a ON p.connection=a.connection AND p.id=a.id
            WHERE a.connection=? AND a.kind='budget' AND a.native=? AND p.day=? AND p.minute=?""",args):
            if device==s.scope_device or not scopes.applies(scope,s,device):continue
            base,sep,subject=label.partition('#')
            if base!=reason:continue
            if sep and subject:latest[subject]=max(latest.get(subject,0),stamp)
            elif sep:peers[device]=None
            elif device not in peers:peers[device]=stamp
        for device,stamp in peers.items():
            if not stamp:continue
            subjects=db.execute("""SELECT p.subject FROM shared_opening_counts p
                JOIN device_rule_alias a ON p.connection=a.connection AND p.budget=a.id
                WHERE a.connection=? AND a.kind='budget' AND a.native=? AND p.day=? AND p.minute=?
                AND p.device=? AND p.step=? AND p.choice=? AND p.subject<>''""",(*args,device,step,option))
            for (subject,) in subjects:latest[subject]=max(latest.get(subject,0),stamp)
    return own,latest


def target(rule,step):
    prefix='choice:'+step+':'
    value=rule.get('repeat','')
    return value[len(prefix):] if value.startswith(prefix) else ''


def choice_pending(app,q,wall):
    from .budget_unlock import progress,message,member_label
    rule=app.settings.budget_unlocks.get(q.budget,{})
    choice=target(rule,q.step)
    if not choice:return '', ''
    activity=q.activity if separate(rule,q.value) else None
    return choice,message(rule,progress(app,q.budget,rule,wall,activity=activity),app.settings.language=='hu',lambda m:member_label(app,m))
