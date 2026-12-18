"""Native Qt Gaming Hub. All controller and UI state belongs to this GUI thread."""
from dataclasses import replace
from collections import Counter
from datetime import datetime,timedelta
from pathlib import Path
import ctypes
import logging
import math
import os
import time
import uuid
import winsound
from sqlite3 import Error as SQLiteError
from PySide6.QtCore import Qt,QTimer,QPoint,QEventLoop,QObject,QEvent,Signal,QTime,QSize
from PySide6.QtGui import QIcon,QFont,QAction,QColor,QPixmap,QShortcut,QKeySequence
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QFrame,QVBoxLayout,QHBoxLayout,
    QGridLayout,QStackedWidget,QScrollArea,QFileDialog,QInputDialog,QMenu,QAbstractSpinBox,
    QHeaderView,QAbstractItemView,QSizePolicy,QAbstractScrollArea,QColorDialog)
from .qt_translation import ui_text,retranslate_widgets,QLabel,QLineEdit,QCheckBox,QDialog,QToolButton,QTableWidget,QTableWidgetItem
from .controller import MonitorActions
from .model import Catalog,Game,Settings,norm,blocked,helper
from .service import DiscoveryService
from .tracker import Tracker
from .idle_tracking import allows_interval,timeout as idle_timeout
from .hub import HubWorker
from .i18n import tr,LANGUAGES
from . import win32,__version__
from .qt_widgets import help_text
from .qt_widgets import STYLE,ACCENT,MUTED,label,button,back_button,panel,separator,glyph,duration,BudgetRing,LocalArtwork,CardGrid,GameCard,normalize_icon,Disclosure,CursorGuard
from .qt_widgets import (NoWheelComboBox as QComboBox,NoWheelDoubleSpinBox as QDoubleSpinBox,
    NoWheelTimeEdit as QTimeEdit,NoWheelSlider as QSlider)
from .qt_statistics import StatisticsPage
from .focus import Focus, BROWSERS, app_key, SHELLS
from .qt_focus import FocusPage
from .overlay import CountdownOverlay,PositionPicker,choose_screen,foreground_screen_name,countdown_size,countdown_labels
from .rtss import Backend as RTSSBackend, countdown as rtss_countdown, installation as rtss_installation
from .statistics_sync import StatisticsData
from .statistics_cloud import CloudSyncWorker,SERVICE_URL,SYNC_COOLDOWN
from .statistics_auth import AuthWorker
from .schedule import day_settings,game_settings,any_countdown,any_rtss_countdown,bedtime_occurrence,DayScheduleError,DAY_NAMES
from .budget import remaining_budget,quota_plan,game_remaining,gameplay_budget
from .quota import reset_clock,period_day,reset_at,current_day
from .sound import play_notification
from .game_preview import SnapshotWorker,running_window
from .qt_game_preview import background_controls
from .wellbeing import Wellbeing
from .qt_wellbeing_runtime import WellbeingActions
from .qt_timers import TimerActions
from .timer_view import TimerView,tooltip as timer_tooltip,clock as timer_clock
from .game_safety import policy as safety
from .overlay_consent import Consents,MinimizeConsents,display_reason as overlay_reason

log=logging.getLogger(__name__)

def dark_window(widget):
    hwnd=int(widget.winId())
    try:
        fn=ctypes.WinDLL('dwmapi').DwmSetWindowAttribute
        fn.argtypes=[win32.W.HWND,win32.W.DWORD,ctypes.c_void_p,win32.W.DWORD]
        for attribute,value in ((20,1),(35,0x191610),(36,0xf2f4ed)):
            data=ctypes.c_int(value); fn(hwnd,attribute,ctypes.byref(data),ctypes.sizeof(data))
    except OSError: pass
    return hwnd

def setup_application():
    app=QApplication.instance() or QApplication([])
    if not hasattr(app,'_cursor_guard'):
        app._cursor_guard=CursorGuard(app); app.installEventFilter(app._cursor_guard)
    app.setApplicationName('Keep Improving'); app.setOrganizationName('GameTimeMonitor')
    app.setQuitOnLastWindowClosed(False); app.setStyle('Fusion'); app.setStyleSheet(STYLE)
    app.setFont(QFont('Segoe UI',10)); app.setWindowIcon(QIcon(str(Path(__file__).with_name('app.ico'))))
    return app

class CodeVisibilityGuard(QObject):
    """A revealed connection secret must not remain visible in a retired window."""
    def __init__(self,window,hide_code):
        super().__init__(window)
        self.hide_code=hide_code
        window.installEventFilter(self)

    def eventFilter(self,watched,event):
        if event.type() in (QEvent.WindowDeactivate,QEvent.Hide): self.hide_code()
        return False


class NestedScrollGuard(QObject):
    """Do not pass a wheel gesture from a scrollable child to its parent at an edge."""
    def eventFilter(self,watched,event):
        if event.type()!=QEvent.Wheel or not isinstance(watched,QWidget): return False
        current=watched
        inner=None
        while current:
            if isinstance(current,QAbstractScrollArea):
                if inner is None:
                    inner=current
                else:
                    vertical=event.pixelDelta().y() or event.angleDelta().y()
                    horizontal=event.pixelDelta().x() or event.angleDelta().x()
                    if inner.property('revealOnWheel') and isinstance(current,QScrollArea) and vertical:
                        viewport=current.viewport()
                        top=inner.mapTo(viewport,QPoint(0,0)).y()
                        target=inner.parentWidget() if inner.property('revealParentBottomOnWheel') else inner
                        bottom=target.mapTo(viewport,QPoint(0,0)).y()+target.height()
                        # First reveal the edge in the direction of travel. Once
                        # visible, the gesture belongs to the inner list only.
                        hidden=(vertical<0 and bottom>viewport.height()) or (vertical>0 and top<0)
                        pagebar=current.verticalScrollBar()
                        if hidden and pagebar.maximum()>pagebar.minimum():
                            pixels=event.pixelDelta().y()
                            step=pixels if pixels else int(vertical*36/120) or (1 if vertical>0 else -1)
                            before=pagebar.value(); pagebar.setValue(before-step)
                            if pagebar.value()!=before:
                                event.accept(); return True
                    bar=inner.verticalScrollBar() if vertical else inner.horizontalScrollBar()
                    delta=vertical or horizontal
                    if bar.maximum()>bar.minimum() and delta and ((delta>0 and bar.value()==bar.minimum()) or
                                                                  (delta<0 and bar.value()==bar.maximum())):
                        event.accept(); return True
                    return False
            current=current.parentWidget()
        return False


class AlertDialog(QDialog):
    def __init__(self,owner,passive=False,interactive=False):
        flags=Qt.Dialog|Qt.WindowStaysOnTopHint|Qt.WindowCloseButtonHint
        # Keep the native title bar: Windows supplies dragging and the close X.
        # NOACTIVATE permits deliberate mouse interaction without taking the
        # keyboard away from the current application.
        if passive and not interactive: flags|=Qt.WindowDoesNotAcceptFocus
        super().__init__(None,flags)
        if passive: self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.owner=owner; self.interactive=interactive; self.setObjectName('Surface'); self.setAttribute(Qt.WA_DeleteOnClose)
    def nativeEvent(self,event_type,message):
        native=win32.W.MSG.from_address(int(message))
        if native.message==0x21 and not self.interactive: return True,3  # WM_MOUSEACTIVATE -> MA_NOACTIVATE
        return super().nativeEvent(event_type,message)
    def closeEvent(self,event):
        if self.owner.popup_window is self: self.owner.popup_window=self.owner.popup_day=None
        event.accept()

class App(QMainWindow,MonitorActions,WellbeingActions,TimerActions):
    shutdown=Signal()

    def __init__(self,store,data_dir,background=False,service=None,hub=None,updates=False):
        super().__init__()
        self.closed=False
        self.scroll_guard=NestedScrollGuard(self)
        QApplication.instance().installEventFilter(self.scroll_guard)
        self.setCursor(Qt.ArrowCursor)
        self.store,self.data_dir=store,Path(data_dir)
        from .bedtime_legacy import migrate
        migrate(store,self.data_dir)
        from .global_day_start import migrate as migrate_day_start
        migrate_day_start(store)
        self.settings=store.settings(); self.catalog=Catalog(self.settings,store.games(True),store.overrides(),store.rules())
        from .scheduled_notifications import initialize_startup
        initialize_startup(self)
        self._preferences_known_games={game.id for game in store.games()}
        self.overlay_consents=Consents(store); self.catalog.overlay_consents=self.overlay_consents
        self.minimize_consents=MinimizeConsents(store)
        self.focus=Focus(store)
        self.statistics_data=StatisticsData(store,self.focus); self.statistics_sync=CloudSyncWorker()
        self.account_auth=AuthWorker(); self.account_session=store.account_session()
        self._auth_busy=False; self._auth_callback=None
        self._sync_busy=False; self._sync_status='Sync enabled.'; self._sync_success_at=''
        self._sync_startup_pending=self.settings.statistics_sync_enabled
        self._sync_event_pending=False
        self._preferences_pending=False
        self.statistics_event_timer=QTimer(self); self.statistics_event_timer.setSingleShot(True)
        self.statistics_event_timer.timeout.connect(self.sync_statistics_event)
        self.tracker=Tracker(store,self.catalog); self.hub=hub or HubWorker(data_dir); self.hub_fingerprint=None
        self.wellbeing=Wellbeing(store,self.catalog,self.focus)
        from .background_media import BackgroundMedia
        self.background_media=BackgroundMedia(self)
        from .qt_restrictions import RestrictionRuntime
        self.restrictions=RestrictionRuntime(self)
        from .browser_continuity import BrowserContinuity
        self.browser_continuity=BrowserContinuity(self)
        self.tracker.before_reconcile=self.wellbeing.flush
        self.tracker.on_aliases=self.budget_aliases
        self.browser_bridge=None; self._focus_notice=''
        if store.db.execute("SELECT 1 FROM settings WHERE key='browser_pairing'").fetchone(): self.enable_browser_bridge()
        self.service=service or DiscoveryService(self.settings)
        self.catalog.steam_libraries=self.service.discovery.libraries_from_metadata()
        self.popup_window=self.popup_day=self.notification_timer=None; self.escape_attempts=set()
        self.launcher=None; self.launching=None; self.last_rows=None
        self.clients=[]; self.client_worker=None; self._clients_busy=False; self._clients_loaded=False
        self.tick_timer=self.tray_timer=None; self._timers=set(); self._dialogs=[]
        self.hidden_ids=store.hidden_ids(); self.selected_id=None; self.show_hidden=False; self.cards={}
        self.status_key='Discovering games…'; self.status_values={}; self.status_text=self.t(self.status_key)
        from .qt_updates import Updates
        self.updates=Updates(self,updates)
        self.art=LocalArtwork(data_dir,self.service.discovery.roots); self.art.refresh_links(self.settings.games_root)
        self.setWindowTitle('Keep Improving'); self.setWindowIcon(QIcon(str(Path(__file__).with_name('app.ico'))))
        screen=QApplication.primaryScreen().availableGeometry()
        self.resize(min(1380,screen.width()-60),min(920,screen.height()-60)); self.setMinimumSize(1000,700)
        self.overlay_failed=False; self.overlay=None; self._overlay_preview_until=0
        self._overlay_desktop_until=0
        self._overlay_preview_target=None; self.game_snapshots=SnapshotWorker(self)
        self.rtss=RTSSBackend(self.data_dir); self._overlay_backend='none'; self._overlay_identity=''; self._overlay_updated=0
        self._rtss_publishing=False; self._rtss_checked=0; self._rtss_available=False
        self._rtss_consent_paths=frozenset(); self._rtss_consent_attempt=None
        if any_rtss_countdown(self.settings): self.rtss.protect()
        self.overlay_timer=QTimer(self); self.overlay_timer.setInterval(200); self.overlay_timer.timeout.connect(self.update_overlay)
        self.assets_timer=QTimer(self); self.assets_timer.setInterval(1000); self.assets_timer.timeout.connect(self.poll_assets)
        self._build(); dark_window(self)
        self._save_shortcut=QShortcut(QKeySequence.StandardKey.Save,self)
        self._save_shortcut.activated.connect(self.save_current_page)
        if self.settings.statistics_sync_enabled:
            from .preferences_sync import pending_key
            self._preferences_pending=bool(self.store.db.execute('SELECT 1 FROM settings WHERE key=?',
                (pending_key(self.settings.statistics_sync_group),)).fetchone())
            from .companion_commands import initialize
            from .statistics_sync import local_group
            initialize(self.store)
            self._preferences_pending |= bool(self.store.db.execute("SELECT 1 FROM companion_commands WHERE group_id=? AND status='pending'",(local_group(self.settings.statistics_sync_group),)).fetchone())
            self._preferences_pending |= bool(self.store.db.execute("SELECT 1 FROM settings WHERE key='device_rules_pending'").fetchone())
        try: self.overlay=CountdownOverlay(self)
        except Exception:
            self.overlay_failed=True; log.exception('Countdown initialization failed')
            self.set_status('Countdown unavailable; early warning popups remain active.')
        QApplication.instance().screenAdded.connect(self.refresh_overlay_screens)
        QApplication.instance().screenRemoved.connect(self.refresh_overlay_screens)
        self.tray=win32.Tray(self.show,self.tray_menu,self.devices_changed,identity=self.data_dir)
        self.refresh_manual_availability(); self.service.start(); self.render()
        self.updates.reschedule()
        if not background or not self.tray.available: self.show()
        self.assets_timer.start()
        self.tick_timer=self.call_later(200,self.tick); self.tray_timer=self.call_later(75,self.poll_tray)
        self.call_later(20,self.prepare_rtss_profiles)

    def t(self,text,**values): return ui_text(text,self.settings.language,**values)
    def source_name(self,source): return self.t('Manual') if source=='Kézi' else self.t('Games folder') if source=='Games' else source
    def call_later(self,milliseconds,callback):
        timer=QTimer(self); timer.setSingleShot(True); self._timers.add(timer)
        def fire():
            self._timers.discard(timer); timer.deleteLater()
            if not self.closed: callback()
        timer.timeout.connect(fire); timer.start(milliseconds); return timer

    def _build(self,state=None):
        if hasattr(self,'statistics'): self.statistics.flush_view()
        state=state or {}; self.cards={}; self.last_rows=None
        surface=QWidget(); surface.setObjectName('Surface'); row=QHBoxLayout(surface); row.setContentsMargins(0,0,0,0); row.setSpacing(0)
        rail=QFrame(); rail.setObjectName('Rail'); rail.setFixedWidth(196)
        side=QVBoxLayout(rail); side.setContentsMargins(16,26,16,18); side.setSpacing(9)
        brand=QHBoxLayout(); brand.setSpacing(10); logo=QLabel(); logo.setPixmap(self.windowIcon().pixmap(34,34)); brand.addWidget(logo)
        name=label('Keep Improving'); name.setFont(QFont('Segoe UI',11,QFont.Bold)); brand.addWidget(name,1); side.addLayout(brand)
        side.addSpacing(32)
        self.nav={}
        for index,text,icon in ((1,'Overview','stats'),(7,'Tasks','check'),(0,'Activities','library'),(5,'Budgets','clock'),(6,'Notifications','bell'),(4,'Focus mode','focus')):
            item=button(self.t(text),lambda checked=False,n=index:self.navigate_to(n),'nav'); item.setCheckable(True); item.setIcon(glyph(icon)); item.setMinimumHeight(45)
            self.nav[index]=item; side.addWidget(item)
        side.addStretch()
        self.next_reminder=button('',lambda:self.show_reminder(self._next_reminder_key))
        self.next_reminder.setFixedSize(164,60)
        self.next_reminder.setStyleSheet('QPushButton { background:#1b332e; color:#7de5bf; border-radius:10px; font-weight:600; padding:4px; } QPushButton:hover { background:#25473e; }')
        self.next_reminder.hide();side.addWidget(self.next_reminder)
        item=button(self.t('Settings'),lambda:self.feedback.run('Loading…',lambda:self.open_settings_section('general'),success=''),'nav'); item.setCheckable(True)
        item.setIcon(glyph('settings')); item.setMinimumHeight(45); self.nav[2]=item; side.addWidget(item)
        self.language=QComboBox(); self.language.popup_upwards=True
        self.language.setAccessibleName(self.t('Language / Nyelv')); self.language.setToolTip(self.t('Language / Nyelv'))
        self.language.setIconSize(QSize(24,16))
        for name,code in LANGUAGES.items(): self.language.addItem(QIcon(str(Path(__file__).with_name('icons')/f'flag-{code}.svg')),name,code)
        self.language.setCurrentIndex(self.language.findData(self.settings.language)); self.language.currentIndexChanged.connect(lambda index:self.set_language(self.language.itemData(index)))
        side.addWidget(self.language)
        row.addWidget(rail)
        right=QVBoxLayout(); right.setContentsMargins(0,0,0,0); right.setSpacing(0)
        self.bedtime_banner=QFrame(); self.bedtime_banner.setStyleSheet('QFrame {background:#382b45; border:0;}')
        bedtime_row=QHBoxLayout(self.bedtime_banner); bedtime_row.setContentsMargins(30,12,24,12)
        bedtime_note=label(self.t('Bedtime: eligible foreground windows are minimized every 10 seconds. Protected games require separate minimization consent. Change this in Settings.'))
        bedtime_note.setWordWrap(True); bedtime_row.addWidget(bedtime_note,1)
        right.addWidget(self.bedtime_banner); self.bedtime_banner.hide()
        right.addWidget(self.updates.banner())
        self.pages=QStackedWidget(); right.addWidget(self.pages,1)
        self.hub_page=self._build_library(state); self.pages.addWidget(self.hub_page)
        self.statistics=StatisticsPage(self); self.pages.addWidget(self.statistics)
        self.settings_page=self._build_settings(); self.pages.addWidget(self.settings_page)
        # Keep the previous internal index stable; client navigation now expands the library panel.
        self.pages.addWidget(QWidget())
        self.focus_page=FocusPage(self); self.pages.addWidget(self.focus_page)
        self.budget_page=self._build_budget_page(); self.pages.addWidget(self.budget_page)
        from .qt_notification_list import NotificationsPage
        self.notifications_page=NotificationsPage(self); self.pages.addWidget(self.notifications_page)
        from .qt_todos import TodoPage
        self.todo_page=TodoPage(self);self.pages.addWidget(self.todo_page)
        self.status_label=label(self.status_text,'muted'); self.status_label.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        self.status_label.setStyleSheet('font-size:11px; padding:8px 32px 12px; color:#7d9395;'); right.addWidget(self.status_label)
        self.status_label.setVisible(time.monotonic()<getattr(self,'_status_until',0))
        from .qt_feedback import OperationFeedback
        if hasattr(self,'feedback'):self.feedback.close_operation()
        self.feedback=OperationFeedback(self);right.addWidget(self.feedback)
        row.addLayout(right,1)
        previous=self.takeCentralWidget(); self.setCentralWidget(surface)
        if previous: previous.deleteLater()
        self.show_hidden=state.get('show_hidden',self.show_hidden); self.hidden_toggle.setChecked(self.show_hidden)
        self.search.setText(state.get('query','')); self.sort.setCurrentIndex(self.sort.findData(state.get('sort','name')))
        self.statistics.start.setText(state.get('start',self.statistics.start.text())); self.statistics.end.setText(state.get('end',self.statistics.end.text()))
        self.statistics._range=(self.statistics.start.text(),self.statistics.end.text())
        if 'day' in state: self.statistics.selected_day=state['day']
        if 'statistics_scope' in state:
            self.statistics.scope=self.statistics._requested_scope=state['statistics_scope']
        self.pages.setCurrentIndex(0 if state.get('page')==3 else state.get('page',1))
        for i,item in self.nav.items(): item.setChecked(i==self.pages.currentIndex())

    def _build_clients(self):
        page=QWidget(); layout=QVBoxLayout(page); layout.setContentsMargins(0,0,0,0); layout.setSpacing(8)
        row=QHBoxLayout(); row.addWidget(label(self.t('Open an installed launcher.'),'muted'),1)
        self.clients_refresh=button(self.t('Refresh'),self.refresh_clients); row.addWidget(self.clients_refresh); layout.addLayout(row)
        self.clients_status=label('','muted'); self.clients_status.setWordWrap(True); layout.addWidget(self.clients_status)
        content=QWidget(); self.clients_layout=QGridLayout(content)
        self.clients_layout.setContentsMargins(0,0,0,0); self.clients_layout.setSpacing(16); self.clients_layout.setAlignment(Qt.AlignTop)
        self.client_cards={}; self.client_buttons={}
        layout.addWidget(content); page.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
        self.render_clients(); return page

    def refresh_clients(self):
        if self.closed or self._clients_busy: return
        if self.client_worker is None:
            from .clients import ClientWorker
            self.client_worker=ClientWorker(self.data_dir)
        self._clients_busy=True; self.clients_refresh.setEnabled(False); self.clients_status.setText(self.t('Finding installed launchers…')); self.clients_status.show()
        self.client_worker.request(self.settings)
        self.update_assets_interval()

    def render_clients(self):
        if not hasattr(self,'clients_layout'): return
        previous=self.client_cards; cards={}; buttons={}
        for index,client in enumerate(self.clients):
            if client.id in previous and previous[client.id][0]==client:
                cards[client.id]=previous[client.id]; buttons[client.id]=self.client_buttons[client.id]; continue
            card=panel(); body=QHBoxLayout(card); body.setContentsMargins(12,10,12,10); body.setSpacing(10)
            icon=QLabel(); icon.setFixedSize(32,32)
            from PySide6.QtCore import QFileInfo
            pix=normalize_icon(self.art.provider.icon(QFileInfo(client.icon or client.target)).pixmap(48,48))
            if pix is not None and not pix.isNull(): icon.setPixmap(pix.scaled(32,32,Qt.KeepAspectRatio,Qt.SmoothTransformation))
            body.addWidget(icon); body.addWidget(label(client.name),1)
            launch=button(self.t('Open'),lambda checked=False,c=client:self.open_client(c)); launch.setAccessibleName(self.t('Open')+' '+client.name); body.addWidget(launch)
            cards[client.id]=(client,card); buttons[client.id]=launch
        if list(cards.values())!=list(previous.values()):
            content=self.clients_layout.parentWidget(); content.setUpdatesEnabled(False)
            try:
                for identity,(client,card) in previous.items():
                    if cards.get(identity)!=(client,card):
                        self.clients_layout.removeWidget(card); card.hide(); card.deleteLater()
                for index,(client,card) in enumerate(cards.values()): self.clients_layout.addWidget(card,index//2,index%2)
            finally: content.setUpdatesEnabled(True)
        self.client_cards=cards; self.client_buttons=buttons
        for column in range(2): self.clients_layout.setColumnStretch(column,1)
        self.clients_status.setText(self.t('Finding installed launchers…') if self._clients_busy else self.t('No supported launcher found. Install a client, then refresh.') if not self.clients else '')
        self.clients_status.setVisible(bool(self.clients_status.text()))
        self.clients_refresh.setEnabled(not self._clients_busy)

    def open_client(self,client):
        try:
            from .clients import start_client
            start_client(client); self.set_status('Opened {name}.',name=client.name)
        except (OSError,ValueError) as exc:
            self.set_status('Could not open {name}. Refresh the launcher list.',name=client.name); self.message(self.t(str(exc)))

    def poll_assets(self):
        if self.closed: return
        try:
            changed=self.art.poll()
            for key in changed:
                card=self.cards.get(key[0])
                if card and self.art.key(card.game)==key: card.art=self.art.cache[key]; card.update()
            if changed: self.update_launch_button(); self.prepare_rtss_profiles(changed)
            if self.client_worker:
                while not self.client_worker.results.empty():
                    clients,warning=self.client_worker.results.get_nowait(); self._clients_busy=False
                    if clients is not None:
                        self.clients=clients; self._clients_loaded=True
                        try: self.store.save_client_cache(clients)
                        except SQLiteError: log.warning('Could not remember launchers',exc_info=True)
                    self.render_clients()
                    if warning: self.clients_status.setText(self.t(warning)); self.clients_status.show()
        except (OSError,ValueError,RuntimeError): log.warning('Optional assets/launchers unavailable',exc_info=True)
        self.poll_account()
        self.poll_statistics_sync()
        self.updates.poll()
        self.update_assets_interval()

    def update_assets_interval(self):
        # Workers still return promptly; an empty queue needs no 100 ms wakeups.
        interval=100 if self.art.pending or self._clients_busy or self._sync_busy else 1000
        if self.assets_timer.interval()!=interval: self.assets_timer.setInterval(interval)

    def request_account(self,action,code,callback):
        if self.closed or self._auth_busy: return False
        self._auth_busy=self.account_auth.request(action,self.account_session,code)
        if self._auth_busy:
            self._auth_callback=callback
            for window in self._dialogs:
                update=getattr(window,'_account_update',None)
                if update: update()
        return self._auth_busy

    def poll_account(self):
        while not self.account_auth.results.empty():
            token,values,warning=self.account_auth.results.get_nowait()
            if token[2]!=self.account_auth.generation: continue
            self._auth_busy=False; value=values[0] if values else {}
            if 'session' in value:
                self.account_session=value['session']
                try: self.store.save_account_session(value['session'])
                except (OSError,SQLiteError):
                    warning='Could not save account sign-in. Try again.'
                    value={**value,'ok':False,'error':'storage'}
            callback,self._auth_callback=self._auth_callback,None
            for window in self._dialogs:
                update=getattr(window,'_account_update',None)
                if update: update()
            if callback: callback(value,warning)

    def statistics_sync_status(self):
        if self.store.credentials_unavailable: return self.t('Enter your connection code again on this Windows account to reconnect.')
        if not self.settings.statistics_sync_enabled: return self.t('Statistics sync is off.')
        if self._sync_status=='Statistics synchronized.':
            return self.t('Last sync: {time}',time=self._sync_success_at)
        return self.t(self._sync_status)

    def update_statistics_sync_status(self):
        for widget in (getattr(self.statistics,'sync_label',None),):
            if widget: widget.setText(self.statistics_sync_status())
        self.update_statistics_sync_controls()

    def update_statistics_sync_controls(self):
        page=getattr(self,'statistics',None)
        if not page: return
        delay=max(self.statistics_sync.retry_delay(SERVICE_URL,self.settings.statistics_sync_group),
                  self.statistics_data.sync_delay())
        allowed=self.settings.statistics_sync_enabled and not self._sync_busy and not delay
        if page.sync_now.isEnabled()!=bool(allowed): page.sync_now.setEnabled(bool(allowed))
        # Reuse the existing GUI timer only while a visible countdown is useful.
        if not self.isVisible() or self.isMinimized() or self.pages.currentIndex()!=1: return
        text=(self.t('Syncing…') if self._sync_busy else self.t('Sync now') if not self.settings.statistics_sync_enabled else
              self.t('Wait {seconds}s',seconds=int(delay)+1) if 0<delay<=60 else
              self.t('Wait {minutes} min',minutes=int(delay/60)+1) if delay else self.t('Sync now'))
        if page.sync_now.text()!=text: page.sync_now.setText(text)

    def request_statistics_sync(self, refresh=True):
        if self.closed or self._sync_busy or not self.settings.statistics_sync_enabled: return
        if self.statistics_sync.retry_delay(SERVICE_URL,self.settings.statistics_sync_group): return
        if self.statistics_data.sync_delay(): return
        self._sync_startup_pending=False
        try:
            if not SERVICE_URL: raise ValueError('The synchronization service is not configured yet.')
            self.statistics_data.defer_sync(SYNC_COOLDOWN)
            self._sync_event_pending=False; self._sync_refresh_pending=False;self.statistics_event_timer.stop()
            self.tracker.flush()
            now=datetime.now().astimezone()
            for key in self.settings.budget_reset_overrides:
                if key=='shared-games' or key.startswith('game:'):
                    self.tracker.quota_totals(now,key)
            self.tracker.flush()
            cache=getattr(self,'_sync_snapshot',None)
            if refresh or not cache or cache['group']!=self.settings.statistics_sync_group or time.monotonic()-getattr(self,'_sync_snapshot_at',0)>=900:
                cache=self.statistics_data.snapshot(self.settings.statistics_sync_group,self.settings.statistics_device_name)
                self._sync_snapshot=cache;self._sync_snapshot_at=time.monotonic()
            snapshot=cache
            self._sync_busy=self.statistics_sync.request(SERVICE_URL,self.settings.statistics_sync_group,snapshot,
                                                       self.statistics_data.revisions(self.settings.statistics_sync_group))
            self._sync_status='Synchronizing statistics…'
        except (ValueError,OSError):
            self._sync_status='Could not prepare statistics for synchronization.'
            log.warning('Could not prepare statistics snapshot',exc_info=True)
        self.update_statistics_sync_status()
        self.update_assets_interval()

    def statistics_activity_changed(self, playing):
        # Foreground transitions already observed for accounting; no process scans.
        # One quiet minute coalesces Alt-Tab/game-ending events into a single upload.
        self.schedule_statistics_event(0 if playing else 60)

    def schedule_statistics_event(self, quiet_seconds=0, refresh=True):
        if self.closed or not self.settings.statistics_sync_enabled: return
        self._sync_refresh_pending=getattr(self,'_sync_refresh_pending',False) or refresh
        self._sync_event_pending=True
        delay=max(quiet_seconds,self.statistics_data.sync_delay(),
                  self.statistics_sync.retry_delay(SERVICE_URL,self.settings.statistics_sync_group))
        self.statistics_event_timer.start(max(1,int(delay*1000)+1))

    def sync_statistics_event(self):
        if self.closed or not self.settings.statistics_sync_enabled:
            self._sync_event_pending=False; return
        if self._sync_busy: return  # Completion arms the one pending event.
        if (self.statistics_data.sync_delay() or
            self.statistics_sync.retry_delay(SERVICE_URL,self.settings.statistics_sync_group)):
            self.schedule_statistics_event(refresh=getattr(self,'_sync_refresh_pending',False)); return
        self._sync_event_pending=False
        refresh=getattr(self,'_sync_refresh_pending',True);self._sync_refresh_pending=False
        self.request_statistics_sync(refresh=refresh)

    def poll_statistics_sync(self):
        while not self.statistics_sync.results.empty():
            token,values,warning=self.statistics_sync.results.get_nowait()
            if token!=(SERVICE_URL,self.settings.statistics_sync_group,self.statistics_sync.generation): continue
            self._sync_busy=False; changed=False
            for value in values:
                try:
                    changed=self.statistics_data.ingest(value,token[1]) or changed
                    if value.get('preferences'): self._preferences_pending=True
                    if value.get('remote_commands'): self._preferences_pending=True
                    if value.get('scoped_rules'): self._preferences_pending=True
                except ValueError: warning='Some computer data could not be read. Try syncing manually later.'
            delay=self.statistics_sync.retry_delay(SERVICE_URL,self.settings.statistics_sync_group)
            if delay: self.statistics_data.defer_sync(delay)
            self._sync_status=warning or 'Statistics synchronized.'
            if not warning: self._sync_success_at=datetime.now().strftime('%Y-%m-%d %H:%M')
            if self._sync_event_pending and not self.statistics_event_timer.isActive():
                self.schedule_statistics_event()
            if not self.statistics_event_timer.isActive(): self.schedule_statistics_event(max(30,delay),refresh=False)
            if changed and self.isVisible() and not self.isMinimized() and self.pages.currentIndex()==1: self.statistics.refresh(live=True)
            if changed and self.isVisible() and not self.isMinimized() and self.pages.currentIndex()==0: self.refresh_activity_lists()
            self.update_statistics_sync_status()
        if self._preferences_pending: self.apply_synchronized_preferences()
        self.update_statistics_sync_controls()
        if self._sync_startup_pending:
            self._sync_startup_pending=False
            self.request_statistics_sync()

    def settings_have_draft(self):
        try:
            editor=self.budget_editor
            automatic=editor.periods.migrated and editor.drafts.snapshot()==editor.drafts.baseline and not editor.drafts.raw
            base=self.settings if automatic else editor.settings(self.schedule_editor.settings(self.settings))
            proposed=replace(base,games_root=self.games_path.text().strip(),
                steam_roots=[p.strip() for p in self.paths['steam'].text().split(';') if p.strip()],
                epic_manifest_dirs=[p.strip() for p in self.paths['epic'].text().split(';') if p.strip()],
                ubisoft_roots=[p.strip() for p in self.paths['ubisoft'].text().split(';') if p.strip()],
                hub_enabled=self.hub_enabled.isChecked(),check_updates=self.updates.automatic.isChecked(),
                pause_when_idle=self.pause_when_idle.isChecked(),idle_timeout_seconds=round(self.idle_minutes.value()*60),
                media_prevents_idle=self.media_prevents_idle.isChecked(),
                budget_reset_minute=self.global_day_start.time().hour()*60+self.global_day_start.time().minute(),
                **self.overlay_values(),**self.sound_values())
            return proposed!=self.settings or self.activity_tracking.isChecked()!=self.focus.settings.tracking
        except (ValueError,TypeError): return True

    def apply_synchronized_preferences(self):
        if not self._preferences_pending or not self.settings.statistics_sync_enabled: return
        if (self.isVisible() and self.pages.currentIndex() in (2,5)) or self.settings_have_draft(): return
        if any(window.isVisible() for window in self._dialogs): return
        from .preferences_sync import apply
        try:
            self.tracker.flush(); self.focus.flush(); self.wellbeing.flush()
            previous_settings=self.settings
            changed=apply(self.store,self.settings.statistics_sync_group,self.statistics_data.device_id(),self.focus)
            from .companion_commands import apply_pending
            changed=apply_pending(self.store,self.settings.statistics_sync_group,self.focus) or changed
            from .device_sharing import observe,apply as apply_rules
            observe(self.store,self.store.settings())
            changed=apply_rules(self.store) or changed
            if changed: self.schedule_statistics_event()
            self._preferences_pending=False
            if not changed: return
            previous_language=self.settings.language
            from .global_day_start import migrate as migrate_day_start
            self.settings=self.catalog.settings=migrate_day_start(self.store)
            self.renewal_settings_changed(previous_settings,self.settings)
            from .qt_day_start import apply_day_start
            apply_day_start(self,previous_settings)
            self.catalog.overrides=self.store.overrides(); self.hidden_ids=self.store.hidden_ids()
            self.tracker.unclassified.clear(); self.tracker.previous=None; self.service.configure(self.settings)
            self.update_focus_policy(); self.focus_page.refresh(force=True)
            self.budget_editor.drafts.close()
            old=self.settings_page; replacement=self._build_settings()
            self.pages.insertWidget(2,replacement); self.pages.removeWidget(old); self.settings_page=replacement; old.deleteLater()
            old_budgets=self.budget_page; replacement=self._build_budget_page()
            self.pages.insertWidget(5,replacement); self.pages.removeWidget(old_budgets); self.budget_page=replacement; old_budgets.deleteLater()
            if previous_language!=self.settings.language:
                retranslate_widgets(self,self.settings.language)
                blocked=self.language.blockSignals(True)
                self.language.setCurrentIndex(self.language.findData(self.settings.language)); self.language.blockSignals(blocked)
                self.statistics.retranslate_report()
            self.last_rows=None; self.update_overlay(); self.render(); self.updates.saved()
            if self.isVisible() and self.pages.currentIndex()==1: self.statistics.refresh()
            self.set_status('Settings synchronized from your linked computers.')
        except (ValueError,TypeError,OverflowError,OSError,SQLiteError):
            self._preferences_pending=False
            self._sync_status='Some synchronized settings could not be applied; local settings were kept.'
            self.update_statistics_sync_status()
            log.warning('Could not apply synchronized settings',exc_info=True)

    def statistics_sync_dialog(self):
        from .qt_account import statistics_dialog
        statistics_dialog(self)

    def catalog_changed(self):
        MonitorActions.catalog_changed(self)
        games=self.store.games(); new=[game for game in games if game.id not in self._preferences_known_games]
        self._preferences_known_games.update(game.id for game in games)
        if not new or not self.settings.statistics_sync_enabled: return
        from .device_sharing import state as shared_state
        from .device_scopes import connection
        if shared_state(self.store,connection(self.settings.statistics_sync_group)):
            self._preferences_pending=True
        from .preferences_sync import read,key,stage
        from .statistics_sync import game_key
        state=read(self.store,key(self.settings.statistics_sync_group))
        identities={game_key(game.id,game.name,game.source) for game in new}
        wanted={f'game.{kind}.{gid}' for gid in identities for kind in ('enabled','hidden','limit','overlay')}
        relevant={name:value for name,value in state.items() if name in wanted}
        if relevant and stage(self.store,self.settings.statistics_sync_group,relevant,force=True): self._preferences_pending=True

    def refresh_sources(self):
        self.art.invalidate(); self._art_queue=list(self.cards); self.call_later(10,self.load_next_art)
        if self._clients_loaded or self.client_worker: self.refresh_clients()
        MonitorActions.refresh_sources(self)

    def _build_library(self,state):
        page=QWidget(); layout=QVBoxLayout(page); layout.setContentsMargins(32,25,24,17); layout.setSpacing(17)
        top=QHBoxLayout(); top.addWidget(label(self.t('Activities'),'title'),1)
        add=button(self.t('Add'),self.add_activity); add.setIcon(glyph('plus','#cee1db',17)); top.addWidget(add); layout.addLayout(top)
        categories=QHBoxLayout(); categories.setSpacing(6); self.activity_categories={}
        for kind,title in (('game','Games'),('app','Applications'),('site','Websites')):
            item=button(self.t(title),lambda checked=False,k=kind:self.select_activity_category(k),'section-link')
            item.setCheckable(True); item.setAutoExclusive(True); categories.addWidget(item,1); self.activity_categories[kind]=item
        self.activity_categories['game'].setChecked(True); layout.addLayout(categories)
        self.activity_pages=QStackedWidget(); layout.addWidget(self.activity_pages,1)
        games_page=QWidget(); game_layout=QVBoxLayout(games_page); game_layout.setContentsMargins(0,0,0,0); self.activity_pages.addWidget(games_page)
        self.restriction_banner=QFrame(); self.restriction_banner.setStyleSheet('QFrame {background:#45232b; border:0;}')
        banner_layout=QHBoxLayout(self.restriction_banner); banner_layout.setContentsMargins(20,12,20,12)
        self.restriction_label=label(); self.restriction_label.setWordWrap(True); self.restriction_label.setStyleSheet('color:#ffc5cc;')
        banner_layout.addWidget(self.restriction_label,1)
        game_layout.addWidget(self.restriction_banner); self.restriction_banner.hide()
        from .qt_activities import ActivityList
        self.activity_lists={kind:ActivityList(self,kind) for kind in ('app','site')}
        for listing in self.activity_lists.values(): self.activity_pages.addWidget(listing)
        self.scroll=QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content=QWidget(); body=QVBoxLayout(content); body.setContentsMargins(0,0,8,0); body.setSpacing(17); body.setAlignment(Qt.AlignTop)
        self.scroll.setWidget(content); game_layout.addWidget(self.scroll,1); layout=body
        budget=panel('Budget'); budget_row=QHBoxLayout(budget); budget_row.setContentsMargins(20,14,22,14); budget_row.setSpacing(20)
        self.ring=BudgetRing(); budget_row.addWidget(self.ring)
        self.total_label=label('00:00:00','metric'); self.remaining_label=label('00:00:00','metric')
        for title,value in [('Today',self.total_label),('Remaining',self.remaining_label)]:
            box=QVBoxLayout(); box.setSpacing(4); box.addWidget(label(self.t(title),'muted')); box.addWidget(value)
            if title=='Remaining':
                self.remaining_reason=label('','muted'); self.remaining_reason.hide(); box.addWidget(self.remaining_reason)
            budget_row.addLayout(box,1)
        self.active_label=label('','muted'); self.active_label.setWordWrap(True); self.active_label.setMaximumWidth(220)
        budget_row.addWidget(self.active_label,1); layout.addWidget(budget)
        self.clients_toggle=QToolButton(); self.clients_toggle.setText(self.t('Launchers')); self.clients_toggle.setCheckable(True)
        self.clients_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon); self.clients_toggle.setArrowType(Qt.RightArrow)
        self.clients_toggle.setCursor(Qt.PointingHandCursor); self.clients_toggle.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
        self.clients_toggle.setStyleSheet('text-align:left; padding:8px 12px;'); self.clients_toggle.clicked.connect(self.set_clients_expanded)
        layout.addWidget(self.clients_toggle)
        self.clients_page=self._build_clients(); self.clients_page.hide(); layout.addWidget(self.clients_page)
        toolbar=QHBoxLayout(); toolbar.setSpacing(10)
        self.search=QLineEdit(); self.search.setPlaceholderText(self.t('Search your games…')); self.search.setClearButtonEnabled(True)
        self.search.addAction(glyph('search',MUTED,18),QLineEdit.LeadingPosition); toolbar.addWidget(self.search,1)
        self.source_filter=QComboBox(); self.source_filter.setMinimumWidth(170); self.source_filter.addItem(self.t('All sources'),None); toolbar.addWidget(self.source_filter)
        self.hidden_toggle=QCheckBox(self.t('Show hidden games')); self.hidden_toggle.setToolTip(self.t('Show hidden games (hiding does not stop tracking)')); toolbar.addWidget(self.hidden_toggle)
        self.sort=QComboBox(); self.sort.addItem(self.t('Name: A–Z'),'name'); self.sort.addItem(self.t('Most played today'),'today'); self.sort.setFixedWidth(186); toolbar.addWidget(self.sort); layout.addLayout(toolbar)
        self.grid=CardGrid(); layout.addWidget(self.grid)
        self.empty=label(self.t('No games match this view.'),'muted'); self.empty.setAlignment(Qt.AlignCenter); self.empty.hide(); layout.addWidget(self.empty)
        self.search.textChanged.connect(self.refresh_view); self.source_filter.currentIndexChanged.connect(self.refresh_view)
        self.hidden_toggle.toggled.connect(self.refresh_view); self.sort.currentIndexChanged.connect(self.refresh_view)
        self._restore_source=state.get('source')
        return page

    def select_activity_category(self,kind):
        self.activity_pages.setCurrentIndex(('game','app','site').index(kind)); self.activity_categories[kind].setChecked(True)
        if kind in self.activity_lists: self.activity_lists[kind].refresh()
        elif hasattr(self,'pages'): self.render()

    def refresh_activity_lists(self):
        for listing in self.activity_lists.values():
            if listing.isVisible(): listing.refresh()

    def open_activities(self,kind='game'):
        self.switch_page(0); self.select_activity_category(kind); self.show()

    def add_activity(self):
        kind=('game','app','site')[self.activity_pages.currentIndex()]
        if kind=='game': self.add_manual()
        else: self.activity_lists[kind].add()

    def _build_settings(self):
        page=QWidget(); outer=QVBoxLayout(page); outer.setContentsMargins(32,25,32,22); outer.setSpacing(16)
        header=QHBoxLayout(); self.settings_back=back_button(self.t,self.cancel_general_settings); header.addWidget(self.settings_back)
        heading=label(self.t('Settings'),'title'); heading.setToolTip('Keep Improving '+__version__); header.addWidget(heading,1); outer.addLayout(header)
        shortcuts=QHBoxLayout(); shortcuts.setSpacing(6); self.settings_shortcuts={}
        for key,title in (('general','General'),('reminders','Reminders'),('games','Game folders'),('other','Updates')):
            item=button(self.t(title),lambda checked=False,k=key:self.show_settings_section(k),'section-link')
            item.setCheckable(True); item.setAutoExclusive(True)
            item.setAccessibleName(self.t('Go to {section}',section=self.t(title)))
            shortcuts.addWidget(item,1); self.settings_shortcuts[key]=item
        outer.addLayout(shortcuts)
        scroll=QScrollArea(); scroll.setWidgetResizable(True); outer.addWidget(scroll,1)
        self.settings_scroll=scroll
        body=QWidget(); body_layout=QVBoxLayout(body); body_layout.setContentsMargins(0,0,8,0); body_layout.setSpacing(18); scroll.setWidget(body)
        self.settings_body=body
        general=panel(); general_layout=QVBoxLayout(general); general_layout.setContentsMargins(22,20,22,22); general_layout.setSpacing(12)
        general_layout.addWidget(label(self.t('Day starts at'),'section'))
        note=help_text(self.t('One daily boundary for statistics, all budgets and daily reminders.'),'muted'); note.setWordWrap(True); general_layout.addWidget(note)
        from .qt_widgets import NoWheelTimeEdit
        self.global_day_start=NoWheelTimeEdit(); self.global_day_start.setDisplayFormat('HH:mm'); self.global_day_start.setAccessibleName(self.t('Day starts at'))
        minute=self.settings.budget_reset_minute; self.global_day_start.setTime(QTime(minute//60,minute%60)); general_layout.addWidget(self.global_day_start)
        note=label(self.t('Earlier statistics and already used time are kept.'),'muted'); note.setWordWrap(True); general_layout.addWidget(note)
        self.activity_tracking=QCheckBox(self.t('Measure application and website time'))
        self.activity_tracking.setChecked(self.focus.settings.tracking); general_layout.addWidget(self.activity_tracking)
        general_layout.addWidget(separator())
        self.pause_when_idle=QCheckBox(self.t('Pause time tracking when idle'))
        self.pause_when_idle.setChecked(self.settings.pause_when_idle);general_layout.addWidget(self.pause_when_idle)
        idle_row=QHBoxLayout();idle_row.addWidget(label(self.t('Pause after (minutes)'),'muted'))
        self.idle_minutes=QDoubleSpinBox();self.idle_minutes.setDecimals(0);self.idle_minutes.setRange(1,1440)
        self.idle_minutes.setAccessibleName(self.t('Pause after (minutes)'));self.idle_minutes.setValue(self.settings.idle_timeout_seconds/60)
        self.idle_minutes.setEnabled(self.settings.pause_when_idle);self.pause_when_idle.toggled.connect(self.idle_minutes.setEnabled)
        idle_row.addWidget(self.idle_minutes);general_layout.addLayout(idle_row)
        self.media_prevents_idle=QCheckBox(self.t('Count media playback as activity'))
        self.media_prevents_idle.setChecked(self.settings.media_prevents_idle)
        self.media_prevents_idle.setEnabled(self.settings.pause_when_idle)
        self.pause_when_idle.toggled.connect(self.media_prevents_idle.setEnabled)
        general_layout.addWidget(self.media_prevents_idle)
        general_layout.addWidget(help_text(self.t('Applies to games, applications, websites and enabled background playback on this computer. Audible media can count as activity; after playback stops, the idle timeout starts. Muted or paused playback does not count. Background playback measurement is configured separately for each activity. Browser mode detects playback in that browser. Focus timers and scheduled restrictions keep running.'),'muted'))
        from .qt_schedule import WeeklyScheduleEditor
        self.schedule_editor=WeeklyScheduleEditor(self.settings,self.t)
        for name in ('limit','warning','restriction_enabled','restriction_minutes','bedtime_enabled','bedtime_times','bedtime_minimize','bedtime_controls','bedtime_caps_budget'):
            setattr(self,name,getattr(self.schedule_editor,name))
        from .qt_budgets import TimeBudgets
        self.budget_editor=TimeBudgets(self,self.schedule_editor)
        messages=panel(); message_layout=QVBoxLayout(messages); message_layout.setContentsMargins(22,20,22,22); message_layout.setSpacing(12)
        message_layout.addWidget(label(self.t('Reminder messages'),'section'))
        actions=QHBoxLayout(); actions.addWidget(button(self.t('Notifications'),lambda:self.switch_page(6)))
        actions.addWidget(button(self.t('Test bedtime reminder'),self.test_bedtime_popup,'quiet')); actions.addStretch(); message_layout.addLayout(actions); body_layout.addWidget(messages)
        from .qt_personalization import sound_panel
        sounds=sound_panel(self); body_layout.addWidget(sounds)
        from .qt_display_settings import DisplaySettings
        self.display_settings=DisplaySettings(self)
        countdown=self.build_overlay_settings()
        self.budget_editor.attach_shared_countdown(self.overlay_enabled,countdown)
        message_layout.addWidget(self.countdown_alerts)
        locations=panel(); places=QVBoxLayout(locations); places.setContentsMargins(22,20,22,22); places.setSpacing(12)
        places.addWidget(label(self.t('Games folder'),'section'))
        browse=QHBoxLayout(); self.games_path=QLineEdit(self.settings.games_root); browse.addWidget(self.games_path,1); browse.addWidget(button(self.t('Browse…'),self.browse_root)); places.addLayout(browse)
        self.hub_enabled=QCheckBox(self.t('Maintain game shortcuts')); self.hub_enabled.setToolTip(self.t('Also maintain a shortcuts folder (optional)')); self.hub_enabled.setChecked(self.settings.hub_enabled); places.addWidget(self.hub_enabled)
        advanced=QToolButton(); advanced.setText(self.t('Advanced')); advanced.setCheckable(True); advanced.setArrowType(Qt.RightArrow); advanced.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        places.addWidget(advanced); extra=QWidget(); extra_layout=QVBoxLayout(extra); extra_layout.setContentsMargins(0,6,0,0); extra_layout.setSpacing(12)
        extra.hide(); places.addWidget(extra)
        def expand(checked): extra.setVisible(checked); advanced.setArrowType(Qt.DownArrow if checked else Qt.RightArrow)
        advanced.toggled.connect(expand)
        self.paths={}
        for key,text,values in [('steam','Additional Steam installations (separated by semicolons)',self.settings.steam_roots),('epic','Additional Epic manifest folders (separated by semicolons)',self.settings.epic_manifest_dirs),('ubisoft','Additional Ubisoft Connect installations (separated by semicolons)',self.settings.ubisoft_roots)]:
            extra_layout.addWidget(label(self.t(text),'muted')); edit=QLineEdit(';'.join(values)); extra_layout.addWidget(edit); self.paths[key]=edit
        body_layout.addWidget(locations)
        updates=self.updates.settings_panel()
        # A section switch changes visibility only. Unsaved values and widgets
        # survive navigation, translation and opening optional details.
        self.settings_sections={}
        for key,widgets in (('general',(general,)),('reminders',(sounds,self.display_settings,messages)),('games',(locations,)),('other',(updates,))):
            section=QWidget(); section_layout=QVBoxLayout(section); section_layout.setContentsMargins(0,0,0,0); section_layout.setSpacing(16)
            for widget in widgets: section_layout.addWidget(widget)
            body_layout.addWidget(section); self.settings_sections[key]=section
        body_layout.addStretch(); self.show_settings_section('general')
        footer=QHBoxLayout(); self.settings_error=label('','danger'); self.settings_error.setWordWrap(True); footer.addWidget(self.settings_error,1)
        self.general_save=button(self.t('Save'),self.request_general_save,'primary')
        self.general_save.setToolTip(self.t('Save changes (Ctrl+S)'));footer.addWidget(self.general_save); outer.addLayout(footer)
        return page

    def _build_budget_page(self):
        page=QWidget(); layout=QVBoxLayout(page); layout.setContentsMargins(32,25,32,22); layout.setSpacing(18)
        heading=QHBoxLayout(); self.budget_back=back_button(self.t,self.cancel_budget_settings); heading.addWidget(self.budget_back)
        self.budget_back.setAccessibleName(self.t('Back')); self.budget_back.setToolTip(self.t('Back'))
        self.budget_editor.back_button=self.budget_back
        heading.addWidget(label(self.t('Budgets'),'title'))
        self.budget_editor.attach_heading(heading)
        layout.addLayout(heading)
        scroll=QScrollArea(); scroll.setWidgetResizable(True); self.budget_scroll=scroll
        body=QWidget(); content=QVBoxLayout(body); content.setContentsMargins(0,0,8,0)
        content.addWidget(self.budget_editor); content.addStretch(); scroll.setWidget(body); layout.addWidget(scroll,1)
        footer=QHBoxLayout(); self.budget_error=label('','danger'); self.budget_error.setWordWrap(True); footer.addWidget(self.budget_error,1)
        self.budget_discard=button(self.t('Discard draft'),self.budget_editor.drafts.discard,'quiet'); footer.addWidget(self.budget_discard); self.budget_discard.hide()
        self.budget_save=button(self.t('Save changes'),self.request_budget_save,'primary');self.budget_save.setToolTip(self.t('Save changes (Ctrl+S)')); footer.addWidget(self.budget_save); layout.addLayout(footer)
        self.budget_editor.views.layout().currentChanged.connect(self.update_budget_save)
        self.update_budget_save()
        self.budget_draft_note=label('','muted'); self.budget_draft_note.setWordWrap(True); layout.addWidget(self.budget_draft_note)
        return page

    def update_budget_save(self,*args):
        self.budget_save.setVisible(self.budget_editor.views.currentIndex()==1 or bool(self.budget_editor.drafts.last))

    def save_budgets(self):
        if not self.budget_editor.drafts.prepare_save(): return False
        self.budget_editor.collect()
        missing=next((rule for rule in self.budget_editor.rules if not rule['members']),None)
        if missing:
            self.budget_error.setText(self.t('Choose what this budget applies to')); self.budget_editor.show_editor(missing['id']); return False
        self.save_settings(scope='budgets')
        self.budget_error.setText(self.settings_error.text())
        if not self.settings_error.text(): self.budget_editor.show_list()
        return not bool(self.settings_error.text())

    def request_budget_save(self):
        return self.feedback.run('Saving…',self.save_budgets,origin=self.budget_save,error=lambda:self.budget_error.text())

    def request_general_save(self):
        return self.feedback.run('Saving…',lambda:self.save_settings(scope='general'),origin=self.general_save,error=lambda:self.settings_error.text())

    def save_current_page(self):
        if QApplication.activeModalWidget() or self.feedback.busy:return
        page=self.pages.currentIndex()
        if page==5:self.request_budget_save()
        elif page==2:self.request_general_save()
        elif page==6:self.notifications_page.request_save()

    def navigate_to(self,index):
        if self.pages.currentIndex()==index:return
        return self.feedback.run('Loading…',lambda:self.switch_page(index),success='')

    def cancel_general_settings(self):
        settings=self.settings
        self.activity_tracking.setChecked(self.focus.settings.tracking)
        self.pause_when_idle.setChecked(settings.pause_when_idle);self.idle_minutes.setValue(settings.idle_timeout_seconds/60)
        self.media_prevents_idle.setChecked(settings.media_prevents_idle)
        self.global_day_start.setTime(QTime(settings.budget_reset_minute//60,settings.budget_reset_minute%60))
        self.games_path.setText(settings.games_root)
        for key,values in (('steam',settings.steam_roots),('epic',settings.epic_manifest_dirs),('ubisoft',settings.ubisoft_roots)):
            self.paths[key].setText(';'.join(values))
        self.hub_enabled.setChecked(settings.hub_enabled)
        self.overlay_warning.setChecked(settings.overlay_replace_warning); self.limit_popup.setChecked(settings.limit_popup_enabled)
        self.updates.automatic.setChecked(settings.check_updates); self.reset_sound(settings)
        self.settings_error.clear(); self._overlay_preview_until=0; self.update_overlay()
        self.switch_page(getattr(self,'_return_pages',{}).get(2,1),remember=False)
        self.set_status('Changes discarded.')

    def cancel_budget_settings(self):
        if self.budget_editor.views.currentIndex()==1:
            self.budget_editor.show_list()
            if self.settings_error.text()==self.budget_error.text(): self.settings_error.clear()
            self.budget_error.clear(); return
        self.budget_editor.drafts.flush()
        self.switch_page(getattr(self,'_return_pages',{}).get(5,1),remember=False)

    def show_settings_section(self,key):
        if key=='schedule': self.open_budget(); return
        if key=='countdown':
            self.switch_page(5); self.budget_editor.show_shared_appearance(); return
        for name,section in self.settings_sections.items():
            section.setVisible(name==key)
        for name,shortcut in self.settings_shortcuts.items(): shortcut.setChecked(name==key)
        self.settings_scroll.verticalScrollBar().setValue(0)
        self.display_settings.refresh()

    def update_bedtime_banner(self,active):
        if self.bedtime_banner.isHidden()==bool(active): self.bedtime_banner.setVisible(active)

    def build_overlay_settings(self):
        card=panel(); layout=QVBoxLayout(card); layout.setContentsMargins(22,20,22,22); layout.setSpacing(12)
        layout.addWidget(button(self.t('Back to budget'),lambda:self.budget_editor.show_editor('shared-games'),'quiet'),0,Qt.AlignLeft)
        layout.addWidget(label(self.t('Games · shared budget'),'section'))
        self.overlay_enabled=QCheckBox(self.t('Show the shared game countdown')); self.overlay_enabled.setToolTip(self.t('Individual application and website countdowns have their own switches.')); self.overlay_enabled.setChecked(self.settings.overlay_enabled); layout.addWidget(self.overlay_enabled)
        alerts=Disclosure(self.t('Countdown notifications')); self.countdown_alerts=alerts
        self.overlay_warning=QCheckBox(self.t('Warning color instead of early popup')); self.overlay_warning.setChecked(self.settings.overlay_replace_warning); alerts.body.addWidget(self.overlay_warning)
        self.limit_popup=QCheckBox(self.t('Popup when time expires')); self.limit_popup.setChecked(self.settings.limit_popup_enabled); alerts.body.addWidget(self.limit_popup)
        test=button(self.t('Test alert'),self.test_popup,'quiet'); test.setIcon(glyph('bell',MUTED,18)); alerts.body.addWidget(test,0,Qt.AlignLeft)
        self.overlay_details=Disclosure(self.t('Position and appearance'))
        self.overlay_controls=QWidget(); controls=QVBoxLayout(self.overlay_controls); controls.setContentsMargins(0,4,0,0); controls.setSpacing(10)
        fields=QHBoxLayout(); fields.addWidget(label(self.t('Monitor'),'muted')); self.overlay_screen=QComboBox(); fields.addWidget(self.overlay_screen,1); controls.addLayout(fields)
        self.overlay_picker=PositionPicker(self.settings.overlay_x,self.settings.overlay_y,QApplication.primaryScreen(),self.settings.overlay_font_size,translate=self.t)
        self.overlay_picker.setAccessibleName(self.t('Countdown position'))
        self.overlay_screen.currentIndexChanged.connect(self.overlay_screen_changed)
        self.refresh_overlay_screens()
        self.overlay_screen.setCurrentIndex(max(0,self.overlay_screen.findData(self.settings.overlay_screen)))
        controls.addWidget(self.overlay_picker)
        controls.addWidget(background_controls(self,self.overlay_picker,lambda:None,lambda:self.overlay_screen.currentData(),self.update_overlay_coordinates))
        hint=label(self.t('Drag the countdown to where you want it.'),'muted')
        self.overlay_picker.setToolTip(self.t('Drag the timer or enter its position from the display’s top-left corner. Arrow keys move 1 px; Shift + arrow moves 10 px. Preview shows changes before saving.'))
        hint.setWordWrap(True); controls.addWidget(hint)
        precise=QHBoxLayout(); precise.setSpacing(14); self.overlay_coordinates=[]
        for axis,text in enumerate(('Horizontal (px)','Vertical (px)')):
            group=QVBoxLayout(); group.addWidget(label(self.t(text),'muted'))
            edit=QDoubleSpinBox(); edit.setDecimals(0); edit.setSingleStep(1); edit.setKeyboardTracking(False); edit.setButtonSymbols(QAbstractSpinBox.NoButtons)
            edit.setAccessibleName(self.t(text))
            self.overlay_coordinates.append(edit); edit.valueChanged.connect(lambda value,n=axis:self.overlay_coordinate_changed(n,value))
            group.addWidget(edit); precise.addLayout(group,1)
        group=QVBoxLayout(); group.addWidget(label(self.t('Text size'),'muted'))
        self.overlay_font_size=QDoubleSpinBox(); self.overlay_font_size.setDecimals(0); self.overlay_font_size.setRange(8,72)
        self.overlay_font_size.setKeyboardTracking(False)
        self.overlay_font_size.setButtonSymbols(QAbstractSpinBox.NoButtons); self.overlay_font_size.setSuffix(' pt')
        self.overlay_font_size.setAccessibleName(self.t('Text size')); self.overlay_font_size.setValue(self.settings.overlay_font_size)
        self.overlay_font_size.valueChanged.connect(self.overlay_size_changed); group.addWidget(self.overlay_font_size); precise.addLayout(group,1)
        controls.addLayout(precise)
        controls.addWidget(separator()); controls.addWidget(label(self.t('Colors and opacity'),'section'))
        self.overlay_picker.positionChanged.connect(self.overlay_position_changed); self.update_overlay_coordinates()
        colors=QHBoxLayout(); self.overlay_colors={'normal':self.settings.overlay_color_normal,'warning':self.settings.overlay_color_warning}; self.overlay_color_buttons={}
        for kind,text in (('normal','Normal color'),('warning','Warning color')):
            colors.addWidget(label(self.t(text),'muted'))
            item=button('',lambda checked=False,k=kind:self.choose_overlay_color(k)); item.setAccessibleName(self.t(text))
            self.overlay_color_buttons[kind]=item; colors.addWidget(item)
        colors.addWidget(button(self.t('Reset colors'),self.reset_overlay_colors)); colors.addStretch(); controls.addLayout(colors)
        self.overlay_preview_state=QComboBox(); self.overlay_preview_state.setAccessibleName(self.t('Preview state'))
        self.overlay_preview_state.addItem(self.t('Normal color'),'normal'); self.overlay_preview_state.addItem(self.t('Warning color'),'warning'); self.overlay_preview_state.setCurrentIndex(1)
        self.overlay_preview_state.currentIndexChanged.connect(self.update_overlay_colors); self.update_overlay_colors(refresh=False)
        opacity=QHBoxLayout(); opacity.addWidget(label(self.t('Text opacity'),'muted'))
        self.overlay_opacity=QSlider(Qt.Horizontal); self.overlay_opacity.setAccessibleName(self.t('Text opacity'))
        self.overlay_opacity.setRange(25,100); self.overlay_opacity.setValue(round(self.settings.overlay_opacity*100)); opacity.addWidget(self.overlay_opacity,1)
        self.overlay_opacity_label=label(str(self.overlay_opacity.value())+'%'); self.overlay_opacity.valueChanged.connect(lambda value:self.overlay_opacity_label.setText(str(value)+'%'))
        self.overlay_opacity.valueChanged.connect(lambda value:self.update_overlay()); opacity.addWidget(self.overlay_opacity_label); controls.addLayout(opacity)
        controls.addWidget(separator()); controls.addWidget(label(self.t('Countdown preview'),'section'))
        actions=QHBoxLayout(); actions.addWidget(button(self.t('Preview (10s)'),self.preview_overlay))
        actions.addWidget(label(self.t('Preview state'),'muted')); actions.addWidget(self.overlay_preview_state)
        actions.addStretch(); actions.addWidget(button(self.t('Reset position'),lambda:self.overlay_picker.set_position(1,0))); controls.addLayout(actions)
        self.overlay_preview_status=label(self.t('Preview brings a running game to the foreground. Alt+Tab ends the preview.'),'muted'); self.overlay_preview_status.setWordWrap(True); controls.addWidget(self.overlay_preview_status)
        advanced=Disclosure(self.t('Fullscreen and protected games'))
        note=label(self.t('Exclusive fullscreen may require RTSS.'),'muted'); note.setToolTip(self.t('The countdown never takes focus or mouse input. Exclusive fullscreen may hide desktop overlays; windowed or borderless mode is more reliable.')); note.setWordWrap(True); advanced.body.addWidget(note)
        advanced.body.addWidget(button(self.t('In-game display…'),self.rtss_dialog,'quiet'),0,Qt.AlignLeft)
        protection=label(self.t('Enable display in anti-cheat games on the Notifications page.'),'muted'); protection.setWordWrap(True); advanced.body.addWidget(protection)
        self.rtss_status=label('','muted'); self.rtss_status.setWordWrap(True); self.rtss_status.hide(); advanced.body.addWidget(self.rtss_status)
        self.overlay_details.body.addWidget(self.overlay_controls); layout.addWidget(self.overlay_details)
        layout.addWidget(alerts); layout.addWidget(advanced)
        self.overlay_enabled.toggled.connect(self.overlay_controls.setEnabled)
        self.overlay_controls.setEnabled(self.overlay_enabled.isChecked())
        self.overlay_details.setVisible(self.overlay_enabled.isChecked())
        self.overlay_enabled.toggled.connect(self.overlay_details.setVisible)
        return card

    def refresh_overlay_screens(self,*args):
        if not hasattr(self,'overlay_screen'): return
        wanted=self.overlay_screen.currentData()
        if wanted is None: wanted=self.settings.overlay_screen
        self.overlay_screen.blockSignals(True); self.overlay_screen.clear(); self.overlay_screen.addItem(self.t('Automatic'),''); self.overlay_screen.setToolTip(self.t('Automatic (active game monitor)'))
        for screen in QApplication.screens():
            rect=screen.geometry(); self.overlay_screen.addItem(f'{screen.name()} · {rect.width()} × {rect.height()}',screen.name())
        if wanted and self.overlay_screen.findData(wanted)<0: self.overlay_screen.addItem(self.t('{name} (not connected)',name=wanted),wanted)
        self.overlay_screen.setCurrentIndex(max(0,self.overlay_screen.findData(wanted))); self.overlay_screen.blockSignals(False); self.overlay_screen_changed()

    def overlay_screen_changed(self,*args):
        if hasattr(self,'overlay_picker'):
            background=self.overlay_picker.game_background
            self.overlay_picker.screen=choose_screen(self.overlay_screen.currentData() or '',background[1] if background else self.screen().name() if self.screen() else '')
            self.overlay_picker.update()
            self.update_overlay_coordinates()

    def update_overlay_coordinates(self):
        if not hasattr(self,'overlay_coordinates'): return
        limits=self.overlay_picker.pixel_limits(); position=self.overlay_picker.pixel_position()
        for edit,bounds,value in zip(self.overlay_coordinates,limits,position):
            blocked=edit.blockSignals(True)
            edit.setRange(*bounds); edit.setValue(value); edit.blockSignals(blocked)

    def overlay_coordinate_changed(self,axis,value):
        position=list(self.overlay_picker.pixel_position()); position[axis]=int(value)
        self.overlay_picker.set_pixel_position(*position)

    def overlay_position_changed(self,*args):
        self.update_overlay_coordinates(); self.update_overlay()

    def overlay_size_changed(self,value):
        picker=self.overlay_picker; position=list(picker.pixel_position()); anchors=(picker.x_ratio,picker.y_ratio)
        picker.set_font_size(int(value)); limits=picker.pixel_limits()
        for axis,ratio in enumerate(anchors):
            if ratio in (0,1): position[axis]=limits[axis][int(ratio)]
        blocked=picker.blockSignals(True)
        picker.set_pixel_position(*position); picker.blockSignals(blocked)
        self.update_overlay_coordinates(); self.update_overlay()

    def choose_overlay_color(self,kind):
        color=QColorDialog.getColor(QColor(self.overlay_colors[kind]),self,self.t('Choose countdown color'),QColorDialog.DontUseNativeDialog)
        if color.isValid(): self.overlay_colors[kind]=color.name(); self.update_overlay_colors()

    def reset_overlay_colors(self):
        self.overlay_colors={'normal':'#ffffff','warning':'#ff5c65'}; self.update_overlay_colors()

    def update_overlay_colors(self,*args,refresh=True):
        for kind,item in self.overlay_color_buttons.items():
            color=self.overlay_colors[kind]; pix=QPixmap(18,18); pix.fill(QColor(color))
            item.setIcon(QIcon(pix)); item.setText(color.upper())
        self.overlay_picker.text_color=self.overlay_colors[self.overlay_preview_state.currentData() or 'warning']; self.overlay_picker.update()
        if refresh: self.update_overlay()

    def scheduled_notifications_dialog(self):
        from .qt_scheduled_notifications import dialog
        dialog(self)

    def custom_messages_dialog(self):
        from .qt_notifications import messages_dialog
        messages_dialog(self)

    def game_countdown_dialog(self,gid=None):
        if isinstance(gid,str) and gid in self.catalog.games:
            from .activities import has_budget
            if not has_budget(self.settings,{'kind':'game','value':gid}):
                self.open_budget(member={'kind':'game','value':gid}); return
        from .qt_personalization import game_overlay_dialog
        game_overlay_dialog(self,gid if isinstance(gid,str) else None)

    def overlay_values(self):
        return dict(overlay_enabled=self.overlay_enabled.isChecked(),overlay_replace_warning=self.overlay_warning.isChecked(),limit_popup_enabled=self.limit_popup.isChecked(),
                    overlay_opacity=self.overlay_opacity.value()/100,overlay_font_size=int(self.overlay_font_size.value()),overlay_color_normal=self.overlay_colors['normal'],overlay_color_warning=self.overlay_colors['warning'],overlay_x=self.overlay_picker.x_ratio,overlay_y=self.overlay_picker.y_ratio,overlay_screen=self.overlay_screen.currentData() or '')

    def preview_overlay(self):
        self._overlay_preview_settings=None; self._overlay_preview_game_id=None
        self.start_overlay_preview()

    def preview_game_overlay(self,settings):
        self._overlay_preview_settings=replace(quota_plan(settings),overlay_enabled=True)
        return self.start_overlay_preview(getattr(self,'_overlay_preview_game_id',None))

    def preview_counter_overlay(self,settings):
        self._overlay_preview_settings=replace(settings,overlay_enabled=True)
        return self.start_overlay_preview(desktop=True)

    def start_overlay_preview(self,gid=None,desktop=False):
        target=None if desktop else running_window(self.catalog,gid)
        self._overlay_preview_target=None
        self._overlay_preview_source_window=win32.u.GetForegroundWindow()
        self._overlay_preview_focus_until=0
        self._overlay_preview_delay_until=0
        if target:
            reason=overlay_reason(self.catalog,target.path,self.catalog.games.get(target.game_id))
            if reason:
                self._overlay_preview_until=0; self.hide_countdown()
                self.overlay_preview_status.setText(self.t(reason)); return self.t(reason)
            restoring=bool(win32.u.IsIconic(target.hwnd))
            if not target.activate(display=True):
                message=self.t('Could not activate the game. Switch to it and try Preview again.')
                self.overlay_preview_status.setText(message)
                self.set_status('Could not activate the game. Switch to it and try Preview again.')
                self._overlay_preview_until=0; self.hide_countdown(); return message
            self._overlay_preview_target=target
            self._overlay_preview_focus_until=time.monotonic()+1.5
            if restoring: self._overlay_preview_delay_until=time.monotonic()+.25
            message=self.t('Preview in game: {name}. Alt+Tab ends the preview.',name=self.catalog.games[target.game_id].name)
        else:
            message=self.t('Preview shows this countdown on the desktop for 10 seconds.' if desktop else 'No running game found. Showing the desktop preview.')
        self.overlay_preview_status.setText(message)
        self._overlay_preview_until=time.monotonic()+10; self.update_overlay()
        return message

    def rtss_dialog(self):
        self.open_settings_section('reminders')
        self.settings_scroll.ensureWidgetVisible(self.display_settings)
        self.display_settings.fullscreen.setFocus()

    def apply_display_settings(self):
        active=getattr(self,'_fullscreen_alert',None)
        if active: active.finish()
        self.hide_countdown(); self.rtss.hide(); self.rtss.failed_paths.clear()
        if not any_rtss_countdown(self.settings): self.rtss.cancel_preparation()
        self._fullscreen_retry=None; self._rtss_checked=0
        self.prepare_rtss_profiles(); self.update_overlay()
        self.display_settings.refresh()

    def rtss_available(self):
        now=time.monotonic()
        if not self._rtss_checked or now-self._rtss_checked>=30:
            self._rtss_available=bool(rtss_installation()); self._rtss_checked=now
        return self._rtss_available

    def refresh_rtss_consent(self,extra=()):
        if not self.overlay_consents.display_enabled and not self._rtss_consent_paths: return
        paths=list(self.catalog.rules)+list(extra)
        for values in self.art.executables.values(): paths.extend(values)
        groups={}; approved=set()
        catalog=Catalog(self.settings,tuple(self.catalog.games.values()),rules=self.catalog.rules)
        for path in dict.fromkeys(paths):
            if helper(path) or not (game:=catalog.resolve(path,fallback=False)): continue
            name=Path(path).name.casefold()
            groups.setdefault(name,[]).append((path,game))
        for group in groups.values():
            # RTSS profiles are shared by executable basename. A global consent
            # must not override an excluded or uncheckable game with that name.
            if any(overlay_reason(self.catalog,path,game) or not self.catalog.resolve(path,fallback=False) for path,game in group): continue
            approved.update(path for path,game in group if self.overlay_consents.display_enabled and not overlay_reason(self.catalog,path,game))
        self._rtss_consent_paths=frozenset(norm(path) for path in approved); self._rtss_consent_attempt=None
        self.rtss.authorize(approved)

    def prepare_rtss_profiles(self,keys=None):
        self.refresh_rtss_consent()
        if self.closed or not any_countdown(self.settings) or not any_rtss_countdown(self.settings) or not self.rtss_available(): return
        paths=list(self.catalog.rules)
        for key in self.art.executables if keys is None else keys: paths.extend(self.art.executables.get(key,()))
        allowed=[]; protected=[]
        for path in dict.fromkeys(paths):
            if helper(path) or not (game:=self.catalog.resolve(path,fallback=False)): continue
            if overlay_reason(self.catalog,path,game): protected.append(path)
            else:
                from .activities import activity_settings,matching_rules
                member={'kind':'game','value':game.id}
                profiles=[game_settings(self.settings,game.id),*(activity_settings(self.settings,member,r) for r in matching_rules(self.settings,member))]
                if any(p.overlay_enabled and p.overlay_rtss_auto for p in profiles): allowed.append(path)
        self.rtss.protect(protected); self.rtss.prepare(allowed)

    def hide_countdown(self):
        if self.overlay:
            if self.overlay.isVisible(): self._overlay_desktop_until=time.monotonic()+.2
            self.overlay.hide()
        if self._rtss_publishing or self._overlay_backend=='rtss' or self.rtss.identity: self.rtss.hide()
        self._rtss_publishing=False
        self._overlay_backend='none'; self._overlay_identity=''; self._overlay_updated=0
        self.rtss_status.hide()

    def overlay_warning_visible(self):
        if (self.overlay_failed or self._overlay_backend=='none' or not self._overlay_identity
                or time.monotonic()-self._overlay_updated>1.5): return False
        current=win32.sample()
        if overlay_reason(self.catalog,current.path,self.catalog.resolve(current.path)): return False
        if (not current.interactive or current.identity!=self._overlay_identity
                or current.identity!=self.tracker.identity or not self.catalog.resolve(current.path)): return False
        if self._overlay_backend=='rtss': return True
        return bool(self.overlay and self.overlay.isVisible() and win32.desktop_overlay_available())

    def update_overlay(self):
        if self.closed or getattr(self,'_fullscreen_alert',None): return
        preview=time.monotonic()<self._overlay_preview_until; timer_view=None
        if not preview: self._overlay_preview_target=None
        if not preview and self.tracker.active is None:
            self.update_wellbeing_overlay(); return
        settings=quota_plan(self.settings)
        if preview: settings=getattr(self,'_overlay_preview_settings',None) or replace(settings,**self.overlay_values())
        elif self.tracker.active: settings=game_settings(settings,self.tracker.active.id)
        from .activities import activity_settings,countdown_rule
        if not preview and self.tracker.active and any(activity_settings(self.settings,{'kind':'game','value':self.tracker.active.id},state.rule).overlay_enabled for state in self.wellbeing.active()):
            if self.settings.game_overlays.get(self.tracker.active.id,{}).get('overlay_enabled',True):
                settings=replace(settings,overlay_enabled=True)
        # The one-second tracker starts this timer when gameplay begins. Keep
        # the 200 ms foreground/lock guard while a countdown can be visible.
        if not preview and self.tracker.previous and self.restrictions.save_remaining(self.tracker.previous.path) is not None:
            settings=replace(settings,overlay_enabled=True)
        if not settings.overlay_enabled or (not preview and self.tracker.active is None):
            self.overlay_timer.stop()
            self.hide_countdown(); return
        if not self.overlay_timer.isActive(): self.overlay_timer.start()
        try:
            current=self.background_media.tracking_sample(win32.sample())
            if not current.interactive:
                self._overlay_preview_until=0; self._overlay_preview_target=None
                self.hide_countdown(); return
            game=self.catalog.resolve(current.path)
            reason=overlay_reason(self.catalog,current.path,game)
            if reason:
                if norm(current.path) in self._rtss_consent_paths: self.refresh_rtss_consent((current.path,))
                self._overlay_preview_until=0; self._overlay_preview_target=None
                self.overlay_timer.stop(); self.hide_countdown()
                self.rtss_status.setText(self.t(reason)); self.rtss_status.show(); return
            if preview:
                target=self._overlay_preview_target
                if target:
                    if time.monotonic()<self._overlay_preview_delay_until:
                        self.hide_countdown(); return
                    game=self.catalog.resolve(target.path,fallback=False)
                    matches=target.matches(current)
                    if not game or game.id!=target.game_id or not matches:
                        # SW_RESTORE/activation can complete asynchronously.
                        # Wait only while the original settings window still
                        # owns focus; never refocus after the user switches away.
                        if (game and game.id==target.game_id and time.monotonic()<self._overlay_preview_focus_until
                                and win32.u.GetForegroundWindow()==self._overlay_preview_source_window and target.valid()):
                            self.hide_countdown(); return
                        self._overlay_preview_until=0; self._overlay_preview_target=None; self.hide_countdown(); return
                    self._overlay_preview_focus_until=0
                state=getattr(self,'_overlay_game_preview_state',None) if getattr(self,'_overlay_preview_settings',None) else None
                total=settings.warning_seconds if (state or self.overlay_preview_state.currentData())=='warning' else 0; remaining=settings.limit_seconds-total
                warning=total>=settings.warning_seconds
                timer_view=TimerView('preview','','break',remaining,settings.limit_seconds)
                automatic=foreground_screen_name() if target else self.screen().name() if self.screen() else ''
            else:
                settings=game_settings(quota_plan(self.settings,current.wall),self.tracker.active.id)
                active=self.tracker.active
                game=self.catalog.resolve(current.path)
                if not active or not game or game.id!=active.id or current.identity!=self.tracker.identity:
                    self.hide_countdown(); return
                totals=self.tracker.quota_totals(current.wall)
                elapsed=0; raw_elapsed=0
                from .quota import budget_day
                previous=self.tracker.previous
                if previous and previous.identity==current.identity:
                    raw_elapsed=current.awake-previous.awake
                    if not (0<raw_elapsed<=1.5 and abs((current.wall-previous.wall).total_seconds()-raw_elapsed)<1.5): raw_elapsed=0
                    if not allows_interval(previous,current,idle_timeout(self.settings)):raw_elapsed=0
                    if budget_day(self.settings,'shared-games',previous.wall)==budget_day(self.settings,'shared-games',current.wall): elapsed=raw_elapsed
                game_elapsed=raw_elapsed if previous and budget_day(self.settings,'game:'+active.id,previous.wall)==budget_day(self.settings,'game:'+active.id,current.wall) else 0
                exemptions=previous.exempt_budgets if previous and previous.identity==current.identity else ()
                if 'shared-games' in exemptions:elapsed=0
                if 'game:'+active.id in exemptions:game_elapsed=0
                budget=gameplay_budget(self.settings,current.wall,totals,active.id,elapsed,
                                       game_used=self.tracker.game_quota_total(current.wall,active.id),game_elapsed=game_elapsed)
                total=sum(totals.values())+elapsed
                remaining=budget.remaining; warning=budget.warning; automatic=foreground_screen_name()
                member={'kind':'game','value':active.id}
                states=[state for state in self.wellbeing_states(current) if state.rule['id'] not in exemptions
                        and activity_settings(self.settings,member,state.rule).overlay_enabled]
                if states:
                    appearance=countdown_rule(member,(value.rule for value in states))
                    settings=activity_settings(settings,member,appearance)
                    other=min(states,key=lambda value:value.remaining)
                    if other.remaining<=remaining:
                        usage=max(0,other.rule['seconds']-other.used-elapsed) if other.usage_limit else math.inf
                        remaining=min(usage,other.clock_remaining); warning=other.warning
                save_remaining=self.restrictions.save_remaining(current.path)
                if save_remaining is not None: remaining=save_remaining; warning=True
                timer_view=self.overlay_timer_view(current)
                if timer_view:
                    if timer_view.event=='break_active': self.hide_countdown(); return
                    remaining=timer_view.seconds
                    warning=warning or timer_view.event=='save'
                if not math.isfinite(remaining): self.overlay_timer.stop(); self.hide_countdown(); return
            screen=choose_screen(settings.overlay_screen,automatic)
            attempted=(not preview or self._overlay_preview_target is not None) and settings.overlay_rtss_auto and self.rtss_available()
            if attempted:
                if self.overlay_consents.display_enabled and norm(current.path) not in self._rtss_consent_paths:
                    attempt=(norm(current.path),self.overlay_consents.display_enabled)
                    if self._rtss_consent_attempt!=attempt:
                        self.refresh_rtss_consent((current.path,)); self._rtss_consent_attempt=attempt
                geometry=screen.geometry(); ratio=screen.devicePixelRatio()
                detailed=timer_view is not None and self.settings.overlay_rtss_details
                caption=timer_view.label(self.t) if detailed else ''
                detail=timer_view.secondary(self.t) if detailed else ''
                labels=countdown_labels(self.t) if self.settings.overlay_rtss_details else ()
                text=rtss_countdown(remaining,warning,settings.overlay_opacity,settings.overlay_font_size,settings.overlay_color_normal,settings.overlay_color_warning,
                                    caption=caption,detail=detail,labels=labels)
                # IPC can publish before its acknowledgement reaches this tick.
                # Withdraw the desktop first; a failed receipt is not proof that
                # the RTSS copy has disappeared.
                fallback=self.rtss.fallback_for(current.identity)
                retry=fallback and self.rtss.retry_due(current.identity)
                if self.overlay and self.overlay.isVisible() and (not fallback or retry):
                    self.overlay.hide()
                    self._overlay_desktop_until=time.monotonic()+.2
                    self._overlay_backend='none'; self._overlay_identity=''; self._overlay_updated=0
                    # Let the compositor remove this window before starting IPC
                    # on the next existing guard tick; no extra timer or wait.
                    return
                if (not fallback or retry) and time.monotonic()<self._overlay_desktop_until:
                    self._overlay_backend='none'; self._overlay_identity=''; self._overlay_updated=0
                    return
                self._rtss_publishing=True
                hud=countdown_size(settings.overlay_font_size,caption=caption,detail=detail,labels=labels)
                healthy=self.rtss.present(current.path,current.identity,text,(settings.overlay_x,settings.overlay_y,round(geometry.width()*ratio),round(geometry.height()*ratio),settings.overlay_font_size,(hud.width(),hud.height())),retry=retry)
                desktop_ready=self.rtss.desktop_ready
                self.rtss_status.setText(self.t('RTSS connected' if healthy else self.rtss.error or ('RTSS unavailable; using the desktop countdown.' if desktop_ready else 'RTSS connecting…'))); self.rtss_status.show()
                if healthy:
                    if self.overlay: self.overlay.hide()
                    self._overlay_backend='rtss'; self._overlay_identity='' if preview else current.identity; self._overlay_updated=time.monotonic(); self.overlay_failed=False
                    return
                if not desktop_ready:
                    if self.overlay: self.overlay.hide()
                    self._overlay_backend='none'; self._overlay_identity=''; self._overlay_updated=0
                    return
            else:
                if self._rtss_publishing or self.rtss.identity: self.rtss.hide()
                self._rtss_publishing=False; self.rtss_status.hide()
                if not self.rtss.desktop_ready:
                    if self.overlay: self.overlay.hide()
                    self._overlay_backend='none'; self._overlay_identity=''; self._overlay_updated=0
                    return
            if not self.overlay: raise RuntimeError('Desktop countdown unavailable')
            self.overlay.present(remaining,total,settings,screen,preview,warning=warning,timer=timer_view)
            self._overlay_backend='desktop'; self._overlay_identity='' if preview else current.identity; self._overlay_updated=time.monotonic()
            self.overlay_failed=False
        except Exception:
            if not self.overlay_failed: log.exception('Countdown presentation failed')
            self.overlay_failed=True; self.hide_countdown(); self.set_status('Countdown unavailable; early warning popups remain active.')

    def browse_root(self):
        value=QFileDialog.getExistingDirectory(self,'Keep Improving',self.games_path.text())
        if value: self.games_path.setText(value)

    def save_settings(self,scope='all'):
        try:
            base=self.settings if scope=='general' else self.budget_editor.settings(self.schedule_editor.settings(self.settings))
            values={**self.overlay_values(),**self.budget_editor.shared_overlay} if scope=='all' else {}
            if scope!='budgets': values.update(games_root=self.games_path.text().strip(),
                steam_roots=[p.strip() for p in self.paths['steam'].text().split(';') if p.strip()],
                epic_manifest_dirs=[p.strip() for p in self.paths['epic'].text().split(';') if p.strip()],
                ubisoft_roots=[p.strip() for p in self.paths['ubisoft'].text().split(';') if p.strip()],
                hub_enabled=self.hub_enabled.isChecked(),
                pause_when_idle=self.pause_when_idle.isChecked(),idle_timeout_seconds=round(self.idle_minutes.value()*60),
                media_prevents_idle=self.media_prevents_idle.isChecked(),
                budget_reset_minute=self.global_day_start.time().hour()*60+self.global_day_start.time().minute(),
                overlay_replace_warning=self.overlay_warning.isChecked(),limit_popup_enabled=self.limit_popup.isChecked(),
                check_updates=self.updates.automatic.isChecked(),**self.sound_values())
            from .global_day_start import normalize
            settings=normalize(replace(base,**values)).validate()
            focus=replace(self.focus.settings,tracking=self.activity_tracking.isChecked()).validate() if scope!='budgets' else self.focus.settings
            previous=self.settings
            self.tracker.flush(); self.wellbeing.flush(); self.store.save_settings(settings); self.settings=self.catalog.settings=settings
            if focus!=self.focus.settings:self.focus.configure(focus)
            from .global_day_start import carry_markers
            carry_markers(self.store,previous,settings)
            from .computer_periods import carry_runtime
            carry_runtime(self.store,previous,settings)
            self.renewal_settings_changed(previous,settings)
            from .qt_day_start import apply_day_start
            apply_day_start(self,previous)
            if scope!='general':
                if self.budget_editor.shared_overlay:
                    self.overlay_enabled.setChecked(settings.overlay_enabled)
                    self.overlay_font_size.setValue(settings.overlay_font_size); self.overlay_opacity.setValue(round(settings.overlay_opacity*100))
                    self.overlay_picker.set_position(settings.overlay_x,settings.overlay_y)
                    if self.overlay_screen.findData(settings.overlay_screen)<0: self.overlay_screen.addItem(settings.overlay_screen,settings.overlay_screen)
                    self.overlay_screen.setCurrentIndex(self.overlay_screen.findData(settings.overlay_screen))
                    self.overlay_colors={'normal':settings.overlay_color_normal,'warning':settings.overlay_color_warning}; self.update_overlay_colors()
                self.budget_editor.saved(settings,show_list=scope=='budgets')
            self._wellbeing_grace=None; self._restriction_grace=None
            self.tracker.evaluate(datetime.now().astimezone())
            self.restrictions.prepare(datetime.now().astimezone()); self.update_focus_policy()
            if not any_countdown(settings): self.rtss.cancel_preparation()
            self.tracker.unclassified.clear(); self.tracker.previous=None
            locations_changed=any(getattr(previous,key)!=getattr(settings,key) for key in ('games_root','steam_roots','epic_manifest_dirs','ubisoft_roots'))
            if locations_changed or previous.hub_enabled!=settings.hub_enabled:self.service.configure(settings)
            if locations_changed or previous.hub_enabled!=settings.hub_enabled:
                self.art.roots=list(dict.fromkeys(self.art.roots+settings.steam_roots)); self.art.invalidate(); self.art.refresh_links(settings.games_root)
                self._art_queue=list(self.cards); self.call_later(10,self.load_next_art)
            self.settings_error.setText(''); self.set_status('Settings saved.'); self._overlay_preview_until=0; self.update_overlay()
            if self.pages.currentIndex()==0:self.render()
            elif locations_changed or previous.hub_enabled!=settings.hub_enabled:self.sync_hub()
            self.updates.saved()
            self.prepare_rtss_profiles()
            state,day,plan=bedtime_occurrence(settings,datetime.now())
            self.update_bedtime_banner(plan.bedtime_minimize and state=='bedtime')
            return True
        except (ValueError,OSError,SQLiteError) as exc:
            self.settings_error.setText(self.t('{day}: {error}',day=self.t(DAY_NAMES[exc.day]),error=self.t(str(exc.error))) if isinstance(exc,DayScheduleError) else self.t(str(exc)))
            return False

    def renewal_settings_changed(self,previous,settings):
        for key in previous.budget_reset_overrides.keys()-settings.budget_reset_overrides.keys():
            ledger=self.tracker.periods if key=='shared-games' or key.startswith('game:') else self.wellbeing.periods
            ledger.forget_clock(('quota:' if key=='shared-games' or key.startswith('game:') else '')+key)
        self.restrictions.state.days.clear(); self._wellbeing_delivered_by_day={}

    def budget_aliases(self,aliases):
        self.wellbeing.remap(aliases)
        if aliases and hasattr(self,'restrictions'): self.restrictions.state.day=None
        if hasattr(self,'budget_editor'): self.budget_editor.remap(aliases)

    def set_status(self,text,**values):
        from .background import DISCOVERY_PROBLEM, HUB_PROBLEM
        self.status_key=text; self.status_values=values; self.status_text=self.t(text,**values)
        if not text:
            self._status_until=0
            if hasattr(self,'status_label'): self.status_label.clear(); self.status_label.setToolTip(''); self.status_label.hide()
            return
        persistent=text in (DISCOVERY_PROBLEM,HUB_PROBLEM) or text.startswith(('Could not','An error','Countdown unavailable','Gaming Hub:'))
        self._status_until=float('inf') if persistent else time.monotonic()+6
        if hasattr(self,'status_label'):
            self.status_label.setText(self.status_text); self.status_label.setToolTip(self.status_text); self.status_label.show()
            deadline=self._status_until
            if not persistent: self.call_later(6100,lambda:self.status_label.hide() if self._status_until==deadline else None)

    def set_language(self,language):
        if not language or language==self.settings.language: return
        try:
            settings=replace(self.settings,language=language).validate(); self.store.save_settings(settings)
        except (OSError,ValueError,SQLiteError):
            blocked=self.language.blockSignals(True)
            self.language.setCurrentIndex(self.language.findData(self.settings.language)); self.language.blockSignals(blocked)
            self.set_status('Could not change language. Try again.'); return
        positions=[(area,area.horizontalScrollBar().value(),area.verticalScrollBar().value()) for area in self.findChildren(QAbstractScrollArea)]
        updates=self.updatesEnabled()
        self.setUpdatesEnabled(False)
        try:
            self.settings=self.catalog.settings=settings
            retranslate_widgets(self,language)
            blocked=self.language.blockSignals(True)
            self.language.setCurrentIndex(self.language.findData(language)); self.language.blockSignals(blocked)
            self.status_text=self.t(self.status_key,**self.status_values); self.status_label.setText(self.status_text)
            self.ring.setToolTip(self.t('Daily budget')+f': {quota_plan(self.settings).limit_seconds/60:g} '+self.t('min'))
            self.overlay_picker.setAccessibleName(self.t('Countdown position'))
            for picker in self.findChildren(PositionPicker):
                picker.update(); picker.positionChanged.emit(picker.x_ratio,picker.y_ratio)
            self.update_overlay_coordinates()
            self.statistics.retranslate_report()
            self.budget_editor.collect(); self.budget_editor.refresh()
            self.focus_page.refresh(force=True)
            self.notifications_page.refresh()
            from .qt_todos import refresh_views
            refresh_views(self,True)
            if getattr(self,'todo_widget',None):retranslate_widgets(self.todo_widget,language)
            self.refresh_activity_lists()
            self.update_launch_button(); self.update_statistics_sync_status(); self.update_tray()
            self.updates.refresh()
            for card in self.cards.values(): card.update()
            QApplication.sendPostedEvents(None,QEvent.LayoutRequest)
            for area,x,y in positions:
                area.horizontalScrollBar().setValue(x); area.verticalScrollBar().setValue(y)
        finally: self.setUpdatesEnabled(updates)

    def switch_page(self,index,*,remember=True):
        previous=self.pages.currentIndex()
        if previous==5 and index!=5: self.budget_editor.drafts.flush()
        if remember and index in (2,5) and previous!=index:
            if not hasattr(self,'_return_pages'): self._return_pages={}
            self._return_pages[index]=previous if previous in (0,1,2,4,5,6,7) else 1
        if index==3:
            self.pages.setCurrentIndex(0); self.clients_toggle.setChecked(True); self.set_clients_expanded(True); index=0
        self.pages.setCurrentIndex(index)
        if index not in (2,5) and self._preferences_pending: self.apply_synchronized_preferences()
        selected=index
        for n,item in self.nav.items(): item.setChecked(n==selected)
        if index==1: self.statistics.refresh(live=True)
        if index==4: self.focus_page.refresh(force=True)
        if index==6: self.notifications_page.refresh()
        if index==7: self.todo_page.refresh(force=True)
        if index==5 and hasattr(self,'restrictions'):
            self.restrictions.prepare(datetime.now().astimezone());self.budget_editor.refresh_breaks()
        if index==0: self.render(); self.refresh_activity_lists()

    def set_clients_expanded(self,expanded):
        self.clients_page.setVisible(bool(expanded)); self.clients_toggle.setArrowType(Qt.DownArrow if expanded else Qt.RightArrow)
        if expanded and not self._clients_loaded and not self._clients_busy:
            cached=self.store.client_cache()
            if cached is None: self.refresh_clients()
            else:
                self.clients=cached; self._clients_loaded=True; self.render_clients()

    def focus_awake(self): return win32.awake_seconds()

    def enable_browser_bridge(self):
        if self.browser_bridge is None:
            from .browser_activity import BrowserBridge
            from .browser_control import BrowserControl
            self.browser_control=BrowserControl(self)
            self.browser_bridge=BrowserBridge(self.store,control=self.browser_control.request)
            self.update_focus_policy()
        return self.browser_bridge

    def copy_browser_pairing(self,code):
        clipboard=QApplication.clipboard(); clipboard.setText(code)
        self.call_later(60000,lambda: clipboard.clear() if clipboard.text()==code else None)

    def update_focus_policy(self):
        signature=(self.focus.continuity_token,self.focus.running,self.focus.phase,self.focus.round,self.focus.settings,self.settings)
        if signature!=getattr(self,'_sync_settings_signature',None):
            self._sync_settings_signature=signature;self.schedule_statistics_event()
        if self.browser_bridge:
            delegated=self.restrictions.delegated_website_rules() if hasattr(self,'restrictions') else ()
            policy=self.wellbeing.policy(self.focus.policy(self.settings.wellbeing_rules),datetime.now().astimezone(),delegated)
            if hasattr(self,'restrictions'): policy=self.restrictions.browser_policy(policy)
            from .website_identity import configured_local_sites
            policy['background_media_sites']=[m['value'] for m in self.background_media.members if m['kind']=='site'] if self.focus.settings.tracking else []
            policy['local_sites']=configured_local_sites(self.settings,self.focus.settings,self.browser_bridge.port)
            from .website_identity import is_local_site
            policy['local_sites']=list(dict.fromkeys(policy['local_sites']+[host for host in policy['background_media_sites'] if is_local_site(host)]))
            self.browser_bridge.update(policy)

    def opening_choice_covers(self,current):
        if not current.path:return False
        return (getattr(self.browser_bridge,'choice_covered',lambda path:False)(current.path) is True
                or self.restrictions.choices.covers(current))

    def focus_tick(self,current):
        import ntpath
        current=self.background_media.tracking_sample(current)
        self.focus.configure_day_start(self.settings.budget_reset_minute)
        if self.browser_bridge:self.browser_bridge.observe_foreground(current)
        foreground=current
        website=self.browser_bridge.website(current.path) if self.browser_bridge else ''
        # Enforcement still needs the true foreground host. Only the accounting
        # sample is neutral while the browser displays an opening question.
        if self.opening_choice_covers(current) or (self.settings.budget_unlocks and self.restrictions.prerequisite_cover(current,website)):
            current=replace(current,path='',identity='')
            website=''
        elif current.path and self.restrictions.choices.enabled:
            exemptions=self.restrictions.choices.exemptions(current,website)
            if exemptions:current=replace(current,exempt_budgets=exemptions)
        previous=self.focus.previous
        revision=self.focus.revision
        self.focus.tick(current,website,idle_timeout=idle_timeout(self.settings))
        redirect=getattr(self.browser_bridge,'redirect_budget',lambda path:'')(current.path) if self.browser_bridge else ''
        if not isinstance(redirect,str): redirect=''
        self.wellbeing.tick(current,website,redirect)
        previous_media=self.background_media.atoms
        self.background_media.tick(current,self.wellbeing.current[1],redirect)
        self.browser_continuity.sampled(current)
        if (previous and self.focus.revision != revision
                and (app_key(previous[0].path) != app_key(current.path) or previous[1] != website or previous_media!=self.background_media.atoms)):
            # Reuse the existing debounced, rate-limited sync when tracked activity changes.
            self.schedule_statistics_event(60)
        self.update_focus_policy()
        accounting=current;current=foreground
        focus=self.focus
        if focus.notice and self._focus_notice!=focus.notice:
            self._focus_notice=focus.notice
            if self.settings.notification_sound!='silent': play_notification(self.settings)
        if not focus.notice: self._focus_notice=''
        if focus.restricting and current.interactive and current.path and current.identity:
            key=app_key(current.path); filename=ntpath.basename(key)
            own=current.identity.startswith(str(os.getpid())+':')
            atom=self.wellbeing.current[1] if self.wellbeing.current else None
            blocked=self.focus_application_blocked(key,atom[0] if atom else None)
            if (blocked and not own and filename not in SHELLS
                    and not self.restrictions.choices.can_ask_instead_of_minimizing(current)):
                if self.minimization_allowed(current.path,current.identity):
                    win32.minimize_game(current.path,current.identity,consented=True)
                elif self.isVisible() and not self.isMinimized() and self.pages.currentIndex()==4:
                    self.focus_page.notice.setText(self.t('This protected game requires the existing minimization permission.'))
        if self.isVisible() and not self.isMinimized() and self.pages.currentIndex()==4:
            self.focus_page.refresh()
        return accounting

    def focus_application_blocked(self,path,game_id=None):
        settings=self.focus.settings
        if settings.app_blocked(path): return True
        if not settings.block_groups or self.catalog.explicitly_ignored(path): return False
        if game_id is None:
            game=self.catalog.resolve(path); game_id=game.id if game else ''
        return settings.app_blocked(path,game_id,self.settings.wellbeing_rules)
    def open_settings_section(self,key):
        self.switch_page(2); self.show_settings_section(key)

    def settings_dialog(self):
        self.open_settings_section('reminders'); self.show()
    def show(self):
        if self.closed: return
        self.showNormal(); hwnd=dark_window(self)
        # Windows STARTUPINFO may hide the first Qt show. Explicitly restore the
        # native window as well, including launches through hidden startup links.
        win32.u.ShowWindow(hwnd,9)
        self.raise_(); self.activateWindow(); win32.u.SetForegroundWindow(hwnd)
        if not self.settings.budget_setup_completed and not getattr(self,'_budget_setup_pending',False):
            self._budget_setup_pending=True
            from .qt_budget_setup import budget_setup
            self.call_later(100,lambda:budget_setup(self))
    def open_games(self): self.open_activities('game')
    def restriction_notice(self): self.open_games()

    def game_limits_dialog(self,gid=None):
        self.open_budget({'kind':'game','value':gid} if isinstance(gid,str) else None)

    def open_budget(self,member=None,members=None):
        self.switch_page(5)
        if members: self.budget_editor.create_group(members)
        elif member: self.budget_editor.open_member(member)
        else: self.budget_editor.show_list()
        self.show()
    def closeEvent(self,event):
        if self.closed: event.accept()
        else:
            self.budget_editor.drafts.flush(); event.ignore(); self.hide()
    def showEvent(self,event):
        super().showEvent(event)
        if not self.closed:
            if self.pages.currentIndex()==1: self.statistics.refresh(live=True)
            self.render()
    def changeEvent(self,event):
        super().changeEvent(event)
        if event.type()==QEvent.WindowStateChange and self.isVisible() and not self.isMinimized() and not self.closed:
            if self.pages.currentIndex()==1: self.statistics.refresh(live=True)
            self.render()
    def selected(self): return self.catalog.games.get(self.selected_id) or next((g for g in self.store.games() if g.id==self.selected_id),None)
    def refresh_view(self,*args):
        if not hasattr(self,'pages') or not hasattr(self,'statistics'): return
        self.show_hidden=self.hidden_toggle.isChecked(); self.last_rows=None; self.render()
    def refresh_game_dialogs(self):
        for window in tuple(getattr(self,'_dialogs',())):
            refresh=getattr(window,'_refresh_games',None)
            if refresh: refresh()
    def select_game(self,gid): self.selected_id=gid; self.update_launch_button()
    def play_game(self,gid): self.select_game(gid); self.launch_selected()

    def update_launch_button(self,totals=None):
        restrictions=self.launch_restrictions(card.game for card in self.cards.values())
        for gid,card in self.cards.items():
            restricted=restrictions[gid]
            card.set_state(card.seconds if totals is None else totals.get(gid,0),gid==self.selected_id,not self.launching and not restricted)
            card.play.setToolTip(self.t('Restricted today' if restricted else 'Starting…' if self.launching==gid else '▶ Play'))

    def game_menu(self,gid):
        card=self.cards.get(gid)
        if not card: return
        self.select_game(gid)
        game=self.selected()
        if not game: return
        menu=QMenu(self)
        tracking='Exclude from tracking' if self.catalog.enabled(game) else 'Track game'
        visibility='Show in library' if game.id in self.hidden_ids else 'Hide from library'
        from .activities import has_budget
        from .wellbeing import target
        for text,callback in [('Open game folder',self.open_game_folder),('Assign EXE',self.assign_exe),('EXE rules',self.rules_dialog),
                              ('Set budget…',lambda:self.game_limits_dialog(game.id)),
                              ('Countdown settings…',lambda:self.game_countdown_dialog(game.id)),
                              (tracking,self.toggle_game),(visibility,self.toggle_hidden)]:
            action=menu.addAction(self.t(text),callback)
            if text=='Countdown settings…': action.setEnabled(has_budget(self.settings,target('game',game.id)))
        menu.addSeparator(); menu.addAction(self.t('Uninstall game…'),self.uninstall_game)
        menu.exec(card.more.mapToGlobal(QPoint(0,card.more.height())))

    def _dialog(self,title,width=620):
        window=QDialog(self); window.setObjectName('Surface'); window.setWindowTitle(title); window.setAttribute(Qt.WA_DeleteOnClose); window.resize(width,300)
        self._dialogs.append(window)
        window.finished.connect(lambda result:self._dialogs.remove(window) if window in self._dialogs else None)
        window.destroyed.connect(lambda obj=None:self._dialogs.remove(window) if window in self._dialogs else None)
        return window

    def message(self,text):
        window=self._dialog('Keep Improving',570); layout=QVBoxLayout(window); layout.setContentsMargins(28,26,28,25); layout.setSpacing(20)
        layout.addWidget(label('Keep Improving','section')); message=label(self.t(text)); message.setWordWrap(True); layout.addWidget(message,1)
        layout.addWidget(button(self.t('OK'),window.accept,'primary'),0,Qt.AlignRight); window.show(); dark_window(window)

    def add_manual(self):
        path,_=QFileDialog.getOpenFileName(self,self.t('Choose application'),' ',self.t('Windows application')+' (*.exe)')
        if not path: return
        if blocked(path): self.message('Browsers and launcher clients cannot be assigned to a game.'); return
        name,accepted=QInputDialog.getText(self,self.t('Add game'),self.t('Game name:'),text=Path(path).stem)
        if accepted and name.strip():
            game=Game('manual:'+uuid.uuid4().hex,name.strip(),'Kézi',str(Path(path).parent)); self.store.upsert([game]); self.catalog.games[game.id]=game
            self.store.set_rule(path,game.id); self.store.set_launch_executable(game.id,path); self.refresh_rules(); self.selected_id=game.id; self.refresh_view()

    def assign_exe(self):
        game=self.selected()
        if not game: self.message('Select a game in the list first.'); return
        path,_=QFileDialog.getOpenFileName(self,self.t('Choose application'),game.root,self.t('Windows application')+' (*.exe)')
        if path:
            if blocked(path): self.message('Browsers and launcher clients do not count as game time.'); return
            self.store.set_rule(path,game.id); self.store.set_launch_executable(game.id,path); self.refresh_rules(); self.art.cache.clear(); self.refresh_view()

    def rules_dialog(self):
        window=self._dialog(self.t('Executable exclusions and assignments'),920); window.resize(920,480)
        box=QVBoxLayout(window); box.setContentsMargins(24,24,24,24); box.setSpacing(16)
        note=label(self.t('Use the game’s menu in the library to enable or exclude its play-time tracking.'),'muted'); note.setWordWrap(True); box.addWidget(note)
        table=QTableWidget(0,2); table.setHorizontalHeaderLabels([self.t('Application path'),self.t('Assignment')]); table.horizontalHeader().setSectionResizeMode(0,QHeaderView.Stretch)
        table.setColumnWidth(1,210); table.verticalHeader().hide(); table.setSelectionBehavior(QAbstractItemView.SelectRows); table.setEditTriggers(QAbstractItemView.NoEditTriggers); box.addWidget(table,1)
        def fill():
            rows=list(self.store.rules().items()); table.setRowCount(len(rows))
            for i,(path,gid) in enumerate(rows):
                table.setItem(i,0,QTableWidgetItem(path)); game=self.catalog.games.get(gid)
                table.setItem(i,1,QTableWidgetItem(game.name if game else (self.store.game_title(gid) or self.t('Removed game')) if gid else self.t('Excluded')))
        def remove():
            row=table.currentRow()
            if row>=0: self.store.delete_rule(table.item(row,0).text()); self.refresh_rules(); fill()
        def exclude():
            path,_=QFileDialog.getOpenFileName(window,self.t('Exclude application'),' ',self.t('Windows application')+' (*.exe)')
            if path: self.store.set_rule(path,None); self.refresh_rules(); fill()
        actions=QHBoxLayout(); actions.addWidget(button(self.t('Exclude EXE'),exclude)); actions.addWidget(button(self.t('Remove selected rule'),remove)); actions.addStretch(); actions.addWidget(button(self.t('Close'),window.close)); box.addLayout(actions)
        fill(); window.show(); dark_window(window)

    def uninstall_game(self):
        game=self.selected()
        if not game: self.message('Select a game in the list first.'); return
        from .removal import plan_removal,localize_plan,execute,apps_plan
        plan=localize_plan(plan_removal(game),game,self.settings.language)
        window=self._dialog(self.t('Uninstall game — {name}',name=game.name),690); window.resize(690,450)
        layout=QVBoxLayout(window); layout.setContentsMargins(28,26,28,25); layout.setSpacing(18)
        heading=label(plan.title,'title'); heading.setWordWrap(True); layout.addWidget(heading)
        instructions=label(plan.instructions); instructions.setWordWrap(True); layout.addWidget(instructions)
        note=label(self.t('Your play history will be kept. Hiding a game does not uninstall it.'),'muted'); note.setWordWrap(True); layout.addWidget(note)
        status=label(); status.setWordWrap(True); layout.addWidget(status,1); buttons=QHBoxLayout()
        def proceed():
            try:
                execute(plan); launch.setEnabled(False); status.setText(self.t("Opened. Complete the steps above in the publisher's window. You can then close this guide.")); self.devices_changed()
            except (OSError,ValueError) as exc: status.setText(self.t('Could not open the removal tool. Use Installed apps below. ')+str(exc))
        def installed():
            try: execute(apps_plan(game))
            except OSError as exc: status.setText(self.t('Open Windows Settings → Apps → Installed apps manually. ')+str(exc))
        launch=button(self.t('Continue…'),proceed,'primary'); buttons.addWidget(launch); buttons.addWidget(button(self.t('Installed apps'),installed)); buttons.addStretch(); buttons.addWidget(button(self.t('Close'),window.close)); layout.addLayout(buttons)
        window.show(); dark_window(window)

    def popup(self,alert):
        from .companion_sync import remember_alert
        remember_alert(self,alert)
        if self.popup_window: return False
        from .notification_rules import needs_interaction
        from .qt_notification_options import notification_icon,popup_action
        mode=self.notification_mode()
        current=win32.sample()
        if needs_interaction(alert) and (mode in ('defer','audio') or getattr(self,'_fullscreen_alert',None)):
            return False
        # Every game reminder uses the same in-game renderer, including budget
        # expiry and bedtime. A visible desktop HWND is no fullscreen receipt.
        if not needs_interaction(alert) and (getattr(self,'_fullscreen_alert',None) or (current.interactive and self.catalog.resolve(current.path)
                and self.settings.overlay_rtss_auto and self.rtss_available())):
            delivered=self.fullscreen_scheduled_notification(alert,current)
            if delivered or getattr(self,'_fullscreen_alert',None): return delivered
        if mode=='defer': return False
        if mode=='audio': return self.audio_notification(alert)
        passive=True
        window=AlertDialog(self,passive,interactive=bool(alert.action and alert.action.get('kind')=='pomodoro'))
        window.notification_rule=alert.kind=='scheduled'
        window.close_timer=QTimer(window); window.close_timer.setSingleShot(True); window.close_timer.timeout.connect(window.close)
        self.popup_window=window; self.popup_day=alert.day; self.popup_kind=alert.kind
        from .notification_text import notification_presentation
        caption,heading,icon_name=notification_presentation(alert,self.t)
        screen=QApplication.primaryScreen().availableGeometry()
        width=min(620,max(420,screen.width()-60))
        window.setWindowTitle(caption)
        layout=QVBoxLayout(window); layout.setContentsMargins(28,24,28,24); layout.setSpacing(20)
        header=QHBoxLayout(); header.setSpacing(16)
        badge=label(); badge.setFixedSize(48,48); badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet('background:#284c3c; border-radius:12px;')
        badge.setPixmap(notification_icon(alert.icon,30,icon_name).pixmap(30,30)); header.addWidget(badge)
        title=label(heading,'title')
        title.setTextFormat(Qt.PlainText)
        title.setStyleSheet('font-size:24px;'); title.setWordWrap(True); header.addWidget(title,1); layout.addLayout(header)
        message=panel('ReminderMessage'); message.setStyleSheet('QFrame#ReminderMessage { background:#1d2d31; border:0; border-radius:10px; }')
        message_layout=QVBoxLayout(message); message_layout.setContentsMargins(18,16,18,16)
        text=label(alert.text); text.setTextFormat(Qt.PlainText); text.setWordWrap(True); text.setAlignment(Qt.AlignLeft|Qt.AlignTop)
        text.setStyleSheet('font-size:15pt; color:#edf4f2;')
        text.setTextInteractionFlags(Qt.TextSelectableByMouse); text.ensurePolished()
        text_height=max(30,text.heightForWidth(width-106)); text.setMinimumHeight(text_height)
        body=QScrollArea(); body.setWidgetResizable(True); body.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); body.setWidget(text)
        body.setStyleSheet('QScrollArea {background:transparent; border:0;} QScrollArea > QWidget {background:transparent;}')
        message_layout.addWidget(body); layout.addWidget(message,1)
        title.ensurePolished(); header_height=max(48,title.heightForWidth(width-120))
        action_height=popup_action(self,window,layout,alert)
        window.setFixedSize(width,min(max(260,172+header_height+min(260,text_height)+action_height),max(260,screen.height()-60)))
        window.finished.connect(lambda result:self._popup_finished(window))
        window.move(screen.right()-width-20,screen.top()+20)
        try:
            window.show(); hwnd=dark_window(window)
            foreground=win32.present_notification(hwnd,activate=False,accept_mouse=window.interactive)
            QApplication.processEvents(QEventLoop.ExcludeUserInputEvents)
            if not window.isVisible() or not win32.u.IsWindowVisible(hwnd): raise RuntimeError('Notification window did not become visible')
        except Exception:
            log.exception('Qt notification presentation failed; will retry'); self.dismiss_popup(); return False
        log.info('Notification presented: kind=%s day=%s main_visible=%s foreground=%s',alert.kind,alert.day,self.isVisible(),foreground)
        if alert.sound: play_notification(self.settings)
        # The message can be scrolled with the mouse without keyboard focus.
        duration=min(90000,max(12000,len(alert.text)*75)) if alert.timeout is None else alert.timeout*1000
        if duration: window.close_timer.start(duration)
        return True

    def fullscreen_scheduled_notification(self,alert,current):
        from .companion_sync import remember_alert
        remember_alert(self,alert)
        from .qt_fullscreen_notifications import present
        return present(self,alert,current)

    def scheduled_notification_tick(self,current):
        from .scheduled_notifications import tick
        tick(self,current)

    def _popup_finished(self,window):
        if self.popup_window is window: self.popup_window=self.popup_day=None
    def dismiss_popup(self):
        if self.popup_window: self.popup_window.close(); self.popup_window=self.popup_day=None

    def render_tick(self):
        from .qt_todos import refresh_views
        refresh_views(self)
        # Tracking, alerts, Hub discovery and cloud sync continue in the tray.
        # Refresh widgets on return instead of reading/repainting a hidden UI.
        if self.isVisible() and not self.isMinimized() and self.pages.currentIndex()==5:
            self.budget_editor.refresh_breaks();self.sync_hub();self.update_tray();return
        if self.isVisible() and not self.isMinimized() and self.pages.currentIndex()==6:
            self.notifications_page.refresh(); self.sync_hub(); self.update_tray(); return
        if self.isVisible() and not self.isMinimized() and self.pages.currentIndex()==0 and self.activity_pages.currentIndex()==0: self.render()
        else:
            if self.isVisible() and not self.isMinimized() and self.pages.currentIndex()==1 and time.monotonic()-self.statistics.last_refresh>=10:
                self.statistics.refresh(live=True)
            self.sync_hub()
            self.update_tray()

    def update_tray(self):
        events=self.timer_views(wall=datetime.now().astimezone())
        self.tray.update(timer_tooltip(events,self.t))
        if not self.isVisible() or self.isMinimized():return
        timer=next((event for event in events if event.event=='reminder'),None)
        button=self.next_reminder
        if not timer:
            button.hide()
            return
        self._next_reminder_key=timer.key
        title=button.fontMetrics().elidedText(' '.join(timer.name.split()),Qt.ElideRight,144)
        text=title.replace('&','&&')+'\n'+timer_clock(timer.seconds)
        if button.text()!=text:
            button.setText(text)
            button.setToolTip(timer.name+' · '+timer.label(self.t)+' '+timer_clock(timer.seconds))
        button.show()

    def render(self):
        self.sync_hub()
        now=datetime.now().astimezone(); day=current_day(self.settings,now).isoformat(); totals=self.tracker.totals(day); total=sum(totals.values())
        plan=quota_plan(self.settings,now)
        quota_totals=self.tracker.quota_totals(now)
        used=sum(quota_totals.values())
        from . import budget_access
        usage_limit=self.settings.game_budget_enabled and budget_access.active(self.settings,'shared-games',now) and budget_access.usage_enabled(self.settings,'shared-games')
        remaining=max(0,plan.limit_seconds-used) if usage_limit else math.inf
        self.total_label.setText(duration(total)); self.remaining_label.setText(duration(remaining) if math.isfinite(remaining) else self.t('No shared limit'))
        tomorrow=period_day(now,reset_clock(self.settings))+timedelta(days=1)
        renewal=reset_at(tomorrow,reset_clock(self.settings)[tomorrow.weekday()],now)
        self.remaining_label.setToolTip((self.t('Unused daily budget: {remaining}',remaining=duration(remaining)) if math.isfinite(remaining) else self.t('No daily minute limit'))+'\n'+self.t('Next budget reset: {time}',time=renewal.strftime('%Y-%m-%d %H:%M')))
        self.remaining_reason.clear(); self.remaining_reason.hide()
        self.ring.set_ratio((used/plan.limit_seconds if plan.limit_seconds else 1) if usage_limit else 0); self.ring.setToolTip(self.t('Daily budget')+f': {plan.limit_seconds/60:g} '+self.t('min') if usage_limit else self.t('No daily minute limit'))
        self.active_label.setText(self.tracker.active.name if self.tracker.active else ''); self.active_label.setVisible(self.tracker.active is not None)
        self.active_label.setToolTip(self.t('Active game: {name}',name=self.tracker.active.name) if self.tracker.active else '')
        games={g.id:g for g in self.store.games()}; games.update(self.catalog.games); self.hidden_ids=self.store.hidden_ids()
        source=self.source_filter.currentData()
        if self._restore_source is not None: source=self._restore_source; self._restore_source=None
        sources=[(self.t('All sources'),None)]+[(self.source_name(value),value) for value in sorted({g.source for g in games.values()})]
        self.source_filter.blockSignals(True)
        if [(self.source_filter.itemText(i),self.source_filter.itemData(i)) for i in range(self.source_filter.count())]!=sources:
            self.source_filter.clear()
            for text,value in sources: self.source_filter.addItem(text,value)
        self.source_filter.setCurrentIndex(max(0,self.source_filter.findData(source))); self.source_filter.blockSignals(False); source=self.source_filter.currentData()
        query=self.search.text().strip().casefold()
        local_sources={source:' '.join(tr(key,language) for language in LANGUAGES.values()) for source,key in (('Kézi','Manual'),('Games','Games folder'))}
        filtered=[g for g in games.values() if (self.hidden_toggle.isChecked() or g.id not in self.hidden_ids) and (g.installed or g.id in totals)
                  and (not source or g.source==source) and (not query or query in (g.name+' '+g.source+' '+local_sources.get(g.source,'')).casefold())]
        filtered.sort(key=lambda g:(-totals.get(g.id,0) if self.sort.currentData()=='today' else 0,g.name.casefold(),g.id))
        fingerprint=tuple((g.id,g.name,g.source,g.root,g.metadata,g.installed) for g in filtered)
        if self.last_rows!=fingerprint:
            self.art.refresh_links(self.settings.games_root)
            previous=self.cards; self.cards={}; artwork=[]
            duplicates=Counter(g.name.casefold() for g in filtered)
            for game in filtered:
                card=previous.get(game.id)
                if card is None:
                    card=GameCard(game,self.t)
                    cached=self.art.cache.get(self.art.key(game))
                    if cached is not None: card.art=cached
                    else: artwork.append(game.id)
                    card.selected.connect(self.select_game); card.launched.connect(self.play_game)
                    card.options_requested.connect(self.game_menu)
                else:
                    if self.art.key(card.game)!=self.art.key(game) or self.art.key(game) not in self.art.cache: artwork.append(game.id)
                    card.set_game(game)
                show_source=duplicates[game.name.casefold()]>1
                if card.show_source!=show_source: card.show_source=show_source; card.update()
                self.cards[game.id]=card
            self.grid.set_cards(list(self.cards.values())); self.last_rows=fingerprint
            self.empty.setVisible(not filtered)
            if self.selected_id not in self.cards: self.selected_id=None
            self._art_queue=list(dict.fromkeys([gid for gid in getattr(self,'_art_queue',[]) if gid in self.cards]+artwork))
            if self._art_queue: self.call_later(10,self.load_next_art)
        shared_restricted=self.restriction_reached(now)
        active=self.tracker.active or self.selected()
        own_restricted=active and self.restriction_reached(now,active)
        self.restriction_banner.setVisible(bool(shared_restricted or own_restricted))
        self.restriction_label.setText(self.t('Play restriction active · {minutes:g} min',minutes=plan.restriction_seconds/60) if shared_restricted else
            self.t('{name}: game limit reached',name=active.name) if own_restricted else '')
        for gid,card in self.cards.items():
            card.set_game_remaining(game_remaining(self.settings,gid,quota_totals.get(gid,0)) if self.catalog.enabled(card.game) else None)
        self.update_launch_button(totals)
        self.grid.set_card_height(max((card.required_height() for card in self.cards.values()),default=244))
        self.update_tray()
        if self.isVisible() and not self.isMinimized() and self.pages.currentIndex()==1 and time.monotonic()-self.statistics.last_refresh>=10: self.statistics.refresh(live=True)

    def load_next_art(self):
        if self.closed or not self._art_queue: return
        gid=self._art_queue.pop(0); card=self.cards.get(gid)
        if card:
            try:
                art=self.art.artwork(card.game,self.catalog.rules)
                if self.art.key(card.game) not in self.art.pending or not any(card.art): card.art=art
            except (OSError,ValueError,TypeError,AttributeError):
                log.warning('Local game artwork unavailable: %s',gid,exc_info=True)
            card.update()
        self.update_assets_interval()
        if self._art_queue: self.call_later(15,self.load_next_art)
        else: self.update_launch_button()

    def close(self):
        if self.closed: return
        if getattr(self,'todo_widget',None):self.todo_widget.close()
        self.notifications_page.close_draft()
        if getattr(self,'_active_reminders',None):self._active_reminders.flush()
        self.budget_editor.drafts.close()
        self.statistics.flush_view()
        self.closed=True
        self.feedback.close_operation()
        self.restrictions.close()
        QApplication.instance().removeEventFilter(self.scroll_guard)
        self.statistics_event_timer.stop()
        self.background_media.close()
        self.focus.close()
        self.wellbeing.flush()
        if self.browser_bridge: self.browser_bridge.close()
        if hasattr(self,'browser_control'): self.browser_control.library.close()
        self.statistics_sync.close(); self.account_auth.close()
        self.updates.close()
        for timer in list(self._timers): timer.stop(); timer.deleteLater()
        self._timers.clear(); self.dismiss_popup()
        self.overlay_timer.stop()
        if getattr(self,'_fullscreen_alert',None): self._fullscreen_alert.shutdown()
        self.game_snapshots.close()
        self.rtss.close()
        from .rtss_timer import clear as clear_timer_images
        clear_timer_images()
        self.assets_timer.stop(); self.art.close()
        for listing in self.activity_lists.values(): listing.icons.close()
        if self.client_worker: self.client_worker.close()
        if self.overlay: self.overlay.close(); self.overlay.deleteLater()
        for signal in (QApplication.instance().screenAdded,QApplication.instance().screenRemoved):
            try: signal.disconnect(self.refresh_overlay_screens)
            except (RuntimeError,TypeError): pass
        for window in list(self._dialogs): window.close()
        self.tracker.close(); self.service.close(); self.hub.close()
        if self.launcher: self.launcher.close()
        self.tray.close(); QMainWindow.close(self)
        self.shutdown.emit()

def run(store,data_dir,background=False):
    qapp=setup_application(); window=App(store,data_dir,background,updates=True)
    # Closing the window hides it; only the controller's Exit/stop request ends exec.
    window.shutdown.connect(qapp.quit)
    try: return qapp.exec()
    finally:
        window.shutdown.disconnect(qapp.quit)
        window.close()
