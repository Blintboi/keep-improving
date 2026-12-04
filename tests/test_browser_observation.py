"""Foreground evidence, not a time-gap heuristic, defines stale site reports."""
from datetime import datetime,timedelta
import json,os,time,unittest
from urllib.error import HTTPError
from urllib.request import Request,urlopen
import test_focus as fixtures
from gametime.browser_activity import BrowserBridge
from gametime.tracker import Sample
from gametime.activity_sessions import local_snapshot


@unittest.skipUnless(os.name=='nt','Windows credential protection required')
class BrowserObservationTests(unittest.TestCase):
    def setUp(self):
        fixtures.FocusTests.setUp(self)
        self.base=datetime.now().astimezone()-timedelta(seconds=10)
        with self.store.db:self.store.db.execute("UPDATE settings SET value=? WHERE key='sessions_since'",(str(self.base.timestamp()-1),))
        self.focus.sessions.since=self.base.timestamp()-1
        self.bridge=BrowserBridge(self.store,port=0);self.addCleanup(self.bridge.close)
        self.browser=r'C:\fixture\brave.exe';self.editor=r'C:\fixture\editor.exe'

    def post(self,host,second,**extra):
        value=dict(browser='brave',domain=host,focused=True,private=False,observed_at=self.base.timestamp()+second);value.update(extra)
        request=Request(f'http://127.0.0.1:{self.bridge.port}/activity',data=json.dumps(value).encode(),headers={'Authorization':'Bearer '+self.bridge.token,'Content-Type':'application/json'})
        with urlopen(request,timeout=2) as reply:return json.load(reply)

    def tick(self,second,path,interactive=True):
        sample=Sample(self.base+timedelta(seconds=second),second,path,'fixture',interactive)
        self.bridge.observe_foreground(sample);host=self.bridge.website(path)
        self.focus.tick(sample,host);return host

    def counts(self):
        self.focus.flush()
        return {key:n for day,kind,key,n in local_snapshot(self.store)['rows'] if kind=='site'}

    def test_old_site_cannot_create_a_phantom_visit_on_browser_return(self):
        self.post('facebook.example',0)
        self.tick(0,self.browser);self.tick(1,self.browser);self.tick(2,self.editor);self.tick(3,self.editor)
        self.assertEqual(self.tick(4,self.browser),'')
        self.post('other.example',4.5);self.tick(5,self.browser);self.tick(6,self.browser)
        self.assertEqual(self.counts(),{'facebook.example':1,'other.example':1})
        self.assertAlmostEqual(sum(r[0] for r in self.store.db.execute("SELECT seconds FROM activity_usage WHERE kind='app'")),6)

    def test_real_subsecond_return_remains_a_separate_visit(self):
        self.post('facebook.example',0);self.tick(0,self.browser);self.tick(1,self.editor)
        self.post('facebook.example',1.1)
        self.assertEqual(self.tick(1.2,self.browser),'facebook.example');self.tick(2,self.browser)
        self.assertEqual(self.counts(),{'facebook.example':2})

    def test_delayed_old_report_cannot_revive_a_visit_after_return(self):
        self.post('facebook.example',0);self.tick(0,self.browser);self.tick(1,self.editor);self.tick(2,self.browser)
        self.post('facebook.example',.5)
        self.assertEqual(self.tick(3,self.browser),'')
        self.post('other.example',3.1);self.assertEqual(self.tick(4,self.browser),'other.example')

    def test_older_response_cannot_overwrite_a_newer_tab(self):
        self.post('new.example',3);self.post('old.example',2)
        self.assertEqual(self.bridge.website(self.browser),'new.example')

    def test_native_sample_older_than_a_new_report_does_not_discard_it(self):
        self.post('facebook.example',2)
        self.tick(1,self.editor)
        self.assertEqual(self.tick(3,self.browser),'facebook.example')

    def test_unavailable_foreground_is_not_invented_as_an_app_switch(self):
        self.post('facebook.example',0);self.tick(0,self.browser)
        self.bridge.observe_foreground(Sample(self.base+timedelta(seconds=1),1))
        self.assertEqual(self.bridge.website(self.browser),'facebook.example')

    def test_expired_observation_does_not_get_a_new_lease_on_delivery(self):
        self.post('old.example',-25)
        self.assertEqual(self.bridge.website(self.browser),'')

    def test_late_audio_report_cannot_restart_stopped_background_accounting(self):
        host='music.example'
        self.bridge.update({'background_media_sites':[host]})
        self.post('',9,focused=False,media=[])
        self.post('',8,focused=False,media=[{'domain':host}])
        self.assertFalse(any(records for _,records in self.bridge.media()))
        self.post('',9.5,focused=False,media=[{'domain':host}])
        self.assertEqual(dict(self.bridge.media())['brave'],((host,''),))

    def test_delayed_audio_report_expires_from_observation_time(self):
        host='music.example'
        self.bridge.update({'background_media_sites':[host]})
        self.post('',0,focused=False,media=[{'domain':host}])
        self.assertEqual(self.bridge.media(),[])

    def test_lock_and_private_observations_do_not_reuse_the_previous_site(self):
        self.post('facebook.example',0);self.tick(0,self.browser)
        self.tick(1,self.browser,interactive=False);self.assertEqual(self.tick(2,self.browser),'')
        self.post('private.example',3,**{'private':True})
        self.assertEqual(self.tick(4,self.browser),'')

    def test_invalid_timestamps_are_rejected(self):
        for value in (True,'now',float('nan'),float('inf'),-1,time.time()+60):
            body=dict(browser='brave',domain='example.com',focused=True,private=False,observed_at=value)
            request=Request(f'http://127.0.0.1:{self.bridge.port}/activity',data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+self.bridge.token,'Content-Type':'application/json'})
            with self.subTest(value=value),self.assertRaises(HTTPError) as error:urlopen(request,timeout=2)
            self.assertEqual(error.exception.code,400)
