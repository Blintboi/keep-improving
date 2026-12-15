package hu.keepimproving.android;

import android.app.AppOpsManager;
import android.app.KeyguardManager;
import android.app.usage.UsageEvents;
import android.app.usage.UsageStatsManager;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.os.PowerManager;
import android.os.Process;
import android.os.UserManager;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.HashMap;

final class PhoneUsage {
    record App(String name,boolean game) {}
    static boolean allowed(Context context) {
        return context.getSystemService(AppOpsManager.class).checkOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS,Process.myUid(),context.getPackageName())==AppOpsManager.MODE_ALLOWED;
    }
    static void collect(Context context,PhoneStore store) {
        if(!store.get("enabled","false").equals("true")||!context.getSystemService(UserManager.class).isUserUnlocked()) return;
        if(!allowed(context)) {store.resetCursor(System.currentTimeMillis());store.put("access_missing","true");return;}
        if(store.get("access_missing","false").equals("true")) {store.resetCursor(System.currentTimeMillis());store.put("access_missing","false");}
        var observed=new UsageLedger.Visibility(context.getSystemService(PowerManager.class).isInteractive(),
            context.getSystemService(KeyguardManager.class).isKeyguardLocked());
        long now=System.currentTimeMillis(); ZoneId zone=ZoneId.systemDefault();
        long start=store.number("cursor",LocalDate.now().atStartOfDay(zone).toInstant().toEpochMilli());
        String pkg=store.get("active",""),activity=store.get("activity","");
        if(start>now) { store.resetCursor(now); return; }
        // Android retains events only for a few days. Never extrapolate an old active app across a gap.
        if(now-start>3*86400000L) { start=now-3*86400000L; pkg=""; activity=""; store.put("history_gap","true"); }
        // One-time repair uses retained lifecycle evidence, never recredits old usage.
        boolean repairSessions=!store.get("session_activity_boundaries_v1","false").equals("true");
        long eventsStart=repairSessions?Math.min(start,Math.max(store.number("sessions_since",now),now-3*86400000L)):start;
        // On upgrade or measurement reset bootstrap the screen gate, without replaying
        // earlier usage or session rows. Normal passes use the saved checkpoint.
        String display=store.get("usage_screen_on","");
        String keyguard=store.get("usage_keyguard_locked","");
        boolean seed=display.isEmpty()||keyguard.isEmpty()||start==now-3*86400000L;
        long sessionStart=eventsStart;
        if(seed)eventsStart=Math.min(start,now-3*86400000L);
        UsageEvents source=context.getSystemService(UsageStatsManager.class).queryEvents(eventsStart,now);
        if(source==null) return;
        ArrayList<UsageLedger.Event> events=new ArrayList<>(); UsageEvents.Event event=new UsageEvents.Event();
        int sessionIndex=0;
        while(source.hasNextEvent()) {
            source.getNextEvent(event); int type=event.getEventType();
            if(UsageLedger.relevant(type)){
                if(event.getTimeStamp()<sessionStart)sessionIndex++;
                events.add(new UsageLedger.Event(event.getTimeStamp(),type,event.getPackageName()==null?"":event.getPackageName(),event.getClassName()==null?"":event.getClassName()));
            }
        }
        var visibility=seed?UsageLedger.visibilityAt(events,start)
            :new UsageLedger.Visibility(Boolean.parseBoolean(display),Boolean.parseBoolean(keyguard));
        if(seed&&!visibility.visible()){pkg="";activity="";}
        // Confirmed application windows close stale foreground slices. Only real
        // Android lifecycle events go to the session-opening counter below.
        var accounting=UsageLedger.withWindows(events,ShieldService.windowsSince(start,now));
        var result=UsageLedger.collect(new UsageLedger.State(start,pkg,activity,visibility),accounting,now,zone,(int)store.number("day_start",0),observed);
        PackageManager pm=context.getPackageManager();
        Intent home=new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME);
        var launcher=pm.resolveActivity(home,PackageManager.MATCH_DEFAULT_ONLY);
        String homePackage=launcher==null?"":launcher.activityInfo.packageName;
        if(!homePackage.isEmpty()&&homePackage.equals(ShieldService.foregroundPackage()))TodoWidget.afterHostReturn(context);
        HashMap<String,App> metadata=new HashMap<>();
        var excluded=PhoneRules.array(store.get("excluded","[]"));var games=PhoneRules.array(store.get("game_apps","[]"));
        var db=store.getWritableDatabase(); db.beginTransaction();
        try {
            for(var slice:result.slices()) {
                if(slice.pkg().equals(context.getPackageName())||slice.pkg().equals(homePackage)||slice.pkg().equals("com.android.systemui")||slice.pkg().equals("android")) continue;
                if(PhoneRules.contains(excluded,slice.pkg()))continue;
                App app=metadata.get(slice.pkg());
                if(app==null) {
                    try {
                        ApplicationInfo info=pm.getApplicationInfo(slice.pkg(),0);
                        app=new App(pm.getApplicationLabel(info).toString(),info.category==ApplicationInfo.CATEGORY_GAME);
                    } catch(PackageManager.NameNotFoundException e) { app=new App(slice.pkg(),false); }
                    metadata.put(slice.pkg(),app);
                }
                var visible=CoverageLedger.parts(store.coverage(slice.pkg(),slice.start(),slice.start()+slice.millis()),slice.start(),slice.start()+slice.millis());
                long allowed=0;for(var part:visible){allowed+=part.end()-part.start();SessionCounts.record(store,slice.pkg(),part.start(),part.end());}
                boolean isGame=(app.game()||PhoneRules.contains(games,slice.pkg()))&&!PhoneRules.contains(PhoneRules.array(store.get("nongame_apps","[]")),slice.pkg());
                PhoneShared.credit(store,slice,isGame);
                if(allowed>0)store.add(new UsageLedger.Slice(slice.day(),slice.pkg(),allowed),app.name(),isGame);
            }
            SessionTransitions.reconcile(store,events.subList(sessionIndex,events.size()),now,repairSessions);
            store.put("session_activity_boundaries_v1","true");
            store.put("cursor",Long.toString(result.state().cursor())); store.put("active",result.state().pkg()); store.put("activity",result.state().activity());
            store.put("usage_screen_on",Boolean.toString(result.state().visibility().screenOn()));
            store.put("usage_keyguard_locked",Boolean.toString(result.state().visibility().locked()));
            db.delete("coverage","finish>0 AND finish<=?",new String[]{Long.toString(now)});
            if(store.get("started","").isEmpty()) store.put("started",LocalDate.now().toString());
            db.setTransactionSuccessful();
        } finally { db.endTransaction(); }
    }
}
