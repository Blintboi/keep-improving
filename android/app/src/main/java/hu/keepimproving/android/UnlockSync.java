package hu.keepimproving.android;

import java.time.*;
import java.util.*;
import org.json.*;

/** Keep the budget records compatible with clients that reject unknown keys. */
final class UnlockSync {
    static final String FIELD="budget_unlocks", TOTALS="unlock_progress";
    static final String REPEATS="unlock_repeats", CYCLES="unlock_cycles";
    static final String CONSUMPTION="unlock_consumption", MEMBERS="unlock_members";

    static void copyConsumption(JSONObject source,JSONObject dest)throws JSONException{
        JSONObject from=source.optJSONObject("value"),to=dest.optJSONObject("value");
        if(from==null||to==null||!from.has("unlock")||!to.has("unlock")||!UnlockCycle.repeat(from).equals(UnlockCycle.repeat(to)))return;
        if(from.getJSONObject("unlock").has("consumption"))
            to.getJSONObject("unlock").put("consumption",from.getJSONObject("unlock").getString("consumption"));
    }

    private static JSONArray memberRow(PhoneStore s,JSONObject b,String day,int minute,long stamp,long now)throws JSONException{
        var members=UnlockCycle.members(s,b,day,minute);
        JSONObject own=new JSONObject();
        List<Map.Entry<String,Long>> entries=new ArrayList<>(members.own().entrySet());
        entries.sort(Map.Entry.comparingByValue(Comparator.reverseOrder()));
        for(var e:entries)if(own.length()<1500)own.put(e.getKey(),e.getValue());
        Set<Long> cutoffs=new TreeSet<>(Comparator.reverseOrder());
        cutoffs.addAll(members.latest().values());cutoffs.remove(stamp);
        ZoneId zone=ZoneId.systemDefault();
        long from=PhoneRules.clock(day,minute,minute,zone),to=PhoneRules.nextDay(now,minute,zone);
        JSONArray buckets=new JSONArray();
        List<Long> earlier=new ArrayList<>();earlier.add(0L);
        for(long cutoff:cutoffs)if(earlier.size()<=1500)earlier.add(cutoff);
        for(long cutoff:earlier){
            JSONObject values=new JSONObject();
            for(var e:BudgetUnlock.local(s,b,from,to,cutoff).entrySet())if(e.getValue()>0)values.put(e.getKey(),e.getValue());
            if(values.length()>0)buckets.put(new JSONArray().put(cutoff).put(values));
        }
        return new JSONArray().put(b.getString("_shared")).put(day).put(minute).put(own).put(buckets);
    }

    private static boolean integer(Object v){return v instanceof Long||v instanceof Integer;}

    private static void validateMembers(JSONObject snapshot,Set<String> valid)throws JSONException{
        if(!snapshot.has(MEMBERS))return;
        JSONArray members=snapshot.getJSONArray(MEMBERS),cycles=snapshot.getJSONArray(CYCLES);
        BudgetUnlock.require(members.length()<=cycles.length());
        Map<String,JSONArray> allowed=new HashMap<>();
        for(int i=0;i<cycles.length();i++){
            JSONArray row=cycles.getJSONArray(i);allowed.put(row.getString(0),row);
        }
        for(int i=0;i<members.length();i++){
            JSONArray row=members.getJSONArray(i);
            String id=row.getString(0);JSONArray cycle=allowed.remove(id);
            BudgetUnlock.require(row.length()==5&&cycle!=null&&cycle.getString(1).equals(row.getString(1))&&integer(row.get(2))
                &&row.getLong(2)==cycle.getLong(2)&&snapshot.getJSONObject(REPEATS).getString(id).startsWith("choice:"));
            JSONObject spent=row.getJSONObject(3);JSONArray buckets=row.getJSONArray(4);
            BudgetUnlock.require(spent.length()<=1500&&buckets.length()<=1501);
            for(String hash:PhoneShared.keys(spent))BudgetUnlock.require(hash.matches("[0-9a-f]{64}")
                &&integer(spent.get(hash))&&spent.getLong(hash)>0&&spent.getLong(hash)<=cycle.getLong(3));
            Set<Long> seen=new HashSet<>();
            for(int j=0;j<buckets.length();j++){
                JSONArray item=buckets.getJSONArray(j);
                BudgetUnlock.require(item.length()==2&&integer(item.get(0))&&item.getLong(0)>=0&&item.getLong(0)<cycle.getLong(3)&&seen.add(item.getLong(0)));
                JSONObject values=item.getJSONObject(1);
                for(String cid:PhoneShared.keys(values))BudgetUnlock.require(valid.contains(id+":"+cid)
                    &&values.get(cid) instanceof Number&&values.getDouble(cid)>=0&&values.getDouble(cid)<=172800);
            }
        }
    }

    static void copyRepeat(JSONObject source,JSONObject dest)throws JSONException{
        JSONObject from=source.optJSONObject("value"),to=dest.optJSONObject("value");
        if(from!=null&&to!=null&&to.has("unlock")&&!UnlockCycle.repeat(from).isEmpty()){
            if(!UnlockCycle.repeat(from).equals(UnlockCycle.repeat(to)))to.getJSONObject("unlock").remove("consumption");
            to.getJSONObject("unlock").put("repeat",UnlockCycle.repeat(from));
        }
    }
    static void export(PhoneStore store,JSONObject snapshot,JSONObject payload)throws JSONException{
        JSONObject consumption=new JSONObject();
        JSONArray members=new JSONArray();
        JSONObject records=payload.getJSONObject("records"),rules=new JSONObject(),repeats=new JSONObject();
        for(String id:PhoneShared.keys(records)){
            JSONObject row=records.getJSONObject(id),v=row.optJSONObject("value");
            if(row.optString("kind").equals("budget")&&v!=null&&v.has("unlock")){
                JSONObject gate=PhoneRules.copy(v.getJSONObject("unlock"));v.remove("unlock");
                if(gate.has("repeat"))repeats.put(id,gate.remove("repeat"));
                if(gate.has("consumption"))consumption.put(id,gate.remove("consumption"));
                rules.put(id,gate);
            }
        }
        snapshot.put(FIELD,rules);snapshot.put(REPEATS,repeats);snapshot.put(CONSUMPTION,consumption);
        if(rules.length()==0)return;
        long now=System.currentTimeMillis();
        JSONArray budgets=store.rules("budget"),rows=new JSONArray(),cycles=new JSONArray();
        for(int i=0;i<budgets.length();i++){
            JSONObject rule=budgets.getJSONObject(i);
            String id=rule.optString("_shared");
            if(!rules.has(id)||!BudgetUnlock.shared(rule)||!PhoneShared.applies(store,rule.optJSONObject("devices")))continue;
            int minute=rule.optInt("renewal",(int)store.number("day_start",0));
            String day=PhoneRules.day(now,minute,ZoneId.systemDefault());
            long stamp=UnlockCycle.start(store,rule,now,new HashMap<>());
            if(stamp>0&&repeats.has(id))cycles.put(new JSONArray().put(id).put(day).put(minute).put(stamp));
            if(stamp>0&&repeats.optString(id).startsWith("choice:"))members.put(memberRow(store,rule,day,minute,stamp,now));
            for(var entry:BudgetUnlock.progress(store,rule,now,false).entrySet())if(entry.getValue()>0)
                rows.put(new JSONArray().put(id).put(entry.getKey()).put(day).put(minute).put(entry.getValue()));
        }
        if(members.length()>0)snapshot.put(MEMBERS,members);
        if(rows.length()>0)snapshot.put(TOTALS,rows);
        if(cycles.length()>0)snapshot.put(CYCLES,cycles);
    }

    static void restore(JSONObject payload,JSONObject snapshot)throws JSONException{
        if(!snapshot.has(FIELD))return;
        JSONObject rules=snapshot.getJSONObject(FIELD),records=payload.getJSONObject("records");
        JSONObject repeats=snapshot.has(REPEATS)?snapshot.getJSONObject(REPEATS):new JSONObject();
        for(String key:PhoneShared.keys(repeats))BudgetUnlock.require(rules.has(key));
        JSONObject consumption=snapshot.has(CONSUMPTION)?snapshot.getJSONObject(CONSUMPTION):new JSONObject();
        for(String key:PhoneShared.keys(consumption))BudgetUnlock.require(repeats.has(key));
        Set<String> valid=new HashSet<>();
        for(String id:PhoneShared.keys(rules)){
            JSONObject record=records.getJSONObject(id),value=record.getJSONObject("value");
            BudgetUnlock.require(record.getString("kind").equals("budget"));
            JSONObject gate=PhoneRules.copy(rules.getJSONObject(id));
            if(repeats.has(id))gate.put("repeat",repeats.getString(id));
            if(consumption.has(id))gate.put("consumption",consumption.getString(id));
            value.put("unlock",gate);BudgetUnlock.validate(value);
            JSONArray conditions=BudgetUnlock.items(value);
            for(int i=0;i<conditions.length();i++)valid.add(id+":"+conditions.getJSONObject(i).getString("id"));
        }
        if(snapshot.has(CYCLES)){
            JSONArray cycles=snapshot.getJSONArray(CYCLES);BudgetUnlock.require(cycles.length()<=2200);
            Set<String> ids=new HashSet<>();
            for(int i=0;i<cycles.length();i++){
                JSONArray row=cycles.getJSONArray(i);String id=row.getString(0),day=row.getString(1);
                BudgetUnlock.require(row.length()==4&&repeats.has(id)&&ids.add(id)&&LocalDate.parse(day).toString().equals(day)
                    &&row.get(2) instanceof Integer&&row.getInt(2)>=0&&row.getInt(2)<1440
                    &&(row.get(3) instanceof Integer||row.get(3) instanceof Long)&&row.getLong(3)>0&&row.getLong(3)<4102444800000L);
            }
        }
        validateMembers(snapshot,valid);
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
        db.delete("unlock_peer","device=?",new String[]{device});
        JSONArray cycles=snapshot.optJSONArray(CYCLES);
        if(cycles!=null)for(int i=0;i<cycles.length();i++){
            JSONArray row=cycles.getJSONArray(i);String id=row.getString(0);
            db.execSQL("INSERT INTO unlock_peer VALUES (?,?,?,?,?,?)",new Object[]{id,row.getString(1),row.getInt(2),snapshot.getJSONObject(REPEATS).getString(id),device,row.getLong(3)});
        }
        db.delete(TOTALS,"device=?",new String[]{device});
        JSONArray members=snapshot.optJSONArray(MEMBERS);
        for(int i=0;members!=null&&i<members.length();i++){
            JSONArray row=members.getJSONArray(i);
            String id=row.getString(0),day=row.getString(1),prefix=snapshot.getJSONObject(REPEATS).getString(id)+"#";
            int minute=row.getInt(2);
            JSONObject spent=row.getJSONObject(3);
            // '#' cannot occur in a step, answer or condition identifier.
            db.execSQL("INSERT INTO unlock_peer VALUES (?,?,?,?,?,?)",new Object[]{id,day,minute,prefix,device,0});
            for(String hash:PhoneShared.keys(spent))db.execSQL("INSERT INTO unlock_peer VALUES (?,?,?,?,?,?)",
                new Object[]{id,day,minute,prefix+hash,device,spent.getLong(hash)});
            JSONArray buckets=row.getJSONArray(4);
            for(int j=0;j<buckets.length();j++){
                JSONArray item=buckets.getJSONArray(j);JSONObject amounts=item.getJSONObject(1);
                for(String cid:PhoneShared.keys(amounts))db.execSQL("INSERT INTO unlock_progress VALUES (?,?,?,?,?,?)",
                    new Object[]{device,id,item.getLong(0)+"#"+cid,day,minute,amounts.getDouble(cid)});
            }
        }
        JSONArray rows=snapshot.optJSONArray(TOTALS);
        if(rows!=null)for(int i=0;i<rows.length();i++){
            JSONArray row=rows.getJSONArray(i);
            db.execSQL("INSERT INTO unlock_progress VALUES (?,?,?,?,?,?)",new Object[]{device,row.getString(0),row.getString(1),row.getString(2),row.getInt(3),row.getDouble(4)});
        }
    }
}
