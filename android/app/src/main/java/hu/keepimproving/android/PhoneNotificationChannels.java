package hu.keepimproving.android;

import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Context;
import android.os.Build;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;

final class PhoneNotificationChannels {
    static final String REMINDERS="reminder_alerts", QUIET="quiet_alerts", FOCUS="focus_timer", BUDGET="budget_progress";
    private static String registeredLanguage;
    private static Context registeredApp;

    static synchronized void ensure(Context c) {
        String language=c.getResources().getConfiguration().getLocales().get(0).toLanguageTag();
        Context app=c.getApplicationContext();
        if(app==registeredApp&&language.equals(registeredLanguage))return;
        var manager=app.getSystemService(NotificationManager.class);
        Map<String,NotificationChannel> existing=new HashMap<>();
        for(var channel:manager.getNotificationChannels())existing.put(channel.getId(),channel);
        var channels=new ArrayList<NotificationChannel>();
        channels.add(channel(existing,REMINDERS,"reminders",PhoneLocale.text(c,"Reminders and limits","Emlékeztetők és korlátok"),NotificationManager.IMPORTANCE_HIGH));
        channels.add(channel(existing,QUIET,"quiet",PhoneLocale.text(c,"Quiet reminders","Csendes emlékeztetők"),NotificationManager.IMPORTANCE_DEFAULT));
        channels.add(channel(existing,FOCUS,"focus",PhoneLocale.text(c,"Focus timer","Fókuszidőzítő"),NotificationManager.IMPORTANCE_LOW));
        String oldBudget=existing.containsKey("active_budget")?"active_budget":"budget_counter";
        channels.add(channel(existing,BUDGET,oldBudget,PhoneLocale.text(c,"Budget counter","Keret számlálója"),NotificationManager.IMPORTANCE_DEFAULT));
        manager.createNotificationChannels(channels);
        // Existing unread alerts can still be swiped. Retire their old channels
        // only after Android has removed the last notification using them.
        var retired=new HashSet<>(java.util.Arrays.asList("reminders","quiet","focus","budget_counter","active_budget"));
        retired.retainAll(existing.keySet());
        if(!retired.isEmpty()){
            for(var entry:manager.getActiveNotifications())retired.remove(entry.getNotification().getChannelId());
            for(String id:retired)manager.deleteNotificationChannel(id);
        }
        registeredApp=app;registeredLanguage=language;
    }

    private static NotificationChannel channel(Map<String,NotificationChannel> existing,String id,String oldId,String name,int importance){
        var current=existing.get(id);
        if(current!=null){current.setName(name);return current;}
        var old=existing.get(oldId);
        int level=old==null?importance:old.getImportance();
        // Android fixes importance when a channel is created. Migrate only the
        // previous app default when Android can distinguish it from a user's choice.
        if(BUDGET.equals(id)&&old!=null&&level==NotificationManager.IMPORTANCE_LOW
                &&Build.VERSION.SDK_INT>=29&&!old.hasUserSetImportance())level=importance;
        var result=new NotificationChannel(id,name,level);
        result.setShowBadge(false);
        if(old==null){
            if(!REMINDERS.equals(id))result.setSound(null,null);
        }else{
            result.setSound(old.getSound(),old.getAudioAttributes());
            result.setLightColor(old.getLightColor());result.enableLights(old.shouldShowLights());
            if(Build.VERSION.SDK_INT>=35)result.setVibrationEffect(old.getVibrationEffect());
            else result.setVibrationPattern(old.getVibrationPattern());
            result.enableVibration(old.shouldVibrate());
            result.setLockscreenVisibility(old.getLockscreenVisibility());
            result.setBypassDnd(old.canBypassDnd());
            result.setGroup(old.getGroup());
        }
        return result;
    }
}
