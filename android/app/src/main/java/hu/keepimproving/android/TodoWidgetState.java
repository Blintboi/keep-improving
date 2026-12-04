package hu.keepimproving.android;

import android.content.*;
import org.json.JSONObject;

/** Per-widget presentation only. Task data always lives in PhoneTodos. */
final class TodoWidgetState {
    final int widget; final String scope;
    boolean completed; String selected="", confirming="";
    TodoWidgetState(int widget,String scope){this.widget=widget;this.scope=scope;}
    static SharedPreferences prefs(Context c){return c.getSharedPreferences("todo_widgets",0);}
    static TodoWidgetState read(Context c,int widget,String scope){
        TodoWidgetState state=new TodoWidgetState(widget,scope);
        JSONObject value=PhoneTodos.object(prefs(c).getString(Integer.toString(widget),"{}"));
        if(scope.equals(value.optString("scope"))){state.completed=value.optBoolean("completed");state.selected=value.optString("selected");state.confirming=value.optString("confirming");}
        return state;
    }
    void save(Context c){JSONObject value=new JSONObject();PhoneTodos.set(value,"scope",scope);PhoneTodos.set(value,"completed",completed);PhoneTodos.set(value,"selected",selected);PhoneTodos.set(value,"confirming",confirming);prefs(c).edit().putString(Integer.toString(widget),value.toString()).apply();}
    static String fingerprint(Context c){return new java.util.TreeMap<>(prefs(c).getAll()).toString();}
}
