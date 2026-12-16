package hu.keepimproving.android;

import java.net.IDN;
import java.util.*;
import org.json.*;
import static hu.keepimproving.android.PhoneRules.set;

/** Bridge the phone's runtime selectors and the existing shared member format. */
final class BudgetMembers {
    // An explicit empty array means the last PC/site member was removed. Old drafts
    // lack this key, so recover their non-phone selection from the shared record.
    static final String OTHER="_otherMembers";

    static JSONObject member(String kind,String value){
        JSONObject m=new JSONObject();set(m,"kind",kind);set(m,"value",value);return m;
    }

    static boolean other(JSONObject m){
        return switch(m.optString("kind")){
            case "android" -> false;
            case "category" -> m.optString("value").equals("sites");
            default -> true;
        };
    }

    static void apply(JSONObject local,JSONArray members){
        JSONArray apps=new JSONArray(),rest=new JSONArray();
        boolean games=false,applications=false;
        for(int i=0;i<members.length();i++){
            JSONObject m=members.optJSONObject(i);String v=m.optString("value");
            if(other(m))rest.put(m);
            else if(m.optString("kind").equals("android"))apps.put(v);
            else{games|=v.equals("games");applications|=v.equals("apps");}
        }
        set(local,"category",games&&applications?"all":games?"games":applications?"apps":"");
        set(local,"apps",apps);set(local,OTHER,rest);
        set(local,"_braveSites",BraveSiteTracker.sitesFromMembers(rest));
    }

    static JSONArray read(JSONObject local,JSONObject previous){
        JSONArray out=new JSONArray();String category=local.optString("category");
        for(String c:List.of("games","apps"))if(category.equals(c)||category.equals("all"))out.put(member("category",c));
        JSONArray apps=local.optJSONArray("apps");
        if(apps!=null)for(int i=0;i<apps.length();i++)out.put(member("android",apps.optString(i)));
        JSONArray rest=local.optJSONArray(OTHER);
        if(rest==null&&previous!=null)rest=previous.optJSONArray("members");
        if(rest!=null){
            for(int i=0;i<rest.length();i++){
                JSONObject m=rest.optJSONObject(i);
                if(m!=null&&other(m))out.put(m);
            }
        }else{
            JSONArray sites=local.optJSONArray("_braveSites");
            if(sites!=null)for(int i=0;i<sites.length();i++)out.put(member("site",sites.optString(i)));
        }
        return out;
    }

    static JSONArray current(MainActivity a,JSONObject rule){
        JSONObject previous=null;
        if(!rule.has(OTHER)&&!rule.optString("_shared").isEmpty()){
            try(PhoneStore s=new PhoneStore(a)){
                JSONObject entry=PhoneShared.records(s).optJSONObject(rule.optString("_shared"));
                if(entry!=null)previous=entry.optJSONObject("value");
            }
        }
        return read(rule,previous);
    }

    /** Only the domain is ever saved. Match website_identity.domain and Brave's www alias. */
    static String domain(String text){
        String raw=text.trim().toLowerCase(Locale.ROOT);
        if(raw.isEmpty()||raw.length()>2048)return "";
        if(raw.startsWith("*."))raw=raw.substring(2);
        boolean https=raw.startsWith("https://");
        if(https||raw.startsWith("http://"))raw=raw.substring(https?8:7);
        String host=raw.split("[/?#]",2)[0];
        if(host.isEmpty()||host.contains("@")||host.contains("\\"))return "";
        String port=https?"443":"80";
        int pos=host.lastIndexOf(':');
        if(pos>=0){
            port=host.substring(pos+1);host=host.substring(0,pos);
            if(!port.matches("[0-9]{1,5}")||Integer.parseInt(port)<1||Integer.parseInt(port)>65535)return "";
        }
        if(host.equals("localhost")||host.equals("127.0.0.1"))return "127.0.0.1:"+Integer.parseInt(port);
        if(host.endsWith("."))host=host.substring(0,host.length()-1);
        try{host=IDN.toASCII(host,IDN.USE_STD3_ASCII_RULES).toLowerCase(Locale.ROOT);}
        catch(IllegalArgumentException ex){return "";}
        if(host.length()>253||!host.contains(".")||host.endsWith(".")||host.matches("[0-9.]+")
                ||host.matches(".*\\.(local|localhost|internal|test|invalid|exe)"))return "";
        return BraveSiteTracker.normalize(host);
    }
}
