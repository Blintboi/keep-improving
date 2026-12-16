"""Check the real reminder queue and persistent local profile using a simulated PC clock."""
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from gametime.idle_tracking import MediaActivity
from gametime.model import Settings
from gametime.scheduled_notifications import tick
from gametime.store import Store
from gametime.tracker import Sample


def reminder(**options):
    return dict(dict(id='e'*32,title='Stand up',text='Time to stretch',icon='preset:stretch',
                     trigger='active_pc',active_minutes=60,repeat=True,minute=0,enabled=True),**options)


class ActiveReminders(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.store=Store(Path(tmp.name)/'test.sqlite3');self.addCleanup(self.store.close)
        self.now=datetime(2026,12,16,10).astimezone()
        self.start=self.now
        self.settings=replace(Settings(),pause_when_idle=True,idle_timeout_seconds=300,media_prevents_idle=True,
                              budget_reset_minute=60,scheduled_notifications=[reminder()])
        self.app=self.open()
        self.media=MediaActivity()

    def open(self):
        return SimpleNamespace(settings=self.settings,store=self.store,popup_window=None,
                               notification_mode=lambda:'normal',popup=Mock(return_value=True))

    def sample(self,elapsed=0,idle=0,*,playing=False,locked=False,sleep=0):
        self.now+=timedelta(seconds=elapsed+sleep)
        if sleep:self.start+=timedelta(seconds=sleep)
        clock=(self.now-self.start).total_seconds()
        current=Sample(self.now,clock,'app.exe',str(int(clock)%5),not locked,idle)
        tick(self.app,self.media.sample(current,True,playing))

    def use(self,seconds):
        for _ in range(seconds):self.sample(1)

    def test_hourly_all_apps_and_new_session_after_ten_minutes(self):
        self.sample();self.use(3000)
        for idle in range(1,601):self.sample(1,idle)
        self.sample();self.use(3599);self.app.popup.assert_not_called()
        self.use(1);self.assertEqual(self.app.popup.call_count,1)
        self.use(3599);self.assertEqual(self.app.popup.call_count,1)
        self.use(1);self.assertEqual(self.app.popup.call_count,2)

    def test_media_prevents_idle_and_lock_sleep_and_stale_pending_are_excluded(self):
        self.app.settings=replace(self.settings,scheduled_notifications=[reminder(active_minutes=6)])
        self.sample()
        for i in range(1,361):self.sample(1,i,playing=True)
        self.assertEqual(self.app.popup.call_count,1)
        self.app.popup_window=object();self.use(360)
        self.sample(1,locked=True);self.app.popup_window=None
        self.sample(0,sleep=600);self.use(359)
        self.assertEqual(self.app.popup.call_count,1)
        self.use(1);self.assertEqual(self.app.popup.call_count,2)

    def test_persistence_restart_and_one_shot_with_configured_day(self):
        self.settings=replace(self.settings,scheduled_notifications=[reminder(repeat=False,active_minutes=2)])
        self.store.save_settings(self.settings);self.settings=self.store.settings()
        self.app=self.open();self.now=self.now.replace(hour=23,minute=59)
        self.start=self.now;self.sample();self.use(60);self.app=self.open()
        self.sample();self.use(60);self.assertEqual(self.app.popup.call_count,1)
        self.app=self.open();self.sample();self.use(300)
        self.app.popup.assert_not_called()
        self.now=self.now.replace(hour=0,minute=59,second=59)
        self.sample();self.use(120);self.app.popup.assert_not_called()
        self.use(1);self.app.popup.assert_called_once()

    def test_no_catchup_burst_disabled_days_and_independent_rules(self):
        today=self.now.weekday()
        self.app.settings=replace(self.settings,scheduled_notifications=[reminder(active_minutes=1),
            reminder(id='b'*32,active_minutes=1,days=[(today+1)%7]),reminder(id='c'*32,active_minutes=1,enabled=False)])
        self.app.popup_window=object();self.sample();self.use(330)
        self.app.popup_window=None;self.use(3)
        self.app.popup.assert_called_once()
        self.assertEqual(self.app.popup.call_args.args[0].title,'Stand up')
        self.app.settings=replace(self.settings,scheduled_notifications=[])
        self.use(120);self.app.popup.assert_called_once()

    def test_no_late_alert_after_abandoned_queue_and_retry_after_failed_display(self):
        self.app.settings=replace(self.settings,scheduled_notifications=[reminder(active_minutes=1)])
        self.app.popup.return_value=False
        self.sample();self.use(60);self.app.popup.assert_called_once()
        self.assertFalse(self.store.alert_keys(self.now.date()))
        self.sample(1,idle=300);self.sample()
        self.app.popup.return_value=True;self.use(59)
        self.app.popup.assert_called_once()
        self.use(1);self.assertEqual(self.app.popup.call_count,2)
        self.assertEqual(len(self.store.alert_keys(self.now.date())),1)

    def test_only_compatible_notifications_in_phone_snapshot(self):
        from gametime import companion_sync
        normal=reminder(id='b'*32,trigger='time')
        normal.pop('active_minutes');normal.pop('repeat')
        self.store.save_settings(replace(self.settings,scheduled_notifications=[normal,reminder()]))
        data=companion_sync.snapshot(self.store,None)
        self.assertTrue(any(r['id']==normal['id'] for r in data['notifications']))
        self.assertNotIn('active_pc',str(data))
        self.assertEqual(self.store.settings().scheduled_notifications[-1]['trigger'],'active_pc')

    def test_intervals_and_repeat_must_be_valid_and_local(self):
        from gametime.notification_rules import validate_item
        validate_item(reminder())
        for data in [dict(active_minutes=x) for x in (0,-1,1441,True,2.1)]+[
                dict(repeat=1),dict(devices={'mode':'all'}),dict(trigger='time')]:
            with self.assertRaises(ValueError):validate_item(reminder(**data))
