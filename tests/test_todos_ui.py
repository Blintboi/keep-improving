import unittest
from unittest.mock import patch
import test_qt_ui as fixtures
from gametime.todos import Todos

class TodoUiTests(unittest.TestCase):
    setUpClass=classmethod(fixtures.QtInterfaceTests.setUpClass.__func__)
    def setUp(self):
        self.enterContext(patch('gametime.overlay.CountdownOverlay._native_styles'))
        fixtures.QtInterfaceTests.setUp(self)
    tearDown=fixtures.QtInterfaceTests.tearDown
    pump=fixtures.QtInterfaceTests.pump

    def test_daily_and_delete_row_controls_keep_history(self):
        from PySide6.QtCore import QPoint,Qt,QTimer
        from PySide6.QtTest import QTest
        from PySide6.QtWidgets import QApplication
        model=Todos(self.store);identity=model.add('Daily task');model.check(identity,True)
        self.app.show();self.app.switch_page(7);self.pump();page=self.app.todo_page
        def click(slot):
            node=page.nodes[identity];rect=page.tree.visualItemRect(node)
            x=page.tree.header().sectionViewportPosition(2)+32*slot+16
            QTest.mouseClick(page.tree.viewport(),Qt.LeftButton,pos=QPoint(x,rect.center().y()));self.pump()
        click(2);self.assertTrue(model.items()[identity]['daily']);self.assertTrue(model.items()[identity]['done'])
        QTimer.singleShot(0,lambda:QApplication.activeModalWidget().reject());click(4);self.assertIn(identity,page.nodes)
        QTimer.singleShot(0,lambda:QApplication.activeModalWidget().accept());click(4);self.assertNotIn(identity,page.nodes)
        self.assertTrue(model.history()[0]['done'])

    def test_add_check_subtask_priority_and_history(self):
        from PySide6.QtCore import Qt
        self.app.show();self.app.switch_page(7);page=self.app.todo_page;page.entry.setText('Main');page.add()
        model=Todos(self.store);root=model.ordered()[0]['id'];page.row_action(page.nodes[root],'sub');page.editors[root].setText('Subtask');page.add(root);child=next(i['id'] for i in model.ordered() if i['parent'])
        page.nodes[child].setCheckState(1,Qt.Checked);self.pump()
        self.assertTrue(model.items()[child]['done']);self.assertFalse(model.items()[root]['done'])
        page.row_action(page.nodes[root],'promise')
        page.nodes[root].setCheckState(1,Qt.Checked);self.pump()
        self.assertTrue(all(i['done'] for i in model.items().values()));self.assertEqual(len(model.history()),2)
        self.app.switch_page(1)
        self.assertFalse(hasattr(self.app.statistics,'todo_history'))
        self.app.switch_page(7);page.history_button.click();self.pump()
        history=self.app.todo_history_view
        self.assertTrue(history.isVisible())
        self.assertEqual(history.table.topLevelItemCount(),2)
        self.assertIn('2',history.summary.text())
        history.window().close();self.pump()

    def test_widget_saves_share_model_and_hidden_views_do_not_read_database(self):
        from gametime.qt_todos import show_widget,refresh_views
        self.app.hide();show_widget(self.app);page=self.app.todo_widget_page
        page.entry.setText('From widget');page.add();self.assertEqual(Todos(self.store).ordered()[0]['title'],'From widget')
        page.refresh();queries=[];self.store.db.set_trace_callback(queries.append)
        for _ in range(8):refresh_views(self.app)
        self.store.db.set_trace_callback(None);self.assertEqual(queries,[])
        self.app.todo_widget.hide();self.app.show();self.app.switch_page(7);self.assertEqual(len(self.app.todo_page.nodes),1)

    def test_failed_save_keeps_input_and_committed_data(self):
        self.app.show();self.app.switch_page(7);page=self.app.todo_page;page.entry.setText('Keep my input')
        with patch('gametime.todos.Todos.add',side_effect=OSError('fixture')):page.add()
        self.assertEqual(page.entry.text(),'Keep my input');self.assertFalse(Todos(self.store).items())

    def test_task_editor_keeps_the_full_shared_unicode_title(self):
        self.app.show();self.app.switch_page(7)
        page=self.app.todo_page
        title='📚'*120+'A'
        page.entry.setText(title);page.add()
        self.assertEqual(Todos(self.store).ordered()[0]['title'],title)

    def test_widget_button_restores_minimized_and_closed_window(self):
        from PySide6.QtWidgets import QPushButton
        self.app.show();self.app.switch_page(7)
        button=next(b for b in self.app.todo_page.findChildren(QPushButton) if b.text()=='Asztali widget')
        button.click();self.pump();window=self.app.todo_widget
        for close in (False,True):
            window.showMinimized();self.pump();self.assertTrue(window.isMinimized())
            if close:window.close()
            button.click();self.pump()
            self.assertIs(self.app.todo_widget,window);self.assertTrue(window.isVisible());self.assertFalse(window.isMinimized())

    def test_widget_button_recovers_a_window_outside_current_screens(self):
        from gametime.qt_todos import show_widget
        from PySide6.QtWidgets import QApplication
        show_widget(self.app);window=self.app.todo_widget;window.move(-20000,-20000);window.hide()
        show_widget(self.app);self.pump()
        self.assertTrue(any(s.availableGeometry().contains(window.frameGeometry()) for s in QApplication.screens()))

    def test_reorder_handles_hidden_completed_siblings(self):
        model=Todos(self.store);one=model.add('One');hidden=model.add('Hidden');two=model.add('Two');model.check(hidden,True,'2020-01-01')
        self.app.show();self.app.switch_page(7);self.app.todo_page.reorder([two,one])
        self.assertEqual([i['id'] for i in model.ordered()],[two,hidden,one])

    def test_inline_rename_enter_escape_and_sync_preserves_editor(self):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QLineEdit
        from PySide6.QtTest import QTest
        model=Todos(self.store);identity=model.add('Before')
        self.app.show();self.app.switch_page(7);page=self.app.todo_page;page.tree.setCurrentItem(page.nodes[identity],1)
        QTest.keyClick(page.tree,Qt.Key_F2);self.pump();edit=page.tree.findChild(QLineEdit)
        # The native delegate editor is the focused field, not the add row.
        from PySide6.QtWidgets import QApplication
        edit=QApplication.focusWidget();self.assertIsInstance(edit,QLineEdit);edit.setText('In progress')
        model.add('Arrived from sync');page.refresh(True);self.assertEqual(edit.text(),'In progress');self.assertEqual(model.items()[identity]['title'],'Before')
        QTest.keyClick(edit,Qt.Key_Return);self.pump();self.assertEqual(model.items()[identity]['title'],'In progress')
        page.tree.setCurrentItem(page.nodes[identity],1);QTest.keyClick(page.tree,Qt.Key_F2);self.pump();edit=QApplication.focusWidget();edit.setText('Discard this');QTest.keyClick(edit,Qt.Key_Escape);self.pump()
        self.assertEqual(model.items()[identity]['title'],'In progress');self.assertEqual(len(page.nodes),2)

    def test_failed_inline_rename_keeps_the_unsaved_title(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        from PySide6.QtWidgets import QApplication
        model=Todos(self.store);identity=model.add('Original');self.app.show();self.app.switch_page(7);page=self.app.todo_page;page.tree.setCurrentItem(page.nodes[identity],1)
        QTest.keyClick(page.tree,Qt.Key_F2);self.pump();editor=QApplication.focusWidget();editor.setText('Keep this edit')
        with patch('gametime.todos.Todos.rename',side_effect=OSError('fixture')):QTest.keyClick(editor,Qt.Key_Return);self.pump()
        self.assertEqual(model.items()[identity]['title'],'Original');self.assertEqual(QApplication.focusWidget().text(),'Keep this edit');QTest.keyClick(QApplication.focusWidget(),Qt.Key_Escape);self.pump()
