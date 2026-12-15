package hu.keepimproving.android;

import java.time.*;
import java.util.*;
import org.json.*;

/** Keep the budget records compatible with clients that reject unknown keys. */
final class UnlockSync {
    static final String FIELD="budget_unlocks", TOTALS="unlock_progress";
    static void export(PhoneStore store,JSONObject snapshot,JSONObject payload)throws JSONException{
        JSONObject records=payload.getJSONObject("records"),rules=new JSONObject();
        for(String id:PhoneShared.keys(records)){
            JSONObject row=records.getJSONObject(id),v=row.optJSONObject("value");
            if(row.optString("kind").equals("budget")&&v!=null&&v.has("unlock"))rules.put(id,v.remove("unlock"));
        }
        snapshot.put(FIELD,rules);
        if(rules.length()==0)return;
        long now=System.currentTimeMillis();
        JSONArray budgets=store.rules("budget"),rows=new JSONArray();
        for(int i=0;i<budgets.length();i++){
            JSONObject rule=budgets.getJSONObject(i);
            String id=rule.optString("_shared");
            if(!rules.has(id)||!BudgetUnlock.shared(rule)||!PhoneShared.applies(store,rule.optJSONObject("devices")))continue;
            int minute=rule.optInt("renewal",(int)store.number("day_start",0));
            String day=PhoneRules.day(now,minute,ZoneId.systemDefault());
            for(var entry:BudgetUnlock.progress(store,rule,now,false).entrySet())if(entry.getValue()>0)
                rows.put(new JSONArray().put(id).put(entry.getKey()).put(day).put(minute).put(entry.getValue()));
        }
        if(rows.length()>0)snapshot.put(TOTALS,rows);
    }

    static void restore(JSONObject payload,JSONObject snapshot)throws JSONException{
        if(!snapshot.has(FIELD))return;
        JSONObject rules=snapshot.getJSONObject(FIELD),records=payload.getJSONObject("records");
        Set<String> valid=new HashSet<>();
        for(String id:PhoneShared.keys(rules)){
            JSONObject record=records.getJSONObject(id),value=record.getJSONObject("value");
            BudgetUnlock.require(record.getString("kind").equals("budget"));
            value.put("unlock",rules.getJSONObject(id));BudgetUnlock.validate(value);
            JSONArray conditions=BudgetUnlock.items(value);
            for(int i=0;i<conditions.length();i++)valid.add(id+":"+conditions.getJSONObject(i).getString("id"));
        }
        if(!snapshot.has(TOTALS))return;
        JSONArray totals=snapshot.getJSONArray(TOTALS);BudgetUnlock.require(totals.length()<=4000);
        Set<String> seen=new HashSet<>();
        for(int i=0;i<totals.length();i++){
            JSONArray row=totals.getJSONArray(i);String key=row.getString(0)+":"+row.getString(1);
            double value=row.getDouble(4);String day=row.getString(2);
            BudgetUnlock.require(row.length()==5 && valid.contains(key) && seen.add(key+":"+day) && LocalDate.parse(day).toString().equals(day)
                    && row.get(3) instanceof Number && row.getDouble(3)==row.getInt(3) && row.getInt(3)>=0 && row.getInt(3)<1440
                    && row.get(4) instanceof Number && value>=0 && value<=172800);
        }
    }

    static void accept(PhoneStore store,JSONObject snapshot)throws JSONException{
        if(!snapshot.has(FIELD))return;
        String device=snapshot.getString("device");
        var db=store.getWritableDatabase();
        db.delete(TOTALS,"device=?",new String[]{device});
        JSONArray rows=snapshot.optJSONArray(TOTALS);
        if(rows!=null)for(int i=0;i<rows.length();i++){
            JSONArray row=rows.getJSONArray(i);
            db.execSQL("INSERT INTO unlock_progress VALUES (?,?,?,?,?,?)",new Object[]{device,row.getString(0),row.getString(1),row.getString(2),row.getInt(3),row.getDouble(4)});
        }
    }
}
