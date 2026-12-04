"""Common phone budget selection and saved action controls, disposable profiles."""
from dataclasses import replace
import json
import unittest
import test_qt_ui as fixture
from gametime.wellbeing import target
from gametime.statistics_sync import local_group


class PhoneBudgetUiTests(unittest.TestCase):
    setUpClass=classmethod(fixture.QtInterfaceTests.setUpClass.__func__)
    setUp=fixture.QtInterfaceTests.setUp
    tearDown=fixture.QtInterfaceTests.tearDown
    pump=fixture.QtInterfaceTests.pump

    def phone(self):
        code='ab'*16
        self.app.settings=replace(self.app.settings,statistics_sync_enabled=True,statistics_sync_group=code)
        self.store.save_settings(self.app.settings)
        with self.store.db:
            self.store.db.execute('INSERT INTO settings VALUES (?,?)',('statistics_android_catalog:'+local_group(code)+':'+('c'*32),json.dumps([['com.example.video','Phone Video',False,False]])))
        self.app.budget_editor.saved(self.app.settings)

    def test_phone_app_is_selectable_and_phone_only_action_saves_without_pc_consent(self):
        from PySide6.QtWidgets import QListWidget
        from PySide6.QtCore import Qt
        self.phone();editor=self.app.budget_editor
        editor.pick_members([],lambda members:None)
        window=self.qt.activeModalWidget()
        if window is None:
            window=next(w for w in self.qt.topLevelWidgets() if w.isVisible() and w is not self.app)
        matches=[lst.item(i) for lst in window.findChildren(QListWidget) for i in range(lst.count()) if lst.item(i).data(Qt.UserRole)==target('android','com.example.video')]
        self.assertTrue(matches);self.assertIn('Android',matches[0].text());window.reject()
        self.app.open_budget(member=target('android','com.example.video'));key=editor.current
        self.assertEqual(editor.member_name(target('android','com.example.video')),'Phone Video')
        self.assertEqual(editor.access.device_scopes[key]['mode'],'all')
        self.assertTrue(editor.appearance.isHidden())
        editor.steps.add('restrict');card=editor.steps.cards[0]
        self.assertEqual(set(card.targets),{'android'});self.assertFalse(card.targets['android'].needs_consent())
        card.minutes.setValue(1);self.assertTrue(self.app.save_budgets())
        self.assertEqual(self.store.settings().restriction_plans[key]['steps'][0]['offset'],60)
        for language in ('hu','en'):
            self.app.set_language(language);editor=self.app.budget_editor;editor.show_editor(key)
            self.assertEqual(editor.steps.cards[0].minutes.value(),1)
            self.assertEqual(set(editor.steps.cards[0].targets),{'android'})

    def test_mixed_budget_keeps_platform_specific_break_settings(self):
        self.phone();self.app.open_budget(member=target('site','example.com'));editor=self.app.budget_editor;key=editor.current
        editor.replace_members(editor.rule(key),[target('site','example.com'),target('android','com.example.video')])
        from gametime.qt_countdown_targets import BudgetCountdownTargets
        self.assertEqual([k for _,k in BudgetCountdownTargets(editor,key).rows()],[key,'site:example.com'])
        editor.steps.add('break');card=editor.steps.cards[0]
        self.assertEqual(set(card.targets),{'site','android'})
        card.targets['android'].break_minutes.setValue(1);card.targets['site'].break_minutes.setValue(7)
        self.assertTrue(self.app.save_budgets());editor.show_editor(key)
        self.assertEqual(editor.steps.cards[0].targets['android'].break_minutes.value(),1)
        self.assertEqual(editor.steps.cards[0].targets['site'].break_minutes.value(),7)


if __name__=='__main__':unittest.main()
