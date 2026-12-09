package hu.keepimproving.android;

import java.time.ZoneId;
import java.util.ArrayList;
import java.util.List;

/** Count foreground activity only while the display is interactive and unlocked. */
public final class UsageLedger {
    static final int APP_WINDOW=-1, RESUME=1, PAUSE=2, SCREEN_ON=15, SCREEN_OFF=16,
        LOCK=17, UNLOCK=18, SHUTDOWN=26, STARTUP=27;

    public record Event(long time, int type, String pkg, String activity) {}
    public record Slice(String day, String pkg, long millis,long start) {public Slice(String day,String pkg,long millis){this(day,pkg,millis,0);}}
    record Visibility(boolean screenOn, boolean locked) {
        static final Visibility OPEN=new Visibility(true,false);
        boolean visible(){return screenOn&&!locked;}
        Visibility after(int type){
            return switch(type){
                case SCREEN_ON -> new Visibility(true,locked);
                case SCREEN_OFF -> new Visibility(false,locked);
                case LOCK -> new Visibility(screenOn,true);
                case UNLOCK -> new Visibility(screenOn,false);
                case SHUTDOWN -> new Visibility(false,locked);
                case STARTUP -> OPEN; // Cold boot clears the app; the next display/keyguard events establish state.
                default -> this;
            };
        }
    }
    public record State(long cursor, String pkg, String activity, Visibility visibility) {
        public State(long cursor,String pkg,String activity){this(cursor,pkg,activity,Visibility.OPEN);}
    }
    public record Result(State state, List<Slice> slices) {}
    static List<Event> withWindows(List<Event> lifecycle,List<Event> windows){
        if(windows.isEmpty())return lifecycle;
        var events=new ArrayList<>(lifecycle);events.addAll(windows);
        events.sort(java.util.Comparator.comparingLong(Event::time));return events;
    }

    static boolean relevant(int type){
        return type==RESUME||type==PAUSE||type==SCREEN_ON||type==SCREEN_OFF
            ||type==LOCK||type==UNLOCK||type==SHUTDOWN||type==STARTUP;
    }
    static Visibility visibilityAt(List<Event> events,long at){
        Visibility visibility=Visibility.OPEN;
        for(var e:events){
            if(e.time>=at)break;
            visibility=visibility.after(e.type);
        }
        return visibility;
    }
    public static Result collect(State previous, List<Event> events, long end, ZoneId zone) {
        return collect(previous,events,end,zone,0);
    }
    public static Result collect(State previous, List<Event> events, long end, ZoneId zone,int renewal) {
        return collect(previous,events,end,zone,renewal,null);
    }
    static Result collect(State previous, List<Event> events, long end, ZoneId zone,int renewal,Visibility observed) {
        long cursor = previous.cursor();
        String pkg = previous.pkg(), activity = previous.activity();
        Visibility visibility=previous.visibility();
        List<Slice> slices = new ArrayList<>();
        for (Event e : events) {
            if (e.time < cursor || e.time >= end) continue;
            // A startup without a shutdown event does not establish when the app stopped.
            if (visibility.visible() && e.type != STARTUP) split(slices, pkg, cursor, e.time, zone,renewal);
            cursor = e.time;
            visibility=visibility.after(e.type);
            if (e.type == RESUME && visibility.screenOn()) {
                // Some phones resume the app just before reporting keyguard hidden.
                // Keep it as a candidate, but begin counting only from unlock.
                pkg = e.pkg; activity = e.activity;
            } else if(e.type==APP_WINDOW&&visibility.visible()&&!pkg.equals(e.pkg)){
                pkg=e.pkg;activity="";
            } else if (e.type == PAUSE && e.pkg.equals(pkg) && (activity.isEmpty()||e.activity.equals(activity))
                || e.type == SCREEN_OFF || e.type == LOCK || e.type == SHUTDOWN || e.type == STARTUP) {
                pkg = ""; activity = "";
            }
        }
        if(observed!=null&&(visibility.screenOn()&&!observed.screenOn()
            ||!visibility.locked()&&observed.locked())){
            // A lock or screen-off event can arrive late. With no trustworthy end
            // for the open slice, don't add it or carry the app into the next read.
            visibility=new Visibility(visibility.screenOn()&&observed.screenOn(),visibility.locked()||observed.locked());
            pkg="";activity="";
        }
        if(visibility.visible())split(slices, pkg, cursor, end, zone,renewal);
        // Likewise, a delayed unlock must not leave the next collection stuck.
        // Live visibility authorizes future time only, never the preceding slice.
        if(observed!=null&&observed.visible())visibility=observed;
        return new Result(new State(Math.max(cursor, end), pkg, activity,visibility), slices);
    }
    private static void split(List<Slice> out, String pkg, long start, long end, ZoneId zone,int renewal) {
        if (pkg.isEmpty()) return;
        while (start < end) {
            var day = java.time.LocalDate.parse(PhoneRules.day(start,renewal,zone));
            long next = Math.min(end,PhoneRules.nextDay(start,renewal,zone));
            if (next <= start) break;
            out.add(new Slice(day.toString(), pkg, next - start,start));
            start = next;
        }
    }
}
