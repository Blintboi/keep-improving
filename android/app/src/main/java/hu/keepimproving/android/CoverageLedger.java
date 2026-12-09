package hu.keepimproving.android;
import java.util.*;
/** Subtract the union of covering intervals, never charge the obscured application. */
final class CoverageLedger {
    record Interval(long start,long end){}
    // The UI can attach or remove the shield while the accounting worker is busy.
    // Keep its exact boundaries available until that worker persists the closed interval.
    record Cover(String pkg,long start,long finish){}
    private static final Map<String,Cover> live=new HashMap<>();
    static synchronized void opened(String id,String pkg,long start){live.put(id,new Cover(pkg,start,0));}
    static synchronized void closed(String id,long finish){
        Cover cover=live.get(id);if(cover!=null)live.put(id,new Cover(cover.pkg(),cover.start(),finish));
    }
    static synchronized void persisted(String id){live.remove(id);}
    static synchronized Map<String,Cover> snapshot(){return live.isEmpty()?Collections.emptyMap():new HashMap<>(live);}
    static List<Interval> parts(List<Interval> covers,long start,long end){List<Interval> result=new ArrayList<>(),sorted=new ArrayList<>(covers);sorted.sort(Comparator.comparingLong(Interval::start));long cursor=start;for(var cover:sorted){if(cover.end()<=cursor)continue;if(cover.start()>=end)break;if(cover.start()>cursor)result.add(new Interval(cursor,Math.min(end,cover.start())));cursor=Math.max(cursor,cover.end());if(cursor>=end)break;}if(cursor<end)result.add(new Interval(cursor,end));return result;}
    static long visible(List<Interval> covers,long start,long end){long hidden=0,cursor=start;List<Interval> sorted=new ArrayList<>(covers);sorted.sort(Comparator.comparingLong(Interval::start));for(var cover:sorted){long from=Math.max(cursor,cover.start()),to=Math.min(end,cover.end());if(to>from){hidden+=to-from;cursor=to;}}return Math.max(0,end-start-hidden);}
}
