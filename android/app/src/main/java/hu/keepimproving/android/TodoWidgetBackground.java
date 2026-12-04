package hu.keepimproving.android;

import android.content.*;
import android.graphics.*;
import android.net.Uri;
import android.os.Build;
import android.util.*;
import android.view.View;
import android.widget.RemoteViews;
import java.io.*;
import java.util.*;

/** Local widget decoration; only a bounded, metadata-free thumbnail reaches the host. */
final class TodoWidgetBackground {
    static final String[] PRESETS={"plain","forest","mountains","night","sunset"};
    static final LruCache<String,Bitmap> CACHE=new LruCache<>(4*1024*1024){@Override protected int sizeOf(String key,Bitmap value){return value.getAllocationByteCount();}};
    static final LruCache<String,Bitmap> RENDERED=new LruCache<>(4*1024*1024){@Override protected int sizeOf(String key,Bitmap value){return value.getAllocationByteCount();}};
    static SharedPreferences prefs(Context c){return c.getSharedPreferences("todo_widget_backgrounds",0);}
    static String key(int widget){return Integer.toString(widget);}
    static String selected(Context c,int widget){return prefs(c).getString(key(widget),"plain");}
    static String fingerprint(Context c){return new TreeMap<>(prefs(c).getAll()).toString();}
    static File photo(Context c,int widget){return new File(c.getFilesDir(),"widget-background-"+widget+".jpg");}
    static File draft(Context c,String token){if(token==null||!token.matches("[0-9a-f]{32}"))throw new IllegalArgumentException();return new File(c.getCacheDir(),"widget-picture-"+token+".jpg");}
    static int drawable(String preset){switch(preset){case "forest":return R.drawable.widget_bg_forest;case "mountains":return R.drawable.widget_bg_mountains;case "night":return R.drawable.widget_bg_night;case "sunset":return R.drawable.widget_bg_sunset;default:return R.drawable.dialog_background;}}
    static String label(Context c,String preset){switch(preset){case "forest":return PhoneLocale.text(c,"Forest","Erdő");case "mountains":return PhoneLocale.text(c,"Mountains","Hegyek");case "night":return PhoneLocale.text(c,"Night sky","Csillagos ég");case "sunset":return PhoneLocale.text(c,"Sunset","Naplemente");case "photo":return PhoneLocale.text(c,"My picture","Saját kép");default:return PhoneLocale.text(c,"Original","Alap");}}
    static Bitmap bitmap(File file){String path=file.getAbsolutePath();Bitmap cached=CACHE.get(path);if(cached!=null)return cached;
        // Read the small prepared JPEG without retaining a mapped/open file in the host bitmap.
        try(InputStream input=new AtomicFile(file).openRead();ByteArrayOutputStream bytes=new ByteArrayOutputStream()){
            byte[] buffer=new byte[8192];for(int n;(n=input.read(buffer))!=-1;){if(bytes.size()+n>4*1024*1024)return null;bytes.write(buffer,0,n);}byte[] data=bytes.toByteArray();Bitmap value=BitmapFactory.decodeByteArray(data,0,data.length);if(value!=null)CACHE.put(path,value);return value;
        }catch(IOException e){return null;}
    }
    static Bitmap rendered(Context c,int widget,String preset){
        android.os.Bundle options=android.appwidget.AppWidgetManager.getInstance(c).getAppWidgetOptions(widget);boolean landscape=c.getResources().getConfiguration().orientation==android.content.res.Configuration.ORIENTATION_LANDSCAPE;
        int width=options.getInt(landscape?android.appwidget.AppWidgetManager.OPTION_APPWIDGET_MAX_WIDTH:android.appwidget.AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH,260),height=options.getInt(landscape?android.appwidget.AppWidgetManager.OPTION_APPWIDGET_MIN_HEIGHT:android.appwidget.AppWidgetManager.OPTION_APPWIDGET_MAX_HEIGHT,268);width=Math.max(120,Math.min(1200,width));height=Math.max(100,Math.min(1600,height));
        String cacheKey=preset+":"+width+":"+height+("photo".equals(preset)?":"+widget+":"+prefs(c).getString(key(widget)+".revision",""):"");Bitmap ready=RENDERED.get(cacheKey);if(ready!=null)return ready;
        float density=Math.min(2f,640f/Math.max(width,height));int w=Math.max(1,Math.round(width*density)),h=Math.max(1,Math.round(height*density));boolean custom="photo".equals(preset);Bitmap source;
        if(custom){source=bitmap(photo(c,widget));if(source==null)return null;}else{
            source=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);Canvas scene=new Canvas(source);android.graphics.drawable.Drawable d=c.getDrawable(drawable(preset));float scale=Math.max(w/640f,h/960f);int sw=Math.round(640*scale),sh=Math.round(960*scale);d.setBounds((w-sw)/2,(h-sh)/2,(w+sw)/2,(h+sh)/2);d.draw(scene);
        }
        // Launcher hosts may draw RemoteViews in software, where clipToOutline is ignored.
        Bitmap result=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);Canvas canvas=new Canvas(result);Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);BitmapShader shader=new BitmapShader(source,Shader.TileMode.CLAMP,Shader.TileMode.CLAMP);float scale=Math.max((float)w/source.getWidth(),(float)h/source.getHeight());Matrix matrix=new Matrix();matrix.setScale(scale,scale);matrix.postTranslate((w-source.getWidth()*scale)/2,(h-source.getHeight()*scale)/2);shader.setLocalMatrix(matrix);paint.setShader(shader);RectF bounds=new RectF(0,0,w,h);float radius=20*density;canvas.drawRoundRect(bounds,radius,radius,paint);paint.setShader(null);paint.setColor(custom?0x990b1418:0x330b1418);canvas.drawRoundRect(bounds,radius,radius,paint);
        paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(density);paint.setColor(0xff2b3e44);bounds.inset(density/2,density/2);canvas.drawRoundRect(bounds,radius,radius,paint);if(!custom)source.recycle();RENDERED.put(cacheKey,result);return result;
    }
    static void apply(Context c,int widget,RemoteViews views){String preset=selected(c,widget);Bitmap image="plain".equals(preset)?null:rendered(c,widget,preset);boolean shown=image!=null;
        views.setViewVisibility(R.id.todo_backdrop,shown?View.VISIBLE:View.GONE);views.setViewVisibility(R.id.todo_scrim,View.GONE);if(shown)views.setImageViewBitmap(R.id.todo_backdrop,image);
    }
    static void save(Context c,int widget,String selected,File draft)throws IOException{
        if(!Arrays.asList(PRESETS).contains(selected)&&!"photo".equals(selected))throw new IllegalArgumentException();
        if("photo".equals(selected)){
            if(draft!=null&&draft.isFile()){
                AtomicFile target=new AtomicFile(photo(c,widget));FileOutputStream out=null;try{out=target.startWrite();try(InputStream in=new FileInputStream(draft)){byte[] buffer=new byte[8192];for(int count;(count=in.read(buffer))!=-1;)out.write(buffer,0,count);}target.finishWrite(out);}catch(IOException e){target.failWrite(out);throw e;}
                CACHE.remove(photo(c,widget).getAbsolutePath());
            }else if(!photo(c,widget).isFile())throw new IOException("Choose an image first");
        }
        if(!prefs(c).edit().putString(key(widget),selected).putString(key(widget)+".revision",UUID.randomUUID().toString()).commit())throw new IOException("Could not save appearance");
        RENDERED.evictAll();
    }
    static void delete(Context c,int widget){prefs(c).edit().remove(key(widget)).remove(key(widget)+".revision").apply();CACHE.remove(photo(c,widget).getAbsolutePath());RENDERED.evictAll();new AtomicFile(photo(c,widget)).delete();}
    static void importPhoto(Context c,Uri source,File destination)throws IOException{
        File raw=File.createTempFile("widget-source-",".img",c.getCacheDir());Bitmap decoded=null,flattened=null;
        try{
            try(InputStream in=c.getContentResolver().openInputStream(source);OutputStream out=new FileOutputStream(raw)){
                if(in==null)throw new IOException("Image unavailable");byte[] buffer=new byte[8192];long total=0;for(int count;(count=in.read(buffer))!=-1;){total+=count;if(total>20*1024*1024)throw new IOException("Image too large");out.write(buffer,0,count);}
            }
            if(Build.VERSION.SDK_INT>=28)decoded=ImageDecoder.decodeBitmap(ImageDecoder.createSource(java.nio.ByteBuffer.wrap(java.nio.file.Files.readAllBytes(raw.toPath()))),(decoder,info,s)->{
                int w=info.getSize().getWidth(),h=info.getSize().getHeight();checkSize(w,h);float ratio=Math.min(1f,640f/Math.max(w,h));decoder.setTargetSize(Math.max(1,Math.round(w*ratio)),Math.max(1,Math.round(h*ratio)));decoder.setAllocator(ImageDecoder.ALLOCATOR_SOFTWARE);
            });else{
                BitmapFactory.Options options=new BitmapFactory.Options();options.inJustDecodeBounds=true;BitmapFactory.decodeFile(raw.getPath(),options);checkSize(options.outWidth,options.outHeight);options.inSampleSize=1;while(Math.max(options.outWidth,options.outHeight)/options.inSampleSize>1280)options.inSampleSize*=2;options.inJustDecodeBounds=false;decoded=BitmapFactory.decodeFile(raw.getPath(),options);
                if(decoded==null)throw new IOException("Unsupported image");android.media.ExifInterface exif=new android.media.ExifInterface(raw.getPath());int orientation=exif.getAttributeInt(android.media.ExifInterface.TAG_ORIENTATION,1);Matrix matrix=new Matrix();switch(orientation){case 2:matrix.setScale(-1,1);break;case 3:matrix.setRotate(180);break;case 4:matrix.setScale(1,-1);break;case 5:matrix.setRotate(90);matrix.postScale(-1,1);break;case 6:matrix.setRotate(90);break;case 7:matrix.setRotate(90);matrix.postScale(1,-1);break;case 8:matrix.setRotate(270);break;default:break;}
                if(!matrix.isIdentity()){Bitmap oriented=Bitmap.createBitmap(decoded,0,0,decoded.getWidth(),decoded.getHeight(),matrix,true);if(oriented!=decoded)decoded.recycle();decoded=oriented;}
            }
            if(decoded==null)throw new IOException("Unsupported image");float scale=Math.min(1f,640f/Math.max(decoded.getWidth(),decoded.getHeight()));int w=Math.max(1,Math.round(decoded.getWidth()*scale)),h=Math.max(1,Math.round(decoded.getHeight()*scale));flattened=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);Canvas canvas=new Canvas(flattened);canvas.drawColor(0xff0f171a);canvas.drawBitmap(decoded,null,new Rect(0,0,w,h),new Paint(Paint.FILTER_BITMAP_FLAG));
            AtomicFile target=new AtomicFile(destination);FileOutputStream out=null;try{out=target.startWrite();if(!flattened.compress(Bitmap.CompressFormat.JPEG,88,out))throw new IOException("Could not prepare image");target.finishWrite(out);}catch(IOException e){target.failWrite(out);throw e;}
            CACHE.remove(destination.getAbsolutePath());
        }catch(IllegalArgumentException e){throw new IOException("Unsupported image",e);}finally{if(decoded!=null)decoded.recycle();if(flattened!=null)flattened.recycle();raw.delete();}
    }
    static void checkSize(int width,int height){if(width<=0||height<=0||(long)width*height>80000000)throw new IllegalArgumentException("Unsupported image size");}
}
