package hu.keepimproving.android;
import org.junit.Test;
import static org.junit.Assert.*;
import org.json.*;
import java.time.*;
import java.util.*;
import java.nio.file.*;

public class SharedPlanTest {
    JSONObject plan()throws Exception{return new JSONObject().put("version",1).put("extension_minutes",0).put("close_confirmed",false).put("steps",new JSONArray());}
    JSONObject step(String id,String kind,int offset)throws Exception{return new JSONObject().put("id",id).put("kind",kind).put("offset",offset).put("time_mode","usage").put("sound",true).put("popup",true);}
    @Test public void breakSaveDoesNotChangeOtherPlatformsOrDailyTime()throws Exception{
        JSONObject plan=plan(),b=PhoneRules.budget();
        plan.getJSONArray("steps").put(step("pause","break",60).put("break_mode","cover").put("break_minutes",2)
            .put("targets",new JSONObject().put("site",new JSONObject().put("extension_minutes",2))
            .put("android",new JSONObject().put("extension_minutes",1))));
        SharedPlan.apply(b,new JSONObject().put("plan",plan));
        JSONObject pause=b.getJSONArray("steps").getJSONObject(0);
        assertEquals(1,pause.getInt("breakSave"));pause.put("breakSave",3);
        JSONObject out=SharedPlan.export(b);SharedPlan.validate(out);
        JSONObject targets=out.getJSONArray("steps").getJSONObject(0).getJSONObject("targets");
        assertEquals(2,targets.getJSONObject("site").getInt("extension_minutes"));
        assertEquals(3,targets.getJSONObject("android").getInt("extension_minutes"));
        assertEquals(0,out.getInt("extension_minutes"));
    }
    @Test public void importedWarningBreakAndRestrictionUseSharedThresholds()throws Exception{
        JSONObject p=plan();p.getJSONArray("steps").put(step("warning","notify",60)).put(step("pause","break",120).put("break_mode","cover").put("break_minutes",5)).put(step("limit","cover",600));
        SharedPlan.validate(p);JSONObject b=PhoneRules.budget().put("name","Shared").put("category","apps").put("minutes",60);SharedPlan.apply(b,new JSONObject().put("plan",p));PhoneRules.validate(b,false);
        JSONObject state=new JSONObject();List<PhoneRules.Notice> notices=new ArrayList<>();long now=LocalDate.of(2026,11,17).atTime(12,0).toInstant(ZoneOffset.UTC).toEpochMilli();
        assertFalse(PhoneRules.evaluate(b,state,59000,now,0,ZoneOffset.UTC,true,notices).blocked());assertTrue(notices.isEmpty());
        PhoneRules.evaluate(b,state,60000,now+1000,0,ZoneOffset.UTC,true,notices);assertEquals(1,notices.size());
        assertTrue(PhoneRules.evaluate(b,state,120000,now+2000,0,ZoneOffset.UTC,true,notices).pause());
        assertTrue(PhoneRules.evaluate(b,state,600000,now+400000,0,ZoneOffset.UTC,true,notices).blocked());
        assertEquals(p.toString(),SharedPlan.export(b).toString());
    }
    @Test public void changesRoundTripAndPreserveOtherPlatformOptions()throws Exception{
        JSONObject p=plan();JSONObject source=step("f".repeat(32),"break",90).put("break_mode","cover").put("break_minutes",5).put("targets",new JSONObject().put("site",new JSONObject().put("break_mode","redirect").put("redirect_url","https://example.com")));
        p.getJSONArray("steps").put(source);JSONObject b=PhoneRules.budget().put("name","Shared").put("category","apps");SharedPlan.apply(b,new JSONObject().put("plan",p));
        JSONObject s=b.getJSONArray("steps").getJSONObject(0);s.remove("seconds");s.put("minutes",2);JSONObject result=SharedPlan.export(b);SharedPlan.validate(result);
        assertEquals(120,result.getJSONArray("steps").getJSONObject(0).getInt("offset"));assertEquals(source.getJSONObject("targets").toString(),result.getJSONArray("steps").getJSONObject(0).getJSONObject("targets").toString());
        Files.write(Path.of(System.getProperty("keepImprovingReports"),"shared-plan-export.json"),result.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));
    }
    @Test public void disabledAndroidActionIsPreservedButDoesNotRun()throws Exception{
        JSONObject p=plan();p.getJSONArray("steps").put(step("a","cover",0).put("targets",new JSONObject().put("android",new JSONObject().put("enabled",false))));
        JSONObject b=PhoneRules.budget().put("name","Shared");SharedPlan.apply(b,new JSONObject().put("plan",p));assertEquals(0,b.getJSONArray("steps").length());assertEquals(p.toString(),SharedPlan.export(b).toString());
    }
    @Test public void phoneTimingEditKeepsDesktopBreakDurationAndWarningSound()throws Exception{
        JSONObject p=plan();
        p.getJSONArray("steps").put(step("pause","break",60).put("break_mode","cover").put("break_minutes",15)
            .put("targets",new JSONObject().put("android",new JSONObject().put("break_minutes",2))));
        p.getJSONArray("steps").put(step("warning","notify",60)
            .put("targets",new JSONObject().put("android",new JSONObject().put("sound",false))));
        JSONObject b=PhoneRules.budget();SharedPlan.apply(b,new JSONObject().put("plan",p));
        for(int i=0;i<2;i++)b.getJSONArray("steps").getJSONObject(i).put("seconds",90);
        JSONArray result=SharedPlan.export(b).getJSONArray("steps");
        assertEquals(15,result.getJSONObject(0).getInt("break_minutes"));
        assertTrue(result.getJSONObject(1).getBoolean("sound"));
        JSONObject pause=b.getJSONArray("steps").getJSONObject(0);
        pause.put("duration",3);
        JSONObject changed=SharedPlan.export(b).getJSONArray("steps").getJSONObject(0);
        assertEquals(15,changed.getInt("break_minutes"));
        assertEquals(3,changed.getJSONObject("targets").getJSONObject("android").getInt("break_minutes"));
        assertEquals(90,changed.getInt("offset"));
    }
    @Test public void newPhoneActionDoesNotAuthorizeClosingWindowsApps()throws Exception{
        JSONObject b=PhoneRules.budget().put("name","Phone");b.getJSONArray("steps").put(PhoneRules.step().put("kind","block"));JSONObject p=SharedPlan.export(b);SharedPlan.validate(p);
        assertEquals("cover",p.getJSONArray("steps").getJSONObject(0).getString("kind"));assertFalse(p.getBoolean("close_confirmed"));assertEquals(0,p.getInt("extension_minutes"));
    }
    @Test public void savedAndSyncedBreakEditsKeepActiveEndAndNextInterval()throws Exception{
        JSONObject p=plan();p.getJSONArray("steps").put(step("pause","break",60).put("break_mode","cover").put("break_minutes",1));
        JSONObject b=PhoneRules.budget().put("name","Shared");SharedPlan.apply(b,new JSONObject().put("plan",p));
        JSONObject state=new JSONObject();List<PhoneRules.Notice> notices=new ArrayList<>();long now=LocalDate.of(2026,11,17).atTime(12,0).toInstant(ZoneOffset.UTC).toEpochMilli();
        var active=PhoneRules.evaluate(b,state,60000,now,0,ZoneOffset.UTC,true,notices);assertTrue(active.pause());
        p.getJSONArray("steps").getJSONObject(0).put("break_minutes",2);SharedPlan.apply(b,new JSONObject().put("plan",p));
        assertEquals(active.until(),PhoneRules.evaluate(b,state,60000,now+1000,0,ZoneOffset.UTC,true,notices).until());
        assertFalse(PhoneRules.evaluate(b,state,60000,now+61000,0,ZoneOffset.UTC,true,notices).pause());
        p.getJSONArray("steps").getJSONObject(0).put("break_minutes",3);SharedPlan.apply(b,new JSONObject().put("plan",p));
        assertFalse(PhoneRules.evaluate(b,state,90000,now+62000,0,ZoneOffset.UTC,true,notices).pause());
        assertTrue(PhoneRules.evaluate(b,state,120000,now+63000,0,ZoneOffset.UTC,true,notices).pause());
    }
    @Test public void customPlanKeepsDormantEnforcementAndExactLimit()throws Exception{
        JSONObject b=PhoneRules.budget().put("name","Shared").put("seconds",90.5).put("minutes",2).put("block",true);
        SharedPlan.apply(b,new JSONObject().put("plan",plan()));assertTrue(b.getBoolean("block"));assertEquals(90500,PhoneRules.limit(b));assertEquals(5,b.getInt("allowance"));
        List<PhoneRules.Notice> notices=new ArrayList<>();assertFalse(PhoneRules.evaluate(b,new JSONObject(),100000,1800000000000L,0,ZoneOffset.UTC,true,notices).blocked());assertTrue(notices.isEmpty());
    }
}
