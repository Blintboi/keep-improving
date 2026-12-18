from copy import deepcopy
from pathlib import Path
import math
import tempfile
import unittest
from gametime.store import Store
from gametime.session_choices import ChoiceLedger, Visits, defaults, validate, allowance_activity
from gametime.restriction_policy import Budget, RestrictionState, new_plan, step, validate_plans, remap_state
from gametime.timer_view import project


class ChoiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'usage.db';self.store=Store(self.path);self.addCleanup(self.store.close)
        self.ledger=ChoiceLedger(self.store);self.value=defaults()
        self.work,self.casual=[o['id'] for o in self.value['options']]

    def choose(self,visit,choice=None,day='2026-11-11',budget='web',step_id='why'):
        return self.ledger.choose(budget,step_id,day,visit,self.value,choice or self.casual,1000)

    def test_matching_labels_use_separate_receipts_and_roll_back_a_partial_write(self):
        import sqlite3
        from dataclasses import replace
        from gametime.session_choices import OpeningQuestion
        first=OpeningQuestion('a','why','2026-11-11','visit',self.value,'site:example.com')
        second=replace(first,budget='b',value=defaults())
        ambiguous=deepcopy(self.value)
        ambiguous['options'][1]['label']=ambiguous['options'][0]['label']
        a=replace(first,value=ambiguous);b=replace(second,value=ambiguous)
        self.assertEqual(a.matching([a,b]),[a])
        group=first.matching([first,second])
        self.store.db.execute("CREATE TRIGGER fail_second BEFORE INSERT ON session_choices WHEN NEW.budget='b' BEGIN SELECT RAISE(ABORT,'fixture'); END")
        with self.assertRaises(sqlite3.IntegrityError):self.ledger.choose_group(group,self.casual,1000)
        self.assertIsNone(self.ledger.recorded(first));self.assertIsNone(self.ledger.recorded(second))
        self.store.db.execute('DROP TRIGGER fail_second')
        self.assertTrue(self.ledger.choose_group(group,self.casual,1000))
        self.assertEqual(self.ledger.recorded(second),second.value['options'][1]['id'])

    def test_two_allowed_third_disabled_unlimited_independent(self):
        self.assertTrue(self.choose('1'));self.assertTrue(self.choose('2'));self.assertFalse(self.choose('3'))
        for n in range(10):self.assertTrue(self.choose('work'+str(n),self.work))
        options=self.ledger.options('web','why','2026-11-11',self.value)
        self.assertEqual([o['remaining'] for o in options],[None,0])
        self.assertEqual([o['used'] for o in options],[10,2])

    def test_break_blocks_only_metered_answers_even_on_retry_and_grouped_click(self):
        from dataclasses import replace
        from gametime.session_choices import OpeningQuestion
        self.value['options'][0]['count_time']=False
        validate(self.value)
        ordinary=OpeningQuestion('other','why','2026-11-11','visit',defaults(),'site:example.com')
        paused=replace(ordinary,budget='paused',value=self.value,locked_until=1060)
        group=[ordinary,paused]
        self.assertEqual([o.get('locked_until') for o in self.ledger.group_options(group)],[None,1060])
        self.assertFalse(self.ledger.choose_group(group,ordinary.value['options'][1]['id'],1000))
        self.assertIsNone(self.ledger.recorded(ordinary))
        self.assertTrue(self.ledger.choose_group(group,ordinary.value['options'][0]['id'],1000))
        self.assertEqual(self.ledger.recorded(paused),self.work)

    def test_duplicate_click_retries_are_idempotent_and_restart_retains_counts(self):
        self.assertTrue(self.choose('one'));self.assertTrue(self.choose('one'))
        self.assertFalse(self.choose('one',self.work))
        self.store.close();self.store=Store(self.path);self.addCleanup(self.store.close);self.ledger=ChoiceLedger(self.store)
        self.assertTrue(self.choose('two'));self.assertFalse(self.choose('three'))

    def test_renewal_budget_and_step_are_independent(self):
        self.choose('one');self.choose('two')
        self.assertTrue(self.choose('three',day='2026-11-12'))
        self.assertTrue(self.choose('four',budget='other'))
        self.assertTrue(self.choose('five',step_id='other'))

    def test_renaming_preserves_usage_and_budget_remap_preserves_ledger(self):
        self.choose('one');self.choose('two');self.value['options'][1]['label']='Renamed'
        self.assertFalse(self.choose('three'))
        RestrictionState(self.store)
        with self.store.db:remap_state(self.store.db,'web','merged')
        self.ledger=ChoiceLedger(self.store)
        self.assertFalse(self.choose('three',budget='merged'))

    def test_invalid_config_is_rejected_before_consuming(self):
        invalid=[]
        for limit in (0,True,1.5,10001,-1):
            v=deepcopy(self.value);v['options'][1]['limit']=limit;invalid.append(v)
        for field,bad in (('question',''),('question','x'*181),('options',[])):
            v=deepcopy(self.value);v[field]=bad;invalid.append(v)
        v=deepcopy(self.value);v['options'][1]['id']=self.work;invalid.append(v)
        v=deepcopy(self.value);v['options'][0]['label']='';invalid.append(v)
        for v in invalid:
            with self.assertRaises(ValueError):validate(v)
        self.assertFalse(self.choose('unknown','missing'))
        self.assertEqual(self.ledger.counts('web','why','2026-11-11'),{})

    def test_normal_thresholds_do_not_fire_for_choices_other_rules_still_apply(self):
        for kind in ('notify','cover','restrict','break'):
            p=new_plan();s=step(kind,2,popup=True);s.update(time_mode='sessions',session_choice=self.value);p['steps']=[s]
            validate_plans({'web':p})
            state=RestrictionState(self.store);b=Budget('web','Web',math.inf,100,(),sessions=200)
            state.update('2026-11-11',1000,[b],{'web':p})
            self.assertFalse(state.action('web','site:example.com'));self.assertFalse(state.warnings('web','site:example.com'))
            self.assertIsNone(project(b,p,state.rows['web'],1000,'site:example.com'))
            p['steps'].append(step('cover',50,usage=True))
            state.update('2026-11-11',1001,[b],{'web':p})
            self.assertEqual(state.action('web','site:example.com'),'cover')

    def test_time_only_purpose_switch_does_not_override_an_independent_block(self):
        from dataclasses import replace
        from gametime.session_choices import purpose_limit
        state=RestrictionState(self.store)
        question=defaults(by_time=True)
        ask=dict(step('cover',1),time_mode='sessions',session_choice=question)
        b=Budget('web','Web',600,600,(),day='2026-11-11',sessions=999,clock_deadlines={600:99})
        for i,cover in enumerate((step('cover',600,usage=True),step('cover',0))):
            plan=dict(new_plan(legacy=True),steps=[ask,cover])
            state.update(b.day,100+i,[b],{'web':plan})
            self.assertTrue(purpose_limit(state.plans,'web',600,'site'))
            self.assertFalse(purpose_limit(state.plans,'web',0,'site'))
            self.assertFalse(state.action('web','app:test'))
            self.assertEqual('cover',state.action('web','site:test'))
            self.assertTrue(state.usage_choice_cover('web','site:test'))
            self.assertEqual(-1,state.choice_lock('web','app:test',question))
            for independent in (step('cover',0,usage=True),dict(step('cover',0),time_mode='clock',clock_minute=600),
                                dict(step('cover',1),time_mode='sessions'),step('close',600,usage=True)):
                plan['steps'].append(independent)
                self.assertNotEqual('',state.action('web','app:test'))
                self.assertFalse(state.usage_choice_cover('web','site:test'))
                plan['steps'].pop()
            for hard in (replace(b,limit=0),replace(b,locked='Pending')):
                state.update(b.day,100+i,[hard],{'web':plan})
                self.assertEqual('cover',state.action('web','app:test'))
                self.assertFalse(state.usage_choice_cover('web','site:test'))
        ask['targets']={'app':{'enabled':False}}
        self.assertFalse(purpose_limit(state.plans,'web',600,'app'))
        self.assertTrue(purpose_limit(state.plans,'web',600,'site'))

    def test_legacy_wire_format_rejects_combining_a_timed_action_and_a_question_in_one_record(self):
        p=new_plan();s=step('notify',60,popup=True,usage=True);s['session_choice']=self.value;p['steps']=[s]
        with self.assertRaises(ValueError):validate_plans({'web':p})

    def test_foreground_return_gets_new_token_continuous_visit_does_not(self):
        v=Visits();key=('web','why');a=v.observe({key:'one:site:a.test'})[key]
        a['choice']=self.work
        self.assertIs(v.observe({key:'one:site:a.test'})[key],a)
        b=v.observe({key:'one:site:b.test'})[key];self.assertNotEqual(a['token'],b['token'])
        v.observe({});c=v.observe({key:'one:site:a.test'})[key]
        self.assertNotEqual(a['token'],c['token']);self.assertIsNone(c['choice'])

    def test_shared_count_combines_members_separate_count_keeps_each_allowance(self):
        def pick(visit,activity):return self.ledger.choose('web','why','2026-11-11',visit,self.value,self.casual,1000,activity)
        self.assertTrue(pick('a1','site:a.test'));self.assertTrue(pick('b1','site:b.test'))
        self.assertFalse(pick('c1','app:one.exe'))
        self.value['allocation']='activity'
        # Changing allocation keeps all accepted history, rather than resetting it.
        self.assertTrue(pick('a2','site:a.test'));self.assertFalse(pick('a3','site:a.test'))
        self.assertTrue(pick('b2','site:b.test'));self.assertFalse(pick('b3','site:b.test'))
        self.assertTrue(pick('c1','app:one.exe'));self.assertTrue(pick('c2','app:one.exe'))
        self.assertEqual(self.ledger.options('web','why','2026-11-11',self.value,'site:a.test')[1]['remaining'],0)
        self.assertEqual(self.ledger.options('web','why','2026-11-11',self.value,'app:two.exe')[1]['remaining'],2)
        self.ledger=ChoiceLedger(self.store);self.assertFalse(pick('a4','site:a.test'))
        self.value['allocation']='shared';self.assertFalse(pick('d1','app:two.exe'))

    def test_member_identity_groups_subdomains_app_paths_and_game_executables(self):
        members=[{'kind':'site','value':'example.com'},{'kind':'site','value':'special.example.com'}]
        self.assertEqual(allowance_activity(members,('','','www.example.com'),'site'),'site:example.com')
        self.assertEqual(allowance_activity(members,('','','a.example.com'),'site'),'site:example.com')
        self.assertEqual(allowance_activity(members,('','','special.example.com'),'site'),'site:special.example.com')
        self.assertEqual(allowance_activity(members[:1],('','','special.example.com'),'site',boundaries={'special.example.com'}),'site:special.example.com')
        self.assertEqual(allowance_activity([],('',r'C:\New\App.exe',''),'app'),'app:app.exe')
        self.assertEqual(allowance_activity([{'kind':'category','value':'games'}],('g1','main.exe',''),'app'),'game:g1')
        self.value['allocation']='bad'
        with self.assertRaises(ValueError):validate(self.value)

    def test_existing_ledger_migrates_without_losing_shared_receipts(self):
        db=self.store.db
        with db:
            db.execute('DROP TABLE session_choices')
            db.execute('CREATE TABLE session_choices (budget TEXT,step TEXT,day TEXT,visit TEXT,choice TEXT,at REAL,PRIMARY KEY(budget,step,visit))')
            db.execute('INSERT INTO session_choices VALUES (?,?,?,?,?,?)',('web','why','2026-11-11','old',self.casual,1000))
        self.ledger=ChoiceLedger(self.store)
        self.assertEqual(self.ledger.counts('web','why','2026-11-11'),{self.casual:1})
        self.assertTrue(self.choose('new'));self.assertFalse(self.choose('exhausted'))

    def test_repeat_delay_is_scoped_durable_and_does_not_spend_or_extend(self):
        self.value['remember_minutes']=5
        self.ledger.choose('web','why','2026-11-11','first',self.value,self.casual,1000,'site:a.test')
        def recall(at,visit='return',activity='site:a.test',day='2026-11-11'):
            return self.ledger.recalled('web','why',day,visit,self.value,at,activity)
        self.assertEqual(recall(1100),self.casual)
        self.assertIsNone(recall(1100,activity='site:b.test'))
        self.assertIsNone(recall(1100,day='2026-11-12'))
        self.assertIsNone(recall(999,visit='clock-backwards'))
        self.assertEqual(recall(1400),self.casual) # Already accepted visit stays open.
        self.assertIsNone(recall(1300,visit='later')) # Returning did not extend the window.
        self.assertEqual(self.ledger.counts('web','why','2026-11-11'),{self.casual:1})
        self.ledger=ChoiceLedger(self.store)
        self.assertEqual(recall(1200,visit='restarted'),self.casual)
        self.value['remember_minutes']=0;self.assertIsNone(recall(1201,visit='restarted'))
        for amount in (-1,True,1.5,1441):
            self.value['remember_minutes']=amount
            with self.assertRaises(ValueError):validate(self.value)
        self.value.pop('remember_minutes');validate(self.value) # Existing profiles keep asking.
