package hu.keepimproving.android;

import org.json.*;
import java.time.*;
import java.util.*;

/** Phone-only rules. A package belongs to a group once, even with overlapping selectors. */
final class PhoneRules {
    static JSONObject copy(JSONObject value) { try {return new JSONObject(value.toString());}catch(JSONException e){throw new IllegalArgumentException(e);} }
    static JSONObject object(String value) {try{return new JSONObject(value);}catch(JSONException e){return new JSONObject();}}
    static JSONArray array(String value) {try{return new JSONArray(value);}catch(JSONException e){return new JSONArray();}}
    static void set(JSONObject object,String key,Object value) {try{object.put(key,value);}catch(JSONException e){throw new IllegalArgumentException(e);}}
    static String id(){return UUID.randomUUID().toString().replace("-","");}
    static String day(long now,int renewal,ZoneId zone) {
        var local=Instant.ofEpochMilli(now).atZone(zone);
        var boundary=local.toLocalDate().atTime(renewal/60,renewal%60).atZone(zone);
        return (local.toInstant().isBefore(boundary.toInstant())?local.toLocalDate().minusDays(1):local.toLocalDate()).toString();
    }
    static long clock(String day,int minute,int renewal,ZoneId zone) {
        LocalDate date=LocalDate.parse(day);if(minute<renewal)date=date.plusDays(1);
        return date.atTime(minute/60,minute%60).atZone(zone).toInstant().toEpochMilli();
    }
    static long nextDay(long now,int renewal,ZoneId zone) {
        return LocalDate.parse(day(now,renewal,zone)).plusDays(1).atTime(renewal/60,renewal%60).atZone(zone).toInstant().toEpochMilli();
    }
    static boolean contains(JSONArray values,String key) {if(values!=null)for(int i=0;i<values.length();i++)if(key.equals(values.optString(i)))return true;return false;}
    static boolean matches(JSONObject rule,String pkg,boolean game) {
        String category=rule.optString("category");
        return !pkg.isEmpty() && (category.equals("all") || category.equals(game?"games":"apps") || contains(rule.optJSONArray("apps"),pkg));
    }
    static boolean active(JSONObject rule,String day) {return rule.optBoolean("enabled",true) && (rule.optInt("days",127)&(1<<(LocalDate.parse(day).getDayOfWeek().getValue()-1)))!=0;}
    static JSONObject budget() {
        JSONObject b=new JSONObject();set(b,"id",id());set(b,"name","");set(b,"enabled",true);set(b,"days",127);set(b,"limit",true);
        set(b,"minutes",60);set(b,"block",true);set(b,"allowance",5);set(b,"category","");set(b,"apps",new JSONArray());set(b,"steps",new JSONArray());return b;
    }
    static JSONObject step() {
        JSONObject s=new JSONObject();set(s,"id",id());set(s,"kind","notify");set(s,"mode","usage");set(s,"minutes",30);
        set(s,"clock",1200);set(s,"duration",5);set(s,"sound",true);return s;
    }
    static JSONObject reminder() {
        JSONObject r=new JSONObject();set(r,"id",id());set(r,"title","");set(r,"text","");set(r,"enabled",true);set(r,"days",127);
        set(r,"trigger","clock");set(r,"clock",720);set(r,"rounds",4);set(r,"sound",true);set(r,"action","none");set(r,"package","");
        set(r,"timeout",0);set(r,"icon","bell");set(r,"work",25);set(r,"short",5);set(r,"long",15);set(r,"cycles",4);return r;
    }
    static void bounded(JSONObject value,String key,int min,int max) {
        Object raw=value.opt(key);if(!(raw instanceof Number) || ((Number)raw).doubleValue()!=((Number)raw).intValue() || value.optInt(key)<min||value.optInt(key)>max)throw new IllegalArgumentException(key);
    }
    static void validate(JSONObject rule,boolean reminder) {
        PhoneShared.scope(rule.optJSONObject("devices"));
        if(!rule.optString("id").matches("[a-f0-9]{32}"))throw new IllegalArgumentException("id");
        String title=rule.optString(reminder?"title":"name").trim();if(title.isEmpty()&&rule.optString("_template").isEmpty()||title.length()>100)throw new IllegalArgumentException("name");
        set(rule,reminder?"title":"name",title);bounded(rule,"days",0,127);
        if(reminder) {
            if(!(rule.optString("_shared").isEmpty()?Set.of("clock","rounds","startup"):Set.of("clock","rounds","startup","warning","limit","session","bedtime")).contains(rule.optString("trigger")) || !Set.of("none","focus","app").contains(rule.optString("action")))throw new IllegalArgumentException("reminder");
            bounded(rule,"clock",0,1439);bounded(rule,"rounds",1,100);bounded(rule,"timeout",0,3600);
            if(rule.optString("text").length()>2000||rule.optString("package").length()>255)throw new IllegalArgumentException("text");
            if(rule.optString("action").equals("focus"))PhoneFocus.validate(rule);
        } else {
            BudgetUnlock.validate(rule);
            bounded(rule,"minutes",0,10080);bounded(rule,"allowance",0,60);
            if(!Set.of("","apps","games","all").contains(rule.optString("category")))throw new IllegalArgumentException("category");
            JSONArray apps=rule.optJSONArray("apps"),steps=rule.optJSONArray("steps");
            if(apps==null||apps.length()>1000||steps==null||steps.length()>20||apps.length()==0&&rule.optString("category").isEmpty()
                    &&BudgetMembers.read(rule,null).length()==0&&(rule.has(BudgetMembers.OTHER)||rule.optString("_shared").isEmpty()))throw new IllegalArgumentException("members");
            for(int i=0;i<apps.length();i++)if(!apps.optString(i).matches("[A-Za-z0-9_]+(?:\\.[A-Za-z0-9_]+)+"))throw new IllegalArgumentException("package");
            HashSet<String> ids=new HashSet<>();
            for(int i=0;i<steps.length();i++) {
                JSONObject s=steps.optJSONObject(i);if(s==null||!s.optString("id").matches("[a-f0-9]{32}")||!ids.add(s.optString("id"))||!Set.of("notify","break","block").contains(s.optString("kind"))||!Set.of("usage","clock","relative","sessions").contains(s.optString("mode")))throw new IllegalArgumentException("step");
                if(s.has("session_choice")){
                    if(!s.optString("mode").equals("sessions"))throw new IllegalArgumentException("choice timing");
                    PhoneOpeningChoice.validate(s.optJSONObject("session_choice"));
                }
                if(s.optString("mode").equals("sessions"))bounded(s,"sessions",1,10000);
                if(s.has("seconds")){double seconds=s.optDouble("seconds",Double.NaN);if(!Double.isFinite(seconds)||seconds< -86400||seconds>86400||!s.optString("mode").equals("relative")&&seconds<0)throw new IllegalArgumentException("seconds");}
                else if(!s.optString("mode").equals("sessions"))bounded(s,"minutes",s.optString("mode").equals("relative")?-10080:1,10080);bounded(s,"clock",0,1439);bounded(s,"duration",1,1440);
                if(s.has("breakSave"))bounded(s,"breakSave",0,60);
                if(s.optString("mode").equals("relative")&&(!rule.optBoolean("limit")||s.optString("kind").equals("break")))throw new IllegalArgumentException("relative");
            }
        }
    }
    record Notice(String id,String title,String text,boolean sound,String action,JSONObject details) {}
    enum CounterKind { USAGE, CLOCK, BREAK, SESSIONS, REACHED }
    record Counter(CounterKind kind,long remaining) {
        boolean timed() {return kind==CounterKind.USAGE||kind==CounterKind.CLOCK||kind==CounterKind.BREAK;}
        static Counter sooner(Counter a,Counter b) {
            if(a==null)return b;
            if(b==null)return a;
            if(a.kind==CounterKind.REACHED||b.kind==CounterKind.REACHED)return a.kind==CounterKind.REACHED?a:b;
            if(a.kind==CounterKind.BREAK||b.kind==CounterKind.BREAK)return a.kind==CounterKind.BREAK?a:b;
            if(a.timed()!=b.timed())return a.timed()?a:b;
            return a.remaining<=b.remaining?a:b;
        }
    }
    record Result(boolean blocked,boolean pause,long until,long next,boolean allowance,Counter counter,boolean usageCover) {
        Result(boolean blocked,boolean pause,long until,long next,boolean allowance){this(blocked,pause,until,next,allowance,null,false);}
        Result(boolean blocked,boolean pause,long until,long next,boolean allowance,Counter counter){this(blocked,pause,until,next,allowance,counter,false);}
    }
    static Result evaluate(JSONObject b,JSONObject state,long used,long now,int renewal,ZoneId zone,boolean consuming,List<Notice> notices) {
        return evaluate(b,state,used,0,now,renewal,zone,consuming,notices);
    }
    static boolean sessionSteps(JSONObject b) {
        JSONArray steps=b.optJSONArray("steps");if(steps!=null)for(int i=0;i<steps.length();i++)if(!steps.optJSONObject(i).has("session_choice")&&steps.optJSONObject(i).optString("mode").equals("sessions"))return true;return false;
    }
    static boolean hasPhoneBudgetTarget(JSONObject b) {
        return hasAppBudgetTarget(b)||BraveSiteTracker.hasSites(b);
    }
    static boolean hasAppBudgetTarget(JSONObject b) {
        JSONArray apps=b.optJSONArray("apps");
        return !b.optString("category").isEmpty()||apps!=null&&apps.length()>0;
    }
    static boolean dailyExpiryNoticeEnabled(JSONObject b) {
        JSONObject plan=b.optJSONObject("_sharedPlan");
        return b.optBoolean("limit",true)&&limit(b)>0&&hasPhoneBudgetTarget(b)&&(plan==null||plan.optBoolean("legacy")&&plan.optBoolean("legacy_warning",true));
    }
    // A save interval belongs to one occurrence and one foreground target.
    // The returned negative value identifies the currently granted target.
    static int breakOffer(JSONObject rule,JSONObject state,long now,String target){
        JSONObject breaks=state.optJSONObject("breaks");
        JSONArray steps=rule.optJSONArray("steps");
        if(breaks==null||steps==null)return 0;
        int minutes=60;boolean found=false,granted=true;
        for(int i=0;i<steps.length();i++){
            JSONObject step=steps.optJSONObject(i);
            if(!"break".equals(step.optString("kind"))||step.has("session_choice"))continue;
            JSONObject item=breaks.optJSONObject(step.optString("id"));
            if(item==null||item.optLong("until")<=now)continue;
            found=true;
            granted&=item.optLong("savedUntil")>now&&target.equals(item.optString("savedFor"));
            minutes=Math.min(minutes,item.has("savedUntil")?0:step.optInt("breakSave"));
        }
        return !found?0:granted?-1:minutes;
    }
    static boolean saveBreak(JSONObject rule,JSONObject state,long now,String target,int minutes){
        if(minutes<=0||minutes>breakOffer(rule,state,now,target))return false;
        long savedUntil=now+minutes*60000L;
        JSONArray steps=rule.optJSONArray("steps");
        for(int i=0;i<steps.length();i++){
            JSONObject step=steps.optJSONObject(i);
            if(!"break".equals(step.optString("kind"))||step.has("session_choice"))continue;
            JSONObject item=state.optJSONObject("breaks").optJSONObject(step.optString("id"));
            if(item==null||item.optLong("until")<=now)continue;
            set(item,"savedUntil",savedUntil);set(item,"savedFor",target);
            long end=savedUntil+step.optLong("duration",5)*60000L;
            set(item,"until",end);set(item,"announced",end);
        }
        return true;
    }
    static long limit(JSONObject b){return Math.round(b.optDouble("seconds",b.optDouble("minutes",60)*60)*1000);}
    static Result evaluate(JSONObject b,JSONObject state,long used,long sessions,long now,int renewal,ZoneId zone,boolean consuming,List<Notice> notices) {
        String day=day(now,renewal,zone);long next=nextDay(now,renewal,zone);
        if(!state.optString("day").equals(day)) {
            JSONObject breaks=state.optJSONObject("breaks");JSONObject carried=new JSONObject();
            if(breaks!=null)for(Iterator<String> keys=breaks.keys();keys.hasNext();) {String key=keys.next();JSONObject s=breaks.optJSONObject(key);if(s!=null&&s.optLong("until")>now)set(carried,key,copy(s));}
            long grant=state.optLong("grantUntil");String pkg=state.optString("grantPackage");
            for(String key:new String[]{"expired","delivered","usedAllowance","grantUntil","grantPackage","breaks"})state.remove(key);
            set(state,"day",day);set(state,"breaks",carried);if(grant>now){set(state,"grantUntil",grant);set(state,"grantPackage",pkg);}
        }
        if(!active(b,day))return new Result(false,false,0,next,false);
        JSONObject plan=b.optJSONObject("_sharedPlan");boolean legacy=plan==null||plan.optBoolean("legacy");
        long limit=b.optBoolean("limit",true)?limit(b):Long.MAX_VALUE;
        if(used<limit)state.remove("expired");
        if(used>=limit&&!state.has("expired")){set(state,"expired",now);if(dailyExpiryNoticeEnabled(b))notices.add(new Notice("budget_end:"+b.optString("id")+":"+day,b.optString("name"),"budget_end",true,"none",new JSONObject()));}
        Counter counter=null;
        boolean blocked=used>=limit&&(legacy&&b.optBoolean("block",true)&&(plan==null||plan.optBoolean("legacy_enforce",true))||limit==0),pause=false;long until=0;
        // A positive quota can be used up for one purpose while work stays
        // available. Zero, clock, session and independent blocks still win.
        boolean usageCover=limit>0&&used>=limit&&PhoneOpeningChoice.hasUnmetered(b),hardBlock=blocked&&!usageCover;
        JSONArray delivered=state.optJSONArray("delivered");if(delivered==null){delivered=new JSONArray();set(state,"delivered",delivered);}
        JSONObject breaks=state.optJSONObject("breaks");if(breaks==null){breaks=new JSONObject();set(state,"breaks",breaks);}
        JSONArray steps=b.optJSONArray("steps");if(steps==null)steps=new JSONArray();
        for(int i=0;i<steps.length();i++) {
            JSONObject s=steps.optJSONObject(i);if(s==null||s.has("session_choice"))continue;String id=s.optString("id"),mode=s.optString("mode"),kind=s.optString("kind");
            boolean sessionMode=mode.equals("sessions");long measured=sessionMode?sessions:used;
            long threshold=sessionMode?s.optLong("sessions",5):Math.round(s.optDouble("seconds",s.optDouble("minutes")*60)*1000),at=0;
            if(mode.equals("clock"))at=clock(day,s.optInt("clock"),renewal,zone);
            if(mode.equals("relative")) {if(threshold<=0)threshold=Math.max(0,limit+threshold);else at=state.has("expired")?state.optLong("expired")+threshold:Long.MAX_VALUE;}
            boolean due=sessionMode?sessions>threshold:at!=0?now>=at:used>=threshold;
            if(kind.equals("break")) {
                JSONObject item=breaks.optJSONObject(id);String spec=s.toString();
                if(item==null){item=new JSONObject();set(item,"next",threshold);set(breaks,id,item);}
                else if(!item.optString("spec").isEmpty()&&!item.optString("spec").equals(spec)){
                    JSONObject old=object(item.optString("spec"));long interval=old.optString("mode").equals("sessions")?old.optLong("sessions",5):Math.round(old.optDouble("seconds",old.optDouble("minutes")*60)*1000);
                    long baseline=mode.equals(old.optString("mode"))?Math.max(0,item.optLong("next",interval)-interval):measured;
                    set(item,"next",baseline+threshold);
                }
                set(item,"spec",spec);
                long end=item.optLong("until");
                if(end>0&&now>=end){item.remove("until");item.remove("savedUntil");item.remove("savedFor");set(item,"next",measured+threshold);end=0;}
                if(item.optLong("savedUntil")>now)next=Math.min(next,item.optLong("savedUntil"));
                long previousEnd=end;
                if(mode.equals("clock")) {
                    if(!day.equals(item.optString("clockDay"))&&due) {set(item,"clockDay",day);if(used<limit&&now<at+s.optLong("duration",5)*60000){end=at+s.optLong("duration",5)*60000;set(item,"until",end);}}
                } else if(end==0&&(sessionMode?sessions>item.optLong("next",threshold):used>=item.optLong("next",threshold))&&used<limit&&(sessionMode||item.optLong("next",threshold)<limit)) {end=now+s.optLong("duration",5)*60000;set(item,"until",end);}
                if(end>now&&end!=previousEnd&&UnlockCycle.repeat(b).equals("break"))
                    set(state,"restartAt",Math.max(state.optLong("restartAt"),mode.equals("clock")?at:now));
                if(end>now){pause=true;until=Math.max(until,end);next=Math.min(next,end);if(item.optLong("announced")!=end){set(item,"announced",end);notices.add(new Notice("budget_break:"+b.optString("id")+":"+id+":"+end,b.optString("name"),"budget_break",s.optBoolean("sound",true),"none",new JSONObject()));}}
                else if(mode.equals("clock")) {
                    if(at>now&&used<limit)counter=Counter.sooner(counter,new Counter(CounterKind.CLOCK,at-now));
                } else {
                    long target=item.optLong("next",threshold);
                    if(sessionMode&&used<limit)counter=Counter.sooner(counter,new Counter(CounterKind.SESSIONS,Math.max(0,target-sessions)));
                    else if(!sessionMode&&target>used) {
                        if(consuming)next=Math.min(next,now+target-used);
                        if(target<limit)counter=Counter.sooner(counter,new Counter(CounterKind.USAGE,target-used));
                    }
                }
            } else if(kind.equals("block")) {
                if(due){
                    blocked=true;
                    JSONObject source=s.optJSONObject("_source");
                    if((mode.equals("usage")&&threshold>0||mode.equals("relative")&&threshold==limit&&limit>0)
                            &&(source==null||source.optString("kind").equals("cover")))usageCover=true;
                    else hardBlock=true;
                }
                else if(sessionMode)counter=Counter.sooner(counter,new Counter(CounterKind.SESSIONS,Math.max(0,threshold-sessions)));
                else if(at>now&&at<Long.MAX_VALUE)counter=Counter.sooner(counter,new Counter(CounterKind.CLOCK,at-now));
                else if(at==0&&threshold>used&&(!mode.equals("relative")||limit<Long.MAX_VALUE))counter=Counter.sooner(counter,new Counter(CounterKind.USAGE,threshold-used));
            }
            else if(due&&kind.equals("notify")&&!contains(delivered,id)) {delivered.put(id);notices.add(new Notice("budget:"+b.optString("id")+":"+day+":"+id,b.optString("name"),"budget",s.optBoolean("sound",true),"none",new JSONObject()));}
            if(at>now&&at<Long.MAX_VALUE)next=Math.min(next,at);
            else if(consuming&&!sessionMode&&at==0&&threshold>used)next=Math.min(next,now+threshold-used);
        }
        if(consuming&&limit>used&&limit<Long.MAX_VALUE)next=Math.min(next,now+limit-used);
        if(state.optLong("grantUntil")>now)next=Math.min(next,state.optLong("grantUntil"));
        if(blocked)counter=new Counter(CounterKind.REACHED,0);
        else if(pause)counter=new Counter(CounterKind.BREAK,until-now);
        return new Result(blocked||pause,!blocked&&pause,blocked?0:until,next,blocked&&limit!=0&&!state.optBoolean("usedAllowance")&&b.optInt("allowance")>0,counter,usageCover&&!hardBlock);
    }
}
