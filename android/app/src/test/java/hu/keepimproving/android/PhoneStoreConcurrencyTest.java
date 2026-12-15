package hu.keepimproving.android;

import android.content.Context;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;
import org.robolectric.annotation.SQLiteMode;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class) @Config(sdk=35) @SQLiteMode(SQLiteMode.Mode.NATIVE)
public class PhoneStoreConcurrencyTest {
    @Test public void closingOneCallerTwicePreservesTheOtherCallersTransaction() {
        Context context=RuntimeEnvironment.getApplication();
        try(PhoneStore collector=new PhoneStore(context)){
            collector.put("name","Saved name");
            var db=collector.getWritableDatabase();
            db.beginTransaction();
            try{
                PhoneStore settings=new PhoneStore(context);
                assertEquals("Saved name",settings.get("name","missing"));
                settings.close();
                settings.close();
                collector.put("name","Uncommitted");
            }finally{db.endTransaction();}
        }
        try(PhoneStore reopened=new PhoneStore(context)){
            assertEquals("Saved name",reopened.get("name","missing"));
        }
    }
    @Test public void openingBudgetPageDuringCollectionReadsOnlyCommittedSettings() throws Exception {
        Context context=RuntimeEnvironment.getApplication();
        var ui=Executors.newSingleThreadExecutor();
        try(PhoneStore collector=new PhoneStore(context)){
            collector.put("name","Saved name");
            var db=collector.getWritableDatabase();
            db.beginTransaction();
            try{
                collector.put("name","Pending name");
                var name=ui.submit(()->{
                    try(PhoneStore reader=new PhoneStore(context)){return reader.get("name","missing");}
                });
                assertEquals("Saved name",name.get(3,TimeUnit.SECONDS));
                assertEquals("Pending name",collector.get("name","missing"));
                db.setTransactionSuccessful();
            }finally{db.endTransaction();}
        }finally{ui.shutdownNow();}
        try(PhoneStore reopened=new PhoneStore(context)){assertEquals("Pending name",reopened.get("name","missing"));}
    }
}
