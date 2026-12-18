package hu.keepimproving.android;

import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import java.time.ZoneId;
import java.util.*;
import org.json.*;

/** Visit and recall receipts stay local; shared rules add synchronized peer counts. */
final class PhoneOpeningChoice {
    record Option(String id,String label,long remaining,long limit,boolean count,boolean locked,boolean timeUsed,String pending) {
        Option(String id,String label,long remaining,long limit,boolean count,boolean locked,boolean timeUsed){
            this(id,label,remaining,limit,count,locked,timeUsed,"");
        }
        boolean allowed(){return remaining!=0&&!locked&&pending.isEmpty();}
    }
    record Question(String budget,String step,String pkg,String subject,String day,String visit,
                    String title,String text,List<Option> options) {}
    private record Answer(String option,long since) {}
    private static String pkg="",host="",visit="",syncRequestedVisit="";
    private static final Map<String,Answer> answers=new HashMap<>();
    private static final Map<String,Long> free=new HashMap<>();
    private static Question pending;
    private static boolean focusApp,focusSite,focusDenied;
    static boolean allowsFocus(boolean appBlocked,boolean siteBlocked){
        return !focusDenied&&(!appBlocked||focusApp)&&(!siteBlocked||focusSite);
    }
    private static JSONObject pendingRule,pendingStep;

    static void schema(SQLiteDatabase db){
        db.execSQL("CREATE TABLE IF NOT EXISTS phone_opening_answers (budget TEXT NOT NULL,step TEXT NOT NULL,day TEXT NOT NULL,visit TEXT NOT NULL,subject TEXT NOT NULL,choice TEXT NOT NULL,at INTEGER NOT NULL,PRIMARY KEY(budget,step,day,visit))");
        db.execSQL("CREATE INDEX IF NOT EXISTS phone_opening_balance ON phone_opening_answers(budget,step,day,choice,subject)");
        db.execSQL("CREATE TABLE IF NOT EXISTS phone_opening_free (budget TEXT NOT NULL,day TEXT NOT NULL,millis INTEGER NOT NULL,PRIMARY KEY(budget,day))");
        db.execSQL("CREATE TABLE IF NOT EXISTS phone_opening_sites (budget TEXT NOT NULL,host TEXT NOT NULL,start INTEGER NOT NULL,finish INTEGER NOT NULL,PRIMARY KEY(budget,host,start))");
    }
    static void validate(JSONObject q) {
        if(q==null||!(q.opt("question") instanceof String))throw new IllegalArgumentException("question");
        String text=q.optString("question");
        if(text.isBlank()||text.length()>180||text.indexOf('\0')>=0)throw new IllegalArgumentException("question");
        if(!Set.of("shared","activity").contains(q.optString("allocation","shared")))throw new IllegalArgumentException("allocation");
        if(q.has("remember_minutes"))PhoneRules.bounded(q,"remember_minutes",0,1440);
        JSONArray rows=q.optJSONArray("options");Set<String> ids=new HashSet<>();
        if(rows==null||rows.length()<2||rows.length()>8)throw new IllegalArgumentException("options");
        for(int i=0;i<rows.length();i++){
            JSONObject row=rows.optJSONObject(i);if(row==null)throw new IllegalArgumentException("option");
            String id=row.optString("id"),label=row.optString("label");
            if(!id.matches("[A-Za-z0-9_-]{1,64}")||!ids.add(id)||!(row.opt("label") instanceof String)
               ||label.isBlank()||label.length()>120||label.indexOf('\0')>=0||!row.has("limit")
               ||row.has("allow_focus")&&!(row.opt("allow_focus") instanceof Boolean)
               ||row.has("count_time")&&!(row.opt("count_time") instanceof Boolean))throw new IllegalArgumentException("option");
            if(!row.isNull("limit"))PhoneRules.bounded(row,"limit",1,10000);
        }
    }
    static JSONObject defaults(Context c){
        JSONObject q=new JSONObject(),work=new JSONObject(),browse=new JSONObject();
        String[] labels={PhoneLocale.text(c,"For work","Munkához"),PhoneLocale.text(c,"Just checking","Csak ránézek")};
        PhoneRules.set(q,"question",PhoneLocale.text(c,"Why are you opening this?","Miért nyitod meg?"));
        PhoneRules.set(q,"allocation","shared");PhoneRules.set(q,"remember_minutes",0);
        PhoneRules.set(work,"id",PhoneRules.id());PhoneRules.set(work,"label",labels[0]);PhoneRules.set(work,"limit",JSONObject.NULL);
        PhoneRules.set(work,"count_time",false);
        PhoneRules.set(browse,"id",PhoneRules.id());PhoneRules.set(browse,"label",labels[1]);PhoneRules.set(browse,"limit",JSONObject.NULL);
        PhoneRules.set(q,"options",new JSONArray().put(work).put(browse));return q;
    }
    static void begin(String nextPkg,String nextHost,boolean panel){
        begin(nextPkg,nextHost,panel,ShieldService.visitNumber());
    }
    private static long observedVisit;
    static void begin(String nextPkg,String nextHost,boolean panel,long visitNumber){
        pending=null;pendingRule=null;pendingStep=null;
        focusApp=focusSite=focusDenied=false;
        if(panel)return;
        free.clear();
        if(nextPkg.equals(pkg)&&nextHost.equals(host)&&observedVisit==visitNumber)return;
        observedVisit=visitNumber;
        pkg=nextPkg;host=nextHost;visit=PhoneRules.id();answers.clear();free.clear();
    }
    private static long remaining(PhoneStore s,JSONObject rule,JSONObject step,String day,String subject,JSONObject spec,JSONObject option){
        if(option.isNull("limit"))return -1;
        var args=new ArrayList<>(List.of(rule.optString("id"),step.optString("id"),day,option.optString("id")));boolean separate=spec.optString("allocation").equals("activity");
        boolean shared=SharedOpeningCounts.shared(s,rule);
        String paired=separate&&shared?SharedOpeningCounts.pairedSubject(rule,subject):subject;
        if(separate){args.add(subject);args.add(paired);}
        long used=android.database.DatabaseUtils.longForQuery(s.getReadableDatabase(),
            "SELECT count(*) FROM phone_opening_answers WHERE budget=? AND step=? AND day=? AND choice=?"+(separate?" AND subject IN (?,?)":""),
            args.toArray(new String[0]));
        if(shared)used+=SharedOpeningCounts.used(s,rule,step,day,option.optString("id"),separate?subject:null,paired);
        return Math.max(0,option.optLong("limit")-used);
    }
    private static Answer recent(PhoneStore s,String budget,String step,String day,String subject,long now,long remember){
        if(remember<=0)return null;
        try(Cursor c=s.getReadableDatabase().rawQuery("SELECT choice,at FROM phone_opening_answers WHERE budget=? AND step=? AND day=? AND subject=? ORDER BY at DESC LIMIT 1",new String[]{budget,step,day,subject})){
            if(c.moveToFirst()&&c.getLong(1)<=now&&c.getLong(1)>now-remember*60_000)return new Answer(c.getString(0),now);
            return null;
        }
    }
    static boolean hasUnmetered(JSONObject rule){
        JSONArray steps=rule.optJSONArray("steps");
        for(int i=0;steps!=null&&i<steps.length();i++){
            JSONObject question=steps.optJSONObject(i).optJSONObject("session_choice");
            JSONArray answers=question==null?null:question.optJSONArray("options");
            for(int j=0;answers!=null&&j<answers.length();j++)
                if(!answers.optJSONObject(j).optBoolean("count_time",true))return true;
        }
        return false;
    }
    static boolean hasQuestion(JSONObject rule){
        JSONArray steps=rule.optJSONArray("steps");if(steps==null)return false;
        for(int i=0;i<steps.length();i++)if(steps.optJSONObject(i)!=null&&steps.optJSONObject(i).has("session_choice"))return true;
        return false;
    }
    static boolean consider(PhoneStore store,JSONObject rule,String activePkg,boolean game,String activeHost,String day,long now,boolean duringBreak){
        return consider(store,rule,activePkg,game,activeHost,day,now,duringBreak,false);
    }
    static boolean consider(PhoneStore store,JSONObject rule,String activePkg,boolean game,String activeHost,String day,long now,boolean meteredLocked,boolean timeUsed){
        return consider(store,rule,activePkg,game,activeHost,day,now,meteredLocked,timeUsed,false);
    }
    static boolean consider(PhoneStore store,JSONObject rule,String activePkg,boolean game,String activeHost,String day,long now,boolean meteredLocked,boolean timeUsed,boolean focusOnly){
        String site=BraveSiteTracker.matchingSite(store,rule,activeHost);
        String subject=!site.isEmpty()?"site:"+site:PhoneRules.matches(rule,activePkg,game)?"app:"+activePkg:"";
        String budget=rule.optString("id");
        if(subject.isEmpty()||!PhoneRules.active(rule,day)||!PhoneShared.applies(store,rule.optJSONObject("devices")))return false;
        if(!hasQuestion(rule))return false;
        free.remove(budget);
        JSONArray steps=rule.optJSONArray("steps");
        boolean exempt=false;
        for(int i=0;i<steps.length();i++){
            JSONObject step=steps.optJSONObject(i),spec=step==null?null:step.optJSONObject("session_choice");
            if(spec==null)continue;
            String id=step.optString("id"),key=budget+":"+id+":"+day,token=visit;
            Answer answer=answers.get(key);
            if(answer==null){
                // During a break, a follow-up choice must not consume the old visit again.
                answer=recent(store,budget,id,day,subject,now,spec.optLong("remember_minutes"));
                if(answer!=null&&UnlockCycle.answer(step,answer.option()).equals(UnlockCycle.repeat(rule)))answer=null;
                if(answer!=null)answers.put(key,answer);
            }
            JSONArray options=spec.optJSONArray("options");List<Option> rows=new ArrayList<>();boolean accepted=false,anyFree=false;
            for(int j=0;j<options.length();j++){
                JSONObject option=options.optJSONObject(j);String oid=option.optString("id");boolean counts=option.optBoolean("count_time",true);
                if(focusOnly&&!option.optBoolean("allow_focus"))continue;
                anyFree|=!counts;
                if(answer!=null&&oid.equals(answer.option())&&(!meteredLocked||!counts)){
                    accepted=true;
                    if(!counts){free.merge(budget,answer.since(),Math::min);exempt=true;}
                }
                String missing=(answer==null||meteredLocked||focusOnly&&!oid.equals(answer.option()))&&UnlockCycle.answer(step,oid).equals(UnlockCycle.repeat(rule))
                    ?UnlockCycle.pending(store,rule,now,spec,subject):"";
                rows.add(new Option(oid,option.optString("label"),remaining(store,rule,step,day,subject,spec,option),option.optLong("limit",-1),counts,meteredLocked&&counts,timeUsed&&counts,missing));
            }
            if(focusOnly){
                if(rows.isEmpty()||meteredLocked&&!anyFree){focusDenied=true;continue;}
                if(site.isEmpty())focusApp=true;else focusSite=true;
            }
            if(meteredLocked&&!anyFree)continue;
            if(!accepted&&pending==null){
                if(answer!=null)token+=":switch:"+answer.since();
                pendingRule=rule;pendingStep=step;
                pending=new Question(budget,id,activePkg,subject,day,token,rule.optString("name"),spec.optString("question"),List.copyOf(rows));
            }
        }
        return exempt;
    }
    static Question pending(){return pending;}
    static void requestSharedBalance(Context context,Question q){
        if(q==null||!q.equals(pending)||visit.equals(syncRequestedVisit)
            ||q.options().stream().noneMatch(o->o.remaining()>=0||!o.pending().isEmpty()))return;
        try(PhoneStore s=new PhoneStore(context)){
            if(!SharedOpeningCounts.shared(s,pendingRule))return;
            syncRequestedVisit=visit;
            queueSync(context,s);
        }
    }
    private static void queueSync(Context context,PhoneStore s){
        try{SyncJob.soon(context,Math.max(1000,s.number("sync_after",0)-System.currentTimeMillis()));}
        catch(IllegalStateException|SecurityException ignored){/* A scheduler error must not dismiss the gate. */}
    }
    static boolean hasFree(){return !free.isEmpty();}
    static boolean freeFor(String budget){return free.containsKey(budget);}
    static boolean choose(Context c,Question displayed,String selected){
        var state=PhoneRuntime.refresh(c,false);
        Question q=state.question();
        if(q==null||!q.equals(displayed)||!q.pkg().equals(ShieldService.foregroundPackage()))return false;
        try(PhoneStore store=new PhoneStore(c)){
            boolean accepted=accept(store,q,selected,System.currentTimeMillis());
            if(accepted&&(q.options().stream().anyMatch(o->o.id().equals(selected)&&o.remaining()>=0)||UnlockCycle.answer(pendingStep,selected).equals(UnlockCycle.repeat(pendingRule)))
               &&SharedOpeningCounts.shared(store,pendingRule))
                queueSync(c,store);
            return accepted;
        }
    }
    static boolean accept(PhoneStore store,Question q,String selected,long now){
        if(q==null||!q.equals(pending))return false;
        if(q.options().stream().noneMatch(o->o.id().equals(selected)&&o.allowed()))return false;
        var db=store.getWritableDatabase();
        db.beginTransaction();
        try{
            JSONObject spec=pendingStep.optJSONObject("session_choice");
            JSONArray options=spec.optJSONArray("options");
            JSONObject option=null;
            for(int i=0;i<options.length();i++)if(options.optJSONObject(i).optString("id").equals(selected))option=options.optJSONObject(i);
            if(option==null||remaining(store,pendingRule,pendingStep,q.day(),q.subject(),spec,option)==0)return false;
            String reason=UnlockCycle.answer(pendingStep,selected);
            if(reason.equals(UnlockCycle.repeat(pendingRule))&&!UnlockCycle.pending(store,pendingRule,now,spec,q.subject()).isEmpty())return false;
            db.execSQL("INSERT OR IGNORE INTO phone_opening_answers VALUES (?,?,?,?,?,?,?)",new Object[]{q.budget(),q.step(),q.day(),q.visit(),q.subject(),selected,now});
            if(android.database.DatabaseUtils.longForQuery(db,"SELECT changes()",null)!=1)return false;
            UnlockCycle.reset(store,pendingRule,q.day(),reason,now);
            if(!option.isNull("limit")&&SharedOpeningCounts.shared(store,pendingRule))PhoneSync.dirty(store);
            db.setTransactionSuccessful();
        }finally{db.endTransaction();}
        answers.put(q.budget()+":"+q.step()+":"+q.day(),new Answer(selected,now));
        return true;
    }
    static long freeStart(String budget,String target,boolean site,long start,long finish){
        if(!(site?host:pkg).equals(target))return finish;
        return Math.min(finish,Math.max(start,free.getOrDefault(budget,finish)));
    }
    static long appFreeMillis(PhoneStore s,String budget,String day){
        return android.database.DatabaseUtils.longForQuery(s.getReadableDatabase(),"SELECT COALESCE(SUM(millis),0) FROM phone_opening_free WHERE budget=? AND day=?",new String[]{budget,day});
    }
    static void nativeFree(PhoneStore s,JSONObject rule,String target,String day,List<CoverageLedger.Interval> visible){
        long millis=0;String id=rule.optString("id");
        for(var part:visible)millis+=part.end()-freeStart(id,target,false,part.start(),part.end());
        if(millis<=0)return;
        var db=s.getWritableDatabase();
        db.execSQL("INSERT OR IGNORE INTO phone_opening_free VALUES (?,?,0)",new Object[]{id,day});
        db.execSQL("UPDATE phone_opening_free SET millis=millis+? WHERE budget=? AND day=?",new Object[]{millis,id,day});
    }
    static void siteFree(PhoneStore s,JSONArray rules,String host,long start,long finish){
        for(int i=0;i<rules.length();i++){
            JSONObject r=rules.optJSONObject(i);
            if(r==null||!BraveSiteTracker.matches(r,host))continue;
            String id=r.optString("id");long from=freeStart(id,host,true,start,finish);
            if(from<finish)s.getWritableDatabase().execSQL("INSERT OR IGNORE INTO phone_opening_sites VALUES (?,?,?,?)",new Object[]{id,host,from,finish});
        }
    }
    static long siteFreeMillis(PhoneStore s,String budget,String host,long from,long to){
        try(Cursor c=s.getReadableDatabase().rawQuery("SELECT COALESCE(SUM(MIN(finish,CAST(? AS INTEGER))-MAX(start,CAST(? AS INTEGER))),0) FROM phone_opening_sites WHERE budget=? AND host=? AND start<? AND finish>?",
                new String[]{""+to,""+from,budget,host,""+to,""+from})){return c.moveToFirst()?c.getLong(0):0;}
    }
}
