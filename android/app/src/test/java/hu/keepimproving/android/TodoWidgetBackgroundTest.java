package hu.keepimproving.android;

import android.app.Activity;
import android.appwidget.AppWidgetManager;
import android.content.*;
import android.graphics.*;
import android.net.Uri;
import android.view.*;
import android.widget.*;
import org.junit.*;
import org.junit.runner.RunWith;
import org.robolectric.*;
import org.robolectric.annotation.*;
import java.io.*;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class)
@Config(sdk=35)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
public class TodoWidgetBackgroundTest {
    Context context;
    @Before public void setup(){context=RuntimeEnvironment.getApplication();TodoWidgetBackground.CACHE.evictAll();TodoWidgetBackground.RENDERED.evictAll();}
    @After public void close()throws Exception{TodoWidgetTest.settle();TodoWidgetBackground.CACHE.evictAll();TodoWidgetBackground.RENDERED.evictAll();}
    File image()throws Exception{File file=new File(context.getCacheDir(),"source.png");Bitmap b=Bitmap.createBitmap(1600,900,Bitmap.Config.ARGB_8888);Canvas canvas=new Canvas(b);Paint paint=new Paint();paint.setShader(new LinearGradient(0,0,1600,900,0xffddaa88,0xff306060,Shader.TileMode.CLAMP));canvas.drawRect(0,0,1600,900,paint);try(var out=new FileOutputStream(file)){b.compress(Bitmap.CompressFormat.PNG,100,out);}b.recycle();return file;}
    @Test public void customImageIsBoundedPrivateAndOnlyAppliedOnSave()throws Exception{
        File draft=TodoWidgetBackground.draft(context,"a".repeat(32));TodoWidgetBackground.importPhoto(context,Uri.fromFile(image()),draft);
        Bitmap bitmap=BitmapFactory.decodeFile(draft.getPath());assertEquals(640,bitmap.getWidth());assertEquals(360,bitmap.getHeight());bitmap.recycle();assertEquals("plain",TodoWidgetBackground.selected(context,41));assertFalse(TodoWidgetBackground.photo(context,41).exists());
        TodoWidgetBackground.save(context,41,"photo",draft);assertTrue(TodoWidgetBackground.photo(context,41).isFile());assertEquals("photo",TodoWidgetBackground.selected(context,41));assertEquals("plain",TodoWidgetBackground.selected(context,42));
        RemoteViews views=new RemoteViews(context.getPackageName(),R.layout.todo_widget);TodoWidgetBackground.apply(context,41,views);View applied=views.apply(new ContextThemeWrapper(context,R.style.AppTheme),null);assertEquals(View.VISIBLE,applied.findViewById(R.id.todo_backdrop).getVisibility());
        Bitmap rounded=TodoWidgetBackground.rendered(context,41,"photo");assertEquals(0,Color.alpha(rounded.getPixel(0,0)));assertEquals(255,Color.alpha(rounded.getPixel(rounded.getWidth()/2,rounded.getHeight()/2)));assertSame(rounded,TodoWidgetBackground.rendered(context,41,"photo"));
        TodoWidgetBackground.save(context,41,"forest",null);assertTrue(TodoWidgetBackground.photo(context,41).exists());TodoWidgetBackground.delete(context,41);assertFalse(TodoWidgetBackground.photo(context,41).exists());assertEquals("plain",TodoWidgetBackground.selected(context,41));
    }
    @Test public void invalidImageKeepsThePreviouslyChosenBackground()throws Exception{
        TodoWidgetBackground.save(context,41,"night",null);File invalid=new File(context.getCacheDir(),"not-an-image");try(var out=new FileOutputStream(invalid)){out.write(new byte[]{1,2,3});}
        assertThrows(IOException.class,()->TodoWidgetBackground.importPhoto(context,Uri.fromFile(invalid),TodoWidgetBackground.draft(context,"b".repeat(32))));assertEquals("night",TodoWidgetBackground.selected(context,41));assertFalse(TodoWidgetBackground.photo(context,41).exists());
    }
    @Test public void pickerCancellationDraftRotationAndSaveStayOutsideMainActivity()throws Exception{
        Intent intent=new Intent(context,TodoWidgetAppearance.class).putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID,41);
        try(var c=Robolectric.buildActivity(TodoWidgetAppearance.class,intent).setup()){
            var a=c.get();assertTrue(a.getWindow().isFloating());a.pick();Intent launched=Shadows.shadowOf(a).getNextStartedActivityForResult().intent;assertEquals(Intent.ACTION_OPEN_DOCUMENT,launched.getAction());assertEquals("image/*",launched.getType());
            a.onActivityResult(TodoWidgetAppearance.PICK,Activity.RESULT_CANCELED,null);assertEquals("plain",a.state.preset);
            a.onActivityResult(TodoWidgetAppearance.PICK,Activity.RESULT_OK,new Intent().setData(Uri.fromFile(image())));TodoWidgetTest.settle();assertEquals("photo",a.state.preset);c.recreate();a=c.get();assertEquals("photo",a.state.preset);assertEquals("plain",TodoWidgetBackground.selected(context,41));a.save();TodoWidgetTest.settle();assertTrue(a.isFinishing());assertEquals("photo",TodoWidgetBackground.selected(context,41));
        }
        try(var c=Robolectric.buildActivity(TodoWidgetAppearance.class,intent).setup()){
            var a=c.get();a.state.preset="sunset";a.finish();assertEquals("photo",TodoWidgetBackground.selected(context,41));
        }
    }
    @Test public void renderBackgroundsAndPickerInBothLanguages()throws Exception{
        try(PhoneStore s=new PhoneStore(context)){PhoneTodos m=new PhoneTodos(s,"");String root=m.add("Mai terv / Today's plan","");m.add("Első lépés / First step",root);m.add("Bevásárlás / Shopping","");m.add("Edzés / Workout","");m.add("Olvasás / Reading","");m.promise(root,true,m.today());}
        File draft=TodoWidgetBackground.draft(context,"c".repeat(32));TodoWidgetBackground.importPhoto(context,Uri.fromFile(image()),draft);
        for(String lang:new String[]{"hu","en"}){
            context.getSharedPreferences("ui",0).edit().putString("language",lang).commit();Context themed=new ContextThemeWrapper(PhoneLocale.context(context),R.style.AppTheme);
            for(String preset:new String[]{"plain","forest","mountains","night","sunset","photo"}){
                TodoWidgetBackground.save(context,41,preset,draft);RemoteViews remote=new RemoteViews(context.getPackageName(),R.layout.todo_widget);TodoWidgetBackground.apply(context,41,remote);View frame=remote.apply(themed,null);LinearLayout list=frame.findViewById(R.id.todo_surface);list.removeView(list.findViewById(R.id.todo_list));list.removeView(list.findViewById(R.id.todo_empty));
                var factory=new TodoWidgetService.Factory(context,41);factory.onCreate();for(int n=0;n<factory.getCount();n++)list.addView(factory.getViewAt(n).apply(themed,list));TodoWidgetTest.capture(frame,lang.equals("hu")?260:220,268,"widget-bg-"+preset+"-"+lang);
            }
            try(var c=Robolectric.buildActivity(TodoWidgetAppearance.class,new Intent(context,TodoWidgetAppearance.class).putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID,41)).setup()){
                TodoWidgetTest.capture(c.get().getWindow().getDecorView(),lang.equals("hu")?340:300,500,"widget-appearance-"+lang);
            }
        }
    }
}
