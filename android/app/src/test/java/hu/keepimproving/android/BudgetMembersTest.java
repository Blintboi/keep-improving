package hu.keepimproving.android;

import android.app.AlertDialog;
import android.view.*;
import android.widget.*;
import org.json.*;
import org.junit.*;
import org.junit.runner.RunWith;
import static org.junit.Assert.*;
import org.robolectric.*;
import org.robolectric.annotation.*;
import org.robolectric.shadows.ShadowAlertDialog;
import java.util.*;

@RunWith(RobolectricTestRunner.class) @Config(sdk=35)
public class BudgetMembersTest {
    static JSONObject member(String k,String v)throws Exception{return new JSONObject().put("kind",k).put("value",v);}
    static Set<String> keys(JSONArray entries)throws Exception{
        Set<String> out=new HashSet<>();
        for(int i=0;i<entries.length();i++){
            JSONObject m=entries.getJSONObject(i);
            assertTrue(out.add(m.getString("kind")+":"+m.getString("value")));
        }
        return out;
    }

    @Test public void websiteAloneIsARealBudgetTarget()throws Exception{
        try(PhoneStore s=new PhoneStore(RuntimeEnvironment.getApplication())){
            JSONObject r=PhoneRules.budget().put("name","Site").put("_braveSites",new JSONArray().put("studio.youtube.com"));
            s.saveRule("budget",r);
            assertEquals("studio.youtube.com",BraveSiteTracker.selectedDomain(s,"studio.youtube.com"));
            assertEquals("",BraveSiteTracker.selectedDomain(s,"youtube.com"));
            assertEquals(Set.of("site:studio.youtube.com"),keys(PhoneShared.portable(s,"budget",r,null).getJSONArray("members")));
        }
    }

    @Test public void openingPhoneEditorOffersMemberSelection()throws Exception{
        try(var controller=Robolectric.buildActivity(MainActivity.class).setup()){
            MainActivity a=controller.get();
            PhoneEditor.budget(a,PhoneEditor.newBudget());
            AlertDialog editor=ShadowAlertDialog.getLatestAlertDialog();
            Button choose=editor.getWindow().getDecorView().findViewWithTag("budget-members");
            assertNotNull("Member picker must be reachable from the phone budget editor",choose);
            choose.performClick();
            AlertDialog picker=ShadowAlertDialog.getLatestAlertDialog();
            assertNotSame(editor,picker);
            assertNotNull(picker.getWindow().getDecorView().findViewWithTag("member-search"));
            picker.cancel();editor.cancel();
        }
    }
    @Test public void sharedEditPreservesLegacyDraftAndExplicitRemovalSurvivesReopen()throws Exception{
        String id=PhoneSharedTest.RULE,code=PhoneSharedTest.CODE;
        JSONObject previous=PhoneSharedTest.budget(PhoneSharedTest.scope("all",null)).put("seconds",61)
                .put("members",new JSONArray().put(member("android","org.example.phone"))
                        .put(member("game","steam:123")).put(member("app","old.exe"))
                        .put(member("site","www.example.com")).put(member("category","sites")));
        try(PhoneStore s=new PhoneStore(RuntimeEnvironment.getApplication())){
            JSONObject snapshot=PhoneSharedTest.incoming(s,new JSONObject().put(id,PhoneSharedTest.record("budget",previous,10)),new JSONArray());
            PhoneShared.merge(s,snapshot,code);
            JSONObject rule=s.rules("budget").getJSONObject(0);
            rule.remove(BudgetMembers.OTHER);
            assertEquals(keys(previous.getJSONArray("members")),keys(PhoneShared.portable(s,"budget",rule,previous).getJSONArray("members")));
            JSONArray edit=new JSONArray().put(member("android","org.example.phone")).put(member("app","write.exe"))
                    .put(member("site","search.google.com")).put(member("game","title:abc"));
            BudgetMembers.apply(rule,edit);s.saveRule("budget",rule);
            JSONObject saved=s.rules("budget").getJSONObject(0);
            assertEquals(keys(edit),keys(BudgetMembers.read(saved,null)));
            assertEquals(61,saved.getInt("seconds"));
            assertEquals("search.google.com",BraveSiteTracker.selectedDomain(s,"search.google.com"));
            assertEquals("",BraveSiteTracker.selectedDomain(s,"example.com"));
            assertTrue(PhoneRules.matches(saved,"org.example.phone",false));
            assertFalse(PhoneRules.matches(saved,"org.example.other",false));
            assertEquals(keys(edit),keys(s.snapshot(code).getJSONObject("scoped_rules").getJSONObject("records")
                    .getJSONObject(id).getJSONObject("value").getJSONArray("members")));
            BudgetMembers.apply(saved,new JSONArray().put(member("android","org.example.phone")));
            s.saveRule("budget",saved);
        }
        try(PhoneStore s=new PhoneStore(RuntimeEnvironment.getApplication())){
            assertEquals(Set.of("android:org.example.phone"),keys(s.snapshot(code).getJSONObject("scoped_rules")
                    .getJSONObject("records").getJSONObject(id).getJSONObject("value").getJSONArray("members")));
            assertEquals("",BraveSiteTracker.selectedDomain(s,"search.google.com"));
            JSONObject empty=s.rules("budget").getJSONObject(0);
            BudgetMembers.apply(empty,new JSONArray());
            assertThrows(IllegalArgumentException.class,()->s.saveRule("budget",empty));
        }
    }

    @Test public void domainsDoNotLeakPathsAndKeepSeparateSubdomains(){
        assertEquals("search.google.com",BudgetMembers.domain(" https://SEARCH.Google.com/search-console?resource=example#test "));
        assertEquals("studio.youtube.com",BudgetMembers.domain("studio.YouTube.com:443/a"));
        assertEquals("example.com",BudgetMembers.domain("www.EXAMPLE.com."));
        assertEquals("xn--bcher-kva.de",BudgetMembers.domain("bücher.de"));
        for(String invalid:List.of("search console","mailto:example.org","https://me:pass@example.org","a..com","https://x.y:0","1.2.3.4","foo.local","file://host.com","abc.exe"))
            assertEquals(invalid,"",BudgetMembers.domain(invalid));
    }

    static JSONObject desktop()throws Exception{
        JSONArray apps=new JSONArray();
        for(int i=0;i<140;i++)apps.put(new JSONObject().put("kind","app").put("key","test"+i+".exe").put("name","Test "+i));
        return new JSONObject().put("device",PhoneSharedTest.PC).put("name","Work")
                .put("games",new JSONArray().put(new JSONObject().put("id","local:42").put("statistics_id","title:portable").put("name","Árvíz")))
                .put("activities",apps.put(new JSONObject().put("kind","site").put("name","Site title").put("key","somewhere.example")));
    }

    @Test public void inventoriesUsePortableGameKeysForSharedRulesAndNativeKeysForCommands()throws Exception{
        try(var controller=Robolectric.buildActivity(MainActivity.class).setup()){
            MainActivity a=controller.get();JSONObject pc=desktop();
            JSONObject snapshot=new JSONObject().put("device",PhoneSharedTest.PC)
                    .put("rows",new JSONArray().put(new JSONArray().put("day").put("title:portable").put("Old title")))
                    .put("activity",new JSONArray().put(new JSONArray().put("day").put("site").put("search.google.com").put("search.google.com"))
                            .put(new JSONArray().put("day").put("app").put("C:\\Windows\\WRITE.EXE").put("Write")));
            for(boolean remote:List.of(true,false)){
                BudgetCatalog catalog=new BudgetCatalog(a,remote?pc:null);
                catalog.load(List.of(new AppCatalog.Item("com.example.android","App",false,false)),List.of(snapshot),List.of(pc),List.of());
                assertEquals(1,catalog.items.values().stream().filter(e->e.kind().equals("game")).count());
                assertEquals("Árvíz",catalog.items.get(remote?"game:local:42":"game:title:portable").title());
                for(String id:List.of("app:test139.exe","app:write.exe","android:com.example.android","site:somewhere.example"))
                    assertTrue(id,catalog.items.containsKey(id));
                assertTrue(catalog.items.get("site:search.google.com").search().contains("search console"));
            }
        }
    }

    static CheckBox choose(MemberPicker picker,String text,String id){
        picker.search.setText(text);
        for(int i=0;i<picker.getCount();i++)if(picker.getItem(i).key().equals(id)){
            CheckBox box=(CheckBox)picker.getView(i,null,picker.list);box.performClick();return box;
        }
        throw new AssertionError("Missing "+id+" in "+picker.visible);
    }
    static void load(MemberPicker picker)throws Exception{
        picker.dialog.show();
        picker.catalog.load(List.of(new AppCatalog.Item("org.app","Phone",false,false)),List.of(),List.of(desktop()),List.of(new JSONArray(picker.selected.values())));
        picker.sorted.addAll(picker.catalog.items.values());picker.loaded=true;picker.refresh(true);
    }

    @Test public void selectionSurvivesSearchCancelDraftRestoreAndTimeCondition()throws Exception{
        try(var controller=Robolectric.buildActivity(MainActivity.class).setup()){
            MainActivity a=controller.get();
            PhoneEditor e=new PhoneEditor(a,"budget",PhoneEditor.newBudget(),"Test");
            MemberPicker picker=new MemberPicker(e,null,new JSONArray(),rows->{BudgetMembers.apply(e.value,rows);e.draft();});
            load(picker);
            choose(picker,"search console","site:search.google.com");
            choose(picker,"arviz","game:title:portable");
            choose(picker,"test139.exe","app:test139.exe");
            choose(picker,"org.app","android:org.app");
            choose(picker,"https://www.fresh.example/path?secret=1","site:fresh.example");
            assertEquals(5,picker.selected.size());
            picker.filter=1;picker.search.setText("");
            assertEquals(5,picker.getCount());
            picker.commit();
            PhoneEditor restored=new PhoneEditor(a,"budget",PhoneEditor.newBudget(),"Again");
            JSONArray members=BudgetMembers.current(a,restored.value);
            assertEquals(picker.selected.keySet(),keys(members));
            assertFalse(restored.value.toString().contains("secret"));
            MemberPicker cancel=new MemberPicker(restored,null,members,rows->fail("Cancelled"));
            load(cancel);
            choose(cancel,"console search","site:search.google.com");
            choose(cancel,"","category:games");
            assertTrue(cancel.visible.stream().noneMatch(r->r.kind().equals("game")));
            choose(cancel,"","category:games");
            assertTrue(cancel.visible.stream().anyMatch(r->r.kind().equals("game")));
            cancel.dialog.cancel();
            assertEquals(keys(members),keys(BudgetMembers.current(a,restored.value)));
            UnlockEditor unlock=new UnlockEditor(restored);unlock.append("time",members);
            BudgetUnlock.validate(restored.value);
            assertEquals(keys(members),keys(unlock.conditions.getJSONObject(0).getJSONArray("members")));
            restored.clear();
        }
    }
    @Test public void pcSelectionOffersScopeWithoutSilentlyChangingIt()throws Exception{
        try(var controller=Robolectric.buildActivity(MainActivity.class).setup();
            PhoneStore s=new PhoneStore(controller.get())){
            MainActivity a=controller.get();
            s.put("shared_connection",PhoneShared.connection(PhoneSharedTest.CODE));
            PhoneEditor e=new PhoneEditor(a,"budget",PhoneEditor.newBudget().put("name","Mixed"),"Test");
            MemberPicker picker=new MemberPicker(e,null,new JSONArray(),rows->BudgetMembers.apply(e.value,rows));
            load(picker);choose(picker,"arviz","game:title:portable");
            picker.commit();
            AlertDialog question=ShadowAlertDialog.getLatestAlertDialog();
            assertNotSame(question,picker.dialog);
            assertFalse(e.value.has("devices"));
            assertTrue(question.getButton(AlertDialog.BUTTON_POSITIVE).performClick());
            Shadows.shadowOf(android.os.Looper.getMainLooper()).idle();
            assertTrue(PhoneShared.applies(s,e.value.getJSONObject("devices"),PhoneSharedTest.PC));
            s.saveRule("budget",e.value);
            JSONObject out=s.rules("budget").getJSONObject(0);
            assertEquals(Set.of("game:title:portable"),keys(BudgetMembers.read(out,null)));
            assertFalse(PhoneRules.hasPhoneBudgetTarget(out));
            e.clear();
        }
    }
}
