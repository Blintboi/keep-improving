package hu.keepimproving.android;

import android.app.*;
import android.content.*;
import android.graphics.Color;
import android.view.*;
import android.widget.*;
import android.text.*;
import org.json.*;
import java.time.LocalDate;
import java.util.*;
import java.util.function.Consumer;

final class TodoScreens {
    static final int GOLD=Color.rgb(255,209,131);
    static void act(MainActivity a,Consumer<PhoneTodos> action,Runnable success){
        TodoList.dismissInput(a);
        Toast.makeText(a,a.t("Saving…","Mentés…"),Toast.LENGTH_SHORT).show();
        CollectionJob.WORK.execute(()->{try(PhoneStore s=new PhoneStore(a)){
            action.accept(new PhoneTodos(s,Vault.read(a)));TodoWidget.update(a);PhoneRuntime.changed(a);
            a.runOnUiThread(()->{if(success!=null)success.run();a.load(false,null);a.syncChanged();Toast.makeText(a,a.t("Saved.","Mentve."),Toast.LENGTH_SHORT).show();});
        }catch(Exception e){a.runOnUiThread(()->{a.todoInline.saving=false;a.todoInline.adding.clear();a.render();Toast.makeText(a,a.t("Could not save changes. Please try again.","Nem sikerült menteni. Próbáld újra."),Toast.LENGTH_LONG).show();});}});
    }
    static void show(MainActivity a) throws Exception {TodoList.show(a);}
    static android.graphics.drawable.GradientDrawable commitment(MainActivity a,boolean done){var background=a.background(done?Color.rgb(25,55,44):Color.rgb(56,44,25));background.setStroke(a.dp(2),done?MainActivity.ACCENT:GOLD);return background;}
    static void history(MainActivity a) throws Exception {LinearLayout box=a.card();box.addView(a.button(a.t("Completed tasks and commitments","Elvégzett teendők és vállalások"),()->{a.todoHistory=!a.todoHistory;a.render();}));if(!a.todoHistory)return;
        LinearLayout dates=new LinearLayout(a);for(boolean start:new boolean[]{true,false}){String value=start?a.todoStart:a.todoEnd;dates.addView(a.button(value,()->{LocalDate d=LocalDate.parse(value);new DatePickerDialog(a,(picker,y,m,day)->{String chosen=LocalDate.of(y,m+1,day).toString();if(start)a.todoStart=chosen;else a.todoEnd=chosen;a.render();},d.getYear(),d.getMonthValue()-1,d.getDayOfMonth()).show();}),new LinearLayout.LayoutParams(0,-2,1));}box.addView(dates);
        try(PhoneStore s=new PhoneStore(a)){PhoneTodos m=new PhoneTodos(s,Vault.read(a));List<JSONObject> rows=m.history(a.todoStart,a.todoEnd);int done=0,promised=0,met=0;for(JSONObject r:rows){if(r.optBoolean("done"))done++;if(r.optBoolean("promised")){promised++;if(r.optBoolean("done"))met++;}}
            box.addView(a.text(done+a.t(" completed · "," elvégezve · ")+met+"/"+promised+a.t(" commitments met · All linked devices"," vállalás teljesítve · Minden kapcsolt eszköz"),14,MainActivity.ACCENT));
            int shown=0;for(JSONObject r:rows){if(shown++>=a.todoHistoryLimit)break;String result=r.optBoolean("done")?(r.optBoolean("promised")?a.t("Commitment met","Vállalás teljesítve"):a.t("Completed","Elvégezve")):r.optString("day").compareTo(m.today())<0?a.t("Not completed that day","Aznap nem teljesült"):a.t("Committed today","Mára vállalva");box.addView(a.text(r.optString("day")+" · "+result,13,r.optBoolean("done")?MainActivity.ACCENT:GOLD));box.addView(a.text((r.optString("parent").isEmpty()?"":r.optString("parent")+" › ")+r.optString("title"),16,MainActivity.TEXT));}
            if(rows.size()>a.todoHistoryLimit)box.addView(a.button(a.t("Show more","Továbbiak"),()->{a.todoHistoryLimit+=100;a.render();}));
        }
    }
}
