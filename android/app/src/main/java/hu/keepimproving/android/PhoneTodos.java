package hu.keepimproving.android;

import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import org.json.*;
import java.time.LocalDate;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import java.util.regex.*;

/** Same field-register protocol as gametime.todos; receipts never depend on midnight work. */
final class PhoneTodos {
    static final int MAX=50000;
    static final Pattern TASK=Pattern.compile("t/([0-9a-f]{32})/(title|parent|order|done|deleted|daily)"), RECEIPT=Pattern.compile("([hp])/(\\d{4}-\\d{2}-\\d{2})/([0-9a-f]{32})");
    final PhoneStore store;final String scope,writer;
    PhoneTodos(PhoneStore s,String code){store=s;writer=s.device();scope=scope(code);SQLiteDatabase db=s.getWritableDatabase();db.beginTransaction();try{
        if(!scope.equals("local")){db.execSQL("INSERT OR IGNORE INTO todo_registers SELECT ?,key,clock,writer,value FROM todo_registers WHERE scope='local'",new Object[]{scope});db.delete("todo_registers","scope='local'",null);}db.setTransactionSuccessful();}finally{db.endTransaction();}}
    static void schema(SQLiteDatabase db){db.execSQL("CREATE TABLE IF NOT EXISTS todo_registers(scope TEXT NOT NULL,key TEXT NOT NULL,clock INTEGER NOT NULL,writer TEXT NOT NULL,value TEXT NOT NULL,PRIMARY KEY(scope,key))");}
    static String scope(String code){if(code.isEmpty())return "local";try{byte[] hash=MessageDigest.getInstance("SHA-256").digest(("GameTimeMonitor/local-group/v1\0"+code).getBytes(StandardCharsets.UTF_8));StringBuilder b=new StringBuilder("local-v1:");for(byte v:hash)b.append(String.format(Locale.ROOT,"%02x",v&255));return b.toString();}catch(Exception e){throw new IllegalStateException(e);}}
    static Set<String> keys(JSONObject value){Set<String> result=new TreeSet<>();value.keys().forEachRemaining(result::add);return result;}
    static JSONObject object(String text){return PhoneRules.object(text);}
    static void set(JSONObject o,String key,Object value){PhoneRules.set(o,key,value);}
    static void validate(JSONObject records){try{
        if(records.length()>MAX)throw new IllegalArgumentException();
        for(String key:keys(records)){
            Matcher t=TASK.matcher(key),h=RECEIPT.matcher(key);boolean task=t.matches();if(!task&&!h.matches())throw new IllegalArgumentException();
            JSONObject r=records.getJSONObject(key);Object clock=r.get("clock");if(r.length()!=3||!(clock instanceof Integer||clock instanceof Long)||r.getLong("clock")<=0||r.getLong("clock")>=9007199254740992L||!r.getString("writer").matches("[0-9a-f]{32}"))throw new IllegalArgumentException();
            Object v=r.get("value");String field=task?t.group(2):"";boolean valid;
            switch(field){
                case "title":valid=title(v);break;
                case "parent":valid=v instanceof String&&(((String)v).isEmpty()||((String)v).matches("[0-9a-f]{32}"));break;
                case "order":valid=(v instanceof Integer||v instanceof Long)&&((Number)v).longValue()>=0&&((Number)v).longValue()<=1000000;break;
                case "daily":case "done":case "deleted":valid=v instanceof Boolean;break;
                default:SyncProtocol.date(h.group(2));JSONObject value=(JSONObject)v;valid=value.length()==3&&title(value.get("title"))&&titleText(value.get("parent"))&&value.get("done") instanceof Boolean;
            }
            if(!valid)throw new IllegalArgumentException();
        }
    }catch(Exception e){throw new IllegalArgumentException("Invalid tasks",e);}}
    static boolean titleText(Object value){return value instanceof String s&&s.codePointCount(0,s.length())<=240&&!s.contains("\0");}
    static boolean title(Object value){return titleText(value)&&!((String)value).trim().isEmpty();}
    JSONObject records(){JSONObject result=new JSONObject();try(Cursor c=store.getReadableDatabase().rawQuery("SELECT key,clock,writer,value FROM todo_registers WHERE scope=?",new String[]{scope})){while(c.moveToNext()){JSONObject r=new JSONObject();set(r,"clock",c.getLong(1));set(r,"writer",c.getString(2));set(r,"value",object("{\"v\":"+c.getString(3)+"}").opt("v"));set(result,c.getString(0),r);}}return result;}
    void addToSnapshot(JSONObject snapshot){
        JSONObject base=records(),daily=new JSONObject();
        for(String key:keys(base))if(key.endsWith("/daily"))set(daily,key,base.remove(key));
        set(snapshot,"todos",base);
        if(daily.length()>0)set(snapshot,"todo_recurrence",daily);
    }
    static JSONObject snapshotRecords(JSONObject snapshot) throws JSONException {
        JSONObject all=new JSONObject(),base=snapshot.getJSONObject("todos");
        for(String key:keys(base)){
            if(key.endsWith("/daily"))throw new IllegalArgumentException("Invalid tasks");
            set(all,key,base.get(key));
        }
        if(snapshot.has("todo_recurrence")){
            JSONObject daily=snapshot.getJSONObject("todo_recurrence");
            for(String key:keys(daily)){
                if(!key.endsWith("/daily"))throw new IllegalArgumentException("Invalid tasks");
                set(all,key,daily.get(key));
            }
        }
        return all;
    }
    void write(Map<String,Object> changes){SQLiteDatabase db=store.getWritableDatabase();db.beginTransaction();try{
        JSONObject old=records();long clock=0;for(String key:keys(old))clock=Math.max(clock,old.optJSONObject(key).optLong("clock"));clock++;
        JSONObject next=new JSONObject();Set<String> keys=new HashSet<>(keys(old));keys.addAll(changes.keySet());if(keys.size()>MAX)throw new IllegalArgumentException("Task history is full");
        for(var e:changes.entrySet()){JSONObject r=new JSONObject();set(r,"clock",clock);set(r,"writer",writer);set(r,"value",e.getValue());set(next,e.getKey(),r);}validate(next);
        insert(next);changed();PhoneSync.dirty(store);db.setTransactionSuccessful();
    }finally{db.endTransaction();}}
    void changed(){store.put("todo_revision",Long.toString(store.number("todo_revision",0)+1));}
    void insert(JSONObject records){for(String key:keys(records)){JSONObject r=records.optJSONObject(key);Object value=r.opt("value");String raw=value instanceof String?JSONObject.quote((String)value):String.valueOf(value);store.getWritableDatabase().execSQL("INSERT OR REPLACE INTO todo_registers VALUES(?,?,?,?,?)",new Object[]{scope,key,r.optLong("clock"),r.optString("writer"),raw});}}
    boolean merge(JSONObject incoming){validate(incoming);JSONObject old=records(),next=new JSONObject();Set<String> keys=new HashSet<>(keys(old));keys.addAll(keys(incoming));if(keys.size()>MAX)throw new IllegalArgumentException("Task history is full");for(String key:keys(incoming)){JSONObject r=incoming.optJSONObject(key),prior=old.optJSONObject(key);if(prior==null||r.optLong("clock")>prior.optLong("clock")||r.optLong("clock")==prior.optLong("clock")&&r.optString("writer").compareTo(prior.optString("writer"))>0)set(next,key,r);}insert(next);if(next.length()>0)changed();return next.length()>0;}
    Map<String,JSONObject> items(){return items(today());}
    Map<String,JSONObject> items(String day){Map<String,JSONObject> all=new LinkedHashMap<>();JSONObject records=records();for(String key:keys(records)){Matcher m=TASK.matcher(key);if(m.matches()){JSONObject item=all.computeIfAbsent(m.group(1),id->{JSONObject o=object("{\"title\":\"\",\"parent\":\"\",\"order\":0,\"done\":false,\"deleted\":false}");set(o,"id",id);return o;});set(item,m.group(2),records.optJSONObject(key).opt("value"));}}
        all.values().removeIf(i->i.optString("title").isEmpty()||i.optBoolean("deleted"));Set<String> existing=new HashSet<>(all.keySet());all.values().removeIf(i->!i.optString("parent").isEmpty()&&!existing.contains(i.optString("parent")));
        Map<String,String> parents=new HashMap<>();for(var entry:all.entrySet())parents.put(entry.getKey(),entry.getValue().optString("parent"));for(JSONObject item:all.values()){String p=item.optString("parent");if(p.equals(item.optString("id"))||!parents.getOrDefault(p,"").isEmpty())set(item,"parent","");
            if(item.optBoolean("daily")){
                JSONObject receipt=records.optJSONObject("h/"+day+"/"+item.optString("id"));
                set(item,"done",receipt!=null&&receipt.optJSONObject("value").optBoolean("done"));
            }
        }return all;}
    List<JSONObject> ordered(){return ordered(today());}
    List<JSONObject> ordered(String day){var items=items(day);Comparator<JSONObject> comparator=Comparator.comparingInt((JSONObject i)->i.optInt("order")).thenComparing(i->i.optString("id"));List<JSONObject> roots=new ArrayList<>(),result=new ArrayList<>();for(JSONObject i:items.values())if(i.optString("parent").isEmpty())roots.add(i);roots.sort(comparator);for(JSONObject root:roots){result.add(root);List<JSONObject> children=new ArrayList<>();for(JSONObject i:items.values())if(i.optString("parent").equals(root.optString("id")))children.add(i);children.sort(comparator);result.addAll(children);}return result;}
    String today(){return PhoneRuntime.day(store,System.currentTimeMillis());}
    String add(String title,String parent){var items=items();if(!parent.isEmpty()&&(!items.containsKey(parent)||!items.get(parent).optString("parent").isEmpty()))throw new IllegalArgumentException();String id=UUID.randomUUID().toString().replace("-","");int order=0;for(JSONObject i:items.values())if(i.optString("parent").equals(parent))order=Math.max(order,i.optInt("order")+1);write(Map.of("t/"+id+"/title",title.trim(),"t/"+id+"/parent",parent,"t/"+id+"/order",order,"t/"+id+"/done",false,"t/"+id+"/deleted",false));return id;}
    void rename(String id,String title){require(id);write(Map.of("t/"+id+"/title",title.trim()));}
    void setDaily(String id,boolean active){
        JSONObject item=require(id);
        Map<String,Object> changes=new LinkedHashMap<>();
        changes.put("t/"+id+"/daily",active);
        if(!active)changes.put("t/"+id+"/done",item.optBoolean("done"));
        write(changes);
    }
    JSONObject require(String id){JSONObject value=items().get(id);if(value==null)throw new IllegalArgumentException("Task no longer exists");return value;}
    JSONObject receipt(JSONObject item,boolean done,Map<String,JSONObject> items){JSONObject result=new JSONObject(),parent=items.get(item.optString("parent"));set(result,"title",item.optString("title"));set(result,"parent",parent==null?"":parent.optString("title"));set(result,"done",done);return result;}
    void check(String id,boolean done,String day){check(id,done,day,items(day));}
    void check(String id,boolean done,String day,Map<String,JSONObject> items){if(!items.containsKey(id))throw new IllegalArgumentException();Map<String,Object> changes=new LinkedHashMap<>();for(JSONObject i:items.values()){String key=i.optString("id");if(!key.equals(id)&&!(done&&i.optString("parent").equals(id))||i.optBoolean("done")==done)continue;changes.put("t/"+key+"/done",done);changes.put("h/"+day+"/"+key,receipt(i,done,items));}if(!changes.isEmpty())write(changes);}
    void promise(String id,boolean active,String day){var items=items();write(Map.of("p/"+day+"/"+id,receipt(require(id),active,items)));}
    void delete(String id){Map<String,Object> changes=new LinkedHashMap<>();for(JSONObject i:items().values())if(i.optString("id").equals(id)||i.optString("parent").equals(id))changes.put("t/"+i.optString("id")+"/deleted",true);write(changes);}
    void move(String id,int direction){JSONObject item=require(id);List<JSONObject> siblings=new ArrayList<>();for(JSONObject i:ordered())if(i.optString("parent").equals(item.optString("parent")))siblings.add(i);int from=-1;for(int n=0;n<siblings.size();n++)if(siblings.get(n).optString("id").equals(id))from=n;int to=from+direction;if(to<0||to>=siblings.size())return;Collections.swap(siblings,from,to);Map<String,Object> changes=new LinkedHashMap<>();for(int n=0;n<siblings.size();n++)changes.put("t/"+siblings.get(n).optString("id")+"/order",n);write(changes);}
    void reorder(List<String> ids){if(ids.isEmpty())return;String parent=require(ids.get(0)).optString("parent");Set<String> expected=new HashSet<>();for(JSONObject item:items().values())if(item.optString("parent").equals(parent))expected.add(item.optString("id"));if(new HashSet<>(ids).size()!=ids.size()||!expected.equals(new HashSet<>(ids)))throw new IllegalArgumentException("Move tasks within their list");Map<String,Object> changes=new LinkedHashMap<>();for(int n=0;n<ids.size();n++)changes.put("t/"+ids.get(n)+"/order",n);write(changes);}
    List<JSONObject> history(String start,String end){Map<String,JSONObject> rows=new LinkedHashMap<>();JSONObject records=records();List<String> keys=new ArrayList<>(keys(records));Collections.sort(keys);for(String key:keys){Matcher m=RECEIPT.matcher(key);if(!m.matches()||m.group(2).compareTo(start)<0||m.group(2).compareTo(end)>0)continue;String rowKey=m.group(2)+m.group(3);JSONObject value=records.optJSONObject(key).optJSONObject("value"),row=rows.computeIfAbsent(rowKey,k->{JSONObject r=object("{\"done\":false,\"promised\":false}");set(r,"day",m.group(2));set(r,"id",m.group(3));set(r,"title",value.optString("title"));set(r,"parent",value.optString("parent"));return r;});set(row,m.group(1).equals("h")?"done":"promised",value.optBoolean("done"));if(m.group(1).equals("h")){set(row,"title",value.optString("title"));set(row,"parent",value.optString("parent"));}}
        List<JSONObject> result=new ArrayList<>();for(JSONObject r:rows.values())if(r.optBoolean("done")||r.optBoolean("promised"))result.add(r);result.sort(Comparator.comparing((JSONObject r)->r.optString("day")).thenComparing(r->r.optString("parent")).thenComparing(r->r.optString("title")).thenComparing(r->r.optString("id")).reversed());return result;}
}
