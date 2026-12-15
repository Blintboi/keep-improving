package hu.keepimproving.android;

import android.app.AlertDialog;
import android.text.InputType;
import android.widget.*;
import java.util.*;
import org.json.*;

/** Edit the parent budget's draft. Adding or removing a prerequisite never saves the budget. */
final class UnlockEditor {
    final PhoneEditor editor;
    final MainActivity a;
    final LinearLayout body;
    final JSONObject rule;
    final JSONArray conditions;

    static Map<String,String> names(MainActivity a){
        Map<String,String> names=new HashMap<>();
        for(var app:a.apps)names.put(app.pkg(),app.name());
        return names;
    }

    static void add(PhoneEditor parent){new UnlockEditor(parent).render();}

    UnlockEditor(PhoneEditor parent){
        editor=parent;a=editor.a;
        body=a.column();editor.box.addView(body);
        rule=editor.value.optJSONObject("unlock")!=null?editor.value.optJSONObject("unlock"):PhoneRules.object("{\"mode\":\"all\",\"conditions\":[]}");
        conditions=rule.optJSONArray("conditions");
    }

    void update(){
        if(conditions.length()==0)editor.value.remove("unlock");
        else PhoneRules.set(editor.value,"unlock",rule);
        editor.draft();render();
    }

    void append(String kind,JSONArray members){
        if(conditions.length()>=BudgetUnlock.MAX||kind.equals("time")&&members.length()==0)return;
        JSONObject c=new JSONObject();PhoneRules.set(c,"id",PhoneRules.id());
        PhoneRules.set(c,"kind",kind);PhoneRules.set(c,"amount",kind.equals("time")?25:1);
        PhoneRules.set(c,"members",members);conditions.put(c);update();
    }

    static JSONObject member(String kind,String value){
        JSONObject m=new JSONObject();PhoneRules.set(m,"kind",kind);PhoneRules.set(m,"value",value);return m;
    }

    void chooseApps(JSONObject c){
        JSONArray selected=new JSONArray(),members=new JSONArray();
        if(c!=null){
            JSONArray old=c.optJSONArray("members");
            for(int i=0;i<old.length();i++){
                JSONObject m=old.optJSONObject(i);
                if(m.optString("kind").equals("android"))selected.put(m.optString("value"));else members.put(m);
            }
        }
        PhoneEditor.chooseApps(a,selected,apps->{
            for(int i=0;i<apps.length();i++)members.put(member("android",apps.optString(i)));
            if(members.length()==0||members.length()>200){
                Toast.makeText(a,a.t("Choose 1 to 200 activities","Válassz 1–200 tevékenységet"),Toast.LENGTH_SHORT).show();return;
            }
            if(c==null)append("time",members);
            else{PhoneRules.set(c,"id",PhoneRules.id());PhoneRules.set(c,"members",members);update();}
        },false);
    }

    void copyGroup(){
        List<String> options=new ArrayList<>();List<JSONArray> groups=new ArrayList<>();
        if(a.state!=null)for(var view:a.state.budgets()){
            JSONObject b=view.rule();
            if(b.optString("id").equals(editor.value.optString("id")))continue;
            JSONArray members=new JSONArray();String category=b.optString("category");
            for(String kind:List.of("games","apps"))if(category.equals("all")||category.equals(kind))members.put(member("category",kind));
            for(String field:List.of("apps","_braveSites")){
                JSONArray array=b.optJSONArray(field);
                if(array!=null)for(int i=0;i<array.length();i++)members.put(member(field.equals("apps")?"android":"site",array.optString(i)));
            }
            if(members.length()>0&&members.length()<=200){options.add(b.optString("name"));groups.add(members);}
        }
        if(groups.isEmpty()){Toast.makeText(a,a.t("No other phone budgets","Nincs másik telefonos keret"),Toast.LENGTH_SHORT).show();return;}
        new AlertDialog.Builder(a).setTitle(a.t("Copy phone members","Telefonos tagok átvétele"))
                .setItems(options.toArray(new String[0]),(d,n)->append("time",groups.get(n))).setNegativeButton(android.R.string.cancel,null).show();
    }

    void choose(){
        String[] options={a.t("Completed Pomodoros","Befejezett Pomodoro-körök"),
            a.t("Time in one or more apps","Egy vagy több alkalmazásban töltött idő"),
            a.t("Copy phone members from another budget","Telefonos tagok átvétele másik keretből")};
        new AlertDialog.Builder(a).setTitle(a.t("Unlock conditions","Feloldás feltétellel"))
                .setItems(options,(dialog,n)->{if(n==0)append("rounds",new JSONArray());else if(n==1)chooseApps(null);else copyGroup();})
                .setNegativeButton(android.R.string.cancel,null).show();
    }

    void render(){
        body.removeAllViews();
        if(conditions.length()>0){
            a.heading(body,a.t("Unlock conditions","Feloldás feltétellel"));
            if(conditions.length()>1)body.addView(a.spinner(new String[]{a.t("All conditions","Mindegyik feltétel"),a.t("Any condition","Bármelyik feltétel")},
                    rule.optString("mode").equals("any")?1:0,n->{PhoneRules.set(rule,"mode",n==1?"any":"all");editor.draft();}));
            Map<String,String> labels=names(a);
            for(int i=0;i<conditions.length();i++){
                int index=i;JSONObject c=conditions.optJSONObject(i);boolean time=c.optString("kind").equals("time");
                String title=time?BudgetUnlock.label(c,PhoneLocale.language(a).equals("hu"),labels)+a.t(" · minutes"," · perc"):a.t("Completed Pomodoros","Befejezett Pomodoro-körök");
                body.addView(a.text(title,14,MainActivity.TEXT));
                LinearLayout row=new LinearLayout(a);row.setGravity(android.view.Gravity.CENTER_VERTICAL);body.addView(row);
                EditText amount=new EditText(a);amount.setSingleLine(true);amount.setInputType(InputType.TYPE_CLASS_NUMBER);
                amount.setContentDescription(title);amount.setText(Integer.toString(c.optInt("amount")));
                amount.addTextChangedListener(PhoneEditor.watcher(text->{
                    int value;try{value=Integer.parseInt(text);}catch(NumberFormatException e){value=0;}
                    PhoneRules.set(c,"amount",value);editor.draft();
                    amount.setError(value<1||value>(time?1440:100)?(time?"1–1440":"1–100"):null);
                }));
                row.addView(amount,new LinearLayout.LayoutParams(0,-2,1));
                if(time){
                    LinearLayout.LayoutParams size=new LinearLayout.LayoutParams(-2,-2);size.setMarginStart(a.dp(8));
                    row.addView(a.button(a.t("Apps","Appok"),()->chooseApps(c)),size);
                }
                ImageButton remove=new ImageButton(a);
                remove.setImageDrawable(new PhoneIcons("trash",MainActivity.MUTED));
                String label=a.t("Remove condition","Feltétel eltávolítása")+" · "+title;
                remove.setContentDescription(label);remove.setTooltipText(label);
                remove.setPadding(a.dp(12),a.dp(12),a.dp(12),a.dp(12));
                remove.setBackground(a.background(MainActivity.CARD));
                remove.setOnClickListener(v->ScrollPosition.change(v,()->{conditions.remove(index);update();}));
                LinearLayout.LayoutParams size=new LinearLayout.LayoutParams(a.dp(48),a.dp(48));size.setMarginStart(a.dp(8));
                row.addView(remove,size);
            }
            body.addView(a.text(a.t("Access stays open until renewal. Other limits still apply.","A feloldás a keret nullázásáig tart. A többi korlát érvényben marad."),13,MainActivity.MUTED));
        }
        if(conditions.length()<BudgetUnlock.MAX)body.addView(a.addButton(a.t("Add unlock condition","Feloldási feltétel hozzáadása"),this::choose));
    }
}
