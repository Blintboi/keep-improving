package hu.keepimproving.android;

import android.app.*;
import android.content.*;
import android.database.Cursor;
import android.os.*;
import android.provider.Settings;
import org.json.*;
import java.time.*;
import java.util.*;

/** All calls use CollectionJob.WORK. Counters, transitions and delivery receipts are durable. */
final class PhoneRuntime {
    private static boolean recovered;
    static final String CHANGED="hu.keepimproving.android.STATE_CHANGED";
    record BudgetView(JSONObject rule,long used,PhoneRules.Result result,long sessions) { BudgetView(JSONObject rule,long used,PhoneRules.Result result){this(rule,used,result,0);} }
    record Decision(String pkg,boolean blocked,boolean focus,boolean pause,String title,long until,int allowance,List<String> groups,boolean siteOnly,String pending,String host) {
        Decision(String pkg,boolean blocked,boolean focus,boolean pause,String title,long until,int allowance,List<String> groups,boolean siteOnly,String pending){this(pkg,blocked,focus,pause,title,until,allowance,groups,siteOnly,pending,"");}
        Decision(String pkg,boolean blocked,boolean focus,boolean pause,String title,long until,int allowance,List<String> groups,boolean siteOnly){this(pkg,blocked,focus,pause,title,until,allowance,groups,siteOnly,"");}
        Decision(String pkg,boolean blocked,boolean focus,boolean pause,String title,long until,int allowance,List<String> groups){this(pkg,blocked,focus,pause,title,until,allowance,groups,false);}
        static Decision clear(String pkg){return new Decision(pkg,false,false,false,"",0,0,List.of());}
    }
    record State(JSONObject focus,JSONObject config,List<BudgetView> budgets,JSONArray reminders,int rounds,long next,Decision decision,PhoneOpeningChoice.Question question) {
        State(JSONObject focus,JSONObject config,List<BudgetView> budgets,JSONArray reminders,int rounds,long next,Decision decision){
            this(focus,config,budgets,reminders,rounds,next,decision,null);
        }
    }
    static PhoneFocus.Time now(Context context) {return new PhoneFocus.Time(System.currentTimeMillis(),SystemClock.elapsedRealtime(),Settings.Global.getInt(context.getContentResolver(),Settings.Global.BOOT_COUNT,0));}
    static String day(PhoneStore store,long now){return PhoneRules.day(now,(int)store.number("day_start",0),ZoneId.systemDefault());}
    static boolean game(Context context,PhoneStore store,String pkg) {
        if(pkg.isEmpty())return false;
        return game(context,pkg,PhoneRules.array(store.get("game_apps","[]")),PhoneRules.array(store.get("nongame_apps","[]")));
    }
    static boolean game(Context context,String pkg,JSONArray games,JSONArray nongames) {
        if(PhoneRules.contains(nongames,pkg))return false;
        if(PhoneRules.contains(games,pkg))return true;
        try{return context.getPackageManager().getApplicationInfo(pkg,0).category==android.content.pm.ApplicationInfo.CATEGORY_GAME;}catch(Exception e){return false;}
    }
    static State refresh(Context context,boolean startup) {
        return refresh(context,startup,now(context));
    }
    static State refresh(Context context,boolean startup,PhoneFocus.Time time) {
        try(PhoneStore store=new PhoneStore(context)) {
            if(!recovered){
                store.getWritableDatabase().execSQL("UPDATE coverage SET finish=? WHERE finish=0 AND id<>?",new Object[]{System.currentTimeMillis(),ShieldService.activeCoverId()});
                store.restoreCachedChoiceTime();recovered=true;
            }
            PhoneUsage.collect(context,store);
            int renewal=(int)store.number("day_start",0);ZoneId zone=ZoneId.systemDefault();String day=day(store,time.wall());
            JSONObject config=store.json("focus_config",PhoneFocus.defaults()),focus=store.json("focus_timer",PhoneFocus.state(config));
            JSONArray rules=store.rules("budget"),reminders=store.rules("reminder");List<PhoneRules.Notice> notices=new ArrayList<>();List<PhoneFocus.Completion> completions=new ArrayList<>();List<BudgetView> views=new ArrayList<>();
            long visitNumber=ShieldService.visitNumber();
            String foreground=ShieldService.foregroundPackage();
            String pkg=foreground.isEmpty()?store.get("active",""):foreground;
            boolean interactive=context.getSystemService(PowerManager.class).isInteractive()&&!context.getSystemService(KeyguardManager.class).isKeyguardLocked();
            BraveSiteService.Window window=BraveSiteService.window();
            boolean braveEnabled=BraveSiteTracker.active(context,store);
            String cardPackage=interactive&&(!foreground.isEmpty()||braveEnabled)?budgetCardPackage(foreground,window):"";
            boolean systemPanel=interactive&&"com.android.systemui".equals(cardPackage);
            if(!interactive||AppCatalog.safe(context,pkg))pkg="";boolean game=game(context,store,pkg);
            String braveHost=braveEnabled&&pkg.equals(BraveSiteTracker.PACKAGE)?BraveSiteTracker.current(store,time.wall()):"";
            boolean enabled=store.get("enabled","false").equals("true");
            boolean measuring=enabled&&!PhoneRules.contains(PhoneRules.array(store.get("excluded","[]")),pkg);
            boolean protection=enabled&&ShieldService.connected();
            boolean eligible=protection&&measuring;
            PhoneOpeningChoice.begin(eligible?pkg:"",eligible?braveHost:"",systemPanel,visitNumber);
            ShieldTargets targets=protection?new ShieldTargets(store):null;
            boolean questions=false,siteQuestions=false;
            long next=Long.MAX_VALUE;Decision decision=Decision.clear(pkg);List<String> blocked=new ArrayList<>(),breaks=new ArrayList<>();String title="";long until=0;int allowance=60,breakMinutes=60;boolean packageBlocked=false;String pending="";
            int rounds;
            var db=store.getWritableDatabase();db.beginTransaction();
            try {
                PhoneFocus.advance(focus,config,time,renewal,zone,completions,notices);
                boolean focusWork=focus.optBoolean("running")&&focus.optString("phase").equals("work");
                if(targets!=null&&focusWork)targets.addPackages(config.optJSONArray("apps"));
                boolean packageFocus=focusWork&&PhoneRules.contains(config.optJSONArray("apps"),pkg),siteFocus=false;
                if(focusWork)for(int i=0;i<rules.length();i++){
                    JSONObject rule=rules.optJSONObject(i);
                    if(rule==null||!PhoneRules.contains(config.optJSONArray("groups"),rule.optString("id")))continue;
                    packageFocus|=PhoneRules.matches(rule,pkg,game);siteFocus|=BraveSiteTracker.matches(rule,braveHost);
                }
                boolean focusBlock=packageFocus||siteFocus;
                for(var c:completions)db.execSQL("INSERT OR IGNORE INTO focus_rounds VALUES (?,?,?,?)",new Object[]{c.day(),c.token(),c.round(),c.at()});
                store.put("focus_timer",focus.toString());
                if(focus.optBoolean("running"))next=time.wall()+focus.optLong("remaining");
                for(int i=0;i<rules.length();i++) {
                    JSONObject rule=rules.optJSONObject(i);if(rule==null)continue;String id=rule.optString("id");
                    JSONObject state=store.json("budget:"+id,new JSONObject());long used=PhoneShared.used(store,rule,time.wall());boolean matches=PhoneRules.matches(rule,pkg,game)||BraveSiteTracker.matches(rule,braveHost);int ruleRenewal=rule.optInt("renewal",renewal);
                    JSONObject effective=rule;
                    if(!braveEnabled&&BraveSiteTracker.hasSites(rule)){effective=PhoneRules.copy(rule);effective.remove("_braveSites");}
                    if(!PhoneShared.applies(store,rule.optJSONObject("devices"))||BraveSiteTracker.hasSites(rule)&&!PhoneRules.hasPhoneBudgetTarget(effective)){
                        if(effective==rule)effective=PhoneRules.copy(rule);PhoneRules.set(effective,"enabled",false);
                    }
                    long sessions=PhoneRules.sessionSteps(effective)?PhoneShared.sessions(store,rule,time.wall()):0;
                    boolean gated=effective.has("unlock")&&PhoneRules.active(effective,PhoneRules.day(time.wall(),ruleRenewal,zone));
                    String missing="";
                    if(gated&&matches&&measuring&&!UnlockCycle.repeat(effective).startsWith("choice:")){
                        var progress=BudgetUnlock.progress(store,effective,time.wall(),true);
                        missing=BudgetUnlock.pending(effective,progress,PhoneLocale.language(context).equals("hu"),BudgetUnlock.overlayLabels(context,effective));
                    }
                    var result=PhoneRules.evaluate(effective,state,used,sessions,time.wall(),ruleRenewal,zone,missing.isEmpty()&&matches&&measuring&&!pkg.equals(ShieldService.coveredPackage()),notices);
                    if(state.has("restartAt")){
                        UnlockCycle.reset(store,effective,state.optString("day"),"break",state.optLong("restartAt"));
                        state.remove("restartAt");
                        if(matches&&measuring)missing=UnlockCycle.pending(store,effective,time.wall());
                    }
                    boolean asks=PhoneOpeningChoice.hasQuestion(effective)
                            &&PhoneRules.active(effective,PhoneRules.day(time.wall(),ruleRenewal,zone));
                    questions|=asks;
                    siteQuestions|=asks&&BraveSiteTracker.hasSites(effective);
                    if(!missing.isEmpty())result=new PhoneRules.Result(true,false,0,result.next(),false);
                    if(targets!=null&&(gated||result.blocked()||asks
                            ||focusWork&&PhoneRules.contains(config.optJSONArray("groups"),id)))targets.add(effective);
                    store.put("budget:"+id,state.toString());views.add(new BudgetView(rule,used,result,sessions));
                    if(rule.optBoolean("enabled",true))next=Math.min(next,result.next());
                    if(!missing.isEmpty())pending=missing;
                    boolean granted=missing.isEmpty()&&!(rule.optBoolean("limit")&&rule.optInt("minutes")==0)&&pkg.equals(state.optString("grantPackage"))&&state.optLong("grantUntil")>time.wall();
                    int offer=matches&&result.pause()?PhoneRules.breakOffer(rule,state,time.wall(),pkg+":"+braveHost):0;
                    if(offer<0)granted=true;
                    boolean askAfterUse=matches&&asks&&result.usageCover();
                    boolean free=eligible&&matches&&(!result.blocked()||result.pause()||askAfterUse)&&
                            PhoneOpeningChoice.consider(store,effective,pkg,game,braveHost,PhoneRules.day(time.wall(),ruleRenewal,zone),time.wall(),result.pause()||askAfterUse,askAfterUse,focusBlock);
                    if(matches&&result.blocked()&&!granted&&!free) {
                        if((result.pause()||askAfterUse)&&eligible&&PhoneOpeningChoice.pending()!=null&&PhoneOpeningChoice.pending().budget().equals(id))continue;
                        packageBlocked|=PhoneRules.matches(rule,pkg,game);
                        if(result.pause()){breakMinutes=Math.min(breakMinutes,offer);breaks.add(id);until=Math.max(until,result.until());if(title.isEmpty())title=rule.optString("name");}
                        else {blocked.add(id);title=rule.optString("name");allowance=Math.min(allowance,result.allowance()?rule.optInt("allowance"):0);}
                    }
                }
                if(focusBlock&&PhoneOpeningChoice.allowsFocus(packageFocus,siteFocus))focusBlock=false;
                boolean siteOnly=siteEscape(pkg,braveHost,packageBlocked||packageFocus);
                if(!pkg.isEmpty()) {
                    if(focusBlock)decision=new Decision(pkg,true,true,false,"",time.wall()+focus.optLong("remaining"),0,List.of(),siteOnly);
                    else if(!blocked.isEmpty())decision=new Decision(pkg,true,false,false,title,0,allowance,blocked,siteOnly,pending);
                    else if(!breaks.isEmpty())decision=new Decision(pkg,true,false,true,title,until,breakMinutes,breaks,siteOnly,"",braveHost);
                }
                rounds=PhoneCompanion.rounds(store,day);
                next=Math.min(next,PhoneCompanion.notices(store,time.wall(),notices));
                for(int i=0;i<reminders.length();i++) {
                    JSONObject r=reminders.optJSONObject(i);if(r==null||!r.optBoolean("enabled",true)||!PhoneShared.applies(store,r.optJSONObject("devices")))continue;
                    String trigger=r.optString("trigger");long at=PhoneRules.clock(day,r.optInt("clock"),renewal,zone);
                    boolean active=PhoneRules.active(r,day);
                    boolean due=active&&(trigger.equals("clock")&&time.wall()>=at&&at>=r.optLong("_sharedSince",0)||trigger.equals("rounds")&&rounds>=r.optInt("rounds",4)||trigger.equals("startup")&&startup);
                    if(due)notices.add(new PhoneRules.Notice("reminder:"+r.optString("id")+":"+day,r.optString("title"),r.optString("text"),r.optBoolean("sound",true),r.optString("action"),r));
                    if(trigger.equals("clock"))for(int d=0;d<8;d++) {String candidate=LocalDate.parse(day).plusDays(d).toString();long when=PhoneRules.clock(candidate,r.optInt("clock"),renewal,zone);if(when>time.wall()&&PhoneRules.active(r,candidate)){next=Math.min(next,when);break;}}
                }
                for(var n:notices) {
                    JSONObject row=new JSONObject();PhoneRules.set(row,"title",n.title());PhoneRules.set(row,"text",n.text());PhoneRules.set(row,"sound",n.sound());PhoneRules.set(row,"action",n.action());PhoneRules.set(row,"details",n.details());
                    db.execSQL("INSERT OR IGNORE INTO notices (id,value,at) VALUES (?,?,?)",new Object[]{n.id(),row.toString(),time.wall()});
                }
                db.setTransactionSuccessful();
            } finally {db.endTransaction();}
            State result=new State(focus,config,views,reminders,rounds,next,decision,decision.blocked()?null:PhoneOpeningChoice.pending());
            ShieldService.setTargets(targets);
            try{ProtectionHealth.update(context,enabled&&questions,enabled&&siteQuestions);}
            catch(RuntimeException e){android.util.Log.w("PhoneRuntime","Protection status notice unavailable",e);}
            PhoneAlarms.schedule(context,next);PhoneNotifications.deliver(context,store);PhoneNotifications.timer(context,focus);
            String cardHost="";
            boolean cardGame=game;
            if(BraveSiteTracker.PACKAGE.equals(cardPackage)&&braveEnabled){
                cardHost=cardPackage.equals(pkg)?braveHost:BraveSiteTracker.current(store,time.wall());
                if(!cardPackage.equals(pkg))cardGame=game(context,store,cardPackage);
                // With no package observer, only a positively identified site is evidence.
                if(foreground.isEmpty()&&cardHost.isEmpty())cardPackage="";
            }
            else if(pkg.isEmpty())cardPackage="";
            PhoneNotifications.budget(context,store,result,cardPackage,cardGame,cardHost,time.wall(),systemPanel);
            return result;
        }
    }
    static boolean siteEscape(String pkg,String host,boolean packageBlocked){
        return BraveSiteTracker.PACKAGE.equals(pkg)&&!host.isEmpty()&&!packageBlocked;
    }
    static String budgetCardPackage(String foreground,BraveSiteService.Window window) {
        // Prefer a fresh Brave root over a stale System UI foreground event, only for the card.
        String system="com.android.systemui";
        if((foreground.isEmpty()||system.equals(foreground))&&window==BraveSiteService.Window.BRAVE)return BraveSiteTracker.PACKAGE;
        if((foreground.isEmpty()||BraveSiteTracker.PACKAGE.equals(foreground))&&window==BraveSiteService.Window.SYSTEM_PANEL)return system;
        return foreground;
    }
    static void changed(Context context) {context.sendBroadcast(new Intent(CHANGED).setPackage(context.getPackageName()));ShieldService.refreshSoon();}
    static boolean command(Context context,String action,String expected) {
        State before=refresh(context,false);
        try(PhoneStore store=new PhoneStore(context)) {
            if(expected!=null&&!expected.equals(before.focus.optString("token")))return false;
            PhoneFocus.command(before.focus,before.config,action,now(context));store.put("focus_timer",before.focus.toString());
        }
        refresh(context,false);changed(context);return true;
    }
    static boolean allowance(Context context,Decision expected) {
        State current=refresh(context,false);Decision d=current.decision;
        if(!d.equals(expected)||d.allowance<=0||d.focus)return false;
        long now=System.currentTimeMillis();
        try(PhoneStore store=new PhoneStore(context)) {
            var db=store.getWritableDatabase();db.beginTransaction();try {
                for(String id:d.groups) {
                    JSONObject state=store.json("budget:"+id,new JSONObject());
                    if(d.pause){
                        JSONObject rule=null;
                        for(var view:current.budgets)if(id.equals(view.rule.optString("id"))){rule=view.rule;break;}
                        if(rule==null||!PhoneRules.saveBreak(rule,state,now,d.pkg+":"+d.host,d.allowance))return false;
                    }else{
                        if(state.optBoolean("usedAllowance"))return false;
                        PhoneRules.set(state,"usedAllowance",true);
                        PhoneRules.set(state,"grantUntil",now+d.allowance*60000L);
                        PhoneRules.set(state,"grantPackage",d.pkg);
                    }
                    store.put("budget:"+id,state.toString());
                }
                db.setTransactionSuccessful();
            } finally {db.endTransaction();}
        }
        refresh(context,false);changed(context);return true;
    }
    static boolean startNotice(Context context,String id) {
        State current=refresh(context,false);if(current.focus.optBoolean("running"))return false;
        try(PhoneStore store=new PhoneStore(context);Cursor c=store.getReadableDatabase().rawQuery("SELECT value FROM notices WHERE id=?",new String[]{id})) {
            if(!c.moveToFirst())return false;JSONObject notice=PhoneRules.object(c.getString(0));if(!notice.optString("action").equals("focus"))return false;
            JSONObject details=notice.optJSONObject("details"),config=PhoneRules.copy(current.config);if(details==null)return false;
            for(String key:new String[]{"work","short","long","cycles"})PhoneRules.set(config,key,details.optInt(key));PhoneFocus.validate(config);
            JSONObject state=PhoneFocus.state(config);PhoneFocus.command(state,config,"start",now(context));
            var db=store.getWritableDatabase();db.beginTransaction();try{store.put("focus_config",config.toString());store.put("focus_timer",state.toString());db.setTransactionSuccessful();}finally{db.endTransaction();}
        }
        PhoneNotifications.cancel(context,id);refresh(context,false);changed(context);return true;
    }
}
