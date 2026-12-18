"""Synthetic cross-runtime fixtures; never reads or contacts a user's profile/service."""
from pathlib import Path
import argparse
import json
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gametime.statistics_cloud import keys, seal, unseal
from gametime.statistics_sync import validate_snapshot
from gametime.statistics_sync import StatisticsData
from gametime.store import Store

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--generate', action='store_true')
    parser.add_argument('--build-dir', type=Path, default=ROOT / 'android/app/build')
    args = parser.parse_args()
    if args.generate:
        code = '1' * 32
        snapshot = dict(format='GameTimeMonitor.statistics.v1', group=code,
                        device='a' * 32, name='Kísérleti számítógép', started='2026-11-01',
                        revision=1793700000000000001,
                        rows=[['2026-11-03', 'steam:fixture', 'Próbajáték', 'Steam', 600]],
                        activity_started='2026-11-01',
                        activity=[['2026-11-03', 'app', r'c:\apps\brave.exe', 'Brave', 1200],
                                  ['2026-11-03', 'site', 'example.test', 'example.test', 1500]])
        entry = dict(device=snapshot['device'], revision=str(snapshot['revision']), payload=seal(snapshot, code))
        target = ROOT / 'android/app/src/test/resources/interop.json'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(dict(code=code, authorization=keys(code)[1], entry=entry)), encoding='utf-8')
        print('Generated synthetic desktop fixture')
    else:
        from gametime.todos import Todos,snapshot_records
        tasks=json.loads((args.build_dir/'todo-interop.json').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as directory:
            store=Store(Path(directory)/'todos.sqlite3')
            try:
                model=Todos(store,'')
                with store.db:model.merge(snapshot_records(tasks))
                assert model.history()==tasks['history']
                assert len(model.items())==3 and all(item['done'] for item in model.items('2026-11-16').values())
                daily=[item for item in model.items('2026-11-17').values() if item['daily']]
                assert len(daily)==1 and not daily[0]['done']
                assert len(model.history('2026-11-15','2026-11-15'))==2
                assert len(model.history('2026-11-16','2026-11-16'))==2
            finally:store.close()
        print('Python/Android task field registers, cascades and dated history interoperate')
        value=json.loads((args.build_dir/'sessions-phone-export.json').read_text(encoding='utf-8'))
        snapshot=unseal(value['entry'],value['code']);validate_snapshot(snapshot,value['code'])
        assert sum(row[3] for row in snapshot['sessions']['rows'])==2
        with tempfile.TemporaryDirectory() as directory:
            store=Store(Path(directory)/'sessions.sqlite3')
            try:
                data=StatisticsData(store);assert data.ingest(snapshot,value['code'])
                assert data.session_data(value['code'])[snapshot['device']]==snapshot['sessions']
                assert data.snapshot(value['code'],'Desktop')['sessions']['rows']==[]
            finally:store.close()
        print('Encrypted Android session counts imported without echoing remote counts')
        from gametime.shared_choices import subject_key
        value=json.loads((args.build_dir/'opening-counts-phone-export.json').read_text(encoding='utf-8'))
        opening=unseal(value['entry'],value['code'])
        [row]=opening['opening_counts']
        assert row[0]=='d'*32 and row[1]=='why' and row[3:]==[0,'checking',subject_key('site:example.com'),1]
        with tempfile.TemporaryDirectory() as directory:
            store=Store(Path(directory)/'opening.sqlite3')
            try:
                assert StatisticsData(store).ingest(opening,value['code'])
                assert [tuple(x) for x in store.db.execute('SELECT choice,subject,count FROM shared_opening_counts')]==[tuple(row[4:])]
            finally:store.close()
        print('Encrypted Android opening counts accepted with matching portable step and configured-site identity')
        value = json.loads((args.build_dir / 'interop-export.json').read_text(encoding='utf-8'))
        snapshot = unseal(value['entry'], value['code'])
        validate_snapshot(snapshot, value['code'])
        assert snapshot['name'] == 'Android próba'
        print('Desktop accepted the Android-encrypted snapshot; exact 64-bit revision and Unicode preserved')
        value = json.loads((args.build_dir / 'phone-export.json').read_text(encoding='utf-8'))
        phone = unseal(value['entry'], value['code'])
        with tempfile.TemporaryDirectory() as directory:
            store = Store(Path(directory) / 'desktop.sqlite3')
            try:
                statistics = StatisticsData(store)
                assert statistics.ingest(phone, value['code'])
                assert not statistics.ingest(phone, value['code'])
                rows = statistics.activity_history_by_computer('0001-01-01', '9999-12-31', value['code'], 'all', 'all')
                assert sum(row[4] for row in rows) == 3600
                assert statistics.snapshot(value['code'], 'PC')['rows'] == []
            finally:
                store.close()
        print('Desktop imported the real Android phone store exactly once; imported history was not re-exported')
        brave=json.loads((args.build_dir/'brave-totals-phone-export.json').read_text(encoding='utf-8'))
        opted_out=json.loads((args.build_dir/'brave-totals-phone-disabled.json').read_text(encoding='utf-8'))
        phone_stats=unseal(brave['entry'],brave['code'])
        without_sites=unseal(opted_out['entry'],brave['code'])
        with tempfile.TemporaryDirectory() as directory:
            store=Store(Path(directory)/'brave.sqlite3')
            try:
                data=StatisticsData(store)
                assert data.ingest(phone_stats,brave['code'])
                day=phone_stats['activity'][0][0]
                rows=data.activity_history_by_computer(day,day,brave['code'],phone_stats['device'],'websites')
                assert len(rows)==1 and rows[0][1]=='activity:site:example.com' and rows[0][4]==6
                assert not data.snapshot(brave['code'],'Desktop').get('activity',[])
                assert data.ingest(without_sites,brave['code'])
                assert not data.activity_history_by_computer(day,day,brave['code'],phone_stats['device'],'websites')
            finally:
                store.close()
        print('Desktop shows a phone daily website total; opt-out removes it on next sync')
        value=json.loads((args.build_dir/'shared-phone-export.json').read_text(encoding='utf-8'))
        phone=unseal(value['entry'],value['code'])
        from dataclasses import replace
        from gametime import device_sharing
        cycle=json.loads((args.build_dir/'unlock-cycle-phone.json').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as directory:
            store=Store(Path(directory)/'cycles.sqlite3')
            try:
                group=cycle['group']
                store.save_settings(replace(store.settings(),statistics_sync_enabled=True,statistics_sync_group=group))
                data=StatisticsData(store)
                assert data.ingest(cycle,group)
                device_sharing.apply(store)
                echoed=data.snapshot(group,'Desktop')
                assert echoed['unlock_repeats']==cycle['unlock_repeats']=={'c'*32:'break'}
                assert echoed['unlock_cycles']==cycle['unlock_cycles']
                assert 'repeat' not in echoed['budget_unlocks']['c'*32]
                assert not echoed.get('unlock_progress')
            finally:store.close()
        print('Desktop preserved the Android reset boundary and did not recount prior progress')
        members=json.loads((args.build_dir/'unlock-members-phone.json').read_text(encoding='utf-8'))
        from datetime import datetime
        from types import SimpleNamespace
        from gametime import budget_unlock
        with tempfile.TemporaryDirectory() as directory:
            store=Store(Path(directory)/'members.sqlite3')
            try:
                group=members['group']
                store.save_settings(replace(store.settings(),statistics_sync_enabled=True,statistics_sync_group=group))
                data=StatisticsData(store)
                assert data.ingest(members,group)
                device_sharing.apply(store)
                s=store.settings()
                key,rule=next(iter(s.budget_unlocks.items()))
                assert rule['consumption']=='activity'
                app=SimpleNamespace(store=store,settings=s,focus=None,tracker=None)
                now=datetime.fromtimestamp(members['unlock_cycles'][0][3]/1000).astimezone()
                for site,rounds in (('search.google.com',0),('studio.youtube.com',1)):
                    assert budget_unlock.progress(app,key,rule,now,activity='site:'+site)['a'*32]==rounds
                echoed=data.snapshot(group,'Desktop')
                assert echoed['unlock_consumption']==members['unlock_consumption']
                assert not echoed['unlock_members'][0][3]
                assert not echoed['unlock_members'][0][4]
            finally:store.close()
        print('Desktop kept Android unlocks separate without echoing receipts or progress')
        phone_timing=json.loads((args.build_dir/'choice-time-phone.json').read_text(encoding='utf-8'))
        code=phone_timing['group']
        with tempfile.TemporaryDirectory() as directory:
            store=Store(Path(directory)/'choice-time.sqlite3')
            try:
                store.save_settings(replace(store.settings(),statistics_sync_enabled=True,statistics_sync_group=code))
                data=StatisticsData(store)
                assert data.ingest(phone_timing,code)
                device_sharing.apply(store)
                echoed=data.snapshot(code,'Desktop')
                assert echoed['choice_time']==phone_timing['choice_time']=={'c'*32:{'why':['work']}}
                options=echoed['scoped_rules_v2']['records']['c'*32]['value']['plan']['steps'][0]['session_choice']['options']
                assert all('count_time' not in option for option in options)
            finally:store.close()
        print('Android and desktop preserve unmetered answers and the previous shared-plan wire format')
        with tempfile.TemporaryDirectory() as directory:
            store=Store(Path(directory)/'shared.sqlite3')
            try:
                store.save_settings(replace(store.settings(),statistics_sync_enabled=True,statistics_sync_group=value['code']))
                data=StatisticsData(store);assert data.ingest(phone,value['code']);assert not data.ingest(phone,value['code'])
                device_sharing.apply(store)
                assert len(store.settings().wellbeing_rules)==1
                assert len(store.settings().device_groups)==1
                assert phone['scoped_rules']['usage'][0][3]==300
                assert data.snapshot(value['code'],'PC')['scoped_rules']['usage']==[]
            finally:store.close()
        print('Desktop accepted Android shared rules and groups; remote usage was not echoed or duplicated')
        from gametime.restriction_policy import validate_plans
        plan=json.loads((args.build_dir/'shared-plan-export.json').read_text(encoding='utf-8'))
        validate_plans({'phone':plan})
        assert plan['steps'][0]['offset']==120
        print('Desktop accepted phone-edited common action plan with platform options preserved')
        from gametime import companion_commands
        from gametime.focus import Focus
        from datetime import date
        exported=json.loads((args.build_dir/'app-tracking-phone-export.json').read_text(encoding='utf-8'))
        code=exported['code']
        phone=unseal(exported['entry'],code)
        with tempfile.TemporaryDirectory() as directory:
            store=Store(Path(directory)/'app-tracking.sqlite3')
            try:
                store.save_settings(replace(store.settings(),statistics_sync_enabled=True,statistics_sync_group=code))
                focus=Focus(store)
                pc=StatisticsData(store,focus)
                day=date.today().isoformat()
                with store.db:
                    store.db.execute("INSERT OR REPLACE INTO settings VALUES ('statistics_device_id',?)",('b'*32,))
                    store.db.execute("INSERT INTO activity_items VALUES ('app',?,?)",(r'c:\fixture\reader.exe','Reader'))
                    store.db.execute("INSERT INTO activity_usage VALUES (?,'app',?,60)",(day,r'c:\fixture\reader.exe'))
                assert pc.ingest(phone,code)
                assert companion_commands.apply_pending(store,code,focus)
                assert not focus.history(day,day,'apps')
                assert store.db.execute('SELECT SUM(seconds) FROM activity_usage').fetchone()[0]==60
                assert not pc.ingest(phone,code) and not companion_commands.apply_pending(store,code,focus)
                [result]=pc.snapshot(code,'PC')['companion']['command_results']
                assert result['status']=='applied' and result['origin']==phone['device']
            finally:store.close()
        print('Encrypted request from the Android editor changed only the intended PC application; replay did not delete history')

if __name__ == '__main__':
    main()
