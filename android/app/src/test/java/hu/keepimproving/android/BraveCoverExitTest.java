package hu.keepimproving.android;

import android.content.Intent;
import android.provider.Browser;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.annotation.Config;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class) @Config(sdk=35)
public class BraveCoverExitTest {
    @Test @Config(shadows={PhoneSharedTest.Usage.class})
    public void homeBehindNativeCoverReleasesAndBraveUsesItsOwnExhaustedSiteRule()throws Exception{
        var shieldController=org.robolectric.Robolectric.buildService(ShieldService.class).create();
        var siteController=org.robolectric.Robolectric.buildService(BraveSiteService.class).create();
        var shield=shieldController.get();var site=siteController.get();
        var shadow=org.robolectric.Shadows.shadowOf(site);
        String reader="com.example.reader",home="com.example.home",brave=BraveSiteTracker.PACKAGE;
        try(PhoneStore store=new PhoneStore(shield)){
            store.put("enabled","true");
            android.provider.Settings.Secure.putString(shield.getContentResolver(),android.provider.Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES,
                new android.content.ComponentName(shield,BraveSiteService.class).flattenToString());
            store.saveRule("budget",PhoneRules.budget().put("name","Reader").put("minutes",0).put("apps",new org.json.JSONArray().put(reader)));
            var rule=PhoneSharedTest.budget(PhoneSharedTest.scope("all","")).put("name","Exhausted site").put("seconds",0)
                .put("members",new org.json.JSONArray().put(new org.json.JSONObject().put("kind","site").put("value","example.com")));
            var records=new org.json.JSONObject().put(PhoneSharedTest.RULE,PhoneSharedTest.record("budget",rule,1));
            PhoneShared.merge(store,PhoneSharedTest.incoming(store,records,new org.json.JSONArray()),PhoneSharedTest.CODE);
            shield.onServiceConnected();settle();
            ShieldService.confirmApplication(reader);settle();assertEquals(reader,ShieldService.coveredPackage());
            var overlay=android.view.accessibility.AccessibilityNodeInfo.obtain();overlay.setPackageName(shield.getPackageName());
            shadow.setRootInActiveWindow(overlay);
            var window=android.view.accessibility.AccessibilityWindowInfo.obtain();
            var application=org.robolectric.Shadows.shadowOf(window);
            application.setType(android.view.accessibility.AccessibilityWindowInfo.TYPE_APPLICATION);
            var launcher=android.view.accessibility.AccessibilityNodeInfo.obtain();launcher.setPackageName(home);
            application.setRoot(launcher);shadow.setWindows(java.util.List.of(window));
            var probe=BraveSiteService.class.getDeclaredMethod("probe");probe.setAccessible(true);probe.invoke(site);
            assertEquals(home,ShieldService.foregroundPackage());assertEquals("",ShieldService.coveredPackage());settle();
            var browser=android.view.accessibility.AccessibilityNodeInfo.obtain();browser.setPackageName(brave);
            shadow.setRootInActiveWindow(browser);probe.invoke(site);
            assertEquals(brave,ShieldService.foregroundPackage());
            CollectionJob.WORK.submit(()->BraveSiteTracker.observe(shield,"example.com",System.currentTimeMillis())).get();
            settle();
            assertEquals(brave,ShieldService.coveredPackage());
            var decision=CollectionJob.WORK.submit(()->PhoneRuntime.refresh(shield,false).decision()).get();
            assertTrue(decision.blocked());assertTrue(decision.siteOnly());assertEquals("Exhausted site",decision.title());
        }finally{siteController.destroy();shieldController.destroy();settle();}
    }
    private static void settle()throws Exception{
        for(int i=0;i<4;i++){
            CollectionJob.WORK.submit(()->{}).get(15,java.util.concurrent.TimeUnit.SECONDS);
            org.robolectric.Shadows.shadowOf(android.os.Looper.getMainLooper()).idle();
        }
    }
    @Test public void escapeIntentTargetsOnlyBraveAndLoadsNoWebsite(){
        Intent intent=ShieldService.blankTabIntent();
        assertEquals(Intent.ACTION_VIEW,intent.getAction());
        assertEquals(BraveSiteTracker.PACKAGE,intent.getPackage());
        assertEquals("about:blank",intent.getDataString());
        assertTrue(intent.getBooleanExtra(Browser.EXTRA_CREATE_NEW_TAB,false));
        assertEquals(Intent.FLAG_ACTIVITY_NEW_TASK,intent.getFlags());
    }

    @Test public void onlyKnownCommittedBlankAddressIsAnEscapeAcknowledgment(){
        assertTrue(BraveSiteService.reportsBlank("about:blank"));
        assertTrue(BraveSiteService.reportsBlank("about:blank. A kapcsolat nem biztonságos"));
        assertFalse(BraveSiteService.reportsBlank(null));
        assertFalse(BraveSiteService.reportsBlank(""));
        assertFalse(BraveSiteService.reportsBlank("chess.com"));
        assertFalse(BraveSiteService.reportsBlank("about:blank.example.com"));
        assertFalse(BraveSiteService.reportsBlank("about:blank/other"));
    }

    @Test public void appWideRestrictionsNeverOfferASiteEscape(){
        String brave=BraveSiteTracker.PACKAGE;
        assertTrue(PhoneRuntime.siteEscape(brave,"chess.com",false));
        assertFalse(PhoneRuntime.siteEscape(brave,"chess.com",true));
        assertFalse(PhoneRuntime.siteEscape(brave,"",false));
        assertFalse(PhoneRuntime.siteEscape("com.example.reader","chess.com",false));
    }
}
