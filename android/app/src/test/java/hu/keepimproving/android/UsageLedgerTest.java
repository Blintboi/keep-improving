package hu.keepimproving.android;
import org.junit.Test;
import static org.junit.Assert.*;
import java.time.*;
import java.util.*;

public class UsageLedgerTest {
    @Test public void verifiedHomeThenBrowserStopsThePreviousAppWithMissingLifecycleEvents(){
        var lifecycle=List.of(e(100,UsageLedger.RESUME,"reader","Main"),e(850,UsageLedger.PAUSE,"reader","Main"));
        var windows=List.of(e(400,UsageLedger.APP_WINDOW,"launcher",""),e(600,UsageLedger.APP_WINDOW,"brave",""));
        var result=UsageLedger.collect(new UsageLedger.State(0,"",""),UsageLedger.withWindows(lifecycle,windows),1000,java.time.ZoneOffset.UTC);
        assertEquals(300,result.slices().stream().filter(s->s.pkg().equals("reader")).mapToLong(UsageLedger.Slice::millis).sum());
        assertEquals(400,result.slices().stream().filter(s->s.pkg().equals("brave")).mapToLong(UsageLedger.Slice::millis).sum());
        assertEquals("brave",result.state().pkg());
        assertEquals(2,lifecycle.size());
    }
    private final ZoneId zone=ZoneId.of("Europe/Budapest");
    private long time(String value){return ZonedDateTime.parse(value).toInstant().toEpochMilli();}
    private UsageLedger.Event e(long time,int type,String pkg,String activity){return new UsageLedger.Event(time,type,pkg,activity);}
    private double total(UsageLedger.Result result){return result.slices().stream().mapToLong(UsageLedger.Slice::millis).sum();}
    @Test public void switchesAndLatePausesAreNotCountedTwice(){
        var result=UsageLedger.collect(new UsageLedger.State(0,"",""),List.of(e(1000,1,"one","A"),e(2000,1,"two","B"),e(2100,2,"one","A"),e(3000,2,"two","B")),4000,zone);
        assertEquals(2000,total(result),0);assertEquals("",result.state().pkg());
    }
    @Test public void sameApplicationActivityTransitionKeepsRunning(){
        var result=UsageLedger.collect(new UsageLedger.State(0,"",""),List.of(e(1000,1,"one","A"),e(2000,1,"one","B"),e(2100,2,"one","A")),3000,zone);
        assertEquals(2000,total(result),0);assertEquals("B",result.state().activity());
    }
    @Test public void lockAndShutdownCloseTheSession(){
        for(int type:new int[]{16,17,26}) {
            var result=UsageLedger.collect(new UsageLedger.State(0,"one","A"),List.of(e(1000,type,"","")),100000,zone);assertEquals(1000,total(result),0);
        }
    }
    @Test public void unexpectedRebootDoesNotCountOfflineTime(){
        var result=UsageLedger.collect(new UsageLedger.State(0,"one","A"),List.of(e(80000,27,"","")),100000,zone);
        assertEquals(0,total(result),0);
    }
    @Test public void resumeEventsWhileScreenIsOffDoNotAccrueUsageAcrossCheckpoints(){
        var first=UsageLedger.collect(new UsageLedger.State(0,"one","A"),List.of(e(1000,16,"android",""),e(1500,1,"one","A")),2000,zone);
        var second=UsageLedger.collect(first.state(),List.of(e(4000,15,"android",""),e(4500,1,"one","A"),e(5000,2,"one","A")),6000,zone);
        assertEquals(1000,total(first),0);
        assertEquals(500,total(second),0);
    }
    @Test public void wakeToLockScreenDoesNotCountUntilUnlockEvenIfAppResumesFirst(){
        var first=UsageLedger.collect(new UsageLedger.State(0,"one","A"),List.of(e(1000,16,"android",""),e(1100,17,"android",""),e(2000,15,"android",""),e(2100,1,"one","A")),3000,zone);
        var second=UsageLedger.collect(first.state(),List.of(e(4500,18,"android",""),e(5000,2,"one","A")),6000,zone);
        assertEquals(1000,total(first),0);
        assertEquals(500,total(second),0);
    }
    @Test public void missingOffEventDoesNotChargeUnverifiedOpenTail(){
        var first=UsageLedger.collect(new UsageLedger.State(0,"",""),
            List.of(e(1000,1,"one","A"),e(2000,2,"one","A"),e(2500,1,"two","B")),
            120000,zone,0,new UsageLedger.Visibility(false,true));
        assertEquals(1000,total(first),0);assertEquals("",first.state().pkg());
        var second=UsageLedger.collect(first.state(),List.of(e(121000,15,"android",""),e(122000,1,"two","B"),
            e(123000,18,"android",""),e(124000,2,"two","B")),125000,zone);
        assertEquals(1000,total(second),0);
    }
    @Test public void liveUnlockWithDelayedEventOnlyReopensFutureTime(){
        var first=UsageLedger.collect(new UsageLedger.State(0,"one","A"),
            List.of(e(1000,17,"android",""),e(1500,1,"one","A")),4000,zone,0,UsageLedger.Visibility.OPEN);
        assertEquals(1000,total(first),0);
        var second=UsageLedger.collect(first.state(),List.of(e(5000,2,"one","A")),6000,zone);
        assertEquals(1000,total(second),0);
    }
    @Test public void midnightUsesLocalDays(){
        long start=time("2026-11-03T23:59:00+01:00[Europe/Budapest]");
        var result=UsageLedger.collect(new UsageLedger.State(start,"one","A"),List.of(),start+120000,zone);
        assertEquals(2,result.slices().size());assertEquals("2026-11-03",result.slices().get(0).day());assertEquals(60000,result.slices().get(1).millis());
    }
    @Test public void daylightSavingDayHasTwentyFiveHours(){
        long start=time("2026-10-25T00:00:00+02:00[Europe/Budapest]"),end=time("2026-10-26T00:00:00+01:00[Europe/Budapest]");
        var result=UsageLedger.collect(new UsageLedger.State(start,"one","A"),List.of(),end,zone);
        assertEquals(25*3600000L,total(result),0);assertEquals(1,result.slices().size());
    }
    @Test public void checkpointIncludesBoundaryEventExactlyOnce(){
        var events=List.of(e(0,1,"one","A"),e(1000,2,"one","A"));
        var first=UsageLedger.collect(new UsageLedger.State(0,"",""),events,1000,zone);
        var second=UsageLedger.collect(first.state(),events,2000,zone);
        assertEquals(1000,total(first)+total(second),0);assertEquals("",second.state().pkg());
    }
}
