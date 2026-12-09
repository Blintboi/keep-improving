package hu.keepimproving.android;

import android.app.*;
import android.appwidget.*;
import android.content.*;
import android.net.Uri;
import android.os.Bundle;
import android.widget.*;
import java.util.*;

/** Native launcher widget: event-driven refreshes, OS-owned list and click intents. */
public final class TodoWidget extends AppWidgetProvider {
    private static String lastFingerprint="";
    static final String CHECK="hu.keepimproving.android.TODO_CHECK",ACTION="hu.keepimproving.android.TODO_ACTION",ROLLOVER="hu.keepimproving.android.TODO_DAY";
    static int[] ids(Context c){return AppWidgetManager.getInstance(c).getAppWidgetIds(new ComponentName(c,TodoWidget.class));}
    static void pin(MainActivity a){AppWidgetManager manager=AppWidgetManager.getInstance(a);if(manager.isRequestPinAppWidgetSupported())manager.requestPinAppWidget(new ComponentName(a,TodoWidget.class),null,null);else new AlertDialog.Builder(a).setTitle(a.t("Home screen widget","Kezdőképernyős widget")).setMessage(a.t("Long-press an empty area of your home screen, choose Widgets, then Keep Improving · Tasks.","Tartsd nyomva a kezdőképernyő egy üres részét, válaszd a Widgetek menüt, majd a Keep Improving · Teendők widgetet.")).setPositiveButton(android.R.string.ok,null).show();}
    @Override public void onUpdate(Context c,AppWidgetManager manager,int[] ids){update(c,true);}
    @Override public void onAppWidgetOptionsChanged(Context c,AppWidgetManager manager,int id,Bundle options){update(c,true);}
    @Override public void onDisabled(Context c){c.getSystemService(AlarmManager.class).cancel(alarm(c));}
    @Override public void onDeleted(Context c,int[] ids){var edit=TodoWidgetState.prefs(c).edit();for(int id:ids){edit.remove(Integer.toString(id));TodoWidgetBackground.delete(c,id);}edit.apply();}
    static PendingIntent alarm(Context c){return PendingIntent.getBroadcast(c,0,new Intent(c,TodoWidget.class).setAction(ROLLOVER),PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);}
    @Override public void onReceive(Context c,Intent intent){super.onReceive(c,intent);String action=intent.getAction();
        if(CHECK.equals(action)||ACTION.equals(action)){
            String id=intent.getStringExtra("todo");
            if(!"check".equals(intent.getStringExtra("operation"))||!intent.hasExtra("done")||id==null||!id.matches("[0-9a-f]{32}"))return;
            PendingResult pending=goAsync();CollectionJob.WORK.execute(()->{try(PhoneStore s=new PhoneStore(c)){
                PhoneTodos m=TodoWidgetActions.model(c,s,intent);
                if(TodoWidgetActions.apply(c,m,intent))TodoWidgetActions.changed(c,s);else update(c);
            }catch(Exception e){failed(c);}finally{pending.finish();}});
        }else if(ROLLOVER.equals(action)||Intent.ACTION_DATE_CHANGED.equals(action)||Intent.ACTION_TIMEZONE_CHANGED.equals(action)||Intent.ACTION_TIME_CHANGED.equals(action)||Intent.ACTION_MY_PACKAGE_REPLACED.equals(action))update(c,true);
    }
    static Intent tasks(Context c,int widget){
        return new Intent(c,MainActivity.class).putExtra("page",7).putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID,widget)
            .setData(Uri.parse("keepimproving://tasks/open/"+widget)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_CLEAR_TOP|Intent.FLAG_ACTIVITY_SINGLE_TOP);
    }
    static void failed(Context c){update(c,true);new android.os.Handler(android.os.Looper.getMainLooper()).post(()->Toast.makeText(c,PhoneLocale.text(PhoneLocale.context(c),"Could not save. Try again from the refreshed widget.","Nem sikerült menteni. Próbáld újra a frissült widgetből."),Toast.LENGTH_LONG).show());}
    static void update(Context c){update(c,false);}
    static int hostLayout(Context c,int apkVersion){
        // Some launchers try to reapply a new APK's RemoteViews to the old,
        // incompatible package context. Alternate the equivalent layout ID
        // once per installed APK version so the host inflates it from scratch.
        var prefs=c.getSharedPreferences("todo_widget_host",0);
        int previous=prefs.getInt("apk",0);
        boolean alternate=prefs.getBoolean("alternate",false);
        if(previous!=apkVersion){
            alternate=!alternate;
            prefs.edit().putInt("apk",apkVersion).putBoolean("alternate",alternate).apply();
        }
        return alternate?R.layout.todo_widget_rebound:R.layout.todo_widget;
    }
    static Intent adapterIntent(Context c,int id,int apkVersion){
        return new Intent(c,TodoWidgetService.class).putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID,id)
                .setData(Uri.parse("keepimproving://tasks/list/"+id+"/apk/"+apkVersion));
    }
    static synchronized void update(Context c,boolean force){
        c=PhoneLocale.context(c);int[] ids=ids(c);if(ids.length==0)return;String fingerprint,scope;
        try(PhoneStore s=new PhoneStore(c)){scope=PhoneTodos.scope(Vault.read(c));fingerprint=Arrays.toString(ids)+scope+s.get("todo_revision","0")+PhoneRuntime.day(s,System.currentTimeMillis())+s.get("day_start","0")+c.getSharedPreferences("ui",0).getString("language","")+TodoWidgetState.fingerprint(c)+TodoWidgetBackground.fingerprint(c);}catch(Exception e){return;}
        if(!force&&fingerprint.equals(lastFingerprint))return;AppWidgetManager manager=AppWidgetManager.getInstance(c);
        int layout=hostLayout(c,BuildConfig.VERSION_CODE);
        for(int id:ids){
            RemoteViews views=new RemoteViews(c.getPackageName(),layout);
            String open=PhoneLocale.text(c,"Open task list","Teendőlista megnyitása");
            views.setTextViewText(R.id.todo_heading,c.getString(R.string.tasks));
            views.setContentDescription(R.id.todo_heading,open);
            views.setTextViewText(R.id.todo_empty,PhoneLocale.text(c,"No tasks to show. Open task list","Nincs megjeleníthető teendő. Teendőlista megnyitása"));
            PendingIntent tasks=PendingIntent.getActivity(c,id,tasks(c,id),PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);
            for(int target:new int[]{R.id.todo_surface,R.id.todo_heading,R.id.todo_empty})views.setOnClickPendingIntent(target,tasks);
            TodoWidgetBackground.apply(c,id,views);
            Intent adapter=adapterIntent(c,id,BuildConfig.VERSION_CODE);views.setRemoteAdapter(R.id.todo_list,adapter);views.setEmptyView(R.id.todo_list,R.id.todo_empty);
            PendingIntent clicks=PendingIntent.getActivity(c,id,new Intent(c,TodoWidgetTap.class).setData(Uri.parse("keepimproving://tasks/action/"+id)),PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_MUTABLE);
            views.setPendingIntentTemplate(R.id.todo_list,clicks);manager.updateAppWidget(id,views);
        }
        manager.notifyAppWidgetViewDataChanged(ids,R.id.todo_list);lastFingerprint=fingerprint;
        try(PhoneStore s=new PhoneStore(c)){long next=PhoneRules.nextDay(System.currentTimeMillis(),(int)s.number("day_start",0),java.time.ZoneId.systemDefault());c.getSystemService(AlarmManager.class).set(AlarmManager.RTC,next,alarm(c));}
    }
}
