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

    static Map<String,String> names(MainActivity a,JSONObject rule){
        Map<String,String> names=new HashMap<>();
        for(var app:a.apps)names.put(app.pkg(),app.name());
        BudgetUnlock.gameNames(a,rule,names);
        return names;
    }

    LinearLayout frequency;
    void refreshFrequency(){
        if(frequency==null||conditions.length()==0)return;
        frequency.removeAllViews();
        List<String> keys=new ArrayList<>(List.of("","break"));
        List<String> labels=new ArrayList<>(List.of(a.t("Once per budget day","Naponta egyszer"),
            a.t("After each break starts","Minden szünet kezdetétől újra")));
        JSONArray steps=editor.value.optJSONArray("steps");boolean breaks=false;
        for(int i=0;steps!=null&&i<steps.length();i++){
            JSONObject step=steps.optJSONObject(i),question=step.optJSONObject("session_choice");
            if(question==null){breaks|=step.optString("kind").equals("break");continue;}
            JSONArray options=question.optJSONArray("options");
            for(int j=0;j<options.length();j++){
                JSONObject option=options.optJSONObject(j);
                keys.add(UnlockCycle.answer(step,option.optString("id")));
                labels.add(a.t("Each time","Minden alkalommal")+" · "+option.optString("label"));
            }
        }
        String repeat=rule.optString("repeat");
        int selected=keys.indexOf(repeat);
        if(selected<0){
            keys.add(repeat);labels.add(a.t("Answer on another device","Válasz másik eszközön"));selected=keys.size()-1;
        }
        frequency.addView(a.text(a.t("Require completion","Mikor kell teljesíteni?"),14,MainActivity.TEXT));
        frequency.addView(a.spinner(labels.toArray(new String[0]),selected,n->{
            if(n==0)rule.remove("repeat");else PhoneRules.set(rule,"repeat",keys.get(n));
            if(!keys.get(n).startsWith("choice:"))rule.remove("consumption");
            editor.draft();refreshFrequency();
        }));
        if(repeat.startsWith("choice:")){
            frequency.addView(a.text(a.t("Use each unlock","Egy feloldás felhasználása"),14,MainActivity.TEXT));
            String[] labelsByUse={a.t("Follow the session allowance","Az alkalmak beállítása szerint"),
                a.t("Once per member","Tagonként egyszer"),a.t("Once for the whole budget","Egyszer a teljes keretben")};
            List<String> uses=List.of("","activity","shared");
            frequency.addView(a.spinner(labelsByUse,Math.max(0,uses.indexOf(rule.optString("consumption"))),n->{
                if(n==0)rule.remove("consumption");else PhoneRules.set(rule,"consumption",uses.get(n));
                editor.draft();
            }));
        }
        String hint=repeat.isEmpty()?a.t("Access stays open until renewal. Other limits still apply.","A feloldás a keret nullázásáig tart. A többi korlát érvényben marad.")
            :repeat.equals("break")?(breaks?a.t("Complete before first use and again from the start of each break. Wait for the break to end too.","Első használat előtt és minden szünet kezdetétől újra teljesíteni kell. A szünet végét is meg kell várni.")
                :a.t("Add a break under actions to repeat the conditions.","Az ismétléshez adj hozzá szünetet a műveleteknél."))
            :a.t("Only the selected answer uses an unlock.","Csak a kiválasztott válasz használja fel a feloldást.");
        if(repeat.isEmpty()&&keys.size()==2)hint=a.t("Add an opening question to require completion for just one answer.",
            "Ha csak egy válaszhoz kérsz teljesítést, adj hozzá nyitáskori kérdést.");
        frequency.addView(a.text(hint,13,MainActivity.MUTED));
    }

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

    void chooseMembers(JSONObject c){
        JSONArray original=c==null?new JSONArray():c.optJSONArray("members");
        new MemberPicker(editor,null,original,members->{
            if(c==null)append("time",members);
            else if(!original.toString().equals(members.toString())){
                PhoneRules.set(c,"id",PhoneRules.id());PhoneRules.set(c,"members",members);update();
            }
        }).show();
    }

    void copyGroup(){
        List<String> options=new ArrayList<>();List<JSONArray> groups=new ArrayList<>();
        if(a.state!=null)for(var view:a.state.budgets()){
            JSONObject b=view.rule();
            if(b.optString("id").equals(editor.value.optString("id")))continue;
            JSONArray members=BudgetMembers.current(a,b);
            if(members.length()>0&&members.length()<=200){options.add(b.optString("name"));groups.add(members);}
        }
        if(groups.isEmpty()){Toast.makeText(a,a.t("No other budgets","Nincs másik keret"),Toast.LENGTH_SHORT).show();return;}
        new AlertDialog.Builder(a).setTitle(a.t("Copy members","Tagok átvétele"))
                .setItems(options.toArray(new String[0]),(d,n)->{
                    JSONArray members=groups.get(n);
                    Runnable apply=()->append("time",members);
                    for(int i=0;i<members.length();i++){
                        JSONObject m=members.optJSONObject(i);
                        if(MemberPicker.pcMember(m.optString("kind")+":"+m.optString("value"))){
                            if(MemberPicker.offerScope(editor,apply))return;
                            break;
                        }
                    }
                    apply.run();
                }).setNegativeButton(android.R.string.cancel,null).show();
    }

    void choose(){
        String[] options={a.t("Completed Pomodoros","Befejezett Pomodoro-körök"),
            a.t("Time in apps, games or websites","Alkalmazásban, játékban vagy weboldalon töltött idő"),
            a.t("Copy members from another budget","Tagok átvétele másik keretből")};
        new AlertDialog.Builder(a).setTitle(a.t("Unlock conditions","Feloldás feltétellel"))
                .setItems(options,(dialog,n)->{if(n==0)append("rounds",new JSONArray());else if(n==1)chooseMembers(null);else copyGroup();})
                .setNegativeButton(android.R.string.cancel,null).show();
    }

    void render(){
        body.removeAllViews();
        if(conditions.length()>0){
            a.heading(body,a.t("Unlock conditions","Feloldás feltétellel"));
            if(conditions.length()>1)body.addView(a.spinner(new String[]{a.t("All conditions","Mindegyik feltétel"),a.t("Any condition","Bármelyik feltétel")},
                    rule.optString("mode").equals("any")?1:0,n->{PhoneRules.set(rule,"mode",n==1?"any":"all");editor.draft();}));
            Map<String,String> labels=names(a,editor.value);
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
                    row.addView(a.button(a.t("Members","Tagok"),()->chooseMembers(c)),size);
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
            frequency=a.column();body.addView(frequency);refreshFrequency();
        }
        if(conditions.length()<BudgetUnlock.MAX)body.addView(a.addButton(a.t("Add unlock condition","Feloldási feltétel hozzáadása"),this::choose));
    }
}
