package hu.keepimproving.android;

import android.app.AlertDialog;
import android.view.*;
import android.widget.*;
import java.util.*;
import java.util.function.Consumer;
import org.json.*;

/** One working selection across filters. Only Apply changes the parent draft. */
final class MemberPicker extends BaseAdapter {
    final MainActivity a;
    final PhoneEditor editor;
    final BudgetCatalog catalog;
    final Map<String,JSONObject> selected=new LinkedHashMap<>();
    final List<BudgetCatalog.Entry> visible=new ArrayList<>();
    final List<BudgetCatalog.Entry> sorted=new ArrayList<>();
    final ListView list;
    final TextView message;
    final EditText search;
    final AlertDialog dialog;
    final Consumer<JSONArray> save;
    final Set<String> initial=new HashSet<>();
    boolean loaded;
    int filter;

    static void attach(PhoneEditor editor){
        MainActivity a=editor.a;
        Button button=a.button("",()->{});button.setTag("budget-members");
        Consumer<JSONArray> label=members->button.setText(a.t("Select members","Tagok kiválasztása")+" ("+members.length()+")");
        label.accept(BudgetMembers.current(a,editor.value));
        button.setOnClickListener(v->new MemberPicker(editor,null,BudgetMembers.current(a,editor.value),members->{
            BudgetMembers.apply(editor.value,members);editor.draft();label.accept(members);
        }).show());
        editor.box.addView(button);
    }

    MemberPicker(PhoneEditor parent,JSONObject pc,JSONArray original,Consumer<JSONArray> save){
        editor=parent;a=parent.a;this.save=save;
        catalog=new BudgetCatalog(a,pc);
        if(original!=null)for(int i=0;i<original.length();i++){
            JSONObject m=original.optJSONObject(i);
            selected.put(m.optString("kind")+":"+m.optString("value"),m);
        }
        initial.addAll(selected.keySet());
        LinearLayout box=a.column();box.setPadding(a.dp(16),0,a.dp(16),a.dp(4));
        search=new EditText(a);search.setTag("member-search");search.setSingleLine(true);
        search.setHint(a.t("Name or website address","Név vagy webcím"));
        search.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        box.addView(search);
        box.addView(a.spinner(new String[]{a.t("All members","Minden tag"),a.t("Selected","Kijelöltek"),
                a.t("Websites","Weboldalak"),a.t("PC games","PC-s játékok"),a.t("PC apps","PC-s alkalmazások"),
                a.t("Phone apps","Telefonos alkalmazások")},0,i->{filter=i;refresh(true);}));
        message=a.text(a.t("Loading…","Betöltés…"),13,MainActivity.MUTED);box.addView(message);
        list=new ListView(a);list.setTag("member-list");list.setAdapter(this);
        list.setDividerHeight(a.dp(1));list.setDescendantFocusability(ViewGroup.FOCUS_BLOCK_DESCENDANTS);
        box.addView(list,new LinearLayout.LayoutParams(-1,a.dp(296)));
        dialog=new AlertDialog.Builder(a).setTitle(a.t("Select members","Tagok kiválasztása")).setView(box)
                .setNegativeButton(R.string.cancel,null).setPositiveButton(a.t("Apply","Alkalmazás"),null).create();
        search.addTextChangedListener(PhoneEditor.watcher(s->refresh(true)));
    }

    void show(){
        dialog.show();
        Button apply=dialog.getButton(AlertDialog.BUTTON_POSITIVE);apply.setEnabled(false);
        apply.setOnClickListener(v->commit());
        List<JSONObject> snapshots=List.copyOf(a.devices),pcs=RemoteScreens.pcs(a);
        List<AppCatalog.Item> phone=a.apps;
        List<JSONArray> groups=new ArrayList<>();
        if(a.state!=null)for(var view:a.state.budgets()){
            JSONObject r=view.rule();
            if(catalog.remote){
                JSONArray sites=r.optJSONArray("_braveSites"),entries=new JSONArray();
                if(sites!=null)for(int i=0;i<sites.length();i++)entries.put(BudgetMembers.member("site",sites.optString(i)));
                groups.add(entries);
            }else groups.add(BudgetMembers.read(r,null));
        }
        groups.add(new JSONArray(selected.values()));
        // Scan the snapshots once, off the UI thread. Scrolling only binds visible rows.
        java.util.concurrent.CompletableFuture.runAsync(()->{
            catalog.load(phone,snapshots,pcs,groups);
            sorted.addAll(catalog.items.values());
            sorted.sort(Comparator.comparingInt((BudgetCatalog.Entry row)->initial.contains(row.key())?0:row.kind().equals("category")?1:2)
                    .thenComparing(BudgetCatalog.Entry::search));
        }).whenComplete((unused,error)->a.runOnUiThread(()->{
            if(!dialog.isShowing()||a.isDestroyed())return;
            if(error!=null){message.setText(R.string.read_error);return;}
            loaded=true;refresh(true);
        }));
    }

    boolean matches(BudgetCatalog.Entry entry){
        if(filter==1)return selected.containsKey(entry.key());
        if(!entry.category().isEmpty()&&selected.containsKey("category:"+entry.category())
                &&!(entry.kind().equals("site")&&!catalog.remote))return false;
        return switch(filter){
            case 2 -> entry.kind().equals("site")||entry.key().equals("category:sites");
            case 3 -> entry.kind().equals("game")||entry.key().equals("category:games");
            case 4 -> entry.kind().equals("app")||entry.key().equals("category:apps");
            case 5 -> entry.kind().equals("android");
            default -> true;
        };
    }

    void refresh(boolean reset){
        if(!loaded)return;
        String raw=search.getText().toString().trim(),query=BudgetCatalog.fold(raw);
        String host=BudgetMembers.domain(raw);
        String[] terms=query.split("[^\\p{L}\\p{N}]+");
        boolean words=terms.length>0&&!terms[0].isEmpty();
        visible.clear();
        BudgetCatalog.Entry candidate=null;
        if(!host.isEmpty()&&(filter==0||filter==2)){
            String key="site:"+host;
            candidate=catalog.items.get(key);
            if(candidate==null&&!catalog.items.containsKey("site:www."+host)&&!catalog.items.containsKey("android:"+host)){
                String name=BudgetCatalog.SERVICES.get(host);
                candidate=new BudgetCatalog.Entry("site",host,name==null?host:name+"\n"+host,
                        BudgetCatalog.fold(name==null?host:name+" "+host),"sites");
            }
            if(candidate!=null&&matches(candidate))visible.add(candidate);
        }
        if(words&&query.length()>=3&&host.isEmpty()&&(filter==0||filter==2)){
            for(var service:BudgetCatalog.SERVICES.entrySet()){
                String key=service.getKey(),name=service.getValue();
                if(!catalog.items.containsKey("site:"+key)&&BudgetCatalog.matches(BudgetCatalog.fold(name+" "+key),terms)){
                    var extra=new BudgetCatalog.Entry("site",key,name+"\n"+key,BudgetCatalog.fold(name+" "+key),"sites");
                    if(matches(extra))visible.add(extra);
                }
            }
        }
        for(var item:sorted){
            if(item==candidate||!matches(item))continue;
            if(item.search().contains(query)||words&&BudgetCatalog.matches(item.search(),terms)||!host.isEmpty()&&item.kind().equals("site")&&item.value().equals("www."+host))visible.add(item);
        }
        notifyDataSetChanged();
        if(reset)list.setSelection(0);
        status();
    }

    void status(){
        int n=selected.size();
        String text=a.t("Selected: ","Kijelölve: ")+n;
        if(visible.isEmpty())text=filter==0||filter==2?a.t("No match. Enter a domain, e.g. example.com.","Nincs találat. Adj meg egy címet, pl. example.com."):a.t("No matches","Nincs találat");
        if(n>200)text=a.t("Choose up to 200 members","Legfeljebb 200 tagot választhatsz");
        message.setText(text);
        dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(n>0&&n<=200);
    }

    public int getCount(){return visible.size();}
    public BudgetCatalog.Entry getItem(int i){return visible.get(i);}
    public long getItemId(int i){return i;}
    public View getView(int i,View recycled,ViewGroup parent){
        BudgetCatalog.Entry item=getItem(i);
        CheckBox row=recycled instanceof CheckBox c?c:new CheckBox(a);
        row.setOnCheckedChangeListener(null);row.setChecked(selected.containsKey(item.key()));
        row.setMinHeight(a.dp(52));row.setTextColor(MainActivity.TEXT);row.setTextSize(15);
        String label=item.title();
        if(!item.kind().equals("category"))label+=" · "+catalog.labels.get(item.kind());
        if(item.kind().equals("site")&&!catalog.items.containsKey(item.key()))label=a.t("Add · ","Hozzáadás · ")+item.title();
        row.setTag(item.key());row.setText(label);
        row.setOnCheckedChangeListener((b,on)->{
            if(on){
                selected.put(item.key(),item.member());
                if(!catalog.items.containsKey(item.key())){catalog.items.put(item.key(),item);sorted.add(0,item);}
            }else selected.remove(item.key());
            if(item.kind().equals("category")||filter==1)refresh(false);else status();
        });
        return row;
    }

    void commit(){
        JSONArray result=new JSONArray(selected.values());
        if(result.length()==0||result.length()>200)return;
        Runnable accept=()->{save.accept(result);dialog.dismiss();};
        if(!catalog.remote&&selected.keySet().stream().anyMatch(k->!initial.contains(k)&&pcMember(k))){
            if(offerScope(editor,accept))return;
        }
        accept.run();
    }

    static boolean pcMember(String key){
        return key.startsWith("game:")||key.startsWith("app:")||key.equals("category:sites");
    }

    static boolean offerScope(PhoneEditor editor,Runnable accept){
        MainActivity a=editor.a;JSONObject scope=editor.value.optJSONObject("devices");
        String connection;
        try(PhoneStore s=new PhoneStore(a)){
            if(scope!=null&&(!scope.optString("mode").equals("device")||!scope.optString("device").equals(s.device())))return false;
            connection=PhoneShared.connection(s);
        }
        if(connection.isEmpty())return false;
        new AlertDialog.Builder(a).setTitle(a.t("Include the PC?","A PC is számítson?"))
                .setMessage(a.t("This budget currently applies only to this phone. PC activity counts on linked devices included in the budget.",
                        "A keret most csak erre a telefonra vonatkozik. A PC-s használathoz a számítógépet is be kell vonni."))
                .setPositiveButton(a.t("All linked devices","Minden kapcsolt eszköz"),(d,w)->{
                    JSONObject all=new JSONObject();PhoneRules.set(all,"mode","all");
                    PhoneRules.set(all,"accounting","shared");PhoneRules.set(all,"connection",connection);
                    editor.set("devices",all);editor.refreshScope.run();accept.run();
                }).setNegativeButton(a.t("Keep phone only","Csak a telefon"),(d,w)->accept.run()).show();
        return true;
    }
}
