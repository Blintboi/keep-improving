"""Opening choices on the same native surface as application covers."""
import json
import os
import time
from datetime import datetime
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QVBoxLayout, QScrollArea, QWidget
from .qt_widgets import label, button
from .session_choices import ChoiceLedger, OpeningQuestion, Visits, allowance_activity, counts_time
from .focus import app_key
from .wellbeing import applies
from . import restriction_native as native, win32


class ChoiceScreen(QDialog):
    def __init__(self, gate):
        super().__init__(None, Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.gate = gate; self.target = None; self.signature = None
        t = gate.app.t; self.setWindowTitle(t('Opening choice'))
        self.setStyleSheet('QDialog {background:#10191b;color:#edf4f2;} QLabel {color:#edf4f2;}')
        layout = QVBoxLayout(self); layout.setContentsMargins(32, 24, 32, 24); layout.setSpacing(16)
        self.budget_name = label('', 'eyebrow'); self.budget_name.setWordWrap(True); layout.addWidget(self.budget_name)
        self.question = label('', 'title'); self.question.setWordWrap(True); layout.addWidget(self.question)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QScrollArea.NoFrame)
        self.options = QWidget(); self.options_box = QVBoxLayout(self.options); self.options_box.setContentsMargins(0, 0, 0, 0)
        scroll.setWidget(self.options); layout.addWidget(scroll, 1)
        self.note = label(t('Choose a reason to continue. Each accepted choice counts as one visit.'), 'muted')
        self.note.setWordWrap(True); layout.addWidget(self.note)
        self.leave_button = button(t('Use another application'), self.leave, 'quiet'); layout.addWidget(self.leave_button)
        self.choice_buttons = {}

    def render(self, name, value, options, activity='',grouped=False):
        signature = json.dumps((name, value, options, activity, grouped,self.gate.app.settings.language), sort_keys=True)
        if signature == self.signature: return
        self.signature = signature; self.budget_name.setText(name); self.question.setText(value['question'])
        while self.options_box.count():
            item = self.options_box.takeAt(0)
            if item.widget(): item.widget().hide(); item.widget().deleteLater()
        self.choice_buttons = {}; t = self.gate.app.t
        self.setWindowTitle(t('Opening choice'))
        allocation = t('Separate allowance for this activity') if value.get('allocation')=='activity' else t('Shared allowance across this budget')
        if grouped:allocation=t('Each matching rule uses its own allowance')
        self.note.setVisible(any(o['remaining'] is not None for o in options))
        self.note.setText(allocation + '. ' + t('Choose a reason to continue. Each accepted choice counts as one visit.'))
        self.leave_button.setText(t('Use another application'))
        for option in options:
            remaining = option['remaining']
            detail = t('Unlimited openings') if remaining is None else t('No visits left today') if remaining == 0 else t('{remaining} of {limit} visits left today', remaining=remaining, limit=option['limit'])
            until=option.get('locked_until',0)
            if until:
                reason=t('Daily time used up') if until<0 else t('Available after the break at {time}',time=datetime.fromtimestamp(until).strftime('%H:%M:%S'))
                detail=detail+' · '+reason if remaining is not None else reason
            if option.get('pending') and not until:detail=option['pending']
            enabled=remaining!=0 and not until and not option.get('pending')
            pick = button('', lambda checked=False, identity=option['id']: self.gate.choose(identity), 'primary' if enabled else 'quiet')
            pick.setMinimumHeight(76); pick.setEnabled(enabled)
            pick.setAccessibleName(option['label'] + ' · ' + detail)
            content = QVBoxLayout(pick); content.setContentsMargins(16, 10, 16, 10)
            name = label(option['label'], 'section'); name.setWordWrap(True)
            subtitle = label(detail, 'muted'); subtitle.setWordWrap(True)
            name.setStyleSheet('color:#10221d;' if enabled else 'color:#879591;')
            subtitle.setStyleSheet('color:#234b40;' if enabled else 'color:#879591;')
            for child in (name, subtitle):
                child.setAttribute(Qt.WA_TransparentForMouseEvents); content.addWidget(child)
            self.choice_buttons[option['id']] = pick; self.options_box.addWidget(pick)
        self.options_box.addStretch()

    def leave(self): self.gate.leave()
    def reject(self): self.leave()
    def closeEvent(self, event): self.leave(); event.ignore()


class ChoiceRuntime:
    def __init__(self, runtime):
        self.runtime = runtime; self.app = runtime.app
        self.ledger = ChoiceLedger(self.app.store); self.visits = Visits()
        from .device_sharing import schema
        schema(self.app.store)
        self.ledger.settings=lambda:self.app.settings
        from .unlock_cycle import choice_pending
        self.ledger.condition=lambda q:choice_pending(self.app,q,getattr(self.runtime,'timer_wall',None) or datetime.now().astimezone())
        self.screen = None; self.target = None; self.atom = None; self.entries = []; self.pending = None
        self.settings = None; self.group=[]; self.enabled = False; self.return_grace = 0
        self.focus_scopes=set()
        self.web_visits={}
        self.web_cleanup_day=None

    def remember_web_exemptions(self,browser,host,token,keys):
        # Other tabs can request a question while the foreground tab stays open.
        budgets=self.runtime.state.budgets
        today=datetime.fromtimestamp(self.runtime.state.now).date()
        if self.web_cleanup_day!=today:
            self.web_cleanup_day=today
            self.web_visits={visit:rows for visit,rows in self.web_visits.items()
                             if any(key in budgets and budgets[key].day==day for key,day in rows)}
        visit=(browser,host,token)
        if keys:self.web_visits[visit]=tuple((key,budgets[key].day) for key in keys)
        else:self.web_visits.pop(visit,None)

    def exemptions(self, current, website):
        """Match the accepted purpose to this exact foreground visit."""
        result=set()
        if self.target and self.target.identity==current.identity:
            for budget,step,subject,_ in self.entries:
                if subject[1].startswith('site:') and subject[1]!='site:'+website:continue
                visit=self.visits.current.get((budget.key,step['id']))
                if visit and visit['choice'] and not counts_time(step['session_choice'],visit['choice']):
                    result.add(budget.key)
        bridge=self.app.browser_bridge
        if website and bridge:
            observed=bridge.choice_visit(current.path)
            if observed:
                browser,token=observed
                for key,day in self.web_visits.get((browser,website,token),()):
                    budget=self.runtime.state.budgets.get(key)
                    if budget and budget.day==day:result.add(key)
        return tuple(sorted(result))

    def owned(self):
        return bool(self.screen and self.screen.isVisible() and win32.u.GetForegroundWindow() == int(self.screen.winId()))

    def covers(self,current):
        return bool(self.screen and self.screen.isVisible() and self.target and self.target.identity==current.identity)

    def reset(self):
        self.visits.clear(); self.entries = []; self.group=[]; self.pending = None; self.target = None; self.atom = None
        if self.screen: self.screen.hide()

    def candidates(self, atom, current):
        result = []
        for key in self.runtime.matching(atom):
            budget = self.runtime.state.budgets[key]
            if self.runtime.state.zero_budget(key): continue
            app_members = [m for m in budget.members if m['kind'] != 'site' and m != {'kind': 'category', 'value': 'sites'}]
            site_members = [m for m in budget.members if m['kind'] == 'site' or m == {'kind': 'category', 'value': 'sites'}]
            for step in self.runtime.state.plans[key]['steps']:
                if not step.get('session_choice'): continue
                scope = next((name for name,members in (('site',site_members),('app',app_members))
                    if applies(members,atom,boundaries=self.app.settings.budget_site_boundaries) and step.get('targets',{}).get(name,{}).get('enabled',True)),None)
                if not scope: continue
                bridge=self.app.browser_bridge
                if scope=='site' and bridge and bridge.uses_site_choices(current.path): continue
                subject = 'app:' + app_key(current.path) if scope == 'app' else 'site:' + atom[2]
                if self.runtime.state.action(key, subject, current.identity): continue
                result.append((budget, step, (current.identity,subject,budget.day), allowance_activity(budget.members,atom,scope,boundaries=self.app.settings.budget_site_boundaries)))
        return result

    @staticmethod
    def focus_options(entries,scope):
        questions=[step['session_choice'] for _,step,subject,_ in entries if subject[1].startswith(scope+':')]
        return bool(questions) and all(any(o.get('allow_focus') for o in q['options']) for q in questions)

    def can_ask_instead_of_minimizing(self,current):
        # The focus timer runs before the restriction engine's normal tick.
        # Only prepare it early for a blocked app with a possible exception.
        if not any(o.get('allow_focus') for plan in self.app.settings.restriction_plans.values()
                   for step in plan['steps'] for o in step.get('session_choice',{}).get('options',())): return False
        atom=self.app.wellbeing.atom(current,'')
        if not atom or not native.permitted(current.path,current.identity):return False
        self.runtime.prepare(current.wall)
        return self.focus_options(self.candidates(atom,current),'app')

    def restricted(self):
        if not self.target or not self.atom: return True
        self.focus_scopes=set()
        if self.app.focus.restricting:
            if self.app.focus_application_blocked(self.atom[1],self.atom[0]): self.focus_scopes.add('app')
            if self.app.focus.settings.site_blocked(self.atom[2],self.app.settings.wellbeing_rules): self.focus_scopes.add('site')
            if any(not self.focus_options(self.entries,scope) for scope in self.focus_scopes): return True
        if self.runtime.legacy_block(self.atom,check_focus=False): return True
        for key in self.runtime.matching(self.atom):
            members = self.runtime.state.budgets[key].members
            for scope, selected in (
                ('app:' + app_key(self.target.path), [m for m in members if m['kind'] != 'site' and m != {'kind':'category','value':'sites'}]),
                ('site:' + self.atom[2], [m for m in members if m['kind'] == 'site' or m == {'kind':'category','value':'sites'}])):
                if applies(selected,self.atom,boundaries=self.app.settings.budget_site_boundaries) and self.runtime.state.action(key, scope, self.target.identity): return True
        return False

    def defer_to_restriction(self):
        target = self.target; self.reset()
        if target: native.restore_target(target.path, target.identity)

    def tick(self, current, website, blocked=False):
        settings = self.app.settings
        if self.settings is not settings:
            self.settings = settings
            self.enabled = any(step.get('session_choice') for plan in settings.restriction_plans.values() for step in plan['steps'])
            if not self.enabled:self.reset()
        if not self.enabled: return False
        if not current.interactive or blocked: self.reset(); return False
        if self.owned():
            handle = native.open_target(self.target.path, self.target.identity) if self.target else None
            if not handle: self.reset(); return False
            win32.k.CloseHandle(handle)
            if self.restricted(): self.defer_to_restriction(); return False
            # Renewal and editing are rechecked without manufacturing a visit.
            return self.observe(self.target,self.atom)
        if current.identity.startswith(str(os.getpid()) + ':') and time.monotonic() < self.return_grace:
            return False
        if (self.target and current.identity == self.target.identity and self.atom and self.atom[2]
                and not website and time.monotonic() < self.return_grace):
            # The browser reports losing focus to our question. Let its focus
            # event restore the domain before ending the accepted visit.
            return False
        atom = self.app.wellbeing.atom(current, website)
        if not atom or not native.permitted(current.path, current.identity):
            self.reset(); return False
        return self.observe(current,atom)

    def observe(self,current,atom):
        entries = self.candidates(atom, current)
        self.visits.observe({(budget.key, step['id']): subject for budget, step, subject, activity in entries})
        self.entries = entries; self.target = current; self.atom = atom
        if self.restricted(): self.reset(); return False
        return self.present()

    def present(self):
        self.pending = None
        questions=[]
        for old_budget, old_step, subject, activity in self.entries:
            budget = self.runtime.state.budgets.get(old_budget.key)
            plan = self.runtime.state.plans.get(old_budget.key, {})
            step = next((s for s in plan.get('steps', ()) if s['id'] == old_step['id'] and s.get('session_choice')), None)
            if not budget or not step: continue
            visit = self.visits.current.get((budget.key, step['id']))
            if not visit: continue
            value=step['session_choice']
            lock=self.runtime.state.choice_lock(budget.key,subject[1],value)
            focus_only=subject[1].split(':',1)[0] in self.focus_scopes
            q=OpeningQuestion(budget.key,step['id'],budget.day,visit['token'],value,activity,budget.name,lock,focus_only)
            if (any(o['id']==visit['choice'] and q.permits(o) for o in value['options'])
                    and not (lock and counts_time(value,visit['choice']))): continue
            q,answer=self.ledger.resolve(q,self.runtime.state.now)
            visit['choice']=answer
            if answer is not None:
                continue
            if not questions:self.pending = budget, step, visit, activity
            questions.append(q)
        if not self.pending:
            if self.screen: self.screen.hide()
            return False
        budget, step, visit, activity = self.pending
        self.group=questions[0].matching(questions)
        if self.screen is None: self.screen = ChoiceScreen(self)
        screen = self.screen
        same = bool(screen.isVisible() and screen.target and self.target and screen.target.identity == self.target.identity)
        screen.target = self.target
        options = self.ledger.group_options(self.group)
        screen.render(' · '.join(dict.fromkeys(q.name for q in self.group)), step['session_choice'], options, activity,len(self.group)>1)
        self.runtime.position_screen(screen, self.target, same)
        if not same and screen.isVisible():
            # The question is not application use. Do not count the sample that
            # opened it as an extra measured visit before the accepted visit.
            previous = self.app.focus.previous
            if previous and previous[0].identity == self.target.identity: self.app.focus.previous = None
            previous = self.app.tracker.previous
            if previous and previous.identity == self.target.identity: self.app.tracker.previous = None
            previous = self.app.wellbeing.previous
            if previous and previous[0].identity == self.target.identity:
                self.app.wellbeing.previous = (previous[0],None)
        return screen.isVisible()

    def choose(self, identity):
        if not self.pending or not self.target: return False
        from datetime import datetime
        self.runtime.prepare(datetime.now().astimezone())
        if self.restricted(): self.defer_to_restriction(); return False
        previous = self.group[0]
        handle = native.open_target(self.target.path, self.target.identity)
        if handle: win32.k.CloseHandle(handle)
        if not handle:
            self.reset(); return False
        target = self.target
        if not self.observe(target,self.atom):
            native.restore_target(target.path,target.identity)
            return False
        # The settings can change while the dialog is visible. Reconcile live
        # membership before charging, and accept only the displayed question.
        first = self.group[0]
        if ((first.budget, first.step, first.day, first.visit) != (previous.budget, previous.step, previous.day, previous.visit)
                or first.signature() != previous.signature()):
            return False
        old_labels = {o['id']:o['label'] for o in previous.value['options']}
        if not any(o['id']==identity and o['label']==old_labels.get(identity) for o in first.value['options']):
            return False
        if not self.ledger.choose_group(self.group,identity,self.runtime.state.now):
            self.present(); return False
        from .shared_choices import shared
        if any(shared(self.app.settings.budget_devices.get(q.budget),self.app.settings) for q in self.group):
            self.app.schedule_statistics_event()
        for q in self.group:
            self.visits.current[(q.budget,q.step)]['choice']=self.ledger.recorded(q)
        target = self.target
        if not self.present():
            self.return_grace = time.monotonic() + 3
            self.runtime.audio.close(); native.restore_target(target.path, target.identity)
        return True

    def leave(self):
        target = self.target; self.reset(); self.runtime.audio.close()
        if target: native.minimize_target(target.path, target.identity)

    def close(self):
        self.reset()
        if self.screen: self.screen.deleteLater(); self.screen = None
