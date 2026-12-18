package hu.keepimproving.android;

import android.database.Cursor;
import org.json.*;
import java.time.*;
import java.util.*;

/** A daily prerequisite never consumes the budget or changes its action plan. */
final class BudgetUnlock {
    static final int MAX=8;
    static void require(boolean valid){if(!valid)throw new IllegalArgumentException("Invalid unlock condition");}
    static void validate(JSONObject rule){
        if(!rule.has("unlock"))return;
        JSONObject gate=rule.optJSONObject("unlock");
        require(gate!=null && gate.length()==(gate.has("repeat")?3:2)+(gate.has("consumption")?1:0) && Set.of("all","any").contains(gate.optString("mode")));
        if(gate.has("consumption"))require(UnlockCycle.repeat(rule).startsWith("choice:")&&Set.of("activity","shared").contains(gate.optString("consumption")));
        if(gate.has("repeat"))require(UnlockCycle.repeat(rule).matches("break|choice:[a-zA-Z0-9_-]{1,64}:[a-zA-Z0-9_-]{1,64}"));
        JSONArray items=gate.optJSONArray("conditions");
        require(items!=null && items.length()>0 && items.length()<=MAX);
        HashSet<String> ids=new HashSet<>();
        for(int i=0;i<items.length();i++){
            JSONObject c=items.optJSONObject(i);
            require(c!=null && c.length()==4 && c.optString("id").matches("[a-f0-9]{32}") && ids.add(c.optString("id")));
            boolean time=c.optString("kind").equals("time");
            require(time || c.optString("kind").equals("rounds"));
            require(c.opt("amount") instanceof Integer || c.opt("amount") instanceof Long);
            PhoneRules.bounded(c,"amount",1,time?1440:100);
            JSONArray members=c.optJSONArray("members");
            require(members!=null && (time?members.length()>=1 && members.length()<=200:members.length()==0));
            HashSet<String> keys=new HashSet<>();
            for(int j=0;j<members.length();j++){
                JSONObject m=members.optJSONObject(j);
                require(m!=null && m.length()==2 && m.opt("value") instanceof String);
                String k=m.optString("kind"),v=m.optString("value");
                require(!v.isEmpty() && v.length()<=2048 && v.indexOf(0)<0 && keys.add(k+":"+v));
                require(switch(k){
                    case "category" -> Set.of("games","apps","sites").contains(v);
                    case "android" -> v.length()<=255 && v.matches("[A-Za-z0-9_]+(?:\\.[A-Za-z0-9_]+)+");
                    case "app" -> v.endsWith(".exe");
                    case "site" -> v.length()<=253;
                    case "game" -> true;
                    default -> false;
                });
            }
        }
    }

    static JSONArray items(JSONObject rule){
        JSONObject gate=rule.optJSONObject("unlock");
        return gate==null?null:gate.optJSONArray("conditions");
    }

    // The overlay has no Activity. Resolve only the visible app labels, never the whole catalog.
    private static final android.util.LruCache<String,String> labels=new android.util.LruCache<>(64);
    static Map<String,String> overlayLabels(android.content.Context context,JSONObject rule){
        String locale=context.getResources().getConfiguration().getLocales().toLanguageTags();
        Map<String,String> names=new HashMap<>();
        JSONArray conditions=items(rule);
        for(int i=0;i<conditions.length();i++){
            JSONArray members=conditions.optJSONObject(i).optJSONArray("members");
            for(int j=0;j<Math.min(2,members.length());j++){
                JSONObject m=members.optJSONObject(j);
                if(!"android".equals(m.optString("kind")))continue;
                String pkg=m.optString("value"),key=locale+":"+pkg;
                String name=labels.get(key);
                if(name==null){
                    var pm=context.getPackageManager();
                    try{name=pm.getApplicationLabel(pm.getApplicationInfo(pkg,0)).toString();}
                    catch(android.content.pm.PackageManager.NameNotFoundException e){name=pkg;}
                    labels.put(key,name);
                }
                names.put(pkg,name);
            }
        }
        gameNames(context,rule,names);
        return names;
    }

    // Only consult the cached PC inventory for game identifiers used in this rule.
    static void gameNames(android.content.Context context,JSONObject rule,Map<String,String> names){
        JSONArray conditions=items(rule);Set<String> wanted=new HashSet<>();
        if(conditions!=null)for(int i=0;i<conditions.length();i++){
            JSONArray members=conditions.optJSONObject(i).optJSONArray("members");
            for(int j=0;j<Math.min(2,members.length());j++){
                JSONObject m=members.optJSONObject(j);
                if(m.optString("kind").equals("game"))wanted.add(m.optString("value"));
            }
        }
        if(wanted.isEmpty())return;
        try(PhoneStore store=new PhoneStore(context)){
            for(JSONObject pc:PhoneCompanion.devices(store)){
                JSONArray games=pc.optJSONArray("games");
                if(games==null)continue;
                for(int i=0;i<games.length();i++){
                    JSONObject g=games.optJSONObject(i);if(g==null)continue;
                    String key=g.optString("statistics_id",g.optString("id"));
                    if(wanted.remove(key))names.put(key,g.optString("name",key));
                    if(wanted.isEmpty())return;
                }
            }
        }
    }

    static String label(JSONObject c,boolean hu,Map<String,String> names){
        if(c.optString("kind").equals("rounds"))return "Pomodoro";
        JSONArray members=c.optJSONArray("members");List<String> labels=new ArrayList<>();
        for(int i=0;i<Math.min(2,members.length());i++){
            JSONObject m=members.optJSONObject(i);String v=m.optString("value");
            if(m.optString("kind").equals("category")&&hu)
                v=switch(v){case "games"->"Játékok";case "apps"->"Alkalmazások";default->"Webhelyek";};
            if(m.optString("kind").equals("game")&&!names.containsKey(v))v=hu?"PC-s játék":"PC game";
            labels.add(names.getOrDefault(v,v));
        }
        return String.join(", ",labels)+(members.length()>2?" +"+(members.length()-2):"");
    }

    static String pending(JSONObject rule,Map<String,Double> values,boolean hu,Map<String,String> names){
        boolean any=rule.optJSONObject("unlock").optString("mode").equals("any");
        JSONArray items=items(rule);List<String> lines=new ArrayList<>();
        for(int i=0;i<items.length();i++){
            JSONObject c=items.optJSONObject(i);boolean timed=c.optString("kind").equals("time");
            int done=(int)(values.getOrDefault(c.optString("id"),0d)/(timed?60:1)),amount=c.optInt("amount");
            if(done>=amount){if(any)return "";continue;}
            lines.add(label(c,hu,names)+" · "+done+"/"+amount+(timed?(hu?" perc":" min"):(hu?" kör":amount==1?" round":" rounds")));
        }
        return String.join(any?(hu?" vagy ":" or "):" + ",lines);
    }

    record Span(long start,long end){}
    static long union(List<Span> intervals,long from,long to){
        long cursor=from,total=0;
        intervals.sort(Comparator.comparingLong(Span::start));
        for(Span span:intervals){
            total+=Math.max(0,Math.min(to,span.end())-Math.max(cursor,span.start()));
            cursor=Math.max(cursor,span.end());
        }
        return total;
    }

    static double measured(PhoneStore s,JSONObject c,long from,long to){
        var db=s.getReadableDatabase();
        String[] range={Long.toString(from),Long.toString(to)};
        if(c.optString("kind").equals("rounds"))
            return android.database.DatabaseUtils.longForQuery(db,"SELECT COUNT(*) FROM focus_rounds WHERE at>=? AND at<?",range);
        JSONArray members=c.optJSONArray("members");
        Set<String> apps=new HashSet<>(),categories=new HashSet<>();
        for(int i=0;i<members.length();i++){
            JSONObject m=members.optJSONObject(i);
            if(m.optString("kind").equals("android"))apps.add(m.optString("value"));
            if(m.optString("kind").equals("category"))categories.add(m.optString("value"));
        }
        List<Span> intervals=new ArrayList<>();
        if(!apps.isEmpty()||categories.contains("games")||categories.contains("apps")){
            try(Cursor rows=db.rawQuery("SELECT s.package,s.start,s.finish,u.game FROM sessions s LEFT JOIN usage u ON s.day=u.day AND s.package=u.package WHERE s.finish>? AND s.start<?",range)){
                while(rows.moveToNext())if(apps.contains(rows.getString(0))||categories.contains(rows.getInt(3)==1?"games":"apps"))
                    intervals.add(new Span(rows.getLong(1),rows.getLong(2)));
            }
        }
        JSONObject selector=new JSONObject();PhoneRules.set(selector,"_braveSites",BraveSiteTracker.sitesFromMembers(members));
        if(BraveSiteTracker.hasSites(selector)||categories.contains("sites")){
            Map<String,Boolean> matches=new HashMap<>();
            try(Cursor rows=db.rawQuery("SELECT host,start,finish FROM brave_sites WHERE finish>? AND start<?",range)){
                while(rows.moveToNext())if(categories.contains("sites")||matches.computeIfAbsent(rows.getString(0),
                        host->!BraveSiteTracker.matchingSite(s,selector,host).isEmpty()))
                    intervals.add(new Span(rows.getLong(1),rows.getLong(2)));
            }
        }
        return union(intervals,from,to)/1000d;
    }

    static boolean shared(JSONObject rule){
        JSONObject scope=rule.optJSONObject("devices");
        return !rule.optString("_shared").isEmpty() && scope!=null && scope.optString("accounting","shared").equals("shared");
    }

    static Map<String,Double> progress(PhoneStore s,JSONObject rule,long now,boolean includeRemote){
        return progress(s,rule,now,includeRemote,null);
    }

    static Map<String,Double> local(PhoneStore s,JSONObject rule,long from,long to,long stamp){
        Map<String,Double> result=new LinkedHashMap<>();
        JSONArray items=items(rule);
        for(int i=0;i<items.length();i++){
            JSONObject c=items.optJSONObject(i);
            result.put(c.optString("id"),measured(s,c,Math.max(from,stamp+(c.optString("kind").equals("rounds")?1:0)),to));
        }
        return result;
    }

    static Map<String,Double> progress(PhoneStore s,JSONObject rule,long now,boolean includeRemote,String subject){
        int minute=rule.optInt("renewal",(int)s.number("day_start",0));ZoneId zone=ZoneId.systemDefault();
        String day=PhoneRules.day(now,minute,zone);
        long from=PhoneRules.clock(day,minute,minute,zone),to=PhoneRules.nextDay(now,minute,zone);
        Map<String,Long> peers=new HashMap<>();
        long stamp=UnlockCycle.start(s,rule,now,peers);
        if(subject!=null&&stamp>0)stamp=UnlockCycle.memberStart(s,rule,day,minute,subject);
        Map<String,Double> result=local(s,rule,from,to,stamp);
        if(includeRemote&&shared(rule)){
            String own=s.device();
            try(Cursor rows=s.getReadableDatabase().rawQuery("SELECT device,condition,amount FROM unlock_progress WHERE id=? AND day=? AND minute=?",
                    new String[]{rule.optString("_shared"),day,Integer.toString(minute)})){
                while(rows.moveToNext()){
                    String device=rows.getString(0),cid=rows.getString(1);
                    if(peers.getOrDefault(device,0L)!=stamp){
                        if(subject==null||!cid.startsWith(stamp+"#"))continue;
                        cid=cid.substring(cid.indexOf('#')+1);
                    }
                    if(result.containsKey(cid)&&!device.equals(own)&&PhoneShared.applies(s,rule.optJSONObject("devices"),device))
                        result.put(cid,result.get(cid)+rows.getDouble(2));
                }
            }
        }
        return result;
    }

    static String sourceSite(JSONObject rule,String host){
        JSONArray items=items(rule);String best="";
        if(items!=null)for(int i=0;i<items.length();i++){
            JSONObject selector=new JSONObject();
            PhoneRules.set(selector,"_braveSites",BraveSiteTracker.sitesFromMembers(items.optJSONObject(i).optJSONArray("members")));
            String site=BraveSiteTracker.mostSpecific(selector,host);
            if(site.length()>best.length())best=site;
        }
        return best;
    }
}
