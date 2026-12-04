package hu.keepimproving.android;

import android.app.*;
import android.appwidget.AppWidgetManager;
import android.content.*;
import android.graphics.*;
import android.graphics.drawable.*;
import android.os.*;
import android.view.*;
import android.view.accessibility.AccessibilityNodeInfo;
import android.widget.*;
import org.json.JSONObject;
import java.util.*;
import java.util.function.Consumer;

/** A small launcher window: real drag gestures belong here, outside RemoteViews. */
public final class TodoWidgetOrder extends Activity {
    static final class State {String selected="",parent;boolean busy,failed;TodoWidgetOrder activity;}
    record Drag(String id,String parent){}
    State state;OrderList list;TextView selected,status;LinearLayout actions;Rows adapter;
    List<JSONObject> ordered=List.of(),rows=List.of();Set<String> visible=Set.of(),promised=Set.of();boolean completed;
    String scope,dragging="";int widget,scrollDirection;float hoverY;boolean scrolling;
    static Intent intent(Context c,Intent command){return new Intent(command).setComponent(new ComponentName(c,TodoWidgetOrder.class)).setAction(null).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_MULTIPLE_TASK|Intent.FLAG_ACTIVITY_EXCLUDE_FROM_RECENTS);}
    @Override protected void attachBaseContext(Context base){super.attachBaseContext(PhoneLocale.context(base));}
    String t(String en,String hu){return PhoneLocale.text(this,en,hu);}int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    @Override public void onCreate(Bundle saved){super.onCreate(saved);widget=getIntent().getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID,0);scope=getIntent().getStringExtra("scope");state=(State)getLastNonConfigurationInstance();if(state==null){state=new State();state.selected=saved==null?getIntent().getStringExtra("todo"):saved.getString("selected");state.parent=saved==null?null:saved.getString("parent");}state.activity=this;
        TodoWidgetState presentation=TodoWidgetState.read(this,widget,scope);completed=presentation.completed;presentation.selected="";presentation.confirming="";presentation.save(this);CollectionJob.WORK.execute(()->TodoWidget.update(getApplicationContext()));
        LinearLayout box=new LinearLayout(this);box.setOrientation(LinearLayout.VERTICAL);box.setPadding(dp(16),dp(12),dp(16),dp(12));
        TextView heading=text(t("Reorder tasks","Teendők rendezése"),20,0xff7de5bf);box.addView(heading);
        TextView hint=text(t("Drag the left handles. Tap a title for its actions.","Húzd a bal oldali fogantyúkat. A címre koppintva választhatsz műveletet."),13,0xff9aafb4);hint.setPadding(0,dp(5),0,dp(8));box.addView(hint);
        list=new OrderList();adapter=new Rows();list.setAdapter(adapter);list.setDivider(new ColorDrawable(0xff2b3e44));list.setDividerHeight(dp(1));list.setOnDragListener((v,e)->drag(e.getAction(),e.getX(),e.getY(),e.getLocalState()));list.setOnItemClickListener((p,v,n,id)->choose(rows.get(n).optString("id")));box.addView(list,new LinearLayout.LayoutParams(-1,0,1));
        selected=text("",14,0xffedf4f2);selected.setMaxLines(2);selected.setPadding(0,dp(8),0,0);box.addView(selected);actions=new LinearLayout(this);box.addView(actions);
        status=text("",13,0xff9aafb4);status.setPadding(0,dp(4),0,dp(4));box.addView(status);
        Button done=new Button(this);done.setText(t("Done","Kész"));done.setAllCaps(false);done.setTextColor(0xff7de5bf);done.setBackground(background(0xff203036));done.setOnClickListener(v->finish());box.addView(done,new LinearLayout.LayoutParams(-1,dp(44)));
        setContentView(box,new ViewGroup.LayoutParams(-1,Math.min(dp(540),getResources().getDisplayMetrics().heightPixels-dp(88))));setFinishOnTouchOutside(false);getWindow().setLayout(Math.min(dp(420),getResources().getDisplayMetrics().widthPixels-dp(24)),-2);load();
    }
    @Override public Object onRetainNonConfigurationInstance(){return state;}
    @Override protected void onSaveInstanceState(Bundle out){out.putString("selected",state.selected);out.putString("parent",state.parent);super.onSaveInstanceState(out);}
    @Override protected void onDestroy(){dragging="";if(list!=null)list.removeCallbacks(autoScroll);if(state!=null&&state.activity==this)state.activity=null;super.onDestroy();}
    TextView text(String value,int size,int color){TextView v=new TextView(this);v.setText(value);v.setTextSize(size);v.setTextColor(color);return v;}
    GradientDrawable background(int color){GradientDrawable d=new GradientDrawable();d.setColor(color);d.setCornerRadius(dp(12));d.setStroke(dp(1),0xff2b3e44);return d;}
    void load(){try(PhoneStore store=new PhoneStore(this)){
        PhoneTodos m=TodoWidgetActions.model(this,store,getIntent());if(state.parent==null)state.parent=m.require(state.selected).optString("parent");ordered=m.ordered();visible=TodoWidgetActions.visible(ordered,completed);List<JSONObject> next=new ArrayList<>();for(JSONObject item:ordered)if(item.optString("parent").equals(state.parent)&&visible.contains(item.optString("id")))next.add(item);rows=next;
        Set<String> today=new HashSet<>();for(JSONObject r:m.history(m.today(),m.today()))if(r.optBoolean("promised"))today.add(r.optString("id"));promised=today;
        if(rows.isEmpty()){finish();return;}if(rows.stream().noneMatch(i->i.optString("id").equals(state.selected)))state.selected=rows.get(0).optString("id");adapter.notifyDataSetChanged();toolbar();
    }catch(Exception e){Toast.makeText(this,t("This list changed. Try again from the widget.","A lista megváltozott. Próbáld újra a widgetből."),Toast.LENGTH_LONG).show();TodoWidget.update(this,true);finish();}}
    void choose(String id){if(state.busy||!dragging.isEmpty())return;state.selected=id;adapter.notifyDataSetChanged();toolbar();}
    void toolbar(){JSONObject item=null;for(JSONObject row:rows)if(row.optString("id").equals(state.selected))item=row;if(item==null)return;String id=state.selected;selected.setText(item.optString("title"));actions.removeAllViews();
        icon("edit",t("Rename","Átnevezés"),0xff7de5bf,()->edit("rename",id));boolean priority=promised.contains(id);icon(priority?"star-filled":"star",priority?t("Remove today's commitment","Mai vállalás visszavonása"):t("I commit today","Ma elvégzem"),0xffffd183,()->act(m->m.promise(id,!priority,m.today())));
        if(item.optString("parent").isEmpty())icon("plus",t("Add subtask","Részelem hozzáadása"),0xff7de5bf,()->edit("child",id));
        icon("trash",t("Delete","Törlés"),0xffffab9c,()->new AlertDialog.Builder(this,R.style.AppDialog).setTitle(t("Delete task?","Törlöd a teendőt?")).setMessage(t("Its subtasks are also removed. Completion history is kept.","A részelemei is törlődnek. Az elvégzési előzmények megmaradnak.")).setNegativeButton(t("Cancel","Mégse"),null).setPositiveButton(t("Delete","Törlés"),(d,w)->act(m->m.delete(id))).show());
        list.setEnabled(!state.busy);status.setText(state.busy?t("Saving…","Mentés…"):state.failed?t("Could not save. The current list is shown; try again.","Nem sikerült menteni. Az aktuális lista látható; próbáld újra."):t("Changes are saved automatically.","A változások automatikusan mentődnek."));status.setTextColor(state.failed?0xffffab9c:0xff9aafb4);
    }
    void icon(String kind,String label,int color,Runnable click){ImageButton b=new ImageButton(this);b.setImageDrawable(new PhoneIcons(kind,color));b.setContentDescription(label);b.setTooltipText(label);b.setPadding(dp(10),dp(10),dp(10),dp(10));b.setBackground(new RippleDrawable(android.content.res.ColorStateList.valueOf(0x327de5bf),null,background(Color.WHITE)));b.setEnabled(!state.busy);b.setOnClickListener(v->click.run());actions.addView(b,new LinearLayout.LayoutParams(0,dp(44),1));}
    void edit(String operation,String id){startActivity(TodoWidgetActions.editorIntent(this,TodoWidgetActions.command(widget,scope,id,operation)));finish();}
    void act(Consumer<PhoneTodos> change){if(state.busy)return;State pending=state;pending.busy=true;pending.failed=false;toolbar();Context app=getApplicationContext();Intent command=new Intent(getIntent());
        CollectionJob.WORK.execute(()->{boolean success=false;try(PhoneStore s=new PhoneStore(app)){PhoneTodos m=TodoWidgetActions.model(app,s,command);change.accept(m);TodoWidgetActions.changed(app,s);success=true;}catch(Exception ignored){}boolean okay=success;new Handler(Looper.getMainLooper()).post(()->{pending.busy=false;pending.failed=!okay;if(pending.activity!=null){pending.activity.load();if(okay)Toast.makeText(pending.activity,pending.activity.t("Saved.","Mentve."),Toast.LENGTH_SHORT).show();}});});
    }
    void drop(String from,String target,boolean after){if(state.busy||from.equals(target))return;List<String> order=TodoList.dropOrder(ordered,visible,from,target,after);state.selected=from;act(m->m.reorder(order));}
    boolean beginDrag(View row,String id){if(state.busy)return false;Drag payload=new Drag(id,state.parent);View.DragShadowBuilder shadow=new View.DragShadowBuilder(row){@Override public void onProvideShadowMetrics(Point size,Point touch){super.onProvideShadowMetrics(size,touch);touch.x=Math.min(dp(20),size.x);}};boolean started=row.startDragAndDrop(ClipData.newPlainText("task",id),shadow,payload,0);if(started){dragging=id;row.performHapticFeedback(HapticFeedbackConstants.LONG_PRESS);}return started;}
    int targetAt(float x,float y){return list.pointToPosition(Math.max(0,Math.min(list.getWidth()-1,(int)x)),Math.max(0,Math.min(list.getHeight()-1,(int)y)));}
    void mark(float x,float y){int pos=targetAt(x,y);View row=list.getChildAt(pos-list.getFirstVisiblePosition());list.edge=row==null?-1:y>row.getTop()+row.getHeight()/2f?row.getBottom():row.getTop();list.invalidate();}
    boolean drag(int action,float x,float y,Object local){if(!(local instanceof Drag payload)||!Objects.equals(payload.parent(),state.parent)||state.busy&&action!=DragEvent.ACTION_DRAG_ENDED)return false;
        switch(action){
            case DragEvent.ACTION_DRAG_STARTED:dragging=payload.id();return true;
            case DragEvent.ACTION_DRAG_ENTERED:case DragEvent.ACTION_DRAG_LOCATION:hoverY=y;mark(x,y);scrollDirection=y<dp(36)?-1:y>list.getHeight()-dp(36)?1:0;if(scrollDirection!=0&&!scrolling){scrolling=true;list.postOnAnimation(autoScroll);}return true;
            case DragEvent.ACTION_DROP:int pos=targetAt(x,y);View row=list.getChildAt(pos-list.getFirstVisiblePosition());if(pos>=0&&pos<rows.size()&&row!=null)drop(payload.id(),rows.get(pos).optString("id"),y>row.getTop()+row.getHeight()/2f);stopDrag();return true;
            case DragEvent.ACTION_DRAG_EXITED:scrollDirection=0;list.edge=-1;list.invalidate();return true;
            case DragEvent.ACTION_DRAG_ENDED:stopDrag();return true;
            default:return true;
        }
    }
    void stopDrag(){dragging="";scrollDirection=0;scrolling=false;list.removeCallbacks(autoScroll);list.edge=-1;list.invalidate();}
    final Runnable autoScroll=new Runnable(){public void run(){if(dragging.isEmpty()||scrollDirection==0||isFinishing()){scrolling=false;return;}list.scrollListBy(dp(5)*scrollDirection);mark(list.getWidth()/2f,hoverY);list.postOnAnimation(this);}};
    final class OrderList extends ListView {int edge=-1;OrderList(){super(TodoWidgetOrder.this);}@Override protected void dispatchDraw(Canvas c){super.dispatchDraw(c);if(edge>=0){Paint p=new Paint();p.setColor(0xff7de5bf);p.setStrokeWidth(dp(2));c.drawLine(0,Math.max(dp(1),Math.min(getHeight()-dp(1),edge)),getWidth(),Math.max(dp(1),Math.min(getHeight()-dp(1),edge)),p);}}}
    final class Rows extends BaseAdapter {
        public int getCount(){return rows.size();}public JSONObject getItem(int position){return rows.get(position);}public long getItemId(int position){return position;}
        public View getView(int position,View convert,ViewGroup parent){JSONObject item=rows.get(position);String id=item.optString("id");LinearLayout row=new LinearLayout(TodoWidgetOrder.this);row.setTag("order:"+id);row.setGravity(Gravity.CENTER_VERTICAL);row.setMinimumHeight(dp(48));if(id.equals(state.selected))row.setBackground(background(0xff203b35));
            ImageView handle=new ImageView(TodoWidgetOrder.this);handle.setImageResource(R.drawable.widget_grip);handle.setPadding(dp(10),dp(10),dp(10),dp(10));handle.setContentDescription(t("Drag to reorder: ","Húzásos rendezés: ")+item.optString("title"));row.addView(handle,new LinearLayout.LayoutParams(dp(40),dp(48)));
            TextView title=text((item.optBoolean("done")?"✓ ":"")+item.optString("title"),15,item.optBoolean("done")?0xff9aafb4:0xffedf4f2);title.setMaxLines(2);title.setPadding(0,dp(5),dp(8),dp(5));row.addView(title,new LinearLayout.LayoutParams(0,-2,1));
            handle.setOnTouchListener(new View.OnTouchListener(){float startX,startY;boolean started;public boolean onTouch(View v,android.view.MotionEvent e){if(state.busy)return false;switch(e.getActionMasked()){case MotionEvent.ACTION_DOWN:startX=e.getX();startY=e.getY();started=false;v.getParent().requestDisallowInterceptTouchEvent(true);return true;case MotionEvent.ACTION_MOVE:if(!started&&Math.hypot(e.getX()-startX,e.getY()-startY)>ViewConfiguration.get(TodoWidgetOrder.this).getScaledTouchSlop())started=beginDrag(row,id);return true;case MotionEvent.ACTION_UP:if(!started)choose(id);v.getParent().requestDisallowInterceptTouchEvent(false);return true;case MotionEvent.ACTION_CANCEL:v.getParent().requestDisallowInterceptTouchEvent(false);return true;default:return true;}}});
            row.setAccessibilityDelegate(new View.AccessibilityDelegate(){@Override public void onInitializeAccessibilityNodeInfo(View v,AccessibilityNodeInfo info){super.onInitializeAccessibilityNodeInfo(v,info);info.addAction(new AccessibilityNodeInfo.AccessibilityAction(R.id.todo_up,t("Move up","Mozgatás fel")));info.addAction(new AccessibilityNodeInfo.AccessibilityAction(R.id.todo_down,t("Move down","Mozgatás le")));}@Override public boolean performAccessibilityAction(View v,int action,Bundle args){if(action==R.id.todo_up||action==R.id.todo_down){act(m->TodoWidgetActions.move(m,id,action==R.id.todo_up?-1:1,completed));return true;}return super.performAccessibilityAction(v,action,args);}});return row;
        }
    }
}
