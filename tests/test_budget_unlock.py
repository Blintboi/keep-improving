from dataclasses import replace
from datetime import datetime, timedelta
from types import SimpleNamespace
import unittest
import test_device_sharing as shared
import test_budget_drafts as drafts
from gametime import budget_unlock as u
from gametime.activity_sessions import record
from gametime.focus import Focus
from gametime.restriction_policy import Budget, RestrictionState
from gametime.wellbeing import target

def rule(mode='all'):
    return dict(mode=mode,conditions=[
        dict(id='a'*32,kind='rounds',amount=1,members=[]),
        dict(id='b'*32,kind='time',amount=2,members=[target('app','brave.exe'),target('site','study.example')])])


class Prerequisites(unittest.TestCase):
    setUp=shared.SharedDeviceTests.setUp
    share=shared.SharedDeviceTests.share
    transfer=shared.SharedDeviceTests.transfer

    def test_partial_round_group_overlap_and_non_midnight_reset(self):
        key='study'
        s=replace(self.a.settings(),budget_reset_overrides={key:240},budget_unlocks={key:rule()})
        wall=datetime(2026,12,16,3,59,59).astimezone()
        f=Focus(self.a)
        app=SimpleNamespace(store=self.a,settings=s,focus=f,tracker=None)
        start=(wall-timedelta(hours=5)).timestamp()
        record(self.a.db,'app',r'c:\brave.exe',start,start+75,'2026-12-15')
        record(self.a.db,'site','study.example',start,start+75,'2026-12-15')
        f.running=True;f.last_awake=0;f.remaining=60
        f.advance(59,wall-timedelta(seconds=1))
        self.assertEqual(list(u.progress(app,key,rule(),wall).values()),[0,75])
        self.assertTrue(u.locked(app,key,wall))
        f.advance(60,wall)
        self.assertTrue(u.locked(app,key,wall))
        self.assertTrue(u.fulfilled(rule('any'),u.progress(app,key,rule(),wall)))
        f.sessions.pending.append(('site','study.example',start+100,start+145,'2026-12-15'))
        self.assertFalse(u.locked(app,key,wall))
        f.flush()
        self.assertFalse(u.locked(app,key,wall))
        self.assertEqual(list(u.progress(app,key,rule(),wall+timedelta(seconds=1)).values()),[0,0])

    def test_without_cap_and_preserving_regular_restriction(self):
        runtime=RestrictionState(self.a)
        b=Budget('key','Games',float('inf'),0,(),locked='Pomodoro')
        for locked,limit,expected in [('Pomodoro',float('inf'),'cover'),('',float('inf'),''),('',0,'cover')]:
            runtime.update('2026-12-16',1000,[replace(b,locked=locked,limit=limit)],{})
            for subject in ['app:game.exe','site:app.example']:
                self.assertEqual(runtime.action('key',subject),expected)
                self.assertFalse(runtime.allowance(['key'],subject))
        runtime.update('2026-12-16',1000,[],{})
        self.assertFalse(runtime.action('key','app:game.exe'))

    def test_progress_snapshot_origin_only_legacy_shape_and_removal(self):
        self.share()
        key='shared-games'
        now=datetime.now().astimezone()
        self.a.save_settings(replace(self.a.settings(),budget_unlocks={key:rule('any')}))
        with self.a.db:self.a.db.execute('INSERT INTO focus_finished VALUES (?)',(now.timestamp(),))
        snap=self.transfer(0,1)
        for field in ('scoped_rules','scoped_rules_v2'):
            self.assertTrue(all('unlock' not in r['value'] for r in snap[field]['records'].values() if r['value']))
        self.assertEqual(len(snap['unlock_progress']),1)
        self.assertTrue(self.b.settings().budget_unlocks)
        native=next(iter(self.b.settings().budget_unlocks))
        app=SimpleNamespace(store=self.b,settings=self.b.settings(),focus=None,tracker=None)
        self.assertFalse(u.locked(app,native,now))
        self.assertNotIn('unlock_progress',self.transfer(1,0))
        self.b.save_settings(replace(self.b.settings(),budget_unlocks={}))
        self.transfer(1,0)
        self.assertEqual(self.a.settings().budget_unlocks,{})

    def test_repeated_progress_clips_crossing_sessions_and_drops_old_rounds(self):
        from gametime.unlock_cycle import reset
        key='study';gate=dict(rule(),repeat='break')
        s=replace(self.a.settings(),budget_reset_overrides={key:240},budget_unlocks={key:gate})
        app=SimpleNamespace(store=self.a,settings=s,focus=None,tracker=None)
        wall=datetime(2026,12,16,3,59,59).astimezone()
        start=wall.timestamp()-140
        with self.a.db:
            self.a.db.execute('INSERT INTO focus_finished VALUES (?)',(start-10,))
            self.a.db.execute('INSERT INTO focus_completions VALUES (?,?)',('2026-12-15',9))
            record(self.a.db,'site','study.example',start-120,start+90,'2026-12-15')
            reset(self.a.db,s,key,'2026-12-15','break',int(start*1000))
        self.assertEqual(list(u.progress(app,key,gate,wall).values()),[0,90])
        self.assertTrue(u.locked(app,key,wall))
        with self.a.db:
            self.a.db.execute('INSERT INTO focus_finished VALUES (?)',(start+10,))
            record(self.a.db,'site','study.example',start+90,start+125,'2026-12-15')
        self.assertFalse(u.locked(app,key,wall))
        self.assertEqual(list(u.progress(app,key,gate,wall+timedelta(seconds=1)).values()),[0,0])

    def test_repeat_sidecar_round_trip_rejects_stale_progress(self):
        from gametime.unlock_cycle import reset
        from gametime.quota import budget_day
        from gametime.unlock_sync import restore
        self.share();key='shared-games'
        now=datetime.now().astimezone()
        gate=dict(rule('any'),repeat='break')
        self.a.save_settings(replace(self.a.settings(),budget_unlocks={key:gate}))
        with self.a.db:self.a.db.execute('INSERT INTO focus_finished VALUES (?)',(now.timestamp()-1,))
        snap=self.transfer(0,1)
        self.assertNotIn('repeat',next(iter(snap['budget_unlocks'].values())))
        self.assertEqual(list(snap['unlock_repeats'].values()),['break'])
        native=next(iter(self.b.settings().budget_unlocks))
        app=SimpleNamespace(store=self.b,settings=self.b.settings(),focus=None,tracker=None)
        self.assertFalse(u.locked(app,native,now))
        with self.b.db:reset(self.b.db,app.settings,native,str(budget_day(app.settings,native,now)),'break',int(now.timestamp()*1000))
        self.assertTrue(u.locked(app,native,now))
        back=self.transfer(1,0)
        self.assertEqual(len(back['unlock_cycles']),1)
        self.assertTrue(u.locked(SimpleNamespace(store=self.a,settings=self.a.settings(),focus=None,tracker=None),key,now))
        with self.a.db:self.a.db.execute('INSERT INTO focus_finished VALUES (?)',(now.timestamp()+1,))
        self.transfer(0,1)
        self.assertFalse(u.locked(app,native,now))
        with self.assertRaises(ValueError):restore(back['scoped_rules_v2'],dict(back,unlock_cycles=back['unlock_cycles']*2))

    def test_per_member_cycles_share_receipts_and_progress_without_echo(self):
        from gametime.restriction_policy import new_plan,step
        from gametime.session_choices import defaults,ChoiceLedger
        from gametime.unlock_sync import restore
        from gametime.quota import budget_day
        from gametime.shared_choices import subject_key
        from gametime import device_scopes
        key='stats'
        sites=['site:studio.youtube.com','site:search.google.com','site:other.example']
        group=dict(id=key,name='Stats',enabled=True,members=[target('site',x[5:]) for x in sites],
                   enforce=False,seconds=3600,overlay=False)
        q=step('cover',2);spec=defaults();q.update(time_mode='sessions',session_choice=spec)
        option=spec['options'][1];option['limit']=None
        gate=dict(rule('any'),repeat='choice:'+q['id']+':'+option['id'],consumption='activity')
        scope=dict(mode='all',connection=device_scopes.connection(shared.CODE),accounting='shared')
        s=replace(self.a.settings(),budget_devices={key:scope},wellbeing_rules=[group],
            restriction_plans={key:dict(new_plan(),steps=[q])},budget_unlocks={key:gate})
        self.a.save_settings(s)
        wall=datetime.now().astimezone()
        day=str(budget_day(s,key,wall))
        at=datetime.fromisoformat(day).replace(hour=12).astimezone().timestamp()
        ledger=ChoiceLedger(self.a)
        with self.a.db:
            self.a.db.execute('INSERT INTO focus_finished VALUES (?)',(at,))
            record(self.a.db,'site','study.example',at,at+90,day)
        self.assertTrue(ledger.choose(key,q['id'],day,'one',spec,option['id'],at+30,sites[0]))
        snap=self.transfer(0,1)
        self.assertNotIn('consumption',next(iter(snap['budget_unlocks'].values())))
        self.assertEqual(list(snap['unlock_consumption'].values()),['activity'])
        self.assertEqual(set(snap['unlock_members'][0][3]),{subject_key(sites[0])})
        def amounts(store):
            settings=store.settings();native=next(iter(settings.budget_unlocks))
            self.assertEqual(settings.budget_unlocks[native],gate)
            app=SimpleNamespace(store=store,settings=settings,focus=None,tracker=None)
            return [list(u.progress(app,native,gate,wall,activity=site).values()) for site in sites]
        self.assertEqual(amounts(self.b),[[0,60],[1,90],[1,90]])
        other=next(iter(self.b.settings().budget_unlocks))
        self.assertTrue(ChoiceLedger(self.b).choose(other,q['id'],day,'two',spec,option['id'],at+60,sites[1]))
        back=self.transfer(1,0)
        self.assertEqual(set(back['unlock_members'][0][3]),{subject_key(sites[1])})
        self.assertEqual(amounts(self.a),[[0,60],[0,30],[1,90]])
        self.transfer(0,1)
        self.assertEqual(amounts(self.b),[[0,60],[0,30],[1,90]])
        with self.assertRaises(ValueError):restore(snap['scoped_rules_v2'],dict(snap,unlock_members=snap['unlock_members']*2))
        with self.assertRaises(ValueError):restore(snap['scoped_rules_v2'],dict(snap,unlock_consumption={next(iter(snap['unlock_consumption'])):'bad'}))

    def test_invalid_rules(self):
        for bad in [rule('invalid'),dict(mode='all',conditions=[])]:
            with self.assertRaises(ValueError):u.validate_rule(bad)
        for field,value in [('amount',0),('amount',False),('amount',1441),('members',[]),('id','a'*32)]:
            bad=rule();bad['conditions'][1][field]=value
            with self.assertRaises(ValueError):u.validate_rule(bad)


class UnlockEditorTests(unittest.TestCase):
    setUpClass=classmethod(drafts.BudgetDraftTests.setUpClass.__func__)
    setUp=drafts.BudgetDraftTests.setUp
    tearDown=drafts.BudgetDraftTests.tearDown
    pump=drafts.BudgetDraftTests.pump
    restart=drafts.BudgetDraftTests.restart

    def test_edit_by_name_keeps_selected_answer_visible_when_scrolled_and_after_restart(self):
        from PySide6.QtCore import QPoint
        from PySide6.QtWidgets import QPushButton,QLabel
        app=self.app;app.resize(1000,700)
        app.open_budget(member=target('site','first.example'))
        e=app.budget_editor;e.name.setText('Statok');e.steps.add_choice.click()
        e.unlock.new(1);e.unlock.select_repeat(3);sel=e.unlock.repeat.currentData()
        e.unlock.scope.setCurrentIndex(1);e.unlock.select_scope(1)
        answer=e.steps.cards[0].value['session_choice']['options'][1]['label']
        app.open_budget(member=target('site','second.example'));e.name.setText('Facebook statok')
        self.assertTrue(app.save_budgets())
        for restart in (False,True):
            if restart:self.restart()
            app=self.app;app.resize(1000,700);app.open_budget();e=app.budget_editor
            for name in ('Facebook statok','Statok'):
                row=next(e.rows_layout.itemAt(i).widget() for i in range(len(e.row_keys))
                         if any(w.text()==name for w in e.rows_layout.itemAt(i).widget().findChildren(QLabel)))
                next(b for b in row.findChildren(QPushButton) if b.text()==app.t('Edit')).click()
                self.pump(.1)
                self.assertEqual(e.name.text(),name)
                if name=='Statok':self.assertEqual(e.unlock.scope.currentData(),'activity')
                self.assertTrue(e.heading_name.text().endswith(name))
                self.assertEqual(e.unlock_link.isVisible(),name=='Statok')
                if name=='Statok':
                    self.assertIn(answer,e.unlock_link.text())
                    self.assertEqual(e.unlock.repeat.currentData(),sel)
                    app.budget_scroll.verticalScrollBar().setValue(app.budget_scroll.verticalScrollBar().maximum())
                    e.unlock_link.click();self.pump(.1)
                    self.assertTrue(e.heading_name.isVisible())
                    y=e.unlock.repeat.mapTo(app.budget_scroll.viewport(),QPoint()).y()
                    self.assertTrue(0<=y<app.budget_scroll.viewport().height())
                    self.assertEqual(app.budget_scroll.horizontalScrollBar().maximum(),0)
                app.budget_back.click()
                self.assertFalse(e.unlock_link.isVisible())
                self.assertFalse(e.heading_name.text())

    def test_statistics_returns_to_matching_group_without_creating_a_new_budget(self):
        from unittest.mock import patch
        from PySide6.QtWidgets import QPushButton
        studio=target('site','studio.youtube.com');other=target('site','other.example')
        self.app.open_budget(member=target('site','youtube.com'))
        self.app.open_budget(members=[studio,other])
        e=self.app.budget_editor;key=e.current;e.name.setText('Statok')
        e.steps.add_choice.click();e.unlock.new(1);e.unlock.select_repeat(3)
        choice=e.unlock.repeat.currentData()
        self.assertTrue(self.app.save_budgets())
        page=self.app.statistics
        with patch.object(page,'selected_budget_members',return_value=[studio]):
            page.set_selected_budget()
            self.assertEqual(e.current,key)
            self.assertEqual(e.unlock.repeat.currentData(),choice)
            self.assertEqual(len(e.rules),2)
            self.app.open_budget(members=[studio,target('site','third.example')])
            e.name.setText('Other group')
            self.assertTrue(self.app.save_budgets())
            page.set_selected_budget()
            window=self.app._dialogs[-1]
            window.reject()
            self.assertEqual(len(e.rules),3)
            page.set_selected_budget()
            window=self.app._dialogs[-1]
            options=[b for b in window.findChildren(QPushButton) if b.property('budgetKey')]
            self.assertEqual(len(options),2)
            next(b for b in options if b.property('budgetKey')==key).click()
            self.assertEqual(e.current,key)
            self.assertEqual(e.unlock.repeat.currentData(),choice)
            self.assertEqual(len(e.rules),3)

    def test_repeat_fields_follow_answers_save_restart_and_cancel(self):
        self.app.open_budget(member=target('site','locked.example'))
        e=self.app.budget_editor;key=e.current
        e.unlock.new(1);e.steps.add_choice.click()
        self.assertEqual(e.unlock.repeat.count(),4)
        step=e.steps.cards[0].value
        value='choice:'+step['id']+':'+step['session_choice']['options'][1]['id']
        e.unlock.select_repeat(e.unlock.repeat.findData(value))
        self.assertTrue(self.app.save_budgets())
        self.restart();self.app.open_budget();e=self.app.budget_editor;e.show_editor(key)
        self.assertEqual(e.unlock.repeat.currentData(),value)
        e.steps.cards[0].remove.click()
        self.assertEqual(e.unlock.repeat.currentData(),'')
        e.cancel_edit();e.show_editor(key)
        self.assertEqual(e.unlock.repeat.currentData(),value)
        e.steps.add_break.click();e.unlock.select_repeat(1)
        self.assertTrue(self.app.save_budgets())
        self.assertEqual(self.store.settings().budget_unlocks[key]['repeat'],'break')

    def test_break_requires_both_new_work_and_elapsed_duration(self):
        from gametime.restriction_policy import step,new_plan
        from gametime.quota import budget_day
        runtime=self.app.restrictions
        gate=dict(rule('any'),repeat='break')
        self.app.settings=replace(self.app.settings,budget_unlocks={'key':gate})
        wall=datetime(2026,12,16,12).astimezone()
        runtime.timer_wall=wall
        day=str(budget_day(self.app.settings,'key',wall))
        now=wall.timestamp()
        plan=dict(new_plan(),steps=[dict(step('break',60,usage=True,break_mode='cover',break_minutes=2),allow_early_break=True)])
        def tick(elapsed,used):
            b=Budget('key','Example',600,used,(),day=day,locked=u.locked(self.app,'key',wall))
            runtime.state.update(day,now+elapsed,[b],{'key':plan})
            return runtime.state.action('key','site:example.com')
        def work(at):
            with self.store.db:self.store.db.execute('INSERT INTO focus_finished VALUES (?)',(now+at,))
        self.assertTrue(tick(0,0))
        work(1);self.assertFalse(tick(2,0))
        self.assertTrue(tick(62,60));self.assertTrue(u.locked(self.app,'key',wall))
        work(70);self.assertTrue(tick(80,60));self.assertFalse(u.locked(self.app,'key',wall))
        self.assertFalse(tick(183,60))
        self.assertTrue(tick(244,120));self.assertTrue(tick(365,120))
        work(370);self.assertFalse(tick(371,120))
        self.assertTrue(runtime.state.start_early_break('key',plan['steps'][0]['id']))
        self.assertTrue(u.locked(self.app,'key',wall))

    def test_draft_restart_save_reopen_and_cancel(self):
        self.app.open_budget(member=target('site','locked.example'))
        e=self.app.budget_editor;key=e.current
        e.unlock.new(1);e.unlock.append('time',[target('site','study.example')]);e.unlock.change_mode(1)
        self.app.budget_back.click()
        self.assertFalse(self.store.settings().budget_unlocks)
        self.restart()
        self.app.open_budget();e=self.app.budget_editor;e.show_editor(key)
        self.assertEqual(e.unlock.mode.currentData(),'any')
        self.app.save_budgets();self.assertFalse(self.app.budget_error.text())
        saved=self.store.settings().budget_unlocks[key]
        self.assertEqual(len(saved['conditions']),2)
        self.app.open_budget();e.show_editor(key)
        e.unlock.new(1);e.cancel_edit()
        self.assertEqual(self.store.settings().budget_unlocks[key],saved)
        self.app.restrictions.prepare(datetime.now().astimezone())
        policy=self.app.restrictions.browser_policy({'active':False})
        entry=next(r for r in policy['restrictions'] if r['key']==key)
        self.assertIn('Pomodoro',entry['name']);self.assertEqual(entry['minutes'],0)
