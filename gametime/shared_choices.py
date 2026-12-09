"""Origin-only snapshots for the limited answers to opening questions."""
from datetime import date, timedelta
from hashlib import sha256
import re

from . import device_scopes as scopes
from .activity_identity import site_identity
from .quota import budget_day, budget_minute

FIELD = 'opening_counts'
MAX_ROWS = 1500
TOKEN = re.compile(r'[A-Za-z0-9_-]{1,64}')
HASH = re.compile(r'[0-9a-f]{64}')
ANDROID_FOR_SITE = {'site:facebook.com': 'com.facebook.katana',
                    'site:instagram.com': 'com.instagram.android'}


def validate(rows):
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise ValueError('Invalid opening counts')
    seen = set()
    for row in rows:
        if not isinstance(row, list) or len(row) != 7:
            raise ValueError('Invalid opening count')
        budget, step, day, minute, choice, subject, count = row
        if not (scopes.IDENTITY.fullmatch(budget) and TOKEN.fullmatch(step)
                and date.fromisoformat(day).isoformat() == day and len(day) == 10
                and type(minute) is int and 0 <= minute < 1440
                and TOKEN.fullmatch(choice) and (subject == '' or HASH.fullmatch(subject))
                and type(count) is int and 0 < count <= 2**31-1):
            raise ValueError('Invalid opening count')
        key = tuple(row[:-1])
        if key in seen:
            raise ValueError('Duplicate opening count')
        seen.add(key)


def schema(db):
    db.execute('''CREATE TABLE IF NOT EXISTS shared_opening_counts (
        connection TEXT NOT NULL, device TEXT NOT NULL, budget TEXT NOT NULL,
        step TEXT NOT NULL, day TEXT NOT NULL, minute INTEGER NOT NULL,
        choice TEXT NOT NULL, subject TEXT NOT NULL, count INTEGER NOT NULL,
        PRIMARY KEY(connection,budget,step,day,minute,device,choice,subject))''')


def accept(db, connection, device, rows):
    # The complete aggregate for this origin replaces the preceding revision.
    db.execute('DELETE FROM shared_opening_counts WHERE connection=? AND device=?', (connection,device))
    db.executemany('INSERT INTO shared_opening_counts VALUES (?,?,?,?,?,?,?,?,?)',
                   [(connection,device,*r) for r in rows])


def subject_key(activity):
    return sha256(('KeepImproving/opening-activity/v1\0'+activity).encode()).hexdigest()


def peer_subjects(settings, budget, activity):
    if activity is None:
        return ('',)
    keys = (subject_key(activity),)
    package = ANDROID_FOR_SITE.get(activity)
    if package:
        members = next((r['members'] for r in settings.wellbeing_rules if r['id'] == budget), ())
        if (dict(kind='android', value=package) in members and
                any(m['kind'] == 'site' and site_identity(m['value']) == activity[5:] for m in members)):
            return (*keys, subject_key('app:' + package))
    return keys


def shared(scope, settings):
    return bool(scope and settings.statistics_sync_enabled and scope['mode'] != 'device'
                and scope.get('accounting','shared') == 'shared' and scopes.applies(scope,settings))


def local_snapshot(db, settings):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='session_choices'").fetchone():
        return []
    connection = scopes.connection(settings.statistics_sync_group)
    rows = []
    for identity, native in db.execute("SELECT id,native FROM device_rule_alias WHERE connection=? AND kind='budget'", (connection,)):
        if not shared(settings.budget_devices.get(native),settings):
            continue
        minute = budget_minute(settings,native)
        since = str(budget_day(settings,native)-timedelta(days=1))
        for step in settings.restriction_plans.get(native,{}).get('steps',()):
            value = step.get('session_choice')
            if not value:
                continue
            activity = value.get('allocation') == 'activity'
            column = 'activity' if activity else "''"
            for option in value['options']:
                if option['limit'] is None:
                    continue
                args = (native,step['id'],since,option['id'])
                for day, subject, count in db.execute(
                    f'SELECT day,{column},COUNT(*) FROM session_choices WHERE budget=? AND step=? AND day>=? AND choice=? GROUP BY day,{column}',args
                ):
                    rows.append([identity,step['id'],day,minute,option['id'],subject_key(subject) if activity else '',count])
    # Bound optional traffic independently of accounting and rule snapshots.
    return sorted(rows,key=lambda row:(row[2],row),reverse=True)[:MAX_ROWS]


def peer_counts(db, settings, budget, step, day, activity):
    scope = settings.budget_devices.get(budget)
    if not shared(scope,settings):
        return {}
    connection = scopes.connection(settings.statistics_sync_group)
    alias = db.execute("SELECT id FROM device_rule_alias WHERE connection=? AND kind='budget' AND native=?",
                       (connection,budget)).fetchone()
    if not alias:
        return {}
    subjects = peer_subjects(settings, budget, activity)
    placeholders = ','.join('?' for _ in subjects)
    rows = db.execute(f'''SELECT device,choice,count FROM shared_opening_counts
        WHERE connection=? AND budget=? AND step=? AND day=? AND minute=? AND subject IN ({placeholders})''',
        (connection,alias[0],step,day,budget_minute(settings,budget),*subjects))
    totals = {}
    for device,choice,count in rows:
        if device != settings.scope_device and scopes.applies(scope,settings,device):
            totals[choice] = totals.get(choice,0)+count
    return totals
