package hu.keepimproving.android;

import android.content.*;
import android.graphics.Color;
import android.view.View;
import android.appwidget.AppWidgetManager;
import android.widget.*;
import org.json.*;
import java.util.*;

public final class TodoWidgetService extends RemoteViewsService {
    @Override public RemoteViewsFactory onGetViewFactory(Intent intent){return new Factory(getApplicationContext(),intent.getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID,0));}
    static final class Factory implements RemoteViewsFactory {
        final Context base;final int widget;Context context;List<JSONObject> rows=List.of();Set<String> promised=Set.of();String scope="",day="";
        Factory(Context c){this(c,0);}
        Factory(Context c,int widget){base=c;context=PhoneLocale.context(c);this.widget=widget;}
        @Override public void onCreate(){onDataSetChanged();}
        @Override public void onDataSetChanged(){context=PhoneLocale.context(base);try(PhoneStore s=new PhoneStore(context)){
            PhoneTodos m=new PhoneTodos(s,Vault.read(context));scope=m.scope;day=m.today();List<JSONObject> ordered=m.ordered(day);Set<String> priority=new HashSet<>();
            for(JSONObject receipt:m.history(day,day)){
                if(receipt.optBoolean("promised"))priority.add(receipt.optString("id"));
            }
            rows=ordered;promised=priority;
        }catch(Exception e){rows=List.of();promised=Set.of();}}
        @Override public int getCount(){return rows.size();}
        @Override public RemoteViews getViewAt(int position){if(position<0||position>=rows.size())return null;JSONObject item=rows.get(position);String id=item.optString("id"),title=(item.optString("parent").isEmpty()?"":"  ↳ ")+item.optString("title");boolean priority=promised.contains(id);
            RemoteViews view=new RemoteViews(context.getPackageName(),R.layout.todo_widget_row);
            view.setTextViewText(R.id.todo_check,item.optBoolean("done")?"☑":"☐");
            view.setTextViewText(R.id.todo_title,title);
            view.setTextViewText(R.id.todo_badge,t(item.optBoolean("done")?"✓ COMMITMENT MET":"★ I COMMIT TODAY",item.optBoolean("done")?"✓ TELJESÍTVE":"★ MA ELVÉGZEM"));view.setViewVisibility(R.id.todo_badge,priority?View.VISIBLE:View.GONE);
            view.setTextColor(R.id.todo_title,priority?Color.rgb(255,209,131):Color.rgb(237,244,242));
            view.setInt(R.id.todo_row,"setBackgroundResource",priority?(item.optBoolean("done")?R.drawable.todo_commitment_done:R.drawable.todo_commitment):android.R.color.transparent);
            view.setContentDescription(R.id.todo_check,t(item.optBoolean("done")?"Reopen: ":"Complete: ",item.optBoolean("done")?"Visszanyitás: ":"Elvégzés: ")+item.optString("title"));
            view.setOnClickFillInIntent(R.id.todo_check,command(id,"check").putExtra("day",day).putExtra("done",!item.optBoolean("done")));
            Intent open=command(id,"open");
            view.setOnClickFillInIntent(R.id.todo_row,open);
            view.setOnClickFillInIntent(R.id.todo_text,open);
            return view;
        }
        String t(String en,String hu){return PhoneLocale.text(context,en,hu);}
        Intent command(String id,String op){return TodoWidgetActions.command(widget,scope,id,op);}
        @Override public RemoteViews getLoadingView(){return null;}
        @Override public int getViewTypeCount(){return 1;}
        @Override public long getItemId(int position){return position>=0&&position<rows.size()?java.util.UUID.fromString(rows.get(position).optString("id").replaceFirst("(.{8})(.{4})(.{4})(.{4})(.{12})","$1-$2-$3-$4-$5")).getMostSignificantBits():position;}
        @Override public boolean hasStableIds(){return true;}
        @Override public void onDestroy(){rows=List.of();}
    }
}
