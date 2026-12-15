package hu.keepimproving.android;

import android.accessibilityservice.AccessibilityService;
import android.app.KeyguardManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.accessibility.AccessibilityWindowInfo;
import java.net.IDN;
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
    private static volatile java.lang.ref.WeakReference<BraveSiteService> current=new java.lang.ref.WeakReference<>(null);
    static boolean connected(){return current.get()!=null;}
    static boolean checkWindowSoon(){var s=current.get();if(s==null)return false;s.schedule();return true;}

    // Package identity only; never inspect notification shade contents.
    static Window window() {return window;}
    private boolean registered, probePending;
    private long lastProbeUptime,probeAt,braveTransitionUntil;
    private final BroadcastReceiver screen=new BroadcastReceiver() {
        @Override public void onReceive(Context context,Intent intent) {
            if(Intent.ACTION_SCREEN_OFF.equals(intent.getAction())) stopObservation();
            else schedule();
        }
    };

    static boolean enabled(Context context) {
        return ProtectionHealth.enabled(context,BraveSiteService.class);
    }

    @Override protected void onServiceConnected() {
        super.onServiceConnected();current=new java.lang.ref.WeakReference<>(this);
        ShieldService.refreshSoon();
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
        if(BRAVE.contentEquals(packageOf(event))&&(kind==AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED||kind==AccessibilityEvent.TYPE_VIEW_FOCUSED)){
            braveTransitionUntil=android.os.SystemClock.uptimeMillis()+1200;
            schedule(0);
        }else if(kind==AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED||kind==AccessibilityEvent.TYPE_WINDOWS_CHANGED)schedule();
        else if(BRAVE.contentEquals(packageOf(event))) {
            long sinceProbe=android.os.SystemClock.uptimeMillis()-lastProbeUptime;
            schedule(Math.max(150,500-sinceProbe));
        }
    }

    private static CharSequence packageOf(AccessibilityEvent event) {
        return event.getPackageName()==null?"":event.getPackageName();
    }

    private void schedule() {
        schedule(150);
    }

    private void schedule(long delay) {
        long due=android.os.SystemClock.uptimeMillis()+delay;
        if(probePending&&probeAt<=due)return;
        handler.removeCallbacks(probe);
        probeAt=due;probePending=true;handler.postAtTime(probe,due);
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
            boolean shieldUp=!ShieldService.coveredPackage().isEmpty();
            int type=-1;
            if(root!=null){
                var owner=root.getWindow();
                if(owner!=null){try{type=owner.getType();}finally{owner.recycle();}}
            }
            boolean application=type==AccessibilityWindowInfo.TYPE_APPLICATION;
            boolean keyboard=type==AccessibilityWindowInfo.TYPE_INPUT_METHOD;
            boolean switching=braveTransitionUntil>lastProbeUptime;
            if(keyboard||(shieldUp||switching)&&(pkg==null||!"com.android.systemui".contentEquals(pkg)&&!BRAVE.contentEquals(pkg))){
                // The keyboard or our shield can own the active window. Only the
                // underlying application can identify the website or an app switch.
                var underneath=applicationRoot();
                if(underneath!=null){
                    if(root!=null)root.recycle();
                    root=underneath;pkg=root.getPackageName();application=true;
                }else if(keyboard){
                    root.recycle();root=null;pkg=null;
                }
            }
            if(pkg!=null) {
                Window previous=window;
                window=BRAVE.contentEquals(pkg)?Window.BRAVE
                    :"com.android.systemui".contentEquals(pkg)?Window.SYSTEM_PANEL:Window.OTHER;
                if(window==Window.SYSTEM_PANEL)panelFromBrave|=sawAddress;
                else {
                    panelFromBrave=false;
                    // Some versions omit the app's window-state event on shade dismissal.
                    // Root package only, never nodes/text from native apps.
                    if(application||window==Window.BRAVE)ShieldService.confirmApplication(pkg.toString());
                    else ShieldService.recoverPanelForeground(pkg);
                }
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
                if(application&&BRAVE.contentEquals(pkg))observed=omnibox(root);
            } else if(pkg!=null&&BRAVE.contentEquals(pkg)) {
                retry=true;
                observed=omnibox(root);
            } else if(root==null) {
                // A transient window gap is not evidence that the old page is still visible.
                retry=sawAddress||panelFromBrave;
            }
            retry|=ShieldService.panelReturnPending()||!ShieldService.coveredPackage().isEmpty();
        } catch(RuntimeException ignored) {
            // Accessibility nodes may become stale while a tab or window is changing.
            retry=true;
            observed="";
        } finally {
            if(root!=null)root.recycle();
        }
        if(covered&&ShieldService.blankPending()&&confirmBlankTab()){
            ShieldService.blankConfirmed();
            sawAddress=false;window=Window.BRAVE;
            Context app=getApplicationContext();long now=System.currentTimeMillis();
            // The runtime clears only the old host identity. It reruns all rules before
            // the shield is removed; no toggle, allowance or time exemption is involved.
            CollectionJob.WORK.execute(()->BraveSiteTracker.observe(app,"",now));
            handler.postDelayed(heartbeat,HEARTBEAT);
            return;
        }
        if(covered&&observed.isEmpty())publishCovered();else publish(observed);
        if(braveTransitionUntil>lastProbeUptime&&window!=Window.BRAVE)handler.postDelayed(heartbeat,150);
        else if(retry)handler.postDelayed(heartbeat,ShieldService.blankPending()?250:HEARTBEAT);
    }

    static boolean reportsBlank(CharSequence text){
        if(text==null)return false;
        String s=text.toString().trim();
        // Brave may append a localized security label to its displayed address.
        return s.equals("about:blank")||s.startsWith("about:blank. ");
    }
    private AccessibilityNodeInfo applicationRoot(){
        var windows=getWindows();
        AccessibilityWindowInfo top=null;
        try{
            for(var window:windows)
                if(window.getType()==AccessibilityWindowInfo.TYPE_APPLICATION&&
                    (top==null||window.isFocused()&&!top.isFocused()||window.isFocused()==top.isFocused()&&window.getLayer()>top.getLayer()))top=window;
            return top==null?null:top.getRoot();
        }finally{for(var window:windows)window.recycle();}
    }
    private boolean confirmBlankTab(){
        AccessibilityNodeInfo root=null;
        try{
            root=applicationRoot();
            if(root==null||root.getPackageName()==null||!BRAVE.contentEquals(root.getPackageName()))return false;
            for(String id:URL_IDS){
                var nodes=root.findAccessibilityNodeInfosByViewId(id);
                if(nodes==null)continue;
                try{
                    for(var node:nodes)
                        if(node.isVisibleToUser()&&!node.isFocused()&&id.equals(node.getViewIdResourceName())
                            &&node.getPackageName()!=null&&BRAVE.contentEquals(node.getPackageName())&&reportsBlank(node.getText()))return true;
                }finally{for(var node:nodes)node.recycle();}
            }
            return false;
        }catch(RuntimeException ignored){return false;}
        finally{if(root!=null)root.recycle();}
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
    private void disconnect(){
        if(current.get()==this)current.clear();
        stopObservation();
        if(registered){unregisterReceiver(screen);registered=false;}
    }
    @Override public boolean onUnbind(Intent intent){disconnect();return super.onUnbind(intent);}
    @Override public void onDestroy(){
        disconnect();
        super.onDestroy();
    }

    /** Return a canonical domain (or explicitly configured local endpoint), never a full URL. */
    static String host(CharSequence text) {
        if(text==null)return "";
        String raw=text.toString().trim();
        boolean https=raw.regionMatches(true,0,"https://",0,8);
        int start=https?8:raw.regionMatches(true,0,"http://",0,7)?7:0;
        // The displayed path may contain spaces or another URL. Only the authority
        // identifies the site, even when Brave omits the scheme.
        int end=start;
        while(end<raw.length() && "/?#".indexOf(raw.charAt(end))<0) {
            if(end-start>=254+6)return "";
            end++;
        }
        String authority=raw.substring(start,end);
        try {
            var parts=AUTHORITY.matcher(authority);
            if(!parts.matches())return "";
            int port=parts.group(2)==null?(https?443:80):Integer.parseInt(parts.group(2));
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
