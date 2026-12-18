from copy import deepcopy
from dataclasses import replace
from datetime import datetime
import math
import unittest
from unittest.mock import Mock, patch
import test_qt_ui as fixture
from gametime.restriction_policy import Budget, new_plan, step
from gametime.session_choices import defaults
from gametime.tracker import Sample
from gametime.wellbeing import target


class ChoiceInterfaceTests(unittest.TestCase):
    setUpClass=classmethod(fixture.QtInterfaceTests.setUpClass.__func__)
    setUp=fixture.QtInterfaceTests.setUp
    tearDown=fixture.QtInterfaceTests.tearDown
    pump=fixture.QtInterfaceTests.pump

    def test_editor_changes_and_save_never_show_detached_controls(self):
        from PySide6.QtCore import QObject,QEvent
        from PySide6.QtWidgets import QWidget
        seen=[]
        class Watch(QObject):
            def eventFilter(self,obj,event):
                if event.type()==QEvent.Show and isinstance(obj,QWidget) and obj.isWindow(): seen.append(type(obj).__name__)
                return False
        self.app.open_budget(member=target('site','example.com'));watch=Watch();self.qt.installEventFilter(watch)
        try:
            editor=self.app.budget_editor;editor.steps.add_choice.click();card=editor.steps.cards[-1]
            card.choices.add.click();self.app.save_budgets();self.pump(.02)
            self.assertEqual(seen,[])
        finally:self.qt.removeEventFilter(watch)

    def test_opening_targets_distinguish_websites_from_android_apps(self):
        for language, site_label, android_label in (
            ('hu', 'K\u00e9rdezzen a weboldalakn\u00e1l', 'K\u00e9rdezzen az Android-alkalmaz\u00e1sokn\u00e1l'),
            ('en', 'Ask for websites', 'Ask for Android apps'),
        ):
            with self.subTest(language=language):
                self.app.set_language(language)
                self.app.open_budget()
                editor=self.app.budget_editor
                editor.create_group([target('site','example.com'),target('android','com.fixture.reader')])
                editor.steps.add_choice.click(); card=editor.steps.cards[-1]
                self.assertEqual(set(card.targets),{'site','android'})
                toggles={scope:fields.enabled for scope,fields in card.targets.items()}
                self.assertCountEqual([w.text() for w in toggles.values() if not w.isHidden()],
                                      [site_label,android_label])
                self.assertTrue(all(w.isChecked() for w in toggles.values()))
                toggles['site'].click()
                self.assertFalse(toggles['site'].isChecked())
                self.assertTrue(toggles['android'].isChecked())
                key=editor.current
                self.app.save_budgets(); self.assertFalse(self.app.budget_error.text())
                editor.show_editor(key); card=editor.steps.cards[-1]
                self.assertFalse(card.targets['site'].enabled.isChecked())
                self.assertTrue(card.targets['android'].enabled.isChecked())
                card.targets['site'].enabled.click()
                card.targets['android'].enabled.click()
                self.app.save_budgets(); self.assertFalse(self.app.budget_error.text())
                self.assertEqual(self.store.settings().restriction_plans[key]['steps'][-1]['targets'],
                                 {'site':{'enabled':True},'android':{'enabled':False},'app':{'enabled':False}})

    def test_single_target_hides_redundant_controls_and_preserves_saved_choice(self):
        for scope,member in [('site',target('site','example.com')),('android',target('android','com.fixture.reader'))]:
            with self.subTest(scope=scope):
                self.app.open_budget();editor=self.app.budget_editor
                editor.create_group([member]);key=editor.current
                editor.steps.add_break.click()
                pause=editor.steps.cards[-1].targets[scope]
                self.assertTrue(pause.enabled.isHidden())
                self.assertEqual(pause.break_action.isHidden(),scope=='android')
                self.assertFalse(pause.break_minutes.isHidden())
                editor.steps.add_choice.click();card=editor.steps.cards[-1]
                self.assertFalse(card.choices.isHidden())
                self.assertTrue(card.time_mode.isHidden())
                fields=card.targets[scope]
                self.assertTrue(fields.enabled.isHidden())
                self.assertTrue(card.choices.allocation.isHidden())
                self.assertTrue(all(row[3].isHidden() for row in card.choices.option_widgets))
                card.choices.add.click()
                self.assertTrue(all(not row[3].isHidden() for row in card.choices.option_widgets))
                card.choices.option_widgets[-1][3].click()
                # Legacy saved values cannot be rewritten by hiding an input.
                card.choices.allocation.setCurrentIndex(card.choices.allocation.findData('activity'))
                fields.enabled.setChecked(False)
                self.app.save_budgets();self.assertFalse(self.app.budget_error.text())
                editor.show_editor(key);card=editor.steps.cards[-1]
                self.assertEqual(card.choices.allocation.currentData(),'activity')
                self.assertFalse(card.targets[scope].enabled.isHidden())
                card.targets[scope].enabled.click()
                self.assertTrue(card.targets[scope].enabled.isHidden())
                self.app.save_budgets();self.assertFalse(self.app.budget_error.text())
                self.assertTrue(self.store.settings().restriction_plans[key]['steps'][-1]['targets'][scope]['enabled'])

    def test_focus_permission_is_independent_of_metering_and_survives_editor_reopen(self):
        from PySide6.QtWidgets import QCheckBox
        self.app.open_budget(member=target('site','example.com'))
        editor=self.app.budget_editor; key=editor.current; editor.steps.add_choice.click()
        def controls():
            return [w for w in editor.steps.cards[-1].choices.rows_box.parentWidget().findChildren(QCheckBox)
                    if w.text()==self.app.t('Allow during focus even if blocked')]
        self.assertEqual([w.isChecked() for w in controls()],[False,False])
        controls()[0].click();self.assertTrue(self.app.save_budgets())
        editor.show_editor(key);self.pump()
        self.assertEqual([w.isChecked() for w in controls()],[True,False])
        options=self.store.settings().restriction_plans[key]['steps'][-1]['session_choice']['options']
        self.assertTrue(options[0]['allow_focus']);self.assertNotIn('allow_focus',options[1])

    def test_focus_website_needs_explicit_answer_and_hard_restrictions_still_win(self):
        from gametime.browser_choices import request
        gate,s,current=self.configure_gate(site=True);app=self.app;runtime=app.restrictions
        work,casual=s['session_choice']['options']
        app.focus.configure(replace(app.focus.settings,block_sites=['example.com']));app.focus.start(current.awake)
        visit=dict(browser='brave',domain='example.com',visit='a'*32)
        self.assertTrue(request(app,visit)['blocked'])
        work['allow_focus']=True
        policy=runtime.browser_policy(app.focus.policy())
        self.assertTrue(policy['choice_rules'][0]['focus']);self.assertFalse(policy['without_focus']['active'])
        self.assertEqual([o['id'] for o in request(app,visit)['choice']['options']],[work['id']])
        choose=lambda o:request(app,dict(visit,budget='choice',step=s['id'],choice=o['id']),True)
        self.assertFalse(choose(casual)['accepted'])
        result=choose(work);self.assertTrue(result['accepted'])
        self.assertEqual(result['access'],['@focus']);self.assertEqual(result['unmetered'],[])
        self.assertEqual(gate.ledger.counts('choice',s['id'],'2026-11-11'),{work['id']:1})
        runtime.state.plans['choice']['steps'].append(step('cover',0,usage=True))
        self.assertTrue(request(app,visit)['blocked'])

    def test_focus_native_rechecks_visit_and_blocks_old_casual_answer(self):
        gate,s,current=self.configure_gate();app=self.app
        work,casual=s['session_choice']['options']
        work['allow_focus']=True
        app.focus.configure(replace(app.focus.settings,block_apps=[str(self.exe)]))
        self.assertTrue(gate.tick(current,''));self.assertTrue(gate.choose(casual['id']))
        app.focus.start(current.awake)
        with patch('gametime.qt_ui.win32.minimize_game') as minimize:
            app.focus_tick(current);minimize.assert_not_called()
        self.assertTrue(gate.tick(current,''))
        self.assertEqual(list(gate.screen.choice_buttons),[work['id']])
        self.assertFalse(gate.choose(casual['id']))
        self.assertTrue(gate.choose(work['id']))
        self.assertFalse(gate.tick(current,''))
        self.assertEqual(gate.ledger.counts('choice',s['id'],'2026-11-11'),{work['id']:1,casual['id']:1})
        app.focus.pause(current.awake+1);gate.reset()
        self.assertTrue(gate.tick(current,''));self.assertEqual(len(gate.screen.choice_buttons),2)

    def test_browser_choices_use_shared_ledger_and_preserve_visit_on_retry(self):
        from gametime.browser_choices import request
        gate,s,current=self.configure_gate(site=True);runtime=self.app.restrictions
        runtime.state.budgets['choice']=replace(runtime.state.budgets['choice'],members=(target('site','example.com'),target('site','example.org')))
        s['session_choice']['allocation']='activity';casual=s['session_choice']['options'][1]['id'];work=s['session_choice']['options'][0]['id']
        def data(n,host='example.com'):return dict(browser='brave',domain=host,visit=f'{n:032x}')
        for n in (1,2):
            d=data(n);self.assertIsNotNone(request(self.app,d)['choice'])
            accept=dict(d,budget='choice',step=s['id'],choice=casual)
            self.assertTrue(request(self.app,accept,True)['accepted']);self.assertTrue(request(self.app,accept,True)['accepted'])
            self.assertIsNone(request(self.app,d)['choice'])
        d=data(3);pending=request(self.app,d)['choice'];self.assertEqual(pending['options'][1]['remaining'],0)
        self.assertFalse(request(self.app,dict(d,budget='choice',step=s['id'],choice=casual),True)['accepted'])
        self.assertEqual(request(self.app,data(4,'example.org'))['choice']['options'][1]['remaining'],2)
        self.assertTrue(request(self.app,dict(d,budget='choice',step=s['id'],choice=work),True)['accepted'])
        self.assertEqual(gate.ledger.counts('choice',s['id'],'2026-11-11'),{casual:2,work:1})
        runtime.state.plans['choice']['steps'].append(step('cover',0,usage=True))
        self.assertTrue(request(self.app,data(5))['blocked'])

    def test_expired_same_budget_usage_cover_accepts_only_unmetered_site_choice(self):
        from gametime.browser_choices import request
        gate,s,_=self.configure_gate(site=True);st=self.app.restrictions.state
        b=replace(st.budgets['choice'],used=600);plan=st.plans['choice']
        work,casual=s['session_choice']['options'];work['count_time']=False
        plan['steps'].append(step('cover',600,usage=True))
        st.update(b.day,1000,[b],{'choice':plan})
        data=dict(browser='brave',domain='example.com',visit='1'*32)
        status=request(self.app,data)
        self.assertFalse(status['blocked']);self.assertIsNotNone(status['choice'])
        self.assertEqual(status['choice']['options'][1]['locked_until'],-1)
        self.assertFalse(request(self.app,dict(data,budget='choice',step=s['id'],choice=casual['id']),True)['accepted'])
        answer=request(self.app,dict(data,budget='choice',step=s['id'],choice=work['id']),True)
        self.assertTrue(answer['accepted']);self.assertIsNone(answer['choice']);self.assertEqual(answer['unmetered'],['choice'])
        self.assertEqual(gate.ledger.counts('choice',s['id'],b.day),{work['id']:1})
        self.assertEqual(st.budgets['choice'].used,600)
        self.assertIsNone(st.grant('choice','site:example.com'))
        self.assertIsNotNone(request(self.app,dict(data,visit='2'*32))['choice'])
        hard=deepcopy(b);hard=replace(hard,key='hard',limit=0)
        st.update(b.day,1001,[b,hard],{'choice':plan,'hard':new_plan()})
        self.assertTrue(request(self.app,data)['blocked'])

    def test_round_for_studio_does_not_consume_search_console_unless_shared(self):
        from gametime.browser_choices import request
        from gametime.quota import budget_day
        gate,s,_=self.configure_gate(site=True)
        runtime=self.app.restrictions
        wall=datetime(2026,12,16,12).astimezone();runtime.timer_wall=wall
        day=str(budget_day(self.app.settings,'choice',wall))
        spec=s['session_choice'];spec.update(allocation='activity',remember_minutes=2)
        work,casual=spec['options'];casual['limit']=4
        rule=dict(mode='all',conditions=[dict(id='a'*32,kind='rounds',amount=1,members=[])],
                  repeat='choice:'+s['id']+':'+casual['id'])
        self.app.settings=replace(self.app.settings,budget_unlocks={'choice':rule})
        members=tuple(target('site',x) for x in ('studio.youtube.com','search.google.com','third.example'))
        b=replace(runtime.state.budgets['choice'],day=day,members=members)
        runtime.state.update(day,wall.timestamp(),[b],self.app.settings.restriction_plans)
        data=dict(browser='brave',domain='studio.youtube.com',visit='1'*32)
        def pick(option):return request(self.app,dict(data,budget='choice',step=s['id'],choice=option['id']),True)['accepted']
        def current():return request(self.app,data)['choice']['options'][1]
        with self.store.db:self.store.db.execute('INSERT INTO focus_finished VALUES (?)',(wall.timestamp()-60,))
        self.assertTrue(pick(casual));self.assertTrue(pick(casual))
        data.update(domain='search.google.com',visit='2'*32)
        self.assertEqual(current()['remaining'],4)
        self.assertNotIn('pending',current())
        rule['consumption']='shared'
        self.assertIn('pending',current());self.assertFalse(pick(casual))
        self.assertTrue(pick(work))
        data['visit']='3'*32
        spec.update(remember_minutes=0,allocation='shared')
        rule['consumption']='activity'
        self.assertEqual(current()['remaining'],3)
        self.assertNotIn('pending',current());self.assertTrue(pick(casual))
        data.update(domain='sub.studio.youtube.com',visit='4'*32)
        self.assertIn('pending',current());self.assertFalse(pick(casual))
        data.update(domain='third.example',visit='5'*32)
        self.assertNotIn('pending',current())
        with self.store.db:self.store.db.execute('INSERT INTO focus_finished VALUES (?)',(wall.timestamp()+60,))
        data.update(domain='studio.youtube.com',visit='6'*32)
        runtime.state.now+=120
        self.assertTrue(pick(casual))
        data.update(domain='search.google.com',visit='7'*32)
        self.assertNotIn('pending',current())

    def test_each_casual_visit_requires_a_new_round_even_with_recall(self):
        from gametime.browser_choices import request
        from gametime.budget_unlock import locked
        from gametime.quota import budget_day
        gate,s,_=self.configure_gate(site=True)
        runtime=self.app.restrictions
        wall=datetime(2026,12,16,12).astimezone();runtime.timer_wall=wall
        day=str(budget_day(self.app.settings,'choice',wall))
        now=wall.timestamp();s['session_choice']['remember_minutes']=60
        work,casual=s['session_choice']['options'];work['count_time']=False;casual['limit']=None
        rule=dict(mode='all',conditions=[dict(id='a'*32,kind='rounds',amount=1,members=[])],
                  repeat='choice:'+s['id']+':'+casual['id'])
        self.app.settings=replace(self.app.settings,budget_unlocks={'choice':rule})
        self.assertFalse(locked(self.app,'choice',wall))
        b=replace(runtime.state.budgets['choice'],day=day)
        runtime.state.update(day,now,[b],self.app.settings.restriction_plans)
        data=dict(browser='brave',domain='example.com',visit='1'*32)
        def pick(option):return request(self.app,dict(data,budget='choice',step=s['id'],choice=option['id']),True)
        options=request(self.app,data)['choice']['options']
        self.assertNotIn('pending',options[0]);self.assertIn('Pomodoro',options[1]['pending'])
        self.assertFalse(pick(casual)['accepted'])
        with self.store.db:self.store.db.execute('INSERT INTO focus_finished VALUES (?)',(now-1,))
        self.assertTrue(pick(casual)['accepted']);self.assertTrue(pick(casual)['accepted'])
        self.assertIsNone(request(self.app,data)['choice'])
        data['visit']='2'*32
        self.assertFalse(pick(casual)['accepted'])
        self.assertTrue(pick(work)['accepted'])
        with self.store.db:self.store.db.execute('INSERT INTO focus_finished VALUES (?)',(now+10,))
        runtime.state.now=now+4000;data['visit']='3'*32
        self.assertTrue(pick(casual)['accepted'])
        self.assertEqual(gate.ledger.counts('choice',s['id'],day),{work['id']:1,casual['id']:2})

    def overlapping_questions(self,site):
        from gametime.session_choices import defaults
        gate,first,current=self.configure_gate(site=site)
        runtime=self.app.restrictions
        second=deepcopy(first);second['id']='other-step';second['session_choice']=defaults()
        second['session_choice']['options'].reverse()
        second['session_choice']['options'][0]['limit']=1
        before=runtime.state.budgets['choice']
        after=replace(before,key='second',name='Second')
        plans={'choice':dict(new_plan(),steps=[first]),'second':dict(new_plan(),steps=[second])}
        self.app.settings=replace(self.app.settings,restriction_plans=plans)
        runtime.state.update(before.day,1000,[before,after],plans)
        return gate,first,second,current

    def test_one_browser_answer_respects_both_overlapping_limits_and_retry(self):
        from gametime.browser_choices import request
        gate,first,second,_=self.overlapping_questions(True)
        data=dict(browser='brave',domain='example.com',visit='1'*32)
        question=request(self.app,data)['choice']
        opt=next(o for o in question['options'] if o['label']=='Just checking')
        self.assertEqual(opt['remaining'],1)
        answer=dict(data,budget=question['budget'],step=question['step'],choice=opt['id'])
        for _ in range(2):
            result=request(self.app,answer,True)
            self.assertTrue(result['accepted']);self.assertIsNone(result['choice'])
        self.assertEqual(self.store.db.execute('SELECT COUNT(*) FROM session_choices').fetchone()[0],2)
        data['visit']='2'*32
        question=request(self.app,data)['choice']
        self.assertEqual(next(o for o in question['options'] if o['label']=='Just checking')['remaining'],0)
        self.assertFalse(request(self.app,dict(answer,**data),True)['accepted'])
        self.assertEqual(self.store.db.execute('SELECT COUNT(*) FROM session_choices').fetchone()[0],2)
        second['session_choice']['question']='A different reason?'
        work=next(o for o in first['session_choice']['options'] if o['limit'] is None)
        result=request(self.app,dict(data,budget='choice',step=first['id'],choice=work['id']),True)
        self.assertTrue(result['accepted']);self.assertEqual(result['choice']['question'],'A different reason?')

    def test_native_overlapping_questions_close_after_one_answer_and_renew(self):
        gate,first,second,current=self.overlapping_questions(False)
        self.assertTrue(gate.tick(current,''))
        choice=next(o['id'] for o in gate.pending[1]['session_choice']['options'] if o['label']=='Just checking')
        self.assertTrue(gate.choose(choice));self.assertFalse(gate.screen.isVisible())
        self.assertEqual(self.store.db.execute('SELECT COUNT(*) FROM session_choices').fetchone()[0],2)
        self.assertFalse(gate.tick(current,''))
        self.app.settings=replace(self.app.settings,restriction_plans={**self.app.settings.restriction_plans,'unrelated':new_plan()})
        self.assertFalse(gate.tick(current,''))
        rt=self.app.restrictions
        rt.state.budgets={key:replace(b,day='2026-11-12') for key,b in rt.state.budgets.items()}
        self.assertTrue(gate.tick(current,''))

    def test_editing_allowance_preserves_the_accepted_native_visit(self):
        gate,step,current=self.configure_gate()
        self.assertTrue(gate.tick(current,''))
        answer=step['session_choice']['options'][0]['id']
        self.assertTrue(gate.choose(answer))
        edited=deepcopy(step)
        edited['session_choice']['options'][0]['limit']=5
        self.app.restrictions.state.plans['choice']=dict(new_plan(),steps=[edited])
        self.assertFalse(gate.tick(current,''))
        self.assertEqual(self.store.db.execute('SELECT COUNT(*) FROM session_choices').fetchone()[0],1)

    def test_click_uses_only_budgets_that_still_cover_the_foreground_app(self):
        gate,first,second,current=self.overlapping_questions(False)
        self.assertTrue(gate.tick(current,''))
        state=self.app.restrictions.state
        state.budgets['second']=replace(state.budgets['second'],members=(target('app','another.exe'),))
        self.assertTrue(gate.choose(first['session_choice']['options'][0]['id']))
        self.assertEqual(list(self.store.db.execute('SELECT budget FROM session_choices')),[('choice',)])

    def test_visible_browser_question_costs_no_site_or_application_time(self):
        from datetime import timedelta
        from unittest.mock import Mock
        from gametime.focus import app_key
        app=self.app;bridge=Mock();bridge.website.return_value='example.com';bridge.redirect_budget.return_value='';bridge.media.return_value=[]
        path=r'C:\Fixtures\brave.exe';start=datetime.now().astimezone()
        with patch.object(app,'browser_bridge',bridge):
            for second in range(10):
                bridge.choice_covered.return_value=second<6
                sample=Sample(start+timedelta(seconds=second),100+second,path,'1234:1')
                tracked=app.focus_tick(sample)
                self.assertEqual(tracked.path,'' if second<6 else path)
                if second<6:self.assertIsNone(app.wellbeing.current[1])
        for kind,key in [('app',app_key(path)),('site','example.com')]:
            self.assertEqual(sum(v for (_,k,n),v in app.focus.pending.items() if (k,n)==(kind,key)),3)
        self.assertEqual(sum(app.wellbeing.pending.values()),3)

    def test_compatible_browser_uses_website_choice_without_native_window(self):
        from unittest.mock import Mock
        gate,s,current=self.configure_gate(site=True)
        bridge=Mock();bridge.uses_site_choices.return_value=True
        with patch.object(self.app,'browser_bridge',bridge):
            self.assertFalse(gate.tick(current,'example.com'));self.assertIsNone(gate.screen)

    def test_native_repeat_delay_survives_return_and_other_restrictions_win(self):
        gate,s,current=self.configure_gate();s['session_choice']['remember_minutes']=5
        work=s['session_choice']['options'][0]['id'];runtime=self.app.restrictions
        self.assertTrue(gate.tick(current,''));self.assertTrue(gate.choose(work))
        other=replace(current,path='',identity='');gate.tick(other,'')
        runtime.state.now=1100;self.assertFalse(gate.tick(current,''))
        runtime.state.now=1400;self.assertFalse(gate.tick(current,''))
        gate.tick(other,'');self.assertTrue(gate.tick(current,''))
        self.assertEqual(gate.ledger.counts('choice',s['id'],'2026-11-11'),{work:1})
        runtime.state.now=1100;runtime.state.plans['choice']['steps'].append(step('cover',0,usage=True))
        self.assertFalse(gate.choose(work))

    def test_browser_repeat_delay_keeps_other_sites_and_limits_independent(self):
        from gametime.browser_choices import request
        gate,s,current=self.configure_gate(site=True);runtime=self.app.restrictions
        runtime.state.budgets['choice']=replace(runtime.state.budgets['choice'],members=(target('site','example.com'),target('site','example.org')))
        s['session_choice']['options'][0]['count_time']=False
        s['session_choice']['remember_minutes']=5;work=s['session_choice']['options'][0]['id']
        def data(n,host='example.com'):return dict(browser='brave',domain=host,visit=f'{n:032x}')
        self.assertTrue(request(self.app,dict(data(1),budget='choice',step=s['id'],choice=work),True)['accepted'])
        runtime.state.now=1100;self.assertIsNone(request(self.app,data(2))['choice'])
        self.assertIsNotNone(request(self.app,data(3,'example.org'))['choice'])
        bridge=Mock();bridge.choice_visit.return_value=('brave',data(1)['visit'])
        with patch.object(self.app,'browser_bridge',bridge):
            self.assertIn('choice',gate.exemptions(current,'example.com'))
            self.assertNotIn('choice',gate.exemptions(current,'example.org'))
            bridge.choice_visit.return_value=('brave',data(3)['visit'])
            self.assertNotIn('choice',gate.exemptions(current,'example.com'))
        runtime.state.now=1300;self.assertIsNone(request(self.app,data(2))['choice'])
        self.assertIsNotNone(request(self.app,data(4))['choice'])
        self.assertEqual(gate.ledger.counts('choice',s['id'],'2026-11-11'),{work:1})
        runtime.state.plans['choice']['steps'].append(step('cover',0,usage=True))
        self.assertTrue(request(self.app,data(2))['blocked'])

    def test_editor_roundtrip_and_timing_change_in_both_languages(self):
        from PySide6.QtWidgets import QCheckBox
        for language in ('hu','en'):
            self.app.set_language(language)
            self.app.open_budget();editor=self.app.budget_editor
            editor.create_group([target('site','example.com'),target('site','example.org')])
            editor.steps.add_choice.click();card=editor.steps.cards[-1]
            self.assertTrue(card.choices.allocation.isHidden())
            self.assertTrue(card.targets['site'].enabled.isHidden())
            self.assertTrue(card.kind.isHidden());self.assertTrue(card.session_limit.isHidden());self.assertTrue(card.consent.isHidden())
            card.choices.remember_minutes.setValue(15)
            metered=next(w for w in card.choices.rows_box.itemAt(0).widget().findChildren(QCheckBox)
                         if w.text()==self.app.t('Count time toward this budget'))
            self.assertFalse(metered.isChecked());metered.click()
            self.assertTrue(card.value['session_choice']['options'][0].get('count_time',True));metered.click()
            card.choices.option_widgets[1][1].click()
            self.assertFalse(card.choices.allocation.isHidden())
            card.choices.question.setText('Miért?');card.choices.option_widgets[1][0].setText('Csak úgy')
            card.choices.allocation.setCurrentIndex(card.choices.allocation.findData('activity'))
            card.choices.option_widgets[1][2].setValue(7)
            expected=deepcopy(card.value['session_choice']);key=editor.current
            self.app.save_budgets();self.assertFalse(self.app.budget_error.text())
            self.assertEqual(self.store.settings().restriction_plans[key]['steps'][-1]['session_choice'],expected)
            editor.show_editor(key);card=editor.steps.cards[-1]
            self.assertIs(card.value['session_choice']['options'][0]['count_time'],False)
            self.assertEqual(card.choices.allocation.currentData(),'activity')
            self.assertEqual(card.choices.remember_minutes.value(),15)
            card.choices.add.click();self.assertEqual(len(card.value['session_choice']['options']),3)
            card.choices.option_widgets[-1][3].click();self.assertEqual(card.value['session_choice'],expected)
            self.assertEqual(expected['options'][1]['limit'],7)
            card.choices.option_widgets[1][1].click();self.assertIsNone(card.value['session_choice']['options'][1]['limit'])
            card.choices.option_widgets[1][1].click();self.assertEqual(card.value['session_choice'],expected)
            editor.steps.add_step.click();other=editor.steps.cards[-1]
            other.time_mode.setCurrentIndex(other.time_mode.findData('clock'))
            self.assertNotIn('session_choice',other.value)
            self.assertEqual(card.value['session_choice'],expected)
            card.remove.click();self.assertFalse(any(c.value.get('session_choice') for c in editor.steps.cards))

    def configure_gate(self,site=False):
        runtime=self.app.restrictions;gate=runtime.choices;p=new_plan();s=step('notify',2,popup=True)
        s.update(time_mode='sessions',session_choice=defaults());p['steps']=[s]
        members=(target('site','example.com'),) if site else (target('app',str(self.exe)),)
        b=Budget('choice','Example',math.inf,0,members,day='2026-11-11')
        self.app.settings=replace(self.app.settings,restriction_plans={'choice':p})
        runtime.state.update('2026-11-11',1000,[b],{'choice':p})
        for name,value in [('prepare',None),('legacy_block',False)]:
            mock=patch.object(runtime,name,return_value=value);mock.start();self.addCleanup(mock.stop)
        def position(screen,target,same=False):screen.setGeometry(0,0,650,500);screen.show()
        mock=patch.object(runtime,'position_screen',side_effect=position);mock.start();self.addCleanup(mock.stop)
        for name,result in [('permitted',True),('open_target',123),('restore_target',True),('minimize_target',True)]:
            mock=patch('gametime.qt_choice_runtime.native.'+name,return_value=result);mock.start();self.addCleanup(mock.stop)
        mock=patch('gametime.qt_choice_runtime.win32.k.CloseHandle',return_value=True);mock.start();self.addCleanup(mock.stop)
        mock=patch.object(gate,'owned',return_value=False);self.owned=mock.start();self.addCleanup(mock.stop)
        current=Sample(datetime.now().astimezone(),1000,str(self.exe),'1234:1')
        if site:
            mock=patch.object(self.app.wellbeing,'atom',side_effect=lambda sample,host: ('',sample.path,host) if host else None)
            mock.start();self.addCleanup(mock.stop)
        return gate,s,current

    def test_runtime_depletes_only_limited_choice_no_duplicate_or_overlay_visit(self):
        gate,s,current=self.configure_gate();work,casual=[o['id'] for o in s['session_choice']['options']]
        self.app.focus.previous=(current,'');self.app.tracker.previous=current
        self.assertTrue(gate.tick(current,''));self.assertIsNone(self.app.focus.previous);self.assertIsNone(self.app.tracker.previous)
        token=gate.pending[2]['token'];self.owned.return_value=True
        self.assertTrue(gate.tick(current,''));self.assertEqual(gate.pending[2]['token'],token)
        self.assertTrue(gate.choose(casual));self.assertFalse(gate.choose(casual));self.owned.return_value=False
        self.assertFalse(gate.tick(current,''))
        other=replace(current,path='',identity='');gate.tick(other,'')
        self.assertTrue(gate.tick(current,''));self.assertTrue(gate.choose(casual))
        gate.tick(other,'');self.assertTrue(gate.tick(current,''))
        self.assertFalse(gate.screen.choice_buttons[casual].isEnabled());self.assertTrue(gate.screen.choice_buttons[work].isEnabled())
        self.app.set_language('en');gate.present()
        self.assertEqual(gate.screen.windowTitle(),'Opening choice')
        self.assertEqual(gate.screen.leave_button.text(),'Use another application')
        self.assertFalse(gate.choose(casual));self.assertTrue(gate.choose(work))
        self.assertEqual(gate.ledger.counts('choice',s['id'],'2026-11-11'),{casual:2,work:1})

    def test_standalone_question_preserves_minutes_clock_and_session_steps(self):
        for language in ('hu','en'):
            self.app.set_language(language)
            self.app.open_budget(); editor=self.app.budget_editor
            editor.create_group([target('app',str(self.exe)),target('site','example.com')])
            key=editor.current; editor.usage_limit.setChecked(False)
            editor.steps.add_restriction.click()
            cover=editor.steps.cards[0];cover.minutes.setValue(12)
            self.assertEqual(cover.value['offset'],720)
            self.assertFalse(editor.steps.add_choice.isHidden())
            editor.steps.add_choice.click()
            question=editor.steps.cards[-1]; spec=question.value['session_choice']
            self.assertTrue(question.time_mode.isHidden());self.assertTrue(question.session_limit.isHidden())
            self.assertFalse(question.choices.isHidden())
            self.assertEqual([o['limit'] for o in spec['options']],[None,None])
            self.assertEqual([o.get('count_time',True) for o in spec['options']],[False,True])
            question.choices.question.setText('Which purpose?')
            saved=deepcopy(question.value)
            editor.steps.add_step.click(); warning=editor.steps.cards[-1]
            warning.time_mode.setCurrentIndex(warning.time_mode.findData('clock'))
            editor.steps.add_break.click();pause=editor.steps.cards[-1]
            pause.time_mode.setCurrentIndex(pause.time_mode.findData('sessions'));pause.session_limit.setValue(3)
            editor.usage_limit.setChecked(True);editor.minutes.setValue(45)
            self.assertTrue(self.app.save_budgets())
            editor.show_editor(key)
            self.assertEqual([c.value['offset'] for c in editor.steps.cards[::3]],[720,3])
            self.assertEqual(editor.steps.cards[2].value['time_mode'],'clock')
            self.assertEqual(editor.steps.cards[1].value,saved)
            self.assertEqual(editor.minutes.value(),45)
            editor.steps.cards[1].remove.click();editor.cancel_edit();editor.show_editor(key)
            self.assertEqual(editor.steps.cards[1].value,saved)
            editor.steps.cards[-1].remove.click();editor.usage_limit.setChecked(False)
            self.assertTrue(self.app.save_budgets())
            actual=self.store.settings()
            self.assertFalse(actual.budget_usage_limits[key])
            steps=actual.restriction_plans[key]['steps']
            self.assertEqual(steps[1],saved)
            self.assertFalse(any(s.get('time_mode')=='sessions' and not s.get('session_choice') for s in steps))

    def test_native_usage_cap_switches_purpose_and_keeps_other_restrictions(self):
        gate,question,current=self.configure_gate()
        work,casual=question['session_choice']['options'];work['count_time']=False;casual['limit']=None
        runtime=self.app.restrictions; state=runtime.state;b=state.budgets['choice'];plan=state.plans['choice']
        plan['steps'].append(step('cover',60,usage=True))
        state.update(b.day,1000,[b],{'choice':plan})
        self.assertTrue(gate.tick(current,''));self.assertTrue(gate.choose(casual['id']))
        b=replace(b,used=60)
        state.update(b.day,1060,[b],{'choice':plan})
        with patch.object(runtime.audio,'update'),patch.object(runtime,'present') as present:
            self.assertTrue(runtime.tick(current))
            present.assert_not_called()
            self.assertTrue(gate.screen.isVisible())
            self.assertFalse(gate.screen.choice_buttons[casual['id']].isEnabled())
            self.assertFalse(gate.choose(casual['id']))
            self.assertTrue(gate.choose(work['id']))
            self.assertFalse(runtime.tick(current))
            self.assertEqual(gate.exemptions(current,''),('choice',))
            hard=replace(b,key='other',limit=0)
            state.update(b.day,1061,[b,hard],{'choice':plan,'other':new_plan()})
            self.assertTrue(runtime.tick(current))
            present.assert_called_once()
            self.assertFalse(gate.screen.isVisible())

    def test_native_active_metered_session_returns_to_chooser_for_break(self):
        gate,s,current=self.configure_gate()
        work,casual=s['session_choice']['options'];work['count_time']=False
        state=self.app.restrictions.state;b=state.budgets['choice'];plan=state.plans['choice']
        plan['steps'].append(step('break',10,usage=True,break_mode='cover',break_minutes=1))
        state.update(b.day,1000,[b],{'choice':plan})
        self.assertTrue(gate.tick(current,''));self.assertTrue(gate.choose(casual['id']))
        state.update(b.day,1010,[replace(b,used=10)],{'choice':plan})
        self.assertFalse(state.action('choice','app:'+current.path))
        self.assertTrue(gate.tick(current,''))
        self.assertFalse(gate.screen.choice_buttons[casual['id']].isEnabled())
        self.assertFalse(gate.choose(casual['id']))
        self.assertTrue(gate.choose(work['id']))
        self.assertEqual(gate.exemptions(current,''),('choice',))
        state.update(b.day,1071,[replace(b,used=10)],{'choice':plan})
        self.assertFalse(gate.tick(current,''))
        self.assertEqual(gate.exemptions(current,''),('choice',))
        gate.reset();self.assertTrue(gate.tick(current,''))
        self.assertTrue(gate.screen.choice_buttons[casual['id']].isEnabled())

    def test_cancel_no_charge_and_new_restriction_prevents_acceptance(self):
        gate,s,current=self.configure_gate();gate.tick(current,'');gate.leave()
        self.assertEqual(gate.ledger.counts('choice',s['id'],'2026-11-11'),{})
        gate.tick(current,'');self.app.restrictions.state.plans['choice']['steps'].append(step('cover',0,usage=True))
        self.assertFalse(gate.choose(s['session_choice']['options'][0]['id']))
        self.assertEqual(gate.ledger.counts('choice',s['id'],'2026-11-11'),{})

    def test_site_scope_changes_end_visit_and_target_disable_is_respected(self):
        gate,s,current=self.configure_gate(site=True)
        self.assertTrue(gate.tick(current,'example.com'));self.assertTrue(gate.choose(s['session_choice']['options'][0]['id']))
        self.assertFalse(gate.tick(current,''))
        self.assertFalse(gate.tick(current,'example.com'))

        self.assertFalse(gate.tick(current,'elsewhere.test'));self.assertTrue(gate.tick(current,'example.com'))
        gate.reset();s['targets']={'site':{'enabled':False}}
        self.assertFalse(gate.tick(current,'example.com'))

    def test_separate_site_allowances_route_counts_to_the_matching_member(self):
        gate,s,current=self.configure_gate(site=True);runtime=self.app.restrictions
        runtime.state.budgets['choice']=replace(runtime.state.budgets['choice'],members=(target('site','example.com'),target('site','example.org')))
        s['session_choice']['allocation']='activity';casual=s['session_choice']['options'][1]['id']
        for host in ('example.com','example.org','example.com'):
            self.assertTrue(gate.tick(current,host));self.assertTrue(gate.choose(casual))
        self.assertTrue(gate.tick(current,'example.org'))
        self.assertTrue(gate.screen.choice_buttons[casual].isEnabled());self.assertTrue(gate.choose(casual))
        self.assertTrue(gate.tick(current,'example.com'));self.assertFalse(gate.screen.choice_buttons[casual].isEnabled())
        self.assertEqual(gate.ledger.counts('choice',s['id'],'2026-11-11','site:example.com'),{casual:2})
        self.assertEqual(gate.ledger.counts('choice',s['id'],'2026-11-11','site:example.org'),{casual:2})
