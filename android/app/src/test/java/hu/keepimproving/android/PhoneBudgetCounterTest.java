package hu.keepimproving.android;

import android.app.Application;
import android.app.Notification;
import android.app.NotificationManager;
import android.content.Context;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.List;
import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.Shadows;
import org.robolectric.annotation.Config;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class) @Config(sdk=35)
public class PhoneBudgetCounterTest {
    private static final String FACEBOOK="com.facebook.katana", OTHER="com.example.reader";
    private static final ZoneId ZONE=ZoneId.of("UTC");
    private static final long NOW=java.time.Instant.parse("2026-12-08T12:00:00Z").toEpochMilli();
    private static JSONObject rule(String pkg,String title,String kind,String mode,int minutes)throws Exception{
        var action=PhoneRules.step().put("kind",kind).put("mode",mode).put("minutes",minutes);
        return PhoneRules.budget().put("name",title).put("limit",false)
                .put("apps",new JSONArray().put(pkg)).put("steps",new JSONArray().put(action));
    }
    private static PhoneRules.Result evaluate(JSONObject rule,JSONObject state,long used,long sessions,long time){
        return PhoneRules.evaluate(rule,state,used,sessions,time,0,ZONE,true,new ArrayList<>());
    }
    private static PhoneRuntime.BudgetView view(JSONObject rule,long used,long time){
        return new PhoneRuntime.BudgetView(rule,used,evaluate(rule,new JSONObject(),used,0,time));
    }
    private static void post(Context c,PhoneStore s,String pkg,long time,boolean panel,PhoneRuntime.BudgetView... views){
        var state=new PhoneRuntime.State(new JSONObject(),new JSONObject(),List.of(views),new JSONArray(),0,
                Long.MAX_VALUE,PhoneRuntime.Decision.clear(pkg));
        PhoneNotifications.budget(c,s,state,pkg,false,"",time,panel);
    }
    @Test public void showsRestrictionOnlyNotificationsForEachMatchingAppAndKeepsTheActiveCardInShade()throws Exception{
        Application c=RuntimeEnvironment.getApplication();
        Shadows.shadowOf(c).grantPermissions(android.Manifest.permission.POST_NOTIFICATIONS);
        var manager=Shadows.shadowOf(c.getSystemService(NotificationManager.class));
        try(PhoneStore s=new PhoneStore(c)){
            s.put("enabled","true");
            var facebook=rule(FACEBOOK,"Facebook","block","usage",30);
            facebook.optJSONArray("steps").put(PhoneRules.step().put("minutes",10)); // Reminder is not the restriction.
            var fb=view(facebook,5*60_000,NOW);
            var reader=view(rule(OTHER,"Reader","break","usage",20),8*60_000,NOW);
            post(c,s,FACEBOOK,NOW,false,reader,fb);
            Notification card=manager.getNotification(101);
            assertNotNull(card);
            assertEquals("Facebook",card.extras.getString(Notification.EXTRA_TITLE));
            assertTrue(card.extras.getString(Notification.EXTRA_TEXT).startsWith("0:25:00"));
            assertTrue((card.flags&Notification.FLAG_ONGOING_EVENT)!=0);
            post(c,s,"",NOW+3_000,true,reader,fb);
            assertEquals("Facebook",manager.getNotification(101).extras.getString(Notification.EXTRA_TITLE));
            assertTrue(manager.getNotification(101).extras.getString(Notification.EXTRA_TEXT).startsWith("0:25:00"));
            post(c,s,OTHER,NOW+4_000,false,fb,reader);
            assertEquals("Reader",manager.getNotification(101).extras.getString(Notification.EXTRA_TITLE));
            assertTrue(manager.getNotification(101).extras.getString(Notification.EXTRA_TEXT).startsWith("0:12:00"));
            post(c,s,"com.example.no_budget",NOW+5_000,false,reader,fb);
            assertNull(manager.getNotification(101));
            post(c,s,"",NOW+6_000,true,reader,fb);
            assertNull(manager.getNotification(101));
        }
    }
    @Test @Config(shadows={PhoneSharedTest.Shield.class,PhoneSharedTest.Usage.class})
    public void nativeUsageCountdownRunsThenPausesInShadeAndResumes()throws Exception{
        Application c=RuntimeEnvironment.getApplication();
        Shadows.shadowOf(c).grantPermissions(android.Manifest.permission.POST_NOTIFICATIONS);
        var manager=Shadows.shadowOf(c.getSystemService(NotificationManager.class));
        try(PhoneStore s=new PhoneStore(c)){
            s.put("enabled","true");
            var facebook=rule(FACEBOOK,"Facebook","block","usage",30);
            post(c,s,FACEBOOK,NOW,false,view(facebook,5*60_000,NOW));
            assertTrue(manager.getNotification(101).extras.getBoolean(Notification.EXTRA_SHOW_CHRONOMETER));
            assertTrue(manager.getNotification(101).extras.getString(Notification.EXTRA_TEXT).contains("25 min"));
            assertEquals(NOW+25*60_000,manager.getNotification(101).when);
            long paused=NOW+10_000;
            post(c,s,"",paused,true,view(facebook,5*60_000+10_000,paused));
            assertFalse(manager.getNotification(101).extras.getBoolean(Notification.EXTRA_SHOW_CHRONOMETER));
            assertTrue(manager.getNotification(101).extras.getString(Notification.EXTRA_TEXT).startsWith("0:24:50"));
            long resumed=paused+5_000;
            post(c,s,FACEBOOK,resumed,false,view(facebook,5*60_000+10_000,resumed));
            assertTrue(manager.getNotification(101).extras.getBoolean(Notification.EXTRA_SHOW_CHRONOMETER));
            assertEquals(resumed+24*60_000+50_000,manager.getNotification(101).when);
        }
    }
    @Test public void nextBreakCountsFromActualRepeatTargetAndKeepsItsEnd()throws Exception{
        var b=rule(OTHER,"Reader","break","usage",20);
        var state=new JSONObject();long limitUsage=20*60_000L;
        assertEquals(new PhoneRules.Counter(PhoneRules.CounterKind.USAGE,1000),evaluate(b,state,limitUsage-1000,0,NOW).counter());
        var started=evaluate(b,state,limitUsage,0,NOW+1000);
        assertTrue(started.pause());
        assertEquals(new PhoneRules.Counter(PhoneRules.CounterKind.BREAK,5*60_000),started.counter());
        var resumed=evaluate(b,state,limitUsage,0,started.until());
        assertFalse(resumed.pause());
        assertEquals(new PhoneRules.Counter(PhoneRules.CounterKind.USAGE,limitUsage),resumed.counter());
    }
    @Test public void actionCountersRepresentWallClockAndOpeningsWithoutInventingUsageTime()throws Exception{
        var clock=rule(OTHER,"Reader","block","clock",0);
        clock.optJSONArray("steps").getJSONObject(0).put("clock",13*60);
        assertEquals(new PhoneRules.Counter(PhoneRules.CounterKind.CLOCK,3_600_000),evaluate(clock,new JSONObject(),0,0,NOW).counter());
        var sessions=rule(OTHER,"Reader","block","sessions",0);
        sessions.optJSONArray("steps").getJSONObject(0).put("sessions",3);
        assertEquals(new PhoneRules.Counter(PhoneRules.CounterKind.SESSIONS,1),evaluate(sessions,new JSONObject(),0,2,NOW).counter());
        assertTrue(evaluate(sessions,new JSONObject(),0,4,NOW).blocked());
        var relative=rule(OTHER,"Reader","block","relative",-5);
        assertNull(evaluate(relative,new JSONObject(),0,0,NOW).counter());
    }
    @Test public void onlyTheInterruptedNativeAppCanRestorePanelForeground(){
        String system="com.android.systemui";
        assertTrue(ShieldService.isPanelReturn(system,FACEBOOK,FACEBOOK));
        assertFalse(ShieldService.isPanelReturn(system,FACEBOOK,OTHER));
        assertFalse(ShieldService.isPanelReturn(system,FACEBOOK,system));
        assertFalse(ShieldService.isPanelReturn(system,"",FACEBOOK));
        assertFalse(ShieldService.isPanelReturn(OTHER,FACEBOOK,FACEBOOK));
    }
    @Test public void dailyCardFollowsTheForegroundAndCannotComeBackFromHomeInTheShade()throws Exception{
        Application c=RuntimeEnvironment.getApplication();
        Shadows.shadowOf(c).grantPermissions(android.Manifest.permission.POST_NOTIFICATIONS);
        var manager=Shadows.shadowOf(c.getSystemService(NotificationManager.class));
        try(PhoneStore s=new PhoneStore(c)){
            s.put("enabled","true");
            var fb=view(PhoneRules.budget().put("name","FB").put("apps",new JSONArray().put(FACEBOOK)),0,NOW);
            post(c,s,FACEBOOK,NOW,false,fb);
            assertNotNull(manager.getNotification(101));
            post(c,s,OTHER,NOW+1000,false,fb);
            assertNull(manager.getNotification(101));
            post(c,s,"",NOW+2000,true,fb);
            assertNull(manager.getNotification(101));
            post(c,s,FACEBOOK,NOW+3000,false,fb);
            assertNotNull(manager.getNotification(101));
            s.put("excluded",new JSONArray().put(FACEBOOK).toString());
            post(c,s,FACEBOOK,NOW+4000,false,fb);
            assertNull(manager.getNotification(101));
        }
    }

    @Test public void focusTimerCanBeSwipedAndStaysDismissedForThatPhase()throws Exception{
        Application c=RuntimeEnvironment.getApplication();
        Shadows.shadowOf(c).grantPermissions(android.Manifest.permission.POST_NOTIFICATIONS);
        var manager=c.getSystemService(NotificationManager.class);
        var shadow=Shadows.shadowOf(manager);
        var timer=new JSONObject().put("running",true).put("token","first").put("phase","work").put("remaining",60000).put("wall",NOW);
        PhoneNotifications.timer(c,timer);
        Notification first=shadow.getNotification(100);
        assertNotNull(first);
        assertEquals(0,first.flags&Notification.FLAG_ONGOING_EVENT);
        assertFalse(manager.getNotificationChannel(first.getChannelId()).canShowBadge());
        assertNotNull(first.deleteIntent);
        manager.cancel(100);
        new ReminderReceiver().onReceive(c,Shadows.shadowOf(first.deleteIntent).getSavedIntent());
        PhoneNotifications.timer(c,timer.put("wall",NOW+2000));
        assertNull(shadow.getNotification(100));
        PhoneNotifications.timer(c,timer.put("phase","short"));
        assertNotNull(shadow.getNotification(100));
        PhoneNotifications.timer(c,timer.put("running",false));
        assertNull(shadow.getNotification(100));
    }

    @Test public void missingActiveCardIsRestoredWhenOpeningShadeButNeverAfterLeaving() throws Exception {
        Application c=RuntimeEnvironment.getApplication();
        Shadows.shadowOf(c).grantPermissions(android.Manifest.permission.POST_NOTIFICATIONS);
        var manager=c.getSystemService(NotificationManager.class);
        var notifications=Shadows.shadowOf(manager);
        try(PhoneStore s=new PhoneStore(c)){
            s.put("enabled","true");
            var counted=view(rule(OTHER,"Reader","block","sessions",0),0,NOW);
            post(c,s,OTHER,NOW,false,counted);
            assertNotNull(notifications.getNotification(101));
            manager.cancel(101);
            post(c,s,"com.android.systemui",NOW+1,true,counted);
            assertNotNull(notifications.getNotification(101));
            manager.cancel(101);
            post(c,s,"com.example.home",NOW+2,false,counted);
            post(c,s,"com.android.systemui",NOW+3,true,counted);
            assertNull(notifications.getNotification(101));
        }
    }
    @org.robolectric.annotation.Implements(NotificationManager.class)
    public static class CountingManager extends org.robolectric.shadows.ShadowNotificationManager {
        static int cancellations,registrations;
        @Override @org.robolectric.annotation.Implementation protected void cancel(int id){cancellations++;super.cancel(id);}
        @Override @org.robolectric.annotation.Implementation protected void createNotificationChannels(List<android.app.NotificationChannel> channels){
            registrations++;super.createNotificationChannels(channels);
        }
    }
    @Test @Config(shadows=CountingManager.class)
    public void repeatedIdleRefreshesDoNotCancelCardsOrRegisterChannelsAgain()throws Exception{
        Application c=RuntimeEnvironment.getApplication();
        Shadows.shadowOf(c).grantPermissions(android.Manifest.permission.POST_NOTIFICATIONS);
        try(PhoneStore s=new PhoneStore(c)){
            var off=new JSONObject();
            s.put("enabled","true");
            post(c,s,OTHER,NOW,false,view(rule(OTHER,"Reader","block","usage",20),0,NOW));
            PhoneNotifications.timer(c,new JSONObject().put("running",true).put("token","count-test").put("phase","work").put("remaining",60000).put("wall",NOW));
            CountingManager.cancellations=0;
            post(c,s,"",NOW,false);
            PhoneNotifications.timer(c,off);
            PhoneNotifications.channels(c);
            int cancelled=CountingManager.cancellations,registered=CountingManager.registrations;
            assertEquals(2,cancelled);assertEquals(1,registered);
            for(int i=1;i<=30;i++){
                post(c,s,"",NOW+i*1000,false);PhoneNotifications.timer(c,off);
                PhoneNotifications.deliver(c,s);PhoneNotifications.channels(c);
            }
            assertEquals(cancelled,CountingManager.cancellations);
            assertEquals(registered,CountingManager.registrations);
        }
    }
    @Test public void upgradeKeepsMutedChannelsAndExistingUnreadAlerts() {
        Application c=RuntimeEnvironment.getApplication();
        Shadows.shadowOf(c).grantPermissions(android.Manifest.permission.POST_NOTIFICATIONS);
        var m=c.getSystemService(NotificationManager.class);
        m.createNotificationChannel(new android.app.NotificationChannel("focus","Muted",NotificationManager.IMPORTANCE_NONE));
        m.createNotificationChannel(new android.app.NotificationChannel("reminders","Reminders",NotificationManager.IMPORTANCE_LOW));
        m.notify(3456,new Notification.Builder(c,"reminders").setSmallIcon(R.drawable.ic_notification).build());
        PhoneNotifications.channels(c);
        assertEquals(NotificationManager.IMPORTANCE_NONE,m.getNotificationChannel(PhoneNotificationChannels.FOCUS).getImportance());
        assertEquals(NotificationManager.IMPORTANCE_LOW,m.getNotificationChannel(PhoneNotificationChannels.REMINDERS).getImportance());
        for(String id:List.of(PhoneNotificationChannels.FOCUS,PhoneNotificationChannels.BUDGET,PhoneNotificationChannels.REMINDERS,PhoneNotificationChannels.QUIET)){
            assertFalse(m.getNotificationChannel(id).canShowBadge());
        }
        assertNotNull(Shadows.shadowOf(m).getNotification(3456));
    }
    @Test public void upgradeMovesDefaultBudgetCounterOutOfLowImportanceWithoutSoundOrBadge() {
        var c=RuntimeEnvironment.getApplication();
        var manager=c.getSystemService(NotificationManager.class);
        var old=new android.app.NotificationChannel("active_budget","Budget",NotificationManager.IMPORTANCE_LOW);
        old.setSound(null,null);manager.createNotificationChannel(old);
        PhoneNotifications.channels(c);
        var budget=manager.getNotificationChannel(PhoneNotificationChannels.BUDGET);
        assertEquals(NotificationManager.IMPORTANCE_DEFAULT,budget.getImportance());
        assertNull(budget.getSound());assertFalse(budget.shouldVibrate());assertFalse(budget.canShowBadge());
        assertEquals(NotificationManager.IMPORTANCE_LOW,manager.getNotificationChannel(PhoneNotificationChannels.FOCUS).getImportance());
    }

    @Test public void explicitlyQuietBudgetCounterStaysQuietAfterUpgrade() {
        var c=RuntimeEnvironment.getApplication();
        var manager=c.getSystemService(NotificationManager.class);
        var old=new android.app.NotificationChannel("active_budget","Budget",NotificationManager.IMPORTANCE_LOW);
        org.robolectric.util.ReflectionHelpers.callInstanceMethod(old,"lockFields",
                org.robolectric.util.ReflectionHelpers.ClassParameter.from(int.class,4)); // USER_LOCKED_IMPORTANCE
        assertTrue(old.hasUserSetImportance());
        manager.createNotificationChannel(old);
        PhoneNotifications.channels(c);
        assertEquals(NotificationManager.IMPORTANCE_LOW,manager.getNotificationChannel(PhoneNotificationChannels.BUDGET).getImportance());
    }
    @Test public void disabledAndOutOfScopeRulesDoNotShowInTheMatchingApp()throws Exception{
        Application c=RuntimeEnvironment.getApplication();
        Shadows.shadowOf(c).grantPermissions(android.Manifest.permission.POST_NOTIFICATIONS);
        var manager=Shadows.shadowOf(c.getSystemService(NotificationManager.class));
        try(PhoneStore s=new PhoneStore(c)){
            s.put("enabled","true");
            var disabled=rule(FACEBOOK,"Disabled","block","usage",20).put("enabled",false);
            var remote=rule(FACEBOOK,"Another device","block","usage",10)
                    .put("devices",PhoneSharedTest.scope("device",PhoneSharedTest.PC));
            post(c,s,FACEBOOK,NOW,false,view(disabled,0,NOW),view(remote,0,NOW));
            assertNull(manager.getNotification(101));
        }
    }
}
