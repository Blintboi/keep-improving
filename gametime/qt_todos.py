"""Dated task history and a lightweight independent desktop window."""
from datetime import date, timedelta
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication,QWidget,QVBoxLayout,QHBoxLayout,QTreeWidget,QTreeWidgetItem,QHeaderView
from .qt_translation import QDialog
from .qt_widgets import label,button
from .todos import Todos
from .qt_todo_list import TodoPage


class TodoHistory(QWidget):
    def __init__(self,app):
        super().__init__();self.app=app;self.fingerprint=None
        from .qt_statistics import StatisticsDate
        box=QVBoxLayout(self);box.setContentsMargins(0,8,0,12);row=QHBoxLayout()
        self.start=StatisticsDate((date.today()-timedelta(days=29)).isoformat());self.end=StatisticsDate(date.today().isoformat())
        for field,title in ((self.start,'From'),(self.end,'To')):
            field.setCalendarPopup(True);field.setDisplayFormat('yyyy-MM-dd');field.setAccessibleName(app.t(title));row.addWidget(label(app.t(title),'muted'));row.addWidget(field);field.dateChanged.connect(lambda:self.refresh(True))
        row.addStretch();box.addLayout(row)
        self.summary=label('','muted');self.summary.setWordWrap(True);box.addWidget(self.summary)
        self.table=QTreeWidget();self.table.setRootIsDecorated(False);self.table.setColumnCount(4);self.table.setMinimumHeight(230)
        self.table.setStyleSheet('QTreeWidget{background:#131e22;color:#edf4f2;border:1px solid #2e3b42;border-radius:12px;} QTreeWidget::item{padding:8px 5px;} QTreeWidget::item:selected{background:#29433a;}')
        self.table.header().setStretchLastSection(False)
        self.table.header().setSectionResizeMode(0,QHeaderView.ResizeToContents);self.table.header().setSectionResizeMode(1,QHeaderView.Stretch)
        self.table.header().setSectionResizeMode(2,QHeaderView.Stretch);self.table.header().setSectionResizeMode(3,QHeaderView.ResizeToContents)
        box.addWidget(self.table)
    def showEvent(self,event):super().showEvent(event);self.refresh(True)
    def refresh(self,force=False):
        if not self.isVisible() and not force:return
        from .quota import current_day
        today=current_day(self.app.settings).isoformat();start=self.start.date().toString('yyyy-MM-dd');end=self.end.date().toString('yyyy-MM-dd')
        fp=(getattr(self.app.store,'todos_revision',0),today,start,end,self.app.settings.language,self.app.settings.statistics_sync_group)
        if fp==self.fingerprint and not force:return
        self.fingerprint=fp;self.table.clear();rows=Todos(self.app.store).history(start,end)
        self.table.setHeaderLabels([str(self.app.t(x)) for x in ('Day','Task','Main task','Result')])
        for row in rows:
            result='Commitment met' if row['done'] and row['promised'] else 'Completed' if row['done'] else 'Not completed that day' if row['day']<today else 'Committed today'
            item=QTreeWidgetItem([row['day'],row['title'],row['parent'],str(self.app.t(result))]);self.table.addTopLevelItem(item)
            item.setForeground(3,QColor('#7de5bf' if row['done'] else '#ffd183'))
        self.summary.setText(self.app.t('{done} completed · {fulfilled}/{promises} commitments met · All linked devices',done=sum(r['done'] for r in rows),fulfilled=sum(r['done'] and r['promised'] for r in rows),promises=sum(r['promised'] for r in rows)))


def show_history(app):
    title=app.t('Completed tasks and commitments')
    window=app._dialog(title,680)
    layout=QVBoxLayout(window);layout.setContentsMargins(22,18,22,18)
    history=TodoHistory(app);layout.addWidget(history)
    layout.addWidget(button(app.t('Close'),window.accept,'quiet'))
    app.todo_history_view=history
    def closed(*_):
        if getattr(app,'todo_history_view',None) is history: app.todo_history_view=None
    window.destroyed.connect(closed)
    from .qt_ui import dark_window
    window.show();dark_window(window)


def refresh_views(app,force=False):
    for page in (getattr(app,'todo_page',None),getattr(app,'todo_widget_page',None),getattr(app,'todo_history_view',None)):
        if page is not None and page.isVisible():page.refresh(force)


def show_widget(app):
    window=getattr(app,'todo_widget',None)
    if window is None:
        window=QDialog(None,Qt.Window);window.setObjectName('Surface');window.setWindowTitle('Keep Improving · '+app.t('Tasks'));window.setWindowIcon(app.windowIcon());window.resize(570,610);window.setMinimumSize(490,390)
        layout=QVBoxLayout(window);layout.setContentsMargins(0,0,0,0);app.todo_widget_page=TodoPage(app,compact=True);layout.addWidget(app.todo_widget_page);app.todo_widget=window
        from .qt_ui import dark_window
        dark_window(window)
    # show() preserves a minimized state, even after closing the window.
    if window.isMinimized():window.showNormal()
    else:window.show()
    screens=QApplication.screens();frame=window.frameGeometry()
    if screens and not any(screen.availableGeometry().contains(frame) for screen in screens):
        screen=app.screen() or QApplication.primaryScreen();area=screen.availableGeometry()
        window.resize(min(window.width(),area.width()),min(window.height(),area.height()))
        window.move(area.center()-window.rect().center())
    # Match the main window's restore path for launches with hidden STARTUPINFO.
    from . import win32
    win32.u.ShowWindow(int(window.winId()),9)
    window.raise_();window.activateWindow();win32.u.SetForegroundWindow(int(window.winId()));app.todo_widget_page.refresh(True)
