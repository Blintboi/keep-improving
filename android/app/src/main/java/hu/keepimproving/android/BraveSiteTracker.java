package hu.keepimproving.android;

import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import java.net.IDN;
import java.time.ZoneId;
import java.util.LinkedHashSet;
import java.util.Locale;
import org.json.JSONArray;
import org.json.JSONObject;

/** Opt-in local Brave address-bar observations. Raw URLs and unconfigured hosts are never retained. */
final class BraveSiteTracker {
    static final String PACKAGE = "com.brave.browser";
    private static final long MAX_GAP = 12_000;
    // Access only from the same worker as PhoneRuntime.
    private static String lastHost = "";
    private static long lastAt;

    static void schema(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE IF NOT EXISTS brave_sites (host TEXT NOT NULL,day TEXT NOT NULL,start INTEGER NOT NULL,finish INTEGER NOT NULL,PRIMARY KEY(host,start))");
        db.execSQL("CREATE INDEX IF NOT EXISTS brave_site_day ON brave_sites(day,host)");
        db.execSQL("CREATE INDEX IF NOT EXISTS brave_site_time ON brave_sites(finish,start)");
        db.execSQL("CREATE INDEX IF NOT EXISTS brave_site_end ON brave_sites(host,finish)");
    }

    static String normalize(String value) {
        if(value!=null && value.matches("127[.]0[.]0[.]1:[0-9]{1,5}")){
            int port=Integer.parseInt(value.substring(value.indexOf(':')+1));
            return port>0&&port<=65535?"127.0.0.1:"+port:"";
        }
        if (value == null || value.length() > 254 || value.indexOf('/') >= 0
                || value.indexOf(':') >= 0 || value.indexOf('@') >= 0
                || value.indexOf('?') >= 0 || value.indexOf('#') >= 0) return "";
        String host;
        try { host = IDN.toASCII(value.trim().replaceFirst("[.]$", ""), IDN.USE_STD3_ASCII_RULES).toLowerCase(Locale.ROOT); }
        catch (IllegalArgumentException ex) { return ""; }
        if (host.startsWith("www.")) host = host.substring(4);
        return host.contains(".") ? host : "";
    }

    static JSONArray sitesFromMembers(JSONArray members) {
        LinkedHashSet<String> hosts = new LinkedHashSet<>();
        if (members != null) for (int i = 0; i < members.length(); i++) {
            JSONObject member = members.optJSONObject(i);
            if (member == null || !member.optString("kind").equals("site")) continue;
            String host = normalize(member.optString("value"));
            if (!host.isEmpty()) hosts.add(host);
        }
        JSONArray sites = new JSONArray();
        for (String host : hosts) sites.put(host);
        return sites;
    }

    static boolean hasSites(JSONObject rule) {
        JSONArray sites = rule.optJSONArray("_braveSites");
        return sites != null && sites.length() != 0;
    }

    static String mostSpecific(JSONObject rule, String host) {
        JSONArray sites = rule.optJSONArray("_braveSites");
        String best = "";
        if (!host.isEmpty() && sites != null) for (int i = 0; i < sites.length(); i++) {
            String site = sites.optString(i);
            if (site.length() > best.length()
                    && (host.equals(site) || host.endsWith("." + site))) best = site;
        }
        return best;
    }

    /** Runtime observations have already been resolved to one configured domain. */
    static boolean matches(JSONObject rule, String selectedHost) {
        return !selectedHost.isEmpty() && PhoneRules.contains(rule.optJSONArray("_braveSites"),selectedHost);
    }

    /** Resolve raw addresses and historical hosts against the current membership of every budget. */
    static String matchingSite(PhoneStore store, JSONObject rule, String host) {
        String candidate = mostSpecific(rule,host);
        if (candidate.isEmpty() || candidate.equals(host)) return candidate;
        JSONArray rules = store.rules("budget");
        for (int i=0; i<rules.length(); i++) {
            if (mostSpecific(rules.optJSONObject(i),host).length() > candidate.length()) return "";
        }
        return candidate;
    }

    static String selectedDomain(PhoneStore store, String host) {
        if (host.isEmpty()) return "";
        String best = "";
        boolean enabled = false;
        String source="";
        JSONArray rules = store.rules("budget");
        for (int i=0; i<rules.length(); i++) {
            JSONObject rule = rules.optJSONObject(i);
            if(rule.has("unlock")&&rule.optBoolean("enabled",true)&&PhoneShared.applies(store,rule.optJSONObject("devices"))){
                String site=BudgetUnlock.sourceSite(rule,host);
                if(site.length()>source.length())source=site;
            }
            String candidate = mostSpecific(rule,host);
            if (candidate.isEmpty() || candidate.length() < best.length()) continue;
            if (candidate.length() > best.length()) {
                best = candidate;
                enabled = false;
            }
            enabled |= rule.optBoolean("enabled",true) && PhoneShared.applies(store,rule.optJSONObject("devices"));
        }
        return enabled ? best : best.isEmpty() ? source : "";
    }

    static boolean active(Context context, PhoneStore store) {
        return BraveSiteService.enabled(context) && store.get("enabled","false").equals("true")
                && PhoneUsage.allowed(context)
                && !PhoneRules.contains(PhoneRules.array(store.get("excluded","[]")), PACKAGE);
    }

    static String current(PhoneStore store, long now) {
        return now >= lastAt && now - lastAt <= MAX_GAP ? selectedDomain(store,lastHost) : "";
    }

    static void observe(Context context, String input, long now) {
        boolean notify = false;
        try (PhoneStore store = new PhoneStore(context)) {
            boolean active = active(context,store);
            String candidate = active ? normalize(input) : "";
            String host = selectedDomain(store,candidate);
            if (host.equals(lastHost) && now >= lastAt && (host.isEmpty() || now - lastAt < 4000)) return;
            if (active && now > lastAt && now - lastAt <= MAX_GAP && !selectedDomain(store,lastHost).isEmpty()) {
                record(store,lastHost,lastAt,now);
                notify = true;
            }
            if(!host.equals(lastHost)){notify=true;ShieldService.siteChanged(host);}
            else if(!host.isEmpty()&&(now<lastAt||now-lastAt>MAX_GAP))notify=true;
            lastHost = host;
            lastAt = now;
        }
        if (notify) {
            if (!ShieldService.connected()) PhoneRuntime.refresh(context,false);
            PhoneRuntime.changed(context);
        }
    }

    static void record(PhoneStore store, String host, long from, long to) {
        if (host.isEmpty() || to <= from) return;
        int renewal = (int)store.number("day_start",0);
        ZoneId zone = ZoneId.systemDefault();
        SQLiteDatabase db = store.getWritableDatabase();
        db.beginTransaction();
        try {
            long knownEnd=android.database.DatabaseUtils.longForQuery(db,"SELECT COALESCE(MAX(finish),0) FROM brave_sites",null);
            from=Math.max(from,knownEnd);JSONArray rules=PhoneOpeningChoice.hasFree()?store.rules("budget"):null;
            for (var part : CoverageLedger.parts(store.coverage(PACKAGE,from,to),from,to)) {
                long start = part.start();
                while (start < part.end()) {
                    long end = Math.min(part.end(),PhoneRules.nextDay(start,renewal,zone));
                    if (end <= start) break;
                    String day = PhoneRules.day(start,renewal,zone);
                    if(rules!=null)PhoneOpeningChoice.siteFree(store,rules,host,start,end);
                    // Merge contiguous heartbeats. Keep a day boundary for daily statistics.
                    db.execSQL("UPDATE brave_sites SET finish=? WHERE host=? AND day=? AND finish=?",
                            new Object[]{end,host,day,start});
                    if (android.database.DatabaseUtils.longForQuery(db,"SELECT changes()",null) == 0)
                        db.execSQL("INSERT OR IGNORE INTO brave_sites VALUES (?,?,?,?)",new Object[]{host,day,start,end});
                    start = end;
                }
            }
            db.setTransactionSuccessful();
        } finally { db.endTransaction(); }
    }

    private static boolean included(PhoneStore store, JSONObject rule) {
        if (!hasSites(rule)) return false;
        boolean game = PhoneRules.contains(PhoneRules.array(store.get("game_apps","[]")),PACKAGE)
                && !PhoneRules.contains(PhoneRules.array(store.get("nongame_apps","[]")),PACKAGE);
        // Browser-app membership already covers the same time and sessions.
        return !PhoneRules.matches(rule,PACKAGE,game);
    }

    static long budgetMillis(PhoneStore store, JSONObject rule, String day, int renewal) {
        if (!included(store,rule)) return 0;
        ZoneId zone = ZoneId.systemDefault();
        long from=PhoneRules.clock(day,renewal,renewal,zone), to=PhoneRules.nextDay(from,renewal,zone), total=0;
        try(Cursor c=store.getReadableDatabase().rawQuery("SELECT host,start,finish FROM brave_sites WHERE start<? AND finish>?",
                new String[]{Long.toString(to),Long.toString(from)})) {
            var membership = new java.util.HashMap<String,Boolean>();
            while(c.moveToNext()) if(membership.computeIfAbsent(c.getString(0), h -> !matchingSite(store,rule,h).isEmpty())){
                long begin=Math.max(from,c.getLong(1)),end=Math.min(to,c.getLong(2));
                total+=Math.max(0,end-begin-PhoneOpeningChoice.siteFreeMillis(store,rule.optString("id"),c.getString(0),begin,end));
            }
        }
        return total;
    }

    static long budgetSessions(PhoneStore store, JSONObject rule, String day, int renewal) {
        if (!included(store,rule)) return 0;
        ZoneId zone = ZoneId.systemDefault();
        long from=PhoneRules.clock(day,renewal,renewal,zone),to=PhoneRules.nextDay(from,renewal,zone),total=0;
        try(Cursor c=store.getReadableDatabase().rawQuery("SELECT s.host,COUNT(*) FROM brave_sites s WHERE s.start>=? AND s.start<? AND NOT EXISTS(SELECT 1 FROM brave_sites p WHERE p.finish=s.start AND p.host=s.host) GROUP BY s.host",
                new String[]{Long.toString(from),Long.toString(to)})) {
            while(c.moveToNext()) if(!matchingSite(store,rule,c.getString(0)).isEmpty()) total+=c.getLong(1);
        }
        return total;
    }

    static boolean sharesDailyTotals(PhoneStore store,String code) {
        return !code.isEmpty()&&PhoneShared.connection(code).equals(store.get("brave_stats_group",""));
    }

    static void setSharesDailyTotals(PhoneStore store,String code,boolean share) {
        if(share&&code.isEmpty())return;
        store.put("brave_stats_group",share?PhoneShared.connection(code):"");
        PhoneSync.dirty(store);
    }

    static void appendSharedDailyTotals(PhoneStore store, JSONObject snapshot, String code) throws Exception {
        if(!sharesDailyTotals(store,code))return;
        JSONArray activity=snapshot.getJSONArray("activity");
        var eligible=new java.util.HashMap<String,Boolean>();
        // Only daily roll-ups for exact configured identities; never send timestamps or session counts.
        try(Cursor c=store.getReadableDatabase().rawQuery(
                "SELECT day,host,SUM(finish-start) FROM brave_sites GROUP BY day,host ORDER BY day DESC,host",null)) {
            while(activity.length()<100000&&c.moveToNext()) {
                String host=c.getString(1);double seconds=c.getLong(2)/1000.0;
                if(seconds<=0||seconds>172800||!normalize(host).equals(host)||host.isEmpty())continue;
                if(eligible.computeIfAbsent(host,key->selectedDomain(store,key).equals(key)))
                    activity.put(new JSONArray().put(c.getString(0)).put("site").put(host).put(host).put(seconds));
            }
        }
    }

    static void appendLocal(PhoneStore store, JSONObject snapshot) throws Exception {
        JSONArray activity=snapshot.getJSONArray("activity");
        try(Cursor c=store.getReadableDatabase().rawQuery("SELECT day,host,SUM(finish-start) FROM brave_sites GROUP BY day,host ORDER BY day,host",null)) {
            while(c.moveToNext()) activity.put(new JSONArray().put(c.getString(0)).put("site").put(c.getString(1)).put(c.getString(1)).put(c.getLong(2)/1000.0));
        }
        JSONObject sessions=snapshot.optJSONObject("sessions");
        if(sessions!=null) {
            JSONArray rows=sessions.getJSONArray("rows");
            try(Cursor c=store.getReadableDatabase().rawQuery("SELECT s.day,s.host,COUNT(*) FROM brave_sites s WHERE NOT EXISTS(SELECT 1 FROM brave_sites p WHERE p.finish=s.start AND p.host=s.host) GROUP BY s.day,s.host",null)) {
                while(c.moveToNext()) rows.put(new JSONArray().put(c.getString(0)).put("site").put(c.getString(1)).put(c.getLong(2)));
            }
        }
        snapshot.put("_localBrave",true);
    }
}
