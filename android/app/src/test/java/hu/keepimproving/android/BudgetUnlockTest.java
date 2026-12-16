package hu.keepimproving.android;

import android.content.Context;
import org.junit.*;
import org.junit.runner.RunWith;
import static org.junit.Assert.*;
import org.robolectric.*;
import org.robolectric.annotation.*;
import org.json.*;
import java.util.*;
import java.time.*;

@RunWith(RobolectricTestRunner.class) @Config(sdk=35)
public class BudgetUnlockTest {
    static JSONObject gate()throws Exception{
        JSONArray members=new JSONArray()
                .put(BudgetMembers.member("android",BraveSiteTracker.PACKAGE))
                .put(BudgetMembers.member("site","study.example"));
        JSONObject work=new JSONObject().put("id","a".repeat(32)).put("kind","rounds").put("amount",1).put("members",new JSONArray());
        JSONObject time=new JSONObject().put("id","b".repeat(32)).put("kind","time").put("amount",2).put("members",members);
        return new JSONObject().put("mode","all").put("conditions",new JSONArray().put(work).put(time));
    }
    @Test public void upgradeFromPublicSchemaAddsOnlyTheMissingProgressLedger()throws Exception{
        Context context=RuntimeEnvironment.getApplication();
        String id;
        try(PhoneStore s=new PhoneStore(context)){
            JSONObject rule=PhoneRules.budget().put("name","Existing").put("category","games");
            id=rule.getString("id");s.saveRule("budget",rule);
            s.getWritableDatabase().execSQL("INSERT INTO focus_rounds VALUES ('2026-12-15','prior',1,123)");
            s.getWritableDatabase().execSQL("DROP TABLE unlock_progress");
            s.getWritableDatabase().setVersion(11);
        }
        try(PhoneStore s=new PhoneStore(context)){
            assertEquals(12,s.getReadableDatabase().getVersion());
            assertEquals(0,android.database.DatabaseUtils.longForQuery(s.getReadableDatabase(),"SELECT count(*) FROM unlock_progress",null));
            assertEquals(1,s.rounds("2026-12-15"));
            JSONObject rule=s.rules("budget").getJSONObject(0);
            assertEquals(id,rule.getString("id"));
            assertFalse(rule.has("unlock"));
        }
    }

    @Test public void totalCountsOverlapOnceAndExpiresAtRenewal()throws Exception{
        Context context=RuntimeEnvironment.getApplication();
        long now=LocalDate.of(2026,12,16).atTime(3,59,59).atZone(ZoneId.systemDefault()).toInstant().toEpochMilli();
        try(PhoneStore s=new PhoneStore(context)){
            JSONObject rule=PhoneRules.budget().put("name","Test").put("renewal",240).put("category","games").put("unlock",gate());
            s.saveRule("budget",rule);
            long start=now-300000;
            s.put("sessions_since",Long.toString(start));
            SessionCounts.record(s,BraveSiteTracker.PACKAGE,start,start+75000);
            BraveSiteTracker.record(s,"study.example",start,start+75000);
            JSONObject saved=s.rules("budget").getJSONObject(0);
            var values=BudgetUnlock.progress(s,saved,now,true);
            assertEquals(75d,values.get("b".repeat(32)),0.001);
            assertTrue(BudgetUnlock.pending(saved,values,true,Map.of()).contains("1/2 perc"));
            s.getWritableDatabase().execSQL("INSERT INTO focus_rounds VALUES (?,?,?,?)",new Object[]{"2026-12-16","test",1,now});
            values=BudgetUnlock.progress(s,saved,now,true);
            assertFalse(BudgetUnlock.pending(saved,values,false,Map.of()).isEmpty());
            saved.getJSONObject("unlock").put("mode","any");
            assertEquals("",BudgetUnlock.pending(saved,values,false,Map.of()));
            saved.getJSONObject("unlock").put("mode","all");
            SessionCounts.record(s,BraveSiteTracker.PACKAGE,start+80000,start+125000);
            assertEquals("",BudgetUnlock.pending(saved,BudgetUnlock.progress(s,saved,now,true),true,Map.of()));
            assertTrue(BudgetUnlock.progress(s,saved,now+1000,true).values().stream().allMatch(v->v==0));
        }
    }

    @Test public void sharedProgressIsNotReexportedAndCanBeRemoved()throws Exception{
        String id=PhoneSharedTest.RULE,code=PhoneSharedTest.CODE;
        try(PhoneStore s=new PhoneStore(RuntimeEnvironment.getApplication())){
            String day=PhoneRules.day(System.currentTimeMillis(),0,ZoneId.systemDefault());
            JSONObject budget=PhoneSharedTest.budget(PhoneSharedTest.scope("all",null));
            JSONObject record=PhoneSharedTest.record("budget",budget,10);
            JSONObject snapshot=PhoneSharedTest.incoming(s,new JSONObject().put(id,record),new JSONArray());
            snapshot.put("scoped_rules_v2",snapshot.getJSONObject("scoped_rules"));
            snapshot.put(UnlockSync.FIELD,new JSONObject().put(id,gate().put("mode","any")));
            snapshot.put(UnlockSync.TOTALS,new JSONArray().put(new JSONArray().put(id).put("a".repeat(32)).put(day).put(0).put(1)));
            PhoneShared.merge(s,snapshot,code);
            JSONObject saved=s.rules("budget").getJSONObject(0);
            assertEquals("",BudgetUnlock.pending(saved,BudgetUnlock.progress(s,saved,System.currentTimeMillis(),true),true,Map.of()));
            JSONObject out=s.snapshot(code);
            assertFalse(out.has(UnlockSync.TOTALS));
            assertTrue(out.getJSONObject(UnlockSync.FIELD).has(id));
            assertFalse(out.getJSONObject("scoped_rules_v2").getJSONObject("records").getJSONObject(id).getJSONObject("value").has("unlock"));
            saved.remove("unlock");s.saveRule("budget",saved);
            assertFalse(s.snapshot(code).getJSONObject(UnlockSync.FIELD).has(id));
        }
    }

    @Test public void amountFieldsRemainEditableBesideActionsInNarrowDialogs()throws Exception{
        try(var controller=Robolectric.buildActivity(MainActivity.class).setup()){
            MainActivity a=controller.get();
            for(String language:List.of("hu","en")){
                a.getSharedPreferences("ui",0).edit().putString("language",language).commit();
                JSONObject rule=PhoneRules.budget().put("name","Fixture").put("unlock",gate());
                PhoneEditor parent=new PhoneEditor(a,"budget",rule,"Test");
                UnlockEditor editor=new UnlockEditor(parent);editor.render();
                int width=a.dp(264);
                editor.body.measure(android.view.View.MeasureSpec.makeMeasureSpec(width,android.view.View.MeasureSpec.EXACTLY),
                        android.view.View.MeasureSpec.makeMeasureSpec(0,android.view.View.MeasureSpec.UNSPECIFIED));
                editor.body.layout(0,0,width,editor.body.getMeasuredHeight());
                int count=0;
                for(int i=0;i<editor.body.getChildCount();i++){
                    if(!(editor.body.getChildAt(i) instanceof android.widget.LinearLayout row)||
                            !(row.getChildAt(0) instanceof android.widget.EditText amount))continue;
                    assertTrue(amount.getWidth()>=a.dp(72));
                    assertTrue(row.getChildAt(row.getChildCount()-1).getRight()<=width);
                    amount.setText("3");
                    assertEquals(3,editor.conditions.getJSONObject(count++).getInt("amount"));
                }
                assertEquals(2,count);parent.clear();parent.dialog.dismiss();
            }
        }
    }

    @Test public void overlayUsesAppNamesAndReportsOnlyMissingConditions()throws Exception{
        Context context=RuntimeEnvironment.getApplication();
        JSONObject rule=PhoneRules.budget().put("unlock",gate());
        JSONArray members=BudgetUnlock.items(rule).getJSONObject(1).getJSONArray("members");
        members.getJSONObject(0).put("value",context.getPackageName());
        String label=context.getPackageManager().getApplicationLabel(context.getApplicationInfo()).toString();
        assertNotEquals(context.getPackageName(),label);
        var names=BudgetUnlock.overlayLabels(context,rule);
        assertEquals(label,names.get(context.getPackageName()));
        assertEquals(label+", study.example · 0/2 min",BudgetUnlock.pending(rule,Map.of("a".repeat(32),1d),false,names));
    }

    @Test public void rejectsUnknownModesAndInvalidThresholds()throws Exception{
        JSONObject rule=PhoneRules.budget().put("unlock",gate());
        BudgetUnlock.validate(rule);
        rule.getJSONObject("unlock").put("mode","unknown");
        assertThrows(IllegalArgumentException.class,()->BudgetUnlock.validate(rule));
        rule.put("unlock",gate());BudgetUnlock.items(rule).getJSONObject(0).put("amount",0);
        assertThrows(IllegalArgumentException.class,()->BudgetUnlock.validate(rule));
    }
}
