"""Editing a saved plan must not erase elapsed break/save intervals."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from gametime.store import Store
from gametime.restriction_policy import Budget, RestrictionState, new_plan, step


class BudgetEditRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.temp.name) / 'usage.sqlite3')
        self.engine = RestrictionState(self.store)
        self.item = step('break', 1800, identity='pause', break_mode='cover', break_minutes=5)
        self.plan = new_plan()
        self.plan['steps'] = [self.item]
        self.budget = Budget('fixture', 'Fixture', 7200, 0, ())

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def update(self, used, now, sessions=0):
        self.budget = replace(self.budget, used=used, sessions=sessions)
        self.engine.update('2026-11-17', now, [self.budget], {'fixture': deepcopy(self.plan)})

    def completed_break(self):
        self.update(1800, 1000)
        self.update(1800, 1300)
        self.update(2100, 1400)
        self.assertEqual(self.engine.break_remaining('fixture'), 0)

    def test_break_length_edit_preserves_next_interval_through_restart(self):
        self.completed_break()
        self.item['break_minutes'] = 10
        self.engine = RestrictionState(self.store)
        self.update(2100, 1401)
        self.assertEqual(self.engine.break_remaining('fixture'), 0)
        self.update(3599, 1500)
        self.assertEqual(self.engine.break_remaining('fixture'), 0)
        self.update(3600, 1501)
        self.assertEqual(self.engine.break_remaining('fixture'), 600)

    def test_interval_edit_counts_from_last_completed_break(self):
        self.completed_break()
        self.item['offset'] = 1200
        self.update(2100, 1401)
        self.assertEqual(self.engine.break_remaining('fixture'), 0)
        self.update(2999, 1500)
        self.assertEqual(self.engine.break_remaining('fixture'), 0)
        self.update(3000, 1501)
        self.assertEqual(self.engine.break_remaining('fixture'), 300)

    def test_active_break_edit_keeps_its_original_end(self):
        self.update(1800, 1000)
        self.item.update(break_minutes=10, break_mode='minimize', offset=1200)
        self.update(1800, 1100)
        self.assertEqual(self.engine.break_remaining('fixture'), 200)
        self.update(1800, 1300)
        self.assertEqual(self.engine.break_remaining('fixture'), 0)
        self.assertEqual(self.engine.rows['fixture']['breaks']['pause']['next_at'], 3000)

    def test_target_options_keep_existing_interval(self):
        self.completed_break()
        self.item['targets'] = {'app': {'enabled': False}, 'site': {'break_minutes': 10}}
        self.update(2100, 1401)
        self.assertEqual(self.engine.break_remaining('fixture'), 0)
        self.update(3600, 1501)
        self.assertEqual(self.engine.break_remaining('fixture', 'site:example.com'), 600)
        self.assertEqual(self.engine.break_remaining('fixture', 'app:fixture.exe'), 0)

    def test_session_break_edit_keeps_completed_session_interval(self):
        self.item.update(time_mode='sessions', offset=3)
        self.update(120, 1000, 4)
        self.update(120, 1300, 4)
        self.item['break_minutes'] = 10
        self.update(180, 1400, 5)
        self.assertEqual(self.engine.break_remaining('fixture'), 0)
        self.update(180, 1500, 7)
        self.assertEqual(self.engine.break_remaining('fixture'), 0)
        self.update(180, 1501, 8)
        self.assertEqual(self.engine.break_remaining('fixture'), 600)

    def test_clock_break_edit_does_not_repeat_finished_break(self):
        self.item.update(time_mode='clock', clock_minute=600, offset=0)
        self.budget = replace(self.budget, clock_deadlines={600: 1000})
        self.update(120, 1000)
        self.update(120, 1300)
        self.item['break_minutes'] = 10
        self.update(120, 1301)
        self.assertEqual(self.engine.break_remaining('fixture'), 0)

    def test_edit_keeps_promised_save_time_but_removed_restriction_releases(self):
        self.item = step('restrict', 1800, usage=True, identity='limit')
        self.plan.update(steps=[self.item], extension_minutes=3, close_confirmed=True)
        self.update(1800, 1000)
        subject = 'app:fixture.exe'
        self.assertEqual(self.engine.extend(['fixture'], subject, '123:456'), 1180)
        self.plan['steps'].append(step('notify', 3600, usage=True, popup=True))
        self.update(1800, 1100)
        self.assertEqual(self.engine.action('fixture', subject, '123:456'), '')
        self.assertEqual(self.engine.grant('fixture', subject)['until'], 1180)
        self.update(1800, 1180)
        self.assertEqual(self.engine.action('fixture', subject, '123:456'), 'close')
        self.plan['steps'].remove(self.item)
        self.update(1800, 1181)
        self.assertEqual(self.engine.action('fixture', subject, '123:456'), '')
        self.assertIsNone(self.engine.grant('fixture', subject))
        self.assertTrue(self.engine.rows['fixture']['used_extension'])

    def test_unchanged_plan_and_legitimately_due_restriction_still_apply(self):
        self.item = step('cover', 3600, usage=True)
        self.plan['steps'] = [self.item]
        self.update(2100, 1000)
        self.update(2100, 1001)
        self.assertEqual(self.engine.action('fixture', 'site:example.com'), '')
        self.item['offset'] = 2000
        self.update(2100, 1002)
        self.assertEqual(self.engine.action('fixture', 'site:example.com'), 'cover')


if __name__ == '__main__':
    unittest.main()
