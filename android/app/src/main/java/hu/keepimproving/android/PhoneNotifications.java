package hu.keepimproving.android;
import android.app.*;
import android.content.*;
import android.database.Cursor;
import android.graphics.Color;
import android.os.Build;
import org.json.*;

final class PhoneNotifications {
    // null means that a notification from a previous process may still exist.
    private static String timerSignature,budgetSignature;
    private static String lastActiveBudget="",lastPackage="",lastSite="";
    private static boolean lastGame;
    private static boolean budgetInPanel;
    private static long budgetCheckedAt;
    private static String labelPackage="",labelLanguage="",label="";
    private static long lastCleanup=-1;
    static boolean allowed(Context context) {return context.getSystemService(NotificationManager.class).areNotificationsEnabled()&&(Build.VERSION.SDK_INT<33||context.checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS)==android.content.pm.PackageManager.PERMISSION_GRANTED);}
    static String t(Context c,String en,String hu){return PhoneLocale.text(c,en,hu);}
    static void channels(Context base) {
        PhoneNotificationChannels.ensure(PhoneLocale.context(base));
    }
    static int identifier(String id){return 1000+(id.hashCode()&0x3fffffff);}
    static void cancel(Context context,String id){context.getSystemService(NotificationManager.class).cancel(identifier(id));}
    static PendingIntent open(Context context,int page,String identity) {return PendingIntent.getActivity(context,identifier(identity),new Intent(context,MainActivity.class).setData(android.net.Uri.parse("keepimproving://open/"+identity)).putExtra("page",page).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP|Intent.FLAG_ACTIVITY_SINGLE_TOP),PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);}
    private static PendingIntent openBudget(Context context,String id) {
        return PendingIntent.getActivity(context,101,new Intent(context,MainActivity.class)
                .setData(android.net.Uri.parse("keepimproving://open/budget-counter"))
                .putExtra("page",2).putExtra("budgetId",id).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP|Intent.FLAG_ACTIVITY_SINGLE_TOP),
                PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);
    }
    private static PendingIntent action(Context context,String command,String token,String notice) {return PendingIntent.getBroadcast(context,identifier(command+token+notice),new Intent(context,ReminderReceiver.class).setAction(command).putExtra("token",token).putExtra("notice",notice),PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);}
    private static boolean currentDailyExpiryNotice(Context context,PhoneStore store,String id,long now) {
        String[] parts=id.split(":",3);
        if(parts.length!=3)return false;
        JSONArray rules=store.rules("budget");
        for(int i=0;i<rules.length();i++){
            JSONObject rule=rules.optJSONObject(i);
            if(rule==null||!rule.optString("id").equals(parts[1]))continue;
            if(BraveSiteTracker.hasSites(rule)&&!BraveSiteTracker.active(context,store)){
                rule=PhoneRules.copy(rule);rule.remove("_braveSites");
            }
            String day=PhoneRules.day(now,rule.optInt("renewal",(int)store.number("day_start",0)),java.time.ZoneId.systemDefault());
            return day.equals(parts[2])&&PhoneRules.active(rule,day)&&PhoneRules.dailyExpiryNoticeEnabled(rule)&&PhoneShared.applies(store,rule.optJSONObject("devices"));
        }
        return false;
    }
    static void deliver(Context base,PhoneStore store) {
        long elapsed=android.os.SystemClock.elapsedRealtime();
        if(lastCleanup<0||elapsed-lastCleanup>=86400000L){
            store.getWritableDatabase().delete("notices","at<? AND delivered=1",new String[]{Long.toString(System.currentTimeMillis()-30*86400000L)});
            lastCleanup=elapsed;
        }
        try(Cursor cursor=store.getReadableDatabase().rawQuery("SELECT id,value,at FROM notices WHERE delivered=0 ORDER BY at LIMIT 30",null)) {
            if(!cursor.moveToFirst()||!allowed(base))return;
            Context c=PhoneLocale.context(base);PhoneNotificationChannels.ensure(c);
            NotificationManager manager=base.getSystemService(NotificationManager.class);
            do {
                String id=cursor.getString(0);JSONObject row=PhoneRules.object(cursor.getString(1)),details=row.optJSONObject("details");if(details==null)details=new JSONObject();
                // Mark before display. Repeating the same persisted event cannot ring again.
                store.getWritableDatabase().execSQL("UPDATE notices SET delivered=1 WHERE id=?",new Object[]{id});
                long now=System.currentTimeMillis();
                if(now-cursor.getLong(2)>86400000L)continue;
                if(id.startsWith("budget_end:")&&!currentDailyExpiryNotice(c,store,id,now))continue;
                String title=row.optString("title"),text=row.optString("text");
                if(id.startsWith("focus_")||id.startsWith("break_done:")) {
                    title=t(c,"Focus mode","Fókusz mód");text=switch(text){case "focus_break"->t(c,"Focus complete. Time for a break.","Fókusz kész. Ideje szünetet tartani.");case "break_done"->t(c,"Break complete. Start the next focus session when ready.","A szünet véget ért. Indítsd a következő fókuszt, amikor készen állsz.");default->t(c,"Focus session complete.","Fókuszszakasz befejezve.");};
                } else if(id.startsWith("budget:"))text=t(c,"You have reached a reminder in this budget.","Elérted a keretben beállított figyelmeztetést.");
                else if(id.startsWith("budget_end:"))text=t(c,"Your daily budget has run out.","Elfogyott a napi kereted.");
                else if(id.startsWith("budget_break:"))text=t(c,"Time for your scheduled break.","Ideje megtartani a beállított szünetet.");
                if(title.isBlank())title=t(c,"Reminder","Emlékeztető");
                if(text.isBlank())text=switch(details.optString("template")) {
                    case "warning"->t(c,"Your daily game allowance is nearly used up.","Hamarosan elfogy a napi játékkereted.");
                    case "limit","session"->t(c,"Your daily game allowance has run out. Time to finish playing.","Elfogyott a napi játékkereted. Ideje befejezni a játékot.");
                    case "bedtime"->t(c,"Finish what you are doing and get ready for bed.","Fejezd be, amit csinálsz, és készülj a lefekvésre.");
                    default->t(c,"Your scheduled reminder is due.","Elérkezett a beállított emlékeztetőd ideje.");
                };
                Notification.Builder b=new Notification.Builder(c,row.optBoolean("sound",true)?PhoneNotificationChannels.REMINDERS:PhoneNotificationChannels.QUIET).setSmallIcon(R.drawable.ic_notification).setColor(Color.rgb(125,229,191)).setContentTitle(title).setContentText(text)
                    .setStyle(new Notification.BigTextStyle().bigText(text)).setContentIntent(open(c,3,id)).setAutoCancel(true).setOnlyAlertOnce(true).setShowWhen(true).setWhen(cursor.getLong(2));
                if(details.optInt("timeout")>0)b.setTimeoutAfter(details.optInt("timeout")*1000L);
                if(row.optString("action").equals("focus"))b.addAction(new Notification.Action.Builder(null,t(c,"Start focus","Fókusz indítása"),action(c,"notice.focus","",id)).build());
                else if(row.optString("action").equals("app")) {Intent intent=c.getPackageManager().getLaunchIntentForPackage(details.optString("package"));if(intent!=null)b.setContentIntent(PendingIntent.getActivity(c,identifier(id),intent,PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE));}
                try{manager.notify(identifier(id),b.build());}catch(SecurityException ignored){}
            }while(cursor.moveToNext());
        }
    }
    static void timer(Context base,JSONObject state) {
        NotificationManager manager=base.getSystemService(NotificationManager.class);
        if(!state.optBoolean("running")){if(!"".equals(timerSignature))manager.cancel(100);timerSignature="";return;}
        String token=state.optString("token"),phaseKey=token+":"+state.optString("phase");
        if(phaseKey.equals(base.getSharedPreferences("notification_cards",0).getString("dismissed_focus","")))return;
        long end=state.optLong("wall")+state.optLong("remaining");
        String language=PhoneLocale.language(base),signature=phaseKey+":"+(end/1000)+":"+language;
        if(signature.equals(timerSignature)||!allowed(base))return;
        Context c=PhoneLocale.context(base);PhoneNotificationChannels.ensure(c);
        String title=state.optString("phase").equals("work")?t(c,"Focus in progress","Fókusz folyamatban"):t(c,"Break in progress","Szünet folyamatban");
        Notification.Builder b=new Notification.Builder(c,PhoneNotificationChannels.FOCUS).setSmallIcon(R.drawable.ic_notification).setColor(Color.rgb(125,229,191)).setContentTitle(title).setContentText(t(c,"Tap to open the timer","Koppints az időzítő megnyitásához"))
            .setDeleteIntent(action(c,"focus.dismiss",phaseKey,"")).setOnlyAlertOnce(true).setWhen(end).setUsesChronometer(true).setChronometerCountDown(true).setContentIntent(open(c,4,"focus"));
        b.addAction(new Notification.Action.Builder(null,t(c,"Pause","Szüneteltetés"),action(c,"pause",token,"")).build());
        b.addAction(new Notification.Action.Builder(null,t(c,"Stop","Leállítás"),action(c,"stop",token,"")).build());
        try{manager.notify(100,b.build());timerSignature=signature;}catch(SecurityException ignored){}
    }
    static void budget(Context base,PhoneStore store,PhoneRuntime.State state,String pkg,boolean game,long now){
        budget(base,store,state,pkg,game,"",now,false);
    }
    static void clearBudget(Context c){
        if(!"".equals(budgetSignature))c.getSystemService(NotificationManager.class).cancel(101);
        budgetSignature="";lastActiveBudget="";lastPackage="";lastSite="";
    }
    private static String appLabel(Context c,String pkg){
        String language=c.getResources().getConfiguration().getLocales().get(0).toLanguageTag();
        if(!pkg.equals(labelPackage)||!language.equals(labelLanguage)){
            var pm=c.getPackageManager();
            try{label=pm.getApplicationLabel(pm.getApplicationInfo(pkg,0)).toString();}
            catch(android.content.pm.PackageManager.NameNotFoundException e){label=pkg;}
            labelPackage=pkg;labelLanguage=language;
        }
        return label;
    }
    static void budget(Context base,PhoneStore store,PhoneRuntime.State state,String pkg,boolean game,String braveHost,long now,boolean systemPanel){
        if(systemPanel){pkg=lastPackage;braveHost=lastSite;game=lastGame;}
        if(pkg.isEmpty()||state.budgets().isEmpty()||!store.get("budget_counter","true").equals("true")||
                !store.get("enabled","false").equals("true")||PhoneRules.contains(PhoneRules.array(store.get("excluded","[]")),pkg)||
                state.decision().blocked()||state.question()!=null||pkg.equals(ShieldService.coveredPackage())){
            clearBudget(base);return;
        }
        PhoneRuntime.BudgetView selected=null;PhoneRules.Counter counter=null;
        int renewal=(int)store.number("day_start",0);
        for(var view:state.budgets()){
            JSONObject rule=view.rule();String id=rule.optString("id");
            if(systemPanel&&!id.equals(lastActiveBudget)||PhoneOpeningChoice.freeFor(id))continue;
            boolean siteMatch=BraveSiteTracker.PACKAGE.equals(pkg)&&BraveSiteTracker.matches(rule,braveHost);
            if(!PhoneRules.matches(rule,pkg,game)&&!siteMatch)continue;
            if(systemPanel&&siteMatch&&!BraveSiteTracker.active(base,store))continue;
            String day=PhoneRules.day(now,rule.optInt("renewal",renewal),java.time.ZoneId.systemDefault());
            if(!PhoneRules.active(rule,day)||!PhoneShared.applies(store,rule.optJSONObject("devices")))continue;
            PhoneRules.Counter value=view.result().counter();
            boolean daily=rule.optBoolean("limit")&&PhoneRules.limit(rule)>0;
            if(daily) {
                long left=Math.max(0,PhoneRules.limit(rule)-view.used());
                // Keep showing a configured daily allowance, but don't let a spent
                // tracking-only cap hide a later real restriction or an active break.
                if(left>0||value==null)
                    value=PhoneRules.Counter.sooner(value,new PhoneRules.Counter(PhoneRules.CounterKind.USAGE,left));
            }
            if(selected==null||value!=null
                    &&(counter==null||PhoneRules.Counter.sooner(counter,value)==value)){
                selected=view;counter=value;
            }
        }
        if(selected==null||!allowed(base)){clearBudget(base);return;}
        lastActiveBudget=selected.rule().optString("id");lastPackage=pkg;lastSite=braveHost;lastGame=game;
        Context c=PhoneLocale.context(base);
        long remaining=counter==null?0:counter.remaining();
        boolean timed=counter!=null&&counter.timed();
        boolean wallClock=timed&&counter.kind()!=PhoneRules.CounterKind.USAGE;
        boolean observedSite=BraveSiteTracker.PACKAGE.equals(pkg)&&BraveSiteTracker.matches(selected.rule(),braveHost);
        boolean usageRunning=timed&&!wallClock&&!systemPanel&&(ShieldService.connected()||observedSite)&&PhoneUsage.allowed(base);
        boolean running=remaining>0&&(usageRunning||wallClock);
        String id=selected.rule().optString("id"),name=selected.rule().optString("name");long end=now+remaining;
        String status,subText="",display="";
        if(counter==null)status=t(c,"Budget active","Aktív keret");
        else if(counter.kind()==PhoneRules.CounterKind.SESSIONS){
            status=t(c,"Remaining openings: ","Hátralévő megnyitások: ")+remaining;
        }else if(counter.kind()==PhoneRules.CounterKind.REACHED||remaining==0){
            status=t(c,"Budget reached","Elfogyott a keret");
        }else{
            subText=switch(counter.kind()){
                case CLOCK -> t(c,"Until restriction","A korlátozásig");
                case BREAK -> t(c,"Until the break ends","A szünet végéig");
                default -> t(c,"Time remaining","Hátralévő idő");
            };
            if(usageRunning){
                // Some notification layouts omit the live chronometer in the header.
                // A minute estimate stays readable in those layouts without per-second posts.
                long minutes=(remaining+30_000)/60_000;
                status=remaining<60_000?t(c,"Less than 1 min left","Kevesebb mint 1 perc van hátra"):
                        String.format(java.util.Locale.ROOT,t(c,"About %d min left","Kb. %d perc van hátra"),minutes);
            }else if(wallClock)status=subText;
            else status=systemPanel||ShieldService.connected()?t(c,"Counting paused","A számlálás szünetel"):t(c,"Last measured remaining time","Legutóbb mért hátralévő idő");
            if(!running){
                long seconds=(remaining+999)/1000;
                display=String.format(java.util.Locale.ROOT,"%d:%02d:%02d · ",seconds/3600,(seconds/60)%60,seconds%60);
            }
        }
        if(selected.rule().has("devices"))status=t(c,"Shared allowance · ","Közös keret · ")+status;
        String subject=BraveSiteTracker.matches(selected.rule(),braveHost)?braveHost:appLabel(c,pkg);
        if(!subject.equalsIgnoreCase(name))subText=subText.isEmpty()?subject:subject+" · "+subText;
        String signature=id+":"+name+":"+subText+":"+status+":"+running+":"+(running?end/1000:display)+":"+c.getResources().getConfiguration().getLocales().get(0).getLanguage();
        // Android may remove an ongoing card. Check on shade transitions and, while
        // this budget remains active, occasionally on an existing runtime refresh.
        var manager=base.getSystemService(NotificationManager.class);
        long uptime=android.os.SystemClock.elapsedRealtime();
        boolean panelChanged=budgetInPanel!=systemPanel;
        budgetInPanel=systemPanel;
        if(signature.equals(budgetSignature)){
            if(!panelChanged&&uptime-budgetCheckedAt<10_000)return;
            budgetCheckedAt=uptime;
            for(var posted:manager.getActiveNotifications())if(posted.getId()==101&&posted.getTag()==null)return;
        }
        PhoneNotificationChannels.ensure(c);
        Notification.Builder b=new Notification.Builder(c,PhoneNotificationChannels.BUDGET).setSmallIcon(R.drawable.ic_notification).setColor(Color.rgb(125,229,191)).setContentTitle(name)
            .setSubText(subText).setContentText(display+status).setOnlyAlertOnce(true).setOngoing(true).setCategory(Notification.CATEGORY_PROGRESS)
            .setContentIntent(openBudget(c,id)).setShowWhen(running).setUsesChronometer(running).setChronometerCountDown(true).setWhen(end);
        try{manager.notify(101,b.build());budgetSignature=signature;budgetCheckedAt=uptime;}catch(SecurityException ignored){}
    }
}
