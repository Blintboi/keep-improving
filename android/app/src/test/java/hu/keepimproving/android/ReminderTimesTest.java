package hu.keepimproving.android;

import static org.junit.Assert.*;
import java.time.*;
import java.util.*;
import android.app.NotificationManager;
import org.json.*;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.*;
import org.robolectric.annotation.Config;

@RunWith(RobolectricTestRunner.class) @Config(sdk=35)
public class ReminderTimesTest {
    @Test public void twoEveningAlarmsAreIndependentlyDeliveredAndDoNotReplay() throws Exception {
        var context=RuntimeEnvironment.getApplication();
        Shadows.shadowOf(context).grantPermissions(android.Manifest.permission.POST_NOTIFICATIONS);
        var rule=PhoneRules.reminder().put("title","Evening").put("text","Rest")
                .put("clock",1370).put(ReminderTimes.EXTRA,new JSONArray("[1380]"));
        String day=LocalDate.now().toString();
        long first=PhoneRules.clock(day,1370,0,ZoneId.systemDefault()), second=first+600000;
        try(var store=new PhoneStore(context)){store.saveReminderBatch(rule);}
        PhoneRuntime.refresh(context,false,new PhoneFocus.Time(first,1000,1));
        var manager=Shadows.shadowOf(context.getSystemService(NotificationManager.class));
        var items=ReminderTimes.separate(rule,"clock");
        String firstId="reminder:"+items.get(0).getString("id")+":"+day,secondId="reminder:"+items.get(1).getString("id")+":"+day;
        assertNotNull(manager.getNotification(PhoneNotifications.identifier(firstId)));
        assertNull(manager.getNotification(PhoneNotifications.identifier(secondId)));
        PhoneRuntime.refresh(context,false,new PhoneFocus.Time(second,601000,1));
        assertNotNull(manager.getNotification(PhoneNotifications.identifier(secondId)));
        PhoneRuntime.refresh(context,false,new PhoneFocus.Time(second,601000,1));
        try(var store=new PhoneStore(context);
            var receipts=store.getReadableDatabase().rawQuery("SELECT COUNT(*) FROM notices WHERE id IN (?,?)",new String[]{firstId,secondId})){
            assertTrue(receipts.moveToFirst());
            assertEquals(2,receipts.getInt(0));
        }
    }

    @Test public void remoteBatchQueuesOrdinaryIndependentCommandsOrNoneOnConflict() throws Exception {
        var pc=new JSONObject().put("device","a".repeat(32)).put("hashes",new JSONObject()).put("empty_hash","e".repeat(64));
        var draft=new JSONObject().put("id","b".repeat(32)).put("trigger","time").put("minute",1370).put(ReminderTimes.EXTRA,new JSONArray("[1380]"));
        try(var store=new PhoneStore(RuntimeEnvironment.getApplication())){
            var second=ReminderTimes.separate(draft,"minute").get(1);
            PhoneCompanion.queue(store,pc,"notification",second.getString("id"),second);
            assertThrows(IllegalStateException.class,()->PhoneCompanion.queueReminders(store,pc,draft));
            assertEquals(1,PhoneCompanion.commands(store).length());
            store.getWritableDatabase().delete("commands",null,null);
            PhoneCompanion.queueReminders(store,pc,draft);
            var commands=PhoneCompanion.commands(store);
            assertEquals(2,commands.length());
            var times=new HashSet<Integer>();
            for(int i=0;i<2;i++){
                var command=commands.getJSONObject(i);
                var rule=command.getJSONObject("value");
                assertEquals(command.getString("key"),rule.getString("id"));
                assertFalse(rule.has(ReminderTimes.EXTRA));
                times.add(rule.getInt("minute"));
            }
            assertEquals(Set.of(1370,1380),times);
        }
    }

    @Test public void batchRejectsDuplicatesAndRollsBackOnFailure() throws Exception {
        var rule=PhoneRules.reminder().put("title","Evening").put("clock",1370);
        try(var store=new PhoneStore(RuntimeEnvironment.getApplication())){
            rule.put(ReminderTimes.EXTRA,new JSONArray("[1370]"));
            assertThrows(IllegalArgumentException.class,()->store.saveReminderBatch(rule));
            rule.put(ReminderTimes.EXTRA,new JSONArray("[1380]"));
            var items=ReminderTimes.separate(rule,"clock");
            store.getWritableDatabase().execSQL("CREATE TRIGGER reject_second BEFORE INSERT ON rules WHEN NEW.id='"+items.get(1).getString("id")+"' BEGIN SELECT RAISE(ABORT,'test failure'); END");
            assertThrows(android.database.SQLException.class,()->store.saveReminderBatch(rule));
            assertEquals(0,store.rules("reminder").length());
        }
    }

    @Test public void editingOldSharedReminderCreatesIndependentSharedIdentities() throws Exception {
        try(var store=new PhoneStore(RuntimeEnvironment.getApplication())){
            store.snapshot(PhoneSharedTest.CODE);
            var scope=PhoneSharedTest.scope("all",null);
            scope.remove("accounting");
            var rule=PhoneRules.reminder().put("title","Evening").put("clock",1370).put("days",42).put("devices",scope);
            store.saveRule("reminder",rule);
            var draft=store.rules("reminder").getJSONObject(0);
            String originalShared=draft.getString("_shared");
            draft.put(ReminderTimes.EXTRA,new JSONArray("[1380]")).put(ReminderTimes.BATCH,"f".repeat(32));
            store.saveReminderBatch(draft);
            var saved=store.rules("reminder");
            assertEquals(2,saved.length());
            assertEquals(originalShared,saved.getJSONObject(0).getString("_shared"));
            var second=saved.getJSONObject(1);
            assertNotEquals(originalShared,second.getString("_shared"));
            assertEquals(42,second.getInt("days"));
            assertFalse(second.has(ReminderTimes.BATCH));
            store.saveRule("reminder",second.put("title","Independent").put("clock",1390));
            var next=store.rules("reminder").getJSONObject(0);
            store.saveReminderBatch(next.put(ReminderTimes.EXTRA,new JSONArray("[1380]")).put(ReminderTimes.BATCH,"e".repeat(32)));
            saved=store.rules("reminder");
            assertEquals(3,saved.length());
            assertEquals("Independent",saved.getJSONObject(1).getString("title"));
            assertEquals(1390,saved.getJSONObject(1).getInt("clock"));
            assertEquals(1380,saved.getJSONObject(2).getInt("clock"));
            assertEquals(3,store.snapshot(PhoneSharedTest.CODE).getJSONObject("scoped_rules_v2").getJSONObject("records").length());
        }
    }
}
