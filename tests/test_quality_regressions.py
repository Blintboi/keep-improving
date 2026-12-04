"""Regression cases found while reviewing saves, navigation and idle work."""
from datetime import datetime,timedelta
from dataclasses import replace
import unittest
from unittest.mock import patch
from PySide6.QtWidgets import QWidget
import test_qt_ui as fixture
from gametime.tracker import Sample
from gametime.wellbeing import target
from gametime.qt_budgets import new_rule


class QualityRegressionTests(unittest.TestCase):
    setUpClass=classmethod(fixture.QtInterfaceTests.setUpClass.__func__)
    setUp=fixture.QtInterfaceTests.setUp
    tearDown=fixture.QtInterfaceTests.tearDown
    pump=fixture.QtInterfaceTests.pump

    def test_non_executable_foreground_does_not_break_tray_or_create_activity(self):
        now=datetime.now().astimezone()
        for index,path in enumerate(('System',r'C:\Windows\System32',r'relative\unknown.exe')):
            sample=Sample(now+timedelta(seconds=index),100+index,path,'fixture:unknown')
            self.app.focus_tick(sample)
            self.app.restrictions.current=sample
            self.app.update_tray()
            self.assertIsNone(self.app.wellbeing.atom(sample))
        self.app.focus_tick(replace(sample,wall=now+timedelta(seconds=3),awake=103,path=str(self.exe)))
        self.app.focus.flush()
        self.assertEqual(self.store.db.execute('SELECT SUM(seconds) FROM activity_usage').fetchone()[0],None)

    def test_budget_save_keeps_unchanged_focus_accounting_continuous(self):
        now=datetime.now().astimezone(); current=Sample(now,100,str(self.exe),'fixture:game')
        self.app.focus_tick(current); previous=self.app.focus.previous
        with patch.object(self.app.focus,'configure',wraps=self.app.focus.configure) as configure:
            self.assertTrue(self.app.save_budgets()); configure.assert_not_called()
        self.assertEqual(self.app.focus.previous,previous)
        self.app.focus_tick(replace(current,wall=now+timedelta(seconds=1),awake=101)); self.app.focus.flush()
        self.assertEqual(self.store.db.execute("SELECT SUM(seconds) FROM activity_usage WHERE kind='app'").fetchone()[0],1)

    def test_countdown_shortcut_opens_shared_settings_after_save_and_from_other_budget(self):
        self.app.open_budget(member=target('site','example.com')); editor=self.app.budget_editor; key=editor.current
        self.assertTrue(self.app.save_budgets()); self.assertIsNone(editor.current)
        for selection in (None,key):
            if selection:editor.show_editor(selection);editor.minutes.setValue(37)
            self.app.show_settings_section('countdown'); window=self.app._dialogs[-1]
            selector=next(w for w in window.findChildren(QWidget) if w.accessibleName()==self.app.t('Countdown target'))
            self.assertEqual(selector.currentData(),'shared-games')
            from gametime.qt_countdown_targets import BudgetCountdownTargets
            self.assertEqual(BudgetCountdownTargets(editor,'shared-games').rule('shared-games')['seconds'],7200)
            window.reject()
            if selection:self.assertEqual(editor.rule(key)['seconds'],37*60)

    def test_changing_general_tracking_still_applies_and_persists(self):
        self.app.activity_tracking.setChecked(False)
        with patch.object(self.app.focus,'configure',wraps=self.app.focus.configure) as configure:
            self.assertTrue(self.app.save_settings(scope='general'));configure.assert_called_once()
        import json
        self.assertFalse(self.app.focus.settings.tracking)
        saved=json.loads(self.store.db.execute("SELECT value FROM settings WHERE key='focus_config'").fetchone()[0])
        self.assertFalse(saved['tracking'])

    def test_settings_and_focus_ticks_do_not_query_or_refresh_hidden_game_library(self):
        self.app.show()
        for page in (2,4):
            self.app.switch_page(page)
            with patch.object(self.app,'render',wraps=self.app.render) as render, \
                 patch.object(self.store,'games',wraps=self.store.games) as games, \
                 patch.object(self.app,'update_tray',wraps=self.app.update_tray) as tray:
                for _ in range(3):self.app.render_tick()
                render.assert_not_called(); games.assert_not_called(); self.assertEqual(tray.call_count,3)
        self.app.switch_page(0); self.assertTrue(self.app.cards)

    def test_overlap_warning_only_checks_the_edited_budget_and_skips_closed_editor(self):
        from gametime import budget_conflicts
        rules=[new_rule('Fixture '+str(n),[target('site','shared.example')],str(n)) for n in range(20)]
        for rule in rules:rule['enabled']=True
        settings=replace(self.app.settings,wellbeing_rules=rules,game_budget_enabled=False)
        self.app.settings=self.app.catalog.settings=settings;editor=self.app.budget_editor;editor.saved(settings)
        editor.show_editor('0')
        expected={title if left=='0' else name for left,name,right,title in budget_conflicts.overlaps(editor) if '0' in (left,right)}
        with patch.object(budget_conflicts,'member_overlap',wraps=budget_conflicts.member_overlap) as compare:
            warning=budget_conflicts.warning(editor)
            self.assertEqual(compare.call_count,19)
            for name in expected:self.assertIn(name,warning)
        editor.show_list()
        with patch.object(editor,'list_rows',side_effect=AssertionError('Hidden conflict scan')):
            self.assertEqual(budget_conflicts.warning(editor),'')

    def test_game_cards_prepare_restrictions_once_but_launch_check_is_fresh(self):
        with patch.object(self.app.restrictions,'prepare',wraps=self.app.restrictions.prepare) as prepare:
            self.app.render(); self.assertEqual(prepare.call_count,1)
            prepare.reset_mock(); self.app.launch_restricted(self.games[0]); prepare.assert_called_once()

    def test_batched_launch_states_match_individual_checks_and_do_not_survive_changes(self):
        self.app.settings=self.app.catalog.settings=replace(self.app.settings,game_limits={self.games[0].id:0,self.games[1].id:0})
        self.app.catalog.overrides[self.games[1].id]=False
        batch=self.app.launch_restrictions(self.games)
        self.assertEqual(batch,{game.id:self.app.launch_restricted(game) for game in self.games})
        self.assertTrue(batch[self.games[0].id]); self.assertFalse(batch[self.games[1].id]); self.assertFalse(batch[self.games[2].id])
        self.app.settings=self.app.catalog.settings=replace(self.app.settings,game_limits={})
        self.assertFalse(self.app.launch_restricted(self.games[0]))


if __name__=='__main__': unittest.main()
