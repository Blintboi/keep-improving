package hu.keepimproving.android;

import android.app.Application;
import android.content.ComponentName;
import android.content.Context;
import android.provider.Settings;
import java.time.LocalDate;
import java.time.ZoneId;
import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Before;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.Shadows;
import org.robolectric.annotation.Config;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class) @Config(sdk=35,shadows={PhoneSharedTest.Usage.class,PhoneSharedTest.Shield.class})
public class BraveSiteTrackerTest {
    private Context context;
    private static final String CODE=PhoneSharedTest.CODE, ID=PhoneSharedTest.RULE, PC=PhoneSharedTest.PC;
    @Before public void setup(){
        context=RuntimeEnvironment.getApplication();
        Shadows.shadowOf((Application)context).grantPermissions(android.Manifest.permission.POST_NOTIFICATIONS);
    }

    private JSONObject importRule(PhoneStore s, JSONArray members, int renewal, long limit, long remote, long at) throws Exception {
        JSONObject rule=PhoneSharedTest.budget(PhoneSharedTest.scope("all","")).put("name","Test websites")
                .put("members",members).put("reset_minute",renewal).put("seconds",limit);
        JSONObject entry=PhoneSharedTest.record("budget",rule,1);
        JSONArray usage=new JSONArray();
        if(remote!=0)usage.put(new JSONArray().put(ID).put(PhoneRules.day(at,renewal,ZoneId.systemDefault())).put(renewal).put(remote));
        PhoneShared.merge(s,PhoneSharedTest.incoming(s,new JSONObject().put(ID,entry),usage),CODE);
        return s.rules("budget").getJSONObject(0);
    }

    private static JSONArray members(){
        return new JSONArray().put(new JSONObject(java.util.Map.of("kind","site","value","WWW.Example.com")))
                .put(new JSONObject(java.util.Map.of("kind","site","value","example.com")))
                .put(new JSONObject(java.util.Map.of("kind","site","value","https://example.org/private")));
    }

    @Test public void v7UpgradeAddsLedgerWithoutResettingProfileOrUsage() throws Exception {
        try(PhoneStore s=new PhoneStore(context)){
            s.put("name","Existing phone");
            s.add(new UsageLedger.Slice("2026-11-18","com.example.app",7000),"Test App",false);
            s.getWritableDatabase().execSQL("DROP TABLE brave_sites");
            s.getWritableDatabase().setVersion(7);
        }
        try(PhoneStore s=new PhoneStore(context)){
            assertEquals(11,s.getReadableDatabase().getVersion());
            assertEquals("Existing phone",s.name());
            assertEquals(7,s.rows(false).getJSONArray(0).getDouble(4),0);
            assertTrue(Statistics.rows(s.localSnapshot("00000000000000000000000000000000"),"websites").isEmpty());
        }
    }

    @Test public void notificationShadeReturnUsesTheFreshBraveRootInsteadOfStaleSystemUi() {
        var system="com.android.systemui";
        var brave=BraveSiteTracker.PACKAGE;
        assertEquals(system,PhoneRuntime.budgetCardPackage(brave,BraveSiteService.Window.SYSTEM_PANEL));
        assertEquals(brave,PhoneRuntime.budgetCardPackage(system,BraveSiteService.Window.BRAVE));
        assertEquals(system,PhoneRuntime.budgetCardPackage(system,BraveSiteService.Window.OTHER));
        assertEquals("com.other.app",PhoneRuntime.budgetCardPackage("com.other.app",BraveSiteService.Window.BRAVE));
    }

    @org.robolectric.annotation.Implements(value=ShieldService.class,isInAndroidSdk=false)
    public static class DisconnectedShield {
        @org.robolectric.annotation.Implementation protected static boolean connected(){return false;}
    }

    @Test @Config(shadows=DisconnectedShield.class)
    public void websiteAlonePostsLiveCounterAndRecoversImmediatelyAfterObservationGap() throws Exception {
        long now=System.currentTimeMillis();
        var window=BraveSiteService.class.getDeclaredField("window");
        window.setAccessible(true);
        window.set(null,BraveSiteService.Window.BRAVE);
        try(PhoneStore s=new PhoneStore(context)){
            var rule=importRule(s,members(),0,3600,0,now);
            s.put("enabled","true");
            Settings.Secure.putString(context.getContentResolver(),Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES,
                    new ComponentName(context,BraveSiteService.class).flattenToString());
            assertEquals("",ShieldService.foregroundPackage());
            assertFalse(ShieldService.connected());
            var manager=Shadows.shadowOf(context.getSystemService(android.app.NotificationManager.class));
            BraveSiteTracker.observe(context,"example.com",now-30_000);
            PhoneRuntime.refresh(context,false);
            assertNull(manager.getNotification(101));
            BraveSiteTracker.observe(context,"example.com",now);
            var card=manager.getNotification(101);
            assertNotNull("First fresh address must restore the website notification",card);
            assertTrue(card.extras.getBoolean(android.app.Notification.EXTRA_SHOW_CHRONOMETER));
            assertEquals(0,PhoneShared.localUsed(s,rule,now));
            window.set(null,BraveSiteService.Window.SYSTEM_PANEL);
            PhoneRuntime.refresh(context,false);
            card=manager.getNotification(101);
            assertNotNull(card);
            assertFalse(card.extras.getBoolean(android.app.Notification.EXTRA_SHOW_CHRONOMETER));
            window.set(null,BraveSiteService.Window.OTHER);
            BraveSiteTracker.observe(context,"",now+1);
            PhoneRuntime.refresh(context,false);
            assertNull(manager.getNotification(101));
        } finally {window.set(null,BraveSiteService.Window.OTHER);}
    }

    @Test public void notificationShadeKeepsTheWebsiteCardPausedThenResumes() throws Exception {
        long now=System.currentTimeMillis();
        try(PhoneStore s=new PhoneStore(context)){
            var rule=importRule(s,members(),0,3600,0,now);
            Settings.Secure.putString(context.getContentResolver(),Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES,
                    new ComponentName(context,BraveSiteService.class).flattenToString());
            s.put("enabled","true");
            var manager=Shadows.shadowOf(context.getSystemService(android.app.NotificationManager.class));
            var result=new PhoneRules.Result(false,false,0,now+60000,false);
            var view=new PhoneRuntime.BudgetView(rule,23_000,result);
            var state=new PhoneRuntime.State(new JSONObject(),new JSONObject(),java.util.List.of(view),new JSONArray(),0,
                    now+60000,PhoneRuntime.Decision.clear(BraveSiteTracker.PACKAGE));
            PhoneNotifications.budget(context,s,state,BraveSiteTracker.PACKAGE,false,"example.com",now,false);
            assertTrue(manager.getNotification(101).extras.getBoolean(android.app.Notification.EXTRA_SHOW_CHRONOMETER));
            PhoneNotifications.budget(context,s,state,"",false,"",now+3000,true);
            var card=manager.getNotification(101);
            assertNotNull(card);
            assertFalse(card.extras.getBoolean(android.app.Notification.EXTRA_SHOW_CHRONOMETER));
            assertTrue(card.extras.getString(android.app.Notification.EXTRA_TEXT).contains("0:59:37"));
            PhoneNotifications.budget(context,s,state,BraveSiteTracker.PACKAGE,false,"example.com",now+6000,false);
            assertTrue(manager.getNotification(101).extras.getBoolean(android.app.Notification.EXTRA_SHOW_CHRONOMETER));
            PhoneNotifications.budget(context,s,state,"com.unrelated.app",false,"",now+7000,false);
            assertNull(manager.getNotification(101));
            PhoneNotifications.budget(context,s,state,"",false,"",now+8000,true);
            assertNull(manager.getNotification(101));
        }
    }

    @Test public void optInSharesOnlyCurrentConfiguredDailyTotalsAndCanBeRevoked() throws Exception {
        long now=LocalDate.now().atTime(12,0).atZone(ZoneId.systemDefault()).toInstant().toEpochMilli();
        try(PhoneStore s=new PhoneStore(context)) {
            importRule(s,members(),0,3600,0,now);
            BraveSiteTracker.record(s,"example.com",now,now+6000);
            BraveSiteTracker.record(s,"unconfigured.example",now+6000,now+11000);
            assertFalse(s.snapshot(CODE).getJSONArray("activity").toString().contains("example.com"));
            BraveSiteTracker.setSharesDailyTotals(s,CODE,true);
            assertFalse(BraveSiteTracker.sharesDailyTotals(s,"2".repeat(32)));
            JSONObject shared=s.snapshot(CODE);
            JSONArray activity=shared.getJSONArray("activity");
            assertEquals(1,activity.length());assertEquals(5,activity.getJSONArray(0).length());
            assertEquals("site",activity.getJSONArray(0).getString(1));
            assertEquals("example.com",activity.getJSONArray(0).getString(2));
            assertEquals(6,activity.getJSONArray(0).getDouble(4),0);
            assertFalse(shared.has("_localBrave"));
            assertFalse(shared.getJSONObject("sessions").toString().contains("example.com"));
            writeSharedFixture("brave-totals-phone-export.json",s,shared);
            BraveSiteTracker.setSharesDailyTotals(s,CODE,false);
            var disabled=s.snapshot(CODE);
            assertEquals(0,disabled.getJSONArray("activity").length());
            writeSharedFixture("brave-totals-phone-disabled.json",s,disabled);
            assertTrue(s.localSnapshot(CODE).getJSONArray("activity").toString().contains("example.com"));
            BraveSiteTracker.setSharesDailyTotals(s,CODE,true);
            PhoneCompanion.clear(s);
            assertFalse(BraveSiteTracker.sharesDailyTotals(s,CODE));
        }
    }

    private static void writeSharedFixture(String name,PhoneStore store,JSONObject snapshot) throws Exception {
        String revision=Long.toString(snapshot.getLong("revision"));
        var entry=new JSONObject().put("device",store.device()).put("revision",revision)
                .put("payload",SyncCrypto.seal(snapshot.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8),
                        CODE,store.device(),revision));
        java.nio.file.Files.write(java.nio.file.Path.of(System.getProperty("keepImprovingReports"),name),
                new JSONObject().put("code",CODE).put("entry",entry).toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));
    }

    @Test public void separateStudioMembershipSurvivesReopeningAndCorrectsSharedTimeAndSessions() throws Exception {
        long now=LocalDate.now().atTime(12,0).atZone(ZoneId.systemDefault()).toInstant().toEpochMilli();
        String root="youtube.com", child="studio.youtube.com", stats="e".repeat(32), both="d".repeat(32);
        var parent=new JSONObject(java.util.Map.of("kind","site","value",root));
        var studio=new JSONObject(java.util.Map.of("kind","site","value",child));
        var config=new JSONObject();
        for(String id:new String[]{ID,stats,both}){
            JSONArray members=new JSONArray();
            if(!id.equals(stats))members.put(parent);
            if(!id.equals(ID))members.put(studio);
            var budget=PhoneSharedTest.budget(PhoneSharedTest.scope("all","")).put("members",members);
            config.put(id,PhoneSharedTest.record("budget",budget,1));
        }
        try(PhoneStore s=new PhoneStore(context)){
            PhoneShared.merge(s,PhoneSharedTest.incoming(s,config,new JSONArray()),CODE);
            assertEquals(root,BraveSiteTracker.selectedDomain(s,"m."+root));
            assertEquals(child,BraveSiteTracker.selectedDomain(s,"beta."+child));
            BraveSiteTracker.record(s,root,now,now+3000);
            BraveSiteTracker.record(s,child,now+3000,now+10000);
        }
        try(PhoneStore s=new PhoneStore(context)){
            JSONArray rules=s.rules("budget");
            assertEquals(3,rules.length());
            for(int i=0;i<rules.length();i++){
                JSONObject r=rules.getJSONObject(i);
                String id=r.getString("_shared");
                assertEquals(!id.equals(ID),BraveSiteTracker.matches(r,child));
                assertEquals(id.equals(ID)?"":child,BraveSiteTracker.matchingSite(s,r,"beta."+child));
                assertEquals(id.equals(ID)?3000:id.equals(stats)?7000:10000,PhoneShared.used(s,r,now));
                assertEquals(id.equals(both)?2:1,PhoneShared.sessions(s,r,now));
            }
            JSONArray shared=s.snapshot(CODE).getJSONObject("scoped_rules_v2").getJSONArray("usage");
            for(int i=0;i<shared.length();i++){
                JSONArray row=shared.getJSONArray(i);String id=row.getString(0);
                assertEquals(id.equals(ID)?3:id.equals(stats)?7:10,row.getDouble(3),0);
            }
            assertEquals(3,shared.length());
        }
    }

    @Test public void capturesOnlyConfiguredHostAndKeepsDomainOutOfSync() throws Exception {
        long now=System.currentTimeMillis()-30_000;
        try(PhoneStore s=new PhoneStore(context)){
            JSONObject rule=importRule(s,members(),0,30,7,now);
            assertEquals(1,rule.getJSONArray("_braveSites").length());
            assertEquals("example.com",rule.getJSONArray("_braveSites").getString(0));
            assertEquals("example.com",BraveSiteTracker.selectedDomain(s,"example.com"));
            assertEquals("example.com",BraveSiteTracker.selectedDomain(s,"m.example.com"));
            assertEquals("",BraveSiteTracker.selectedDomain(s,"badexample.com"));
            assertEquals("",BraveSiteTracker.selectedDomain(s,"example.com.unrelated.org"));
            assertFalse(BraveSiteTracker.active(context,s));
            Settings.Secure.putString(context.getContentResolver(),Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES,
                    new ComponentName(context,BraveSiteService.class).flattenToString());
            s.put("enabled","true");
            BraveSiteTracker.observe(context,"secret.invalid",now);
            BraveSiteTracker.observe(context,"www.example.com",now+5000);
            BraveSiteTracker.observe(context,"m.example.com",now+10000);
            BraveSiteTracker.observe(context,"secret.invalid",now+14000);
            BraveSiteTracker.observe(context,"",now+20000);
            assertEquals(9000,PhoneShared.localUsed(s,rule,now+20000));
            assertEquals(16000,PhoneShared.used(s,rule,now+20000));
            assertEquals(1,PhoneShared.sessions(s,rule,now+20000));
            assertEquals("",BraveSiteTracker.current(s,now+20000));
            JSONObject wire=s.snapshot(CODE);
            JSONArray sent=wire.getJSONObject("scoped_rules_v2").getJSONArray("usage");
            assertEquals(1,sent.length());
            assertEquals(9,sent.getJSONArray(0).getDouble(3),0);
            assertFalse(wire.getJSONArray("activity").toString().contains("example.com"));
            assertFalse(wire.toString().contains("secret.invalid"));
            JSONObject local=s.localSnapshot(CODE);
            assertEquals(9,Statistics.rows(local,"websites").get(0).seconds(),0);
            assertFalse(local.toString().contains("secret.invalid"));
            assertFalse(local.toString().contains("m.example.com"));
        }
    }

    @Test public void coverageAndRenewalRemainAccurateAndMixedRuleDoesNotDoubleCount() throws Exception {
        ZoneId zone=ZoneId.systemDefault();
        long start=LocalDate.now().atTime(11,59,50).atZone(zone).toInstant().toEpochMilli();
        try(PhoneStore s=new PhoneStore(context)){
            JSONObject rule=importRule(s,members(),720,4,0,start);
            s.getWritableDatabase().execSQL("INSERT INTO coverage VALUES ('test',?,?,?)",
                    new Object[]{BraveSiteTracker.PACKAGE,start+8000,start+12000});
            BraveSiteTracker.record(s,"example.com",start,start+20000);
            assertEquals(8000,PhoneShared.localUsed(s,rule,start+1000));
            assertEquals(8000,PhoneShared.localUsed(s,rule,start+18000));
            assertEquals(1,PhoneShared.sessions(s,rule,start+18000));
            var reached=PhoneRules.evaluate(rule,new JSONObject(),PhoneShared.used(s,rule,start+18000),
                    start+18000,720,zone,true,new java.util.ArrayList<>());
            assertTrue(reached.blocked());
            rule.put("apps",new JSONArray().put(BraveSiteTracker.PACKAGE));
            assertEquals(0,BraveSiteTracker.budgetMillis(s,rule,PhoneRules.day(start+18000,720,zone),720));
            assertEquals(0,BraveSiteTracker.budgetSessions(s,rule,PhoneRules.day(start+18000,720,zone),720));
        }
    }

    @org.robolectric.annotation.Implements(value=ShieldService.class,isInAndroidSdk=false)
    public static class BraveForeground {
        @org.robolectric.annotation.Implementation protected static boolean connected(){return true;}
        @org.robolectric.annotation.Implementation protected static String foregroundPackage(){return BraveSiteTracker.PACKAGE;}
        @org.robolectric.annotation.Implementation protected static String coveredPackage(){return "";}
    }

    @Test @Config(shadows={BraveForeground.class,PhoneSharedTest.Usage.class})
    public void liveBudgetDecisionOnlyBlocksTheConfiguredWebsite() throws Exception {
        long now=System.currentTimeMillis()-7000;
        try(PhoneStore s=new PhoneStore(context)){
            importRule(s,members(),0,3,0,now);
            s.put("enabled","true");
            assertFalse(PhoneRuntime.refresh(context,false).decision().blocked());
            Settings.Secure.putString(context.getContentResolver(),Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES,
                    new ComponentName(context,BraveSiteService.class).flattenToString());
            BraveSiteTracker.observe(context,"example.com",now);
            BraveSiteTracker.observe(context,"example.com",now+5000);
            assertTrue(PhoneRuntime.refresh(context,false).decision().blocked());
            BraveSiteTracker.observe(context,"other.com",now+6000);
            assertFalse(PhoneRuntime.refresh(context,false).decision().blocked());
        }
    }

    @Test public void keepsIndependentlyMeasuredWebsitesWhenAndroidBraveIsMissingOrShorter() throws Exception {
        long now=System.currentTimeMillis()-20_000;
        try(PhoneStore s=new PhoneStore(context)){
            importRule(s,members(),0,30,0,now);
            String day=PhoneRuntime.day(s,now);
            BraveSiteTracker.record(s,"example.com",now,now+6000);
            BraveSiteTracker.setSharesDailyTotals(s,CODE,true);
            for(long appMillis:new long[]{0,3000,9000}){
                if(appMillis>0)s.add(new UsageLedger.Slice(day,BraveSiteTracker.PACKAGE,appMillis==9000?6000:3000),"Brave",false);
                for(JSONObject snapshot:new JSONObject[]{s.localSnapshot(CODE),s.snapshot(CODE)}){
                    assertEquals(6,Statistics.rows(snapshot,"all").stream().filter(r->r.kind().equals("site")).mapToDouble(Statistics.Row::seconds).sum(),0);
                    assertEquals(Math.max(6,appMillis/1000),Statistics.rows(snapshot,"all").stream().mapToDouble(Statistics.Row::seconds).sum(),0);
                    assertEquals(appMillis/1000,Statistics.rows(snapshot,"apps").stream().mapToDouble(Statistics.Row::seconds).sum(),0);
                }
            }
        }
    }

    @Test public void doesNotInventTimeAcrossServiceGapOrAddToBrowserTotal() throws Exception {
        long now=System.currentTimeMillis()-35_000;
        try(PhoneStore s=new PhoneStore(context)){
            JSONObject rule=importRule(s,members(),0,30,0,now);
            Settings.Secure.putString(context.getContentResolver(),Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES,
                    new ComponentName(context,BraveSiteService.class).flattenToString());
            s.put("enabled","true");
            BraveSiteTracker.observe(context,"example.com",now);
            BraveSiteTracker.observe(context,"example.com",now+20000);
            BraveSiteTracker.observe(context,"",now+25000);
            assertEquals(5000,PhoneShared.localUsed(s,rule,now+25000));
            s.add(new UsageLedger.Slice(PhoneRuntime.day(s,now),BraveSiteTracker.PACKAGE,13000),"Brave",false);
            JSONObject local=s.localSnapshot(CODE);
            assertEquals(13,Statistics.rows(local,"all").stream().mapToDouble(Statistics.Row::seconds).sum(),0);
            assertEquals(5,Statistics.rows(local,"websites").stream().mapToDouble(Statistics.Row::seconds).sum(),0);
        }
    }
}
