"""Per-purpose opening allowances, separate from measured activity sessions."""
import re
import uuid
from dataclasses import dataclass, replace


def defaults(t=lambda text: text, *, by_time=False):
    return {'question': str(t('Why are you opening this?')), 'allocation': 'shared', 'remember_minutes': 0, 'options': [
        {'id': uuid.uuid4().hex, 'label': str(t('For work')), 'limit': None, **({'count_time':False} if by_time else {})},
        {'id': uuid.uuid4().hex, 'label': str(t('Just checking')), 'limit': None if by_time else 2}]}


def validate(value):
    if not isinstance(value, dict) or not {'question','options'} <= set(value) or set(value)-{'question','options','allocation','remember_minutes'}:
        raise ValueError('Invalid opening choices.')
    minutes=value.get('remember_minutes',0)
    if type(minutes) is not int or not 0<=minutes<=1440:raise ValueError('Choose a repeat delay between 0 and 1440 minutes.')
    if value.get('allocation','shared') not in ('shared','activity'): raise ValueError('Choose shared or separate session allowances.')
    question, options = value['question'], value['options']
    if not isinstance(question, str) or not question.strip() or len(question) > 180 or '\0' in question:
        raise ValueError('Enter a question of up to 180 characters.')
    if not isinstance(options, list) or not 2 <= len(options) <= 8:
        raise ValueError('Add between 2 and 8 choices.')
    seen = set()
    for option in options:
        if (not isinstance(option, dict) or set(option)-{'count_time','allow_focus'} != {'id', 'label', 'limit'}
                or type(option.get('count_time', True)) is not bool or type(option.get('allow_focus',False)) is not bool):
            raise ValueError('Invalid opening choices.')
        identity, label, limit = option['id'], option['label'], option['limit']
        if (not isinstance(identity, str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}', identity) or identity in seen
                or not isinstance(label, str) or not label.strip() or len(label) > 120 or '\0' in label):
            raise ValueError('Give each choice a name of up to 120 characters.')
        if limit is not None and (type(limit) is not int or not 1 <= limit <= 10000):
            raise ValueError('Choose a session limit between 1 and 10000.')
        seen.add(identity)
    return value


def counts_time(value, choice):
    return next((o.get('count_time', True) for o in value['options'] if o['id']==choice), True)


def selective(plan, subject):
    scope = subject.partition(':')[0]
    return any(step.get('targets', {}).get(scope, {}).get('enabled', True)
               and any(not o.get('count_time', True) for o in step.get('session_choice', {}).get('options', ()))
               for step in plan.get('steps', ()))


def purpose_limit(plans,key,seconds,scope):
    """Only positive daily usage limits can defer to this budget's question."""
    return seconds>0 and selective(plans.get(key,{}),scope)


def allowance_activity(members, atom, scope, *, boundaries=()):
    """One configured member keeps one allowance, including its subdomains."""
    from .activity_identity import app_identity, site_identity
    from .website_identity import budget_site_matches
    game, app, site = atom
    if scope == 'site':
        site = site_identity(site)
        selected = [site_identity(m['value']) for m in members if m['kind']=='site' and budget_site_matches(site,m['value'],boundaries)]
        return 'site:' + (max(selected,key=len) if selected else site)
    if game and any(m['kind']=='game' and m['value']==game or m=={'kind':'category','value':'games'} for m in members):
        return 'game:' + game
    return 'app:' + app_identity(app)


@dataclass(frozen=True)
class OpeningQuestion:
    budget: str
    step: str
    day: str
    visit: str
    value: dict
    activity: str
    name: str = ''
    locked_until: float = 0  # Unix timestamp for a break, -1 for the daily allowance.

    focus_only: bool = False

    def permits(self,option):
        return not self.focus_only or option.get('allow_focus',False)

    def signature(self):
        labels=sorted(option['label'].strip() for option in self.value['options'])
        # Repeated labels can denote different choices within a single rule.
        if len(labels)!=len(set(labels)):return (self.budget,self.step)
        return (self.value['question'].strip(),tuple(labels))

    def matching(self,questions):
        signature=self.signature()
        return [self,*(q for q in questions if q is not self and q.signature()==signature)]


class ChoiceLedger:
    """A committed choice consumes one allowance, even if a click is retried."""
    def __init__(self, store):
        self.db = store.db
        self.settings = store.settings
        self.condition = lambda q: ('','')
        from .shared_choices import schema
        schema(self.db)
        self.db.execute('CREATE TABLE IF NOT EXISTS session_choices ('
                        'budget TEXT NOT NULL, step TEXT NOT NULL, day TEXT NOT NULL, '
                        'visit TEXT NOT NULL, choice TEXT NOT NULL, at REAL NOT NULL, '
                        "activity TEXT NOT NULL DEFAULT '', PRIMARY KEY(budget,step,visit))")
        if 'activity' not in {row[1] for row in self.db.execute('PRAGMA table_info(session_choices)')}:
            self.db.execute("ALTER TABLE session_choices ADD COLUMN activity TEXT NOT NULL DEFAULT ''")
        self.db.execute('CREATE INDEX IF NOT EXISTS session_choices_day ON session_choices(budget,step,day,choice)')
        self.db.execute('CREATE INDEX IF NOT EXISTS session_choices_recent ON session_choices(budget,step,day,activity,at)')
        self.cache = {};self.recent={};self.returns={}

    def recalled(self,budget,step,day,visit,value,now,activity):
        minutes=value.get('remember_minutes',0)
        if not minutes:return None
        key=(budget,step,day,activity);visit_key=(*key,visit)
        valid={option['id'] for option in value['options']}
        if self.returns.get(visit_key) in valid:return self.returns[visit_key]
        if key not in self.recent:
            if len(self.recent)>=1024:self.recent.clear()
            self.recent[key]=self.db.execute('SELECT choice,at FROM session_choices '
                'WHERE budget=? AND step=? AND day=? AND activity=? ORDER BY at DESC LIMIT 1',key).fetchone()
        row=self.recent[key]
        if row and row[0] in valid and 0<=now-row[1]<minutes*60:
            # A return during the grace window remains accepted for this visit.
            # It neither consumes another answer nor extends the original window.
            if len(self.returns)>=4096:self.returns.pop(next(iter(self.returns)))
            self.returns[visit_key]=row[0]
            return row[0]
        return None

    def counts(self, budget, step, day, activity=None):
        key = (budget, step, day, activity)
        if key not in self.cache:
            self.cache = {k: v for k, v in self.cache.items() if k[:2] != key[:2] or k[2] == day}
            self.cache[key] = dict(self.db.execute('SELECT choice,COUNT(*) FROM session_choices '
                'WHERE budget=? AND step=? AND day=?' + (' AND activity=?' if activity is not None else '') + ' GROUP BY choice',
                key if activity is not None else key[:3]))
        return self.cache[key]

    def options(self, budget, step, day, value, activity=''):
        subject=activity if value.get('allocation')=='activity' else None
        counts=dict(self.counts(budget,step,day,subject))
        from .shared_choices import peer_counts
        for choice,count in peer_counts(self.db,self.settings(),budget,step,day,subject).items():
            counts[choice]=counts.get(choice,0)+count
        return [dict(option, used=counts.get(option['id'], 0),
                     remaining=None if option['limit'] is None else max(0, option['limit']-counts.get(option['id'], 0)))
                for option in value['options']]

    def recorded(self,q):
        row=self.db.execute('SELECT choice FROM session_choices WHERE budget=? AND step=? AND visit=?',
                            (q.budget,q.step,q.visit)).fetchone()
        return row[0] if row else None

    def resolve(self, q, now):
        """A settled visit may switch purpose when its metered option enters a break."""
        answer=self.recorded(q)
        alternative=replace(q,visit=q.visit+':switch')
        switched=self.recorded(alternative)
        while switched is not None:
            q,answer=alternative,switched
            alternative=replace(q,visit=q.visit+':switch')
            switched=self.recorded(alternative)
        if answer is None:
            answer=self.recalled(q.budget,q.step,q.day,q.visit,q.value,now,q.activity)
            # A grace window can retain other answers, never a one-use unlock.
            if answer is not None:
                from .unlock_cycle import target
                if answer==target(self.settings().budget_unlocks.get(q.budget,{}),q.step):answer=None
        if answer is not None and (not any(o['id']==answer and q.permits(o) for o in q.value['options'])
                                    or q.locked_until and counts_time(q.value,answer)):
            return alternative,None
        return q,answer

    def group_options(self,questions):
        first,*others=questions
        options=self.options(first.budget,first.step,first.day,first.value,first.activity)
        gates={(q.budget,q.step):self.condition(q) for q in questions}
        excluded=set()
        def lock(option, peer, q):
            if not q.permits(peer): excluded.add(option['id'])
            target,pending=gates[q.budget,q.step]
            if target==peer['id'] and pending:option['pending']=pending
            if q.locked_until and peer.get('count_time', True):
                current = option.get('locked_until', 0)
                option['locked_until'] = -1 if -1 in (current,q.locked_until) else max(current,q.locked_until)
        for option in options: lock(option,option,first)
        for q in others:
            peers={o['label'].strip():o for o in self.options(q.budget,q.step,q.day,q.value,q.activity)}
            for option in options:
                peer=peers[option['label'].strip()]
                lock(option,peer,q)
                if peer['remaining'] is not None and (option['remaining'] is None or peer['remaining']<option['remaining']):
                    option.update((key,peer[key]) for key in ('used','limit','remaining'))
        return [o for o in options if o['id'] not in excluded]

    def choose(self,budget,step,day,visit,value,choice,now,activity=''):
        return self.choose_group([OpeningQuestion(budget,step,day,visit,value,activity)],choice,now)

    def choose_group(self,questions,choice,now):
        first=questions[0]
        for q in questions:validate(q.value)
        selected=next((o for o in first.value['options'] if o['id']==choice),None)
        if selected is None:return False
        # One click is a single transaction across all applicable allowances.
        # Check each real balance in this transaction, including on a retry.
        from .shared_choices import peer_counts
        settings=self.settings()
        rows=[]
        self.db.execute('SAVEPOINT opening_choice')
        try:
            for q in questions:
                option=selected if q is first else next(o for o in q.value['options'] if o['label'].strip()==selected['label'].strip())
                identity=option['id']
                if not q.permits(option) or q.locked_until and option.get('count_time',True):return False
                existing=self.recorded(q)
                if existing is not None:
                    if existing!=identity:return False
                    continue
                target,pending=self.condition(q)
                if target==identity and pending:return False
                if option['limit'] is not None:
                    sql='SELECT COUNT(*) FROM session_choices WHERE budget=? AND step=? AND day=? AND choice=?'
                    args=(q.budget,q.step,q.day,identity)
                    if q.value.get('allocation')=='activity':
                        sql+=' AND activity=?';args+= (q.activity,)
                    subject=q.activity if q.value.get('allocation')=='activity' else None
                    remote=peer_counts(self.db,settings,q.budget,q.step,q.day,subject)
                    if self.db.execute(sql,args).fetchone()[0]+remote.get(identity,0)>=option['limit']:return False
                rows.append((q.budget,q.step,q.day,q.visit,identity,now,q.activity))
            self.db.executemany('INSERT INTO session_choices VALUES (?,?,?,?,?,?,?)',rows)
            from .unlock_cycle import reset
            for key,step,day,_,identity,at,_ in rows:
                reset(self.db,settings,key,day,'choice:'+step+':'+identity,int(at*1000))
        except BaseException:
            self.db.execute('ROLLBACK TO opening_choice')
            raise
        finally:
            self.db.execute('RELEASE opening_choice')
        changed={r[:3] for r in rows}
        self.cache={k:v for k,v in self.cache.items() if k[:3] not in changed}
        for q in questions:self.recent.pop((q.budget,q.step,q.day,q.activity),None)
        return True


class Visits:
    """Foreground transitions create visits; showing the choice itself does not."""
    def __init__(self): self.current = {}

    def observe(self, subjects):
        self.current = {key: value for key, value in self.current.items()
                        if subjects.get(key) == value['subject']}
        for key, subject in subjects.items():
            if key not in self.current:
                self.current[key]=dict(subject=subject, token=uuid.uuid4().hex, choice=None)
        return self.current

    def clear(self): self.current.clear()
