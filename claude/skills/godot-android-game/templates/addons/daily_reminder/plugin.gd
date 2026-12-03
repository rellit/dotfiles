@tool
extends EditorPlugin

# The daily reminders (scripts/reminders.gd) are posted by a broadcast receiver of our own,
# tools/android/DailyReminder.java, which build_android.sh copies into android/. Android only
# delivers to a receiver the manifest names, and android/ is regenerated with every new build
# template, so the receiver and the two permissions it needs go in through an export plugin:
# POST_NOTIFICATIONS (asked for at runtime on Android 13+) and RECEIVE_BOOT_COMPLETED (alarms do
# not survive a reboot, the receiver plans them again).
#
# Godot only merges these manifest contents into Gradle builds (gradle_build/use_gradle_build=true),
# which both presets are.

var _export_plugin: DailyReminderExportPlugin

func _enter_tree() -> void:
	_export_plugin = DailyReminderExportPlugin.new()
	add_export_plugin(_export_plugin)

func _exit_tree() -> void:
	remove_export_plugin(_export_plugin)
	_export_plugin = null


class DailyReminderExportPlugin extends EditorExportPlugin:
	const PERMISSIONS := (
		'<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />\n'
		+ '<uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />\n')
	# Not exported: the alarms are the app's own, and the system broadcasts reach it anyway
	const RECEIVER := (
		'<receiver android:name="com.godot.game.DailyReminder" android:exported="false">\n'
		+ '\t<intent-filter>\n'
		+ '\t\t<action android:name="android.intent.action.BOOT_COMPLETED" />\n'
		+ '\t\t<action android:name="android.intent.action.MY_PACKAGE_REPLACED" />\n'
		+ '\t\t<action android:name="android.intent.action.TIMEZONE_CHANGED" />\n'
		+ '\t\t<action android:name="android.intent.action.TIME_SET" />\n'
		+ '\t</intent-filter>\n'
		+ '</receiver>\n')

	func _supports_platform(platform: EditorExportPlatform) -> bool:
		return platform is EditorExportPlatformAndroid

	func _get_android_manifest_element_contents(_platform: EditorExportPlatform, _debug: bool) -> String:
		return PERMISSIONS

	func _get_android_manifest_application_element_contents(_platform: EditorExportPlatform, _debug: bool) -> String:
		return RECEIVER

	func _get_name() -> String:
		return "DailyReminder"
