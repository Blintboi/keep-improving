from dataclasses import replace
from datetime import datetime, timedelta
from types import SimpleNamespace
import unittest
import test_device_sharing as shared
import test_budget_drafts as drafts
from gametime import budget_unlock as u
from gametime.activity_sessions import record
from gametime.focus import Focus
from gametime.restriction_policy import Budget, RestrictionState
from gametime.wellbeing import target

def rule(mode='all'):
    return dict(mode=mode,conditions=[
        dict(id='a'*32,kind='rounds',amount=1,members=[]),
        dict(id='b'*32,kind='time',amount=2,members=[target('app','brave.exe'),target('site','study.example')])])


class Prerequisites(unittest.TestCase):
    setUp=shared.SharedDeviceTests.setUp
    share=shared.SharedDeviceTests.share
    transfer=shared.SharedDeviceTests.transfer

    def test_partial_round_group_overlap_and_non_midnight_reset(self):
        key='study'
        s=replace(self.a.settings(),budget_reset_overrides={key:240},budget_unlocks={key:rule()})
        wall=datetime(2026,12,16,3,59,59).astimezone()
        f=Focus(self.a)
        app=SimpleNamespace(store=self.a,settings=s,focus=f,tracker=None)
        start=(wall-timedelta(hours=5)).timestamp()
        record(self.a.db,'app',r'c:\brave.exe',start,start+75,'2026-12-15')
        record(self.a.db,'site','study.example',start,start+75,'2026-12-15')
        f.running=True;f.last_awake=0;f.remaining=60
        f.advance(59,wall-timedelta(seconds=1))
        self.assertEqual(list(u.progress(app,key,rule(),wall).values()),[0,75])
        self.assertTrue(u.locked(app,key,wall))
        f.advance(60,wall)
        self.assertTrue(u.locked(app,key,wall))
        self.assertTrue(u.fulfilled(rule('any'),u.progress(app,key,rule(),wall)))
        f.sessions.pending.append(('site','study.example',start+100,start+145,'2026-12-15'))
        self.assertFalse(u.locked(app,key,wall))
        f.flush()
        self.assertFalse(u.locked(app,key,wall))
        self.assertEqual(list(u.progress(app,key,rule(),wall+timedelta(seconds=1)).values()),[0,0])

    def test_without_cap_and_preserving_regular_restriction(self):
        runtime=RestrictionState(self.a)
        b=Budget('key','Games',float('inf'),0,(),locked='Pomodoro')
        for locked,limit,expected in [('Pomodoro',float('inf'),'cover'),('',float('inf'),''),('',0,'cover')]:
            runtime.update('2026-12-16',1000,[replace(b,locked=locked,limit=limit)],{})
            for subject in ['app:game.exe','site:app.example']:
                self.assertEqual(runtime.action('key',subject),expected)
                self.assertFalse(runtime.allowance(['key'],subject))
        runtime.update('2026-12-16',1000,[],{})
        self.assertFalse(runtime.action('key','app:game.exe'))

    def test_progress_snapshot_origin_only_legacy_shape_and_removal(self):
        self.share()
        key='shared-games'
        now=datetime.now().astimezone()
        self.a.save_settings(replace(self.a.settings(),budget_unlocks={key:rule('any')}))
        with self.a.db:self.a.db.execute('INSERT INTO focus_finished VALUES (?)',(now.timestamp(),))
        snap=self.transfer(0,1)
        for field in ('scoped_rules','scoped_rules_v2'):
            self.assertTrue(all('unlock' not in r['value'] for r in snap[field]['records'].values() if r['value']))
        self.assertEqual(len(snap['unlock_progress']),1)
        self.assertTrue(self.b.settings().budget_unlocks)
        native=next(iter(self.b.settings().budget_unlocks))
        app=SimpleNamespace(store=self.b,settings=self.b.settings(),focus=None,tracker=None)
        self.assertFalse(u.locked(app,native,now))
        self.assertNotIn('unlock_progress',self.transfer(1,0))
        self.b.save_settings(replace(self.b.settings(),budget_unlocks={}))
        self.transfer(1,0)
        self.assertEqual(self.a.settings().budget_unlocks,{})

    def test_invalid_rules(self):
        for bad in [rule('invalid'),dict(mode='all',conditions=[])]:
            with self.assertRaises(ValueError):u.validate_rule(bad)
        for field,value in [('amount',0),('amount',False),('amount',1441),('members',[]),('id','a'*32)]:
            bad=rule();bad['conditions'][1][field]=value
            with self.assertRaises(ValueError):u.validate_rule(bad)


class UnlockEditorTests(unittest.TestCase):
    setUpClass=classmethod(drafts.BudgetDraftTests.setUpClass.__func__)
    setUp=drafts.BudgetDraftTests.setUp
    tearDown=drafts.BudgetDraftTests.tearDown
    pump=drafts.BudgetDraftTests.pump
    restart=drafts.BudgetDraftTests.restart

    def test_draft_restart_save_reopen_and_cancel(self):
        self.app.open_budget(member=target('site','locked.example'))
        e=self.app.budget_editor;key=e.current
        e.unlock.new(1);e.unlock.append('time',[target('site','study.example')]);e.unlock.change_mode(1)
        self.app.budget_back.click()
        self.assertFalse(self.store.settings().budget_unlocks)
        self.restart()
        self.app.open_budget();e=self.app.budget_editor;e.show_editor(key)
        self.assertEqual(e.unlock.mode.currentData(),'any')
        self.app.save_budgets();self.assertFalse(self.app.budget_error.text())
        saved=self.store.settings().budget_unlocks[key]
        self.assertEqual(len(saved['conditions']),2)
        self.app.open_budget();e.show_editor(key)
        e.unlock.new(1);e.cancel_edit()
        self.assertEqual(self.store.settings().budget_unlocks[key],saved)
        self.app.restrictions.prepare(datetime.now().astimezone())
        policy=self.app.restrictions.browser_policy({'active':False})
        entry=next(r for r in policy['restrictions'] if r['key']==key)
        self.assertIn('Pomodoro',entry['name']);self.assertEqual(entry['minutes'],0)
