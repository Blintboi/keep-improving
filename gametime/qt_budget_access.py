"""Active weekdays and optional minute caps, drafted with the budget editor."""
from copy import deepcopy
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QVBoxLayout,QHBoxLayout
from .qt_widgets import label,button,panel
from .schedule import DAY_NAMES
from .qt_schedule import DAY_SHORT


class BudgetAccess:
    def __init__(self,editor):
        self.editor=editor; self.t=editor.app.t; self.loading=False
        self.saved(editor.app.settings)
        self.widget=panel(); box=QVBoxLayout(self.widget); box.setContentsMargins(22,16,22,18); box.setSpacing(10)
        heading=QHBoxLayout(); heading.addWidget(label(self.t('Active days for this budget'),'section')); heading.addStretch()
        heading.addWidget(button(self.t('Every day'),lambda:self.select(range(7)),'quiet')); box.addLayout(heading)
        row=QHBoxLayout(); row.setSpacing(8); self.days=[]
        for day in range(7):
            item=button(self.t(DAY_SHORT[day]),lambda checked=False:self.changed(),'day'); item.setCheckable(True); item.setFixedSize(56,44)
            item.setAccessibleName(self.t(DAY_NAMES[day])); self.days.append(item); row.addWidget(item)
        row.addStretch(); box.addLayout(row)
        self.widget.setToolTip(self.t('A selected day starts at this budget’s daily renewal time.'))
        self.none=label(self.t('This budget is inactive until you select a day.'),'muted'); self.none.setWordWrap(True); box.addWidget(self.none)
        from .qt_device_scope import DeviceScope
        self.devices=DeviceScope(editor.app,budget=True);box.addWidget(self.devices);self.devices.changed.connect(self.scope_changed)

    def saved(self,settings):
        self.unlocks=deepcopy(settings.budget_unlocks);self.changed_unlocks=set()
        self.active_days=deepcopy(settings.budget_active_days); self.usage_limits=dict(settings.budget_usage_limits)
        self.changed_days=set(); self.changed_limits=set()
        self.switches=dict(settings.budget_switches); self.changed_switches=set()
        self.device_scopes=deepcopy(settings.budget_devices);self.changed_scopes=set()

    def choose(self,key):
        self.loading=True
        values=self.active_days.get(key,list(range(7)))
        for day,item in enumerate(self.days): item.setChecked(day in values)
        enabled=self.usage_limits.get(key,True)
        self.editor.usage_limit.setChecked(enabled); self.editor.shared_usage_limit.setChecked(enabled)
        self.none.setVisible(not values); self.widget.setVisible(bool(key))
        self.editor.unlock.choose(key)
        self.devices.set_value(self.device_scopes.get(key));self.devices.setVisible(bool(key) and key!='computer-window' and not key.startswith('computer-'))
        self.loading=False

    def select(self,days):
        for day,item in enumerate(self.days): item.setChecked(day in days)
        self.changed()

    def changed(self):
        key=self.editor.current
        if self.loading or self.editor.loading or not key: return
        values=[day for day,item in enumerate(self.days) if item.isChecked()]
        if len(values)==7: self.active_days.pop(key,None)
        else: self.active_days[key]=values
        self.changed_days.add(key); self.none.setVisible(not values)
        if hasattr(self.editor,'drafts'): self.editor.drafts.queue()

    def usage_changed(self,enabled):
        key=self.editor.current
        if self.loading or self.editor.loading or not key or key=='computer-window': return
        if enabled: self.usage_limits.pop(key,None)
        else: self.usage_limits[key]=False
        self.changed_limits.add(key); self.editor.controls(); self.editor.steps.refresh_state()

    def scope_changed(self):
        key=self.editor.current
        if self.loading or not key:return
        self.device_scopes[key]=self.devices.value();self.changed_scopes.add(key)
        if hasattr(self.editor,'drafts'):self.editor.drafts.queue()

    def discard(self,key,settings):
        for destination,source,changed in ((self.unlocks,settings.budget_unlocks,self.changed_unlocks),
                                           (self.active_days,settings.budget_active_days,self.changed_days),
                                           (self.switches,settings.budget_switches,self.changed_switches),
                                           (self.usage_limits,settings.budget_usage_limits,self.changed_limits),
                                           (self.device_scopes,settings.budget_devices,self.changed_scopes)):
            if key in source: destination[key]=deepcopy(source[key])
            else: destination.pop(key,None)
            changed.discard(key)

    def remove(self,key):
        self.unlocks.pop(key,None);self.changed_unlocks.add(key)
        self.switches.pop(key,None); self.changed_switches.add(key)
        self.active_days.pop(key,None); self.usage_limits.pop(key,None)
        self.changed_days.add(key); self.changed_limits.add(key)
        self.device_scopes.pop(key,None);self.changed_scopes.add(key)

    def values(self,base):
        result={}
        for field,draft,changed in (('budget_unlocks',self.unlocks,self.changed_unlocks),('budget_active_days',self.active_days,self.changed_days),('budget_usage_limits',self.usage_limits,self.changed_limits),('budget_devices',self.device_scopes,self.changed_scopes),('budget_switches',self.switches,self.changed_switches)):
            values=deepcopy(getattr(base,field))
            for key in changed:
                if key in draft: values[key]=deepcopy(draft[key])
                else: values.pop(key,None)
            result[field]=values
        return result
