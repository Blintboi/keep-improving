"""Independent opening choices with optional visit counting and time metering."""
import uuid
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QSizePolicy
from .qt_translation import QCheckBox, QLineEdit
from .qt_widgets import label, button, help_text, NoWheelDoubleSpinBox, NoWheelComboBox


class ChoiceFields(QWidget):
    def __init__(self, card):
        super().__init__(card); self.card = card
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)
        t = card.owner.app.t
        box = QVBoxLayout(self); box.setContentsMargins(0, 0, 0, 0); box.setSpacing(10)
        self.body = QWidget(); self.body_box = QVBoxLayout(self.body); self.body_box.setContentsMargins(0, 0, 0, 0)
        self.allocation_label=label(t('Session allowance'), 'muted'); self.body_box.addWidget(self.allocation_label)
        self.allocation = NoWheelComboBox(); self.allocation.setAccessibleName(t('Session allowance'))
        self.allocation.addItem(t('Shared allowance'),'shared');self.allocation.addItem(t('Separate allowance per member'),'activity')
        self.body_box.addWidget(self.allocation)
        self.body_box.addWidget(label(t('Do not ask again for (minutes)'), 'muted'))
        self.remember_minutes=NoWheelDoubleSpinBox();self.remember_minutes.setDecimals(0);self.remember_minutes.setRange(0,1440)
        self.remember_minutes.setAccessibleName(t('Do not ask again for (minutes)'));self.remember_minutes.setKeyboardTracking(False)
        self.body_box.addWidget(self.remember_minutes)
        self.body_box.addWidget(label(t('Question'), 'muted'))
        self.question = QLineEdit(); self.question.setMaxLength(180); self.question.setAccessibleName(t('Opening question'))
        self.body_box.addWidget(self.question)
        self.rows = QWidget(); self.rows_box = QVBoxLayout(self.rows); self.rows_box.setContentsMargins(0, 0, 0, 0)
        self.body_box.addWidget(self.rows)
        self.add = button(t('Add choice'), self.add_choice, 'quiet'); self.body_box.addWidget(self.add)
        scope = help_text(t('For this many minutes, this device remembers your answer when you return to the same activity. Returning does not use another allowance or extend the delay. Zero asks on every return. Other restrictions still apply.')+'\n\n'+
            t('Shared: all members use the same count for each answer. Separate: each application or website gets the full count for each answer.')+'\n\n'+
            t('The number of openings and the time budget are independent. Turn off time counting for an answer to keep it available after the minutes run out. Other restrictions still apply.')+'\n\n'+
            t('On budgets shared across devices, limited answers count together after sync. Local or per-device budgets count separately. Counts reset at budget renewal. Keep the desktop app running to show opening questions on this computer.'))
        scope.setWordWrap(True); self.body_box.addWidget(scope); box.addWidget(self.body)
        self.question.textChanged.connect(self.question_changed)
        self.allocation.currentIndexChanged.connect(self.allocation_changed)
        self.remember_minutes.valueChanged.connect(self.remember_changed)
        self.option_widgets = []; self.rebuild()

    def changed(self): self.card.owner.changed()

    def remember_changed(self,value):
        if self.card.value.get('session_choice'):
            self.card.value['session_choice']['remember_minutes']=int(value);self.changed()

    def allocation_changed(self):
        if self.card.value.get('session_choice'):
            self.card.value['session_choice']['allocation']=self.allocation.currentData();self.changed()

    def question_changed(self, value):
        if self.card.value.get('session_choice'):
            self.card.value['session_choice']['question'] = value; self.changed()

    def update_allocation(self):
        options=self.card.value['session_choice']['options']
        show=not self.card.owner.has_single_member() and any(o['limit'] is not None for o in options)
        self.allocation_label.setVisible(show);self.allocation.setVisible(show)

    def rebuild(self):
        while self.rows_box.count():
            item = self.rows_box.takeAt(0)
            if item.widget(): item.widget().hide(); item.widget().deleteLater()
        self.option_widgets = []; value = self.card.value.get('session_choice')
        self.body.setVisible(bool(value))
        if not value: return
        t = self.card.owner.app.t
        blocked=self.remember_minutes.blockSignals(True);self.remember_minutes.setValue(value.get('remember_minutes',0));self.remember_minutes.blockSignals(blocked)
        blocked=self.allocation.blockSignals(True);self.allocation.setCurrentIndex(self.allocation.findData(value.get('allocation','shared')));self.allocation.blockSignals(blocked)
        blocked = self.question.blockSignals(True); self.question.setText(value['question']); self.question.blockSignals(blocked)
        for index, option in enumerate(value['options']):
            row = QWidget(); layout = QVBoxLayout(row); layout.setContentsMargins(0, 6, 0, 6)
            heading = QHBoxLayout()
            name = QLineEdit(option['label']); name.setMaxLength(120); name.setAccessibleName(t('Choice name {number}', number=index+1))
            heading.addWidget(name, 1)
            remove = button(t('Remove choice'), lambda checked=False, identity=option['id']: self.remove_choice(identity), 'quiet')
            heading.addWidget(remove); layout.addLayout(heading)
            allowance = QHBoxLayout(); allowance.setSpacing(12)
            unlimited = QCheckBox(t('Unlimited openings')); unlimited.setChecked(option['limit'] is None); allowance.addWidget(unlimited)
            caption = label(t('Daily sessions'), 'muted'); allowance.addWidget(caption)
            count = NoWheelDoubleSpinBox(); count.setDecimals(0); count.setRange(1, 10000); count.setKeyboardTracking(False)
            count.setAccessibleName(t('Daily allowance for choice {number}', number=index+1)); count.setValue(option['limit'] or 2)
            count.setEnabled(option['limit'] is not None); caption.setEnabled(option['limit'] is not None)
            allowance.addWidget(count); allowance.addStretch(); layout.addLayout(allowance)
            metered=QCheckBox(t('Count time toward this budget'))
            metered.setChecked(option.get('count_time',True));layout.addWidget(metered)
            metered.toggled.connect(lambda checked, option=option: self.metering_changed(option,checked))
            allowed=QCheckBox(t('Allow during focus even if blocked'))
            allowed.setChecked(option.get('allow_focus',False)); layout.addWidget(allowed)
            allowed.toggled.connect(lambda checked, option=option: self.focus_changed(option,checked))
            # Attach controls before showing them, otherwise Qt briefly creates
            # separate native windows when rebuilding the editor (also on save).
            count.setVisible(option['limit'] is not None); caption.setVisible(option['limit'] is not None)
            name.textChanged.connect(lambda text, option=option: self.rename(option, text))
            count.valueChanged.connect(lambda amount, option=option: self.limit_changed(option, amount))
            unlimited.toggled.connect(lambda checked, option=option, count=count, caption=caption: self.unlimited_changed(option, checked, count, caption))
            self.option_widgets.append((name, unlimited, count, remove)); self.rows_box.addWidget(row)
            if len(value['options']) <= 2: remove.hide()
        self.add.setEnabled(len(value['options']) < 8)
        self.update_allocation()

    def rename(self, option, text): option['label'] = text; self.changed()

    def focus_changed(self,option,checked):
        if checked: option['allow_focus']=True
        else: option.pop('allow_focus',None)
        self.changed()

    def metering_changed(self,option,checked):
        if checked: option.pop('count_time',None)
        else: option['count_time']=False
        self.changed()

    def limit_changed(self, option, amount):
        if option['limit'] is not None: option['limit'] = int(amount); self.changed()

    def unlimited_changed(self, option, checked, count, caption):
        option['limit'] = None if checked else int(count.value())
        count.setEnabled(not checked); caption.setEnabled(not checked)
        count.setVisible(not checked); caption.setVisible(not checked); self.update_allocation(); self.changed()

    def add_choice(self):
        options = self.card.value['session_choice']['options']
        if len(options) >= 8: return
        options.append(dict(id=uuid.uuid4().hex, label=str(self.card.owner.app.t('New choice')), limit=None))
        self.rebuild(); self.changed()

    def remove_choice(self, identity):
        options = self.card.value['session_choice']['options']
        if len(options) <= 2: return
        options[:] = [item for item in options if item['id'] != identity]
        self.rebuild(); self.changed()
