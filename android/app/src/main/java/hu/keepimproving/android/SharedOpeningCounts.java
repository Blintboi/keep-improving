package hu.keepimproving.android;

import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.Map;
import org.json.JSONArray;
import org.json.JSONObject;

/** Per-origin counts carried inside the existing authenticated statistics snapshot. */
final class SharedOpeningCounts {
    static final String FIELD="opening_counts";
    private static final int MAX_ROWS=1500;
    private static final Map<String,String> ANDROID_FOR_SITE=Map.of(
        "facebook.com","com.facebook.katana", "instagram.com","com.instagram.android");

    static void schema(SQLiteDatabase db){
        db.execSQL("CREATE TABLE IF NOT EXISTS shared_opening_counts (connection TEXT NOT NULL,device TEXT NOT NULL,budget TEXT NOT NULL,step TEXT NOT NULL,day TEXT NOT NULL,minute INTEGER NOT NULL,choice TEXT NOT NULL,subject TEXT NOT NULL,count INTEGER NOT NULL,PRIMARY KEY(connection,budget,step,day,minute,device,choice,subject))");
    }
    static void validate(JSONArray rows)throws Exception{
        if(rows.length()>MAX_ROWS)throw new IllegalArgumentException(FIELD);
        var seen=new HashSet<String>();
        for(int i=0;i<rows.length();i++){
            JSONArray row=rows.getJSONArray(i);
            if(row.length()!=7)throw new IllegalArgumentException(FIELD);
            String budget=row.getString(0),step=row.getString(1),date=row.getString(2),choice=row.getString(4),subject=row.getString(5);
            Object minute=row.get(3),count=row.get(6);
            SyncProtocol.date(date);
            if(!budget.matches("[0-9a-f]{32}")||!step.matches("[A-Za-z0-9_-]{1,64}")||date.length()!=10||
               !choice.matches("[A-Za-z0-9_-]{1,64}")||!subject.isEmpty()&&!subject.matches("[0-9a-f]{64}")||
               !integer(minute,0,1439)||!integer(count,1,Integer.MAX_VALUE)||
               !seen.add(String.join(":",budget,step,date,minute.toString(),choice,subject)))
                throw new IllegalArgumentException(FIELD);
        }
    }
    private static boolean integer(Object x,long min,long max){
        return (x instanceof Integer||x instanceof Long)&&((Number)x).longValue()>=min&&((Number)x).longValue()<=max;
    }
    static void accept(PhoneStore s,JSONObject snapshot,String code)throws Exception{
        if(!snapshot.has(FIELD))return;
        JSONArray rows=snapshot.getJSONArray(FIELD);
        String connection=PhoneShared.connection(code),device=snapshot.getString("device");
        var db=s.getWritableDatabase();
        db.delete("shared_opening_counts","connection=? AND device=?",new String[]{connection,device});
        for(int i=0;i<rows.length();i++){
            JSONArray r=rows.getJSONArray(i);
            db.execSQL("INSERT INTO shared_opening_counts VALUES (?,?,?,?,?,?,?,?,?)",new Object[]{connection,device,r.getString(0),r.getString(1),r.getString(2),r.getInt(3),r.getString(4),r.getString(5),r.getInt(6)});
        }
    }
    static String subjectKey(String subject){return PhoneShared.hash("KeepImproving/opening-activity/v1\0"+subject);}
    // Keep original receipt identities on disk and on the wire, including those from older clients.
    static String pairedSubject(JSONObject rule,String subject){
        for(var pair:ANDROID_FOR_SITE.entrySet()){
            String site="site:"+pair.getKey(),app="app:"+pair.getValue();
            if((subject.equals(site)||subject.equals(app))
                &&PhoneRules.contains(rule.optJSONArray("apps"),pair.getValue())
                &&PhoneRules.contains(rule.optJSONArray("_braveSites"),pair.getKey()))
                return subject.equals(site)?app:site;
        }
        return subject;
    }
    static String stepId(JSONObject step){
        JSONObject source=step.optJSONObject("_source");
        return source==null?step.optString("id"):source.optString("id");
    }
    static boolean shared(PhoneStore s,JSONObject rule){
        JSONObject scope=rule.optJSONObject("devices");
        return !rule.optString("_shared").isEmpty()&&scope!=null&&!scope.optString("mode").equals("device")
            &&scope.optString("accounting","shared").equals("shared")&&!PhoneShared.connection(s).isEmpty()
            &&PhoneShared.applies(s,scope);
    }
    static int minute(PhoneStore s,JSONObject rule){return rule.optInt("renewal",(int)s.number("day_start",0));}
    static long used(PhoneStore s,JSONObject rule,JSONObject step,String day,String choice,String subject,String paired){
        long total=0;
        String self=s.device();
        String key=subject==null?"":subjectKey(subject);
        String otherKey=subject==null||paired.equals(subject)?key:subjectKey(paired);
        try(Cursor c=s.getReadableDatabase().rawQuery("SELECT device,count FROM shared_opening_counts WHERE connection=? AND budget=? AND step=? AND day=? AND minute=? AND choice=? AND subject IN (?,?)",
            new String[]{PhoneShared.connection(s),rule.optString("_shared"),stepId(step),day,Integer.toString(minute(s,rule)),choice,key,otherKey})){
            while(c.moveToNext())if(!self.equals(c.getString(0))&&PhoneShared.applies(s,rule.optJSONObject("devices"),c.getString(0)))total+=c.getLong(1);
        }
        return total;
    }
    static JSONArray snapshot(PhoneStore s,long now)throws Exception{
        var rows=new ArrayList<JSONArray>();
        JSONArray rules=s.rules("budget");
        for(int i=0;i<rules.length();i++){
            JSONObject rule=rules.getJSONObject(i);
            if(!shared(s,rule))continue;
            int minute=minute(s,rule);
            String since=LocalDate.parse(PhoneRules.day(now,minute,ZoneId.systemDefault())).minusDays(1).toString();
            JSONArray steps=rule.optJSONArray("steps");
            if(steps==null)continue;
            for(int j=0;j<steps.length();j++){
                JSONObject step=steps.getJSONObject(j),spec=step.optJSONObject("session_choice");
                if(spec==null)continue;
                boolean separate=spec.optString("allocation").equals("activity");
                String column=separate?"subject":"''";
                JSONArray options=spec.getJSONArray("options");
                for(int k=0;k<options.length();k++){
                    JSONObject option=options.getJSONObject(k);
                    if(option.isNull("limit"))continue;
                    String choice=option.getString("id");
                    try(Cursor c=s.getReadableDatabase().rawQuery("SELECT day,"+column+",COUNT(*) FROM phone_opening_answers WHERE budget=? AND step=? AND day>=? AND choice=? GROUP BY day,"+column,
                        new String[]{rule.optString("id"),step.optString("id"),since,choice})){
                        while(c.moveToNext())rows.add(new JSONArray().put(rule.optString("_shared")).put(stepId(step)).put(c.getString(0))
                            .put(minute).put(choice).put(separate?subjectKey(c.getString(1)):"").put(c.getLong(2)));
                    }
                }
            }
        }
        rows.sort(Comparator.comparing((JSONArray row)->row.optString(2)).thenComparing(row->row.toString()).reversed());
        return new JSONArray(rows.subList(0,Math.min(rows.size(),MAX_ROWS)));
    }
}
