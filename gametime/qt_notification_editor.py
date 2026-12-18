"""One inline editor for every reminder, with recoverable unapplied changes."""
import uuid
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QFileDialog
from .qt_translation import QLineEdit,QPlainTextEdit,QCheckBox
from .qt_widgets import label,button,panel,NoWheelComboBox,NoWheelDoubleSpinBox
from .notification_drafts import original
from .notification_rules import normalized,TRIGGERS,title,message,validate_item,validate_files,reminder_times
from .qt_reminder_times import ReminderTimes
from .qt_notification_options import IconPicker,PomodoroFields
from .notification_text import default_notification_template
from .budget import quota_plan
from .quota import current_day
from .tracker import Alert


class NotificationEditor(QWidget):
    def __init__(self,page):
        super().__init__(); self.page=page; self.app=page.app; self.loading=True; self.key=None; self.new=False; self.template=''
        t=self.app.t; layout=QVBoxLayout(self); layout.setContentsMargins(0,0,0,0); layout.setAlignment(Qt.AlignTop)
        card=panel(); form=QVBoxLayout(card); form.setContentsMargins(22,20,22,22); form.setSpacing(12); layout.addWidget(card)
        heading=QHBoxLayout(); heading.addWidget(label(t('Title')),1)
        self.enabled=QCheckBox(t('Enabled')); heading.addWidget(self.enabled)
        from .qt_device_scope import DeviceScope
        self.devices=DeviceScope(self.app);form.addWidget(self.devices);self.devices.changed.connect(self.changed)
        from .qt_schedule import DAY_SHORT
        days=QHBoxLayout();self.days=[]
        for day in range(7):
            item=button(t(DAY_SHORT[day]),self.changed,'day');item.setCheckable(True);item.setFixedSize(56,44);self.days.append(item);days.addWidget(item)
        days.addStretch();form.addWidget(label(t('Active days')));form.addLayout(days)
        form.addLayout(heading)
        self.title=QLineEdit(); self.title.setMaxLength(80); self.title.setAccessibleName(t('Title')); form.addWidget(self.title)
        form.addWidget(label(t('Message')))
        self.message=QPlainTextEdit(); self.message.setAccessibleName(t('Message')); self.message.setFixedHeight(110); form.addWidget(self.message)
        form.addWidget(label(t('Show notification'))); self.trigger=NoWheelComboBox(); self.trigger.setAccessibleName(t('Show notification'))
        form.addWidget(self.trigger)
        self.schedule=ReminderTimes(t); form.addWidget(self.schedule)
        self.count_box=QWidget(); row=QHBoxLayout(self.count_box); row.setContentsMargins(0,0,0,0)
        row.addWidget(label(t('Completed focus rounds today'))); self.count=NoWheelDoubleSpinBox(); self.count.setDecimals(0); self.count.setRange(1,1000); self.count.setAccessibleName(t('Completed focus rounds today')); row.addWidget(self.count); row.addStretch(); form.addWidget(self.count_box)
        self.pc_box=QWidget(); pc=QVBoxLayout(self.pc_box); pc.setContentsMargins(0,0,0,0)
        row=QHBoxLayout();row.addWidget(label(t('Active minutes')))
        self.active_minutes=NoWheelDoubleSpinBox();self.active_minutes.setDecimals(0);self.active_minutes.setRange(1,1440)
        self.active_minutes.setAccessibleName(t('Active minutes'));row.addWidget(self.active_minutes);row.addStretch();pc.addLayout(row)
        self.repeat=QCheckBox(t('Repeat at this interval until daily reset'));pc.addWidget(self.repeat)
        self.away=[];self.away_button=button(t('Away from the PC'),self.pick_away,'quiet')
        pc.addWidget(self.away_button,0,Qt.AlignLeft)
        self.away_summary=label();self.away_summary.setWordWrap(True);pc.addWidget(self.away_summary)
        form.addWidget(self.pc_box)
        self.note=label('','muted'); self.note.setWordWrap(True); form.addWidget(self.note)
        form.addWidget(label(t('Icon'))); self.icons=IconPicker(t); self.icon=self.icons.path; form.addWidget(self.icons)
        form.addWidget(label(t('Notification button'))); self.action=NoWheelComboBox(); self.action.setAccessibleName(t('Notification button'))
        for key,name in (('none','No button'),('app','Open an application'),('pomodoro','Start Pomodoro')): self.action.addItem(t(name),key)
        form.addWidget(self.action)
        self.application=QWidget(); row=QHBoxLayout(self.application); row.setContentsMargins(0,0,0,0)
        self.application_path=QLineEdit(); self.application_path.setAccessibleName(t('Application path')); row.addWidget(self.application_path,1)
        row.addWidget(button(t('Choose application…'),self.browse_application)); form.addWidget(self.application)
        self.notify_in_foreground=QCheckBox(t('Notify even when this application is in the foreground'))
        form.addWidget(self.notify_in_foreground)
        self.pomodoro=PomodoroFields(t); form.addWidget(self.pomodoro)
        self.action_note=label(t('You can adjust these times in the notification before starting. Uses your current focus blacklist.'),'muted'); self.action_note.setWordWrap(True); form.addWidget(self.action_note)
        self.auto_close=QCheckBox(t('Close automatically')); form.addWidget(self.auto_close)
        self.duration_box=QWidget(); row=QHBoxLayout(self.duration_box); row.setContentsMargins(0,0,0,0)
        row.addWidget(label(t('Seconds until closing'))); self.duration=NoWheelDoubleSpinBox(); self.duration.setDecimals(0); self.duration.setRange(1,3600); self.duration.setAccessibleName(t('Seconds until closing')); row.addWidget(self.duration); row.addStretch(); form.addWidget(self.duration_box)
        self.duration_note=label(t('When turned off, the notification stays open until you close it.'),'muted'); self.duration_note.setWordWrap(True); form.addWidget(self.duration_note)
        self.hint=label(t('Optional placeholders: {remaining} = game minutes left, {minutes} = daily limit, {time} = reminder time, {bedtime} = bedtime. Other text stays as written.'),'muted'); self.hint.setWordWrap(True); form.addWidget(self.hint)
        actions=QHBoxLayout(); actions.addWidget(button(t('Preview message'),self.preview)); self.reset=button(t('Use default message'),self.reset_message)
        actions.addWidget(self.reset); actions.addStretch(); actions.addWidget(button(t('Cancel'),page.cancel_edit)); form.addLayout(actions)
        for signal in (self.title.textChanged,self.message.textChanged,self.trigger.currentIndexChanged,self.schedule.changed,self.active_minutes.valueChanged,self.repeat.toggled,self.count.valueChanged,self.enabled.toggled,
                       self.icons.changed,self.action.currentIndexChanged,self.application_path.textChanged,self.notify_in_foreground.toggled,self.pomodoro.changed,self.auto_close.toggled,self.duration.valueChanged): signal.connect(self.changed)

    def open(self,key,new=False):
        self.loading=True; self.key=key; self.new=new
        settings=self.page.draft_settings()
        item=normalized(original(settings,key) or dict(id=key.split(':',1)[1],title='',text='',minute=720,enabled=True,icon='preset:bell',timeout=20))
        self.time_batch_id=item.get('time_batch_id') or uuid.uuid4().hex
        self.template=item['template']; self.default_title=title(dict(item,title=''),self.app.t)
        self.default=default_notification_template(quota_plan(settings),self.template) if self.template else ''
        self.title.setText(item['title'] or (self.default_title if self.template else '')); self.message.setPlainText(item['text'] or self.default)
        self.trigger.clear()
        for trigger,name in TRIGGERS.items():
            if trigger=='active_pc' and (key.startswith('builtin:') or item.get('devices')):continue
            self.trigger.addItem(self.app.t(name),trigger)
        self.set_away(item.get('away',[]))
        self.active_minutes.setValue(item.get('active_minutes',60));self.repeat.setChecked(item.get('repeat',True))
        self.trigger.setCurrentIndex(self.trigger.findData(item['trigger'])); self.schedule.set_times(reminder_times(item)); self.count.setValue(item['count'])
        self.enabled.setChecked(item['enabled']); self.icons.set_value(item['icon'])
        self.devices.set_value(item.get('devices'))
        for day,check in enumerate(self.days):check.setChecked(day in item['days'])
        self.action.setCurrentIndex(self.action.findData(item['action']['kind'])); self.application_path.setText(item['action'].get('path','')); self.pomodoro.set_value(item['action'])
        self.notify_in_foreground.setChecked(item['action'].get('notify_in_foreground',True))
        self.auto_close.setChecked(item['timeout']!=0); self.duration.setValue(item['timeout'] or max(12,min(90,len(self.message.toPlainText())*75//1000)))
        self.loading=False; self.update_controls(); self.title.setFocus()
        if new: self.changed()

    def pick_away(self):
        self.app.budget_editor.pick_members(self.away,self.set_away,away=True)

    def set_away(self,members):
        self.away=list(members)
        names=[str(self.app.budget_editor.member_name(m)) for m in members]
        short=[self.away_summary.fontMetrics().elidedText(name,Qt.ElideMiddle,280) for name in names[:3]]
        self.away_summary.setText(' · '.join(short)+('  +'+str(len(names)-3) if len(names)>3 else ''))
        self.away_summary.setVisible(bool(members))
        self.changed()

    def value(self):
        times=self.schedule.times()
        text=self.message.toPlainText(); heading=self.title.text(); kind=self.action.currentData()
        action={'kind':kind}
        if kind=='app':
            action['path']=self.application_path.text()
            if not self.notify_in_foreground.isChecked(): action['notify_in_foreground']=False
        elif kind=='pomodoro': action.update(self.pomodoro.value())
        from .notification_rules import BUILTIN_IDS
        ident=BUILTIN_IDS[self.key.split(':',1)[1]] if self.key.startswith('builtin:') else self.key.split(':',1)[1]
        specific={'devices':self.devices.value()} if self.devices.value() else {}
        if self.trigger.currentData()=='active_pc':
            specific=dict(active_minutes=int(self.active_minutes.value()),repeat=self.repeat.isChecked())
            if self.away:specific['away']=self.away
        return dict(id=ident,title='' if self.template and heading==self.default_title else heading,text='' if self.template and text==self.default else text,
                    icon=self.icons.value(),minute=times[0],**({'additional_minutes':times[1:],'time_batch_id':self.time_batch_id} if len(times)>1 and self.trigger.currentData()=='time' else {}),enabled=self.enabled.isChecked(),trigger=self.trigger.currentData(),
                    count=int(self.count.value()),action=action,timeout=int(self.duration.value()) if self.auto_close.isChecked() else 0,template=self.template,days=[day for day,item in enumerate(self.days) if item.isChecked()],**specific)

    def update_controls(self):
        trigger=self.trigger.currentData(); action=self.action.currentData(); t=self.app.t
        self.schedule.setVisible(trigger=='time'); self.count_box.setVisible(trigger=='pomodoros')
        self.pc_box.setVisible(trigger=='active_pc');self.devices.setVisible(trigger!='active_pc')
        notes={'active_pc':'Active time on this PC only. The inactivity and media settings apply. A break restarts the timer.',
               'time':'Appears at each selected time while Keep Improving is running.',
               'startup':'Appears once each time Keep Improving starts. Saving a notification does not trigger it.',
               'pomodoros':'Counts completed focus rounds, not breaks. Uses the global day start and appears once per day.',
               'bedtime':'Follows the bedtime reminder time in your budget.'}
        multiple=trigger=='time' and len(self.schedule.rows)>1
        self.note.setText(t('Each time creates a separate notification.' if multiple else notes.get(trigger,'Follows the shared game budget.')))
        self.application.setVisible(action=='app'); self.notify_in_foreground.setVisible(action=='app')
        self.pomodoro.setVisible(action=='pomodoro'); self.action_note.setVisible(action=='pomodoro')
        self.duration_box.setVisible(self.auto_close.isChecked()); self.duration_note.setVisible(not self.auto_close.isChecked())
        self.hint.setVisible(bool(self.template)); self.reset.setVisible(bool(self.template))

    def changed(self,*_):
        if self.loading or not self.key:return
        if self.sender() is self.trigger and self.trigger.currentData()=='active_pc' and self.new and not self.title.text() and not self.message.toPlainText():
            self.loading=True
            self.title.setText(self.app.t('Time to stand up'));self.message.setPlainText(self.app.t('Take a short break and stretch.'))
            if self.icons.value()=='preset:bell':self.icons.set_value('preset:stretch')
            self.loading=False
        self.update_controls(); self.page.record(self.key,self.value())

    def restore_previous(self):
        if self.key in self.before: self.page.changes[self.key]=self.before[self.key]
        else: self.page.changes.pop(self.key,None)

    def reset_message(self): self.message.setPlainText(self.default)

    def browse_application(self):
        from .qt_notification_applications import choose
        choose(self.app,self.application_path.text(),self.application_path.setText)

    def preview(self):
        try:
            item=self.value(); validate_item(item,draft=True); validate_files(item)
            alert=Alert(current_day(self.app.settings).isoformat(),(),'scheduled',message(item,quota_plan(self.app.settings)),'',
                        title=title(item,self.app.t),icon=item['icon'],action=item['action'],timeout=item['timeout'])
            if not self.app.popup(alert): raise ValueError('Close the current alert before previewing another.')
        except ValueError as exc: self.page.show_error(str(exc))
