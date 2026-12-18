package hu.keepimproving.android;

import org.json.*;
import java.util.*;

/** Lossless common action transport, with Android's native covering behavior. */
final class SharedPlan {
    static void set(JSONObject o,String key,Object value){PhoneRules.set(o,key,value);}
    static void validate(JSONObject plan) throws JSONException {
        if(plan==null)return;
        if(plan.getInt("version")!=1||!(plan.get("close_confirmed") instanceof Boolean))throw new IllegalArgumentException("plan");
        PhoneRules.bounded(plan,"extension_minutes",0,60);
        JSONArray steps=plan.getJSONArray("steps");if(steps.length()>22)throw new IllegalArgumentException("steps");
        Set<String> ids=new HashSet<>();
        for(int i=0;i<steps.length();i++){
            JSONObject s=steps.getJSONObject(i);String id=s.getString("id"),kind=s.getString("kind"),mode=s.optString("time_mode","relative");
            if(!id.matches("[A-Za-z0-9_-]{1,64}")||!ids.add(id)||!Set.of("notify","cover","minimize","restrict","close","redirect","break").contains(kind)
                    ||!Set.of("usage","relative","clock","sessions").contains(mode))throw new IllegalArgumentException("step");
            double offset=s.getDouble("offset");if(!Double.isFinite(offset)||offset< -86400||offset>86400||!mode.equals("relative")&&offset<0)throw new IllegalArgumentException("offset");
            if(!(s.get("sound") instanceof Boolean)||!(s.get("popup") instanceof Boolean))throw new IllegalArgumentException("notice");
            if(mode.equals("clock"))PhoneRules.bounded(s,"clock_minute",0,1439);
            if(mode.equals("sessions"))PhoneRules.bounded(s,"offset",1,10000);
            if(s.has("session_choice")){
                if(!mode.equals("sessions"))throw new IllegalArgumentException("choice timing");
                PhoneOpeningChoice.validate(s.optJSONObject("session_choice"));
            }
            if(kind.equals("break"))PhoneRules.bounded(s,"break_minutes",1,1440);
            JSONObject targets=s.optJSONObject("targets");
            if(targets!=null)for(String key:PhoneShared.keys(targets)){
                if(!Set.of("app","site","android").contains(key))throw new IllegalArgumentException("target");
                JSONObject v=targets.getJSONObject(key);
                if(v.has("break_minutes"))PhoneRules.bounded(v,"break_minutes",1,1440);
                if(v.has("extension_minutes"))PhoneRules.bounded(v,"extension_minutes",0,60);
            }
        }
    }
    static JSONObject project(JSONObject source){
        JSONObject targets=source.optJSONObject("targets"),options=targets==null?null:targets.optJSONObject("android");
        if(options!=null&&!options.optBoolean("enabled",true))return null;
        JSONObject effective=PhoneRules.copy(source);
        if(options!=null)for(String key:PhoneShared.keys(options))set(effective,key.equals("mode")?"kind":key,options.opt(key));
        JSONObject s=PhoneRules.step();String original=source.optString("id");
        set(s,"id",original.matches("[a-f0-9]{32}")?original:PhoneShared.hash("shared-step:"+original).substring(0,32));
        set(s,"kind",switch(effective.optString("kind")){case "notify"->"notify";case "break"->"break";default->"block";});
        String mode=effective.optString("time_mode","relative");set(s,"mode",mode);
        if(mode.equals("sessions"))set(s,"sessions",effective.optInt("offset"));
        else if(!mode.equals("clock")){set(s,"seconds",effective.optDouble("offset"));set(s,"minutes",effective.optDouble("offset")/60);}
        set(s,"clock",effective.optInt("clock_minute",1200));set(s,"duration",effective.optInt("break_minutes",5));set(s,"sound",effective.optBoolean("sound"));
        if(s.optString("kind").equals("break")&&effective.has("extension_minutes"))set(s,"breakSave",effective.optInt("extension_minutes"));
        if(source.has("session_choice")){
            JSONObject choice=source.optJSONObject("session_choice");
            try{PhoneOpeningChoice.validate(choice);}catch(IllegalArgumentException ex){return null;}
            set(s,"session_choice",PhoneRules.copy(choice));
        }
        set(s,"_source",PhoneRules.copy(source));return s;
    }
    static void apply(JSONObject local,JSONObject value){
        // Old snapshots can emit null when the editor did not have a plan.
        // An intentional reset is represented by a real plan with no steps.
        JSONObject plan=value.optJSONObject("plan");if(plan==null)return;JSONArray steps=new JSONArray();
        if(plan!=null)for(int i=0;i<plan.optJSONArray("steps").length();i++){JSONObject step=project(plan.optJSONArray("steps").optJSONObject(i));if(step!=null)steps.put(step);}
        // Windows save time authorizes eventual closing; Android's covering-only
        // allowance remains its existing phone setting, including active grants.
        set(local,"steps",steps);set(local,"_sharedPlan",plan==null?JSONObject.NULL:PhoneRules.copy(plan));
        set(local,"_sharedSteps",PhoneRules.array(steps.toString()));
    }
    static JSONObject export(JSONObject local){
        JSONObject original=local.optJSONObject("_sharedPlan");JSONArray steps=local.optJSONArray("steps");
        if(local.has("_sharedPlan")&&steps.toString().equals(local.optJSONArray("_sharedSteps").toString()))return original==null?null:PhoneRules.copy(original);
        JSONObject plan=original==null?new JSONObject():PhoneRules.copy(original);
        if(original==null){set(plan,"version",1);set(plan,"extension_minutes",0);set(plan,"close_confirmed",false);set(plan,"legacy",true);set(plan,"legacy_warning",false);set(plan,"legacy_enforce",local.optBoolean("block"));}
        JSONArray converted=new JSONArray();Set<String> represented=new HashSet<>();
        for(int i=0;i<steps.length();i++){
            JSONObject s=steps.optJSONObject(i),source=s.optJSONObject("_source"),before=source==null?null:project(source);
            if(source!=null)represented.add(source.optString("id"));
            if(before!=null&&same(s,before)){converted.put(PhoneRules.copy(source));continue;}
            JSONObject out=source==null?new JSONObject():PhoneRules.copy(source);String kind=s.optString("kind"),mode=s.optString("mode");
            set(out,"id",source==null?s.optString("id"):source.optString("id"));
            String mapped=kind.equals("block")?"cover":kind;
            if(before==null||!kind.equals(before.optString("kind"))){set(out,"kind",mapped);out.remove("targets");}
            if(mode.equals("relative"))out.remove("time_mode");else set(out,"time_mode",mode);
            if(s.has("session_choice"))set(out,"session_choice",s.optJSONObject("session_choice"));else out.remove("session_choice");
            if(mode.equals("sessions"))set(out,"offset",s.optInt("sessions",5));
            else set(out,"offset",mode.equals("clock")?0:s.optDouble("seconds",s.optDouble("minutes")*60));
            if(mode.equals("clock"))set(out,"clock_minute",s.optInt("clock"));else out.remove("clock_minute");
            JSONObject targets=out.optJSONObject("targets");
            JSONObject options=targets==null?null:targets.optJSONObject("android");
            JSONObject sound=options!=null&&options.has("sound")?options:out;
            set(sound,"sound",s.optBoolean("sound"));if(!out.has("popup"))set(out,"popup",true);
            if(sound==options&&kind.equals("notify")&&!sound.optBoolean("sound")&&!sound.optBoolean("popup",out.optBoolean("popup")))set(sound,"popup",true);
            if(kind.equals("notify")&&!out.optBoolean("sound")&&!out.optBoolean("popup"))set(out,"popup",true);
            if(kind.equals("break")){
                if(!out.has("break_mode"))set(out,"break_mode","cover");
                JSONObject duration=options!=null&&options.has("break_minutes")?options:out;
                set(duration,"break_minutes",s.optInt("duration"));
                if(s.has("breakSave")){
                    if(targets==null){targets=new JSONObject();set(out,"targets",targets);}
                    if(options==null){options=new JSONObject();set(targets,"android",options);}
                    set(options,"extension_minutes",s.optInt("breakSave"));
                }
            }
            else for(String key:List.of("break_mode","break_minutes","redirect_url","allow_early_break"))out.remove(key);
            if(!mode.equals("usage"))out.remove("allow_early_break");
            // A new phone covering action never authorizes closing PC programs.
            if(source==null&&kind.equals("block")&&plan.optInt("extension_minutes")>0){JSONObject app=new JSONObject();set(app,"mode","cover");set(app,"extension_minutes",0);targets=new JSONObject();set(targets,"app",app);set(out,"targets",targets);}
            converted.put(out);
        }
        // Keep actions explicitly disabled for Android, without rewriting the desktop plan.
        if(original!=null){List<JSONObject> ordered=new ArrayList<>();for(int i=0;i<converted.length();i++)ordered.add(converted.optJSONObject(i));
            for(int i=0;i<original.optJSONArray("steps").length();i++){JSONObject s=original.optJSONArray("steps").optJSONObject(i);if(project(s)==null&&!represented.contains(s.optString("id")))ordered.add(Math.min(i,ordered.size()),PhoneRules.copy(s));}
            converted=new JSONArray(ordered);
        }
        set(plan,"steps",converted);return plan;
    }
    private static boolean same(JSONObject a,JSONObject b){for(String k:List.of("kind","mode","minutes","seconds","sessions","clock","duration","breakSave","sound"))if(!Objects.equals(a.opt(k),b.opt(k)))return false;return Objects.equals(a.optString("session_choice"),b.optString("session_choice"));}
}
