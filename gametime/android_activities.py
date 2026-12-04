"""Connection-scoped phone inventory, read only when opening an editor."""
import json
from .wellbeing import target
from .statistics_sync import local_group


def validate(rows):
    if not isinstance(rows,list) or len(rows)>1000:raise ValueError('Invalid phone applications.')
    seen=set()
    for row in rows:
        if (not isinstance(row,list) or len(row)!=4 or not isinstance(row[1],str)
                or not 1<=len(row[1])<=512 or any(type(v) is not bool for v in row[2:])):
            raise ValueError('Invalid phone application.')
        target('android',row[0])
        if row[0] in seen:raise ValueError('Duplicate phone application.')
        seen.add(row[0])


def items(store,settings):
    if not settings.statistics_sync_enabled or not settings.statistics_sync_group:return []
    group=local_group(settings.statistics_sync_group);names={}
    tables={r[0] for r in store.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if 'statistics_activity' in tables:
        for key,name in store.db.execute("SELECT DISTINCT item_key,name FROM statistics_activity WHERE group_id=? AND item_key LIKE 'android:%'",(group,)):
            names[key[8:]]=name
    if 'statistics_remote' in tables:
        for key,name in store.db.execute("SELECT DISTINCT game_id,name FROM statistics_remote WHERE group_id=? AND game_id LIKE 'android:%'",(group,)):
            names[key[8:]]=name
    for raw, in store.db.execute("SELECT value FROM settings WHERE key LIKE ?",('statistics_android_catalog:'+group+':%',)):
        for package,name,game,excluded in json.loads(raw):names[package]=name
    result=[]
    for package,name in names.items():
        try:result.append((target('android',package),name))
        except ValueError:continue
    return sorted(result,key=lambda item:(item[1].casefold(),item[0]['value']))
