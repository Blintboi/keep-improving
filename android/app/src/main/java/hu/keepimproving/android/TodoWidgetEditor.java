package hu.keepimproving.android;

import android.app.Activity;
import android.content.*;
import android.graphics.Color;
import android.os.Bundle;
import android.text.InputFilter;
import android.view.*;
import android.view.inputmethod.EditorInfo;
import android.widget.*;

/** A floating text field over the launcher, with a separate, non-recents task. */
public final class TodoWidgetEditor extends Activity {
    EditText title; TextView error; Button save,cancel;
    static final class SaveState {boolean saving,done,failed;TodoWidgetEditor activity;}
    SaveState pending;
    String operation,id;
    @Override protected void attachBaseContext(Context base){super.attachBaseContext(PhoneLocale.context(base));}
    String t(String en,String hu){return PhoneLocale.text(this,en,hu);}
    int dp(int value){return Math.round(value*getResources().getDisplayMetrics().density);}
    Button button(String label){
        Button b=new Button(this);b.setText(label);b.setAllCaps(false);b.setTextColor(Color.rgb(125,229,191));b.setMinHeight(dp(48));b.setPadding(dp(14),dp(8),dp(14),dp(8));
        android.graphics.drawable.GradientDrawable shape=new android.graphics.drawable.GradientDrawable();shape.setColor(Color.rgb(32,48,54));shape.setCornerRadius(dp(16));shape.setStroke(dp(1),Color.rgb(43,62,68));
        b.setBackground(new android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(Color.argb(50,125,229,191)),shape,null));
        LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-2,dp(48));p.leftMargin=dp(8);p.topMargin=dp(8);b.setLayoutParams(p);return b;
    }
    @Override public void onCreate(Bundle state){super.onCreate(state);
        pending=(SaveState)getLastNonConfigurationInstance();if(pending==null)pending=new SaveState();pending.activity=this;
        if(pending.done){finish();return;}
        operation=getIntent().getStringExtra("operation");id=getIntent().getStringExtra("todo");
        if(!TodoWidgetActions.editor(operation)){finish();return;}
        String initial="",parent="";
        try(PhoneStore s=new PhoneStore(this)){
            PhoneTodos m=TodoWidgetActions.model(this,s,getIntent());
            if("rename".equals(operation))initial=m.require(id).optString("title");
            if("child".equals(operation)){var item=m.require(id);if(!item.optString("parent").isEmpty())throw new IllegalArgumentException();parent=item.optString("title");}
        }catch(Exception e){Toast.makeText(this,t("This task is no longer available. Try again from the refreshed widget.","Ez a teendő már nem érhető el. Próbáld újra a frissült widgetből."),Toast.LENGTH_LONG).show();TodoWidget.update(this,true);finish();return;}
        LinearLayout box=new LinearLayout(this);box.setOrientation(LinearLayout.VERTICAL);box.setPadding(dp(20),dp(16),dp(20),dp(12));
        TextView heading=new TextView(this);heading.setText("rename".equals(operation)?t("Rename task","Teendő átnevezése"):"child".equals(operation)?t("New subtask","Új részelem"):t("New task","Új teendő"));heading.setTextColor(Color.rgb(125,229,191));heading.setTextSize(20);box.addView(heading);
        if(!parent.isEmpty()){TextView label=new TextView(this);label.setText(parent);label.setMaxLines(2);label.setTextSize(14);label.setPadding(0,dp(8),0,0);box.addView(label);}
        title=new EditText(this);title.setId(R.id.todo_editor_title);title.setSingleLine(true);title.setTextSize(17);title.setHint(t("What needs doing?","Mi a teendő?"));title.setContentDescription(title.getHint());title.setFilters(new InputFilter[]{TodoList.TITLE_LIMIT});title.setImeOptions(EditorInfo.IME_ACTION_DONE);title.setText(state==null?initial:state.getString("draft",initial));box.addView(title,new LinearLayout.LayoutParams(-1,dp(64)));
        error=new TextView(this);error.setTextColor(Color.rgb(255,171,156));error.setVisibility(View.GONE);box.addView(error);
        LinearLayout buttons=new LinearLayout(this);buttons.setGravity(Gravity.END);cancel=button(t("Cancel","Mégse"));cancel.setOnClickListener(v->finish());buttons.addView(cancel);
        save=button(t("Save","Mentés"));save.setId(R.id.todo_editor_save);save.setOnClickListener(v->save());buttons.addView(save);box.addView(buttons);setContentView(box);
        getWindow().setLayout(Math.min(dp(420),getResources().getDisplayMetrics().widthPixels-dp(32)),WindowManager.LayoutParams.WRAP_CONTENT);
        getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE|WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE);
        setFinishOnTouchOutside(false);title.requestFocus();if(state==null&&"rename".equals(operation))title.selectAll();else title.setSelection(title.length());
        title.setOnEditorActionListener((v,action,event)->{if(action==EditorInfo.IME_ACTION_DONE){save();return true;}return false;});
        showSaveState();
    }
    @Override public Object onRetainNonConfigurationInstance(){return pending;}
    @Override protected void onDestroy(){if(pending!=null&&pending.activity==this)pending.activity=null;super.onDestroy();}
    @Override protected void onSaveInstanceState(Bundle state){if(title!=null)state.putString("draft",title.getText().toString());super.onSaveInstanceState(state);}
    void showSaveState(){
        if(pending.done){Toast.makeText(this,t("Saved.","Mentve."),Toast.LENGTH_SHORT).show();finish();return;}
        save.setEnabled(!pending.saving);cancel.setEnabled(!pending.saving);title.setEnabled(!pending.saving);save.setText(pending.saving?t("Saving…","Mentés…"):t("Save","Mentés"));
        error.setVisibility(pending.failed?View.VISIBLE:View.GONE);
        if(pending.failed)error.setText(t("Could not save. Your text is kept; try again or cancel.","Nem sikerült menteni. A szöveg megmaradt; próbáld újra, vagy válaszd a Mégse gombot."));
    }
    void save(){if(pending.saving)return;String value=title.getText().toString().trim();if(!PhoneTodos.title(value)){error.setText(t("Enter a task name.","Írd be a teendő nevét."));error.setVisibility(View.VISIBLE);return;}
        SaveState work=pending;work.saving=true;work.failed=false;showSaveState();
        Context app=getApplicationContext();Intent command=new Intent(getIntent());String op=operation,task=id;
        CollectionJob.WORK.execute(()->{boolean success=false;try(PhoneStore s=new PhoneStore(app)){
            PhoneTodos m=TodoWidgetActions.model(app,s,command);
            if("rename".equals(op))m.rename(task,value);else m.add(value,"child".equals(op)?task:"");
            TodoWidgetActions.changed(app,s);success=true;
        }catch(Exception ignored){}final boolean saved=success;
            new android.os.Handler(android.os.Looper.getMainLooper()).post(()->{work.saving=false;work.done=saved;work.failed=!saved;if(work.activity!=null)work.activity.showSaveState();});
        });
    }
}
