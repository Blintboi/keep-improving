package hu.keepimproving.android;

import android.app.*;
import android.content.*;
import android.view.*;
import org.junit.*;
import org.junit.runner.RunWith;
import org.robolectric.*;
import org.robolectric.annotation.*;
import org.robolectric.shadows.ShadowAlertDialog;
import java.util.*;
import java.util.concurrent.*;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class)
@Config(sdk=35)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
public class TodoWidgetOrderTest {
    Context context;PhoneStore store;PhoneTodos model;
    @Before public void setup(){context=RuntimeEnvironment.getApplication();store=new PhoneStore(context);model=new PhoneTodos(store,"");}
    @After public void close()throws Exception{TodoWidgetTest.settle();store.close();}
    Intent intent(String id){return TodoWidgetOrder.intent(context,TodoWidgetActions.command(41,model.scope,id,"arrange"));}
    List<String> roots(){List<String> result=new ArrayList<>();for(var row:model.ordered())if(row.optString("parent").isEmpty())result.add(row.optString("id"));return result;}
    @Test public void oldArrangeTapIsIgnoredAndRestoredOrderWindowStillRendersBothLanguages()throws Exception{
        String a=model.add("Heti terv / Weekly plan",""),b=model.add("Bevásárlás / Shopping","");model.add("Edzés / Workout","");model.add("Vázlat elkészítése",a);
        new TodoWidget().onReceive(context,TodoWidgetActions.command(41,model.scope,a,"arrange").setAction(TodoWidget.ACTION));Intent launched=Shadows.shadowOf((Application)context).getNextStartedActivity();assertNull(launched);
        for(String lang:new String[]{"hu","en"}){context.getSharedPreferences("ui",0).edit().putString("language",lang).commit();try(var c=Robolectric.buildActivity(TodoWidgetOrder.class,intent(a)).setup()){
            var activity=c.get();assertTrue(activity.getWindow().isFloating());assertEquals(3,activity.rows.size());assertEquals(a,activity.state.selected);TodoWidgetTest.capture(activity.getWindow().getDecorView(),lang.equals("hu")?340:300,540,"widget-order-"+lang);
        }}
    }
    @Test public void realDropUsesHitTestingAndPersistsWithoutMovingHiddenTasksOrChildren()throws Exception{
        String a=model.add("A",""),hidden=model.add("Done",""),b=model.add("B",""),child=model.add("Child",a);model.check(hidden,true,model.today());String history=model.history(model.today(),model.today()).toString();
        try(var c=Robolectric.buildActivity(TodoWidgetOrder.class,intent(a)).setup()){
            var activity=c.get();TodoWidgetTest.capture(activity.getWindow().getDecorView(),340,540,"widget-order-hit-test");View row=activity.list.getChildAt(0);assertNotNull(row);float y=row.getTop()+2;var drag=new TodoWidgetOrder.Drag(b,"");
            assertTrue(activity.drag(DragEvent.ACTION_DRAG_STARTED,50,y,drag));assertTrue(activity.drag(DragEvent.ACTION_DRAG_LOCATION,50,y,drag));assertEquals(row.getTop(),activity.list.edge);assertTrue(activity.drag(DragEvent.ACTION_DROP,50,y,drag));TodoWidgetTest.settle();
            assertEquals(List.of(b,hidden,a),roots());assertEquals(a,model.require(child).optString("parent"));assertEquals(history,model.history(model.today(),model.today()).toString());assertEquals("",activity.dragging);
            assertFalse(activity.drag(DragEvent.ACTION_DRAG_STARTED,50,y,new TodoWidgetOrder.Drag(child,a)));
        }
    }
    @Test public void childrenOnlyReorderInsideTheirOwnParent()throws Exception{
        String a=model.add("A",""),b=model.add("B",""),one=model.add("One",a),two=model.add("Two",a),other=model.add("Other",b);
        try(var c=Robolectric.buildActivity(TodoWidgetOrder.class,intent(one)).setup()){
            var activity=c.get();assertEquals(2,activity.rows.size());activity.drop(two,one,false);TodoWidgetTest.settle();assertEquals(two,model.ordered().get(1).optString("id"));assertEquals(a,model.require(two).optString("parent"));assertEquals(b,model.require(other).optString("parent"));assertThrows(IllegalArgumentException.class,()->activity.drop(two,other,false));
        }
    }
    @Test public void concurrentSiblingAdditionReloadsInsteadOfLosingTheNewTask()throws Exception{
        String a=model.add("A",""),b=model.add("B","");
        try(var c=Robolectric.buildActivity(TodoWidgetOrder.class,intent(a)).setup()){
            var activity=c.get();String added=model.add("Arrived during drag","");activity.drop(b,a,false);TodoWidgetTest.settle();assertTrue(activity.state.failed);assertEquals(List.of(a,b,added),roots());assertEquals(3,activity.rows.size());activity.drop(b,a,false);TodoWidgetTest.settle();assertFalse(activity.state.failed);assertEquals(List.of(b,a,added),roots());
        }
    }
    @Test public void staleScopeCannotSaveDragOrder()throws Exception{
        String a=model.add("A",""),b=model.add("B","");try(var c=Robolectric.buildActivity(TodoWidgetOrder.class,intent(a)).setup()){
            var activity=c.get();activity.getIntent().putExtra("scope","another connection");activity.drop(b,a,false);TodoWidgetTest.settle();assertEquals(List.of(a,b),roots());assertTrue(activity.isFinishing());
        }
    }
    @Test public void rotationRetainsOnePendingDrop()throws Exception{
        String a=model.add("A",""),b=model.add("B","");long revision=store.number("todo_revision",0);CountDownLatch release=new CountDownLatch(1);
        try(var c=Robolectric.buildActivity(TodoWidgetOrder.class,intent(a)).setup()){
            TodoWidgetTest.settle();CollectionJob.WORK.execute(()->{try{release.await(10,TimeUnit.SECONDS);}catch(InterruptedException e){Thread.currentThread().interrupt();}});c.get().drop(b,a,false);assertTrue(c.get().state.busy);c.recreate();assertTrue(c.get().state.busy);release.countDown();TodoWidgetTest.settle();assertFalse(c.get().state.busy);assertEquals(List.of(b,a),roots());assertEquals(revision+1,store.number("todo_revision",0));
        }finally{release.countDown();}
    }
    @Test public void selectionActionsStayAvailableWithoutMainActivity()throws Exception{
        String a=model.add("A",""),b=model.add("B","");try(var c=Robolectric.buildActivity(TodoWidgetOrder.class,intent(a)).setup()){
            var activity=c.get();activity.choose(b);PhoneTodosTest.description(activity.actions,activity.t("I commit today","Ma elvégzem")).performClick();TodoWidgetTest.settle();assertTrue(activity.promised.contains(b));
            PhoneTodosTest.description(activity.actions,activity.t("Delete","Törlés")).performClick();AlertDialog dialog=ShadowAlertDialog.getLatestAlertDialog();dialog.getButton(AlertDialog.BUTTON_NEGATIVE).performClick();assertEquals(2,model.items().size());
            PhoneTodosTest.description(activity.actions,activity.t("Rename","Átnevezés")).performClick();Intent launched=Shadows.shadowOf(activity).getNextStartedActivity();assertEquals(TodoWidgetEditor.class.getName(),launched.getComponent().getClassName());assertEquals(b,launched.getStringExtra("todo"));assertTrue(activity.isFinishing());
        }
    }
}
