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

    def test_choice_time_survives_old_phone_edits_and_can_be_enabled_again(self):
        from gametime.restriction_policy import new_plan,step
        from gametime.session_choices import defaults
        self.share();value=defaults();value['options'][0]['count_time']=False
        why=step('notify',2,popup=True);why.update(time_mode='sessions',session_choice=value)
        self.a.save_settings(replace(self.a.settings(),restriction_plans={'shared-games':dict(new_plan(),steps=[why])}))
        snapshot=self.transfer(0,1)
        shared=next(iter(snapshot['choice_time']))
        portable=snapshot['scoped_rules_v2']['records'][shared]
        self.assertNotIn('count_time',portable['value']['plan']['steps'][0]['session_choice']['options'][0])
        def work(store):
            plan=next(iter(store.settings().restriction_plans.values()))
            return plan['steps'][0]['session_choice']['options'][0]
        self.assertIs(work(self.b)['count_time'],False)
        legacy=self.data[1].snapshot(CODE,'Phone');legacy.pop('choice_time')
        row=legacy['scoped_rules_v2']['records'][shared];row['clock']+=100;row['value']['seconds']=3700
        self.data[0].ingest(legacy,CODE);sharing.apply(self.a)
        self.assertEqual(self.a.settings().limit_seconds,3700);self.assertIs(work(self.a)['count_time'],False)
        settings=self.a.settings();settings.restriction_plans['shared-games']['steps'][0]['session_choice']['options'][0].pop('count_time')
        self.a.save_settings(settings);self.transfer(0,1)
        self.assertTrue(work(self.b).get('count_time',True))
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
