package hu.keepimproving.android;

import android.content.Context;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.HashSet;
import org.json.JSONArray;
import org.json.JSONObject;

/** Local candidates for a temporary touch cover while the worker checks the actual rules. */
final class ShieldTargets {
    private final HashSet<String> packages=new HashSet<>();
    private final ArrayList<JSONObject> siteRules=new ArrayList<>();
    private final JSONArray excluded,games,nongames;
    private boolean gameCategory,appCategory;

    ShieldTargets(PhoneStore store){
        excluded=PhoneRules.array(store.get("excluded","[]"));
        games=PhoneRules.array(store.get("game_apps","[]"));
        nongames=PhoneRules.array(store.get("nongame_apps","[]"));
    }
    void addPackages(JSONArray apps){
        if(apps!=null)for(int i=0;i<apps.length();i++)packages.add(apps.optString(i));
    }
    void add(JSONObject rule){
        addPackages(rule.optJSONArray("apps"));
        String category=rule.optString("category");
        gameCategory|=category.equals("all")||category.equals("games");
        appCategory|=category.equals("all")||category.equals("apps");
        if(BraveSiteTracker.hasSites(rule))siteRules.add(rule);
    }
    boolean matches(Context context,String pkg,String host){
        if(pkg.isEmpty()||PhoneRules.contains(excluded,pkg))return false;
        if(packages.contains(pkg))return true;
        if(BraveSiteTracker.PACKAGE.equals(pkg)&&!host.isEmpty())
            for(var rule:siteRules)if(BraveSiteTracker.matches(rule,host))return true;
        if(gameCategory==appCategory)return gameCategory;
        return PhoneRuntime.game(context,pkg,games,nongames)?gameCategory:appCategory;
    }
    static ShieldTargets openingRules(PhoneStore store){
        ShieldTargets targets=new ShieldTargets(store);
        if(!"true".equals(store.get("enabled","false")))return null;
        JSONArray rules=store.rules("budget");
        long now=System.currentTimeMillis();int renewal=(int)store.number("day_start",0);
        for(int i=0;i<rules.length();i++){
            JSONObject rule=rules.optJSONObject(i);
            if(rule!=null&&PhoneOpeningChoice.hasQuestion(rule)&&PhoneShared.applies(store,rule.optJSONObject("devices"))
                    &&PhoneRules.active(rule,PhoneRules.day(now,rule.optInt("renewal",renewal),ZoneId.systemDefault())))targets.add(rule);
        }
        return targets;
    }
}
