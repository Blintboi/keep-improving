package hu.keepimproving.android;

import java.time.ZoneId;
import java.util.*;
import org.json.JSONObject;
import org.json.JSONArray;

/** Cycle boundaries use milliseconds since epoch, like the phone activity ledger. */
final class UnlockCycle {
    static String repeat(JSONObject b){
        JSONObject gate=b.optJSONObject("unlock");
        return gate==null?"":gate.optString("repeat");
    }

    static String answer(JSONObject step,String choice){
        JSONObject source=step.optJSONObject("_source");
        return "choice:"+(source==null?step:source).optString("id")+":"+choice;
    }

    static boolean includes(JSONArray steps,String target){
        for(int i=0;steps!=null&&i<steps.length();i++){
            JSONObject step=steps.optJSONObject(i),spec=step.optJSONObject("session_choice");
            JSONArray options=spec==null?null:spec.optJSONArray("options");
            for(int j=0;options!=null&&j<options.length();j++)
                if(answer(step,options.optJSONObject(j).optString("id")).equals(target))return true;
        }
        return false;
    }

    static void reset(PhoneStore s,JSONObject b,String day,String reason,long stamp){
        if(!reason.equals(repeat(b)))return;
        int minute=b.optInt("renewal",(int)s.number("day_start",0));
        var db=s.getWritableDatabase();
        db.execSQL("INSERT OR IGNORE INTO unlock_cycle VALUES (?,?,?,?,?)",
            new Object[]{b.optString("id"),day,minute,reason,stamp});
        db.execSQL("UPDATE unlock_cycle SET stamp=MAX(stamp,?) WHERE budget=? AND day=? AND minute=? AND reason=?",
            new Object[]{stamp,b.optString("id"),day,minute,reason});
        if(BudgetUnlock.shared(b))PhoneSync.dirty(s);
    }

    static long start(PhoneStore s,JSONObject b,long now,Map<String,Long> peers){
        String reason=repeat(b);
        if(reason.isEmpty())return 0;
        int minute=b.optInt("renewal",(int)s.number("day_start",0));
        String day=PhoneRules.day(now,minute,ZoneId.systemDefault());
        var db=s.getReadableDatabase();
        long stamp=android.database.DatabaseUtils.longForQuery(db,
            "SELECT COALESCE(MAX(stamp),0) FROM unlock_cycle WHERE budget=? AND day=? AND minute=? AND reason=?",
            new String[]{b.optString("id"),day,Integer.toString(minute),reason});
        if(BudgetUnlock.shared(b)){
            String own=s.device();
            try(var rows=db.rawQuery("SELECT device,stamp FROM unlock_peer WHERE id=? AND day=? AND minute=? AND reason=?",
                new String[]{b.optString("_shared"),day,Integer.toString(minute),reason})){
                while(rows.moveToNext()){
                    String device=rows.getString(0);
                    if(!device.equals(own)&&PhoneShared.applies(s,b.optJSONObject("devices"),device)){
                        peers.put(device,rows.getLong(1));stamp=Math.max(stamp,rows.getLong(1));
                    }
                }
            }
        }
        return stamp;
    }

    static boolean separate(JSONObject b,JSONObject spec){
        return b.optJSONObject("unlock").optString("consumption",spec.optString("allocation")).equals("activity");
    }

    record Members(Map<String,Long> own,Map<String,Long> latest) {}

    static Members members(PhoneStore s,JSONObject b,String day,int minute){
        String reason=repeat(b),id=b.optString("id"),shared=b.optString("_shared");
        String[] parts=reason.split(":");
        String stepId=parts[1],choice=parts[2];
        JSONArray steps=b.optJSONArray("steps");
        for(int i=0;steps!=null&&i<steps.length();i++){
            JSONObject step=steps.optJSONObject(i);
            if(answer(step,choice).equals(reason))stepId=step.optString("id");
        }
        var db=s.getReadableDatabase();
        Map<String,Long> own=new HashMap<>();
        // The global cutoff also exists on installations predating member cycles.
        try(var rows=db.rawQuery("SELECT a.subject,MAX(a.at) FROM phone_opening_answers a JOIN unlock_cycle u ON u.budget=a.budget AND u.day=a.day "+
            "WHERE a.budget=? AND a.step=? AND a.day=? AND a.choice=? AND u.minute=? AND u.reason=? AND a.at<=u.stamp GROUP BY a.subject",
            new String[]{id,stepId,day,choice,""+minute,reason})){
            while(rows.moveToNext())own.put(SharedOpeningCounts.subjectKey(rows.getString(0)),rows.getLong(1));
        }
        Map<String,Long> latest=new HashMap<>(own);
        if(BudgetUnlock.shared(b)){
            Map<String,Long> legacy=new HashMap<>();
            String self=s.device();
            try(var rows=db.rawQuery("SELECT device,reason,stamp FROM unlock_peer WHERE id=? AND day=? AND minute=?",
                    new String[]{shared,day,""+minute})){
                while(rows.moveToNext()){
                    String device=rows.getString(0),label=rows.getString(1);
                    if(self.equals(device)||!PhoneShared.applies(s,b.optJSONObject("devices"),device))continue;
                    if(label.equals(reason))legacy.putIfAbsent(device,rows.getLong(2));
                    else if(label.equals(reason+"#"))legacy.put(device,0L);
                    else if(label.startsWith(reason+"#"))latest.merge(label.substring(reason.length()+1),rows.getLong(2),Math::max);
                }
            }
            // An old peer may echo a reset. Attribute it only to known answers.
            for(var entry:legacy.entrySet())if(entry.getValue()>0){
                try(var rows=db.rawQuery("SELECT subject FROM shared_opening_counts WHERE connection=? AND budget=? AND step=? AND day=? AND minute=? AND device=? AND choice=? AND subject<>''",
                        new String[]{PhoneShared.connection(s),shared,parts[1],day,""+minute,entry.getKey(),choice})){
                    while(rows.moveToNext())latest.merge(rows.getString(0),entry.getValue(),Math::max);
                }
            }
        }
        return new Members(own,latest);
    }

    static long memberStart(PhoneStore s,JSONObject b,String day,int minute,String subject){
        var latest=members(s,b,day,minute).latest();
        long stamp=latest.getOrDefault(SharedOpeningCounts.subjectKey(subject),0L);
        if(SharedOpeningCounts.shared(s,b)){
            String paired=SharedOpeningCounts.pairedSubject(b,subject);
            if(!paired.equals(subject))stamp=Math.max(stamp,latest.getOrDefault(SharedOpeningCounts.subjectKey(paired),0L));
        }
        return stamp;
    }

    static String pending(PhoneStore s,JSONObject b,long now,JSONObject spec,String subject){
        return BudgetUnlock.pending(b,BudgetUnlock.progress(s,b,now,true,separate(b,spec)?subject:null),
            PhoneLocale.language(s.context).equals("hu"),BudgetUnlock.overlayLabels(s.context,b));
    }

    static String pending(PhoneStore s,JSONObject b,long now){
        return BudgetUnlock.pending(b,BudgetUnlock.progress(s,b,now,true),
            PhoneLocale.language(s.context).equals("hu"),BudgetUnlock.overlayLabels(s.context,b));
    }
}
