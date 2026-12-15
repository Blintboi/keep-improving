package hu.keepimproving.android;

import android.content.*;
import android.graphics.*;
import android.os.*;
import android.text.*;
import android.view.*;
import android.view.inputmethod.*;
import android.widget.*;
import org.json.*;
import java.util.*;

/** Task actions stay on their rows; the keyboard edits/adds directly in the list. */
final class TodoList {
    static final class State {
        String parent="",editing="",draft="",focusTarget=""; boolean selectAll,saving; String keyboardTarget="";int cursor=-1;
        final Map<String,String> additions=new HashMap<>();
        final Set<String> adding=new HashSet<>();
        void openEditor(String tag,boolean select){
            focusTarget=keyboardTarget=tag;
            selectAll=select;
            cursor=-1;
        }
        void save(Bundle out){Bundle b=new Bundle(),drafts=new Bundle();b.putString("parent",parent);b.putString("editing",editing);b.putString("draft",draft);b.putString("focus",focusTarget);b.putInt("cursor",cursor);for(var e:additions.entrySet())drafts.putString(e.getKey(),e.getValue());b.putBundle("additions",drafts);out.putBundle("todo-inline",b);}
        void restore(Bundle saved){Bundle b=saved==null?null:saved.getBundle("todo-inline");if(b==null)return;parent=b.getString("parent","");editing=b.getString("editing","");draft=b.getString("draft","");focusTarget=b.getString("focus","");cursor=b.getInt("cursor",-1);Bundle drafts=b.getBundle("additions");if(drafts!=null)for(String key:drafts.keySet())additions.put(key,drafts.getString(key,""));}
    }
    record Drag(String id,String parent){}
    static final class Row extends LinearLayout {
        int edge=-1;
        Row(MainActivity a){super(a);setGravity(Gravity.CENTER_VERTICAL);setMinimumHeight(a.dp(52));setWillNotDraw(false);}
        @Override protected void dispatchDraw(Canvas c){super.dispatchDraw(c);if(edge>=0){Paint p=new Paint();p.setColor(MainActivity.ACCENT);p.setStrokeWidth(4);c.drawLine(0,edge==0?2:getHeight()-2,getWidth(),edge==0?2:getHeight()-2,p);}}
    }
    static ImageButton icon(MainActivity a,String kind,String label,int color){ImageButton b=new ImageButton(a);b.setImageDrawable(new PhoneIcons(kind,color));b.setContentDescription(label);b.setTooltipText(label);b.setBackground(new android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(Color.rgb(41,67,58)),null,a.background(Color.WHITE)));b.setPadding(a.dp(9),a.dp(9),a.dp(9),a.dp(9));return b;}
    static void show(MainActivity a)throws Exception{
        State state=a.todoInline;
        LinearLayout toolbar=new LinearLayout(a);toolbar.setGravity(Gravity.CENTER_VERTICAL);
        CheckBox complete=new CheckBox(a);complete.setText(a.t("Show completed","Elvégzettek mutatása"));complete.setTextColor(MainActivity.MUTED);complete.setTextSize(13);complete.setChecked(a.todoCompleted);complete.setOnCheckedChangeListener((b,v)->{dismissInput(a);a.todoCompleted=v;a.render();});toolbar.addView(complete,new LinearLayout.LayoutParams(0,-2,1));
        ImageButton more=icon(a,"more",a.t("List options","Lista beállításai"),MainActivity.MUTED);more.setOnClickListener(v->options(a,more));toolbar.addView(more,new LinearLayout.LayoutParams(a.dp(44),a.dp(44)));a.content.addView(toolbar);
        try(PhoneStore store=new PhoneStore(a)){
            a.todoResetAt=PhoneRules.nextDay(System.currentTimeMillis(),(int)store.number("day_start",0),java.time.ZoneId.systemDefault());
            PhoneTodos model=new PhoneTodos(store,Vault.read(a));List<JSONObject> items=model.ordered(),history=model.history(model.today(),model.today());Set<String> done=new HashSet<>(),promises=new HashSet<>();
            for(JSONObject r:history){if(r.optBoolean("done"))done.add(r.optString("id"));if(r.optBoolean("promised"))promises.add(r.optString("id"));}Set<String> met=new HashSet<>(done);met.retainAll(promises);
            TextView summary=a.text(done.size()+a.t(" completed today · "," ma elvégezve · ")+met.size()+"/"+promises.size()+a.t(" commitments met"," vállalás teljesítve"),13,MainActivity.MUTED);summary.setPadding(0,0,0,a.dp(10));a.content.addView(summary);
            LinearLayout list=a.column();list.setTag("todo-list");list.setBackground(a.background(MainActivity.CARD));list.setPadding(a.dp(4),a.dp(4),a.dp(4),a.dp(4));a.content.addView(list);
            Set<String> visible=new HashSet<>();for(JSONObject i:items)if(a.todoCompleted||!i.optBoolean("done")||done.contains(i.optString("id"))){visible.add(i.optString("id"));visible.add(i.optString("parent"));}
            String previousRoot="";
            for(JSONObject item:items){String id=item.optString("id"),parent=item.optString("parent");if(!visible.contains(id))continue;
                if(parent.isEmpty()){if(!previousRoot.isEmpty()&&previousRoot.equals(state.parent))composer(a,list,previousRoot);previousRoot=id;}
                row(a,list,item,promises.contains(id),items,visible);
            }
            if(!previousRoot.isEmpty()&&previousRoot.equals(state.parent))composer(a,list,previousRoot);
            composer(a,list,"");restoreFocus(a,list);
        }
    }
    static void row(MainActivity a,LinearLayout list,JSONObject item,boolean promised,List<JSONObject> items,Set<String> visible){
        String id=item.optString("id"),parent=item.optString("parent");boolean done=item.optBoolean("done");State state=a.todoInline;
        Row row=new Row(a);row.setTag("todo:"+id);row.setPadding(a.dp(parent.isEmpty()?0:18),a.dp(3),0,a.dp(3));if(promised)row.setBackground(TodoScreens.commitment(a,done));list.addView(row);
        ImageButton grip=icon(a,"grip",a.t("Hold and drag to reorder","Tartsd nyomva és húzd a rendezéshez"),MainActivity.MUTED);grip.setOnLongClickListener(v->row.startDragAndDrop(ClipData.newPlainText("task",id),new View.DragShadowBuilder(row),new Drag(id,parent),0));row.addView(grip,new LinearLayout.LayoutParams(a.dp(28),a.dp(48)));
        CheckBox check=new CheckBox(a);check.setContentDescription(a.t("Complete: ","Elvégezve: ")+item.optString("title"));check.setButtonTintList(android.content.res.ColorStateList.valueOf(MainActivity.ACCENT));check.setChecked(done);check.setOnCheckedChangeListener((b,value)->TodoScreens.act(a,m->m.check(id,value,m.today()),null));row.addView(check,new LinearLayout.LayoutParams(a.dp(40),a.dp(48)));
        LinearLayout titleBox=a.column();row.addView(titleBox,new LinearLayout.LayoutParams(0,-2,1));
        if(id.equals(state.editing)){
            EditText edit=editor(a,state.draft);edit.setTag("rename:"+id);edit.setEnabled(!state.saving);edit.setOnEditorActionListener((v,action,event)->{if(action==EditorInfo.IME_ACTION_DONE){saveRename(a,id,edit);return true;}return false;});watch(edit,text->state.draft=text);
            edit.setOnKeyListener((v,key,event)->{if(key==KeyEvent.KEYCODE_ESCAPE&&event.getAction()==KeyEvent.ACTION_UP){dismissInput(a);state.editing="";a.render();return true;}return false;});titleBox.addView(edit);
            CheckBox repeat=new CheckBox(a);repeat.setText(a.t("Repeat daily","Naponta ismétlődik"));repeat.setTextColor(MainActivity.TEXT);
            repeat.setChecked(item.optBoolean("daily"));repeat.setOnCheckedChangeListener((button,active)->TodoScreens.act(a,m->m.setDaily(id,active),null));titleBox.addView(repeat);
        }else{
            TextView title=a.text(item.optString("title"),16,done?MainActivity.MUTED:promised?Color.rgb(255,224,163):MainActivity.TEXT);title.setMinHeight(a.dp(44));title.setGravity(Gravity.CENTER_VERTICAL);title.setPadding(0,a.dp(6),a.dp(3),a.dp(6));title.setTooltipText(a.t("Tap to edit; hold for more actions","Koppints a szerkesztéshez; tartsd nyomva a további műveletekhez"));if(done)title.setPaintFlags(title.getPaintFlags()|Paint.STRIKE_THRU_TEXT_FLAG);if(promised)title.setTypeface(null,Typeface.BOLD);title.setOnClickListener(v->openRename(a,id,item.optString("title")));title.setOnLongClickListener(v->{context(a,title,id);return true;});titleBox.addView(title);
            if(item.optBoolean("daily"))titleBox.addView(a.text(a.t("Daily","Naponta"),12,MainActivity.ACCENT));
        }
        if(promised){TextView badge=a.text(done?a.t("✓ COMMITMENT MET","✓ TELJESÍTVE"):a.t("★ I COMMIT TODAY","★ MA ELVÉGZEM"),11,done?MainActivity.ACCENT:TodoScreens.GOLD);badge.setTypeface(null,Typeface.BOLD);badge.setPadding(0,0,0,a.dp(6));titleBox.addView(badge);}
        ImageButton star=icon(a,promised?"star-filled":"star",promised?a.t("Remove today's commitment","Mai vállalás visszavonása"):a.t("I commit today","Ma elvégzem"),promised?TodoScreens.GOLD:MainActivity.MUTED);star.setOnClickListener(v->TodoScreens.act(a,m->m.promise(id,!promised,m.today()),null));row.addView(star,new LinearLayout.LayoutParams(a.dp(40),a.dp(48)));
        if(parent.isEmpty()){ImageButton add=icon(a,"plus",a.t("Add subtask","Részelem hozzáadása"),MainActivity.MUTED);add.setOnClickListener(v->{state.parent=id;state.openEditor("add:"+id,false);a.render();});row.addView(add,new LinearLayout.LayoutParams(a.dp(40),a.dp(48)));}
        ImageButton remove=icon(a,"cross",a.t("Delete task: ","Teendő törlése: ")+item.optString("title"),MainActivity.MUTED);
        remove.setOnClickListener(v->confirmDelete(a,id));row.addView(remove,new LinearLayout.LayoutParams(a.dp(40),a.dp(48)));
        row.setOnDragListener((view,event)->{
            if(!(event.getLocalState() instanceof Drag drag)||!parent.equals(drag.parent())||id.equals(drag.id()))return false;
            switch(event.getAction()){
                case DragEvent.ACTION_DRAG_STARTED:return true;
                case DragEvent.ACTION_DRAG_ENTERED:case DragEvent.ACTION_DRAG_LOCATION:
                    row.edge=event.getY()>row.getHeight()/2f?1:0;row.invalidate();int[] at=new int[2],scrollAt=new int[2];row.getLocationOnScreen(at);a.pageScroll.getLocationOnScreen(scrollAt);float y=at[1]+event.getY()-scrollAt[1];if(y<a.dp(40))a.pageScroll.scrollBy(0,-a.dp(12));else if(y>a.pageScroll.getHeight()-a.dp(40))a.pageScroll.scrollBy(0,a.dp(12));return true;
                case DragEvent.ACTION_DROP:
                    List<String> order=dropOrder(items,visible,drag.id(),id,event.getY()>row.getHeight()/2f);row.edge=-1;row.invalidate();TodoScreens.act(a,m->m.reorder(order),null);return true;
                case DragEvent.ACTION_DRAG_EXITED:case DragEvent.ACTION_DRAG_ENDED:row.edge=-1;row.invalidate();return true;
                default:return true;
            }
        });
    }
    static List<String> dropOrder(List<JSONObject> items,Set<String> visible,String from,String target,boolean after){
        String parent=null;for(JSONObject i:items)if(i.optString("id").equals(from))parent=i.optString("parent");if(parent==null)throw new IllegalArgumentException("Invalid drop");List<String> siblings=new ArrayList<>(),shown=new ArrayList<>();
        for(JSONObject item:items)if(item.optString("parent").equals(parent)){String id=item.optString("id");siblings.add(id);if(visible.contains(id))shown.add(id);}
        if(!shown.remove(from)||!shown.contains(target))throw new IllegalArgumentException("Invalid drop");shown.add(shown.indexOf(target)+(after?1:0),from);Iterator<String> moved=shown.iterator();List<String> result=new ArrayList<>();for(String id:siblings)result.add(visible.contains(id)?moved.next():id);return result;
    }
    static final InputFilter TITLE_LIMIT=(source,start,end,dest,from,to)->{
        int room=240-Character.codePointCount(dest,0,from)-Character.codePointCount(dest,to,dest.length());
        if(Character.codePointCount(source,start,end)<=room)return null;
        return room<=0?"":source.subSequence(start,Character.offsetByCodePoints(source,start,room));
    };
    static EditText editor(MainActivity a,String text){EditText e=new EditText(a);e.setTextColor(MainActivity.TEXT);e.setTextSize(16);e.setSingleLine();e.setFilters(new InputFilter[]{TITLE_LIMIT});e.setText(text);e.setImeOptions(EditorInfo.IME_ACTION_DONE);return e;}
    static void watch(EditText edit,java.util.function.Consumer<String> change){edit.addTextChangedListener(new TextWatcher(){public void beforeTextChanged(CharSequence s,int st,int c,int af){}public void onTextChanged(CharSequence s,int st,int before,int count){change.accept(s.toString());}public void afterTextChanged(Editable e){}});}
    static void dismissInput(MainActivity a){
        State state=a.todoInline;
        state.focusTarget=state.keyboardTarget="";
        state.cursor=-1;
        state.selectAll=false;
        if(a.pageScroll!=null && a.root.findFocus() instanceof EditText){
            a.getSystemService(InputMethodManager.class).hideSoftInputFromWindow(a.pageScroll.getWindowToken(),0);
            a.pageScroll.requestFocus();
        }
    }
    static void rememberFocus(MainActivity a){
        State state=a.todoInline;
        if(!state.focusTarget.isEmpty())return;
        View view=a.root==null?null:a.root.findFocus();
        if(view instanceof EditText edit && view.getTag() instanceof String tag && (tag.startsWith("add:")||tag.startsWith("rename:"))){
            state.focusTarget=tag;
            state.cursor=edit.getSelectionStart();
            state.selectAll=false;
        }
    }
    static void restoreFocus(MainActivity a,View list){
        State state=a.todoInline;
        String target=state.focusTarget;
        if(target.isEmpty())return;
        state.focusTarget="";
        View view=list.findViewWithTag(target);
        if(!(view instanceof EditText edit) || !edit.requestFocus()){
            if(target.equals(state.keyboardTarget))state.keyboardTarget="";
            return;
        }
        if(state.selectAll)edit.selectAll();
        else edit.setSelection(Math.min(edit.length(),state.cursor<0?edit.length():state.cursor));
        state.selectAll=false;
        state.cursor=-1;
        // A refresh restores the caret. Only a deliberate edit opens the keyboard.
        if(target.equals(state.keyboardTarget))edit.post(()->{
            if(edit.isAttachedToWindow() && target.equals(state.keyboardTarget)){
                state.keyboardTarget="";
                if(edit.hasFocus())a.getSystemService(InputMethodManager.class).showSoftInput(edit,InputMethodManager.SHOW_IMPLICIT);
            }
        });
    }
    static void composer(MainActivity a,LinearLayout list,String parent){State state=a.todoInline;LinearLayout row=new LinearLayout(a);row.setGravity(Gravity.CENTER_VERTICAL);row.setPadding(a.dp(parent.isEmpty()?0:18),a.dp(4),a.dp(8),a.dp(4));row.setTag("todo-add:"+parent);list.addView(row);
        EditText input=editor(a,parent.isEmpty()?a.todoDraft:state.additions.getOrDefault(parent,""));input.setHint(a.t(parent.isEmpty()?"Add task…":"Add subtask…",parent.isEmpty()?"Új teendő…":"Új részelem…"));input.setHintTextColor(MainActivity.MUTED);input.setContentDescription(a.t(parent.isEmpty()?"New task":"Add subtask",parent.isEmpty()?"Új teendő":"Részelem hozzáadása"));input.setBackgroundTintList(android.content.res.ColorStateList.valueOf(Color.rgb(46,59,66)));
        input.setTag("add:"+parent);input.setEnabled(!state.adding.contains(parent));Runnable add=()->{String text=input.getText().toString().trim();if(text.isEmpty()){state.openEditor("add:"+parent,false);restoreFocus(a,list);return;}if(!state.adding.add(parent))return;TodoScreens.act(a,m->m.add(text,parent),()->{state.adding.remove(parent);if(parent.isEmpty()){a.todoDraft="";a.getPreferences(0).edit().remove("todoDraft").apply();}else state.additions.remove(parent);});input.setEnabled(false);};
        ImageButton plus=icon(a,"plus",a.t("Add","Hozzáadás"),MainActivity.ACCENT);plus.setOnClickListener(v->add.run());row.addView(plus,new LinearLayout.LayoutParams(a.dp(40),a.dp(48)));row.addView(input,new LinearLayout.LayoutParams(0,-2,1));
        watch(input,text->{if(parent.isEmpty()){a.todoDraft=text;a.getPreferences(0).edit().putString("todoDraft",text).apply();}else state.additions.put(parent,text);});input.setOnEditorActionListener((v,action,event)->{if(action==EditorInfo.IME_ACTION_DONE){add.run();return true;}return false;});
    }
    static void saveRename(MainActivity a,String id,EditText edit){State s=a.todoInline;String text=edit.getText().toString().trim();if(text.isEmpty()){edit.setError(a.t("Enter a task","Adj meg egy teendőt"));return;}if(s.saving)return;s.saving=true;TodoScreens.act(a,m->m.rename(id,text),()->{s.saving=false;s.editing="";s.draft="";});edit.setEnabled(false);}
    static void openRename(MainActivity a,String id,String title){
        State state=a.todoInline;
        String target="rename:"+id;
        Runnable open=()->{
            state.editing=id;
            state.draft=title;
            state.openEditor(target,true);
            a.render();
        };
        if(state.editing.isEmpty() || state.editing.equals(id)){open.run();return;}
        if(state.saving)return;
        String previous=state.editing,text=state.draft.trim();
        if(text.isEmpty()){
            Toast.makeText(a,a.t("Enter a task","Adj meg egy teendőt"),Toast.LENGTH_SHORT).show();
            return;
        }
        state.saving=true;
        TodoScreens.act(a,m->m.rename(previous,text),()->{
            state.saving=false;
            if(target.equals(state.keyboardTarget))open.run();
        });
        state.keyboardTarget=target;
    }
    static void addFromWidget(MainActivity a){a.todoInline.parent="";a.todoInline.editing="";a.todoInline.openEditor("add:",false);a.showPage(7);}
    static void confirmDelete(MainActivity a,String id){
        dismissInput(a);
        new android.app.AlertDialog.Builder(a).setTitle(a.t("Delete task?","Törlöd a teendőt?")).setMessage(a.t("Its subtasks are also deleted. Completed history and past commitments are kept.","A részelemei is törlődnek. Az elvégzések és a korábbi vállalások megmaradnak az előzményekben.")).setNegativeButton(R.string.cancel,null).setPositiveButton(a.t("Delete","Törlés"),(d,w)->TodoScreens.act(a,m->m.delete(id),null)).show();
    }
    static void context(MainActivity a,View anchor,String id){dismissInput(a);PopupMenu menu=new PopupMenu(a,anchor);menu.getMenu().add(a.t("Move up","Mozgatás feljebb")).setOnMenuItemClickListener(x->{TodoScreens.act(a,m->m.move(id,-1),null);return true;});menu.getMenu().add(a.t("Move down","Mozgatás lejjebb")).setOnMenuItemClickListener(x->{TodoScreens.act(a,m->m.move(id,1),null);return true;});menu.getMenu().add(a.t("Delete","Törlés")).setOnMenuItemClickListener(x->{confirmDelete(a,id);return true;});menu.show();}
    static void options(MainActivity a,View anchor){dismissInput(a);PopupMenu menu=new PopupMenu(a,anchor);menu.getMenu().add(a.t("Home screen widget","Kezdőképernyős widget")).setOnMenuItemClickListener(x->{TodoWidget.pin(a);return true;});
        int[] widgets=TodoWidget.ids(a);
        for(int i=0;i<widgets.length;i++){
            int widget=widgets[i];String label=a.t("Widget background","Widget háttere")+(widgets.length>1?" · "+(i+1):"");
            menu.getMenu().add(label).setOnMenuItemClickListener(item->{a.startActivity(new Intent(a,TodoWidgetAppearance.class).putExtra(android.appwidget.AppWidgetManager.EXTRA_APPWIDGET_ID,widget));return true;});
        }
        menu.getMenu().add(a.t("Help","Súgó")).setOnMenuItemClickListener(x->{new android.app.AlertDialog.Builder(a).setTitle(a.t("Tasks","Teendők")).setMessage(a.t("Tap a title to edit it; Done on the keyboard saves. Use + beside a task for a subtask. Hold the dotted handle to drag tasks above or below their siblings. Tap the star to commit today. Hold a title for deletion and other actions. Every completed task and subtask appears in Statistics.","A címre koppintva helyben szerkesztheted; a billentyűzet Kész gombja menti. A sor + jelével adhatsz részelemet. A pontozott fogantyút nyomva tartva húzd a teendőt feljebb vagy lejjebb. A csillaggal mára vállalhatod. A címet hosszan nyomva éred el a törlést és más műveleteket. Minden elvégzett teendő és részelem bekerül a statisztikába.")).setPositiveButton(android.R.string.ok,null).show();return true;});menu.show();}
}
