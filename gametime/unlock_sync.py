"""Keep strict older readers compatible and share only this device's totals."""
from copy import deepcopy
from datetime import datetime,date
import math
from . import device_scopes as scopes
from .budget_unlock import local,validate_rule
from .quota import budget_day,budget_minute


def export(store,settings,snapshot):
    wall=datetime.now().astimezone()
    conn=scopes.connection(settings.statistics_sync_group)
    native=dict(store.db.execute("SELECT id,native FROM device_rule_alias WHERE connection=? AND kind='budget'",(conn,)))
    unlocks={};rows=[]
    for id,record in snapshot['scoped_rules_v2']['records'].items():
        v=record.get('value') or {}
        if record['kind']!='budget' or 'unlock' not in v:continue
        unlocks[id]=v.pop('unlock')
        key=native.get(id)
        if key not in settings.budget_unlocks or not scopes.applies(v['devices'],settings) or v['devices'].get('accounting','shared')!='shared':continue
        values=local(store,settings,key,settings.budget_unlocks[key],wall)
        day=str(budget_day(settings,key,wall));minute=budget_minute(settings,key)
        rows.extend([id,cid,day,minute,value] for cid,value in values.items() if value>0)
    snapshot['budget_unlocks']=unlocks
    if rows:snapshot['unlock_progress']=rows


def restore(payload,snapshot):
    from .device_sharing import validate
    result=deepcopy(payload);records=result['records']
    unlocks=snapshot.get('budget_unlocks')
    if not isinstance(unlocks,dict) or unlocks.keys()-records.keys():raise ValueError('Invalid unlock condition.')
    known=set()
    for id,rule in unlocks.items():
        record=records[id]
        if record['kind']!='budget' or not record['value']:raise ValueError('Invalid unlock condition.')
        validate_rule(rule)
        record['value']['unlock']=rule
        known.update((id,c['id']) for c in rule['conditions'])
    rows=snapshot.get('unlock_progress',[])
    if not isinstance(rows,list) or len(rows)>4000:raise ValueError('Invalid unlock progress.')
    seen=set()
    for row in rows:
        if not isinstance(row,list) or len(row)!=5:raise ValueError('Invalid unlock progress.')
        id,cid,day,minute,value=row
        if (not isinstance(id,str) or not isinstance(cid,str) or (id,cid) not in known
                or not isinstance(day,str) or date.fromisoformat(day).isoformat()!=day or (id,cid,day) in seen
                or type(minute) is not int or not 0<=minute<1440 or type(value) not in (int,float)
                or not math.isfinite(value) or not 0<=value<=172800):
            raise ValueError('Invalid unlock progress.')
        seen.add((id,cid,day))
    return validate(result)


def accept(store,group,device,rows):
    conn=scopes.connection(group)
    store.db.execute('DELETE FROM unlock_progress WHERE connection=? AND device=?',(conn,device))
    store.db.executemany('INSERT INTO unlock_progress VALUES (?,?,?,?,?,?,?)',[(conn,device,*row) for row in rows])
