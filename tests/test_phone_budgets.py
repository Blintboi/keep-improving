from copy import deepcopy
from dataclasses import replace
from datetime import date
import json
import unittest
import test_device_sharing as fixtures
from gametime import device_sharing as sharing,device_scopes as scopes
from gametime.wellbeing import target,applies
from gametime.restriction_policy import new_plan,step,target_steps
from gametime.android_activities import items,validate


CODE=fixtures.CODE

class PhoneBudgetTests(unittest.TestCase):
    setUp=fixtures.SharedDeviceTests.setUp
    share=fixtures.SharedDeviceTests.share
    transfer=fixtures.SharedDeviceTests.transfer
    def test_android_members_plans_and_edits_round_trip_without_echo(self):
        s=self.a.settings();key='mobile';plan=new_plan();plan['steps']=[step('notify',60,usage=True,popup=True),step('break',120,break_mode='cover')]
        members=[target('android','com.example.video'),target('site','example.com')]
        rule=dict(id=key,name='Common',members=members,seconds=3600,enabled=True,enforce=False,overlay=False)
        self.a.save_settings(replace(s,wellbeing_rules=[rule],restriction_plans={key:plan},budget_devices={key:dict(mode='all',connection=scopes.connection(CODE),accounting='shared')}))
        snap=self.transfer(0,1);local=self.b.settings();rule=local.wellbeing_rules[0];remote=rule['id']
        self.assertEqual(rule['members'],members);self.assertEqual(local.restriction_plans[remote],plan)
        self.assertFalse(applies([members[0]],('',r'C:\example.exe','')))
        plans=deepcopy(local.restriction_plans);plans[remote]['steps'][0]['offset']=90
        rules=deepcopy(local.wellbeing_rules);rules[0]['members']=[members[1]]
        self.b.save_settings(replace(local,restriction_plans=plans,wellbeing_rules=rules));self.transfer(1,0)
        self.assertEqual(self.a.settings().restriction_plans[key]['steps'][0]['offset'],90)
        self.assertEqual(self.a.settings().wellbeing_rules[0]['members'],[members[1]])
        self.assertEqual(snap['scoped_rules']['usage'],[])
        self.assertTrue(all('plan' not in r['value'] for r in snap['scoped_rules']['records'].values() if r['value'] is not None and r['kind']=='budget'))
        self.assertTrue(any(r['value'].get('plan') for r in snap['scoped_rules_v2']['records'].values() if r['value'] is not None and r['kind']=='budget'))

    def test_old_shared_register_is_upgraded_with_existing_plan(self):
        self.share();s=self.a.settings();plan=new_plan();plan['steps']=[step('break',600)]
        self.a.save_settings(replace(s,restriction_plans={'shared-games':plan}))
        conn=scopes.connection(CODE);records=sharing.state(self.a,conn)
        for r in records.values():r['value'].pop('plan',None)
        with self.a.db:sharing.write(self.a,conn,records)
        sharing.observe(self.a,self.a.settings())
        self.assertEqual(next(iter(sharing.state(self.a,conn).values()))['value']['plan'],plan)

    def test_phone_inventory_is_scoped_and_includes_unused_apps_and_games(self):
        snap=self.data[1].snapshot(CODE,'Phone');snap['android_apps']=[['com.example.unused','Unused',False,False]]
        day=str(date.today());snap['activity_started']=day;snap['activity']=[[day,'app','android:com.example.video','Video',30]]
        snap['rows']=[[day,'android:com.example.game','Game','Android',60]]
        self.data[0].ingest(snap,CODE)
        self.assertEqual({m['value'] for m,_ in items(self.a,self.a.settings())},{'com.example.unused','com.example.video','com.example.game'})
        self.assertEqual(items(self.a,replace(self.a.settings(),statistics_sync_group='cc'*16)),[])
        with self.assertRaises(ValueError):validate([['not-an-android-app','Invalid',False,False]])

    def test_android_target_has_no_native_windows_action(self):
        plan=new_plan();item=step('restrict',60,usage=True)
        item['targets']={'app':{'enabled':False},'site':{'enabled':False},'android':{'mode':'cover'}};plan['steps']=[item]
        from gametime.restriction_policy import validate_plans
        validate_plans({'phone':plan});self.assertEqual(target_steps(plan,'app:test.exe'),[])


if __name__=='__main__':unittest.main()
