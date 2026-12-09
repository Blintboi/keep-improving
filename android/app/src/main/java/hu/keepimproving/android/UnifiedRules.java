package hu.keepimproving.android;

import android.app.AlertDialog;
import android.widget.*;
import org.json.*;
import java.util.*;

/** One list per feature. Shared identities collapse copies, never similarly named rules. */
final class UnifiedRules {
    record Row(String key,JSONObject value,JSONObject pc,PhoneRuntime.BudgetView budget) {}

    static List<Row> rows(MainActivity a,String kind,List<JSONObject> pcs) {
        Map<String,Row> rows=new LinkedHashMap<>();
        try(PhoneStore store=new PhoneStore(a)) {
            String nativeKind=kind.equals("budget")?"budget":"reminder";
            Map<String,String> sharedIds=new HashMap<>();JSONObject aliases=PhoneShared.aliases(store),records=PhoneShared.records(store);
            for(String id:PhoneShared.keys(aliases)) {
                JSONObject alias=aliases.optJSONObject(id);
                if(nativeKind.equals(alias.optString("kind")))sharedIds.put(alias.optString("native"),id);
            }
            if(a.state!=null) {
                if(kind.equals("budget"))for(var item:a.state.budgets())addLocal(rows,sharedIds,item.rule(),item);
                else for(int i=0;i<a.state.reminders().length();i++)addLocal(rows,sharedIds,a.state.reminders().optJSONObject(i),null);
            }
            for(JSONObject pc:pcs) {
                JSONArray values=pc.optJSONArray(kind.equals("budget")?"budgets":"notifications");JSONObject ids=pc.optJSONObject("shared_ids");
                if(values==null)continue;
                for(int i=0;i<values.length();i++) {
                    JSONObject value=values.optJSONObject(i);if(value==null)continue;
                    String id=value.optString("id"),shared=ids==null?"":ids.optString(kind+":"+id);
                    JSONObject record=records.optJSONObject(shared);
                    if(record!=null&&record.isNull("value"))continue; // A stale PC copy must not resurrect a deleted rule.
                    String key=shared.isEmpty()?"pc:"+pc.optString("device")+":"+id:"shared:"+shared;
                    rows.putIfAbsent(key,new Row(key,value,pc,null));
                }
            }
        }
        List<Row> result=new ArrayList<>(rows.values());result.sort(Comparator.comparing(row->title(a,kind,row).toLowerCase(Locale.ROOT)));return result;
    }
    private static void addLocal(Map<String,Row> rows,Map<String,String> ids,JSONObject value,PhoneRuntime.BudgetView budget) {
        if(value==null)return;String id=value.optString("id"),shared=value.optString("_shared",ids.getOrDefault(id,""));
        String key=shared.isEmpty()?"phone:"+id:"shared:"+shared;rows.putIfAbsent(key,new Row(key,value,null,budget));
    }
    static String title(MainActivity a,String kind,Row row) {
        if(row.pc()!=null)return RemoteScreens.name(a,row.value(),kind);
        String name=row.value().optString(kind.equals("budget")?"name":"title");return name.isBlank()?RemoteLabels.label(a,row.value().optString("trigger")):name;
    }
    static final class Labels {
        final String local;final JSONObject groups;final Map<String,String> names;final Set<String> computers=new HashSet<>();
        Labels(MainActivity a,List<JSONObject> pcs){try(PhoneStore s=new PhoneStore(a)){local=s.device();groups=PhoneShared.groups(s);}names=PhoneScopeEditor.devices(a);for(JSONObject pc:pcs){String id=pc.optString("device");names.put(id,pc.optString("name"));computers.add(id);}}
        void badge(MainActivity a,LinearLayout box,JSONObject value,String owner) {
        JSONObject scope=value.optJSONObject("devices");String text,glyph;
        if(scope!=null&&!scope.optString("mode").equals("device")) {
            JSONObject group=groups.optJSONObject(scope.optString("group"));
            text=scope.optString("mode").equals("group")?a.t("Group · ","Csoport · ")+(group==null?a.t("Unavailable group","Nem elérhető csoport"):group.optString("name")):a.t("All linked devices","Minden kapcsolt eszköz");glyph="computer";
        } else {
            String device=scope==null?owner:scope.optString("device");boolean phone=device.equals(local);
            text=names.getOrDefault(device,a.t("Unavailable device","Nem elérhető eszköz"));glyph=phone?"phone":"computer";
        }
        if(scope!=null&&"shared".equals(scope.optString("accounting")))text+=" · "+a.t("Shared allowance","Közös keret");
        TextView label=a.text(text,14,MainActivity.ACCENT);a.icon(label,glyph,MainActivity.ACCENT);box.addView(label);
        }
    }
    static boolean matches(PhoneStore store,Row row,String selected) {
        if(selected.isEmpty())return true;JSONObject scope=row.value().optJSONObject("devices");
        return scope==null?selected.equals(row.pc()==null?store.device():row.pc().optString("device")):PhoneShared.applies(store,scope,selected);
    }
    static void remoteSwitch(MainActivity a,LinearLayout box,Row row,Boolean pending){
        Switch control=PhoneScreens.titleSwitch(a,box,title(a,"budget",row),pending==null?row.value().optBoolean("enabled"):pending);
        control.setEnabled(pending==null);
        TextView status=a.text(a.t("Waiting to send to the PC.","Elküldésre vár a PC-nek."),14,MainActivity.MUTED);
        status.setVisibility(pending==null?android.view.View.GONE:android.view.View.VISIBLE);
        status.setAccessibilityLiveRegion(android.view.View.ACCESSIBILITY_LIVE_REGION_POLITE);box.addView(status);
        control.setOnCheckedChangeListener((button,on)->{
            control.setEnabled(false);status.setText(a.t("Saving…","Mentés…"));status.setVisibility(android.view.View.VISIBLE);
            JSONObject value=PhoneRules.copy(row.value());PhoneRules.set(value,"enabled",on);
            CollectionJob.WORK.execute(()->{
                try(PhoneStore store=new PhoneStore(a)){
                    PhoneCompanion.queue(store,row.pc(),"budget",value.getString("id"),value);
                    a.runOnUiThread(()->{a.render();a.syncChanged();});
                }catch(Exception error){a.runOnUiThread(()->{a.render();Toast.makeText(a,a.t("Could not save changes. Please try again.","Nem sikerült menteni. Próbáld újra."),Toast.LENGTH_LONG).show();});}
            });
        });
    }
    static void show(MainActivity a,String kind) {
        boolean budget=kind.equals("budget");List<JSONObject> pcs=RemoteScreens.pcs(a);List<Row> all=rows(a,kind,pcs);
        if(budget){
            if(!a.focusedBudget.isEmpty())all.sort(Comparator.comparing(row->!a.focusedBudget.equals(row.value().optString("id"))||row.pc()!=null));
            var search=a.button(a.budgetQuery.isEmpty()?a.t("Find a budget","Keret keresése")
                    :a.t("Search: ","Keresés: ")+a.budgetQuery,()->searchBudget(a));
            search.setTag("budget-search");a.content.addView(search);
        }
        a.content.addView(a.addButton(budget?a.t("New budget","Új keret"):a.t("New notification","Új értesítés"),()->create(a,kind,pcs)));
        Labels labels=new Labels(a,pcs);Map<String,String> devices=labels.names;String selected=budget?a.budgetDevice:a.reminderDevice;
        if(!devices.containsKey(selected))selected="";
        String[] ids=new String[devices.size()+1],names=new String[devices.size()+1];ids[0]="";names[0]=a.t("All devices","Minden eszköz");int index=0,n=1;
        for(var device:devices.entrySet()){ids[n]=device.getKey();names[n]=device.getValue();if(selected.equals(ids[n]))index=n;n++;}
        if(devices.size()>1){LinearLayout filter=a.card();a.heading(filter,a.t("Devices","Eszközök"));filter.addView(a.spinner(names,index,i->{if(budget){a.budgetDevice=ids[i];a.budgetLimit=40;}else{a.reminderDevice=ids[i];a.reminderLimit=40;}a.render();}));}
        int limit=budget?a.budgetLimit:a.reminderLimit,count=0;try(PhoneStore s=new PhoneStore(a)) {
            Map<String,Boolean> pending=new HashMap<>();
            if(budget&&!pcs.isEmpty()){
                JSONArray commands=PhoneCompanion.commands(s);
                for(int i=0;i<commands.length();i++){
                    JSONObject command=commands.optJSONObject(i),value=command.optJSONObject("value");
                    if(command.optString("kind").equals("budget")&&value!=null)
                        pending.put(command.optString("target")+":"+command.optString("key"),value.optBoolean("enabled"));
                }
            }
            for(Row row:all) {
                if(!matches(s,row,selected))continue;
                if(budget&&!a.budgetQuery.isEmpty()&&!containsTitle(title(a,kind,row),a.budgetQuery))continue;
                if(count++>=limit)continue;
                if(row.pc()==null) {
                    if(budget)PhoneScreens.budgetCard(a,row.budget(),labels);else PhoneScreens.reminderCard(a,row.value(),labels);
                } else {
                    LinearLayout box=a.card();box.setTag("rule:"+row.key());
                    if(budget)remoteSwitch(a,box,row,pending.get(row.pc().optString("device")+":"+row.value().optString("id")));
                    else a.heading(box,title(a,kind,row));
                    labels.badge(a,box,row.value(),row.pc().optString("device"));
                    if(!budget)box.addView(a.text(row.value().optBoolean("enabled")?a.t("Enabled","Bekapcsolva"):a.t("Disabled","Kikapcsolva"),14,MainActivity.MUTED));
                    if(budget)box.addView(a.text(row.value().optBoolean("usage_limit",true)?a.t("Daily allowance: ","Napi keret: ")+a.duration(row.value().optDouble("seconds")):a.t("No daily cap","Napi korlát nélkül"),22,MainActivity.TEXT));
                    else {box.addView(a.text(row.value().optString("text"),15,MainActivity.MUTED));box.addView(a.text(RemoteLabels.label(a,row.value().optString("trigger")),14,MainActivity.MUTED));}
                    box.addView(a.button(budget?a.t("Edit budget","Keret szerkesztése"):a.t("Edit notification","Értesítés szerkesztése"),()->{if(budget)RemoteScreens.budget(a,row.pc(),row.value());else RemoteScreens.notification(a,row.pc(),row.value());}));
                }
            }
        }
        if(count==0&&budget&&!a.budgetQuery.isEmpty()){
            LinearLayout empty=a.card();PhoneScreens.note(a,empty,"No budgets match this search.","Nincs ilyen nevű keret.");
            empty.addView(a.button(a.t("Clear search","Keresés törlése"),()->{a.budgetQuery="";a.render();}));
        } else if(count==0){LinearLayout empty=a.card();PhoneScreens.note(a,empty,all.isEmpty()?"No rules yet.":"No rules for this device.",all.isEmpty()?"Még nincs szabály.":"Ehhez az eszközhöz nincs szabály.");}
        if(count>limit)a.content.addView(a.button(R.string.show_more,()->{if(budget)a.budgetLimit+=40;else a.reminderLimit+=40;a.render();}));
        if(!pcs.isEmpty()){LinearLayout info=a.card();PhoneScreens.note(a,info,"PC changes take effect after sync.","A PC-s módosítások szinkronizálás után lépnek életbe.");}
        PhoneScreens.readiness(a);
    }
    static boolean containsTitle(String title,String query) {
        return searchKey(title).contains(searchKey(query));
    }

    private static String searchKey(String value) {
        return java.text.Normalizer.normalize(value,java.text.Normalizer.Form.NFD)
                .replaceAll("\\p{M}","").toLowerCase(Locale.ROOT);
    }

    private static void searchBudget(MainActivity a) {
        EditText input=new EditText(a);input.setSingleLine(true);input.setText(a.budgetQuery);input.setSelectAllOnFocus(true);
        input.setHint(a.t("Budget name","Keret neve"));
        input.setFilters(new android.text.InputFilter[]{new android.text.InputFilter.LengthFilter(80)});
        LinearLayout body=a.column();body.setPadding(a.dp(20),0,a.dp(20),0);body.addView(input);
        Runnable apply=()->{a.budgetQuery=input.getText().toString().trim();a.focusedBudget="";a.budgetLimit=40;a.render();};
        var dialog=new AlertDialog.Builder(a).setTitle(a.t("Find a budget","Keret keresése")).setView(body)
            .setNegativeButton(R.string.cancel,null).setNeutralButton(a.t("Clear","Törlés"),(d,w)->{
                a.budgetQuery="";a.render();
            }).setPositiveButton(a.t("Search","Keresés"),(d,w)->apply.run()).create();
        input.setImeOptions(android.view.inputmethod.EditorInfo.IME_ACTION_SEARCH);
        input.setOnEditorActionListener((view,action,event)->{
            if(action!=android.view.inputmethod.EditorInfo.IME_ACTION_SEARCH)return false;
            dialog.dismiss();apply.run();return true;
        });
        dialog.setOnShowListener(d->{
            input.requestFocus();dialog.getWindow().setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE);
        });
        dialog.show();
    }

    static void create(MainActivity a,String kind,List<JSONObject> pcs) {
        if(pcs.isEmpty()){createOn(a,kind,null);return;}
        List<String> names=new ArrayList<>();try(PhoneStore s=new PhoneStore(a)){names.add(s.name());}for(JSONObject pc:pcs)names.add(pc.optString("name"));
        new AlertDialog.Builder(a).setTitle(a.t("Which device?","Melyik eszközön?"))
            .setItems(names.toArray(new String[0]),(d,i)->createOn(a,kind,i==0?null:pcs.get(i-1))).setNegativeButton(R.string.cancel,null).show();
    }
    static void createOn(MainActivity a,String kind,JSONObject pc) {
        if(pc==null){if(kind.equals("budget"))PhoneEditor.budget(a,PhoneEditor.newBudget());else PhoneEditor.reminder(a,PhoneRules.reminder());}
        else RemoteScreens.createRule(a,pc,kind);
    }
}
