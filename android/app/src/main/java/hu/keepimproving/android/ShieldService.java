package hu.keepimproving.android;

import android.accessibilityservice.*;
import android.content.*;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.os.*;
import android.net.Uri;
import android.provider.Browser;
import android.provider.Settings;
import android.view.*;
import android.view.accessibility.AccessibilityEvent;
import android.view.inputmethod.InputMethodManager;
import android.widget.*;
import java.lang.ref.WeakReference;

/** Uses package/window-change events only. Never retrieves window nodes or reads text. */
public final class ShieldService extends AccessibilityService {
    private static final String SYSTEM_UI="com.android.systemui";
    private static final int PANEL_RETURN_EVENTS=AccessibilityEvent.TYPE_VIEW_CLICKED
            |AccessibilityEvent.TYPE_VIEW_SCROLLED|AccessibilityEvent.TYPE_VIEW_FOCUSED;
    private static volatile WeakReference<ShieldService> current=new WeakReference<>(null);
    private static final java.util.concurrent.atomic.AtomicLong visits=new java.util.concurrent.atomic.AtomicLong();
    private volatile ShieldTargets targets;
    private final java.util.ArrayDeque<UsageLedger.Event> appWindows=new java.util.ArrayDeque<>();
    private String lastConfirmed="";
    private String visitPackage="",confirmedSite="";
    private long admittedVisit=-1;
    private int windowGeneration;
    private boolean inFlight,refreshAgain,registered;
    private String panelReturn="";
    private long blankUntil;
    private final Handler handler=new Handler(Looper.getMainLooper());private View overlay;private volatile String foreground="",covered="";private String signature="";private volatile String coverId="";
    private final java.util.Set<String> keyboardPackages=new java.util.HashSet<>();
    private final android.database.ContentObserver keyboardsChanged=new android.database.ContentObserver(handler){
        @Override public void onChange(boolean selfChange){loadKeyboards();}
    };
    private final Runnable refresh=this::queue;
    private long foregroundSince;
    private final Runnable checkCovered=this::checkCoveredApp;
    private final BroadcastReceiver screen=new BroadcastReceiver(){@Override public void onReceive(Context c,Intent i){if(Intent.ACTION_SCREEN_OFF.equals(i.getAction())){windowGeneration++;visits.incrementAndGet();foreground="";visitPackage="";confirmedSite="";lastConfirmed="";setPanelReturn("");hide();}queue();}};
    static long visitNumber(){return visits.get();}
    static String activeCoverId(){var s=current.get();return s==null?"":s.coverId;}
    static void setTargets(ShieldTargets targets){var s=current.get();if(s!=null)s.targets=targets;}
    static String foregroundPackage(){ShieldService s=current.get();return s==null?"":s.foreground;}
    static String coveredPackage(){ShieldService s=current.get();return s==null?"":s.covered;}
    private void trackWindow(String pkg){
        if(targets==null||pkg.equals(lastConfirmed))return;
        lastConfirmed=pkg;
        synchronized(appWindows){
            if(appWindows.size()>=64)appWindows.removeFirst();
            appWindows.addLast(new UsageLedger.Event(System.currentTimeMillis(),UsageLedger.APP_WINDOW,pkg,""));
        }
    }
    static java.util.List<UsageLedger.Event> windowsSince(long start,long end){
        var s=current.get();if(s==null)return java.util.Collections.emptyList();
        synchronized(s.appWindows){
            while(!s.appWindows.isEmpty()&&s.appWindows.peekFirst().time()<start)s.appWindows.removeFirst();
            var result=new java.util.ArrayList<UsageLedger.Event>();
            for(var e:s.appWindows)if(e.time()<end)result.add(e);
            return result;
        }
    }
    static boolean connected(){return current.get()!=null;}
    static void refreshSoon(){ShieldService s=current.get();if(s!=null)s.handler.post(s::queue);}
    @Override protected void onServiceConnected(){
        super.onServiceConnected();
        if(registered){queue();return;}
        current=new WeakReference<>(this);visits.incrementAndGet();
        getContentResolver().registerContentObserver(Settings.Secure.getUriFor(Settings.Secure.DEFAULT_INPUT_METHOD),false,keyboardsChanged);
        getContentResolver().registerContentObserver(Settings.Secure.getUriFor(Settings.Secure.ENABLED_INPUT_METHODS),false,keyboardsChanged);
        loadKeyboards();
        IntentFilter filter=new IntentFilter(Intent.ACTION_SCREEN_OFF);filter.addAction(Intent.ACTION_USER_PRESENT);filter.addAction(Intent.ACTION_SCREEN_ON);
        if(Build.VERSION.SDK_INT>=33)registerReceiver(screen,filter,Context.RECEIVER_NOT_EXPORTED);else registerReceiver(screen,filter);
        registered=true;
        BraveSiteService.checkWindowSoon();
        CollectionJob.WORK.execute(()->{
            try(PhoneStore store=new PhoneStore(this)){
                targets=ShieldTargets.openingRules(store);
                handler.post(()->{if(current.get()==this)showPendingIfNeeded();});
            }catch(android.database.sqlite.SQLiteException e){android.util.Log.w("ShieldService","Opening rules will be reloaded on refresh",e);}
        });
        queue();
    }
    private void loadKeyboards(){
        keyboardPackages.clear();
        try{
            for(var keyboard:getSystemService(InputMethodManager.class).getEnabledInputMethodList())keyboardPackages.add(keyboard.getPackageName());
        }catch(RuntimeException e){android.util.Log.w("ShieldService","Using the selected input method",e);}
        var selected=ComponentName.unflattenFromString(java.util.Objects.toString(
                Settings.Secure.getString(getContentResolver(),Settings.Secure.DEFAULT_INPUT_METHOD),""));
        if(selected!=null)keyboardPackages.add(selected.getPackageName());
    }
    private boolean keyboardWindow(String pkg,CharSequence windowClass){
        if(!keyboardPackages.contains(pkg))return false;
        // A keyboard's input surface belongs to the current editor. Its settings
        // and other declared activities are ordinary application visits.
        if(windowClass==null)return true;
        String name=windowClass.toString();
        if(name.isEmpty()||name.startsWith("android.inputmethodservice.")||name.startsWith("android.widget."))return true;
        try{
            getPackageManager().getActivityInfo(ComponentName.createRelative(pkg,name),0);
            return false;
        }catch(android.content.pm.PackageManager.NameNotFoundException e){return true;}
    }
    @Override public void onAccessibilityEvent(AccessibilityEvent event) {
        if(event.getPackageName()==null)return;
        String pkg=event.getPackageName().toString();
        if(event.getEventType()!=AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED){
            if((event.getEventType()&PANEL_RETURN_EVENTS)!=0)recoverPanelForeground(pkg);
            return;
        }
        // Android also announces our accessibility overlay as one of our windows.
        // Only the real activity is an application visit, including when a late
        // overlay event arrives after the window has already been removed.
        if(pkg.equals(getPackageName())&&!MainActivity.class.getName().contentEquals(event.getClassName()==null?"":event.getClassName()))return;
        if(!pkg.equals(foreground)&&!keyboardWindow(pkg,event.getClassName()))observeForeground(pkg);
    }
    private void observeForeground(String pkg){
        if(pkg.isEmpty()||pkg.equals(foreground))return;
        // The provisional cover takes keyboard focus. A shade dismissal within
        // an already admitted visit only needs the normal rule re-evaluation.
        boolean returning=isPanelReturn(foreground,panelReturn,pkg)&&admittedVisit==visitNumber();
        if(SYSTEM_UI.equals(pkg))setPanelReturn(AppCatalog.safe(this,foreground)?"":foreground);
        else setPanelReturn("");
        if(!SYSTEM_UI.equals(pkg)&&!pkg.equals(visitPackage)){
            visitPackage=pkg;confirmedSite="";visits.incrementAndGet();
        }
        foreground=pkg;foregroundSince=System.currentTimeMillis();windowGeneration++;
        if(overlay!=null&&!pkg.equals(covered))hide();
        if(!returning)showPendingIfNeeded();
        queue();
    }
    static void siteChanged(String host){
        var s=current.get();if(s==null)return;
        s.handler.post(()->{
            if(current.get()!=s||!BraveSiteTracker.PACKAGE.equals(s.foreground)||host.equals(s.confirmedSite))return;
            s.confirmedSite=host;s.windowGeneration++;visits.incrementAndGet();
            s.showPendingIfNeeded();s.queue();
        });
    }
    private boolean interactive(){
        return getSystemService(PowerManager.class).isInteractive()&&!getSystemService(android.app.KeyguardManager.class).isKeyguardLocked();
    }
    private void showPendingIfNeeded(){
        ShieldTargets snapshot=targets;
        if(overlay!=null||snapshot==null||!snapshot.matches(this,foreground,confirmedSite)||!interactive()||AppCatalog.safe(this,foreground))return;
        Context c=new ContextThemeWrapper(PhoneLocale.context(this),R.style.AppTheme);
        LinearLayout box=new LinearLayout(c);box.setOrientation(LinearLayout.VERTICAL);box.setGravity(Gravity.CENTER);box.setPadding(dp(24),dp(24),dp(24),dp(24));box.setBackgroundColor(MainActivity.BG);
        box.addView(text(c,PhoneLocale.text(c,"Checking opening…","Megnyitás ellenőrzése…"),20,MainActivity.TEXT));
        Button home=new Button(c);home.setAllCaps(false);home.setText(PhoneLocale.text(c,"Go to home screen","Vissza a kezdőképernyőre"));
        home.setOnClickListener(v->performGlobalAction(GLOBAL_ACTION_HOME));styleChoiceButton(home,false);box.addView(home);
        mount(c,box,foreground,"pending");
    }
    private void setPanelReturn(String pkg){
        if(panelReturn.equals(pkg))return;
        panelReturn=pkg;
        var info=getServiceInfo();
        if(info!=null){
            info.eventTypes=AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED|(pkg.isEmpty()?0:PANEL_RETURN_EVENTS);
            setServiceInfo(info);
        }
    }
    // Without the optional Brave observer we cannot inspect windows. While a
    // cover owns focus, a later activity resume can still establish a missed Home.
    private void checkCoveredApp(){
        if(overlay==null||!interactive()||BraveSiteService.checkWindowSoon())return;
        String id=coverId;long since=foregroundSince;
        CollectionJob.WORK.execute(()->{
            String pkg="";
            try{
                if(PhoneUsage.allowed(this)){
                    long now=System.currentTimeMillis();
                    var events=getSystemService(android.app.usage.UsageStatsManager.class).queryEvents(Math.max(since,now-8000),now);
                    var e=new android.app.usage.UsageEvents.Event();
                    if(events!=null)while(events.hasNextEvent()){
                        events.getNextEvent(e);
                        if(e.getEventType()==UsageLedger.RESUME)pkg=e.getPackageName();
                        else if(e.getEventType()==UsageLedger.PAUSE&&java.util.Objects.equals(pkg,e.getPackageName()))pkg="";
                    }
                }
            }catch(RuntimeException ignored){/* A revoked usage grant leaves enforcement event-driven. */}
            String resumed=pkg;
            handler.post(()->{
                if(current.get()!=this||!id.equals(coverId))return;
                if(resumed!=null&&!resumed.isEmpty()&&!resumed.equals(foreground))confirmApplication(resumed);
                if(id.equals(coverId))handler.postDelayed(checkCovered,2500);
            });
        });
    }
    static boolean panelReturnPending(){
        var s=current.get();return s!=null&&SYSTEM_UI.equals(s.foreground)&&!s.panelReturn.isEmpty();
    }
    static boolean isPanelReturn(String foreground,String expected,String observed){
        return SYSTEM_UI.equals(foreground)&&!expected.isEmpty()&&expected.equals(observed);
    }
    static void recoverPanelForeground(CharSequence observed){
        var s=current.get();
        if(s!=null&&observed!=null&&isPanelReturn(s.foreground,s.panelReturn,observed.toString()))
            s.observeForeground(s.panelReturn);
    }
    private void queue() {
        if(current.get()!=this)return;
        handler.removeCallbacks(refresh);
        if(inFlight){refreshAgain=true;return;}
        inFlight=true;int generation=windowGeneration;
        CollectionJob.WORK.execute(()->{
            PhoneRuntime.State state;
            try{state=PhoneRuntime.refresh(this,false);}
            catch(RuntimeException e){handler.post(()->complete(generation,null));return;}
            handler.post(()->complete(generation,state));
            try{PhoneOpeningChoice.requestSharedBalance(this,state.question());}
            catch(RuntimeException e){android.util.Log.w("ShieldService","Could not request the shared opening balance",e);}
        });
    }
    private void complete(int generation,PhoneRuntime.State state){
        if(current.get()!=this)return;
        inFlight=false;
        boolean repeat=refreshAgain||generation!=windowGeneration;refreshAgain=false;
        if(generation==windowGeneration){
            if(state==null){
                showPendingIfNeeded();
                handler.postDelayed(refresh,overlay==null?10000:1000);
            }else{
                if(foreground.isEmpty()&&interactive()){foreground=state.decision().pkg();visitPackage=foreground;}
                boolean hadCover=overlay!=null;
                if(!SYSTEM_UI.equals(foreground)){
                    admittedVisit=state.question()==null&&!state.decision().blocked()
                            &&foreground.equals(state.decision().pkg())?visitNumber():-1;
                }
                if(state.question()!=null)applyChoice(state.question());else apply(state.decision());
                // The worker evaluated the counter while the cover was still visible.
                // Reconcile it once when this window is actually released.
                if(hadCover&&overlay==null)repeat=true;
                if(state.next()<Long.MAX_VALUE)handler.postDelayed(refresh,Math.max(500,state.next()-System.currentTimeMillis()));
            }
        }
        if(repeat)queue();
    }
    private int dp(int value){return Math.round(value*getResources().getDisplayMetrics().density);}
    private TextView text(Context c,String value,int size,int color){TextView v=new TextView(c);v.setText(value);v.setTextSize(size);v.setTextColor(color);v.setGravity(Gravity.CENTER);v.setPadding(0,dp(12),0,dp(12));return v;}
    static void confirmApplication(String pkg){
        var s=current.get();
        if(s!=null&&!pkg.isEmpty()){
            s.trackWindow(pkg);
            s.observeForeground(pkg);
        }
    }
    static boolean blankPending(){
        var s=current.get();return s!=null&&s.blankUntil>SystemClock.uptimeMillis()
                &&BraveSiteTracker.PACKAGE.equals(s.covered)&&BraveSiteTracker.PACKAGE.equals(s.foreground);
    }
    static void blankConfirmed(){var s=current.get();if(s!=null)s.blankUntil=0;}
    static Intent blankTabIntent(){
        return new Intent(Intent.ACTION_VIEW,Uri.parse("about:blank")).setPackage(BraveSiteTracker.PACKAGE)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK).putExtra(Browser.EXTRA_CREATE_NEW_TAB,true);
    }
    private void addBlankButton(Context c,LinearLayout box){
        Button b=new Button(c);b.setAllCaps(false);b.setText(PhoneLocale.text(c,"Open a blank tab in Brave","Üres lap megnyitása a Brave-ben"));
        b.setOnClickListener(v->{
            if(!BraveSiteTracker.PACKAGE.equals(covered)||!BraveSiteTracker.PACKAGE.equals(foreground)||blankPending())return;
            b.setEnabled(false);blankUntil=SystemClock.uptimeMillis()+4500;
            try{
                // Leave the cover in place until the observer confirms the actual destination.
                startActivity(blankTabIntent());BraveSiteService.checkWindowSoon();
                handler.postDelayed(()->{if(b.isAttachedToWindow())b.setEnabled(true);},4500);
            }catch(ActivityNotFoundException|SecurityException ex){
                blankUntil=0;b.setEnabled(true);
                Toast.makeText(c,PhoneLocale.text(c,"Brave could not open a blank tab.","A Brave nem tudott üres lapot nyitni."),Toast.LENGTH_SHORT).show();
            }
        });
        box.addView(b,new LinearLayout.LayoutParams(-1,-2));
    }
    private GradientDrawable surface(int fill,int border,int radius){
        GradientDrawable shape=new GradientDrawable();shape.setColor(fill);
        shape.setCornerRadius(dp(radius));shape.setStroke(dp(1),border);return shape;
    }
    private void styleChoiceButton(Button button,boolean answer){
        int disabled=Color.rgb(37,51,54),border=Color.rgb(69,89,95);
        boolean available=button.isEnabled();
        int background=available?(answer?MainActivity.ACCENT:MainActivity.CARD):disabled;
        int outline=available?(answer?MainActivity.ACCENT:border):Color.rgb(124,146,149);
        GradientDrawable fill=surface(background,outline,12);
        button.setBackgroundTintList(null);button.setStateListAnimator(null);
        button.setBackground(new android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(Color.argb(65,125,155,145)),fill,null));
        button.setTextColor(new android.content.res.ColorStateList(new int[][]{{-android.R.attr.state_enabled},{}},
                new int[]{available&&answer?Color.rgb(16,41,31):Color.rgb(196,210,211),answer?Color.rgb(16,41,31):MainActivity.TEXT}));
        button.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);button.setTextSize(16);button.setLetterSpacing(0);
        button.setMinHeight(dp(48));button.setPadding(dp(14),dp(10),dp(14),dp(10));
        LinearLayout.LayoutParams params=new LinearLayout.LayoutParams(-1,-2);params.topMargin=dp(8);button.setLayoutParams(params);
    }
    private void applyChoice(PhoneOpeningChoice.Question q){
        if(!q.pkg().equals(foreground)||AppCatalog.safe(this,foreground)||!getSystemService(PowerManager.class).isInteractive()){hide();return;}
        String next="opening:"+q.hashCode();
        if(next.equals(signature)&&overlay!=null){overlay.setEnabled(true);return;}
        Context c=new ContextThemeWrapper(PhoneLocale.context(this),R.style.AppTheme);
        LinearLayout box=new LinearLayout(c);box.setOrientation(LinearLayout.VERTICAL);box.setGravity(Gravity.CENTER);
        box.setPadding(dp(16),dp(20),dp(16),dp(20));box.setBackgroundColor(MainActivity.BG);
        LinearLayout card=new LinearLayout(c){
            @Override protected void onMeasure(int width,int height){
                super.onMeasure(MeasureSpec.makeMeasureSpec(Math.min(MeasureSpec.getSize(width),dp(520)),MeasureSpec.EXACTLY),height);
            }
        };
        card.setOrientation(LinearLayout.VERTICAL);card.setPadding(dp(20),dp(18),dp(20),dp(18));
        card.setBackground(surface(MainActivity.CARD,Color.rgb(48,64,71),16));
        box.addView(card,new LinearLayout.LayoutParams(-1,-2));
        if(!q.title().isBlank()&&!q.title().equals(q.text())){
            TextView name=new TextView(c);name.setText(q.title());name.setTextSize(14);name.setTextColor(MainActivity.ACCENT);
            name.setPadding(0,0,0,dp(6));card.addView(name);
        }
        TextView question=new TextView(c);question.setText(q.text());question.setTextSize(25);question.setTextColor(MainActivity.TEXT);
        question.setTypeface(null,Typeface.BOLD);question.setPadding(0,0,0,dp(6));
        if(Build.VERSION.SDK_INT>=28)question.setAccessibilityHeading(true);
        card.addView(question);
        for(var option:q.options()){
            String balance=option.remaining()==0?PhoneLocale.text(c,"No openings left","Elfogytak a megnyitások"):
                option.remaining()<0?PhoneLocale.text(c,"Unlimited openings","Korlátlan megnyitás"):
                PhoneLocale.text(c,option.remaining()+" of "+option.limit()+" visits left today","Ma még "+option.remaining()+" / "+option.limit()+" alkalom");
            String reason=option.timeUsed()?PhoneLocale.text(c,"Daily time used up","Mára elfogyott az időkeret"):
                    option.locked()?PhoneLocale.text(c,"Paused during break","Szünet alatt nem választható"):option.pending();
            String detail=reason.isEmpty()?balance:option.remaining()<0?reason:balance+" · "+reason;
            Button b=new Button(c);b.setAllCaps(false);b.setEnabled(option.allowed());
            android.text.SpannableString label=new android.text.SpannableString(option.label()+"\n"+detail);
            label.setSpan(new android.text.style.RelativeSizeSpan(.84f),option.label().length()+1,label.length(),0);
            b.setText(label);styleChoiceButton(b,true);
            b.setOnClickListener(v->{b.setEnabled(false);submitAnswer(b,q,option.id(),0);});
            card.addView(b);
        }
        if(q.subject().startsWith("site:")&&BraveSiteTracker.PACKAGE.equals(q.pkg())){
            addBlankButton(c,card);styleChoiceButton((Button)card.getChildAt(card.getChildCount()-1),false);
        }
        Button home=new Button(c);home.setAllCaps(false);home.setText(PhoneLocale.text(c,"Go to home screen","Vissza a kezdőképernyőre"));
        home.setOnClickListener(v->performGlobalAction(GLOBAL_ACTION_HOME));
        styleChoiceButton(home,false);card.addView(home);
        mount(c,box,q.pkg(),next);
    }
    private void submitAnswer(Button button,PhoneOpeningChoice.Question question,String option,int attempt){
        CollectionJob.WORK.execute(()->{
            try{
                if(current.get()==this)PhoneOpeningChoice.choose(this,question,option);
            }catch(android.database.sqlite.SQLiteDatabaseLockedException busy){
                if(attempt<2){
                    handler.postDelayed(()->{
                        if(current.get()==this&&button.isAttachedToWindow())submitAnswer(button,question,option,attempt+1);
                    },150L*(attempt+1));
                    return;
                }
                answerFailed(button,busy);
            }catch(android.database.sqlite.SQLiteException error){
                answerFailed(button,error);
            }
            handler.post(()->{if(button.isAttachedToWindow())button.setEnabled(true);queue();});
        });
    }
    private void answerFailed(Button button,Exception error){
        android.util.Log.w("ShieldService","Could not save opening choice",error);
        handler.post(()->{
            if(button.isAttachedToWindow())Toast.makeText(this,PhoneLocale.text(this,
                    "Could not save your answer. Try again.","Nem sikerült menteni a választ. Próbáld újra."),Toast.LENGTH_SHORT).show();
        });
    }
    private void apply(PhoneRuntime.Decision decision) {
        if(!decision.blocked()||!decision.pkg().equals(foreground)||AppCatalog.safe(this,foreground)||!getSystemService(PowerManager.class).isInteractive()){hide();return;}
        String next=decision.pkg()+":"+decision.focus()+":"+decision.pause()+":"+decision.until()+":"+decision.allowance()+":"+decision.title()+":"+decision.pending()+":"+decision.siteOnly()+":"+decision.groups()+":"+decision.host();if(next.equals(signature)&&overlay!=null)return;
        Context c=new ContextThemeWrapper(PhoneLocale.context(this),R.style.AppTheme);LinearLayout box=new LinearLayout(c);box.setOrientation(LinearLayout.VERTICAL);box.setGravity(Gravity.CENTER);box.setPadding(dp(28),dp(36),dp(28),dp(36));box.setBackgroundColor(Color.rgb(15,23,26));
        ImageView icon=new ImageView(c);icon.setImageResource(R.drawable.ic_launcher);box.addView(icon,new LinearLayout.LayoutParams(dp(64),dp(64)));
        box.addView(text(c,PhoneLocale.text(c,"Keep Improving","Keep Improving"),20,Color.rgb(125,229,191)));
        String title=!decision.pending().isEmpty()?PhoneLocale.text(c,"Unlock conditions","Feloldás feltétellel"):decision.focus()?PhoneLocale.text(c,"Stay focused","Most a fókuszé az idő"):decision.pause()?PhoneLocale.text(c,"Time for a break","Ideje szünetet tartani"):PhoneLocale.text(c,"Budget reached","Elérted a keretet");
        box.addView(text(c,title,28,Color.WHITE));if(!decision.title().isEmpty())box.addView(text(c,decision.title(),18,Color.LTGRAY));
        if(!decision.pending().isEmpty()){
            android.widget.ScrollView scroll=new android.widget.ScrollView(c);
            scroll.addView(text(c,decision.pending(),16,Color.WHITE));
            box.addView(scroll,new LinearLayout.LayoutParams(-1,dp(120)));
        }
        if(decision.until()>System.currentTimeMillis()){Chronometer timer=new Chronometer(c);timer.setBase(SystemClock.elapsedRealtime()+decision.until()-System.currentTimeMillis());timer.setCountDown(true);timer.setTextSize(40);timer.setTextColor(Color.rgb(125,229,191));timer.setGravity(Gravity.CENTER);timer.start();box.addView(timer);}
        if(decision.siteOnly())addBlankButton(c,box);
        Button home=new Button(c);home.setText(PhoneLocale.text(c,"Go to home screen","Vissza a kezdőképernyőre"));home.setAllCaps(false);home.setOnClickListener(v->performGlobalAction(GLOBAL_ACTION_HOME));box.addView(home,new LinearLayout.LayoutParams(-1,dp(56)));
        if(decision.allowance()>0){Button allow=new Button(c);allow.setAllCaps(false);allow.setText((decision.pause()?PhoneLocale.text(c,"Save time: ","Mentési idő: "):PhoneLocale.text(c,"One-time allowance: ","Egyszeri hosszabbítás: "))+decision.allowance()+PhoneLocale.text(c," min"," perc"));allow.setOnClickListener(v->{allow.setEnabled(false);CollectionJob.WORK.execute(()->{try{PhoneRuntime.allowance(this,decision);}finally{handler.post(this::queue);}});});box.addView(allow,new LinearLayout.LayoutParams(-1,dp(56)));}
        Button open=new Button(c);open.setAllCaps(false);open.setText(PhoneLocale.text(c,"Open Keep Improving","Keep Improving megnyitása"));open.setOnClickListener(v->{startActivity(new Intent(this,MainActivity.class).putExtra("page",decision.focus()?4:2).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_CLEAR_TOP));foreground=getPackageName();hide();queue();});box.addView(open,new LinearLayout.LayoutParams(-1,dp(56)));
        for(int i=0;i<box.getChildCount();i++)if(box.getChildAt(i) instanceof Button b){GradientDrawable background=new GradientDrawable();background.setColor(Color.rgb(32,48,54));background.setCornerRadius(dp(16));background.setStroke(dp(1),Color.rgb(43,62,68));b.setBackground(new android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(Color.argb(50,125,229,191)),background,null));b.setTextColor(Color.rgb(125,229,191));b.setMinHeight(dp(56));b.setPadding(dp(12),dp(10),dp(12),dp(10));LinearLayout.LayoutParams layout=new LinearLayout.LayoutParams(-1,-2);layout.topMargin=dp(6);b.setLayoutParams(layout);}
        mount(c,box,decision.pkg(),next);
    }
    private void mount(Context c,LinearLayout box,String target,String next){
        WindowManager.LayoutParams params=new WindowManager.LayoutParams(-1,-1,WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,PixelFormat.OPAQUE);
        params.gravity=Gravity.CENTER;params.setTitle("Keep Improving");
        box.setOnKeyListener((v,key,event)->{if(key==android.view.KeyEvent.KEYCODE_BACK){if(event.getAction()==android.view.KeyEvent.ACTION_UP)performGlobalAction(GLOBAL_ACTION_HOME);return true;}return false;});
        if(overlay instanceof ScrollView existing&&target.equals(covered)){
            existing.removeAllViews();existing.addView(box);existing.scrollTo(0,0);existing.setEnabled(true);signature=next;return;
        }
        if(overlay!=null)hide();
        ScrollView scroll=new ScrollView(c);scroll.setFillViewport(true);scroll.addView(box);scroll.setBackgroundColor(Color.rgb(15,23,26));
        try{getSystemService(WindowManager.class).addView(scroll,params);}
        catch(RuntimeException e){handler.postDelayed(refresh,500);return;}
        overlay=scroll;covered=target;signature=next;coverId=PhoneRules.id();
        String id=coverId;long start=System.currentTimeMillis();
        CoverageLedger.opened(id,target,start);
        if(!BraveSiteService.checkWindowSoon())handler.postDelayed(checkCovered,700);
        CollectionJob.WORK.execute(()->{try(PhoneStore store=new PhoneStore(this)){store.getWritableDatabase().execSQL("INSERT INTO coverage VALUES (?,?,?,0)",new Object[]{id,target,start});}});
    }
    private void hide(){
        blankUntil=0;
        handler.removeCallbacks(checkCovered);
        if(overlay!=null){try{getSystemService(WindowManager.class).removeView(overlay);}catch(RuntimeException ignored){}overlay=null;}
        if(!coverId.isEmpty()){
            String id=coverId;long end=System.currentTimeMillis();coverId="";
            CoverageLedger.closed(id,end);
            CollectionJob.WORK.execute(()->{try(PhoneStore store=new PhoneStore(this)){
                store.getWritableDatabase().execSQL("UPDATE coverage SET finish=? WHERE id=?",new Object[]{end,id});
                CoverageLedger.persisted(id);
            }});
        }
        covered="";signature="";
    }
    @Override public void onInterrupt(){queue();}
    private void disconnect(){
        if(!registered)return;
        registered=false;
        if(current.get()==this)current.clear();
        getContentResolver().unregisterContentObserver(keyboardsChanged);
        handler.removeCallbacksAndMessages(null);hide();unregisterReceiver(screen);
        windowGeneration++;inFlight=false;refreshAgain=false;
        foreground="";visitPackage="";confirmedSite="";lastConfirmed="";panelReturn="";targets=null;
        Context app=getApplicationContext();
        CollectionJob.WORK.execute(()->{if(!connected())PhoneNotifications.clearBudget(app);});
    }
    @Override public boolean onUnbind(Intent intent){disconnect();return super.onUnbind(intent);}
    @Override public void onDestroy(){disconnect();super.onDestroy();}
}
