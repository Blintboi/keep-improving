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
    @Test public void replacementRepublishesEvenIfTheFirstHostViewWasLost() {
        Context c=RuntimeEnvironment.getApplication();
        var host=org.robolectric.Shadows.shadowOf(AppWidgetManager.getInstance(c));
        int id=host.createWidget(TodoWidget.class,R.layout.todo_widget);
        var provider=new TodoWidget();
        provider.onReceive(c,new android.content.Intent(android.content.Intent.ACTION_MY_PACKAGE_REPLACED));
        android.widget.TextView heading=host.getViewFor(id).findViewById(R.id.todo_heading);
        CharSequence expected=heading.getText();
        heading.setText("Host could not load resources");
        org.robolectric.Shadows.shadowOf(android.os.Looper.getMainLooper()).idleFor(java.time.Duration.ofSeconds(10));
        heading=host.getViewFor(id).findViewById(R.id.todo_heading);
        assertEquals(expected,heading.getText());
        assertArrayEquals(new int[]{id},TodoWidget.ids(c));
        var alarms=org.robolectric.Shadows.shadowOf(c.getSystemService(android.app.AlarmManager.class));
        var backup=alarms.getScheduledAlarms().stream()
                .filter(a->a.getType()==android.app.AlarmManager.ELAPSED_REALTIME).findFirst().orElseThrow();
        heading.setText("Host still using old resources");
        provider.onReceive(c,org.robolectric.Shadows.shadowOf(backup.operation).getSavedIntent());
        heading=host.getViewFor(id).findViewById(R.id.todo_heading);
        assertEquals(expected,heading.getText());
        provider.onDisabled(c);
        assertFalse(alarms.getScheduledAlarms().contains(backup));
    }
    @Test @Config(shadows=PhoneSharedTest.Usage.class)
    public void returningToLauncherRepairsALateHostErrorOnceWithoutEditingTasks()throws Exception{
        var app=RuntimeEnvironment.getApplication();
        var host=org.robolectric.Shadows.shadowOf(AppWidgetManager.getInstance(app));
        int id=host.createWidget(TodoWidget.class,R.layout.todo_widget);
        var main=org.robolectric.Shadows.shadowOf(android.os.Looper.getMainLooper());
        try(var controller=org.robolectric.Robolectric.buildActivity(MainActivity.class).setup()){
            var provider=new TodoWidget();
            provider.onReceive(app,new android.content.Intent(android.content.Intent.ACTION_MY_PACKAGE_REPLACED));
            main.idleFor(java.time.Duration.ofSeconds(10));
            CollectionJob.WORK.submit(()->{}).get(10,java.util.concurrent.TimeUnit.SECONDS);
            TodoWidget.update(app,true);
            String revision;
            try(var store=new PhoneStore(app)){revision=store.get("todo_revision","0");}
            android.widget.TextView heading=host.getViewFor(id).findViewById(R.id.todo_heading);
            CharSequence expected=heading.getText();
            heading.setText("Host loaded a removed APK after the first retries");
            controller.pause().stop();
            main.idleFor(java.time.Duration.ofSeconds(2));
            CollectionJob.WORK.submit(()->{}).get(10,java.util.concurrent.TimeUnit.SECONDS);
            heading=host.getViewFor(id).findViewById(R.id.todo_heading);
            assertEquals(expected,heading.getText());
            assertArrayEquals(new int[]{id},TodoWidget.ids(app));
            try(var store=new PhoneStore(app)){assertEquals(revision,store.get("todo_revision","0"));}
            controller.restart().start().resume();
            CollectionJob.WORK.submit(()->{}).get(10,java.util.concurrent.TimeUnit.SECONDS);
            heading.setText("Do not rebuild on later exits");
            controller.pause().stop();
            main.idleFor(java.time.Duration.ofSeconds(2));
            CollectionJob.WORK.submit(()->{}).get(10,java.util.concurrent.TimeUnit.SECONDS);
            heading=host.getViewFor(id).findViewById(R.id.todo_heading);
            assertEquals("Do not rebuild on later exits",heading.getText());
        }
    }
    @Test @Config(shadows=PhoneSharedTest.Usage.class)
    public void publishedAgainOnFirstLauncherVisitEvenWithoutOpeningTheApp()throws Exception{
        var app=RuntimeEnvironment.getApplication();
        var host=org.robolectric.Shadows.shadowOf(AppWidgetManager.getInstance(app));
        var home=new android.content.Intent(android.content.Intent.ACTION_MAIN).addCategory(android.content.Intent.CATEGORY_HOME);
        var launcher=new android.content.pm.ResolveInfo();
        launcher.activityInfo=new android.content.pm.ActivityInfo();
        launcher.activityInfo.packageName="example.home";
        launcher.activityInfo.name="example.home.Launcher";
        launcher.isDefault=true;
        org.robolectric.Shadows.shadowOf(app.getPackageManager()).addResolveInfoForIntent(home,launcher);
        org.robolectric.Shadows.shadowOf(app.getSystemService(android.os.UserManager.class)).setUserUnlocked(true);
        var main=org.robolectric.Shadows.shadowOf(android.os.Looper.getMainLooper());
        int id=host.createWidget(TodoWidget.class,R.layout.todo_widget);
        var controller=org.robolectric.Robolectric.buildService(ShieldService.class).create();
        try(var store=new PhoneStore(app)){
            store.put("enabled","true");
            controller.get().onServiceConnected();
            new TodoWidget().onReceive(app,new android.content.Intent(android.content.Intent.ACTION_MY_PACKAGE_REPLACED));
            main.idleFor(java.time.Duration.ofSeconds(10));
            CollectionJob.WORK.submit(()->{}).get(10,java.util.concurrent.TimeUnit.SECONDS);
            android.widget.TextView heading=host.getViewFor(id).findViewById(R.id.todo_heading);
            CharSequence expected=heading.getText();
            heading.setText("Host error");
            for(String pkg:new String[]{"example.reader","example.home"}){
                ShieldService.confirmApplication(pkg);
                for(int i=0;i<4;i++){
                    CollectionJob.WORK.submit(()->{}).get(10,java.util.concurrent.TimeUnit.SECONDS);
                    main.idle();
                }
                main.idleFor(java.time.Duration.ofSeconds(2));
                CollectionJob.WORK.submit(()->{}).get(10,java.util.concurrent.TimeUnit.SECONDS);
                heading=host.getViewFor(id).findViewById(R.id.todo_heading);
                assertEquals(pkg.equals("example.home")?expected:"Host error",heading.getText());
            }
        }finally{
            controller.destroy();
            CollectionJob.WORK.submit(()->{}).get(10,java.util.concurrent.TimeUnit.SECONDS);
        }
    }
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
