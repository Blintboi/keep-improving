package hu.keepimproving.android;

import android.app.Notification;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.provider.Settings;

/** Enabled accessibility services can remain disconnected after a process crash. */
final class ProtectionHealth {
    static final int NOTICE=103;
    private static final String KEY="disconnected_services";

    static boolean enabled(Context context,Class<?> service){
        ComponentName target=new ComponentName(context,service);
        String services=Settings.Secure.getString(context.getContentResolver(),Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES);
        if(services!=null)for(String name:services.split(":"))
            if(target.equals(ComponentName.unflattenFromString(name)))return true;
        return false;
    }

    // Called by existing collection jobs and foreground refreshes. No additional
    // alarms or resident service. Dismissal lasts until the next disconnection.
    static void update(Context context,boolean questions,boolean sites){
        var prefs=context.getSharedPreferences("notification_cards",0);
        int previous=prefs.getInt(KEY,0);
        boolean shield=questions&&!ShieldService.connected()&&enabled(context,ShieldService.class);
        boolean brave=sites&&!BraveSiteService.connected()&&BraveSiteService.enabled(context);
        int missing=(shield?1:0)|(brave?2:0);
        if(missing==previous)return;
        var manager=context.getSystemService(NotificationManager.class);
        if(missing==0){
            manager.cancel(NOTICE);
            prefs.edit().remove(KEY).apply();
            return;
        }
        if(!PhoneNotifications.allowed(context))return;
        Context c=PhoneLocale.context(context);
        PhoneNotificationChannels.ensure(c);
        String title=shield?PhoneLocale.text(c,"Opening questions are paused","A megnyitási kérdések nem működnek")
                :PhoneLocale.text(c,"Brave tracking is paused","A Brave mérése leállt");
        String services=shield&&brave?PhoneLocale.text(c,"both Keep Improving services","mindkét Keep Improving szolgáltatást")
                :c.getString(shield?R.string.protection_label:R.string.brave_site_label);
        String text=PhoneLocale.text(c,"In Accessibility, turn off and back on: "+services,
                "A Kisegítő lehetőségeknél kapcsold ki, majd vissza: "+services);
        Intent settings=new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS);
        PendingIntent open=PendingIntent.getActivity(c,NOTICE,settings,PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT);
        manager.notify(NOTICE,new Notification.Builder(c,PhoneNotificationChannels.QUIET)
                .setSmallIcon(R.drawable.ic_notification).setContentTitle(title).setContentText(text)
                .setStyle(new Notification.BigTextStyle().bigText(text)).setContentIntent(open)
                .setOnlyAlertOnce(true).setAutoCancel(true).build());
        prefs.edit().putInt(KEY,missing).apply();
    }
}
