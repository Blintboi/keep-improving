"""Behavior and cross-device durability on disposable SQLite profiles."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from gametime.store import Store
from gametime.todos import Todos,validate
from gametime.statistics_sync import StatisticsData
from gametime.statistics_cloud import seal,unseal

DAY='2026-11-15';CODE='12'*16

class TodoTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.a=Store(Path(self.temp.name)/'a.db');self.addCleanup(self.a.close)
        self.b=Store(Path(self.temp.name)/'b.db');self.addCleanup(self.b.close)
        self.m=Todos(self.a,'');self.n=Todos(self.b,'')
    def test_child_independent_parent_cascades_and_history_contains_every_task(self):
        root=self.m.add('Plan');one=self.m.add('First',root);two=self.m.add('Second',root)
        self.m.check(one,True,DAY);self.assertFalse(self.m.items()[root]['done']);self.assertFalse(self.m.items()[two]['done'])
        self.m.check(root,True,DAY);self.assertTrue(all(i['done'] for i in self.m.items().values()))
        self.assertEqual({r['id'] for r in self.m.history()}, {root,one,two});self.assertFalse(any(r['promised'] for r in self.m.history()))
        self.m.check(one,False,DAY);self.assertTrue(self.m.items()[root]['done']);self.assertTrue(self.m.items()[two]['done'])
        self.assertEqual({r['id'] for r in self.m.history()}, {root,two})
    def test_dated_receipts_survive_rename_delete_restart_and_later_uncheck(self):
        task=self.m.add('Original');child=self.m.add('Child',task);self.m.promise(task,True,DAY);self.m.check(task,True,DAY)
        self.m.rename(task,'Renamed');self.m.check(task,False,'2026-11-16');self.m.delete(task)
        self.assertEqual(self.m.items(),{});rows=Todos(self.a,'').history(DAY,DAY)
        self.assertEqual({r['title'] for r in rows},{'Original','Child'});self.assertTrue(all(r['done'] for r in rows))
        self.assertEqual(next(r for r in rows if r['id']==child)['parent'],'Original')
    def test_unfinished_promise_is_retained_without_midnight_process(self):
        task=self.m.add('Later');self.m.promise(task,True,DAY)
        row=self.m.history()[0];self.assertEqual(row['day'],DAY);self.assertFalse(row['done']);self.assertTrue(row['promised'])
        self.m.check(task,True,'2026-11-17');self.assertEqual(len(self.m.history()),2)
        self.assertFalse(next(r for r in self.m.history() if r['day']==DAY)['done'])
    def test_duplicate_checks_do_not_count_twice_or_credit_children_on_a_later_day(self):
        root=self.m.add('Main');child=self.m.add('Child',root);self.m.check(child,True,DAY)
        self.m.check(root,True,'2026-11-16');self.m.check(root,True,'2026-11-16')
        self.assertEqual(len(self.m.history()),2);self.assertEqual(len(self.m.history('2026-11-16','2026-11-16')),1)
    def test_move_keeps_children_with_parent_and_orders_siblings(self):
        one=self.m.add('One');two=self.m.add('Two');a=self.m.add('a',one);b=self.m.add('b',one)
        self.m.move(two,-1);self.m.move(b,-1)
        self.assertEqual([i['id'] for i in self.m.ordered()],[two,one,b,a])
        with self.assertRaises(ValueError):self.m.reorder([one,b])
    def test_offline_edits_different_fields_and_tasks_converge(self):
        root=self.m.add('Original');child=self.m.add('Child',root)
        with self.b.db:self.n.merge(self.m.records())
        self.m.rename(root,'New title');self.n.check(child,True,DAY);self.n.promise(root,True,DAY)
        old=self.m.records();new=self.n.records()
        with self.a.db:self.m.merge(new)
        with self.b.db:self.n.merge(old)
        self.assertEqual(self.m.records(),self.n.records());self.assertEqual(self.m.items()[root]['title'],'New title');self.assertTrue(self.m.items()[child]['done'])
        with self.a.db:self.assertFalse(self.m.merge(new))
    def test_equal_clock_tie_is_deterministic_and_tombstones_do_not_resurrect(self):
        task=self.m.add('A');old=self.m.records()
        with self.b.db:self.n.merge(old)
        self.m.rename(task,'From A');self.n.rename(task,'From B');a,b=self.m.records(),self.n.records()
        with self.a.db:self.m.merge(b)
        with self.b.db:self.n.merge(a)
        self.assertEqual(self.m.records(),self.n.records());self.m.delete(task)
        with self.a.db:self.m.merge(old)
        self.assertEqual(self.m.items(),{})
    def test_connection_scopes_adopt_local_once_and_do_not_leak(self):
        task=self.m.add('Private');first=Todos(self.a,CODE);self.assertIn(task,first.items());self.assertFalse(self.m.items())
        other=Todos(self.a,'ab'*16);self.assertEqual(other.records(),{});self.assertIn(task,Todos(self.a,CODE).items())
    def test_encrypted_statistics_round_trip_and_legacy_peer(self):
        self.a.save_settings(replace(self.a.settings(),statistics_sync_enabled=True,statistics_sync_group=CODE))
        task=self.m.add('Shared');self.m.check(task,True,DAY)
        data=StatisticsData(self.a);snapshot=data.snapshot(CODE,'A')
        entry=dict(device=snapshot['device'],revision=str(snapshot['revision']),payload=seal(snapshot,CODE));received=unseal(entry,CODE)
        other=StatisticsData(self.b);self.assertTrue(other.ingest(received,CODE));self.assertIn(task,Todos(self.b,CODE).items())
        legacy=deepcopy(received);legacy['device']='f'*32;legacy.pop('todos');self.assertTrue(other.ingest(legacy,CODE));self.assertIn(task,Todos(self.b,CODE).items())
    def test_malformed_import_is_atomic(self):
        task=self.m.add('Safe');valid=self.m.records();bad=deepcopy(valid);next(iter(bad.values()))['clock']=True
        with self.assertRaises(ValueError):self.m.merge(bad)
        self.assertEqual(self.m.records(),valid)
        for value in ('', ' '*4, 'bad\0text', 'x'*241):
            with self.assertRaises(ValueError):self.m.rename(task,value)
    def test_configured_daily_boundary(self):
        from unittest.mock import patch
        from datetime import datetime
        self.a.save_settings(replace(self.a.settings(),budget_reset_minute=240))
        with patch('gametime.todos.datetime') as clock:
            clock.now.return_value=datetime.fromisoformat('2026-11-16T02:00:00+01:00')
            self.assertEqual(self.m.today(),DAY)
            daily=self.m.add('Daily');once=self.m.add('Once');self.m.set_daily(daily,True)
            self.m.check(daily,True);self.m.check(once,True)
            clock.now.return_value=datetime.fromisoformat('2026-11-16T03:59:59+01:00')
            self.assertTrue(self.m.items()[daily]['done'])
            clock.now.return_value=datetime.fromisoformat('2026-11-16T04:00:00+01:00')
            reopened=Todos(self.a,'');self.assertFalse(reopened.items()[daily]['done']);self.assertTrue(reopened.items()[once]['done'])
            reopened.check(daily,True);reopened.check(daily,True)
            self.assertEqual(len([r for r in reopened.history() if r['id']==daily]),2)
            snapshot=reopened.snapshot();self.assertFalse(any(k.endswith('/daily') for k in snapshot['todos']))
            from gametime.todos import snapshot_records
            with self.b.db:self.n.merge(snapshot_records(snapshot))
            self.assertTrue(self.n.items('2026-11-16')[daily]['done']);self.assertFalse(self.n.items('2026-11-17')[daily]['done'])
            reopened.set_daily(daily,False);self.assertTrue(reopened.items('2026-11-17')[daily]['done'])
            reopened.delete(daily);self.assertNotIn(daily,reopened.items());self.assertEqual(len(reopened.history()),3)

if __name__=='__main__':unittest.main()
