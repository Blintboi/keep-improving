package hu.keepimproving.android;

import java.net.IDN;
import java.text.Normalizer;
import java.util.*;
import java.util.regex.Pattern;
import org.json.*;

/** One row per member identity. PC commands use native game IDs, shared rules use statistics IDs. */
final class BudgetCatalog {
    record Entry(String kind,String value,String title,String search,String category){
        String key(){return kind+":"+value;}
        JSONObject member(){return BudgetMembers.member(kind,value);}
    }
    private static final Pattern MARKS=Pattern.compile("\\p{M}+");
    private static final Pattern PACKAGE=Pattern.compile("[A-Za-z0-9_]+(?:\\.[A-Za-z0-9_]+)+");
    static String fold(String s){
        return MARKS.matcher(Normalizer.normalize(s,Normalizer.Form.NFD)).replaceAll("").toLowerCase(Locale.ROOT);
    }
    // The local and synced catalogs usually contain only the host, without a page title.
    static final Map<String,String> SERVICES=Map.of(
            "search.google.com","Google Search Console",
            "studio.youtube.com","YouTube Studio",
            "analytics.google.com","Google Analytics");
    static boolean matches(String haystack,String[] terms){
        for(String word:terms)if(!haystack.contains(word))return false;
        return true;
    }
    final Map<String,Entry> items=new LinkedHashMap<>();
    final Map<String,String> labels=new HashMap<>();
    final boolean remote;
    final String selectedPc;

    BudgetCatalog(MainActivity a,JSONObject pc){
        remote=pc!=null;selectedPc=remote?pc.optString("device"):"";
        labels.put("android",a.t("Phone","Telefon"));labels.put("game",a.t("PC game","PC-s játék"));
        labels.put("app",a.t("PC app","PC-s alkalmazás"));labels.put("site",a.t("Website","Weboldal"));
        labels.put("games",a.t("All games","Összes játék"));labels.put("apps",a.t("All applications","Összes alkalmazás"));
        labels.put("sites",a.t("All websites on PC","Összes weboldal a PC-n"));
        labels.put("unknown",a.t("Unavailable game","Nem elérhető játék"));
    }

    void add(String kind,String v,String title,boolean phoneGame){
        if(v.isEmpty()||v.indexOf(0)>=0||v.length()>2048)return;
        String category=switch(kind){
            case "android" -> phoneGame?"games":"apps";
            case "game" -> "games";
            case "app" -> "apps";
            case "site" -> "sites";
            default -> "";
        };
        if(kind.equals("android")&&(v.length()>255||!PACKAGE.matcher(v).matches()))return;
        if(kind.equals("app")&&(!v.endsWith(".exe")||v.contains(":")||v.contains("\\")||v.contains("/")))return;
        if(kind.equals("category"))title=labels.getOrDefault(v,v);
        if(kind.equals("site")){
            String service=SERVICES.get(v);
            if(service!=null)title=service+"\n"+v;
            else if(!title.isBlank()&&!title.equals(v))title=title+"\n"+v;
        }
        if(title.isBlank())title=v;
        if(kind.equals("game")&&title.matches("(?i)(?:title:|unknown:)?[0-9a-f]{24,}"))title=labels.get("unknown");
        String text=title.equals(v)?title:title+" "+v;
        if(kind.equals("site"))text+=" "+IDN.toUnicode(v);
        Entry entry=new Entry(kind,v,title,fold(text),category);
        items.put(entry.key(),entry);
    }

    void history(JSONObject snapshot){
        boolean ownPc=selectedPc.equals(snapshot.optString("device"));
        JSONArray apps=snapshot.optJSONArray("android_apps");
        if(apps!=null)for(int i=0;i<apps.length();i++){
            JSONArray row=apps.optJSONArray(i);
            if(row!=null&&!items.containsKey("android:"+row.optString(0)))add("android",row.optString(0),row.optString(1),row.optBoolean(2));
        }
        JSONArray activity=snapshot.optJSONArray("activity");
        if(activity!=null)for(int i=activity.length()-1;i>=0;i--){
            JSONArray row=activity.optJSONArray(i);if(row==null)continue;
            String k=row.optString(1),v=row.optString(2);
            if(k.equals("app")&&v.startsWith("android:")){k="android";v=v.substring(8);}
            if(remote&&!ownPc&&k.equals("app"))continue;
            if(!k.equals("site")&&!k.equals("android")&&!k.equals("app"))continue;
            v=RemoteScreens.canonical(k,v);
            if(!items.containsKey(k+":"+v)){
                if(k.equals("site")&&!BudgetMembers.domain(v).equals(v))continue;
                add(k,v,row.optString(3),false);
            }
        }
        JSONArray games=snapshot.optJSONArray("rows");
        if(!remote&&games!=null)for(int i=games.length()-1;i>=0;i--){
            JSONArray r=games.optJSONArray(i);if(r==null)continue;
            String v=r.optString(1);boolean phone=v.startsWith("android:");
            String k=phone?"android":"game";if(phone)v=v.substring(8);
            if(!items.containsKey(k+":"+v))add(k,v,r.optString(2),phone);
        }
    }

    void computer(JSONObject device){
        if(remote&&!selectedPc.equals(device.optString("device")))return;
        JSONArray games=device.optJSONArray("games");
        if(games!=null)for(int i=0;i<games.length();i++){
            JSONObject row=games.optJSONObject(i);if(row==null)continue;
            String key=remote?row.optString("id"):row.optString("statistics_id",row.optString("id"));
            add("game",key,row.optString("name"),false);
        }
        JSONArray activities=device.optJSONArray("activities");
        if(activities!=null)for(int i=0;i<activities.length();i++){
            JSONObject row=activities.optJSONObject(i);if(row==null)continue;
            String k=row.optString("kind"),v=RemoteScreens.canonical(k,row.optString("key"));
            if(k.equals("app")||k.equals("site")&&BudgetMembers.domain(v).equals(v))add(k,v,row.optString("name"),false);
        }
    }

    void include(JSONArray members){
        if(members==null)return;
        for(int i=0;i<members.length();i++){
            JSONObject m=members.optJSONObject(i);if(m==null)continue;
            String k=m.optString("kind"),v=m.optString("value");
            if(!items.containsKey(k+":"+v))add(k,v,v,false);
        }
    }

    void load(List<AppCatalog.Item> phone,List<JSONObject> snapshots,List<JSONObject> pcs,List<JSONArray> groups){
        for(String c:List.of("games","apps","sites"))if(!c.equals("sites")||remote||!pcs.isEmpty())add("category",c,c,false);
        for(var app:phone)add("android",app.pkg(),app.name(),app.game());
        for(JSONObject snap:snapshots)history(snap);
        for(JSONObject pc:pcs)computer(pc);
        for(JSONArray group:groups)include(group);
    }
}
