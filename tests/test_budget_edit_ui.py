"""Actual budget editor/save integration, using disposable profiles only."""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime
import unittest
from unittest.mock import patch

import test_qt_ui as fixture
from gametime.restriction_policy import Budget
from gametime.wellbeing import target


class BudgetEditUiTests(unittest.TestCase):
    setUpClass = classmethod(fixture.QtInterfaceTests.setUpClass.__func__)
    setUp = fixture.QtInterfaceTests.setUp
    tearDown = fixture.QtInterfaceTests.tearDown
    pump = fixture.QtInterfaceTests.pump

    def test_draft_does_not_apply_and_save_retains_completed_break_interval(self):
        app = self.app
        app.open_budget(member=target('site', 'edit.example'))
        editor = app.budget_editor
        key = editor.current
        editor.minutes.setValue(120)
        editor.steps.add('break')
        editor.steps.cards[0].minutes.setValue(30)
        self.assertTrue(app.save_budgets())
        original = deepcopy(app.settings)
        runtime = app.restrictions
        wall = datetime.now().astimezone()
        now = wall.timestamp()
        budget = Budget(key, 'Fixture', 7200, 1800, (target('site', 'edit.example'),))
        runtime.state.update(wall.date().isoformat(), now-400, [budget], app.settings.restriction_plans)
        runtime.state.update(wall.date().isoformat(), now-100, [budget], app.settings.restriction_plans)
        budget = replace(budget, used=2100)
        with patch.object(runtime, 'budgets', return_value=[budget]):
            editor.show_editor(key)
            editor.steps.cards[0].break_minutes.setValue(10)
            editor.drafts.flush()
            runtime.prepare(wall)
            self.assertEqual(app.settings, original)
            self.assertEqual(self.store.settings(), original)
            self.assertEqual(runtime.state.break_remaining(key), 0)
            self.assertTrue(app.save_budgets())
            self.assertEqual(runtime.state.break_remaining(key), 0)
            self.assertEqual(next(iter(runtime.state.rows[key]['breaks'].values()))['next_at'], 3600)
            self.assertEqual(app.settings.restriction_plans[key]['steps'][0]['break_minutes'], 10)

    def test_editing_modes_keeps_widget_positions_and_saved_order(self):
        editor = self.app.budget_editor
        self.app.open_budget(member=target('site', 'order.example'))
        key = editor.current
        for minutes in (30, 5, 20):
            editor.steps.add('notify')
            editor.steps.cards[-1].minutes.setValue(minutes)
        cards = list(editor.steps.cards)
        ids = [card.value['id'] for card in cards]
        cards[0].minutes.setValue(40)
        cards[1].time_mode.setCurrentIndex(cards[1].time_mode.findData('clock'))
        cards[2].time_mode.setCurrentIndex(cards[2].time_mode.findData('sessions'))
        self.pump(.03)
        self.assertEqual(editor.steps.cards, cards)
        self.assertEqual([editor.steps.rows.indexOf(card) for card in cards], sorted(editor.steps.rows.indexOf(card) for card in cards))
        self.assertTrue(self.app.save_budgets())
        self.assertEqual([item['id'] for item in self.store.settings().restriction_plans[key]['steps']], ids)
        for language in ('hu', 'en'):
            self.app.set_language(language)
            editor.show_editor(key)
            self.assertEqual([card.value['id'] for card in editor.steps.cards], ids)
        editor.steps.remove_step(editor.steps.cards[1])
        editor.steps.add('notify')
        self.assertEqual([card.value['id'] for card in editor.steps.cards[:2]], [ids[0], ids[2]])
        self.assertEqual([card.number.text() for card in editor.steps.cards], ['1.', '2.', '3.'])

    def test_saving_one_value_keeps_other_actions_and_budgets_exactly(self):
        app = self.app
        editor = app.budget_editor
        for site in ('first.example', 'second.example'):
            app.open_budget(member=target('site', site))
            for kind, minutes in (('notify', 20), ('break', 10), ('notify', 5)):
                editor.steps.add(kind)
                editor.steps.cards[-1].minutes.setValue(minutes)
            editor.access.select([0, 2, 4])
            self.assertTrue(app.save_budgets())
        key = app.settings.wellbeing_rules[0]['id']
        for action in ('none', 'warning', 'break', 'days'):
            editor.show_editor(key)
            expected = deepcopy(app.settings)
            if action == 'warning':
                editor.steps.cards[0].minutes.setValue(25)
                expected.restriction_plans[key]['steps'][0]['offset'] = 1500
            elif action == 'break':
                editor.steps.cards[1].break_minutes.setValue(8)
                expected.restriction_plans[key]['steps'][1]['break_minutes'] = 8
            elif action == 'days':
                editor.access.select([1, 3])
                expected.budget_active_days[key] = [1, 3]
            editor.drafts.flush()
            self.assertTrue(app.save_budgets())
            self.assertEqual(self.store.settings(), expected, action)
            self.assertEqual(app.settings, expected, action)

    def test_hidden_session_draft_cannot_overwrite_selected_minutes_on_save(self):
        app = self.app
        app.open_budget(member=target('site', 'timing.example'))
        editor = app.budget_editor
        key = editor.current
        editor.steps.add('break')
        card = editor.steps.cards[0]
        card.time_mode.setCurrentIndex(card.time_mode.findData('sessions'))
        field = card.session_limit.lineEdit()
        field.setText('3'); field.setModified(True)
        card.session_limit.interpretText()
        card.time_mode.setCurrentIndex(card.time_mode.findData('usage'))
        card.minutes.setValue(1)
        editor.drafts.flush()
        self.assertTrue(app.save_budgets())
        saved = app.settings.restriction_plans[key]['steps'][0]
        self.assertEqual(saved['time_mode'], 'usage')
        self.assertEqual(saved['offset'], 60)
        editor.show_editor(key)
        self.assertEqual(editor.steps.cards[0].time_mode.currentData(), 'usage')
        self.assertEqual(editor.steps.cards[0].minutes.value(), 1)

    def test_saved_session_step_returns_to_budget_minutes_without_sort_sentinel(self):
        app = self.app
        app.open_budget(member=target('site', 'timing.example'))
        editor = app.budget_editor
        key = editor.current
        editor.minutes.setValue(30)
        editor.steps.add('break')
        card = editor.steps.cards[0]
        card.time_mode.setCurrentIndex(card.time_mode.findData('sessions'))
        self.assertTrue(app.save_budgets())
        editor.show_editor(key)
        card = editor.steps.cards[0]
        card.time_mode.setCurrentIndex(card.time_mode.findData('usage'))
        self.assertEqual(card.minutes.value(), 30)
        self.assertTrue(app.save_budgets())
        self.assertEqual(app.settings.restriction_plans[key]['steps'][0]['offset'], 1800)

    def test_hidden_minutes_do_not_change_session_or_clock_modes(self):
        from PySide6.QtCore import QTime
        app = self.app
        app.open_budget(member=target('site', 'timing.example'))
        editor = app.budget_editor
        key = editor.current
        editor.steps.add('break')
        for mode in ('sessions', 'clock'):
            card = editor.steps.cards[0]
            card.time_mode.setCurrentIndex(card.time_mode.findData('usage'))
            field = card.minutes.lineEdit()
            field.setText('7'); field.setModified(True)
            card.minutes.interpretText()
            card.time_mode.setCurrentIndex(card.time_mode.findData(mode))
            if mode == 'sessions': card.session_limit.setValue(3)
            else: card.clock_time.setTime(QTime(22, 15))
            expected = deepcopy(card.value)
            # Deferred interpretation of an inactive editor is also harmless.
            card.minutes.setValue(9)
            editor.drafts.flush()
            self.assertTrue(app.save_budgets())
            self.assertEqual(app.settings.restriction_plans[key]['steps'][0], expected)
            editor.show_editor(key)


if __name__ == '__main__':
    unittest.main()
