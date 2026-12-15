package hu.keepimproving.android;

import android.appwidget.AppWidgetManager;
import android.content.*;
import org.json.JSONObject;
import java.util.*;

/** Shared by the receiver and the small launcher editor; never starts MainActivity. */
final class TodoWidgetActions {
    static PhoneTodos model(Context c,PhoneStore s,Intent intent)throws Exception{
        String code=Vault.read(c);
        if(!PhoneTodos.scope(code).equals(intent.getStringExtra("scope")))throw new IllegalStateException("Task connection changed");
        return new PhoneTodos(s,code);
    }
    static Intent command(int widget,String scope,String id,String operation){return new Intent().putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID,widget).putExtra("scope",scope).putExtra("todo",id).putExtra("operation",operation);}
    static boolean editor(String op){return "add".equals(op)||"child".equals(op)||"rename".equals(op);}
    static Intent editorIntent(Context c,Intent command){
        return new Intent(command).setComponent(new ComponentName(c,TodoWidgetEditor.class)).setAction(null)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_MULTIPLE_TASK|Intent.FLAG_ACTIVITY_EXCLUDE_FROM_RECENTS);
    }
    static boolean apply(Context c,PhoneTodos m,Intent intent){
        String op=intent.getStringExtra("operation"),id=intent.getStringExtra("todo");
        TodoWidgetState state=TodoWidgetState.read(c,intent.getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID,0),m.scope);
        if("filter".equals(op)){state.completed=!state.completed;state.selected="";state.confirming="";state.save(c);return false;}
        if("check".equals(op)||op==null)
            return check(m,id,intent.getBooleanExtra("done",true),intent.getStringExtra("day"));
        m.require(id);
        switch(op){
            case "promise":m.promise(id,intent.getBooleanExtra("promised",true),m.today());break;
            case "up":move(m,id,-1,state.completed);break;
            case "down":move(m,id,1,state.completed);break;
            case "select":state.selected=id.equals(state.selected)?"":id;state.confirming="";state.save(c);return false;
            case "delete":state.selected=id;state.confirming=id;state.save(c);return false;
            case "cancel":state.confirming="";state.save(c);return false;
            case "confirm":
                if(!id.equals(state.confirming))return false;
                m.delete(id);state.selected="";state.confirming="";state.save(c);break;
            default:throw new IllegalArgumentException("Unknown widget action");
        }
        return true;
    }
    private static boolean check(PhoneTodos m,String id,boolean done,String shownDay){
        var db=m.store.getWritableDatabase();
        db.beginTransaction();
        try {
            String today=m.today();
            var items=m.items(today);
            JSONObject item=items.get(id);
            if(item==null||item.optBoolean("done")==done)return false;
            if(shownDay!=null&&!today.equals(shownDay)){
                if(item.optBoolean("daily")||done&&items.values().stream().anyMatch(
                    child->id.equals(child.optString("parent"))&&child.optBoolean("daily")))return false;
            }
            m.check(id,done,today,items);
            db.setTransactionSuccessful();
            return true;
        } finally {db.endTransaction();}
    }
    static Set<String> visible(List<JSONObject> ordered,boolean completed){
        Set<String> result=new HashSet<>();for(JSONObject item:ordered)if(completed||!item.optBoolean("done")){result.add(item.optString("id"));result.add(item.optString("parent"));}return result;
    }
    static void move(PhoneTodos m,String id,int direction,boolean completed){
        String parent=m.require(id).optString("parent");List<JSONObject> ordered=m.ordered();Set<String> shown=visible(ordered,completed);List<String> siblings=new ArrayList<>();
        for(JSONObject item:ordered)if(parent.equals(item.optString("parent")))siblings.add(item.optString("id"));
        int from=siblings.indexOf(id),to=from+direction;while(to>=0&&to<siblings.size()&&!shown.contains(siblings.get(to)))to+=direction;
        if(to<0||to>=siblings.size())return;Collections.swap(siblings,from,to);m.reorder(siblings);
    }
    static void changed(Context c,PhoneStore s){
        TodoWidget.update(c);PhoneRuntime.changed(c);
        SyncJob.soon(c,Math.max(1000,s.number("sync_after",0)-System.currentTimeMillis()));
    }
}
