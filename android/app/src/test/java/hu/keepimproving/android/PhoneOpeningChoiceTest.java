package hu.keepimproving.android;

import android.content.Context;
import java.time.*;
import java.util.ArrayList;
import org.json.*;
import org.junit.*;
import org.junit.runner.RunWith;
import org.robolectric.*;
import org.robolectric.annotation.Config;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class) @Config(sdk=35)
public class PhoneOpeningChoiceTest {
    private static final String APP="com.test.reader", SITE="example.com";
    private static final long NOW=Instant.parse("2026-12-08T12:00:00Z").toEpochMilli();
    private static final String DAY=PhoneRules.day(NOW,0,ZoneId.systemDefault());
    private static JSONObject option(String id,Object limit,boolean count)throws Exception{
        return new JSONObject().put("id",id).put("label",id).put("limit",limit).put("count_time",count);
    }
    private static JSONObject plan(String allocation,int remember)throws Exception{
        JSONObject spec=new JSONObject().put("question","Why now?").put("allocation",allocation).put("remember_minutes",remember)
            .put("options",new JSONArray().put(option("work",JSONObject.NULL,false)).put(option("checking",1,true)));
        SharedPlanTest helper=new SharedPlanTest();
        JSONObject plan=helper.plan();
        plan.getJSONArray("steps").put(helper.step("why","cover",1).put("time_mode","sessions").put("session_choice",spec));
        return plan;
    }
    private static JSONObject budget(JSONObject plan)throws Exception{
        JSONObject b=PhoneRules.budget().put("name","Test work").put("limit",false)
            .put("apps",new JSONArray().put(APP)).put("_braveSites",new JSONArray().put(SITE));
        SharedPlan.apply(b,new JSONObject().put("plan",plan));return b;
    }
    private static long remaining(PhoneOpeningChoice.Question q,String id){
        return q.options().stream().filter(o->o.id().equals(id)).findFirst().orElseThrow().remaining();
    }
    private static PhoneOpeningChoice.Question opening(PhoneStore s,JSONObject b,String pkg,String host,long now,boolean duringBreak){
        PhoneOpeningChoice.begin(pkg,host,false);
        PhoneOpeningChoice.consider(s,b,pkg,false,host,DAY,now,duringBreak);
        return PhoneOpeningChoice.pending();
    }
    @Before @After public void reset(){PhoneOpeningChoice.begin("","",false);}
    @Test public void returnBeforeWorkerRunsExpiresOnlyAnUnrememberedOrExpiredAnswer()throws Exception{
        try(PhoneStore s=new PhoneStore(RuntimeEnvironment.getApplication())){
            for(int remember:new int[]{0,1}){
                JSONObject rule=budget(plan("activity",remember));
                PhoneOpeningChoice.begin(APP,"",false,10);
                PhoneOpeningChoice.consider(s,rule,APP,false,"",DAY,NOW,false);
                var first=PhoneOpeningChoice.pending();assertTrue(PhoneOpeningChoice.accept(s,first,"checking",NOW));
                // Home and the return both happened while the worker was busy. It only sees APP.
                PhoneOpeningChoice.begin(APP,"",false,12);
                PhoneOpeningChoice.consider(s,rule,APP,false,"",DAY,NOW+1,false);
                if(remember==0)assertNotNull(PhoneOpeningChoice.pending());else assertNull(PhoneOpeningChoice.pending());
                PhoneOpeningChoice.begin(APP,"",false,14);
                PhoneOpeningChoice.consider(s,rule,APP,false,"",DAY,NOW+60_001,false);
                var next=PhoneOpeningChoice.pending();assertNotNull(next);assertNotEquals(first.visit(),next.visit());
                assertEquals(0,remaining(next,"checking"));assertFalse(PhoneOpeningChoice.accept(s,first,"work",NOW+60_001));
            }
        }
    }

    @Test public void windowEventCoversBeforeWorkerFinishesAndKeepsTheSameWindowForTheQuestion()throws Exception{
        var controller=Robolectric.buildService(ShieldService.class).create();
        ShieldService service=controller.get();
        var workerGate=new java.util.concurrent.CountDownLatch(1);
        try(PhoneStore store=new PhoneStore(service)){
            JSONObject rule=budget(plan("activity",0));store.saveRule("budget",rule);store.put("enabled","true");
            service.onServiceConnected();
            CollectionJob.WORK.submit(()->{}).get(15,java.util.concurrent.TimeUnit.SECONDS);
            Shadows.shadowOf(android.os.Looper.getMainLooper()).idle();
            CollectionJob.WORK.execute(()->{try{workerGate.await(15,java.util.concurrent.TimeUnit.SECONDS);}catch(InterruptedException e){Thread.currentThread().interrupt();}});
            window(service,APP);
            android.view.View guard=org.robolectric.util.ReflectionHelpers.getField(service,"overlay");
            assertNotNull(guard);assertEquals(APP,ShieldService.coveredPackage());
            long coveredAt=System.currentTimeMillis();
            assertEquals(0,CoverageLedger.visible(store.coverage(APP,coveredAt,coveredAt+10),coveredAt,coveredAt+10));
            assertEquals(0,((android.view.WindowManager.LayoutParams)guard.getLayoutParams()).flags & android.view.WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE);
            long firstVisit=ShieldService.visitNumber();window(service,APP);assertEquals(firstVisit,ShieldService.visitNumber());
            window(service,"com.android.settings");assertEquals("",ShieldService.coveredPackage());
            window(service,APP);assertTrue(ShieldService.visitNumber()>firstVisit);
            android.view.View currentGuard=org.robolectric.util.ReflectionHelpers.getField(service,"overlay");assertNotNull(currentGuard);
            workerGate.countDown();
            for(int i=0;i<4;i++){
                CollectionJob.WORK.submit(()->{}).get(15,java.util.concurrent.TimeUnit.SECONDS);
                Shadows.shadowOf(android.os.Looper.getMainLooper()).idle();
            }
            assertNotNull(PhoneOpeningChoice.pending());assertSame(currentGuard,org.robolectric.util.ReflectionHelpers.getField(service,"overlay"));
            String signature=org.robolectric.util.ReflectionHelpers.getField(service,"signature");assertTrue(signature.startsWith("opening:"));
            assertEquals(0,android.database.DatabaseUtils.longForQuery(store.getReadableDatabase(),"SELECT count(*) FROM phone_opening_answers",null));
        }finally{
            workerGate.countDown();controller.destroy();CollectionJob.WORK.submit(()->{}).get(15,java.util.concurrent.TimeUnit.SECONDS);
        }
    }
    private static void window(ShieldService service,String pkg){
        var event=android.view.accessibility.AccessibilityEvent.obtain(android.view.accessibility.AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED);
        event.setPackageName(pkg);service.onAccessibilityEvent(event);event.recycle();
    }
    @Test public void positiveUsageCoverLetsOnlyUnmeteredWorkContinueOnBrave() throws Exception {
        JSONObject p=plan("shared",0);
        SharedPlanTest helper=new SharedPlanTest();
        p.getJSONArray("steps").put(helper.step("ten", "cover",600).put("time_mode","usage"));
        JSONObject b=budget(p);
        var due=PhoneRules.evaluate(b,new JSONObject(),600000,NOW,0,ZoneId.systemDefault(),true,new ArrayList<>());
        assertTrue(due.blocked());assertTrue(due.usageCover());assertFalse(due.pause());
        try(PhoneStore s=new PhoneStore(RuntimeEnvironment.getApplication())){
            String pkg=BraveSiteTracker.PACKAGE;
            PhoneOpeningChoice.begin(pkg,SITE,false);
            assertFalse(PhoneOpeningChoice.consider(s,b,pkg,false,SITE,DAY,NOW,true,true));
            var question=PhoneOpeningChoice.pending();assertNotNull(question);
            assertFalse(PhoneOpeningChoice.accept(s,question,"checking",NOW));
            assertTrue(question.options().stream().anyMatch(o->o.id().equals("checking")&&o.timeUsed()));
            assertTrue(PhoneOpeningChoice.accept(s,question,"work",NOW));
            PhoneOpeningChoice.begin(pkg,SITE,false);
            assertTrue(PhoneOpeningChoice.consider(s,b,pkg,false,SITE,DAY,NOW+1,true,true));
            assertNull(PhoneOpeningChoice.pending());
        }
        p.getJSONArray("steps").put(helper.step("zero", "cover",0).put("time_mode","usage"));
        assertFalse(PhoneRules.evaluate(budget(p),new JSONObject(),600000,NOW,0,ZoneId.systemDefault(),true,new ArrayList<>()).usageCover());
    }
    @org.robolectric.annotation.Implements(value=ShieldService.class,isInAndroidSdk=false)
    public static class NativeForeground{
        @org.robolectric.annotation.Implementation protected static boolean connected(){return true;}
        @org.robolectric.annotation.Implementation protected static String foregroundPackage(){return APP;}
        @org.robolectric.annotation.Implementation protected static String coveredPackage(){return "";}
    }

    @Test @Config(shadows={NativeForeground.class,PhoneSharedTest.Usage.class})
    public void nativeAppAtTimeLimitStillShowsItsRemainingOpeningsAndFreeWorkOption()throws Exception{
        Context context=RuntimeEnvironment.getApplication();long now=System.currentTimeMillis();
        JSONObject p=plan("activity",0);
        p.getJSONArray("steps").getJSONObject(0).getJSONObject("session_choice").getJSONArray("options").getJSONObject(1).put("limit",4);
        p.getJSONArray("steps").put(new SharedPlanTest().step("ten","cover",600).put("time_mode","usage"));
        JSONObject b=budget(p);b.remove("_braveSites");
        try(PhoneStore s=new PhoneStore(context)){
            s.put("enabled","true");s.saveRule("budget",b);
            String day=PhoneRuntime.day(s,now);
            PhoneOpeningChoice.begin(APP,"",false);
            PhoneOpeningChoice.consider(s,b,APP,false,"",day,now-600000,false);
            assertTrue(PhoneOpeningChoice.accept(s,PhoneOpeningChoice.pending(),"checking",now-600000));
            PhoneOpeningChoice.begin("","",false);
            s.add(new UsageLedger.Slice(day,APP,605000),"Reader",false);
            var state=PhoneRuntime.refresh(context,false);
            assertFalse(state.decision().blocked());var question=PhoneOpeningChoice.pending();assertNotNull(question);
            var checking=question.options().stream().filter(o->o.id().equals("checking")).findFirst().orElseThrow();
            assertEquals(3,checking.remaining());assertTrue(checking.timeUsed());assertFalse(checking.allowed());
            assertTrue(PhoneOpeningChoice.accept(s,question,"work",now));
            assertFalse(PhoneRuntime.refresh(context,false).decision().blocked());
        }
    }

    @Test public void importedQuestionRoundTripsAndIsNeverAPlainSessionRestriction()throws Exception{
        JSONObject p=plan("shared",0), b=budget(p); SharedPlan.validate(p);PhoneRules.validate(b,false);
        assertFalse(PhoneRules.sessionSteps(b));assertFalse(PhoneRules.evaluate(b,new JSONObject(),1000000,20,NOW,0,ZoneId.systemDefault(),true,new ArrayList<>()).blocked());
        assertEquals(p.toString(),SharedPlan.export(b).toString());
        b.getJSONArray("steps").getJSONObject(0).getJSONObject("session_choice").put("question","Edited on Android");
        JSONObject edited=SharedPlan.export(b);SharedPlan.validate(edited);
        assertEquals("why",edited.getJSONArray("steps").getJSONObject(0).getString("id"));
        assertEquals("Edited on Android",edited.getJSONArray("steps").getJSONObject(0).getJSONObject("session_choice").getString("question"));
    }
    @Test public void pooledAndPerItemAllowancesAcrossNativeAppAndBrave()throws Exception{
        try(PhoneStore s=new PhoneStore(RuntimeEnvironment.getApplication())){
            for(String allocation:new String[]{"shared","activity"}){
                reset();JSONObject b=budget(plan(allocation,0));
                var app=opening(s,b,APP,"",NOW,false);assertEquals("app:"+APP,app.subject());assertEquals(1,remaining(app,"checking"));
                assertTrue(PhoneOpeningChoice.accept(s,app,"checking",NOW));assertFalse(PhoneOpeningChoice.accept(s,app,"checking",NOW));
                assertNull(opening(s,b,APP,"",NOW+1,false));
                var site=opening(s,b,BraveSiteTracker.PACKAGE,"m."+SITE,NOW+1000,false);
                assertEquals("site:"+SITE,site.subject());assertEquals(allocation.equals("shared")?0:1,remaining(site,"checking"));assertEquals(-1,remaining(site,"work"));
                assertNull(opening(s,b,BraveSiteTracker.PACKAGE,"not-example.com",NOW+2000,false));
            }
        }
    }
    @Test public void rememberedChoiceDoesNotConsumeAnotherOpeningAndDoesNotExtendGrace()throws Exception{
        try(PhoneStore s=new PhoneStore(RuntimeEnvironment.getApplication())){
            JSONObject b=budget(plan("activity",2));
            assertTrue(PhoneOpeningChoice.accept(s,opening(s,b,APP,"",NOW,false),"checking",NOW));
            reset();assertNull(opening(s,b,APP,"",NOW+60_000,false));
            reset();var next=opening(s,b,APP,"",NOW+120_000,false);assertNotNull(next);assertEquals(0,remaining(next,"checking"));
        }
    }
    @Test public void nonCountingAnswerDoesNotChargeNativeOrSiteBudgetAndRawStatsRemain()throws Exception{
        try(PhoneStore s=new PhoneStore(RuntimeEnvironment.getApplication())){
            JSONObject b=budget(plan("shared",0));s.saveRule("budget",b);
            var app=opening(s,b,APP,"",NOW,false);assertTrue(PhoneOpeningChoice.accept(s,app,"work",NOW+1000));
            assertNull(opening(s,b,APP,"",NOW+1001,false));
            var slice=new UsageLedger.Slice(DAY,APP,4000); // credit tests below pass real timestamp
            assertEquals(NOW+1000,PhoneOpeningChoice.freeStart(b.optString("id"),APP,false,NOW,NOW+4000));
            PhoneOpeningChoice.nativeFree(s,b,APP,DAY,java.util.List.of(new CoverageLedger.Interval(NOW,NOW+4000)));
            s.add(slice,"Test",false);assertEquals(4000,s.used(b,DAY));assertEquals(1000,PhoneShared.localUsed(s,b,NOW+4000));
            var site=opening(s,b,BraveSiteTracker.PACKAGE,SITE,NOW+5000,true);
            assertTrue(site.options().stream().filter(o->o.id().equals("checking")).findFirst().orElseThrow().locked());
            assertTrue(PhoneOpeningChoice.accept(s,site,"work",NOW+6000));
            assertNull(opening(s,b,BraveSiteTracker.PACKAGE,SITE,NOW+6001,true));
            BraveSiteTracker.record(s,SITE,NOW+5000,NOW+9000);
            assertEquals(1000,BraveSiteTracker.budgetMillis(s,b,DAY,0));
            assertEquals(4000,android.database.DatabaseUtils.longForQuery(s.getReadableDatabase(),"SELECT SUM(finish-start) FROM brave_sites",null));
        }
    }
    @Test public void facebookAppAndWebsiteSpendOneSharedActivityAllowance()throws Exception{
        String code="a".repeat(32),shared="d".repeat(32),pkg="com.facebook.katana",host="facebook.com";
        try(PhoneStore s=new PhoneStore(RuntimeEnvironment.getApplication())){
            String connection=PhoneShared.connection(code);s.put("shared_connection",connection);
            JSONObject scope=new JSONObject().put("mode","all").put("connection",connection).put("accounting","shared");
            JSONObject rule=budget(plan("activity",0)).put("_shared",shared).put("devices",scope).put("renewal",0)
                .put("apps",new JSONArray().put(pkg).put("com.instagram.android").put("com.facebook.appmanager"))
                .put("_braveSites",new JSONArray().put(host).put("business.facebook.com").put("instagram.com"));
            rule.getJSONArray("steps").getJSONObject(0).getJSONObject("session_choice").getJSONArray("options").getJSONObject(1).put("limit",4);
            s.getWritableDatabase().execSQL("INSERT INTO rules VALUES (?,?,?)",new Object[]{"budget",rule.getString("id"),rule.toString()});
            var before=opening(s,rule,pkg,"",NOW,false);
            assertTrue(PhoneOpeningChoice.accept(s,before,"checking",NOW));
            var web=opening(s,rule,BraveSiteTracker.PACKAGE,"m."+host,NOW+1,false);
            assertEquals(3,remaining(web,"checking"));
            assertTrue(PhoneOpeningChoice.accept(s,web,"checking",NOW+1));
            JSONArray exported=SharedOpeningCounts.snapshot(s,NOW);
            assertEquals(2,exported.length());SharedOpeningCounts.validate(exported);
            var nativeQuestion=opening(s,rule,pkg,"",NOW+2,false);
            assertEquals(2,remaining(nativeQuestion,"checking"));
            JSONArray count=new JSONArray().put(shared).put("why").put(DAY).put(0).put("checking")
                .put(SharedOpeningCounts.subjectKey("site:"+host)).put(2);
            JSONObject pc=new JSONObject().put("device","b".repeat(32)).put(SharedOpeningCounts.FIELD,new JSONArray().put(count));
            SharedOpeningCounts.accept(s,pc,code);SharedOpeningCounts.accept(s,pc,code);
            assertFalse(PhoneOpeningChoice.accept(s,nativeQuestion,"checking",NOW+3));
            assertEquals(0,remaining(opening(s,rule,pkg,"",NOW+4,false),"checking"));
            assertEquals(4,remaining(opening(s,rule,BraveSiteTracker.PACKAGE,"business.facebook.com",NOW+5,false),"checking"));
            assertEquals(4,remaining(opening(s,rule,"com.instagram.android","",NOW+6,false),"checking"));
            assertEquals(4,remaining(opening(s,rule,"com.facebook.appmanager","",NOW+7,false),"checking"));
        }
    }

    @Test public void pcAndPhoneSpendTheSameConfiguredSiteAllowance()throws Exception{
        String code="a".repeat(32), connection=PhoneShared.connection(code), peer="b".repeat(32),
            outsider="c".repeat(32), shared="d".repeat(32), group="e".repeat(32);
        try(PhoneStore s=new PhoneStore(RuntimeEnvironment.getApplication())){
            s.put("shared_connection",connection);
            JSONObject scope=new JSONObject().put("mode","group").put("group",group).put("connection",connection).put("accounting","shared");
            JSONObject groupValue=new JSONObject().put("devices",new JSONArray().put(s.device()).put(peer));
            s.put("shared_records:"+connection,new JSONObject().put(group,new JSONObject().put("kind","group").put("value",groupValue)).toString());
            JSONObject b=budget(plan("activity",0)).put("_shared",shared).put("devices",scope).put("renewal",0);
            b.getJSONArray("steps").getJSONObject(0).getJSONObject("session_choice").getJSONArray("options").getJSONObject(1).put("limit",4);
            s.getWritableDatabase().execSQL("INSERT INTO rules VALUES (?,?,?)",new Object[]{"budget",b.getString("id"),b.toString()});
            var question=opening(s,b,BraveSiteTracker.PACKAGE,"m."+SITE,NOW,false);
            assertEquals(4,remaining(question,"checking"));
            JSONArray count=new JSONArray().put(shared).put("why").put(DAY).put(0).put("checking").put(SharedOpeningCounts.subjectKey("site:"+SITE)).put(1);
            JSONArray rows=new JSONArray().put(count);
            SharedOpeningCounts.validate(rows);
            JSONObject pc=new JSONObject().put("device",peer).put(SharedOpeningCounts.FIELD,rows);
            SharedOpeningCounts.accept(s,pc,code);SharedOpeningCounts.accept(s,pc,code);
            SharedOpeningCounts.accept(s,new JSONObject().put("device",outsider).put(SharedOpeningCounts.FIELD,rows),code);
            SharedOpeningCounts.accept(s,pc, "9".repeat(32));
            question=opening(s,b,BraveSiteTracker.PACKAGE,"m."+SITE,NOW,false);
            assertEquals(3,remaining(question,"checking"));
            assertTrue(PhoneOpeningChoice.accept(s,question,"checking",NOW));
            assertEquals(1,s.number("cloud_changes",0));
            assertEquals(4,remaining(opening(s,b,APP,"",NOW+1,false),"checking"));
            JSONArray exported=SharedOpeningCounts.snapshot(s,NOW);
            assertEquals(1,exported.length());assertEquals(count.toString(),exported.getJSONArray(0).toString());
            JSONObject full=s.localSnapshot("0".repeat(32)).put(SharedOpeningCounts.FIELD,exported).put("group",code);
            String revision=Long.toString(full.getLong("revision"));
            JSONObject entry=new JSONObject().put("device",s.device()).put("revision",revision).put("payload",
                SyncCrypto.seal(full.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8),code,s.device(),revision));
            java.nio.file.Files.write(new java.io.File(System.getProperty("keepImprovingReports","build"),"opening-counts-phone-export.json").toPath(),
                new JSONObject().put("code",code).put("entry",entry).toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));
            var stale=opening(s,b,BraveSiteTracker.PACKAGE,SITE,NOW+2,false);
            assertEquals(2,remaining(stale,"checking"));
            count.put(6,4);SharedOpeningCounts.accept(s,pc,code);
            assertFalse(PhoneOpeningChoice.accept(s,stale,"checking",NOW+2));
            assertEquals(0,remaining(opening(s,b,BraveSiteTracker.PACKAGE,SITE,NOW+3,false),"checking"));
            PhoneOpeningChoice.begin("","",false);
            PhoneOpeningChoice.begin(BraveSiteTracker.PACKAGE,SITE,false);
            PhoneOpeningChoice.consider(s,b,BraveSiteTracker.PACKAGE,false,SITE,LocalDate.parse(DAY).plusDays(1).toString(),NOW+86400000,false);
            assertEquals(4,remaining(PhoneOpeningChoice.pending(),"checking"));
        }
    }

    @Test public void upgradeFromNineKeepsPreviouslySpentAnswers()throws Exception{
        Context c=RuntimeEnvironment.getApplication();JSONObject b=budget(plan("activity",0));
        try(PhoneStore s=new PhoneStore(c)){
            assertTrue(PhoneOpeningChoice.accept(s,opening(s,b,APP,"",NOW,false),"checking",NOW));
            s.put("cloud_published_changes","7");
            var db=s.getWritableDatabase();
            db.execSQL("DROP TABLE shared_opening_counts");
            db.setVersion(9);
        }
        reset();
        try(PhoneStore s=new PhoneStore(c)){
            assertEquals(0,remaining(opening(s,b,APP,"",NOW+1,false),"checking"));
            assertEquals(-1,s.number("cloud_published_changes",-1));
            try(var cursor=s.getReadableDatabase().rawQuery("SELECT count(*) FROM shared_opening_counts",null)){
                assertTrue(cursor.moveToFirst());assertEquals(0,cursor.getInt(0));
            }
        }
    }

    @Test public void upgradeReprojectsPreviouslyStoredOpeningQuestion()throws Exception{
        Context c=RuntimeEnvironment.getApplication();JSONObject b=budget(plan("activity",2));
        String id=b.optString("id");
        b.put("steps",new JSONArray()).put("_sharedSteps",new JSONArray()); // Simulate v8 Android projection.
        try(PhoneStore s=new PhoneStore(c)){
            s.saveRule("budget",b);s.getWritableDatabase().setVersion(8);
        }
        try(PhoneStore s=new PhoneStore(c)){
            JSONObject upgraded=s.rules("budget").getJSONObject(0);
            assertEquals(id,upgraded.optString("id"));assertTrue(PhoneOpeningChoice.hasQuestion(upgraded));
            assertEquals("activity",upgraded.optJSONArray("steps").getJSONObject(0).getJSONObject("session_choice").getString("allocation"));
        }
    }
}
