package hu.keepimproving.android;

import java.nio.charset.StandardCharsets;
import java.util.UUID;
import java.util.Set;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import org.json.JSONArray;
import org.json.JSONObject;

final class ReminderTimes {
    static final String EXTRA="additional_minutes";
    static final String BATCH="time_batch_id";

    static List<Integer> values(JSONObject rule,String first) {
        PhoneRules.bounded(rule,first,0,1439);
        var minutes=new ArrayList<Integer>();
        minutes.add(rule.optInt(first));
        if(!rule.has(EXTRA))return minutes;
        var extra=rule.optJSONArray(EXTRA);
        if(extra==null||extra.length()>99)throw new IllegalArgumentException(EXTRA);
        var seen=new HashSet<>(minutes);
        for(int i=0;i<extra.length();i++){
            Object value=extra.opt(i);
            if(!(value instanceof Integer || value instanceof Long))throw new IllegalArgumentException(EXTRA);
            long minute=((Number)value).longValue();
            if(minute<0||minute>=1440||!seen.add((int)minute))throw new IllegalArgumentException(EXTRA);
            minutes.add((int)minute);
        }
        return minutes;
    }

    static List<JSONObject> separate(JSONObject draft,String field) {
        List<Integer> times=values(draft,field);
        JSONObject first=PhoneRules.copy(draft);
        first.remove(EXTRA);
        first.remove(BATCH);
        var result=new ArrayList<JSONObject>();
        result.add(first);
        if(!Set.of("time","clock").contains(first.optString("trigger")))return result;
        String batch=draft.optString(BATCH,first.optString("id"));
        for(int minute:times.subList(1,times.size())){
            JSONObject other=PhoneRules.copy(first);
            for(String fieldName:List.of("_shared","_sharedClock","_sharedWriter","_sharedSince"))other.remove(fieldName);
            String key=batch+":"+minute;
            String id=UUID.nameUUIDFromBytes(key.getBytes(StandardCharsets.UTF_8)).toString().replace("-","");
            PhoneRules.set(other,"id",id);
            PhoneRules.set(other,field,minute);
            result.add(other);
        }
        return result;
    }
}
