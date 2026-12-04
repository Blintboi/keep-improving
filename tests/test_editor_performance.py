"""Save/navigation must not construct hidden forms or lose editable drafts."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch
from PySide6.QtWidgets import QLineEdit
import test_qt_ui as fixture
from gametime.wellbeing import target


class EditorPerformanceTests(TestCase):
    setUpClass=classmethod(fixture.QtInterfaceTests.setUpClass.__func__)
    setUp=fixture.QtInterfaceTests.setUp;tearDown=fixture.QtInterfaceTests.tearDown;pump=fixture.QtInterfaceTests.pump

    def editor(self):
        self.app.open_budget(member=target('site','example.com'));editor=self.app.budget_editor
        editor.steps.add_step.click();card=editor.steps.cards[-1]
        card.time_mode.setCurrentIndex(card.time_mode.findData('sessions'));card.choices.enabled.setChecked(True)
        card.choices.question.setText('A saved question');card.choices.remember_minutes.setValue(15)
        return editor,card

    def test_save_returns_to_list_without_building_a_hidden_editor_and_reopens_saved_values(self):
        editor,card=self.editor();key=editor.current;expected=deepcopy(card.value)
        with patch('gametime.qt_restriction_steps.StepCard',side_effect=AssertionError('Hidden form rebuilt')):
            self.assertTrue(self.app.save_budgets())
        self.assertEqual(editor.views.currentIndex(),0);self.assertIsNone(editor.current)
        self.assertEqual(self.store.settings().restriction_plans[key]['steps'][-1],expected)
        editor.show_editor(key)
        self.assertEqual(editor.steps.cards[-1].choices.question.text(),'A saved question')
        self.assertEqual(editor.steps.cards[-1].choices.remember_minutes.value(),15)
        self.assertEqual(editor.steps.cards[-1].parentWidget(),editor.steps.body)

    def test_list_return_preserves_unapplied_choices_and_cancel_restores_saved_values(self):
        editor,card=self.editor();key=editor.current;self.assertTrue(self.app.save_budgets())
        editor.show_editor(key);editor.steps.cards[-1].choices.question.setText('Unapplied question')
        with patch('gametime.qt_restriction_steps.StepCard',side_effect=AssertionError('Hidden form rebuilt')):editor.show_list()
        editor.show_editor(key);self.assertEqual(editor.steps.cards[-1].choices.question.text(),'Unapplied question')
        with patch('gametime.qt_restriction_steps.StepCard',side_effect=AssertionError('Hidden form rebuilt')):editor.cancel_edit()
        editor.show_editor(key);self.assertEqual(editor.steps.cards[-1].choices.question.text(),'A saved question')

    def test_failed_save_keeps_the_current_form_and_user_values_for_retry(self):
        editor,card=self.editor();key=editor.current
        with patch.object(self.store,'save_settings',side_effect=OSError('fixture')):
            self.assertFalse(self.app.save_budgets())
        self.assertEqual(editor.views.currentIndex(),1);self.assertEqual(editor.current,key)
        self.assertIs(editor.steps.cards[-1],card)
        self.assertEqual(card.choices.question.text(),'A saved question');self.assertTrue(self.app.save_budgets())

    def test_draft_wiring_is_idempotent_and_includes_controls_added_later(self):
        editor,card=self.editor();drafts=editor.drafts
        drafts.wire();self.assertTrue(editor.members_note.property('draftConnected'))
        with patch.object(drafts,'queue') as queue:
            field=QLineEdit(editor);drafts.wire();drafts.wire();queue.reset_mock()
            field.textEdited.emit('later');queue.assert_called_once()
        field.deleteLater()
