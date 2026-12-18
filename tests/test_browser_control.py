"""Browser controls use isolated profiles and never launch real applications."""
from dataclasses import replace
from copy import deepcopy
import base64,json,threading,uuid
from unittest.mock import patch
import unittest
import test_qt_ui as fixture
from gametime.browser_control import BrowserControl
from gametime.notification_rules import builtin
from gametime.focus import FocusSettings


class BrowserControlTests(unittest.TestCase):
    setUpClass=classmethod(fixture.QtInterfaceTests.setUpClass.__func__)
    tearDown=fixture.QtInterfaceTests.tearDown; pump=fixture.QtInterfaceTests.pump
    def setUp(self):
        fixture.QtInterfaceTests.setUp(self); self.control=BrowserControl(self.app)
    def request(self,action,data=None,revision=None,identity=None):
        return self.control.dispatch(dict(action=action,data=data or {},revision=revision or self.control.revision(),id=identity or uuid.uuid4().hex))
    def ok(self,action,data=None):
        result=self.request(action,data); self.assertTrue(result['ok'],result); return result['result']
    def budget(self):
        return dict(key='web-fixture',kind='group',name='Web fixture',members=[dict(kind='site',value='https://youtube.com/watch?v=fixture')],
                    seconds=1800,enabled=True,overlay=True,days=[0,2,4],usage=True,plan=None,appearance={})
    def test_state_redacts_credentials_and_read_does_not_start_focus(self):
        with self.store.db: self.store.db.execute("INSERT OR REPLACE INTO settings VALUES ('browser_pairing','fixture-secret')")
        with patch.object(self.app.focus,'start') as start:
            value=self.ok('state'); start.assert_not_called()
        raw=json.dumps(value); self.assertNotIn('fixture-secret',raw); self.assertNotIn('access_token',raw)
        self.assertEqual(len(value['games']),3); self.assertEqual(len(value['notifications']),4)
        self.assertTrue(value['icons']); self.assertTrue(value['triggers'])

    def test_budget_member_picker_includes_linked_phone_apps_only_for_budget_selection(self):
        mobile=dict(kind='android',value='org.example.reader')
        with patch('gametime.notification_applications.choices',return_value=[(str(self.exe),'PC reader')]),patch('gametime.android_activities.items',return_value=[(mobile,'Phone reader')]):
            desktop=self.ok('applications');both=self.ok('applications',dict(budget_members=True))
            self.assertEqual(desktop,[dict(path=str(self.exe),name='PC reader')])
            self.assertEqual(both,desktop+[dict(member=mobile,name='Phone reader')])

    def test_edited_group_keeps_position_and_displays_the_saved_answer_condition(self):
        from gametime.restriction_policy import step,new_plan
        from gametime.session_choices import defaults
        first=dict(self.budget(),name='Statok',usage=False)
        second=dict(first,key='other',name='Facebook statok',members=[dict(kind='site',value='example.com')])
        self.ok('budget.save',first);self.ok('budget.save',second)
        plan=new_plan();s=step('cover',2);s.update(time_mode='sessions',session_choice=defaults(self.app.t))
        option=s['session_choice']['options'][1];plan['steps']=[s]
        unlock=dict(mode='all',conditions=[dict(id='a'*32,kind='rounds',amount=1,members=[])],
                    repeat='choice:'+s['id']+':'+option['id'])
        self.ok('budget.save',dict(first,plan=plan,unlock=unlock))
        rows=[b for b in self.ok('state')['budgets'] if b['key'] in ('web-fixture','other')]
        self.assertEqual([b['name'] for b in rows],['Statok','Facebook statok'])
        self.assertEqual(rows[0]['unlock'],unlock)
        from PySide6.QtWidgets import QLabel
        e=self.app.budget_editor
        card=e.rows_layout.itemAt(e.row_keys.index('web-fixture')).widget()
        for text in (rows[0]['unlock_summary'],' '.join(label.text() for label in card.findChildren(QLabel))):
            self.assertIn(option['label'],text);self.assertIn('1 Pomodoro',text)
        self.assertNotIn('unlock_summary',rows[1])
        self.assertNotIn('unlock',rows[1])

    def test_quick_switch_preserves_members_schedule_and_other_budgets(self):
        self.ok('budget.save',self.budget())
        before=self.store.settings()
        for enabled in (False,True):
            self.ok('budget.toggle',dict(key='web-fixture',enabled=enabled))
            entry=next(b for b in self.ok('state')['budgets'] if b['key']=='web-fixture')
            self.assertIs(entry['enabled'],enabled)
            saved=self.store.settings()
            self.assertEqual(saved.wellbeing_rules,[dict(r,enabled=enabled) for r in before.wellbeing_rules])
            self.assertEqual(saved.budget_active_days,before.budget_active_days)
            self.assertEqual(saved.restriction_plans,before.restriction_plans)
            self.assertEqual(saved.game_budget_enabled,before.game_budget_enabled)
        self.assertFalse(self.request('budget.toggle',dict(key='missing',enabled=False))['ok'])
    def test_library_summary_uses_game_quota_not_bedtime_and_keeps_usage(self):
        self.app.settings=replace(self.app.settings,limit_seconds=3600,bedtime_enabled=True,bedtime_minute=0)
        gid=self.games[0].id
        with patch.object(self.app.tracker,'totals',return_value={gid:900}),patch.object(self.app.tracker,'quota_totals',return_value={gid:900}):
            result=self.ok('state')['library']
            self.assertEqual(result['remaining'],2700);self.assertEqual(result['total'],900)
            self.app.settings=replace(self.app.settings,game_budget_enabled=False)
            self.assertIsNone(self.ok('state')['library']['remaining'])

    def test_live_timers_use_current_wall_time_and_keep_all_translated_events(self):
        from datetime import datetime,timedelta
        from gametime.tracker import Sample
        from gametime.timer_view import TimerView
        now=datetime.now().astimezone()
        self.app.restrictions.current=Sample(now-timedelta(minutes=2),100,r'C:\Fixture\browser.exe','fixture')
        events=[TimerView('sleep','Sleep mode','clock_limit',300,wall_clock=True),
                TimerView('web','Web','break_active',10,wall_clock=True),
                TimerView('focus','Focus','focus',60,wall_clock=True)]
        for language,label in (('hu','Szünetből hátra'),('en','Break remaining')):
            self.app.settings=replace(self.app.settings,language=language)
            with patch.object(self.app,'timer_views',return_value=events) as views:
                live=self.ok('live')
            self.assertGreaterEqual(views.call_args.kwargs['wall'],now)
            self.assertEqual(len(live['timers']),3)
            self.assertEqual(live['timers'][1]['label'],label)
            self.assertTrue(live['timers'][1]['wall_clock'])
            self.assertIsNone(live['timers'][1]['total'])

    def test_artwork_is_catalog_scoped_bounded_and_does_not_load_during_state_reads(self):
        from PySide6.QtGui import QPixmap,QImage
        from PySide6.QtCore import QByteArray
        gid=self.games[0].id;pixmap=QPixmap(400,600);pixmap.fill()
        with patch.object(self.app.art,'artwork',return_value=(pixmap,None)) as artwork:
            self.ok('state');artwork.assert_not_called()
            first=self.ok('artwork',{'ids':[gid]})[gid]
            self.assertTrue(first['cover']);self.assertTrue(first['image'].startswith('data:image/png;base64,'))
            image=QImage.fromData(QByteArray(base64.b64decode(first['image'].split(',')[1])))
            self.assertLessEqual(max(image.width(),image.height()),192)
            self.assertEqual(first,self.ok('artwork',{'ids':[gid,gid]})[gid]);self.assertEqual(len(self.control.library.images),1)
            for ids in ([gid]*25,['C:/private/image.png'],[{}],'invalid'):
                self.assertFalse(self.request('artwork',{'ids':ids})['ok'])

    def test_retired_game_does_not_reject_other_visible_artwork(self):
        from PySide6.QtGui import QPixmap
        old=replace(self.games[0],id='retired:alpha',installed=False)
        self.store.upsert([old])
        # Current discovery may have fresher metadata than the database.
        current=replace(self.games[0],metadata='current discovery')
        self.app.catalog.games[current.id]=current
        state=self.ok('state')
        self.assertEqual(next(g for g in state['games'] if g['id']==current.id)['metadata'],current.metadata)
        self.assertFalse(next(g for g in state['games'] if g['id']==old.id)['installed'])
        icon=QPixmap(48,48);icon.fill()
        with patch.object(self.app.art,'artwork',return_value=(None,icon)):
            images=self.ok('artwork',{'ids':[old.id,current.id]})
        self.assertEqual(set(images),{old.id,current.id})
        self.assertTrue(all(row['image'] and not row['cover'] for row in images.values()))

    def test_two_computer_statistics_match_desktop_in_every_category(self):
        from datetime import datetime,timedelta
        from gametime.statistics_sync import FORMAT
        now=datetime.now().astimezone();day=now.date().isoformat();group='ab'*16;remote='12'*16
        self.app.settings=self.app.catalog.settings=replace(self.app.settings,statistics_sync_group=group,statistics_device_name='Desktop')
        self.store.add_usage({(day,self.games[0].id):120})
        self.app.focus._credit('app',r'C:\Brave\brave.exe','brave.exe',now,now+timedelta(seconds=60),60)
        self.app.focus._credit('site','example.com','example.com',now,now+timedelta(seconds=40),40)
        snapshot=dict(format=FORMAT,group=group,device=remote,name='Remote',revision=1,started=day,
                      rows=[[day,'remote-game',self.games[0].name,'Steam',240]],activity_started=day,
                      activity=[[day,'app','brave.exe','brave.exe',90],[day,'site','example.com','example.com',70]])
        db=self.app.statistics_data;db.ingest(snapshot,group);db.set_device_alias(group,remote,'Laptop')
        self.app.switch_page(1);native=self.app.statistics
        for category in ('all','games','apps','websites'):
            native.category.setCurrentIndex(native.category.findData(category));native.refresh()
            data=self.ok('statistics',dict(start=day,end=day,category=category))
            self.assertEqual(data['total'],native.report.total)
            self.assertEqual({tuple(row) for row in data['rows']},{tuple(row) for row in native.computer_history})
            self.assertEqual(data['computer_names'],{key:str(value) for key,value in native.computer_names.items()})
            self.assertEqual(data['computer_colors'],native.chart.device_colors)
            self.assertEqual(data['colors'],{key:value[1] for key,value in native.chart.series.items()})
            for scope in ('local',remote):
                scoped=self.ok('statistics',dict(start=day,end=day,category=category,scope=scope))
                self.assertEqual(scoped['total'],sum(row[4] for row in data['rows'] if row[5]==scope))
        self.assertEqual(self.ok('statistics',dict(start=day,end=day,category='sites'))['total'],110)
        before=self.ok('statistics',dict(start=day,end=day))['total']
        snapshot['revision']=2;snapshot['rows'][0][4]+=60;db.ingest(snapshot,group)
        self.assertEqual(self.ok('statistics',dict(start=day,end=day))['total'],before+60)

    def test_budget_roundtrip_normalizes_domains_and_keeps_native_forms_current(self):
        self.ok('budget.save',self.budget())
        self.assertEqual(self.app.settings.wellbeing_rules[0]['members'],[dict(kind='site',value='youtube.com')])
        self.assertEqual(self.app.settings.budget_active_days['web-fixture'],[0,2,4]); self.assertFalse(self.app.settings_have_draft())
        self.ok('settings.save',{'budget_reset_minute':60})
        self.assertFalse(self.app.settings_have_draft()); self.assertEqual(self.app.global_day_start.time().hour(),1)
        self.ok('budget.delete',{'key':'web-fixture'}); self.assertFalse(self.app.settings.wellbeing_rules)
    def test_validation_is_atomic_and_private_settings_cannot_be_patched(self):
        before=deepcopy(self.app.settings)
        for data in ({'statistics_sync_group':'a'*32},{'budget_reset_minute':1440},{'language':'invalid'}):
            self.assertFalse(self.request('settings.save',data)['ok']); self.assertEqual(self.app.settings,before)
        item=self.budget();item['seconds']=-1
        self.assertFalse(self.request('budget.save',item)['ok']);self.assertEqual(self.app.settings,before)
    def test_stale_save_is_rejected_and_retry_does_not_repeat_action(self):
        stale=self.control.revision();self.ok('focus.save',{'work':31})
        result=self.request('focus.save',{'work':32},stale);self.assertTrue(result['conflict']);self.assertEqual(self.app.focus.settings.work,31)
        identity=uuid.uuid4().hex;revision=self.control.revision()
        with patch.object(self.app.focus,'start') as start:
            first=self.request('focus.start',revision=revision,identity=identity)
            self.assertEqual(first,self.request('focus.start',revision=revision,identity=identity));start.assert_called_once()
            self.assertFalse(self.request('focus.stop',revision=revision,identity=identity)['ok'])
    def test_zero_focus_and_pause_stop_share_desktop_timer(self):
        self.ok('focus.save',{'work':17,'short_break':0,'long_break':0,'rounds':0})
        self.ok('focus.start');self.assertTrue(self.app.focus.running);self.assertEqual(self.app.focus.remaining,1020)
        self.ok('focus.pause');self.assertFalse(self.app.focus.running)
        self.ok('focus.start');self.ok('focus.stop');self.assertFalse(self.app.focus.restricting)
    def test_builtin_notification_delete_recreate_and_custom_actions(self):
        item=builtin(self.app.settings,'warning');item.update(trigger='startup',timeout=0,icon='preset:focus',action=dict(kind='pomodoro',work=17,short_break=0,long_break=0,rounds=0))
        self.ok('notification.save',dict(key='builtin:warning',value=item))
        self.assertEqual(self.app.settings.notification_overrides['warning']['action']['work'],17)
        self.ok('notification.delete',dict(key='builtin:warning'))
        self.assertIsNone(builtin(self.app.settings,'warning'))
        self.ok('notification.save',dict(key='builtin:warning',value=item));self.assertIsNotNone(builtin(self.app.settings,'warning'))
    def test_native_unapplied_draft_survives_and_blocks_overwriting(self):
        self.app.games_path.setText(str(self.base/'Different'))
        self.assertFalse(self.request('settings.save',dict(budget_reset_minute=120))['ok'])
        self.assertEqual(self.app.games_path.text(),str(self.base/'Different'));self.assertEqual(self.app.settings.budget_reset_minute,0)
    def test_game_visibility_and_exclusion_survive_other_settings(self):
        gid=self.games[0].id
        self.ok('activity.change',dict(kind='game',key=gid,hidden=True,enabled=False))
        self.ok('settings.save',dict(language='en'))
        self.assertIn(gid,self.app.hidden_ids);self.assertFalse(self.app.catalog.enabled(self.games[0]))
        with patch.object(self.app,'play_game') as launch:
            self.ok('state');launch.assert_not_called();self.ok('game.launch',dict(id=gid));launch.assert_called_once_with(gid)
    def test_queued_http_work_runs_on_gui_thread(self):
        result=[]
        worker=threading.Thread(target=lambda:result.append(self.control.request({'action':'state'})))
        worker.start()
        while worker.is_alive(): self.pump(.02)
        worker.join();self.assertTrue(result[0]['ok']);self.assertEqual(self.control.pending,0)
    def test_full_path_application_exclusions_are_visible_and_reversible(self):
        path=r'C:\Fixture\editor.exe'
        self.ok('activity.add',dict(kind='app',value=path))
        self.ok('activity.change',dict(kind='app',key='editor.exe',enabled=False))
        activity=next(a for a in self.ok('state')['activities'] if a['member']['value']=='editor.exe')
        self.assertTrue(activity['excluded'])
        self.ok('activity.change',dict(kind='app',key='editor.exe',enabled=True))
        activity=next(a for a in self.ok('state')['activities'] if a['member']['value']=='editor.exe')
        self.assertFalse(activity['excluded'])
    def test_statistics_are_read_only_and_invalid_periods_are_rejected(self):
        result=self.ok('statistics');self.assertEqual(result['total'],0)
        self.assertFalse(self.request('statistics',dict(start='2020-01-01',end='2026-11-02'))['ok'])
        with patch.object(self.app.tracker,'flush') as flush:
            self.ok('statistics');flush.assert_not_called()

    def test_icon_upload_is_local_bounded_and_rejects_non_images(self):
        from pathlib import Path
        value=self.ok('icon.upload',dict(image=base64.b64encode(Path('gametime/browser_extension/icons/16.png').read_bytes()).decode()))
        path=Path(value['path']);self.assertEqual(path.parent,self.base/'notification-icons');self.assertTrue(path.is_file())
        for image in ('invalid',base64.b64encode(b'<html>not an image</html>').decode(),'a'*450001):
            self.assertFalse(self.request('icon.upload',dict(image=image))['ok'])
    def test_activity_add_manual_game_assignment_and_removal_are_explicit(self):
        self.ok('activity.add',dict(kind='site',value='https://chess.com/play'))
        self.assertTrue(any(a['member']['value']=='chess.com' for a in self.ok('state')['activities']))
        gid=self.ok('game.add',dict(path=str(self.exe),name='Manual fixture'))
        self.assertEqual(self.app.catalog.rules[str(self.exe).lower()],gid)
        from gametime.removal import RemovalPlan
        with patch('gametime.removal.plan_removal',return_value=RemovalPlan('Fixture','Fixture','uri','https://example.com')),patch('gametime.removal.execute') as execute:
            plan=self.ok('game.removal',dict(id=gid));execute.assert_not_called()
            self.assertFalse(self.request('game.removal',dict(id=gid,confirm='wrong'))['ok']);execute.assert_not_called()
            self.ok('game.removal',dict(id=gid,confirm=plan['confirm']));execute.assert_called_once()
    def test_notification_action_never_launches_during_read_or_preview_and_preserves_running_focus(self):
        rule=builtin(self.app.settings,'warning');rule.update(action=dict(kind='app',path=str(self.exe)))
        with patch('gametime.qt_notification_options.launch_application') as launch:
            self.ok('notification.preview',dict(value=rule));launch.assert_not_called()
            self.ok('notification.action',dict(action=rule['action']));launch.assert_called_once_with(str(self.exe))
        self.ok('focus.start');remaining=self.app.focus.remaining
        self.assertFalse(self.request('notification.action',dict(action=dict(kind='pomodoro',work=17,short_break=0,long_break=0,rounds=0)))['ok'])
        self.assertEqual(self.app.focus.remaining,remaining)
    def test_account_status_redacts_sessions_and_revoke_requires_explicit_confirmation(self):
        self.app.account_session={'name':'Fixture','access_token':'not-for-browser','refresh_token':'not-for-browser'}
        self.assertNotIn('not-for-browser',json.dumps(self.ok('sync.state')))
        with patch.object(self.app,'request_account',return_value=True) as request:
            self.assertFalse(self.request('sync.command',dict(action='revoke'))['ok']);request.assert_not_called()
            self.ok('sync.command',dict(action='revoke',confirmed=True));request.assert_called_once()
    def test_http_authentication_origin_host_and_oversized_body_guards(self):
        from gametime.browser_activity import BrowserBridge
        import urllib.request,urllib.error
        bridge=BrowserBridge(self.store,port=0,control=self.control.request)
        def call(headers,body=b'{"action":"live"}'):
            request=urllib.request.Request(f'http://127.0.0.1:{bridge.port}/control',data=body,headers=headers)
            try:
                with urllib.request.urlopen(request) as response:return response.status,json.load(response)
            except urllib.error.HTTPError as error:return error.code,{}
        try:
            auth={'Authorization':'Bearer '+bridge.token,'Content-Type':'application/json'}
            self.assertEqual(call({})[0],401)
            self.assertEqual(call(dict(auth,Origin='https://example.com'))[0],403)
            self.assertEqual(call(dict(auth,Host='attacker.example'))[0],403)
            self.assertEqual(call(auth,b' '*524289)[0],400)
            results=[];worker=threading.Thread(target=lambda:results.append(call(dict(auth,Origin='chrome-extension://'+'a'*32))))
            worker.start()
            while worker.is_alive():self.pump(.02)
            worker.join();self.assertEqual(results[0][0],200);self.assertTrue(results[0][1]['ok'])
        finally:bridge.close()


if __name__=='__main__': unittest.main()
