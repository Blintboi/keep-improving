from copy import deepcopy
from dataclasses import replace
from datetime import datetime,date
from pathlib import Path
import tempfile
import unittest
from gametime.store import Store
from gametime.statistics_sync import StatisticsData
from gametime import device_sharing as sharing,device_scopes as scopes

CODE='ab'*16
class SharedDeviceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.stores=[]
        for i in range(3):
            s=Store(Path(self.tmp.name)/f'{i}.db');self.addCleanup(s.close)
            s.save_settings(replace(s.settings(),statistics_sync_enabled=True,statistics_sync_group=CODE));self.stores.append(s)
        self.a,self.b,self.c=self.stores;self.data=[StatisticsData(s) for s in self.stores]
    def share(self,mode='all',group=None):
        s=self.a.settings();scope=dict(mode=mode,connection=scopes.connection(CODE),accounting='shared')
        if group:scope['group']=group
        self.a.save_settings(replace(s,budget_devices={'shared-games':scope},game_budget_enabled=True,limit_seconds=3600,warning_seconds=3000))
    def transfer(self,source,target):
        snapshot=self.data[source].snapshot(CODE,'Test')
        self.data[target].ingest(snapshot,CODE);sharing.observe(self.stores[target],self.stores[target].settings());sharing.apply(self.stores[target]);return snapshot

    def test_multiple_reminder_times_round_trip_with_legacy_readable_records(self):
        settings=self.a.settings()
        rule=dict(id='a'*32,title='Evening',text='Pause',icon='preset:bell',minute=1370,
                  additional_minutes=[1380],enabled=True,devices={'mode':'all','connection':scopes.connection(CODE)})
        from gametime.notification_drafts import apply
        self.a.save_settings(apply(settings,{'scheduled:'+rule['id']:rule}))
        snapshot=self.transfer(0,1)
        for field in ('scoped_rules','scoped_rules_v2'):
            rules=[r['value'] for r in snapshot[field]['records'].values() if r['kind']=='notification']
            self.assertEqual(sorted(r['minute'] for r in rules),[1370,1380])
            self.assertTrue(all('additional_minutes' not in r for r in rules))
        remote=self.b.settings()
        self.b.save_settings(replace(remote,scheduled_notifications=[dict(r,title='Later') if r['minute']==1380 else r for r in remote.scheduled_notifications]))
        self.transfer(1,0)
        self.assertEqual({r['minute']:r['title'] for r in self.a.settings().scheduled_notifications},{1370:'Evening',1380:'Later'})

    def test_sync_keeps_existing_local_budget_order_and_saved_answer_target(self):
        from gametime.restriction_policy import new_plan,step
        from gametime.session_choices import defaults
        scope=dict(mode='all',connection=scopes.connection(CODE),accounting='shared')
        item=dict(id='stats',name='Stats',enabled=True,members=[dict(kind='site',value='studio.youtube.com')],
                  enforce=False,seconds=3600,overlay=False)
        local=dict(item,id='local',name='Facebook stats',members=[dict(kind='site',value='example.com')])
        self.a.save_settings(replace(self.a.settings(),budget_devices={'stats':scope},wellbeing_rules=[item,local]))
        self.transfer(0,1)
        s=self.b.settings();key=s.wellbeing_rules[0]['id']
        question=step('cover',2);question.update(time_mode='sessions',session_choice=defaults())
        option=question['session_choice']['options'][1]
        rule=dict(mode='all',conditions=[dict(id='b'*32,kind='rounds',amount=1,members=[])],
                  repeat='choice:'+question['id']+':'+option['id'])
        self.b.save_settings(replace(s,restriction_plans={key:dict(new_plan(),steps=[question])},budget_unlocks={key:rule}))
        self.transfer(1,0)
        after=self.a.settings()
        self.assertEqual([r['id'] for r in after.wellbeing_rules],['stats','local'])
        self.assertEqual(after.budget_unlocks['stats'],rule)
        self.assertNotIn('local',after.budget_unlocks)

    def test_origin_usage_never_republished_and_no_duplicate_projection(self):
        self.a.add_usage({(date.today().isoformat(),'game'):600});self.share()
        snap=self.transfer(0,1);self.assertEqual(len(self.b.settings().wellbeing_rules),1)
        self.transfer(0,1);self.assertEqual(len(self.b.settings().wellbeing_rules),1)
        key=self.b.settings().wellbeing_rules[0]['id']
        self.assertEqual(sharing.remote_seconds(self.b,self.b.settings(),key,datetime.now()),600)
        returned=self.transfer(1,0);self.assertEqual(returned['scoped_rules']['usage'],[])
        self.assertEqual(sharing.remote_seconds(self.a,self.a.settings(),'shared-games',datetime.now()),0)
        self.assertEqual(snap['scoped_rules']['usage'][0][3],600)
    def test_group_phone_membership_and_unselected_device(self):
        id='d'*32;conn=scopes.connection(CODE);a,b,c=[s.settings().scope_device for s in self.stores]
        self.a.save_settings(replace(self.a.settings(),device_groups={id:dict(name='Home',devices=[a,b],connection=conn)}));self.share('group',id)
        self.transfer(0,1);self.transfer(0,2)
        self.assertEqual(self.b.settings().device_groups[id]['devices'],[a,b])
        self.assertTrue(scopes.applies(self.b.settings().budget_devices[next(iter(self.b.settings().budget_devices))],self.b.settings()))
        self.assertFalse(scopes.applies(self.c.settings().budget_devices[next(iter(self.c.settings().budget_devices))],self.c.settings()))
        self.assertIsNotNone(sharing.state(self.b,conn)[id]['value'])

    def test_group_members_share_edits_and_usage_without_outside_credit(self):
        from gametime.restriction_policy import new_plan,step
        group='d'*32;conn=scopes.connection(CODE)
        a,b,c=[s.settings().scope_device for s in self.stores]
        self.a.save_settings(replace(self.a.settings(),device_groups={group:dict(name='Group',devices=[a,b],connection=conn)}))
        self.share('group',group)
        day=date.today().isoformat()
        self.a.add_usage({(day,'game'):600})
        self.transfer(0,1);self.transfer(0,2)
        from gametime.wellbeing import Wellbeing
        from types import SimpleNamespace
        for client,seconds in ((self.b,180),(self.c,900)):
            Wellbeing(client,SimpleNamespace(settings=client.settings()),None)
            with client.db:client.db.execute("INSERT INTO wellbeing_usage VALUES (?,?,?,?,?)",
                                             (day,'game','game.exe','',seconds))
        self.transfer(2,0)
        s=self.b.settings();rule=s.wellbeing_rules[0];key=rule['id']
        pause=dict(step('break',900,popup=True),time_mode='usage',break_mode='cover',break_minutes=7)
        plan=dict(new_plan(legacy=True),steps=[pause])
        self.b.save_settings(replace(s,wellbeing_rules=[dict(rule,seconds=2100)],
            budget_active_days={key:[0,1,2,3,4,5,6]},restriction_plans={key:plan}))
        self.transfer(1,0);self.transfer(0,1)
        self.assertEqual(self.a.settings().limit_seconds,2100)
        self.assertEqual(self.b.settings().wellbeing_rules[0]['seconds'],2100)
        self.assertEqual(self.a.settings().restriction_plans['shared-games'],self.b.settings().restriction_plans[key])
        self.assertEqual(sharing.remote_seconds(self.a,self.a.settings(),'shared-games',datetime.now()),180)
        self.assertEqual(sharing.remote_seconds(self.b,self.b.settings(),key,datetime.now()),600)
        outside=self.c.settings()
        self.assertFalse(scopes.applies(outside.budget_devices[outside.wellbeing_rules[0]['id']],outside))

    def test_phone_app_receipt_spends_the_corresponding_website_allowance(self):
        from gametime import shared_choices
        from gametime.quota import budget_day
        from gametime.session_choices import ChoiceLedger, defaults
        from gametime.restriction_policy import new_plan, step

        key='social'; scope=dict(mode='all',connection=scopes.connection(CODE),accounting='shared')
        members=[dict(kind='site',value=host) for host in ('facebook.com','business.facebook.com','instagram.com')]
        members+= [dict(kind='android',value=pkg) for pkg in ('com.facebook.katana','com.instagram.android','com.facebook.appmanager')]
        rule=dict(id=key,name='Social',members=members,seconds=3600,enabled=True,enforce=False,overlay=False)
        value=defaults();value['allocation']='activity';choice=value['options'][1]['id'];value['options'][1]['limit']=4
        why=dict(step('notify',2,popup=True,identity='why'),time_mode='sessions',session_choice=value)
        self.a.save_settings(replace(self.a.settings(),wellbeing_rules=[rule],budget_devices={key:scope},
                                     restriction_plans={key:dict(new_plan(),steps=[why])},budget_reset_overrides={key:60}))
        self.transfer(0,1)
        alias=self.a.db.execute("SELECT id FROM device_rule_alias WHERE native=?",(key,)).fetchone()[0]
        day=str(budget_day(self.a.settings(),key));ledger=ChoiceLedger(self.a)
        phone=self.data[1].snapshot(CODE,'Phone')
        def row(subject,n):return [alias,'why',day,60,choice,shared_choices.subject_key(subject),n]
        phone['opening_counts']=[row('app:com.facebook.katana',1),row('app:com.instagram.android',2),
                                 row('app:com.facebook.appmanager',4)]
        self.assertTrue(self.data[0].ingest(phone,CODE))
        def remaining(site):return ledger.options(key,'why',day,value,'site:'+site)[1]['remaining']
        self.assertEqual(3,remaining('facebook.com'))
        self.assertEqual(2,remaining('instagram.com'))
        self.assertEqual(4,remaining('business.facebook.com'))
        self.assertTrue(ledger.choose(key,'why',day,'pc',value,choice,0,'site:facebook.com'))
        phone['opening_counts'].append(row('site:facebook.com',2));phone['revision']+=1
        self.assertTrue(self.data[0].ingest(phone,CODE))
        self.assertFalse(self.data[0].ingest(phone,CODE))
        self.assertEqual(0,remaining('facebook.com'))
        self.assertFalse(ledger.choose(key,'why',day,'next',value,choice,1,'site:facebook.com'))
        self.assertIsNone(ledger.options(key,'why',day,value,'site:facebook.com')[0]['remaining'])
        rule=dict(rule,members=[m for m in members if m['value']!='com.facebook.katana'])
        self.a.save_settings(replace(self.a.settings(),wellbeing_rules=[rule]))
        self.assertEqual(1,remaining('facebook.com'))

    def test_opening_choices_share_the_selected_site_and_exclude_outside_devices(self):
        from gametime import shared_choices
        from gametime.quota import budget_day
        from gametime.session_choices import ChoiceLedger, defaults
        from gametime.restriction_policy import new_plan, step
        from gametime.statistics_cloud import seal, unseal
        group='d'*32;conn=scopes.connection(CODE)
        a,b,c=[s.settings().scope_device for s in self.stores]
        self.a.save_settings(replace(self.a.settings(),device_groups={group:dict(name='Group',devices=[a,b],connection=conn)}))
        self.share('group',group)
        key='shared-games'
        value=defaults();value['allocation']='activity';value['options'][1]['limit']=4
        choice=value['options'][1]['id'];why=step('notify',2,popup=True,identity='why')
        why.update(time_mode='sessions',session_choice=value)
        self.a.save_settings(replace(self.a.settings(),restriction_plans={key:dict(new_plan(),steps=[why])}))
        self.transfer(0,1);self.transfer(0,2)
        peer=next(iter(self.b.settings().restriction_plans))
        outside=next(iter(self.c.settings().restriction_plans))
        first,second,third=[ChoiceLedger(s) for s in self.stores]
        day=str(budget_day(self.a.settings(),key));site='site:search.google.com';other='site:example.test'
        def select(ledger,k,v,subject=site):return ledger.choose(k,'why',day,v,value,choice,0,subject)
        def remaining(ledger,k,subject=site,d=day):return ledger.options(k,'why',d,value,subject)[1]['remaining']
        self.assertEqual(4,remaining(second,peer))
        self.assertTrue(select(first,key,'pc'))
        self.assertTrue(select(first,key,'pc'))
        self.assertTrue(select(third,outside,'outside'))
        self.assertEqual([],self.transfer(2,0)['opening_counts'])
        outbound=self.data[0].snapshot(CODE,'Desktop')
        self.assertEqual(1,len(outbound['opening_counts']))
        self.assertEqual(shared_choices.subject_key(site),outbound['opening_counts'][0][5])
        self.assertNotIn(site,str(outbound['opening_counts']))
        entry=dict(device=outbound['device'],revision=str(outbound['revision']),payload=seal(outbound,CODE))
        self.assertTrue(self.data[1].ingest(unseal(entry,CODE),CODE))
        self.assertFalse(self.data[1].ingest(outbound,CODE))
        with self.assertRaises(ValueError):
            self.data[1].ingest(dict(outbound,revision=outbound['revision']+1,opening_counts=outbound['opening_counts']*2),CODE)
        self.assertEqual(3,remaining(second,peer))
        self.assertEqual(4,remaining(second,peer,other))
        self.assertEqual(4,remaining(second,peer,d='2027-01-01'))
        self.assertTrue(select(second,peer,'phone'))
        returned=self.transfer(1,0)
        self.assertEqual(1,returned['opening_counts'][0][-1])
        self.assertEqual(2,remaining(first,key))
        self.assertTrue(select(first,key,'pc2'));self.assertTrue(select(first,key,'pc3'))
        self.assertFalse(select(first,key,'pc4'))
        fresh=self.transfer(0,1)
        self.assertEqual(0,remaining(second,peer))
        self.assertFalse(select(second,peer,'too-many'))
        # Even a valid report from an excluded device cannot charge the group.
        extra=self.data[2].snapshot(CODE,'Outsider')
        extra['opening_counts']=fresh['opening_counts']
        extra['revision']+=1
        self.assertTrue(self.data[0].ingest(extra,CODE))
        self.assertEqual(0,remaining(first,key))
        self.assertEqual(4,first.options(key,'why',day,value,site)[1]['used'])
        # Older clients omit the optional field; a new authoritative empty set clears it.
        legacy=dict(returned,revision=returned['revision']+1);legacy.pop('opening_counts')
        self.assertTrue(self.data[0].ingest(legacy,CODE))
        self.assertEqual(0,remaining(first,key))
        self.assertTrue(self.data[0].ingest(dict(legacy,revision=legacy['revision']+1,opening_counts=[]),CODE))
        self.assertEqual(1,remaining(first,key))

    def test_choice_time_survives_old_phone_edits_and_can_be_enabled_again(self):
        from gametime.restriction_policy import new_plan,step
        from gametime.session_choices import defaults
        self.share();value=defaults();value['options'][0].update(count_time=False,allow_focus=True)
        why=step('notify',2,popup=True);why.update(time_mode='sessions',session_choice=value)
        self.a.save_settings(replace(self.a.settings(),restriction_plans={'shared-games':dict(new_plan(),steps=[why])}))
        snapshot=self.transfer(0,1)
        shared=next(iter(snapshot['choice_time']))
        portable=snapshot['scoped_rules_v2']['records'][shared]
        self.assertNotIn('count_time',portable['value']['plan']['steps'][0]['session_choice']['options'][0])
        self.assertNotIn('allow_focus',portable['value']['plan']['steps'][0]['session_choice']['options'][0])
        self.assertEqual(snapshot['choice_focus'][shared][why['id']],[value['options'][0]['id']])
        def work(store):
            plan=next(iter(store.settings().restriction_plans.values()))
            return plan['steps'][0]['session_choice']['options'][0]
        self.assertIs(work(self.b)['count_time'],False)
        self.assertTrue(work(self.b)['allow_focus'])
        legacy=self.data[1].snapshot(CODE,'Phone');legacy.pop('choice_time');legacy.pop('choice_focus')
        row=legacy['scoped_rules_v2']['records'][shared];row['clock']+=100;row['value']['seconds']=3700
        self.data[0].ingest(legacy,CODE);sharing.apply(self.a)
        self.assertEqual(self.a.settings().limit_seconds,3700);self.assertIs(work(self.a)['count_time'],False)
        self.assertTrue(work(self.a)['allow_focus'])
        settings=self.a.settings();option=settings.restriction_plans['shared-games']['steps'][0]['session_choice']['options'][0]
        option.pop('count_time');option.pop('allow_focus')
        self.a.save_settings(settings);self.transfer(0,1)
        self.assertTrue(work(self.b).get('count_time',True))
        self.assertNotIn('allow_focus',work(self.b))
    def test_null_or_legacy_update_keeps_plan_while_accepting_new_limit(self):
        from gametime.restriction_policy import new_plan,step
        self.share()
        plan=dict(new_plan(legacy=True),steps=[dict(step('break',1800,popup=True),time_mode='usage',
                                                  break_mode='redirect',break_minutes=30,redirect_url='https://example.com/')])
        self.a.save_settings(replace(self.a.settings(),restriction_plans={'shared-games':plan}))
        snap=self.transfer(0,1)
        shared=next(iter(snap['scoped_rules_v2']['records']))
        for number,with_null in enumerate((True,False),1):
            incoming=deepcopy(snap['scoped_rules_v2'])
            r=incoming['records'][shared];r['clock']+=number*100;r['device']=self.b.settings().scope_device
            r['value']['seconds']=3600+number*100
            if with_null:r['value']['plan']=None
            else:r['value'].pop('plan')
            sharing.merge(self.a,CODE,r['device'],incoming)
            sharing.apply(self.a)
            self.assertEqual(self.a.settings().limit_seconds,3600+number*100)
            kept=self.a.settings().restriction_plans['shared-games']
            self.assertEqual(kept['steps'][0]['break_minutes'],30)
            self.assertEqual(kept['steps'][0]['offset'],1800)
            self.assertEqual(sharing.state(self.a,scopes.connection(CODE))[shared]['value']['plan'],kept)

    def test_legacy_record_without_local_steps_does_not_get_a_new_revision(self):
        self.share()
        connection=scopes.connection(CODE)
        records=sharing.state(self.a,connection)
        revision=deepcopy(records)
        key=next(iter(records))
        revision[key]['value'].pop('plan',None)
        with self.a.db:sharing.write(self.a,connection,revision)
        sharing.observe(self.a,self.a.settings())
        self.assertEqual(sharing.state(self.a,connection),revision)

    def test_explicit_reset_of_plan_keeps_budget_and_syncs(self):
        from gametime.restriction_policy import new_plan,step
        self.share()
        self.a.save_settings(replace(self.a.settings(),restriction_plans={'shared-games':dict(new_plan(),steps=[step('cover',60,popup=True)])}))
        self.transfer(0,1)
        self.a.save_settings(replace(self.a.settings(),restriction_plans={}))
        sent=self.transfer(0,1)
        self.assertEqual(self.b.settings().restriction_plans,{})
        self.assertEqual(self.b.settings().wellbeing_rules[0]['seconds'],3600)
        record=next(iter(sent['scoped_rules_v2']['records'].values()))
        self.assertEqual(record['value']['plan'],dict(new_plan(legacy=True),legacy_enforce=True))
        self.transfer(1,0)
        self.assertEqual(self.a.settings().restriction_plans,{})

    def test_shared_switch_round_trip_keeps_schedule_and_saved_warning(self):
        self.share()
        self.a.save_settings(replace(self.a.settings(),budget_active_days={'shared-games':[1,4]},
            budget_switches={'shared-games':False},warning_seconds=self.a.settings().limit_seconds-1))
        self.transfer(0,1)
        s=self.b.settings();rule=s.wellbeing_rules[0];self.assertFalse(rule['enabled'])
        self.assertEqual(s.budget_active_days[rule['id']],[1,4])
        self.b.save_settings(replace(s,wellbeing_rules=[dict(rule,enabled=True)]));self.transfer(1,0)
        s=self.a.settings();self.assertTrue(s.game_budget_enabled);self.assertNotIn('shared-games',s.budget_switches)
        self.assertEqual(s.budget_active_days['shared-games'],[1,4]);self.assertEqual(s.warning_seconds,s.limit_seconds-1)

    def test_edit_and_delete_converge(self):
        self.share();self.transfer(0,1);s=self.b.settings();rules=deepcopy(s.wellbeing_rules);rules[0]['seconds']=1200
        self.b.save_settings(replace(s,wellbeing_rules=rules));self.transfer(1,0)
        self.assertEqual(self.a.settings().limit_seconds,1200)
        self.b.save_settings(replace(self.b.settings(),wellbeing_rules=[]));self.transfer(1,0)
        self.assertFalse(self.a.settings().game_budget_enabled)
    def test_shared_session_counts_are_origin_owned_and_replace_on_reimport(self):
        from gametime.activity_sessions import record
        now=datetime.now().astimezone();start=now.timestamp()-2
        with self.a.db:record(self.a.db,'game','game',start,start+1,str(date.today()))
        self.share();snap=self.transfer(0,1);self.transfer(0,1)
        key=self.b.settings().wellbeing_rules[0]['id']
        self.assertEqual(sharing.remote_sessions(self.b,self.b.settings(),key,now),1)
        self.assertEqual(self.transfer(1,0)['scoped_rules']['session_usage'],[])
        self.assertEqual(sharing.remote_sessions(self.a,self.a.settings(),'shared-games',now),0)
        bad=deepcopy(snap['scoped_rules']);bad['session_usage'][0][3]=1.5
        with self.assertRaises(ValueError):sharing.validate(bad)

    def test_wrong_connection_and_malformed_usage(self):
        self.share();snapshot=self.data[0].snapshot(CODE,'A');bad=deepcopy(snapshot['scoped_rules']);bad['usage']=[['a'*32,str(date.today()),0,float('nan')]]
        with self.assertRaises(ValueError):sharing.validate(bad)
        s=self.a.settings();self.assertFalse(scopes.applies(s.budget_devices['shared-games'],replace(s,statistics_sync_group='cd'*16)))

if __name__=='__main__':unittest.main()
