"""Inline action blocks in saved/addition order, preserving legacy timing."""
from PySide6.QtCore import Qt,QSize,QTime
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QSizePolicy
from .qt_translation import QCheckBox,QLineEdit
from .qt_widgets import help_text
from .qt_widgets import label,button,glyph,NoWheelComboBox,NoWheelDoubleSpinBox,NoWheelTimeEdit
from .restriction_policy import new_plan,step,KINDS,legacy_active,legacy_warning_active,legacy_restriction_active

NAMES={'notify':'Warning','minimize':'Minimize application / block website','cover':'Cover and mute / block website',
       'close':'Close application / browser tab','break':'Take a break','redirect':'Cover and mute / redirect website','restrict':'Restriction'}


class StepCard(QWidget):
    def __init__(self,owner,value):
        super().__init__(owner.body); self.owner=owner; self.value=value; self.setObjectName('StepCard'); self.setAttribute(Qt.WA_StyledBackground)
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Maximum)
        t=owner.app.t; self.application_budget=owner.is_application_budget(); self.legacy_kind=None; self._defaulted_allowance=False
        box=QVBoxLayout(self); box.setContentsMargins(16,14,16,14); box.setSpacing(10)
        heading=QHBoxLayout(); self.number=label('','section'); heading.addWidget(self.number)
        self.kind=NoWheelComboBox(); self.kind.setAccessibleName(t('Step action'))
        for kind in ('notify','restrict','break'): self.kind.addItem(t(NAMES[kind]),kind)
        current=value['kind']
        if current=='cover': current='restrict'
        elif self.kind.findData(current)<0:
            scopes=owner.target_types()
            names={'app':{'close':'Close application','minimize':'Minimize application'},'site':{'close':'Close browser tab','minimize':'Blocking overlay'}}
            name=names.get(scopes[0],{}).get(current,NAMES[current]) if len(scopes)==1 else NAMES[current]
            self.legacy_kind=current; self.kind.addItem(t('Previous: {action}',action=t(name)),current)
            self.kind.view().setRowHidden(self.kind.count()-1,True)
        self.kind.setCurrentIndex(self.kind.findData(current)); heading.addWidget(self.kind,1)
        self.remove=button('',lambda:owner.remove_step(self),'quiet'); self.remove.setIcon(glyph('trash')); self.remove.setIconSize(QSize(20,20)); self.remove.setFixedSize(40,40)
        self.remove.setAccessibleName(t('Remove step')); self.remove.setToolTip(t('Remove step')); heading.addWidget(self.remove); box.addLayout(heading)
        self.choice_heading=label(t('Opening choice'),'section'); heading.insertWidget(1,self.choice_heading,1)
        choice=QHBoxLayout(); self.when_label=label(t('When should it happen?'),'muted'); choice.addWidget(self.when_label,1)
        self.time_mode=NoWheelComboBox(); self.time_mode.setAccessibleName(t('Action timing'))
        self.time_mode.addItem(t('After accumulated use'),'usage'); self.time_mode.addItem(t('At a daily time'),'clock')
        self.time_mode.addItem(t('Daily session limit'),'sessions')
        self.time_mode.setCurrentIndex(self.time_mode.findData(value.get('time_mode','usage'))); choice.addWidget(self.time_mode,2); box.addLayout(choice)
        timing=QHBoxLayout(); self.time_label=label(t('After use (minutes)'),'muted'); timing.addWidget(self.time_label,1)
        self.minutes=NoWheelDoubleSpinBox(); self.minutes.setDecimals(2); self.minutes.setRange(.01,1440); self.minutes.setKeyboardTracking(False)
        self.minutes.setAccessibleName(t('After use (minutes)')); self.minutes.setValue(max(.01,owner.step_time(value)/60)); timing.addWidget(self.minutes); box.addLayout(timing)
        self.clock_time=NoWheelTimeEdit(); self.clock_time.setDisplayFormat('HH:mm'); self.clock_time.setAccessibleName(t('Daily action time'))
        minute=value.get('clock_minute',22*60); self.clock_time.setTime(QTime(minute//60,minute%60)); timing.addWidget(self.clock_time)
        self.session_limit=NoWheelDoubleSpinBox(); self.session_limit.setDecimals(0); self.session_limit.setRange(1,10000); self.session_limit.setKeyboardTracking(False)
        self.session_limit.setAccessibleName(t('Allowed sessions')); self.session_limit.setValue(int(value['offset']) if value.get('time_mode')=='sessions' else 5); timing.addWidget(self.session_limit)
        self.clock_note=label('','muted'); self.clock_note.setWordWrap(True)
        self.old_time=label(t('Previous timing is preserved. Change the minutes to use active-use timing.'),'muted'); self.old_time.setWordWrap(True); box.addWidget(self.old_time)
        self.convert_time=button(t('Use active-use timing'),lambda:self.time_changed(self.minutes.value()),'quiet'); box.addWidget(self.convert_time,0,Qt.AlignLeft)
        from .qt_session_choices import ChoiceFields
        self.choices=ChoiceFields(self) if value.get('session_choice') else None
        if self.choices:box.addWidget(self.choices)
        from .qt_step_targets import TargetFields
        self.targets={}
        for scope in owner.target_types():
            fields=TargetFields(self,scope); self.targets[scope]=fields; box.addWidget(fields)
        primary=next(iter(self.targets.values()))
        for name in ('sound','popup','extra','allowance','break_controls','break_mode','break_minutes','redirect_controls','redirect_url'):
            setattr(self,name,getattr(primary,name))
        self.hint=label(t('Breaks repeat after the same amount of use, only while time remains in the budget. The break ends after this time even in another application.'),'muted')
        self.hint.setWordWrap(True)
        self.early_break=QCheckBox(t('Allow “Break now”'))
        self._early_usage=value.get('allow_early_break',False)
        self.early_break.setChecked(self._early_usage);box.addWidget(self.early_break)
        self.early_note=label(t('After the full break, a fresh usage interval begins. Unused minutes do not carry over; the daily budget is not reset.'),'muted')
        self.early_note.setWordWrap(True)
        self.help=help_text(t(''));self.help.detail.hide()
        self.help_notes=[self.clock_note,*[fields.note for fields in self.targets.values()],self.hint,self.early_note]
        for note in self.help_notes:self.help.body.addWidget(note)
        box.addWidget(self.help)
        self.early_break.toggled.connect(self.early_break_changed)
        self.consent=QCheckBox(t('I understand that closing can lose unsaved work.')); box.addWidget(self.consent)
        self.minutes.valueChanged.connect(self.time_changed); self.kind.currentIndexChanged.connect(self.kind_changed); self.kind.activated.connect(self.kind_changed)
        self.time_mode.currentIndexChanged.connect(self.timing_changed); self.time_mode.activated.connect(self.timing_changed); self.clock_time.timeChanged.connect(self.clock_changed)
        self.session_limit.valueChanged.connect(self.sessions_changed)
        self.consent.toggled.connect(owner.consent_changed)
        self.sync_plan()

    def sync_plan(self):
        plan=self.owner.editor.restriction_plans[self.owner.key]
        blocked=self.consent.blockSignals(True); self.consent.setChecked(plan['close_confirmed']); self.consent.blockSignals(blocked)
        for fields in self.targets.values(): fields.sync()
        self.update_controls()

    def update_controls(self):
        clock=self.value.get('time_mode')=='clock'; sessions=self.value.get('time_mode')=='sessions'; legacy=self.value.get('time_mode') not in ('usage','clock','sessions'); t=self.owner.app.t
        choosing=bool(self.value.get('session_choice'))
        desktop=any(scope in self.targets for scope in ('app','site'))
        self.kind.setVisible(not choosing); self.choice_heading.setVisible(choosing)
        self.time_mode.setVisible(not choosing); self.when_label.setVisible(not choosing)
        self.old_time.setVisible(legacy); self.convert_time.setVisible(legacy)
        self.minutes.setVisible(not clock and not sessions); self.clock_time.setVisible(clock); self.session_limit.setVisible(sessions); self.clock_note.setVisible(clock or sessions)
        self.time_label.setText(t('Daily action time' if clock else 'Allowed sessions' if sessions else 'After use (minutes)'))
        if sessions:self.clock_note.setText(t('Allows {count} sessions; the action starts on session {next}. The count resets at the budget renewal.',count=self.value['offset'],next=self.value['offset']+1))
        if clock:
            renewal=self.owner.editor.reset_overrides.get(self.owner.key,self.owner.app.settings.budget_reset_minute)
            minute=self.value['clock_minute']; start=f'{renewal//60:02d}:{renewal%60:02d}'; end=f'{minute//60:02d}:{minute%60:02d}'
            text='Usable from {start} to {end}; restricted afterwards until the next renewal.' if self.value['kind'] not in ('notify','break') else 'The budget renews at {start}. This action happens at {end}.'
            self.clock_note.setText(t(text,start=start,end=end))
        for fields in self.targets.values(): fields.update_controls()
        self.hint.setVisible(self.value['kind']=='break')
        early=desktop and self.value['kind']=='break' and self.value.get('time_mode')=='usage'
        self.early_break.setVisible(early);self.early_note.setVisible(early and self.early_break.isChecked())
        self.hint.setText(t('After the break, the same number of new sessions is allowed before the next break.' if sessions else 'This break starts once on each selected day, at the chosen time.' if clock else
                           'Breaks repeat after the same amount of use, only while time remains in the budget. The break ends after this time even in another application.'))
        self.consent.setVisible(any(fields.needs_consent() for fields in self.targets.values()))
        if choosing:
            self.session_limit.hide(); self.time_label.hide(); self.clock_note.hide(); self.hint.hide(); self.consent.hide()
        else: self.time_label.show()
        self.help.setVisible(not choosing and any(not note.isHidden() for note in self.help_notes))

    def time_changed(self,value):
        if self.time_mode.currentData()!='usage': return
        self.value['offset']=value*60; self.value['time_mode']='usage'
        if self.value['kind']=='break':self.early_break.setChecked(self._early_usage)
        self.value.pop('clock_minute',None)
        blocked=self.time_mode.blockSignals(True); self.time_mode.setCurrentIndex(self.time_mode.findData('usage')); self.time_mode.blockSignals(blocked)
        self.update_controls(); self.owner.changed()

    def early_break_changed(self,enabled):
        if self.time_mode.currentData()=='usage':self._early_usage=enabled
        if enabled:self.value['allow_early_break']=True
        else:self.value.pop('allow_early_break',None)
        self.update_controls();self.owner.changed()

    def timing_changed(self,*args):
        if self.time_mode.currentData()=='clock': self.clock_changed(self.clock_time.time())
        elif self.time_mode.currentData()=='sessions': self.sessions_changed(self.session_limit.value())
        else: self.time_changed(self.minutes.value())

    def sessions_changed(self,value):
        if self.time_mode.currentData()!='sessions': return
        self.early_break.setChecked(False)
        self.value.pop('allow_early_break',None)
        self.value.update(time_mode='sessions',offset=int(value)); self.value.pop('clock_minute',None)
        self.update_controls(); self.owner.changed()

    def clock_changed(self,value):
        if self.time_mode.currentData()!='clock': return
        self.early_break.setChecked(False)
        self.value.pop('allow_early_break',None)
        self.value.update(time_mode='clock',clock_minute=value.hour()*60+value.minute(),offset=0)
        self.update_controls(); self.owner.changed()

    def kind_changed(self,*args):
        kind=self.kind.currentData()
        if kind is None: return
        old=self.value['kind']
        if kind=='restrict' and not self.application_budget: kind='cover'
        self.value['kind']=kind
        if kind!='break':self.early_break.setChecked(False);self.value.pop('allow_early_break',None)
        if kind!=old: self.value.pop('targets',None)
        if kind=='restrict' and old!='cover' and not self._defaulted_allowance:
            self._defaulted_allowance=True
            plan=self.owner.editor.restriction_plans[self.owner.key]
            if not plan['extension_minutes'] and not any(item is not self.value and item['kind'] in ('cover','minimize','restrict') for item in plan['steps']):
                self.owner.extra_changed(5)
        if self.legacy_kind and kind!=self.legacy_kind:
            index=self.kind.findData(self.legacy_kind)
            if index>=0:
                blocked=self.kind.blockSignals(True); self.kind.removeItem(index); self.kind.blockSignals(blocked)
            self.legacy_kind=None
        if kind=='break':
            if self.value.get('time_mode') not in ('usage','clock','sessions'): self.value.update(offset=self.minutes.value()*60,time_mode='usage')
            self.value.setdefault('break_mode','minimize'); self.value.setdefault('break_minutes',5)
        else:
            for key in ('break_mode','break_minutes','redirect_url'): self.value.pop(key,None)
        if kind!='notify' and self.value.get('time_mode')!='usage' and self.value['offset']<0:
            self.value.update(offset=self.minutes.value()*60,time_mode='usage')
        if kind=='notify' and not (self.value['sound'] or self.value['popup']): self.value['popup']=True
        self.sync_plan(); self.owner.changed()


class RestrictionBlocks(QWidget):
    def __init__(self,editor):
        super().__init__(); self.editor=editor; self.app=editor.app; self.key=None; self.cards=[]; self.loading=False
        t=self.app.t; outer=QVBoxLayout(self); outer.setContentsMargins(0,0,0,0); outer.setSpacing(12)
        outer.addWidget(label(t('Warnings and restrictions'),'section'))
        self.body=QWidget(); body=QVBoxLayout(self.body); body.setContentsMargins(0,0,0,0); body.setSpacing(10)
        self.rows=QVBoxLayout(); self.rows.setContentsMargins(0,0,0,0); self.rows.setSpacing(8); body.addLayout(self.rows)
        self.legacy_warning_card=self.legacy_card('Warning','warning_seconds',self.remove_legacy_warning)
        self.legacy_restrict_card=self.legacy_card('Minimize game','restriction_seconds',self.remove_legacy_restriction)
        self.legacy_single_card=self.single_legacy_card()
        self.empty=label('','muted'); self.empty.setWordWrap(True); body.addWidget(self.empty)
        actions=QHBoxLayout();actions.addWidget(label(t('Add action'),'muted'))
        self.add_restriction=button(t('Restriction'),lambda:self.add('restrict'),'primary')
        self.add_restriction.setIcon(glyph('plus')); actions.addWidget(self.add_restriction)
        self.add_break=button(t('Break'),lambda:self.add('break'));actions.addWidget(self.add_break)
        self.add_step=button(t('Warning'),lambda:self.add('notify'));actions.addWidget(self.add_step)
        self.add_choice=button(t('Opening choice'),lambda:self.add('choice'));actions.addWidget(self.add_choice)
        actions.addStretch(); body.addLayout(actions)
        self.restore=button(t('Restore previous settings'),self.restore_legacy,'quiet')
        body.addWidget(self.restore,0,Qt.AlignRight)
        outer.addWidget(self.body)
        self.editor.schedule.selection_changed.connect(self.schedule_changed)
        self.set_budget(None)

    def legacy_card(self,title,field,remove):
        card=QWidget(); card.setObjectName('StepCard'); card.setAttribute(Qt.WA_StyledBackground)
        box=QVBoxLayout(card); box.setContentsMargins(16,14,16,14); box.setSpacing(10)
        heading=QHBoxLayout(); card.number=label('','section'); heading.addWidget(card.number)
        heading.addWidget(label(self.app.t(title),'section'),1)
        trash=button('',remove,'quiet'); trash.setIcon(glyph('trash')); trash.setIconSize(QSize(20,20)); trash.setFixedSize(40,40)
        trash.setAccessibleName(self.app.t('Remove step')); trash.setToolTip(self.app.t('Remove step')); heading.addWidget(trash)
        box.addLayout(heading); box.addWidget(self.editor.schedule._groups[field]); self.rows.addWidget(card)
        card.hide(); return card

    def single_legacy_card(self):
        card=QWidget(); card.setObjectName('StepCard'); card.setAttribute(Qt.WA_StyledBackground)
        box=QVBoxLayout(card); box.setContentsMargins(16,14,16,14); box.setSpacing(10)
        heading=QHBoxLayout(); card.number=label('','section'); heading.addWidget(card.number)
        heading.addWidget(label(self.app.t('Restrict when the budget runs out'),'section'),1)
        trash=button('',self.remove_single_legacy,'quiet'); trash.setIcon(glyph('trash')); trash.setIconSize(QSize(20,20)); trash.setFixedSize(40,40)
        trash.setAccessibleName(self.app.t('Remove step')); trash.setToolTip(self.app.t('Remove step')); heading.addWidget(trash)
        box.addLayout(heading)
        card.note=label('','muted'); card.note.setWordWrap(True); box.addWidget(card.note); self.rows.addWidget(card); card.hide(); return card

    def remove_single_legacy(self):
        if not self.key: return
        if self.key.startswith('game:'):
            plan=self.editor.restriction_plans.get(self.key)
            if plan is None:
                plan=new_plan(legacy=True); self.editor.restriction_plans[self.key]=plan
            plan['legacy_enforce']=False; self.changed()
        else:
            rule=self.editor.rule(self.key)
            if rule: rule['enforce']=False
        self.refresh_state(); self.refresh_order()

    def schedule_changed(self):
        if self.key=='shared-games' and not self.loading:
            schedule=self.editor.schedule
            if not legacy_warning_active(self.editor.restriction_plans,self.key):
                adjusted=False
                for day in schedule._selected:
                    plan=schedule._plans[day]
                    if plan['limit_seconds']>0 and not 0<plan['warning_seconds']<plan['limit_seconds']:
                        plan['warning_seconds']=plan['limit_seconds']*.8
                        schedule._edits.setdefault(day,{})['warning_seconds']=plan['warning_seconds']; adjusted=True
                if adjusted: schedule.load_selection()
            for card in self.cards:
                if card.value.get('time_mode') not in ('usage','clock','sessions'):
                    blocked=card.minutes.blockSignals(True)
                    card.minutes.setValue(max(.01,self.step_time(card.value)/60))
                    card.minutes.blockSignals(blocked)
            self.refresh_state(); self.refresh_order()

    def remove_legacy_warning(self):
        if self.key!='shared-games': return
        plan=self.editor.restriction_plans.get(self.key)
        if plan is None:
            plan=new_plan(legacy=True); self.editor.restriction_plans[self.key]=plan
        plan['legacy_warning']=False; self.changed(); self.set_budget(self.key); self.editor.controls()

    def remove_legacy_restriction(self):
        if self.key=='shared-games': self.editor.schedule.change('restriction_enabled',False)

    def set_budget(self,key):
        self.loading=True; self.key=key
        plan=self.editor.restriction_plans.get(key)
        self.body.setVisible(bool(key)); self.setVisible(bool(key))
        for card in self.cards: self.rows.removeWidget(card); card.hide(); card.deleteLater()
        self.cards=[]
        if plan is not None:
            for value in plan['steps']: self._card(value)
        self.loading=False; self.refresh_state(); self.refresh_order()

    def restore_legacy(self):
        if self.loading or self.key not in self.editor.restriction_plans: return
        self.editor.restriction_plans.pop(self.key)
        self.editor.restriction_changed.add(self.key); self.set_budget(self.key); self.editor.controls()

    def changed(self):
        if not self.loading and self.key:
            self.editor.restriction_changed.add(self.key)
            if getattr(self.editor.unlock,'key',None)==self.key:self.editor.unlock.update_repeat(edited=True)
        if hasattr(self.editor,'drafts'): self.editor.drafts.queue()

    def extra_changed(self,value):
        if not self.loading and self.key in self.editor.restriction_plans:
            self.editor.restriction_plans[self.key]['extension_minutes']=int(value); self.changed()
            for card in self.cards: card.sync_plan()

    def consent_changed(self,checked):
        if not self.loading and self.key in self.editor.restriction_plans:
            self.editor.restriction_plans[self.key]['close_confirmed']=checked; self.changed()
            for card in self.cards: card.sync_plan()

    def _card(self,value):
        card=StepCard(self,value); self.cards.append(card); self.rows.addWidget(card)

    def is_application_budget(self):
        if self.key=='shared-games' or self.key and self.key.startswith('game:'): return True
        rule=self.editor.rule(self.key)
        if not rule or not rule['members']: return True
        return any(m['kind'] in ('game','app','android') or m['kind']=='category' and m['value'] in ('games','apps') for m in rule['members'])

    def has_single_member(self):
        if self.key and self.key.startswith('game:'): return True
        rule=self.editor.rule(self.key)
        return bool(rule and len(rule['members'])==1 and rule['members'][0]['kind']!='category')

    def target_types(self):
        result=['app'] if self.is_application_budget() else []
        rule=self.editor.rule(self.key)
        if rule and any(m['kind']=='android' for m in rule['members']):
            if not any(m['kind'] in ('game','app','category') for m in rule['members']):result=[]
            result.append('android')
        if rule and any(m['kind']=='site' or m=={'kind':'category','value':'sites'} for m in rule['members']): result.append('site')
        return result or ['app']

    def add(self,kind):
        if not self.key: return
        plan=self.editor.restriction_plans.get(self.key)
        if plan is None:
            plan=new_plan(legacy=True); self.editor.restriction_plans[self.key]=plan; self.set_budget(self.key); self.editor.controls()
        if len(plan['steps'])>=20: return
        if kind=='choice':
            from .session_choices import defaults
            # Keep the existing transport format. Question steps never trigger
            # an action or contribute a session threshold on any client.
            value=dict(step('cover',1),time_mode='sessions',session_choice=defaults(self.app.t,by_time=True))
        else:
            value=step('cover' if kind=='restrict' else kind,self.base_limit(),sound=kind=='notify',popup=kind=='notify',usage=True)
        if self.target_types()==['android']:
            value['targets']={'app':{'enabled':False},'site':{'enabled':False},'android':{'enabled':True}}
        plan['steps'].append(value); self._card(value); self.changed(); self.refresh_state(); self.refresh_order()

    def remove_step(self,card):
        plan=self.editor.restriction_plans.get(self.key)
        if plan is None or card not in self.cards: return
        plan['steps'].remove(card.value); self.cards.remove(card); self.rows.removeWidget(card); card.hide(); card.deleteLater()
        self.changed(); self.refresh_state(); self.refresh_order()

    def base_limit(self):
        if self.key=='shared-games' and self.editor.schedule._selected:
            return self.editor.schedule._plans[min(self.editor.schedule._selected)]['limit_seconds']
        return self.editor.minutes.value()*60

    def step_time(self,value):
        # The inactive minute field needs a real usage default when switching
        # from sessions/a daily time, never an ordering key or session count.
        if value.get('time_mode') in ('sessions','clock'):return self.base_limit()
        return value['offset'] if value.get('time_mode')=='usage' else max(0,self.base_limit()+value['offset'])

    def refresh_order(self):
        # Existing legacy actions precede added cards. Time/mode edits never
        # reorder either the saved steps or the widgets being edited.
        legacy=[self.legacy_warning_card,self.legacy_restrict_card,self.legacy_single_card]
        ordered=[card for card in legacy if not card.isHidden()]+self.cards
        for index,card in enumerate(ordered):
            if self.rows.itemAt(index).widget() is not card:
                self.rows.removeWidget(card); self.rows.insertWidget(index,card)
            card.number.setText(str(index+1)+'.')

    def refresh_state(self):
        active=self.key in self.editor.restriction_plans
        shared=self.key=='shared-games'; schedule=self.editor.schedule
        warning=shared and legacy_warning_active(self.editor.restriction_plans,self.key) and bool(schedule._selected)
        restriction=shared and legacy_active(self.editor.restriction_plans,self.key) and any(schedule._plans[d]['restriction_enabled'] for d in schedule._selected)
        rule=self.editor.rule(self.key)
        single=(bool(self.key and self.key.startswith('game:') and legacy_restriction_active(self.editor.restriction_plans,self.key))
                or bool(rule and rule['enforce'] and legacy_active(self.editor.restriction_plans,self.key)))
        if hasattr(self.editor,'access') and not self.editor.access.usage_limits.get(self.key,True):
            warning=restriction=single=False
        self.legacy_warning_card.setVisible(bool(warning)); self.legacy_restrict_card.setVisible(bool(restriction)); self.legacy_single_card.setVisible(single)
        notes=[]; types=self.target_types()
        if 'app' in types: notes.append(self.app.t('At the budget limit, applications and games are minimized after 10 seconds.'))
        if 'site' in types: notes.append(self.app.t('At the budget limit, websites are blocked.'))
        self.legacy_single_card.note.setText('\n'.join(notes))
        self.body.setVisible(bool(self.key)); self.empty.setVisible(not self.cards and not warning and not restriction and not single)
        self.empty.setText(self.app.t('No actions yet.'))
        self.restore.setVisible(active)
        self.add_step.setEnabled(len(self.cards)<20);self.add_choice.setEnabled(len(self.cards)<20)
        self.add_break.setEnabled(len(self.cards)<20);self.add_restriction.setEnabled(len(self.cards)<20)
        self.editor.schedule.set_custom_steps(bool(active and self.key=='shared-games'))
