"""Durable shared tasks and dated receipts, inside the encrypted sync envelope.

Independent field registers converge by (Lamport clock, writer). Deletions are
tombstones; receipts retain the title/parent as recorded, even after deletion.
No midnight job is needed: an unfinished dated promise becomes missed by date.
"""
from datetime import date, datetime
import json
import re
import uuid

ID = r'[0-9a-f]{32}'
TASK = re.compile(rf't/({ID})/(title|parent|order|done|deleted|daily)')
RECEIPT = re.compile(rf'([hp])/(\d{{4}}-\d{{2}}-\d{{2}})/({ID})')
MAX_RECORDS = 50000


def schema(db):
    db.execute('CREATE TABLE IF NOT EXISTS todo_registers (scope TEXT NOT NULL,key TEXT NOT NULL,clock INTEGER NOT NULL,writer TEXT NOT NULL,value TEXT NOT NULL,PRIMARY KEY(scope,key))')


def validate(records):
    if not isinstance(records, dict) or len(records) > MAX_RECORDS:
        raise ValueError('Invalid tasks.')
    for key, record in records.items():
        task = TASK.fullmatch(key) if isinstance(key, str) else None
        receipt = RECEIPT.fullmatch(key) if isinstance(key, str) else None
        if not (task or receipt) or not isinstance(record, dict) or set(record) != {'clock', 'writer', 'value'}:
            raise ValueError('Invalid tasks.')
        if type(record['clock']) is not int or not 0 < record['clock'] < 2**53 or not isinstance(record['writer'],str) or not re.fullmatch(ID, record['writer']):
            raise ValueError('Invalid tasks.')
        value = record['value']
        field = task[2] if task else ''
        if field == 'title':
            valid = isinstance(value,str) and 0 < len(value.strip()) <= 240 and '\0' not in value
        elif field == 'parent': valid = isinstance(value,str) and (not value or bool(re.fullmatch(ID,value)))
        elif field == 'order': valid = type(value) is int and 0 <= value <= 1000000
        elif field in ('done','deleted','daily'): valid = type(value) is bool
        else:
            valid = (date.fromisoformat(receipt[2]).isoformat() == receipt[2] and isinstance(value,dict)
                     and set(value) == {'title','parent','done'} and isinstance(value['title'],str)
                     and 0 < len(value['title'].strip()) <= 240 and '\0' not in value['title']
                     and isinstance(value['parent'],str) and len(value['parent']) <= 240 and '\0' not in value['parent']
                     and type(value['done']) is bool)
        if not valid: raise ValueError('Invalid tasks.')
    return records


def snapshot_records(snapshot):
    base=snapshot['todos']; daily=snapshot.get('todo_recurrence',{})
    if (not isinstance(base,dict) or not isinstance(daily,dict)
            or any(not isinstance(k,str) or not k.endswith('/daily') for k in daily)
            or any(not isinstance(k,str) or k.endswith('/daily') for k in base)):
        raise ValueError('Invalid tasks.')
    return validate({**base,**daily})


class Todos:
    def __init__(self, store, group=None):
        from .preferences_sync import identity
        from .statistics_sync import local_group
        self.store = store
        schema(store.db)
        self.writer = identity(store)
        if group is None: group = store.settings().statistics_sync_group
        self.scope = local_group(group) or 'local'
        # Adopt unpaired tasks once. A different code never receives another
        # connection's data, including its completion receipts.
        if self.scope != 'local':
            with store.db:
                store.db.execute('INSERT OR IGNORE INTO todo_registers SELECT ?,key,clock,writer,value FROM todo_registers WHERE scope=?',(self.scope,'local'))
                store.db.execute('DELETE FROM todo_registers WHERE scope=?',('local',))

    def records(self):
        return {key:dict(clock=clock,writer=writer,value=json.loads(value)) for key,clock,writer,value in
                self.store.db.execute('SELECT key,clock,writer,value FROM todo_registers WHERE scope=?',(self.scope,))}

    def write(self, changes):
        with self.store.db:
            clock = self.store.db.execute('SELECT COALESCE(MAX(clock),0)+1 FROM todo_registers WHERE scope=?',(self.scope,)).fetchone()[0]
            records = {key:dict(clock=clock,writer=self.writer,value=value) for key,value in changes.items()}
            validate(records)
            existing = self.records()
            if len(set(existing)|set(changes)) > MAX_RECORDS: raise ValueError('Task history is full.')
            self.store.db.executemany('INSERT OR REPLACE INTO todo_registers VALUES (?,?,?,?,?)',
                [(self.scope,key,clock,self.writer,json.dumps(value,ensure_ascii=False,separators=(',',':'))) for key,value in changes.items()])
        self.store.todos_revision = getattr(self.store,'todos_revision',0)+1

    def merge(self, incoming):
        validate(incoming)
        current = self.records(); changes = {}
        for key,record in incoming.items():
            old=current.get(key)
            if old is None or (record['clock'],record['writer']) > (old['clock'],old['writer']): changes[key]=record
        if len(set(current)|set(incoming)) > MAX_RECORDS: raise ValueError('Task history is full.')
        # Caller owns the import transaction.
        self.store.db.executemany('INSERT OR REPLACE INTO todo_registers VALUES (?,?,?,?,?)',
            [(self.scope,key,r['clock'],r['writer'],json.dumps(r['value'],ensure_ascii=False,separators=(',',':'))) for key,r in changes.items()])
        if changes: self.store.todos_revision = getattr(self.store,'todos_revision',0)+1
        return bool(changes)

    def snapshot(self):
        records=self.records()
        daily={key:records.pop(key) for key in list(records) if key.endswith('/daily')}
        return {'todos':records, **({'todo_recurrence':daily} if daily else {})}

    def items(self,day=None):
        items = {}
        records=self.records()
        for key,record in records.items():
            match = TASK.fullmatch(key)
            if match: items.setdefault(match[1],dict(id=match[1],title='',parent='',order=0,done=False,deleted=False,daily=False))[match[2]]=record['value']
        items = {key:item for key,item in items.items() if item['title'] and not item['deleted']}
        # Keep children of deleted parents hidden; malformed concurrent nesting
        # is projected as a root deterministically, without changing registers.
        for key,item in list(items.items()):
            parent=item['parent']
            if parent and parent not in items: del items[key]
        parents={key:item['parent'] for key,item in items.items()}
        for key,item in items.items():
            if item['parent']==key or parents.get(item['parent']): item['parent']=''
            if item['daily']:
                day=day or self.today()
                receipt=records.get(f'h/{day}/{key}')
                item['done']=bool(receipt and receipt['value']['done'])
        return items

    def ordered(self):
        items=self.items()
        ordered=lambda rows:sorted(rows,key=lambda item:(item['order'],item['id']))
        result=[]
        for root in ordered(item for item in items.values() if not item['parent']):
            result.append(root)
            result.extend(ordered(item for item in items.values() if item['parent']==root['id']))
        return result

    def today(self):
        from .quota import current_day
        return current_day(self.store.settings(),datetime.now().astimezone()).isoformat()

    def add(self, title, parent=''):
        items=self.items()
        if parent and (parent not in items or items[parent]['parent']): raise ValueError('Choose a main task.')
        identity=uuid.uuid4().hex
        order=max((i['order'] for i in items.values() if i['parent']==parent),default=-1)+1
        self.write({f't/{identity}/title':title.strip(),f't/{identity}/parent':parent,f't/{identity}/order':order,
                    f't/{identity}/done':False,f't/{identity}/deleted':False})
        return identity

    def rename(self, identity, title):
        if identity not in self.items(): raise ValueError('Task no longer exists.')
        self.write({f't/{identity}/title':title.strip()})

    def set_daily(self,identity,active):
        item=self.items().get(identity)
        if item is None: raise ValueError('Task no longer exists.')
        changes={f't/{identity}/daily':active}
        if not active: changes[f't/{identity}/done']=item['done']
        self.write(changes)

    def receipt(self,item,done,items):
        return dict(title=item['title'],parent=items.get(item['parent'],{}).get('title',''),done=bool(done))

    def check(self,identity,done,day=None):
        day=day or self.today();items=self.items(day)
        if identity not in items: raise ValueError('Task no longer exists.')
        changes={}
        for item in items.values():
            if item['id']!=identity and not (done and item['parent']==identity): continue
            # Checking an already completed child never credits another day.
            if item['done']==bool(done): continue
            changes[f't/{item["id"]}/done']=bool(done)
            changes[f'h/{day}/{item["id"]}']=self.receipt(item,done,items)
        if changes:self.write(changes)

    def promise(self,identity,active,day=None):
        items=self.items()
        if identity not in items: raise ValueError('Task no longer exists.')
        day=day or self.today();item=items[identity]
        self.write({f'p/{day}/{identity}':self.receipt(item,active,items)})

    def delete(self,identity):
        items=self.items()
        self.write({f't/{i["id"]}/deleted':True for i in items.values() if i['id']==identity or i['parent']==identity})

    def reorder(self, identities):
        items=self.items()
        if not identities:return
        parent=items[identities[0]]['parent']
        if set(identities)!={i['id'] for i in items.values() if i['parent']==parent} or len(set(identities))!=len(identities): raise ValueError('Move tasks within their list.')
        self.write({f't/{identity}/order':index for index,identity in enumerate(identities)})

    def move(self,identity,direction):
        items=self.items();parent=items[identity]['parent']
        siblings=[i['id'] for i in self.ordered() if i['parent']==parent];index=siblings.index(identity);target=index+direction
        if 0<=target<len(siblings):
            siblings[index],siblings[target]=siblings[target],siblings[index];self.reorder(siblings)

    def history(self,start='0001-01-01',end='9999-12-31'):
        rows={}
        for key,record in self.records().items():
            match=RECEIPT.fullmatch(key)
            if not match or not start<=match[2]<=end:continue
            kind,day,identity=match.groups();value=record['value']
            row=rows.setdefault((day,identity),dict(day=day,id=identity,title=value['title'],parent=value['parent'],done=False,promised=False))
            row['done' if kind=='h' else 'promised']=value['done']
            if kind=='h':row.update(title=value['title'],parent=value['parent'])
        return sorted((row for row in rows.values() if row['done'] or row['promised']),key=lambda r:(r['day'],r['parent'],r['title'],r['id']),reverse=True)
