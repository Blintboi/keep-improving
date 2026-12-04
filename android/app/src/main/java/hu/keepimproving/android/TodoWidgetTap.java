package hu.keepimproving.android;

import android.app.Activity;
import android.appwidget.AppWidgetManager;
import android.content.Intent;
import android.os.Bundle;

/** Collection rows share one launcher PendingIntent template. */
public final class TodoWidgetTap extends Activity {
    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        Intent tap=getIntent();
        String operation=tap.getStringExtra("operation");
        if ("check".equals(operation)) {
            sendBroadcast(new Intent(this,TodoWidget.class).setAction(TodoWidget.CHECK).putExtras(tap));
        } else if ("open".equals(operation)) {
            startActivity(TodoWidget.tasks(this,tap.getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID,0)));
        }
        finish();
    }
}
