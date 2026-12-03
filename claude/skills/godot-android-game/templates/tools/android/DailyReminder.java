package com.godot.game;

import android.Manifest;
import android.app.Activity;
import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.os.Build;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.Calendar;

/**
 * Up to two reminders a day for the daily puzzle (template: skill godot-android-game, section
 * "Tagesbelohnung und Erinnerungen"; keep the copies equal).
 *
 * The game hands over everything in one JSON string through {@link #configure}: the times
 * (minutes after midnight, one per switched-on slot), the texts in the player's language, and the
 * day the last daily puzzle was solved. That is kept in SharedPreferences, so the receiver can
 * post and plan again without Godot running: after it fired, after a reboot, after an update.
 * A reminder only shows while today's puzzle is still open.
 *
 * Alarms are inexact on purpose (setWindow, 15 minutes): exact ones need a permission of their
 * own, and a plain set() far ahead may be put off by hours. The receiver is declared by
 * addons/daily_reminder (export plugin), together with POST_NOTIFICATIONS and
 * RECEIVE_BOOT_COMPLETED; tools/android/build_android.sh copies this file into android/.
 */
public class DailyReminder extends BroadcastReceiver {
	private static final String PREFS = "daily_reminder";
	private static final String KEY = "config";
	private static final String EXTRA_SLOT = "slot";
	private static final String CHANNEL = "daily";
	private static final int SLOTS = 2;
	private static final int NOTIFICATION_ID = 7301;
	private static final int PERMISSION_REQUEST = 7302;
	private static final long WINDOW_MS = 15L * 60L * 1000L;
	private static final long DAY_MS = 24L * 60L * 60L * 1000L;

	// ---- called from GDScript through JavaClassWrapper

	/** Stores the configuration and plans every slot anew; an empty "times" list cancels all. */
	public static void configure(Context context, String json) {
		Context app = context.getApplicationContext();
		prefs(app).edit().putString(KEY, json).apply();
		plan(app, config(app));
	}

	/** Whether a reminder would show: notifications allowed for the app (and on 13+ granted). */
	public static boolean canNotify(Context context) {
		if (needsPermission(context)) {
			return false;
		}
		NotificationManager manager = context.getSystemService(NotificationManager.class);
		return manager == null || manager.areNotificationsEnabled();
	}

	/** Android 13+ asks the player before an app may post notifications. */
	public static boolean needsPermission(Context context) {
		return Build.VERSION.SDK_INT >= 33 && context.checkSelfPermission(
				Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED;
	}

	public static void requestPermission(final Activity activity) {
		if (Build.VERSION.SDK_INT < 33) {
			return;
		}
		activity.runOnUiThread(() -> activity.requestPermissions(
				new String[] { Manifest.permission.POST_NOTIFICATIONS }, PERMISSION_REQUEST));
	}

	// ---- the receiver: an alarm went off, or the alarms were lost (reboot, update, clock)

	@Override
	public void onReceive(Context context, Intent intent) {
		Context app = context.getApplicationContext();
		JSONObject config = config(app);
		if (config == null) {
			return;
		}
		if (intent != null && intent.hasExtra(EXTRA_SLOT)) {
			post(app, config);
		}
		plan(app, config);
	}

	// ---- inside

	private static SharedPreferences prefs(Context context) {
		return context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
	}

	private static JSONObject config(Context context) {
		try {
			return new JSONObject(prefs(context).getString(KEY, "{}"));
		} catch (Exception e) {
			return null;
		}
	}

	/** Today as days since 1970-01-01 in the local calendar, like DailyManager.today(). */
	private static long today() {
		Calendar now = Calendar.getInstance();
		long local = now.getTimeInMillis() + now.get(Calendar.ZONE_OFFSET) + now.get(Calendar.DST_OFFSET);
		return Math.floorDiv(local, DAY_MS);
	}

	private static PendingIntent alarm(Context context, int slot) {
		Intent intent = new Intent(context, DailyReminder.class).putExtra(EXTRA_SLOT, slot);
		return PendingIntent.getBroadcast(context, slot, intent,
				PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
	}

	private static void plan(Context context, JSONObject config) {
		AlarmManager alarms = context.getSystemService(AlarmManager.class);
		if (alarms == null) {
			return;
		}
		JSONArray times = config == null ? null : config.optJSONArray("times");
		long solved = config == null ? -1 : config.optLong("last_day", -1);
		for (int slot = 0; slot < SLOTS; slot++) {
			PendingIntent pending = alarm(context, slot);
			if (times == null || slot >= times.length()) {
				alarms.cancel(pending);
				continue;
			}
			int minutes = times.optInt(slot, 18 * 60);
			Calendar at = Calendar.getInstance();
			at.set(Calendar.HOUR_OF_DAY, minutes / 60);
			at.set(Calendar.MINUTE, minutes % 60);
			at.set(Calendar.SECOND, 0);
			at.set(Calendar.MILLISECOND, 0);
			// Already past, or today's puzzle is done anyway: tomorrow
			if (at.getTimeInMillis() <= System.currentTimeMillis() || solved == today()) {
				at.add(Calendar.DAY_OF_YEAR, 1);
			}
			alarms.setWindow(AlarmManager.RTC_WAKEUP, at.getTimeInMillis(), WINDOW_MS, pending);
		}
	}

	private static void post(Context context, JSONObject config) {
		long day = today();
		long solved = config.optLong("last_day", -1);
		if (solved == day || !canNotify(context)) {
			return;
		}
		NotificationManager manager = context.getSystemService(NotificationManager.class);
		if (manager == null) {
			return;
		}
		if (Build.VERSION.SDK_INT >= 26) {
			manager.createNotificationChannel(new NotificationChannel(CHANNEL,
					config.optString("channel", "Daily puzzle"), NotificationManager.IMPORTANCE_DEFAULT));
		}
		// The run is still alive if yesterday's puzzle was solved: then the text speaks of it
		String text = solved == day - 1 && config.optString("streak_text", "").length() > 0
				? config.optString("streak_text") : config.optString("text", "");
		Intent open = context.getPackageManager().getLaunchIntentForPackage(context.getPackageName());
		Notification.Builder builder = Build.VERSION.SDK_INT >= 26
				? new Notification.Builder(context, CHANNEL) : new Notification.Builder(context);
		builder.setSmallIcon(smallIcon(context))
				.setContentTitle(config.optString("title", ""))
				.setContentText(text)
				.setStyle(new Notification.BigTextStyle().bigText(text))
				.setColor(0xFFFF823D)
				.setAutoCancel(true);
		if (open != null) {
			builder.setContentIntent(PendingIntent.getActivity(context, 0, open,
					PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
		}
		try {
			// One id for both slots: the evening one replaces the afternoon one
			manager.notify(NOTIFICATION_ID, builder.build());
		} catch (SecurityException e) {
			// Permission taken away in between: nothing to show
		}
	}

	/** The white silhouette from tools/android/res, or the app icon if it is missing. */
	private static int smallIcon(Context context) {
		int id = context.getResources().getIdentifier("ic_stat_reminder", "drawable",
				context.getPackageName());
		return id != 0 ? id : context.getApplicationInfo().icon;
	}
}
