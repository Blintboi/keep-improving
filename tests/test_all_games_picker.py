"""All games covers the individual game rows in the two-column picker."""
import unittest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog,QLineEdit,QListWidget,QPushButton
import test_budget_drafts as drafts
from gametime.wellbeing import target

ALL=target('category','games')
GAME=target('game','qt:0')
SITE=target('site','study.example')


class AllGamesPicker(unittest.TestCase):
    setUpClass=classmethod(drafts.BudgetDraftTests.setUpClass.__func__)
    setUp=drafts.BudgetDraftTests.setUp
    tearDown=drafts.BudgetDraftTests.tearDown
    pump=drafts.BudgetDraftTests.pump
    restart=drafts.BudgetDraftTests.restart

    def dialog(self):
        self.window=next(w for w in self.app.findChildren(QDialog) if w.isVisible())
        lists=self.window.findChildren(QListWidget)
        self.available=next(w for w in lists if w.accessibleName()==self.app.t('Budget members'))
        self.selected=next(w for w in lists if w.accessibleName()==self.app.t('Selected budget members'))
        self.search=next(f for f in self.window.findChildren(QLineEdit) if f.placeholderText()==self.app.t('Search…'))

    def row(self,member,selected=False):
        box=self.selected if selected else self.available
        return next(box.item(i) for i in range(box.count()) if box.item(i).data(Qt.UserRole)==member)

    def use(self):
        next(b for b in self.window.findChildren(QPushButton) if b.text()==self.app.t('Use selection')).click()

    def test_both_columns_fit_long_lists_on_small_windows_and_keep_selection(self):
        self.app.resize(1000,700); self.app.open_budget(member=SITE)
        initial=[target('site',f'site{i:02d}.example.com') for i in range(25)]
        result=[]
        for unlock in (False,True):
            self.app.budget_editor.pick_members(initial,result.append,unlock=unlock)
            self.dialog(); self.pump()
            for box in (self.available,self.selected):
                self.assertGreaterEqual(box.viewport().height(),sum(box.sizeHintForRow(i) for i in range(8)))
                box.scrollToBottom(); self.pump(.02)
                self.assertTrue(box.viewport().rect().contains(box.visualItemRect(box.item(box.count()-1))))
            self.assertEqual(self.available.geometry().y(),self.selected.mapTo(self.window,self.selected.rect().topLeft()).y())
            self.search.setText('site24'); self.row(initial[-1],True).setCheckState(Qt.Unchecked)
            if unlock: self.use()
            else: self.window.reject()
            self.pump(.03)
        self.assertEqual(result,[initial[:-1]])

    def test_toggle_on_either_side_reapplies_search_and_preserves_individual_choices(self):
        self.app.open_budget(member=SITE)
        result=[]
        self.app.budget_editor.pick_members([GAME,SITE],result.append)
        self.dialog()
        self.assertFalse(self.row(GAME).isHidden())
        self.row(ALL).setCheckState(Qt.Checked)
        self.assertTrue(all(self.row(target('game',game.id)).isHidden() for game in self.games))
        self.assertFalse(self.row(SITE).isHidden())
        self.assertEqual(self.selected.count(),2)
        self.search.setText('Fixture Alpha')
        self.assertTrue(self.row(GAME).isHidden())
        self.row(ALL,True).setCheckState(Qt.Unchecked)
        self.assertFalse(self.row(GAME).isHidden())
        self.assertTrue(self.row(target('game','qt:1')).isHidden())
        self.assertEqual(self.row(GAME,True).checkState(),Qt.Checked)
        self.search.clear()
        self.assertFalse(self.row(target('game','qt:1')).isHidden())
        self.row(ALL).setCheckState(Qt.Checked)
        self.row(ALL).setCheckState(Qt.Unchecked)
        self.assertFalse(self.row(GAME).isHidden())
        self.use()
        self.assertCountEqual(result[0],[GAME,SITE])

    def test_unlock_save_reopen_cancel_and_single_game_selector(self):
        self.app.open_budget(member=SITE)
        e=self.app.budget_editor
        key=e.current
        e.unlock.new(2)
        self.dialog()
        self.row(GAME).setCheckState(Qt.Checked)
        self.row(ALL).setCheckState(Qt.Checked)
        self.assertTrue(self.row(GAME).isHidden())
        self.use()
        self.assertTrue(self.app.save_budgets())
        self.restart()
        self.app.open_budget()
        e=self.app.budget_editor
        e.show_editor(key)
        saved=self.store.settings().budget_unlocks[key]['conditions'][0]
        self.assertEqual(saved['members'],[ALL])
        e.pick_members(saved['members'],lambda _:self.fail('Cancelled changes applied'),unlock=True)
        self.dialog()
        self.assertTrue(self.row(GAME).isHidden())
        self.row(ALL).setCheckState(Qt.Unchecked)
        self.assertFalse(self.row(GAME).isHidden())
        self.window.reject()
        self.assertEqual(self.store.settings().budget_unlocks[key]['conditions'][0],saved)
        result=[]
        e.pick_members([],result.append,individual=True)
        self.dialog()
        self.assertFalse(self.row(GAME).isHidden())
        self.row(GAME).setCheckState(Qt.Checked)
        self.use()
        self.assertEqual(result,[[GAME]])

    def test_period_remains_exclusive_and_clears_the_hidden_selection(self):
        self.app.open_budget()
        editor=self.app.budget_editor
        editor.create_new()
        result=[]
        editor.pick_members([],result.append)
        self.dialog()
        self.row(GAME).setCheckState(Qt.Checked)
        self.row(ALL).setCheckState(Qt.Checked)
        self.assertTrue(self.row(GAME).isHidden())
        period={'kind':'computer','value':'period'}
        self.row(period).setCheckState(Qt.Checked)
        self.assertFalse(self.row(GAME).isHidden())
        self.assertEqual(self.row(GAME).checkState(),Qt.Unchecked)
        self.use()
        self.assertEqual(result,[[period]])
