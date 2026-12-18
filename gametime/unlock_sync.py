"""Keep strict older readers compatible and share only this device's totals."""
from copy import deepcopy
from datetime import datetime,date
import math
from . import device_scopes as scopes
from .budget_unlock import local,validate_rule
from . import unlock_cycle
from .quota import budget_day,budget_minute


def export(store,settings,snapshot):
    wall=datetime.now().astimezone()
    conn=scopes.connection(settings.statistics_sync_group)
    native=dict(store.db.execute("SELECT id,native FROM device_rule_alias WHERE connection=? AND kind='budget'",(conn,)))
    unlocks={};rows=[];repeats={};cycles=[];consumption={};members=[]
    for id,record in snapshot['scoped_rules_v2']['records'].items():
        v=record.get('value') or {}
        if record['kind']!='budget' or 'unlock' not in v:continue
        unlocks[id]=deepcopy(v.pop('unlock'))
        if 'repeat' in unlocks[id]:repeats[id]=unlocks[id].pop('repeat')
        if 'consumption' in unlocks[id]:consumption[id]=unlocks[id].pop('consumption')
        key=native.get(id)
        if key not in settings.budget_unlocks or not scopes.applies(v['devices'],settings) or v['devices'].get('accounting','shared')!='shared':continue
        rule=settings.budget_unlocks[key]
        stamp=unlock_cycle.start(store,settings,key,rule,wall)
        values=local(store,settings,key,rule,wall,stamp=stamp)
        day=str(budget_day(settings,key,wall));minute=budget_minute(settings,key)
        if id in repeats and stamp:cycles.append([id,day,minute,stamp])
        if stamp and repeats.get(id,'').startswith('choice:'):
            own,latest=unlock_cycle.member_cycles(store,settings,key,rule,wall)
            # Unused members share the whole day. Only measure the distinct
            # earlier boundaries, never one query per configured site.
            spent=dict(sorted(own.items(),key=lambda item:-item[1])[:1500])
            buckets=[]
            for cutoff in [0,*sorted(set(latest.values())-{stamp},reverse=True)[:1500]]:
                totals=local(store,settings,key,rule,wall,stamp=cutoff)
                amounts={cid:v for cid,v in totals.items() if v>0}
                if amounts:buckets.append([cutoff,amounts])
            members.append([id,day,minute,spent,buckets])
        rows.extend([id,cid,day,minute,value] for cid,value in values.items() if value>0)
    snapshot['budget_unlocks']=unlocks
    snapshot['unlock_repeats']=repeats
    snapshot['unlock_consumption']=consumption
    if members:snapshot['unlock_members']=members
    if cycles:snapshot['unlock_cycles']=cycles
    if rows:snapshot['unlock_progress']=rows


def validate_members(snapshot,cycles,known,repeats):
    import re
    members=snapshot.get('unlock_members',[])
    if not isinstance(members,list) or len(members)>len(cycles) or ('unlock_members' in snapshot and 'unlock_cycles' not in snapshot):raise ValueError('Invalid member cycles.')
    allowed={key:(day,minute,stamp) for key,day,minute,stamp in cycles}
    for row in members:
        if not isinstance(row,list) or len(row)!=5:raise ValueError('Invalid member cycles.')
        key,day,minute,spent,buckets=row
        if not isinstance(key,str) or key not in allowed:raise ValueError('Invalid member cycles.')
        date_key,renewal,last=allowed.pop(key)
        if (day!=date_key or type(minute)!=int or minute!=renewal or not repeats[key].startswith('choice:')
                or not isinstance(spent,dict) or len(spent)>1500 or not isinstance(buckets,list) or len(buckets)>1501):
            raise ValueError('Invalid member cycles.')
        for subject,stamp in spent.items():
            if not isinstance(subject,str) or not re.fullmatch('[a-f0-9]{64}',subject) or type(stamp)!=int or not 0<stamp<=last:
                raise ValueError('Invalid member receipt.')
        seen=set()
        for item in buckets:
            if not isinstance(item,list) or len(item)!=2:raise ValueError('Invalid member progress.')
            stamp,amounts=item
            if type(stamp)!=int or stamp in seen or not 0<=stamp<last or not isinstance(amounts,dict):
                raise ValueError('Invalid member progress.')
            seen.add(stamp)
            for cid,value in amounts.items():
                if (key,cid) not in known or type(value) not in (int,float) or not 0<=value<=172800:
                    raise ValueError('Invalid member progress.')


def restore(payload,snapshot):
    from .device_sharing import validate
    result=deepcopy(payload);records=result['records']
    unlocks=snapshot.get('budget_unlocks')
    if not isinstance(unlocks,dict) or unlocks.keys()-records.keys():raise ValueError('Invalid unlock condition.')
    repeats=snapshot.get('unlock_repeats',{})
    if not isinstance(repeats,dict) or repeats.keys()-unlocks.keys():raise ValueError('Invalid unlock condition.')
    seen=set()
    cycles=snapshot.get('unlock_cycles',[])
    if not isinstance(cycles,list) or len(cycles)>2200:raise ValueError('Invalid unlock cycle.')
    for row in cycles:
        if not isinstance(row,list) or len(row)!=4:raise ValueError('Invalid unlock cycle.')
        key,day,minute,stamp=row
        if (not isinstance(key,str) or key not in repeats or key in seen or not isinstance(day,str)
                or date.fromisoformat(day).isoformat()!=day or type(minute)!=int or not 0<=minute<1440
                or type(stamp)!=int or not 0<stamp<4102444800000):raise ValueError('Invalid unlock cycle.')
        seen.add(key)
    consumption=snapshot.get('unlock_consumption',{})
    if not isinstance(consumption,dict) or consumption.keys()-repeats.keys():raise ValueError('Invalid unlock scope.')
    known=set()
    for id,rule in unlocks.items():
        record=records[id]
        if record['kind']!='budget' or not record['value']:raise ValueError('Invalid unlock condition.')
        if id in repeats:rule=dict(rule,repeat=repeats[id])
        if id in consumption:rule=dict(rule,consumption=consumption[id])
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
    validate_members(snapshot,cycles,known,repeats)
    return validate(result)


def accept(store,group,device,rows,snapshot=None):
    conn=scopes.connection(group)
    unlock_cycle.schema(store.db)
    store.db.execute('DELETE FROM unlock_peer WHERE connection=? AND device=?',(conn,device))
    for key,day,minute,stamp in (snapshot or {}).get('unlock_cycles',[]):
        store.db.execute('INSERT INTO unlock_peer VALUES (?,?,?,?,?,?,?)',
                         (conn,key,day,minute,snapshot['unlock_repeats'][key],device,stamp))
    store.db.execute('DELETE FROM unlock_progress WHERE connection=? AND device=?',(conn,device))
    store.db.executemany('INSERT INTO unlock_progress VALUES (?,?,?,?,?,?,?)',[(conn,device,*row) for row in rows])
    # '#' is outside the token alphabet. Keep the aggregate rows readable
    # by older versions and replace all member data with the same origin.
    for key,day,minute,spent,buckets in (snapshot or {}).get('unlock_members',[]):
        prefix=snapshot['unlock_repeats'][key]+'#'
        store.db.executemany('INSERT INTO unlock_peer VALUES (?,?,?,?,?,?,?)',
            [(conn,key,day,minute,prefix+subject,device,stamp) for subject,stamp in {'':0,**spent}.items()])
        store.db.executemany('INSERT INTO unlock_progress VALUES (?,?,?,?,?,?,?)',
            [(conn,device,key,str(stamp)+'#'+cid,day,minute,v) for stamp,amounts in buckets for cid,v in amounts.items()])
