package hu.keepimproving.android;

import android.content.Intent;
import android.provider.Browser;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.annotation.Config;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class) @Config(sdk=35)
public class BraveCoverExitTest {
    @Test public void singleContentChangeJustAfterProbeIsReadWithoutWaitingForHeartbeat() {
        var controller=org.robolectric.Robolectric.buildService(BraveSiteService.class).create();
        var site=controller.get();
        var shadow=org.robolectric.Shadows.shadowOf(site);
        var main=org.robolectric.Shadows.shadowOf(android.os.Looper.getMainLooper());
        var brave=android.view.accessibility.AccessibilityNodeInfo.obtain();
        brave.setPackageName(BraveSiteTracker.PACKAGE);
        var change=android.view.accessibility.AccessibilityEvent.obtain(
                android.view.accessibility.AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED);
        change.setPackageName(BraveSiteTracker.PACKAGE);
        try {
            var home=android.view.accessibility.AccessibilityNodeInfo.obtain();
            home.setPackageName("com.example.launcher");
            shadow.setRootInActiveWindow(home);
            site.onServiceConnected();
            main.idleFor(java.time.Duration.ofMillis(175));
            assertEquals(BraveSiteService.Window.OTHER,BraveSiteService.window());
            shadow.setRootInActiveWindow(brave);
            site.onAccessibilityEvent(change);
            main.idleFor(java.time.Duration.ofMillis(650));
            assertEquals(BraveSiteService.Window.BRAVE,BraveSiteService.window());
        } finally {controller.destroy();change.recycle();}
    }
    @Test @Config(shadows={PhoneSharedTest.Usage.class})
    public void homeBehindNativeCoverReleasesAndBraveUsesItsOwnExhaustedSiteRule()throws Exception{
        var shieldController=org.robolectric.Robolectric.buildService(ShieldService.class).create();
        var siteController=org.robolectric.Robolectric.buildService(BraveSiteService.class).create();
        var shield=shieldController.get();var site=siteController.get();
        var shadow=org.robolectric.Shadows.shadowOf(site);
        String reader="com.example.reader",home="com.example.home",brave=BraveSiteTracker.PACKAGE;
        try(PhoneStore store=new PhoneStore(shield)){
            store.put("enabled","true");
            android.provider.Settings.Secure.putString(shield.getContentResolver(),android.provider.Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES,
                new android.content.ComponentName(shield,BraveSiteService.class).flattenToString());
            store.saveRule("budget",PhoneRules.budget().put("name","Reader").put("minutes",0).put("apps",new org.json.JSONArray().put(reader)));
            var rule=PhoneSharedTest.budget(PhoneSharedTest.scope("all","")).put("name","Exhausted site").put("seconds",0)
                .put("members",new org.json.JSONArray().put(new org.json.JSONObject().put("kind","site").put("value","example.com")));
            var records=new org.json.JSONObject().put(PhoneSharedTest.RULE,PhoneSharedTest.record("budget",rule,1));
            PhoneShared.merge(store,PhoneSharedTest.incoming(store,records,new org.json.JSONArray()),PhoneSharedTest.CODE);
            shield.onServiceConnected();settle();
            ShieldService.confirmApplication(reader);settle();assertEquals(reader,ShieldService.coveredPackage());
            var overlay=android.view.accessibility.AccessibilityNodeInfo.obtain();overlay.setPackageName(shield.getPackageName());
            shadow.setRootInActiveWindow(overlay);
            var window=android.view.accessibility.AccessibilityWindowInfo.obtain();
            var application=org.robolectric.Shadows.shadowOf(window);
            application.setType(android.view.accessibility.AccessibilityWindowInfo.TYPE_APPLICATION);
            var launcher=android.view.accessibility.AccessibilityNodeInfo.obtain();launcher.setPackageName(home);
            application.setRoot(launcher);shadow.setWindows(java.util.List.of(window));
            var probe=BraveSiteService.class.getDeclaredMethod("probe");probe.setAccessible(true);probe.invoke(site);
            assertEquals(home,ShieldService.foregroundPackage());assertEquals("",ShieldService.coveredPackage());settle();
            var browser=android.view.accessibility.AccessibilityNodeInfo.obtain();browser.setPackageName(brave);
            shadow.setRootInActiveWindow(browser);probe.invoke(site);
            assertEquals(brave,ShieldService.foregroundPackage());
            CollectionJob.WORK.submit(()->BraveSiteTracker.observe(shield,"example.com",System.currentTimeMillis())).get();
            settle();
            assertEquals(brave,ShieldService.coveredPackage());
            var decision=CollectionJob.WORK.submit(()->PhoneRuntime.refresh(shield,false).decision()).get();
            assertTrue(decision.blocked());assertTrue(decision.siteOnly());assertEquals("Exhausted site",decision.title());
        }finally{siteController.destroy();shieldController.destroy();settle();}
    }
    @Test @Config(shadows={PhoneSharedTest.Usage.class})
    public void answeringAMeteredOpeningShowsTheActiveCounterWithoutAnotherWindowEvent()throws Exception{
        var controller=org.robolectric.Robolectric.buildService(ShieldService.class).create();
        var service=controller.get();
        String reader="com.example.reader";
        var app=org.robolectric.RuntimeEnvironment.getApplication();
        org.robolectric.Shadows.shadowOf(app).grantPermissions(android.Manifest.permission.POST_NOTIFICATIONS);
        var cards=org.robolectric.Shadows.shadowOf(app.getSystemService(android.app.NotificationManager.class));
        try(PhoneStore store=new PhoneStore(service)){
            store.put("enabled","true");
            var step=PhoneRules.step().put("mode","sessions").put("sessions",1)
                    .put("session_choice",previousChoices(service));
            store.saveRule("budget",PhoneRules.budget().put("name","Reader")
                    .put("apps",new org.json.JSONArray().put(reader)).put("steps",new org.json.JSONArray().put(step)));
            service.onServiceConnected();settle();
            ShieldService.confirmApplication(reader);settle();
            assertEquals(reader,ShieldService.coveredPackage());
            assertNull(cards.getNotification(101));
            var q=PhoneOpeningChoice.pending();
            assertNotNull(q);
            assertTrue(CollectionJob.WORK.submit(()->PhoneOpeningChoice.choose(service,q,q.options().get(0).id())).get());
            ShieldService.refreshSoon();settle();
            assertEquals("",ShieldService.coveredPackage());
            assertNotNull(cards.getNotification(101));
            ShieldService.confirmApplication("com.example.home");settle();
            assertNull(cards.getNotification(101));
        }finally{controller.destroy();settle();}
    }
    // A pre-upgrade question counted work time and limited casual visits to two.
    private static org.json.JSONObject previousChoices(android.content.Context context)throws Exception{
        var question=PhoneOpeningChoice.defaults(context);
        var answers=question.getJSONArray("options");
        answers.getJSONObject(0).remove("count_time");
        answers.getJSONObject(1).put("limit",2);
        return question;
    }
    private static void settle()throws Exception{
        for(int i=0;i<4;i++){
            CollectionJob.WORK.submit(()->{}).get(15,java.util.concurrent.TimeUnit.SECONDS);
            org.robolectric.Shadows.shadowOf(android.os.Looper.getMainLooper()).idle();
        }
    }

    private static void windowEvent(ShieldService service,String pkg,String name){
        var event=android.view.accessibility.AccessibilityEvent.obtain(
                android.view.accessibility.AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED);
        try{event.setPackageName(pkg);event.setClassName(name);service.onAccessibilityEvent(event);}
        finally{event.recycle();}
    }

    @Test @Config(shadows=PhoneSharedTest.Usage.class)
    public void answerWaitsForAnotherWriterAndSurvivesServiceRebind()throws Exception{
        var controller=org.robolectric.Robolectric.buildService(ShieldService.class).create();
        var service=controller.get();
        String app="com.instagram.android";
        try(PhoneStore writer=new PhoneStore(service)){
            writer.put("enabled","true");
            var step=PhoneRules.step().put("mode","sessions").put("sessions",1)
                    .put("session_choice",previousChoices(service));
            writer.saveRule("budget",PhoneRules.budget().put("name","Busy")
                    .put("apps",new org.json.JSONArray().put(app)).put("steps",new org.json.JSONArray().put(step)));
            service.onServiceConnected();settle();windowEvent(service,app,app+".Main");settle();
            var question=PhoneOpeningChoice.pending();assertNotNull(question);
            var db=writer.getWritableDatabase();
            try(var client=new PhoneStore(service.getApplicationContext())){
                assertSame("Writers must use the same SQLite connection pool",db,client.getWritableDatabase());
            }
            assertTrue(db.isOpen());
            var started=new java.util.concurrent.CountDownLatch(1);
            java.util.concurrent.Future<Boolean> result;
            db.beginTransaction();
            try{
                writer.put("concurrent_write","committed");
                result=CollectionJob.WORK.submit(()->{
                    started.countDown();
                    return PhoneOpeningChoice.choose(service,question,question.options().get(1).id());
                });
                assertTrue(started.await(5,java.util.concurrent.TimeUnit.SECONDS));
                assertThrows(java.util.concurrent.TimeoutException.class,()->result.get(125,java.util.concurrent.TimeUnit.MILLISECONDS));
                db.setTransactionSuccessful();
            }finally{db.endTransaction();}
            assertTrue(result.get(10,java.util.concurrent.TimeUnit.SECONDS));
            assertEquals("committed",writer.get("concurrent_write",""));
            ShieldService.refreshSoon();settle();assertEquals("",ShieldService.coveredPackage());
            service.onUnbind(new Intent());settle();assertFalse(ShieldService.connected());
            service.onServiceConnected();settle();windowEvent(service,app,app+".Main");settle();
            assertEquals(app,ShieldService.coveredPackage());
            assertEquals(1,PhoneOpeningChoice.pending().options().get(1).remaining());
        }finally{controller.destroy();settle();}
    }

    @Test @Config(shadows=PhoneSharedTest.Usage.class)
    public void disconnectedButEnabledServiceWarnsOnceAndClearsOnRecovery()throws Exception{
        var controller=org.robolectric.Robolectric.buildService(ShieldService.class).create();
        var service=controller.get();
        var app=service.getApplication();
        org.robolectric.Shadows.shadowOf(app).grantPermissions(android.Manifest.permission.POST_NOTIFICATIONS);
        var manager=app.getSystemService(android.app.NotificationManager.class);
        var cards=org.robolectric.Shadows.shadowOf(manager);
        int id=ProtectionHealth.NOTICE;
        try(PhoneStore store=new PhoneStore(app)){
            store.put("enabled","true");
            var step=PhoneRules.step().put("mode","sessions").put("sessions",1)
                    .put("session_choice",PhoneOpeningChoice.defaults(app));
            store.saveRule("budget",PhoneRules.budget().put("name","Offline")
                    .put("apps",new org.json.JSONArray().put("example.reader")).put("steps",new org.json.JSONArray().put(step)));
            PhoneRuntime.refresh(app,false);assertNull(cards.getNotification(id));
            android.provider.Settings.Secure.putString(app.getContentResolver(),
                    android.provider.Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES,
                    new android.content.ComponentName(app,ShieldService.class).flattenToString());
            PhoneRuntime.refresh(app,false);
            var warning=cards.getNotification(id);assertNotNull(warning);
            assertEquals(0,warning.flags&android.app.Notification.FLAG_ONGOING_EVENT);
            assertEquals(android.provider.Settings.ACTION_ACCESSIBILITY_SETTINGS,
                    org.robolectric.Shadows.shadowOf(warning.contentIntent).getSavedIntent().getAction());
            manager.cancel(id);PhoneRuntime.refresh(app,false);assertNull(cards.getNotification(id));
            service.onServiceConnected();settle();assertNull(cards.getNotification(id));
            service.onUnbind(new Intent());settle();PhoneRuntime.refresh(app,false);
            assertNotNull(cards.getNotification(id));
            service.onServiceConnected();settle();assertNull(cards.getNotification(id));
            windowEvent(service,"example.reader","example.reader.Main");settle();
            assertNotNull(PhoneOpeningChoice.pending());
        }finally{controller.destroy();settle();}
    }

    @Test @Config(shadows=PhoneSharedTest.Usage.class)
    public void keyboardKeepsTheAnsweredVisitAndPendingCoverButRealAppSwitchAsksAgain()throws Exception{
        var controller=org.robolectric.Robolectric.buildService(ShieldService.class).create();
        var service=controller.get();
        String app="com.instagram.android",ime="example.keyboard",settings=ime+".Preferences";
        android.provider.Settings.Secure.putString(service.getContentResolver(),
                android.provider.Settings.Secure.DEFAULT_INPUT_METHOD,ime+"/.Keyboard");
        var activity=new android.content.pm.ActivityInfo();activity.name=settings;activity.packageName=ime;
        org.robolectric.Shadows.shadowOf(service.getPackageManager()).addOrUpdateActivity(activity);
        org.robolectric.Shadows.shadowOf(service.getApplication()).grantPermissions(android.Manifest.permission.POST_NOTIFICATIONS);
        try(PhoneStore store=new PhoneStore(service)){
            store.put("enabled","true");
            var step=PhoneRules.step().put("mode","sessions").put("sessions",1)
                    .put("session_choice",previousChoices(service));
            store.saveRule("budget",PhoneRules.budget().put("name","Test app")
                    .put("apps",new org.json.JSONArray().put(app)).put("steps",new org.json.JSONArray().put(step)));
            service.onServiceConnected();settle();windowEvent(service,app,app+".Main");settle();
            var question=PhoneOpeningChoice.pending();assertNotNull(question);
            long firstVisit=ShieldService.visitNumber();
            windowEvent(service,"com.android.systemui","Shade");settle();
            windowEvent(service,app,app+".Main");
            assertEquals("Unanswered visits stay covered immediately",app,ShieldService.coveredPackage());
            settle();assertEquals(question,PhoneOpeningChoice.pending());
            windowEvent(service,ime,"android.inputmethodservice.SoftInputWindow");settle();
            assertEquals(app,ShieldService.coveredPackage());assertEquals(question,PhoneOpeningChoice.pending());
            assertTrue(CollectionJob.WORK.submit(()->PhoneOpeningChoice.choose(service,question,question.options().get(1).id())).get());
            ShieldService.refreshSoon();settle();
            for(String window:new String[]{"android.inputmethodservice.SoftInputWindow",ime+".CandidatePopup",app+".Search"}){
                windowEvent(service,window.startsWith(app)?app:ime,window);settle();
                assertEquals(app,ShieldService.foregroundPackage());assertEquals(firstVisit,ShieldService.visitNumber());
                assertEquals("",ShieldService.coveredPackage());assertNull(PhoneOpeningChoice.pending());
            }
            var cards=org.robolectric.Shadows.shadowOf(service.getSystemService(android.app.NotificationManager.class));
            assertNotNull(cards.getNotification(101));
            windowEvent(service,"com.android.systemui","Shade");settle();
            windowEvent(service,app,app+".Search");
            assertEquals("Returning to an answered editor must never steal keyboard focus","",ShieldService.coveredPackage());
            settle();assertNull(PhoneOpeningChoice.pending());assertEquals(firstVisit,ShieldService.visitNumber());
            assertNotNull(cards.getNotification(101));
            windowEvent(service,ime,settings);settle();
            assertEquals(ime,ShieldService.foregroundPackage());assertNull(cards.getNotification(101));
            windowEvent(service,app,app+".Main");settle();
            assertEquals(app,ShieldService.coveredPackage());
            assertEquals(1,PhoneOpeningChoice.pending().options().get(1).remaining());
        }finally{controller.destroy();settle();}
    }

    @Test public void keyboardWindowUsesUnderlyingBraveThenRecognizesRealAppSwitch()throws Exception{
        var controller=org.robolectric.Robolectric.buildService(BraveSiteService.class).create();
        var service=controller.get();
        var shadow=org.robolectric.Shadows.shadowOf(service);
        var probe=BraveSiteService.class.getDeclaredMethod("probe");probe.setAccessible(true);
        try{
            for(String pkg:new String[]{BraveSiteTracker.PACKAGE,"example.home"}){
                var keyboard=android.view.accessibility.AccessibilityNodeInfo.obtain();keyboard.setPackageName("example.keyboard");
                var ime=android.view.accessibility.AccessibilityWindowInfo.obtain();
                org.robolectric.Shadows.shadowOf(ime).setType(android.view.accessibility.AccessibilityWindowInfo.TYPE_INPUT_METHOD);
                org.robolectric.Shadows.shadowOf(keyboard).setAccessibilityWindowInfo(ime);
                var appWindow=android.view.accessibility.AccessibilityWindowInfo.obtain();
                var application=org.robolectric.Shadows.shadowOf(appWindow);
                application.setType(android.view.accessibility.AccessibilityWindowInfo.TYPE_APPLICATION);
                var editor=android.view.accessibility.AccessibilityNodeInfo.obtain();editor.setPackageName(pkg);application.setRoot(editor);
                shadow.setWindows(java.util.List.of(appWindow));shadow.setRootInActiveWindow(keyboard);
                probe.invoke(service);
                assertEquals(pkg.equals(BraveSiteTracker.PACKAGE)?BraveSiteService.Window.BRAVE:BraveSiteService.Window.OTHER,BraveSiteService.window());
            }
        }finally{controller.destroy();settle();}
    }
    @Test public void escapeIntentTargetsOnlyBraveAndLoadsNoWebsite(){
        Intent intent=ShieldService.blankTabIntent();
        assertEquals(Intent.ACTION_VIEW,intent.getAction());
        assertEquals(BraveSiteTracker.PACKAGE,intent.getPackage());
        assertEquals("about:blank",intent.getDataString());
        assertTrue(intent.getBooleanExtra(Browser.EXTRA_CREATE_NEW_TAB,false));
        assertEquals(Intent.FLAG_ACTIVITY_NEW_TASK,intent.getFlags());
    }

    @Test public void onlyKnownCommittedBlankAddressIsAnEscapeAcknowledgment(){
        assertTrue(BraveSiteService.reportsBlank("about:blank"));
        assertTrue(BraveSiteService.reportsBlank("about:blank. A kapcsolat nem biztonságos"));
        assertFalse(BraveSiteService.reportsBlank(null));
        assertFalse(BraveSiteService.reportsBlank(""));
        assertFalse(BraveSiteService.reportsBlank("chess.com"));
        assertFalse(BraveSiteService.reportsBlank("about:blank.example.com"));
        assertFalse(BraveSiteService.reportsBlank("about:blank/other"));
    }

    @Test public void appWideRestrictionsNeverOfferASiteEscape(){
        String brave=BraveSiteTracker.PACKAGE;
        assertTrue(PhoneRuntime.siteEscape(brave,"chess.com",false));
        assertFalse(PhoneRuntime.siteEscape(brave,"chess.com",true));
        assertFalse(PhoneRuntime.siteEscape(brave,"",false));
        assertFalse(PhoneRuntime.siteEscape("com.example.reader","chess.com",false));
    }
}
