package hu.keepimproving.android;

import android.app.Activity;
import android.appwidget.AppWidgetManager;
import android.content.*;
import android.graphics.*;
import android.graphics.drawable.*;
import android.os.Bundle;
import android.view.*;
import android.widget.*;
import java.io.File;
import java.util.UUID;

/** Preview and choose the appearance without opening the main application. */
public final class TodoWidgetAppearance extends Activity {
    static final int PICK=17;
    static final class State {String preset="plain",token=UUID.randomUUID().toString().replace("-","");boolean busy,failed,saved,abandoned;TodoWidgetAppearance activity;}
    State state;int widget;Button save,picture;LinearLayout body;
    @Override protected void attachBaseContext(Context base){super.attachBaseContext(PhoneLocale.context(base));}
    int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    String t(String en,String hu){return PhoneLocale.text(this,en,hu);}
    File draft(){return TodoWidgetBackground.draft(this,state.token);}
    @Override public void onCreate(Bundle saved){super.onCreate(saved);widget=getIntent().getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID,0);state=(State)getLastNonConfigurationInstance();if(state==null){state=new State();state.preset=saved==null?TodoWidgetBackground.selected(this,widget):saved.getString("preset","plain");if(saved!=null)state.token=saved.getString("token",state.token);}state.activity=this;if(state.saved){finish();return;}setFinishOnTouchOutside(false);render();}
    @Override public Object onRetainNonConfigurationInstance(){return state;}
    @Override protected void onSaveInstanceState(Bundle out){out.putString("preset",state.preset);out.putString("token",state.token);super.onSaveInstanceState(out);}
    @Override protected void onDestroy(){if(state.activity==this)state.activity=null;if(isFinishing()){state.abandoned=true;if(!state.busy)discard(this,state);}super.onDestroy();}
    static void discard(Context c,State s){File file=TodoWidgetBackground.draft(c,s.token);TodoWidgetBackground.CACHE.remove(file.getAbsolutePath());new android.util.AtomicFile(file).delete();}
    GradientDrawable background(int color,boolean selected){GradientDrawable d=new GradientDrawable();d.setColor(color);d.setCornerRadius(dp(12));d.setStroke(dp(selected?2:1),selected?0xff7de5bf:0xff2b3e44);return d;}
    Button button(String label,Runnable click){Button b=new Button(this);b.setText(label);b.setAllCaps(false);b.setTextColor(0xff7de5bf);b.setMinHeight(dp(44));b.setBackground(new RippleDrawable(android.content.res.ColorStateList.valueOf(0x327de5bf),background(0xff203036,false),null));b.setOnClickListener(v->click.run());return b;}
    void render(){if(state.saved){Toast.makeText(this,t("Background saved.","Háttér mentve."),Toast.LENGTH_SHORT).show();finish();return;}
        ScrollView scroll=new ScrollView(this);body=new LinearLayout(this);body.setOrientation(LinearLayout.VERTICAL);body.setPadding(dp(16),dp(14),dp(16),dp(12));scroll.addView(body);
        TextView heading=new TextView(this);heading.setText(t("Widget background","Widget háttere"));heading.setTextSize(20);heading.setTextColor(0xff7de5bf);body.addView(heading);
        String[] choices={"plain","forest","mountains","night","sunset","photo"};
        for(int row=0;row<3;row++){LinearLayout pair=new LinearLayout(this);for(int col=0;col<2;col++){
            String preset=choices[row*2+col];LinearLayout tile=new LinearLayout(this);tile.setOrientation(LinearLayout.VERTICAL);tile.setPadding(dp(3),dp(3),dp(3),dp(3));tile.setBackground(background(0xff192328,preset.equals(state.preset)));tile.setContentDescription(TodoWidgetBackground.label(this,preset));tile.setSelected(preset.equals(state.preset));
            ImageView image=new ImageView(this);image.setScaleType(ImageView.ScaleType.CENTER_CROP);image.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
            if("photo".equals(preset)){File file=draft().isFile()?draft():TodoWidgetBackground.photo(this,widget);Bitmap bitmap=TodoWidgetBackground.bitmap(file);if(bitmap!=null)image.setImageBitmap(bitmap);else{image.setImageDrawable(new PhoneIcons("plus",0xff7de5bf));image.setScaleType(ImageView.ScaleType.CENTER);}}else image.setImageResource(TodoWidgetBackground.drawable(preset));
            tile.addView(image,new LinearLayout.LayoutParams(-1,dp(64)));TextView label=new TextView(this);label.setText(TodoWidgetBackground.label(this,preset));label.setTextSize(13);label.setTextColor(preset.equals(state.preset)?0xff7de5bf:0xffedf4f2);label.setGravity(Gravity.CENTER);tile.addView(label,new LinearLayout.LayoutParams(-1,dp(26)));
            LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,-2,1);p.setMargins(col==0?0:dp(6),dp(8),0,0);pair.addView(tile,p);tile.setEnabled(!state.busy);tile.setOnClickListener(v->{if("photo".equals(preset)&&!draft().isFile()&&!TodoWidgetBackground.photo(this,widget).isFile())pick();else{state.preset=preset;state.failed=false;render();}});
        }body.addView(pair);}
        picture=button(t("Choose a picture…","Kép választása…"),this::pick);picture.setEnabled(!state.busy);LinearLayout.LayoutParams pickParams=new LinearLayout.LayoutParams(-1,dp(44));pickParams.topMargin=dp(8);body.addView(picture,pickParams);
        if(state.failed){TextView error=new TextView(this);error.setText(t("Could not use this background. Try another picture (up to 20 MB), or try saving again.","Nem sikerült beállítani a hátteret. Válassz másik képet (legfeljebb 20 MB), vagy próbáld újra a mentést."));error.setTextSize(13);error.setTextColor(0xffffab9c);body.addView(error);}
        LinearLayout actions=new LinearLayout(this);actions.setGravity(Gravity.END);Button cancel=button(t("Cancel","Mégse"),this::finish);cancel.setEnabled(!state.busy);save=button(state.busy?t("Working…","Folyamatban…"):t("Save","Mentés"),this::save);save.setEnabled(!state.busy);for(Button b:new Button[]{cancel,save}){LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-2,dp(44));p.leftMargin=dp(8);p.topMargin=dp(10);actions.addView(b,p);}body.addView(actions);setContentView(scroll);
        getWindow().setLayout(Math.min(dp(360),getResources().getDisplayMetrics().widthPixels-dp(32)),WindowManager.LayoutParams.WRAP_CONTENT);
    }
    void pick(){if(state.busy)return;Intent intent=new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("image/*").addCategory(Intent.CATEGORY_OPENABLE);try{startActivityForResult(intent,PICK);}catch(Exception e){state.failed=true;render();}}
    @Override protected void onActivityResult(int request,int result,Intent data){super.onActivityResult(request,result,data);if(request!=PICK||result!=RESULT_OK||data==null||data.getData()==null)return;
        State work=state;Context app=getApplicationContext();android.net.Uri source=data.getData();work.busy=true;work.failed=false;render();
        CollectionJob.WORK.execute(()->{boolean okay=false;try{TodoWidgetBackground.importPhoto(app,source,TodoWidgetBackground.draft(app,work.token));okay=true;}catch(Exception ignored){}final boolean success=okay;new android.os.Handler(android.os.Looper.getMainLooper()).post(()->{work.busy=false;work.failed=!success;if(success)work.preset="photo";if(work.abandoned)discard(app,work);else if(work.activity!=null)work.activity.render();});});
    }
    void save(){if(state.busy)return;State work=state;Context app=getApplicationContext();int id=widget;work.busy=true;work.failed=false;render();
        CollectionJob.WORK.execute(()->{boolean okay=false;try{TodoWidgetBackground.save(app,id,work.preset,TodoWidgetBackground.draft(app,work.token));TodoWidget.update(app,true);okay=true;}catch(Exception ignored){}final boolean success=okay;new android.os.Handler(android.os.Looper.getMainLooper()).post(()->{work.busy=false;work.failed=!success;work.saved=success;if(work.abandoned)discard(app,work);else if(work.activity!=null)work.activity.render();});});
    }
}
