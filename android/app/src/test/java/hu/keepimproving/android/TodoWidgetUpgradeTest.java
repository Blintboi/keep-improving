package hu.keepimproving.android;

import android.appwidget.AppWidgetManager;
import android.content.Context;
import android.widget.FrameLayout;
import android.widget.RemoteViews;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class) @Config(sdk=35)
public class TodoWidgetUpgradeTest {
    @Test public void existingHostGetsFreshLayoutAndAdapterWithoutChangingPlacement(){
        Context c=RuntimeEnvironment.getApplication();
        int first=TodoWidget.hostLayout(c,40);
        assertEquals(R.layout.todo_widget_rebound,first);
        assertEquals(first,TodoWidget.hostLayout(c,40));
        int next=TodoWidget.hostLayout(c,42);
        assertEquals(R.layout.todo_widget,next);
        assertEquals(next,TodoWidget.hostLayout(c,42));
        for(int layout:new int[]{first,next}){
            RemoteViews views=new RemoteViews(c.getPackageName(),layout);
            var view=views.apply(c,new FrameLayout(c));
            assertNotNull(view.findViewById(R.id.todo_surface));
            assertNotNull(view.findViewById(R.id.todo_heading));
            assertNotNull(view.findViewById(R.id.todo_list));
        }
        var a=TodoWidget.adapterIntent(c,13,40);
        assertEquals(13,a.getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID,0));
        assertTrue(a.filterEquals(TodoWidget.adapterIntent(c,13,40)));
        assertFalse(a.filterEquals(TodoWidget.adapterIntent(c,13,42)));
        assertFalse(a.filterEquals(TodoWidget.adapterIntent(c,14,40)));
    }
}
