"""Prerequisites live in the same unsaved draft as days and budget actions."""
from copy import deepcopy
from datetime import datetime
import uuid
from PySide6.QtWidgets import QVBoxLayout,QHBoxLayout,QWidget
from .qt_widgets import label,button,panel,NoWheelComboBox,NoWheelDoubleSpinBox
from .budget_unlock import MAX_CONDITIONS,caption,progress,message


class UnlockEditor:
    def __init__(self,editor):
        self.editor=editor
        t=editor.app.t
        self.widget=panel()
        box=QVBoxLayout(self.widget);box.setContentsMargins(22,16,22,18);box.setSpacing(10)
        head=QHBoxLayout();head.addWidget(label(t('Unlock conditions'),'section'));head.addStretch()
        self.add=NoWheelComboBox()
        self.add.setAccessibleName(t('Add condition'))
        for title in ('Add condition','Completed Pomodoros','Time in activities'):
            self.add.addItem(t(title))
        self.add.activated.connect(self.new)
        head.addWidget(self.add);box.addLayout(head)
        self.mode=NoWheelComboBox()
        self.mode.addItem(t('All conditions'),'all');self.mode.addItem(t('Any condition'),'any')
        self.mode.activated.connect(self.change_mode);box.addWidget(self.mode)
        self.items=QVBoxLayout();self.items.setSpacing(10);box.addLayout(self.items)
        self.frequency=QWidget()
        layout=QVBoxLayout(self.frequency);layout.setContentsMargins(0,0,0,0)
        layout.addWidget(label(t('Require completion'),'muted'))
        self.repeat=NoWheelComboBox();self.repeat.setAccessibleName(t('Require completion'))
        self.repeat.setSizeAdjustPolicy(NoWheelComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.repeat.activated.connect(self.select_repeat)
        layout.addWidget(self.repeat)
        self.scope_label=label(t('Use each unlock'),'muted')
        self.scope=NoWheelComboBox();self.scope.setAccessibleName(t('Use each unlock'))
        for title,value in [('Follow the session allowance',''),('Once per member','activity'),('Once for the whole budget','shared')]:
            self.scope.addItem(t(title),value)
        self.scope.activated.connect(self.select_scope)
        layout.addWidget(self.scope_label);layout.addWidget(self.scope);box.addWidget(self.frequency)
        self.status=label();self.status.setWordWrap(True);box.addWidget(self.status)
        self.note=label(t('Access stays open until this budget renews. Other limits still apply.'),'muted')
        self.note.setWordWrap(True);box.addWidget(self.note)

    def choose(self,key):
        self.key=key
        visible=bool(key and key!='computer-window' and not key.startswith('computer-'))
        self.widget.setVisible(visible)
        while self.items.count():
            row=self.items.takeAt(0).widget();row.hide();row.deleteLater()
        if not visible:return
        self.rule=self.editor.access.unlocks.get(key,dict(mode='all',conditions=[]))
        items=self.rule['conditions']
        self.add.setEnabled(len(items)<MAX_CONDITIONS)
        self.mode.setVisible(len(items)>1)
        self.mode.setCurrentIndex(self.mode.findData(self.rule['mode']))
        self.update_repeat()
        for item in items:self.row(item)
        self.refresh()

    def update_repeat(self,edited=False):
        if not getattr(self,'key',None) or not hasattr(self,'rule'):return
        visible=bool(self.rule['conditions'])
        self.frequency.setVisible(visible);self.note.setVisible(visible)
        if not visible:return
        t=self.editor.app.t
        steps=self.editor.restriction_plans.get(self.key,{}).get('steps',[])
        choices=[(t('Once per budget day'),''),(t('Before first use and after each break starts'),'break')]
        for step in steps:
            for option in step.get('session_choice',{}).get('options',[]):
                choices.append((t('Before each selection')+' · '+option['label'],'choice:'+step['id']+':'+option['id']))
        if getattr(self,'_options',None)!=choices:
            self._options=choices
            self.repeat.clear()
            for text,value in choices:self.repeat.addItem(text,value)
        value=self.rule.get('repeat','')
        index=self.repeat.findData(value)
        if index<0 and edited:
            self.rule.pop('repeat',None);self.rule.pop('consumption',None)
            self.editor.access.changed_unlocks.add(self.key)
            self.refresh()
            value=''
        self.repeat.setCurrentIndex(max(0,index))
        for widget in (self.scope_label,self.scope):widget.setVisible(value.startswith('choice:'))
        self.scope.setCurrentIndex(max(0,self.scope.findData(self.rule.get('consumption',''))))
        hint='Access stays open until this budget renews. Other limits still apply.'
        if not value and len(choices)==2:
            hint='Add an opening choice under actions to require completion for just one answer.'
        if value=='break':
            hint=('Complete the conditions again from the start of each break. Wait for the break to end too.'
                  if any(s['kind']=='break' and not s.get('session_choice') for s in steps)
                  else 'Add a break under actions to repeat the conditions.')
        elif value:hint='Only the selected answer uses an unlock.'
        self.note.setText(t(hint))
        if edited:
            self.editor.refresh_heading()
            self.refresh()

    def select_scope(self,index):
        value=self.scope.itemData(index)
        if value:self.rule['consumption']=value
        else:self.rule.pop('consumption',None)
        self.changed()

    def select_repeat(self,index):
        value=self.repeat.itemData(index)
        if value:self.rule['repeat']=value
        else:self.rule.pop('repeat',None)
        if not (value or '').startswith('choice:'):self.rule.pop('consumption',None)
        self.update_repeat();self.changed()

    def refresh(self):
        app=self.editor.app
        if not self.rule['conditions']:
            self.status.hide();return
        from .unlock_cycle import separate,target
        for step in self.editor.restriction_plans.get(self.key,{}).get('steps',()):
            if target(self.rule,step['id']) and separate(self.rule,step.get('session_choice',{})):
                # There is no single progress value for all members.
                self.status.setText(app.t('Once per member'));self.status.setVisible('consumption' not in self.rule);return
        values=progress(app,self.key,self.rule,datetime.now().astimezone())
        detail=message(self.rule,values,app.settings.language=='hu',self.editor.member_name)
        self.status.setText(detail or app.t('Conditions met' if self.rule.get('repeat') else 'Unlocked for today'));self.status.show()

    def changed(self,rebuild=False):
        access=self.editor.access
        if self.rule['conditions']:access.unlocks[self.key]=self.rule
        else:access.unlocks.pop(self.key,None)
        access.changed_unlocks.add(self.key)
        self.editor.refresh_heading()
        if rebuild:self.choose(self.key)
        else:self.refresh()
        if hasattr(self.editor,'drafts'):self.editor.drafts.queue()

    def change_mode(self,index):
        self.rule['mode']=self.mode.itemData(index);self.changed()

    def new(self,index):
        self.add.setCurrentIndex(0)
        if index==1:self.append('rounds',[])
        if index==2:self.editor.pick_members([],lambda members:self.append('time',members),unlock=True)

    def append(self,kind,members):
        self.rule['conditions'].append(dict(id=uuid.uuid4().hex,kind=kind,
            amount=1 if kind=='rounds' else 25,members=deepcopy(members)))
        self.changed(True)

    def row(self,c):
        t=self.editor.app.t
        widget=QWidget();layout=QHBoxLayout(widget);layout.setContentsMargins(0,0,0,0);layout.setSpacing(8)
        timed=c['kind']=='time'
        name=caption(c,self.editor.app.settings.language=='hu',self.editor.member_name) if timed else t('Completed Pomodoros')
        text=label(name);text.setWordWrap(True);layout.addWidget(text,1)
        def select(members):
            if members!=c['members']:
                c.update(id=uuid.uuid4().hex,members=deepcopy(members))
                self.changed(True)
        if timed:layout.addWidget(button(t('Edit members…'),lambda:self.editor.pick_members(c['members'],select,unlock=True),'quiet'))
        amount=NoWheelDoubleSpinBox();amount.setDecimals(0);amount.setRange(1,1440 if timed else 100)
        amount.setMinimumWidth(102)
        amount.setValue(c['amount']);amount.setAccessibleName(t('Time in activities' if timed else 'Completed Pomodoros'))
        if timed:amount.setSuffix(' perc' if self.editor.app.settings.language=='hu' else ' min')
        def change(value):
            c['amount']=int(value);self.changed()
        amount.valueChanged.connect(change);layout.addWidget(amount)
        def remove():
            self.rule['conditions'].remove(c);self.changed(True)
        layout.addWidget(button(t('Remove'),remove,'quiet'));self.items.addWidget(widget)
