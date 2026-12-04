package hu.keepimproving.android;

import android.widget.LinearLayout;
import org.json.JSONObject;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/** A glanceable view of usable daily allowances, without treating blocks as empty budgets. */
final class PhoneHome {
    static boolean hasTimedLimit(JSONObject rule) {
        return rule.optBoolean("limit",true)&&PhoneRules.limit(rule)>0;
    }

    static long remaining(PhoneRuntime.BudgetView view) {
        return Math.max(0,PhoneRules.limit(view.rule())-view.used());
    }

    static List<PhoneRuntime.BudgetView> today(PhoneStore store, List<PhoneRuntime.BudgetView> views,
            long now, boolean braveAvailable) {
        var result=new ArrayList<PhoneRuntime.BudgetView>();
        for(var view:views) {
            var rule=view.rule();
            if(!hasTimedLimit(rule)||!PhoneShared.applies(store,rule.optJSONObject("devices")))continue;
            if(!PhoneRules.hasAppBudgetTarget(rule)&&!(braveAvailable&&BraveSiteTracker.hasSites(rule)))continue;
            int renewal=rule.optInt("renewal",(int)store.number("day_start",0));
            if(PhoneRules.active(rule,PhoneRules.day(now,renewal,ZoneId.systemDefault())))result.add(view);
        }
        result.sort(Comparator.comparingLong(PhoneHome::remaining)
                .thenComparing(view->view.rule().optString("name"),String.CASE_INSENSITIVE_ORDER));
        return result;
    }

    static void budgets(MainActivity a) {
        LinearLayout box=a.card();box.setTag("today-budgets");
        a.heading(box,a.t("Time left today","Ma még ennyi időd van"));
        if(a.state==null) {
            box.addView(a.text(a.getString(R.string.loading),14,MainActivity.MUTED));
            return;
        }
        boolean brave=BraveSiteService.enabled(a), tracking=a.trackingReady();
        List<PhoneRuntime.BudgetView> views;
        try(PhoneStore store=new PhoneStore(a)) {
            views=today(store,a.state.budgets(),System.currentTimeMillis(),brave);
        }
        if(!tracking) {
            box.addView(a.text(a.t("Turn on measurement to see up-to-date remaining time.",
                    "Kapcsold be a mérést, hogy lásd, mennyi időd maradt."),15,MainActivity.MUTED));
            box.addView(a.button(a.t("Set up measurement","Mérés beállítása"),()->a.openSettingsAt("measurement")));
        } else {
            if(views.isEmpty())box.addView(a.text(a.t("No measured daily allowance applies to this phone today.",
                    "Ma nincs olyan aktív napi keret, amelyet ez a telefon mér."),15,MainActivity.MUTED));
            for(var view:views.subList(0,Math.min(3,views.size()))) {
                var rule=view.rule();long left=remaining(view);
                String label=rule.optString("name")+" · "+(left==0?a.t("Used up","Elfogyott"):a.budgetTime(left));
                if("shared".equals(scope(rule).optString("accounting")))label+=" · "+a.t("Shared","Közös");
                var action=a.button(label,()->a.openBudget(rule.optString("id")));
                action.setTag("today-budget:"+rule.optString("id"));
                action.setGravity(android.view.Gravity.START|android.view.Gravity.CENTER_VERTICAL);
                box.addView(action);
            }
            if(!brave&&a.state.budgets().stream().anyMatch(v->BraveSiteTracker.hasSites(v.rule())&&v.rule().optBoolean("enabled"))) {
                box.addView(a.button(a.t("Set up Brave website measurement","Brave-mérés beállítása"),
                        ()->a.openSettingsAt("brave-measurement")));
            }
        }
        var all=a.button(a.t("See all budgets","Összes keret"),()->a.showPage(2));
        all.setTag("today-all-budgets");box.addView(all);
    }

    static JSONObject scope(JSONObject rule) {
        JSONObject scope=rule.optJSONObject("devices");return scope==null?new JSONObject():scope;
    }

    static String budgetStatus(MainActivity a,JSONObject rule,PhoneRuntime.BudgetView view,long now,int renewal) {
        if(!rule.optBoolean("enabled",true))return a.t("Off","Kikapcsolva");
        if(!PhoneRules.active(rule,PhoneRules.day(now,renewal,ZoneId.systemDefault())))return a.t("Not active today","Ma nem aktív");
        if(rule.optBoolean("limit",true)&&PhoneRules.limit(rule)==0)return a.t("Always blocked while active","Aktív állapotban tiltva");
        if(view.result().pause())return a.t("Break until ","Szünet eddig: ")+java.text.DateFormat.getTimeInstance(
                java.text.DateFormat.SHORT,a.getResources().getConfiguration().getLocales().get(0)).format(new java.util.Date(view.result().until()));
        if(hasTimedLimit(rule)&&remaining(view)==0)return a.t("Daily time used up","Elfogyott a napi idő");
        return hasTimedLimit(rule)?a.t("Time left today","Mai hátralévő idő"):a.t("No daily time limit","Nincs napi időkorlát");
    }
}