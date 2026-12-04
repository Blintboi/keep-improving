package hu.keepimproving.android;

import android.accessibilityservice.AccessibilityService;
import android.app.KeyguardManager;
import android.content.BroadcastReceiver;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.provider.Settings;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import java.net.IDN;
import java.net.URI;
import java.util.List;
import java.util.Locale;
import java.util.regex.Pattern;

/** Separate, opt-in sensor. Reads only the visible, non-editing Brave omnibox. */
public final class BraveSiteService extends AccessibilityService {
    private static final String BRAVE="com.brave.browser";
    private static final long HEARTBEAT=5_000L;
    private static final String[] URL_IDS={BRAVE+":id/url_bar",BRAVE+"_default:id/url_bar"};
    private static final Pattern AUTHORITY=Pattern.compile("^(\\[::1\\]|[^\\[\\]:@%]+)(?::([0-9]{1,5}))?$");
    private static final Pattern LABEL=Pattern.compile("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?");
    private final Handler handler=new Handler(Looper.getMainLooper());
    private final Runnable probe=this::probe;
    private final Runnable heartbeat=this::probe;
    enum Window { OTHER, BRAVE, SYSTEM_PANEL }
    private static volatile Window window=Window.OTHER;
    private boolean sawAddress, panelFromBrave;

    // Package identity only; never inspect notification shade contents.
    static Window window() {return window;}
    private boolean registered, probePending;
    private long lastProbeUptime;
    private final BroadcastReceiver screen=new BroadcastReceiver() {
        @Override public void onReceive(Context context,Intent intent) {
            if(Intent.ACTION_SCREEN_OFF.equals(intent.getAction())) stopObservation();
            else schedule();
        }
    };

    static boolean enabled(Context context) {
        ComponentName target=new ComponentName(context,BraveSiteService.class);
        String enabled=Settings.Secure.getString(context.getContentResolver(),Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES);
        if(enabled==null)return false;
        for(String name:enabled.split(":"))if(target.equals(ComponentName.unflattenFromString(name)))return true;
        return false;
    }

    @Override protected void onServiceConnected() {
        super.onServiceConnected();
        if(!registered) {
            IntentFilter filter=new IntentFilter(Intent.ACTION_SCREEN_OFF);
            filter.addAction(Intent.ACTION_SCREEN_ON);filter.addAction(Intent.ACTION_USER_PRESENT);
            if(Build.VERSION.SDK_INT>=33)registerReceiver(screen,filter,Context.RECEIVER_NOT_EXPORTED);
            else registerReceiver(screen,filter);
            registered=true;
        }
        schedule();
    }

    @Override public void onAccessibilityEvent(AccessibilityEvent event) {
        int kind=event.getEventType();
        if(kind==AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED||kind==AccessibilityEvent.TYPE_WINDOWS_CHANGED
            ||kind==AccessibilityEvent.TYPE_VIEW_FOCUSED&&BRAVE.contentEquals(packageOf(event)))schedule();
        else if(BRAVE.contentEquals(packageOf(event))&&android.os.SystemClock.uptimeMillis()-lastProbeUptime>=500)schedule();
    }

    private static CharSequence packageOf(AccessibilityEvent event) {
        return event.getPackageName()==null?"":event.getPackageName();
    }

    private void schedule() {
        if(probePending)return;
        probePending=true;handler.postDelayed(probe,150);
    }

    private boolean interactive() {
        return getSystemService(PowerManager.class).isInteractive()
            &&!getSystemService(KeyguardManager.class).isKeyguardLocked();
    }

    private void probe() {
        probePending=false;
        lastProbeUptime=android.os.SystemClock.uptimeMillis();
        handler.removeCallbacks(probe);
        handler.removeCallbacks(heartbeat);
        if(!interactive()){stopObservation();return;}
        boolean retry=false,covered=false;
        String observed="";
        AccessibilityNodeInfo root=null;
        try {
            root=getRootInActiveWindow();
            CharSequence pkg=root==null?null:root.getPackageName();
            if(pkg!=null) {
                Window previous=window;
                window=BRAVE.contentEquals(pkg)?Window.BRAVE
                    :"com.android.systemui".contentEquals(pkg)?Window.SYSTEM_PANEL:Window.OTHER;
                if(window==Window.SYSTEM_PANEL)panelFromBrave|=sawAddress;
                else panelFromBrave=false;
                if(previous==Window.SYSTEM_PANEL&&window==Window.OTHER)
                    CollectionJob.WORK.execute(()->{
                        if(!ShieldService.connected())PhoneRuntime.refresh(this,false);
                        PhoneRuntime.changed(this);
                    });
            }
            if(window==Window.SYSTEM_PANEL&&panelFromBrave) {
                // Some Android builds omit the app foreground event when the shade closes.
                retry=true;
            } else if((pkg==null||getPackageName().contentEquals(pkg)||BRAVE.contentEquals(pkg))
                &&BRAVE.equals(ShieldService.coveredPackage())&&BRAVE.equals(ShieldService.foregroundPackage())) {
                // The budget ledger excludes covered time; a shield still needs its host identity.
                retry=true;covered=true;
            } else if(pkg!=null&&BRAVE.contentEquals(pkg)) {
                retry=true;
                observed=omnibox(root);
            } else if(root==null) {
                // A transient window gap is not evidence that the old page is still visible.
                retry=sawAddress||panelFromBrave;
            }
        } catch(RuntimeException ignored) {
            // Accessibility nodes may become stale while a tab or window is changing.
            retry=true;
            observed="";
        } finally {
            if(root!=null)root.recycle();
        }
        if(covered)publishCovered();else publish(observed);
        if(retry)handler.postDelayed(heartbeat,HEARTBEAT);
    }

    private static String omnibox(AccessibilityNodeInfo root) {
        for(String id:URL_IDS) {
            List<AccessibilityNodeInfo> nodes=root.findAccessibilityNodeInfosByViewId(id);
            if(nodes==null)continue;
            String candidate="";
            try {
                for(AccessibilityNodeInfo node:nodes) {
                    if(!node.isVisibleToUser()||!id.equals(node.getViewIdResourceName())
                        ||node.getPackageName()==null||!BRAVE.contentEquals(node.getPackageName()))continue;
                    if(node.isFocused())return ""; // Neither suggestions nor typed addresses are committed sites.
                    String host=host(node.getText());
                    if(!host.isEmpty()) {
                        if(!candidate.isEmpty()&&!candidate.equals(host))return "";
                        candidate=host;
                    }
                }
            } finally {for(AccessibilityNodeInfo node:nodes)node.recycle();}
            if(!candidate.isEmpty())return candidate;
        }
        return "";
    }

    private void publish(String host) {
        if(host.isEmpty()&&!sawAddress)return;
        sawAddress=!host.isEmpty();
        Context app=getApplicationContext();
        long now=System.currentTimeMillis();
        CollectionJob.WORK.execute(()->BraveSiteTracker.observe(app,host,now));
    }

    private void publishCovered() {
        if(!sawAddress)return;
        Context app=getApplicationContext();
        long now=System.currentTimeMillis();
        CollectionJob.WORK.execute(()->{
            // The UI thread never retains even the previous unconfigured domain. Look up only
            // the tracker’s already filtered identity on the same worker as observations.
            String host;
            try(PhoneStore store=new PhoneStore(app)){host=BraveSiteTracker.current(store,now);}
            BraveSiteTracker.observe(app,host,now);
        });
    }

    private void stopObservation() {
        window=Window.OTHER;panelFromBrave=false;
        probePending=false;
        handler.removeCallbacks(probe);
        handler.removeCallbacks(heartbeat);
        publish("");
    }

    @Override public void onInterrupt(){stopObservation();}
    @Override public boolean onUnbind(Intent intent){stopObservation();return super.onUnbind(intent);}
    @Override public void onDestroy(){
        stopObservation();
        if(registered){unregisterReceiver(screen);registered=false;}
        super.onDestroy();
    }

    /** Return a canonical domain (or explicitly configured local endpoint), never a full URL. */
    static String host(CharSequence text) {
        if(text==null||text.length()>2048)return "";
        String raw=text.toString().trim();
        if(raw.isEmpty()||raw.startsWith("/")||raw.indexOf('\\')>=0)return "";
        boolean explicit=raw.contains("://");
        try {
            URI uri=new URI(explicit?raw:"https://"+raw);
            String scheme=uri.getScheme().toLowerCase(Locale.ROOT);
            if(!scheme.equals("https")&&!scheme.equals("http"))return "";
            String authority=uri.getRawAuthority();
            if(authority==null)return "";
            var parts=AUTHORITY.matcher(authority);
            if(!parts.matches())return "";
            int port=parts.group(2)==null?(explicit&&scheme.equals("https")?443:80):Integer.parseInt(parts.group(2));
            if(port<1||port>65535)return "";
            String domain=parts.group(1).toLowerCase(Locale.ROOT);
            if(domain.endsWith("."))domain=domain.substring(0,domain.length()-1);
            if(domain.equals("localhost")||domain.equals("127.0.0.1")||domain.equals("[::1]"))return "127.0.0.1:"+port;
            domain=IDN.toASCII(domain,IDN.USE_STD3_ASCII_RULES).toLowerCase(Locale.ROOT);
            if(domain.length()>253||!domain.contains(".")||domain.matches("[0-9.]+"))return "";
            for(String suffix:new String[]{".local",".localhost",".internal",".test",".invalid"})if(domain.endsWith(suffix))return "";
            for(String label:domain.split("\\.",-1))if(!LABEL.matcher(label).matches())return "";
            return domain;
        } catch(Exception ignored) {return "";}
    }
}
