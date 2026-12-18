package hu.keepimproving.android;

import java.util.LinkedHashMap;
import java.util.Map;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Older desktop clients require opening options in scoped_rules_v2 to keep their original shape. */
final class SharedChoiceTime {
    static final String FIELD="choice_time",FOCUS="choice_focus";

    private static Map<String,Map<String,JSONObject>> options(JSONObject record) throws JSONException {
        Map<String,Map<String,JSONObject>> result=new LinkedHashMap<>();
        JSONObject value=record.optJSONObject("value");
        JSONObject plan=value==null?null:value.optJSONObject("plan");
        JSONArray steps=plan==null?null:plan.optJSONArray("steps");
        if(steps==null)return result;
        for(int i=0;i<steps.length();i++){
            JSONObject step=steps.getJSONObject(i),question=step.optJSONObject("session_choice");
            if(question==null)continue;
            Map<String,JSONObject> byId=new LinkedHashMap<>();
            JSONArray answers=question.getJSONArray("options");
            for(int j=0;j<answers.length();j++){
                JSONObject answer=answers.getJSONObject(j);
                byId.put(answer.getString("id"),answer);
            }
            result.put(step.getString("id"),byId);
        }
        return result;
    }

    static void export(JSONObject snapshot,JSONObject payload) throws JSONException {
        // PhoneShared.snapshot returns a newly materialized payload independent of the stored rules.
        JSONObject records=payload.getJSONObject("records"),timing=new JSONObject(),focus=new JSONObject();
        boolean hasQuestion=false;
        for(String id:PhoneShared.keys(records)){
            var steps=options(records.getJSONObject(id));
            hasQuestion|=!steps.isEmpty();
            JSONObject budget=new JSONObject(),allowed=new JSONObject();
            for(var step:steps.entrySet()){
                JSONArray exempt=new JSONArray(),permitted=new JSONArray();
                for(var answer:step.getValue().values()){
                    if(!answer.optBoolean("count_time",true))exempt.put(answer.getString("id"));
                    if(answer.optBoolean("allow_focus"))permitted.put(answer.getString("id"));
                    answer.remove("allow_focus");
                    answer.remove("count_time");
                }
                if(exempt.length()>0)budget.put(step.getKey(),exempt);
                if(permitted.length()>0)allowed.put(step.getKey(),permitted);
            }
            if(budget.length()>0)timing.put(id,budget);
            if(allowed.length()>0)focus.put(id,allowed);
        }
        if(hasQuestion)snapshot.put(FIELD,timing).put(FOCUS,focus);
        snapshot.put("scoped_rules_v2",payload).put("scoped_rules",PhoneShared.legacy(payload));
    }

    static JSONObject payload(JSONObject snapshot) throws JSONException {
        JSONObject shared=snapshot.optJSONObject(snapshot.has("scoped_rules_v2")?"scoped_rules_v2":"scoped_rules");
        if(!snapshot.has(FIELD)&&!snapshot.has(FOCUS))return shared;
        JSONObject result=PhoneRules.copy(snapshot.getJSONObject("scoped_rules_v2"));
        JSONObject records=result.getJSONObject("records");
        if(snapshot.has(FIELD))apply(records,snapshot.getJSONObject(FIELD),"count_time",false);
        if(snapshot.has(FOCUS))apply(records,snapshot.getJSONObject(FOCUS),"allow_focus",true);
        return result;
    }

    private static void apply(JSONObject records,JSONObject timing,String flag,boolean value) throws JSONException {
        for(String id:PhoneShared.keys(timing)){
            var steps=options(records.getJSONObject(id));
            JSONObject budget=timing.getJSONObject(id);
            for(String step:PhoneShared.keys(budget)){
                var answers=steps.get(step);
                JSONArray exempt=budget.getJSONArray(step);
                if(answers==null||exempt.length()>answers.size())throw new JSONException("Invalid opening choice step");
                for(int i=0;i<exempt.length();i++){
                    Object choice=exempt.get(i);
                    JSONObject answer=answers.get(choice);
                    if(answer==null)throw new JSONException("Unknown opening choice");
                    answer.put(flag,value);
                }
            }
        }
    }

    /** A legacy snapshot or a copy of the same revision can fill gaps but cannot reset known exemptions. */
    static boolean copyExemptions(JSONObject source,JSONObject target) throws JSONException {
        return copyFlag(source,target,"count_time",false);
    }

    static boolean copyFocus(JSONObject source,JSONObject target) throws JSONException {
        return copyFlag(source,target,"allow_focus",true);
    }

    private static boolean copyFlag(JSONObject source,JSONObject target,String flag,boolean value) throws JSONException {
        var targetSteps=options(target);
        if(targetSteps.isEmpty())return false;
        boolean changed=false;
        for(var step:options(source).entrySet()){
            var answers=targetSteps.get(step.getKey());
            if(answers==null)continue;
            for(var entry:step.getValue().entrySet()){
                JSONObject answer=answers.get(entry.getKey());
                if(answer!=null&&answer.optBoolean(flag,!value)!=value&&entry.getValue().optBoolean(flag,!value)==value){
                    answer.put(flag,value);
                    changed=true;
                }
            }
        }
        return changed;
    }
}
