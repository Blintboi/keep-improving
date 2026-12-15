package hu.keepimproving.android;

import android.content.*;
import android.graphics.*;
import android.os.Looper;
import android.view.*;
import android.widget.*;
import org.junit.*;
import org.junit.runner.RunWith;
import org.robolectric.*;
import org.robolectric.annotation.*;
import java.io.*;
import java.util.concurrent.*;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class)
@Config(sdk=35)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
public class TodoWidgetTest {
    Context context;PhoneStore store;PhoneTodos model;
    @Before public void setup(){context=RuntimeEnvironment.getApplication();store=new PhoneStore(context);model=new PhoneTodos(store,"");}
    @After public void close()throws Exception{settle();store.close();}
    Intent command(String id,String op){return TodoWidgetActions.command(41,model.scope,id,op);}
    void apply(String id,String op){TodoWidgetActions.apply(context,model,command(id,op));}
    TodoWidgetService.Factory factory(){var f=new TodoWidgetService.Factory(context,41);f.onCreate();return f;}
    static void settle()throws Exception{CollectionJob.WORK.submit(()->{}).get(25,TimeUnit.SECONDS);Shadows.shadowOf(Looper.getMainLooper()).idle();}

    @Test public void replayOfParentCheckboxPreservesReopenedChild() {
        String root=model.add("Plan",""),child=model.add("Call",root);
        Intent tap=command(root,"check").putExtra("done",true);
        TodoWidgetActions.apply(context,model,tap);
        model.check(child,false,model.today());
        long revision=store.number("todo_revision",0);
        TodoWidgetActions.apply(context,model,tap);
        assertFalse(model.require(child).optBoolean("done"));
        assertEquals(revision,store.number("todo_revision",0));
    }

    @Test public void yesterdayWidgetCannotReopenTodaysCompletedRecurringTask() {
        String id=model.add("Daily task","");
        model.setDaily(id,true);
        String today=model.today(),yesterday=java.time.LocalDate.parse(today).minusDays(1).toString();
        model.check(id,true,yesterday);
        model.check(id,true,today);
        TodoWidgetActions.apply(context,model,command(id,"check").putExtra("done",false).putExtra("day",yesterday));
        assertTrue(model.require(id).optBoolean("done"));
        assertEquals(2,model.history(yesterday,today).size());
        assertTrue(TodoWidgetActions.apply(context,model,command(id,"check").putExtra("done",false).putExtra("day",today)));
        assertFalse(model.require(id).optBoolean("done"));
        assertEquals(1,model.history(yesterday,today).size());
    }

    @Test public void delayedParentTapCannotCompleteDailyChildrenButOrdinaryTasksStillWork() {
        String root=model.add("Plan",""),daily=model.add("Daily step",root),once=model.add("Shopping","");
        model.setDaily(daily,true);
        String yesterday=java.time.LocalDate.parse(model.today()).minusDays(1).toString();
        assertFalse(TodoWidgetActions.apply(context,model,command(root,"check").putExtra("done",true).putExtra("day",yesterday)));
        assertFalse(model.require(daily).optBoolean("done"));
        assertTrue(TodoWidgetActions.apply(context,model,command(once,"check").putExtra("done",true).putExtra("day",yesterday)));
        assertTrue(model.require(once).optBoolean("done"));
    }

    @Test public void childCheckDoesNotCompleteSiblingsAndParentCheckRecordsEveryone(){
        String root=model.add("Plan",""),a=model.add("First",root),b=model.add("Second",root);
        apply(a,"check");assertFalse(model.require(root).optBoolean("done"));assertFalse(model.require(b).optBoolean("done"));assertEquals(1,model.history(model.today(),model.today()).size());
        apply(root,"check");assertEquals(3,model.history(model.today(),model.today()).size());assertEquals(3,factory().getCount());
        apply("","filter");assertEquals(3,factory().getCount());
        TodoWidgetActions.apply(context,model,command(a,"check").putExtra("done",false));
        assertTrue(model.require(root).optBoolean("done"));assertFalse(model.require(a).optBoolean("done"));assertTrue(model.require(b).optBoolean("done"));assertEquals(2,model.history(model.today(),model.today()).size());
    }
    @Test public void priorityMovesAndDeletionUseSameSharedRecords(){
        String first=model.add("First",""),second=model.add("Second",""),child=model.add("Subtask",first),child2=model.add("Subtask 2",first);
        apply(second,"up");assertEquals(second,model.ordered().get(0).optString("id"));apply(second,"down");assertEquals(first,model.ordered().get(0).optString("id"));
        apply(child2,"up");assertEquals(child2,model.ordered().get(1).optString("id"));
        apply(first,"promise");assertTrue(factory().promised.contains(first));TodoWidgetActions.apply(context,model,command(first,"promise").putExtra("promised",false));assertFalse(factory().promised.contains(first));
        apply(first,"check");apply(first,"delete");apply(first,"cancel");apply(first,"confirm");assertEquals(4,model.items().size());
        apply(first,"delete");apply(first,"confirm");assertEquals(1,model.items().size());assertTrue(model.items().containsKey(second));assertEquals(3,model.history(model.today(),model.today()).size());
        assertTrue(store.number("todo_revision",0)>0);
    }
    @Test public void orderingSkipsHiddenCompletedSiblingsWithoutMovingTheirSlots(){
        String a=model.add("A",""),hidden=model.add("Already done",""),b=model.add("B","");model.check(hidden,true,model.today());
        apply(b,"up");assertEquals(b,model.ordered().get(0).optString("id"));assertEquals(hidden,model.ordered().get(1).optString("id"));assertEquals(a,model.ordered().get(2).optString("id"));
        assertEquals(b,factory().rows.get(0).optString("id"));apply(b,"down");assertEquals(a,model.ordered().get(0).optString("id"));
    }
    @Test public void widgetPresentationIsIsolatedAndStaleScopeCannotWrite(){
        String root=model.add("Protected","");apply(root,"select");apply("","filter");
        assertTrue(TodoWidgetState.read(context,41,model.scope).completed);assertFalse(TodoWidgetState.read(context,42,model.scope).completed);assertFalse(TodoWidgetState.read(context,41,"other").completed);
        Intent stale=command(root,"check").putExtra("scope","different");
        assertThrows(IllegalStateException.class,()->TodoWidgetActions.model(context,store,stale));assertFalse(model.require(root).optBoolean("done"));
        new TodoWidget().onDeleted(context,new int[]{41});assertFalse(TodoWidgetState.read(context,41,model.scope).completed);
    }
    @Test public void taskTapOpensTheListAndOnlyTheCheckboxCanChangeTasks() throws Exception {
        String id=model.add("Plan","");
        var app=Shadows.shadowOf((android.app.Application)context);
        try(var tap=Robolectric.buildActivity(TodoWidgetTap.class,command(id,"open")).create()){
            assertTrue(tap.get().isFinishing());
            Intent opened=app.getNextStartedActivity();
            assertEquals(MainActivity.class.getName(),opened.getComponent().getClassName());
            assertEquals(7,opened.getIntExtra("page",-1));
            assertFalse(model.require(id).optBoolean("done"));
        }
        for(String operation:new String[]{"rename","delete","confirm","filter","promise"}){
            new TodoWidget().onReceive(context,command(id,operation).setAction(TodoWidget.ACTION));
            assertNull(app.getNextStartedActivity());
        }
        for(boolean done:new boolean[]{true,false}){
            try(var tap=Robolectric.buildActivity(TodoWidgetTap.class,command(id,"check").putExtra("done",done)).create()){
                assertTrue(tap.get().isFinishing());
                Intent check=app.getBroadcastIntents().stream().filter(i->TodoWidget.CHECK.equals(i.getAction())).reduce((a,b)->b).orElseThrow();
                new TodoWidget().onReceive(context,check);settle();
                assertEquals(done,model.require(id).optBoolean("done"));
                assertEquals(1,factory().getCount());assertNull(app.getNextStartedActivity());
            }
        }
    }
    @Test public void floatingEditorAddsRenamesAndAddsChildWithoutMainActivity()throws Exception{
        try(var c=Robolectric.buildActivity(TodoWidgetEditor.class,TodoWidgetActions.editorIntent(context,command("","add"))).setup()){
            var a=c.get();assertTrue(a.getWindow().isFloating());a.title.setText("From the launcher");a.save();assertFalse(a.save.isEnabled());settle();assertTrue(a.isFinishing());
        }
        assertEquals(1,model.items().size());String root=model.ordered().get(0).optString("id");
        try(var c=Robolectric.buildActivity(TodoWidgetEditor.class,TodoWidgetActions.editorIntent(context,command(root,"rename"))).setup()){
            var a=c.get();assertEquals("From the launcher",a.title.getText().toString());a.title.setText("Renamed in widget");a.save();settle();assertTrue(a.isFinishing());
        }
        assertEquals("Renamed in widget",model.require(root).optString("title"));
        try(var c=Robolectric.buildActivity(TodoWidgetEditor.class,TodoWidgetActions.editorIntent(context,command(root,"child"))).setup()){
            var a=c.get();a.title.setText("Child in widget");a.title.onEditorAction(android.view.inputmethod.EditorInfo.IME_ACTION_DONE);settle();assertTrue(a.isFinishing());
        }
        assertEquals(2,model.items().size());assertEquals(root,model.ordered().get(1).optString("parent"));
        assertNull(Shadows.shadowOf((android.app.Application)context).getNextStartedActivity());
    }
    @Test public void cancellationInvalidInputAndDeletedParentKeepDataSafe()throws Exception{
        String root=model.add("Original","");
        try(var c=Robolectric.buildActivity(TodoWidgetEditor.class,TodoWidgetActions.editorIntent(context,command(root,"rename"))).setup()){
            var a=c.get();a.title.setText("   ");a.save();assertEquals(View.VISIBLE,a.error.getVisibility());assertFalse(a.isFinishing());a.cancel.performClick();assertTrue(a.isFinishing());
        }
        assertEquals("Original",model.require(root).optString("title"));
        try(var c=Robolectric.buildActivity(TodoWidgetEditor.class,TodoWidgetActions.editorIntent(context,command(root,"child"))).setup()){
            var a=c.get();a.title.setText("Keep this draft");model.delete(root);a.save();settle();assertFalse(a.isFinishing());assertEquals("Keep this draft",a.title.getText().toString());assertTrue(a.save.isEnabled());assertEquals(View.VISIBLE,a.error.getVisibility());
        }
        assertTrue(model.items().isEmpty());
    }
    @Test public void rotationWhileSavingDoesNotCreateDuplicateTasks()throws Exception{
        CountDownLatch release=new CountDownLatch(1);CollectionJob.WORK.execute(()->{try{release.await(10,TimeUnit.SECONDS);}catch(InterruptedException e){Thread.currentThread().interrupt();}});
        try(var c=Robolectric.buildActivity(TodoWidgetEditor.class,TodoWidgetActions.editorIntent(context,command("","add"))).setup()){
            var a=c.get();a.title.setText("Only once");a.save();c.recreate();assertFalse(c.get().save.isEnabled());c.get().save();release.countDown();settle();assertTrue(c.get().isFinishing());assertEquals(1,model.items().size());
        }finally{release.countDown();}
    }
    @Test public void widgetRendersBothLanguagesAndNarrowWidths()throws Exception{
        String root=model.add("Heti terv / Weekly plan",""),child=model.add("Első lépés / First step",root),other=model.add("Bevásárlás / Shopping","");model.promise(root,true,model.today());
        model.add("Edzés / Workout","");model.add("Olvasás / Reading","");model.add("Hívás / Call","");model.add("Tanulás / Study","");
        for(String lang:new String[]{"hu","en"}){
            context.getSharedPreferences("ui",0).edit().putString("language",lang).commit();Context themed=new ContextThemeWrapper(PhoneLocale.context(context),R.style.AppTheme);
            var f=factory();View row=f.getViewAt(0).apply(themed,null);
            assertNotNull(row.findViewById(R.id.todo_check));assertNotNull(row.findViewById(R.id.todo_text));
            assertNull(row.findViewById(R.id.todo_more));assertNull(row.findViewById(R.id.todo_actions));
            assertEquals(View.VISIBLE,row.findViewById(R.id.todo_badge).getVisibility());
            renderRows(themed,f,lang.equals("hu")?260:220,"widget-compact-"+lang);
        }
    }
    void renderRows(Context themed,TodoWidgetService.Factory f,int width,String name)throws Exception{
        View frame=new RemoteViews(context.getPackageName(),R.layout.todo_widget).apply(themed,null);LinearLayout box=frame.findViewById(R.id.todo_surface);box.removeView(box.findViewById(R.id.todo_list));box.removeView(box.findViewById(R.id.todo_empty));
        assertNull(box.findViewById(R.id.todo_filter));assertNull(box.findViewById(R.id.todo_add));for(int n=0;n<f.getCount();n++)box.addView(f.getViewAt(n).apply(themed,box));capture(frame,width,name.contains("compact")?268:440,name);
    }
    static void capture(View v,int width,int height,String name)throws Exception{
        float density=v.getResources().getDisplayMetrics().density;int w=Math.round(width*density),h=Math.round(height*density);v.measure(View.MeasureSpec.makeMeasureSpec(w,View.MeasureSpec.EXACTLY),View.MeasureSpec.makeMeasureSpec(h,View.MeasureSpec.EXACTLY));v.layout(0,0,w,h);
        Bitmap b=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);v.draw(new Canvas(b));File file=new File(System.getProperty("keepImprovingReports","build"),"ui/"+name+".png");file.getParentFile().mkdirs();try(var out=new FileOutputStream(file)){b.compress(Bitmap.CompressFormat.PNG,100,out);}b.recycle();
    }
}
