"""Direct task editing and ordering within the list, shared with the widget."""
from pathlib import Path
from PySide6.QtCore import Qt,Signal,QTimer,QSize,QRect,QRegularExpression
from PySide6.QtGui import QColor,QCursor,QRegularExpressionValidator
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QTreeWidget,QTreeWidgetItem,
    QAbstractItemView,QHeaderView,QStyledItemDelegate,QStyleOptionViewItem,QApplication,QMenu,QLineEdit as NativeLineEdit)
from .qt_translation import QLineEdit,QCheckBox,QDialog
from .qt_widgets import label,button,help_text,glyph
from .todos import Todos

HELP=('Check a main task to complete all its subtasks. Subtasks can be checked independently. '
      'Double-click a title to edit it in place; Enter saves and Escape cancels. '
      'Use + on a task to add a subtask, and the dotted handle to drag it above or below its siblings. '
      'The star marks “I commit today”. Alt+Up/Down also reorders the selected task. '
      'Every completed task and subtask is saved in the task history. Days follow your daily reset time. '
      'Linked devices share this list after synchronization.')
IDENTITY=Qt.UserRole
KIND=Qt.UserRole+1
ORIGINAL=Qt.UserRole+2
DONE=Qt.UserRole+3
PROMISE=Qt.UserRole+4
PARENT=Qt.UserRole+5
DAILY=Qt.UserRole+6


def limit_title(editor):
    # Qt's maxLength counts UTF-16 units. Task titles count Unicode code points.
    editor.setValidator(QRegularExpressionValidator(QRegularExpression(r'[\s\S]{0,240}'),editor))


class Composer(QLineEdit):
    cancelled=Signal()
    def keyPressEvent(self,event):
        if event.key()==Qt.Key_Escape:self.cancelled.emit();event.accept()
        else:super().keyPressEvent(event)


class TaskTree(QTreeWidget):
    reordered=Signal(list)
    action=Signal(object,str)
    move_requested=Signal(int)
    def __init__(self):
        super().__init__();self.drag_origin=None;self.dragging=False
        self.setMouseTracking(True);self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(lambda pos:self.action.emit(self.itemAt(pos),'menu') if self.itemAt(pos) else None)
    def action_at(self,item,pos):
        column=self.columnAt(pos.x())
        if item.data(0,KIND)=='add':return 'add' if column==0 else ''
        if column!=2:return ''
        slot=(pos.x()-self.header().sectionViewportPosition(2))//32
        actions=('' if item.data(0,PARENT) else 'sub','promise','daily','menu','delete')
        return actions[slot] if 0<=slot<len(actions) else ''
    def mousePressEvent(self,event):
        item=self.itemAt(event.position().toPoint());self.drag_origin=None
        if event.button()==Qt.LeftButton and item:
            action=self.action_at(item,event.position().toPoint())
            if action:self.setCurrentItem(item);event.accept();return
            if self.columnAt(int(event.position().x()))==0 and item.data(0,KIND)=='task':self.drag_origin=event.position().toPoint()
        super().mousePressEvent(event)
    def mouseReleaseEvent(self,event):
        item=self.itemAt(event.position().toPoint())
        if event.button()==Qt.LeftButton and item and not self.dragging:
            action=self.action_at(item,event.position().toPoint())
            if action:self.action.emit(item,action);event.accept();return
        super().mouseReleaseEvent(event);self.drag_origin=None
    def mouseMoveEvent(self,event):
        if event.buttons()&Qt.LeftButton:
            if self.drag_origin is not None and (event.position().toPoint()-self.drag_origin).manhattanLength()>=QApplication.startDragDistance():
                self.dragging=True
                try:self.startDrag(Qt.MoveAction)
                finally:self.dragging=False;self.drag_origin=None
            return
        item=self.itemAt(event.position().toPoint());column=self.columnAt(int(event.position().x()))
        self.viewport().setCursor(Qt.OpenHandCursor if item and column==0 and item.data(0,KIND)=='task' else Qt.PointingHandCursor if item and self.action_at(item,event.position().toPoint()) else Qt.ArrowCursor)
        super().mouseMoveEvent(event)
    def keyPressEvent(self,event):
        if event.modifiers()&Qt.AltModifier and event.key() in (Qt.Key_Up,Qt.Key_Down):
            self.move_requested.emit(-1 if event.key()==Qt.Key_Up else 1);event.accept();return
        if event.key()==Qt.Key_Delete and self.currentItem():self.action.emit(self.currentItem(),'delete');return
        if event.key()==Qt.Key_F2 and self.currentItem() and self.currentItem().data(0,KIND)=='task':self.editItem(self.currentItem(),1);return
        super().keyPressEvent(event)
    def dropEvent(self,event):
        source=self.currentItem();target=self.itemAt(event.position().toPoint())
        if source is None or target is None or source is target or source.data(0,KIND)!='task' or target.data(0,KIND)!='task' or source.parent() is not target.parent():event.ignore();return
        parent=source.parent() or self.invisibleRootItem()
        ids=[parent.child(i).data(0,IDENTITY) for i in range(parent.childCount()) if parent.child(i).data(0,KIND)=='task']
        moved=source.data(0,IDENTITY);ids.remove(moved);at=ids.index(target.data(0,IDENTITY))
        if event.position().y()>self.visualItemRect(target).center().y():at+=1
        ids.insert(at,moved);event.accept();self.reordered.emit(ids)


class TaskDelegate(QStyledItemDelegate):
    def __init__(self,page):
        super().__init__(page.tree);self.page=page
        self.icons={name:glyph(name,'#9eb5ad',17) for name in ('plus','dots','star','repeat','cross')}
        self.daily=glyph('repeat','#7de5bf',17)
        self.gold=glyph('star','#ffd183',17);self.green=glyph('check','#7de5bf',17)
    def sizeHint(self,option,index):return QSize(80,64 if index.siblingAtColumn(0).data(PROMISE) else 44)
    def paint(self,painter,option,index):
        base=index.siblingAtColumn(0);promised=base.data(PROMISE);kind=base.data(KIND);done=base.data(DONE)
        opt=QStyleOptionViewItem(option)
        if index.column()!=1:opt.text=''
        if promised and index.column()==1:
            painter.fillRect(option.rect,QColor('#19372c' if done else '#382c19'));opt.rect.setHeight(option.rect.height()-23)
        super().paint(painter,opt,index)
        painter.save()
        if index.column()==0:
            x=option.rect.center().x();y=option.rect.center().y()
            if kind=='add':self.icons['plus'].paint(painter,QRect(x-8,y-8,17,17))
            else:
                painter.setPen(Qt.NoPen);painter.setBrush(QColor('#688078'))
                for dx in (-3,3):
                    for dy in (-6,0,6):painter.drawEllipse(x+dx-1,y+dy-1,2,2)
                if promised:painter.fillRect(option.rect.x(),option.rect.y()+3,3,option.rect.height()-6,QColor('#7de5bf' if done else '#ffd183'))
        elif index.column()==2 and kind=='task':
            for slot,name in enumerate(('plus','star','repeat','dots','cross')):
                if slot==0 and base.data(PARENT):continue
                icon=(self.green if done else self.gold) if slot==1 and promised else self.icons[name]
                if name=='repeat' and base.data(DAILY):icon=self.daily
                icon.paint(painter,QRect(option.rect.x()+slot*32+7,option.rect.center().y()-8,17,17))
        elif index.column()==1 and promised:
            font=painter.font();font.setPointSize(9);font.setBold(True);painter.setFont(font);painter.setPen(QColor('#7de5bf' if done else '#ffd183'))
            painter.drawText(option.rect.adjusted(28,option.rect.height()-25,-4,-3),Qt.AlignVCenter,self.page.app.t('COMMITMENT MET' if done else 'I COMMIT TODAY'))
        painter.restore()
    def createEditor(self,parent,option,index):
        if index.column()!=1 or index.siblingAtColumn(0).data(KIND)!='task':return None
        editor=super().createEditor(parent,option,index);limit_title(editor);self.page.editing=True;return editor
    def destroyEditor(self,editor,index):
        super().destroyEditor(editor,index);self.page.editing=False
        QTimer.singleShot(0,self.page,lambda:self.page.refresh())


class TodoPage(QWidget):
    def __init__(self,app,compact=False):
        super().__init__();self.app=app;self.compact=compact;self.fingerprint=None;self.refreshing=False;self.editing=False;self.sub_parent=None;self.drafts={'':''};self.editors={};self.nodes={}
        t=app.t;box=QVBoxLayout(self);box.setContentsMargins(*((16,14,16,14) if compact else (32,26,32,20)));box.setSpacing(10)
        header=QHBoxLayout();header.addWidget(label(t('Tasks'),'title'),1)
        if not compact:
            from .qt_todos import show_history,show_widget
            self.history_button=button(t('Completed tasks and commitments'),lambda:show_history(app),'quiet')
            header.addWidget(self.history_button)
            header.addWidget(button(t('Desktop widget'),lambda:show_widget(app),'quiet'))
        else:
            pin=QCheckBox(t('Always on top'));pin.toggled.connect(self.pin);header.addWidget(pin)
        box.addLayout(header)
        if not compact:box.addWidget(help_text(t(HELP),'muted'))
        top=QHBoxLayout();self.summary=label('','muted');self.summary.setWordWrap(True);top.addWidget(self.summary,1)
        self.completed=QCheckBox(t('Show completed'));self.completed.setChecked(True);self.completed.toggled.connect(lambda:self.refresh(True));top.addWidget(self.completed);box.addLayout(top)
        self.tree=TaskTree();self.tree.setColumnCount(3);self.tree.setHeaderHidden(True);self.tree.setTreePosition(1);self.tree.setIndentation(20);self.tree.setRootIsDecorated(False)
        self.tree.setSelectionMode(QAbstractItemView.SingleSelection);self.tree.setDragDropMode(QAbstractItemView.InternalMove);self.tree.setDefaultDropAction(Qt.MoveAction)
        self.tree.setEditTriggers(QAbstractItemView.DoubleClicked|QAbstractItemView.EditKeyPressed)
        self.tree.setItemDelegate(TaskDelegate(self));self.tree.setMinimumHeight(140)
        self.tree.header().setStretchLastSection(False)
        for col in (0,2):self.tree.header().setSectionResizeMode(col,QHeaderView.Fixed)
        self.tree.setColumnWidth(0,28);self.tree.setColumnWidth(2,162);self.tree.header().setSectionResizeMode(1,QHeaderView.Stretch)
        self.tree.setStyleSheet('QTreeWidget{background:#131e22;border:1px solid #2e3b42;border-radius:12px;} QTreeWidget::item{padding:6px 3px;} QTreeWidget::item:selected{background:#29433a;} QTreeWidget::indicator{width:17px;height:17px;border:1px solid #4c6460;border-radius:5px;background:#172227;} QTreeWidget::indicator:checked{background:#7de5bf;border-color:#7de5bf;image:url("'+Path(__file__).with_name('icons').joinpath('check.svg').as_posix()+'");}')
        self.tree.itemChanged.connect(self.changed);self.tree.action.connect(self.row_action);self.tree.reordered.connect(self.reorder);self.tree.move_requested.connect(self.move)
        box.addWidget(self.tree,1);self.status=label('','muted');self.status.setWordWrap(True);self.status.setAccessibleName(t('Operation status'));box.addWidget(self.status)
    @property
    def entry(self):return self.editors['']
    def model(self):return Todos(self.app.store)
    def selected(self):
        node=self.tree.currentItem();return node.data(0,IDENTITY) if node and node.data(0,KIND)=='task' else None
    def showEvent(self,event):super().showEvent(event);self.refresh(True)
    def composer(self,parent=''):
        node=QTreeWidgetItem();node.setData(0,KIND,'add');node.setData(0,PARENT,parent);node.setFlags(Qt.ItemIsEnabled)
        if parent:self.nodes[parent].addChild(node)
        else:self.tree.addTopLevelItem(node)
        edit=Composer();limit_title(edit);edit.setPlaceholderText(self.app.t('Add subtask…' if parent else 'Add task…'));edit.setAccessibleName(self.app.t('Add subtask' if parent else 'New task'));edit.setText(self.drafts.get(parent,''))
        edit.setStyleSheet('QLineEdit{background:transparent;border:0;padding:8px 2px;} QLineEdit:focus{border-bottom:1px solid #7de5bf;}')
        edit.textChanged.connect(lambda text:self.drafts.__setitem__(parent,text));edit.returnPressed.connect(lambda:self.add(parent));edit.cancelled.connect(lambda:self.cancel_composer(parent));self.editors[parent]=edit;self.tree.setItemWidget(node,1,edit)
    def focus_composer(self,parent=''):
        editor=self.editors.get(parent)
        if editor:editor.setFocus();editor.setCursorPosition(len(editor.text()));self.tree.scrollToItem(self.nodes[parent] if parent else self.tree.topLevelItem(self.tree.topLevelItemCount()-1))
    def cancel_composer(self,parent):
        self.drafts[parent]=''
        if parent:self.sub_parent=None
        self.refresh(True)
    def refresh(self,force=False):
        if self.editing or not force and not self.isVisible():return
        from .quota import current_day
        day=current_day(self.app.settings).isoformat();fp=(getattr(self.app.store,'todos_revision',0),day,self.app.settings.statistics_sync_group,self.app.settings.language,self.completed.isChecked(),self.sub_parent)
        if not force and fp==self.fingerprint:return
        focused=next((key for key,edit in self.editors.items() if edit.hasFocus()),None)
        selected=self.selected();scroll=self.tree.verticalScrollBar().value();model=self.model();items=model.ordered();history=model.history(day,day);promises={r['id'] for r in history if r['promised']};done={r['id'] for r in history if r['done']}
        self.refreshing=True;self.tree.blockSignals(True);self.tree.clear();self.nodes={};self.editors={}
        try:
            visible={i['id'] for i in items if not i['done'] or i['id'] in done or self.completed.isChecked()};visible.update(i['parent'] for i in items if i['id'] in visible)
            for row in items:
                if row['id'] not in visible:continue
                node=QTreeWidgetItem(['',row['title'],'']);node.setData(0,IDENTITY,row['id']);node.setData(0,KIND,'task');node.setData(0,PARENT,row['parent']);node.setData(0,ORIGINAL,row['title']);node.setData(0,DONE,row['done']);node.setData(0,PROMISE,row['id'] in promises)
                node.setFlags(node.flags()|Qt.ItemIsEditable|Qt.ItemIsUserCheckable|Qt.ItemIsDragEnabled|Qt.ItemIsDropEnabled);node.setCheckState(1,Qt.Checked if row['done'] else Qt.Unchecked)
                node.setData(0,DAILY,row['daily']);node.setToolTip(0,self.app.t('Drag to reorder'));node.setToolTip(1,row['title']+'\n'+self.app.t('Double-click to rename'));node.setToolTip(2,self.app.t('Add subtask · I commit today · Repeat daily · More · Delete'))
                if row['id'] in promises:
                    for col in range(3):node.setBackground(col,QColor('#19372c' if row['done'] else '#382c19'))
                font=node.font(1);font.setBold(row['id'] in promises);font.setStrikeOut(row['done']);node.setFont(1,font);node.setForeground(1,QColor('#8fa6a0' if row['done'] else '#ffe0a3' if row['id'] in promises else '#edf4f2'))
                parent=self.nodes.get(row['parent']);parent.addChild(node) if parent else self.tree.addTopLevelItem(node);node.setExpanded(True);self.nodes[row['id']]=node
                if row['id']==selected:self.tree.setCurrentItem(node)
            if self.sub_parent in self.nodes:self.composer(self.sub_parent)
            self.composer();self.summary.setText(self.app.t('{done} completed today · {fulfilled}/{promises} commitments met',done=len(done),fulfilled=len(done&promises),promises=len(promises)))
            self.fingerprint=fp
        finally:self.tree.blockSignals(False);self.refreshing=False
        self.tree.verticalScrollBar().setValue(scroll)
        if focused is not None:self.focus_composer(focused)
    def mutate(self,action,success=None):
        self.status.setText(self.app.t('Saving…'));self.status.repaint()
        try:action(self.model())
        except Exception:self.status.setText(self.app.t('Could not save changes. Try again.'));self.refresh(True);return False
        if success:success()
        self.status.setText(self.app.t('Saved.'));self.app.schedule_statistics_event()
        from .qt_todos import refresh_views
        refresh_views(self.app,True);return True
    def add(self,parent=''):
        text=self.drafts.get(parent,'').strip()
        if not text:self.focus_composer(parent);return
        if self.mutate(lambda m:m.add(text,parent),lambda:self.drafts.__setitem__(parent,'')):self.focus_composer(parent)
    def changed(self,node,column):
        if self.refreshing or column!=1 or node.data(0,KIND)!='task':return
        identity=node.data(0,IDENTITY);text=node.text(1);done=node.checkState(1)==Qt.Checked
        if text!=node.data(0,ORIGINAL):
            if not text.strip():self.tree.blockSignals(True);node.setText(1,node.data(0,ORIGINAL));self.tree.blockSignals(False);return
            QTimer.singleShot(0,self,lambda:self.rename(identity,text))
        elif done!=node.data(0,DONE):QTimer.singleShot(0,self,lambda:self.mutate(lambda m:m.check(identity,done)))
    def rename(self,identity,text):
        if self.mutate(lambda m:m.rename(identity,text)):return
        def retry():
            node=self.nodes.get(identity)
            if node is None:return
            self.tree.setCurrentItem(node,1);self.tree.editItem(node,1)
            editor=QApplication.focusWidget()
            if isinstance(editor,NativeLineEdit):editor.setText(text);editor.selectAll()
        QTimer.singleShot(0,self,retry)
    def row_action(self,node,action):
        if not node:return
        identity=node.data(0,IDENTITY)
        if node.data(0,KIND)=='add':
            if action=='add':self.add(node.data(0,PARENT))
            return
        if action=='promise':self.mutate(lambda m:m.promise(identity,not node.data(0,PROMISE)))
        elif action=='daily':self.mutate(lambda m:m.set_daily(identity,not node.data(0,DAILY)))
        elif action=='sub':self.sub_parent=identity;self.refresh(True);self.focus_composer(identity)
        elif action=='delete':self.delete(identity)
        elif action=='menu':
            menu=QMenu(self);menu.addAction(self.app.t('Rename'),lambda:self.tree.editItem(self.nodes[identity],1))
            daily=menu.addAction(self.app.t('Repeat daily'));daily.setCheckable(True);daily.setChecked(bool(node.data(0,DAILY)));daily.triggered.connect(lambda checked:self.mutate(lambda m:m.set_daily(identity,checked)))
            menu.addAction(self.app.t('Move up'),lambda:self.mutate(lambda m:m.move(identity,-1)));menu.addAction(self.app.t('Move down'),lambda:self.mutate(lambda m:m.move(identity,1)))
            menu.addSeparator();menu.addAction(self.app.t('Delete'),lambda:self.delete(identity));menu.exec(QCursor.pos())
    def move(self,direction):
        identity=self.selected()
        if identity:self.mutate(lambda m:m.move(identity,direction))
    def reorder(self,visible):
        def apply(model):
            items=model.items();parent=items[visible[0]]['parent'];sequence=iter(visible);model.reorder([next(sequence) if i['id'] in visible else i['id'] for i in model.ordered() if i['parent']==parent])
        if visible:self.mutate(apply)
    def delete(self,identity):
        dialog=QDialog(self);dialog.setObjectName('Surface');dialog.setWindowTitle(self.app.t('Delete task?'));dialog.resize(440,190);layout=QVBoxLayout(dialog);layout.setContentsMargins(24,22,24,22)
        note=label(self.app.t('Delete this task and its subtasks? Completed history and past commitments are kept.'));note.setWordWrap(True);layout.addWidget(note)
        actions=QHBoxLayout();actions.addStretch();cancel=button(self.app.t('Cancel'),dialog.reject);cancel.setDefault(True);actions.addWidget(cancel);actions.addWidget(button(self.app.t('Delete'),dialog.accept,'danger-action'));layout.addLayout(actions)
        from .qt_ui import dark_window
        dark_window(dialog)
        if dialog.exec()==QDialog.Accepted:self.mutate(lambda m:m.delete(identity))
    def pin(self,checked):
        window=self.window();window.setWindowFlag(Qt.WindowStaysOnTopHint,checked);window.show()
