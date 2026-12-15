package hu.keepimproving.android;

import android.content.*;
import android.graphics.*;
import android.os.Looper;
import android.view.*;
import android.widget.*;
import org.json.*;
import org.junit.*;
import org.junit.runner.RunWith;
import org.robolectric.*;
import org.robolectric.annotation.*;
import java.io.*;
import java.util.*;
import java.util.concurrent.TimeUnit;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class)
@Config(sdk=35)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
public class PhoneTodosTest {
    static final String DAY="2026-11-15";
    Context context;PhoneStore store;PhoneTodos model;
    @Before public void setup(){context=RuntimeEnvironment.getApplication();store=new PhoneStore(context);model=new PhoneTodos(store,"");}
    @After public void close(){store.close();}
    @Test public void recurringCompletionUsesTheConfiguredDayAndRetainsHistory() throws Exception {
        store.put("day_start","240");var zone=java.time.ZoneId.systemDefault();
        long reset=java.time.LocalDateTime.parse("2026-11-16T04:00:00").atZone(zone).toInstant().toEpochMilli();
        String before=PhoneRuntime.day(store,reset-1),after=PhoneRuntime.day(store,reset);
        String daily=model.add("Daily",""),once=model.add("Once","");model.setDaily(daily,true);
        model.check(daily,true,before);model.check(once,true,before);
        PhoneTodos reopened=new PhoneTodos(store,"");assertTrue(reopened.items(before).get(daily).optBoolean("done"));
        assertFalse(reopened.items(after).get(daily).optBoolean("done"));assertTrue(reopened.items(after).get(once).optBoolean("done"));
        reopened.check(daily,true,after);reopened.check(daily,true,after);assertEquals(3,reopened.history(before,after).size());
        JSONObject snapshot=new JSONObject();reopened.addToSnapshot(snapshot);
        assertFalse(snapshot.getJSONObject("todos").has("t/"+daily+"/daily"));assertTrue(PhoneTodos.snapshotRecords(snapshot).has("t/"+daily+"/daily"));
        reopened.delete(daily);assertFalse(reopened.items().containsKey(daily));assertEquals(3,reopened.history(before,after).size());
    }
    @Test public void cascadeIndependentChildAndEveryCompletion(){String root=model.add("Main",""),a=model.add("A",root),b=model.add("B",root);model.check(a,true,DAY);assertFalse(model.items().get(root).optBoolean("done"));assertFalse(model.items().get(b).optBoolean("done"));model.check(root,true,DAY);assertEquals(3,model.history(DAY,DAY).size());model.check(a,false,DAY);assertTrue(model.items().get(root).optBoolean("done"));assertEquals(2,model.history(DAY,DAY).size());}
    @Test public void historySurvivesLaterEditsAndDeletion(){String root=model.add("Original",""),child=model.add("Child",root);model.promise(root,true,DAY);model.check(root,true,DAY);model.rename(root,"Renamed");model.check(root,false,"2026-11-16");model.delete(root);assertTrue(model.items().isEmpty());var history=model.history(DAY,DAY);assertEquals(2,history.size());assertTrue(history.stream().allMatch(r->r.optBoolean("done")));assertTrue(history.stream().anyMatch(r->r.optString("title").equals("Original")));assertTrue(history.stream().anyMatch(r->r.optString("parent").equals("Original")));}
    @Test public void sharedParentWithEmojiStillAllowsChildHistory(){
        String title="📚".repeat(120)+"A";
        String root=model.add(title,""),child=model.add("Read",root);
        model.promise(child,true,DAY);model.check(child,true,DAY);
        JSONObject entry=model.history(DAY,DAY).get(0);
        assertEquals(title,entry.optString("parent"));assertTrue(entry.optBoolean("done"));
    }
    @Test public void lateCompletionDoesNotRewriteMissedDay(){String task=model.add("Tomorrow","");model.promise(task,true,DAY);model.check(task,true,"2026-11-17");assertFalse(model.history(DAY,DAY).get(0).optBoolean("done"));assertEquals(2,model.history("0001-01-01","9999-12-31").size());}
    @Test public void reorderAndNoDuplicateCredit(){String one=model.add("One",""),two=model.add("Two",""),child=model.add("Child",one);model.move(two,-1);assertEquals(two,model.ordered().get(0).optString("id"));model.check(child,true,DAY);model.check(one,true,"2026-11-16");assertEquals(1,model.history("2026-11-16","2026-11-16").size());model.check(one,true,"2026-11-16");assertEquals(2,model.history("0001-01-01","9999-12-31").size());}
    @Test public void scopeAndFieldMergePreserveIndependentOfflineChanges(){String task=model.add("Original","");PhoneTodos a=new PhoneTodos(store,"a".repeat(32));assertTrue(a.items().containsKey(task));assertTrue(model.items().isEmpty());store.put("device","b".repeat(32));PhoneTodos b=new PhoneTodos(store,"b".repeat(32));assertTrue(b.records().length()==0);b.merge(a.records());a.rename(task,"Renamed");b.check(task,true,DAY);JSONObject before=a.records();a.merge(b.records());b.merge(before);assertEquals(a.records().toString(),b.records().toString());assertEquals("Renamed",a.items().get(task).optString("title"));assertTrue(a.items().get(task).optBoolean("done"));a.delete(task);a.merge(before);assertTrue(a.items().isEmpty());}
    @Test public void snapshotWithoutConnectionDoesNotMoveLocalTasks()throws Exception{String task=model.add("Local","");store.snapshot("0".repeat(32));assertTrue(model.items().containsKey(task));}
    @Test public void invalidRecordsRejectedAtomically()throws Exception{String task=model.add("Safe","");JSONObject before=model.records(),bad=new JSONObject(before.toString());bad.getJSONObject("t/"+task+"/done").put("value",1);assertThrows(IllegalArgumentException.class,()->model.merge(bad));assertEquals(before.toString(),model.records().toString());}
    @Test public void widgetUsesSameCascadeAndPreservesHistory(){String task=model.add("Main",""),child=model.add("Child",task);TodoWidgetService.Factory factory=new TodoWidgetService.Factory(context);factory.onCreate();assertEquals(2,factory.getCount());RemoteViews row=factory.getViewAt(0);assertNotNull(row);model.check(task,true,DAY);factory.onDataSetChanged();assertEquals(2,factory.getCount());assertTrue(factory.rows.stream().allMatch(i->i.optBoolean("done")));model.delete(task);factory.onDataSetChanged();assertEquals(0,factory.getCount());assertEquals(2,model.history(DAY,DAY).size());}
    @Test public void pythonProtocolRoundTrip()throws Exception{JSONObject fixture=new JSONObject(new String(getClass().getResourceAsStream("/todo-interop.json").readAllBytes(),java.nio.charset.StandardCharsets.UTF_8));model.merge(PhoneTodos.snapshotRecords(new JSONObject().put("todos",fixture.getJSONObject("records")).put("todo_recurrence",fixture.getJSONObject("todo_recurrence"))));JSONArray expected=fixture.getJSONArray("history");var actual=model.history("0001-01-01","9999-12-31");assertEquals(expected.length(),actual.size());for(int i=0;i<expected.length();i++)for(String key:PhoneTodos.keys(expected.getJSONObject(i)))assertEquals(expected.getJSONObject(i).get(key),actual.get(i).get(key));String root=fixture.getString("root");model.check(root,true,"2026-11-16");assertTrue(model.items("2026-11-16").get(root).optBoolean("done"));assertFalse(model.items("2026-11-17").get(root).optBoolean("done"));JSONObject result=new JSONObject().put("history",new JSONArray(model.history("0001-01-01","9999-12-31")));model.addToSnapshot(result);File file=new File(System.getProperty("keepImprovingReports","build"),"todo-interop.json");file.getParentFile().mkdirs();try(var out=new FileOutputStream(file)){out.write(result.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));}}
    @Test public void dailyAndDeleteControlsKeepCompletedHistory() throws Exception {
        String id=model.add("Daily fixture","");model.check(id,true,model.today());
        try(var controller=Robolectric.buildActivity(MainActivity.class).setup()){
            MainActivity a=controller.get();settle();a.showPage(7);find(a.root,"Daily fixture").performClick();
            CheckBox daily=(CheckBox)find(a.root,a.t("Repeat daily","Naponta ismétlődik"));daily.performClick();settle();settle();
            assertTrue(model.require(id).optBoolean("daily"));assertTrue(model.require(id).optBoolean("done"));
            ViewGroup row=a.root.findViewWithTag("todo:"+id);
            View remove=row.getChildAt(row.getChildCount()-1);assertEquals(a.t("Delete task: ","Teendő törlése: ")+"Daily fixture",remove.getContentDescription());
            remove.performClick();org.robolectric.shadows.ShadowAlertDialog.getLatestAlertDialog().getButton(-2).performClick();
            assertTrue(model.items().containsKey(id));remove.performClick();
            org.robolectric.shadows.ShadowAlertDialog.getLatestAlertDialog().getButton(-1).performClick();settle();settle();
            assertFalse(model.items().containsKey(id));assertEquals(1,model.history(model.today(),model.today()).size());
        }
    }
    @Test public void listRefreshWidgetAndCheckRespectDismissedKeyboard()throws Exception{
        String id=model.add("A task","");
        try(var controller=Robolectric.buildActivity(MainActivity.class).setup()){
            MainActivity a=controller.get();
            settle();
            a.showPage(7);
            var ime=a.getSystemService(android.view.inputmethod.InputMethodManager.class);
            var keyboard=Shadows.shadowOf(ime);
            assertFalse(keyboard.isSoftInputVisible());
            find(a.root,"A task").performClick();
            Shadows.shadowOf(Looper.getMainLooper()).idle();
            assertTrue(keyboard.isSoftInputVisible());
            EditText edit=a.root.findViewWithTag("rename:"+id);
            edit.setText("Unfinished");
            edit.setSelection(4);
            ime.hideSoftInputFromWindow(edit.getWindowToken(),0);
            a.render();
            Shadows.shadowOf(Looper.getMainLooper()).idle();
            edit=a.root.findViewWithTag("rename:"+id);
            assertEquals(4,edit.getSelectionStart());
            assertEquals("Unfinished",edit.getText().toString());
            assertFalse(keyboard.isSoftInputVisible());
            a.onNewIntent(TodoWidget.tasks(a,42));
            settle();
            assertFalse(a.root.findFocus() instanceof EditText);
            assertFalse(keyboard.isSoftInputVisible());
            description(a.root,a.t("Complete: ","Elvégezve: ")+"A task").performClick();
            settle();settle();
            assertTrue(model.items().get(id).optBoolean("done"));
            assertFalse(keyboard.isSoftInputVisible());
            description(a.root,a.t("Add subtask","Részelem hozzáadása")).performClick();
            Shadows.shadowOf(Looper.getMainLooper()).idle();
            assertTrue(keyboard.isSoftInputVisible());
            EditText subtask=a.root.findViewWithTag("add:"+id);
            subtask.setText("Child");
            subtask.onEditorAction(android.view.inputmethod.EditorInfo.IME_ACTION_DONE);
            settle();settle();
            assertEquals(2,model.items().size());
            assertFalse(keyboard.isSoftInputVisible());
            a.showPage(0);a.showPage(7);
            Shadows.shadowOf(Looper.getMainLooper()).idle();
            assertFalse(keyboard.isSoftInputVisible());
        }
    }

    @Test public void navigatingAwayDuringRenameDoesNotReopenKeyboardOnReturn()throws Exception{
        String first=model.add("First","");model.add("Second","");
        try(var controller=Robolectric.buildActivity(MainActivity.class).setup()){
            MainActivity a=controller.get();
            settle();a.showPage(7);
            find(a.root,"First").performClick();
            Shadows.shadowOf(Looper.getMainLooper()).idle();
            EditText field=a.root.findViewWithTag("rename:"+first);
            field.setText("Edited first");
            find(a.root,"Second").performClick();
            a.showPage(0);
            settle();settle();
            a.showPage(7);Shadows.shadowOf(Looper.getMainLooper()).idle();
            assertEquals("Edited first",model.items().get(first).optString("title"));
            assertFalse(Shadows.shadowOf(a.getSystemService(android.view.inputmethod.InputMethodManager.class)).isSoftInputVisible());
            assertFalse(a.root.findFocus() instanceof EditText);
        }
    }

    @Test public void directInlineEditingAndAddingSurviveRefresh()throws Exception{
        try(var controller=Robolectric.buildActivity(MainActivity.class).setup()){
            MainActivity a=controller.get();settle();a.showPage(7);EditText input=a.root.findViewWithTag("add:");input.setText("Inline root");input.onEditorAction(android.view.inputmethod.EditorInfo.IME_ACTION_DONE);settle();settle();
            String root=model.ordered().get(0).optString("id");TextView title=find(a.root,"Inline root");assertNotNull(title);title.performClick();Shadows.shadowOf(Looper.getMainLooper()).idle();EditText edit=a.root.findViewWithTag("rename:"+root);assertNotNull(edit);edit.setText("Draft rename");edit.requestFocus();edit.setSelection(4);a.render();Shadows.shadowOf(Looper.getMainLooper()).idle();edit=a.root.findViewWithTag("rename:"+root);assertEquals("Draft rename",edit.getText().toString());assertEquals(4,edit.getSelectionStart());assertFalse(model.items().get(root).optBoolean("done"));
            edit.onEditorAction(android.view.inputmethod.EditorInfo.IME_ACTION_DONE);settle();settle();assertEquals("Draft rename",model.items().get(root).optString("title"));
            View add=description(a.root,a.t("Add subtask","Részelem hozzáadása"));assertNotNull(add);add.performClick();Shadows.shadowOf(Looper.getMainLooper()).idle();EditText child=a.root.findViewWithTag("add:"+root);child.setText("Inline child");child.onEditorAction(android.view.inputmethod.EditorInfo.IME_ACTION_DONE);settle();settle();assertEquals(2,model.items().size());assertEquals(root,model.ordered().get(1).optString("parent"));assertNull(org.robolectric.shadows.ShadowAlertDialog.getLatestAlertDialog());
            find(a.root,"Draft rename").performClick();EditText previous=a.root.findViewWithTag("rename:"+root);previous.setText("Saved when switching rows");find(a.root,"Inline child").performClick();settle();settle();assertEquals("Saved when switching rows",model.items().get(root).optString("title"));assertEquals("Inline child",a.todoInline.draft);
        }
    }
    @Test public void dragOrderingKeepsHiddenSlotsAndParentBoundaries(){String one=model.add("One",""),hidden=model.add("Hidden",""),two=model.add("Two",""),child=model.add("Child",one);model.check(hidden,true,"2020-01-01");var order=TodoList.dropOrder(model.ordered(),Set.of(one,two,child),two,one,false);model.reorder(order);assertEquals(List.of(two,hidden,one),model.ordered().stream().filter(i->i.optString("parent").isEmpty()).map(i->i.optString("id")).toList());assertThrows(IllegalArgumentException.class,()->model.reorder(List.of(one,child,two)));assertEquals(one,model.items().get(child).optString("parent"));}
    static View description(View view,String description){if(description.contentEquals(view.getContentDescription()==null?"":view.getContentDescription()))return view;if(view instanceof ViewGroup group)for(int i=0;i<group.getChildCount();i++){View found=description(group.getChildAt(i),description);if(found!=null)return found;}return null;}
    @Test public void tasksAndHistoryRenderInBothLanguages()throws Exception{
        String root=model.add("Heti terv / Weekly plan",""),one=model.add("Vázlat elkészítése / Prepare outline",root);model.add("Átnézés / Review",root);String done=model.add("Séta / Walk","");model.add("Egy hosszabb teendő több szóból, amely keskeny kijelzőn is olvasható","");model.promise(root,true,model.today());model.check(one,true,model.today());model.check(done,true,model.today());
        for(String lang:new String[]{"hu","en"}){context.getSharedPreferences("ui",0).edit().putString("language",lang).commit();RuntimeEnvironment.setQualifiers(lang.equals("hu")?"w393dp-h851dp-port-xxhdpi":"w320dp-h640dp-port-xhdpi");
            try(var controller=Robolectric.buildActivity(MainActivity.class).setup()){MainActivity a=controller.get();settle();a.showPage(7);assertNull(find(a.root,a.getString(R.string.read_error)));assertNotNull(find(a.root,"Heti terv / Weekly plan"));capture(a,a.root,"todos-"+lang);a.showPage(0);a.todoHistory=true;a.render();assertNotNull(find(a.root,a.t("Completed tasks and commitments","Elvégzett teendők és vállalások")));capture(a,a.root,"todo-history-"+lang);
                RemoteViews widget=new RemoteViews(context.getPackageName(),R.layout.todo_widget);View rendered=widget.apply(a,null);TodoWidgetService.Factory factory=new TodoWidgetService.Factory(a);factory.onCreate();LinearLayout rows=new LinearLayout(a);rows.setOrientation(LinearLayout.VERTICAL);rows.setBackgroundColor(MainActivity.CARD);for(int i=0;i<factory.getCount();i++)rows.addView(factory.getViewAt(i).apply(a,rows));capture(a,rows,"todo-widget-"+lang);
            }
        }
    }
    static void settle()throws Exception{CollectionJob.LOAD.submit(()->{}).get(25,TimeUnit.SECONDS);CollectionJob.WORK.submit(()->{}).get(25,TimeUnit.SECONDS);Shadows.shadowOf(Looper.getMainLooper()).idle();}
    static TextView find(View view,String text){if(view instanceof TextView t&&t.getText().toString().equals(text))return t;if(view instanceof ViewGroup group)for(int i=0;i<group.getChildCount();i++){TextView found=find(group.getChildAt(i),text);if(found!=null)return found;}return null;}
    static void capture(MainActivity a,View view,String name)throws Exception{int w=a.getResources().getDisplayMetrics().widthPixels,h=a.getResources().getDisplayMetrics().heightPixels;view.measure(View.MeasureSpec.makeMeasureSpec(w,View.MeasureSpec.EXACTLY),View.MeasureSpec.makeMeasureSpec(h,View.MeasureSpec.EXACTLY));view.layout(0,0,w,h);Bitmap bitmap=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);view.draw(new Canvas(bitmap));File file=new File(System.getProperty("keepImprovingReports","build"),"ui/"+name+".png");file.getParentFile().mkdirs();try(var out=new FileOutputStream(file)){bitmap.compress(Bitmap.CompressFormat.PNG,100,out);}bitmap.recycle();}
}
