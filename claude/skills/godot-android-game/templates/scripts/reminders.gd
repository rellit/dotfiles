class_name Reminders
extends RefCounted

## Up to two reminders a day for the daily puzzle, each with a time of its own,
## off until the player says yes. What a reminder says and when it comes goes to
## Android in one go (`apply`); Android keeps it and posts on its own, also when
## the game has not been opened for days — but only while today's puzzle is
## still unsolved. Kept in `settings.cfg`, section `reminders`.
##
## Template: skill godot-android-game ("Tagesbelohnung und Erinnerungen"), with
## tools/android/DailyReminder.java and addons/daily_reminder.

const SECTION := "reminders"
const SLOTS := 2
## Late afternoon, and once more in the evening for whoever missed the first.
const DEFAULT_TIMES: Array[int] = [18 * 60, 20 * 60 + 30]
## The time steps along in half hours.
const STEP := 30
const JAVA_CLASS := "com.godot.game.DailyReminder"

var enabled: Array[bool] = [false, false]
var times: Array[int] = DEFAULT_TIMES.duplicate()
## Whether the player has been asked once, after a daily puzzle; whatever the
## answer was, they are not asked again — the settings are there for that.
var asked := false
## What the last `apply` sent, for the tests and for desktop, where there is no
## Android to send it to.
var last_config: Dictionary = {}

var _java: Object = null


func load_from(config: ConfigFile) -> void:
	asked = bool(config.get_value(SECTION, "asked", false))
	for slot in SLOTS:
		enabled[slot] = bool(config.get_value(SECTION, "on_%d" % (slot + 1), false))
		times[slot] = clamp_time(int(config.get_value(SECTION, "time_%d" % (slot + 1),
				DEFAULT_TIMES[slot])))


func save_to(config: ConfigFile) -> void:
	config.set_value(SECTION, "asked", asked)
	for slot in SLOTS:
		config.set_value(SECTION, "on_%d" % (slot + 1), enabled[slot])
		config.set_value(SECTION, "time_%d" % (slot + 1), times[slot])


func any_enabled() -> bool:
	return enabled.has(true)


## Moves the time of a slot on by `steps` half hours, round the clock.
func step_time(slot: int, steps: int) -> void:
	times[slot] = clamp_time(times[slot] + steps * STEP)


static func clamp_time(minutes: int) -> int:
	return posmod(int(round(minutes / float(STEP))) * STEP, 24 * 60)


static func time_text(minutes: int) -> String:
	return "%02d:%02d" % [minutes / 60, minutes % 60]


## The time to suggest when the player says yes to being reminded: the time
## they are playing now, a little later, as that is evidently when they have a
## moment — unless that is the middle of the night.
static func suggested_time(now_minutes: int) -> int:
	var time := clamp_time(now_minutes + STEP)
	if time < 9 * 60 or time > 21 * 60 + 30:
		return DEFAULT_TIMES[0]
	return time


## Whether reminders can actually reach the player. Off Android there is no
## notification to show, so the settings are kept but nothing is planned.
func supported() -> bool:
	return _android() != null


## Whether the player has to allow notifications first (Android 13+), or has
## switched them off for the game.
func blocked() -> bool:
	var java := _android()
	if java == null:
		return false
	return not bool(java.canNotify(_context()))


func needs_permission() -> bool:
	var java := _android()
	return java != null and bool(java.needsPermission(_context()))


func request_permission() -> void:
	var java := _android()
	if java == null:
		return
	var activity: Object = Engine.get_singleton("AndroidRuntime").getActivity()
	if activity != null:
		java.requestPermission(activity)


## Hands the plan to Android: the switched-on times, what the reminder says,
## and the day the last daily puzzle was solved, so a reminder for a day that
## is already done stays quiet. `streak` is the run as of `last_day`.
func apply(last_day: int, streak: int) -> void:
	var planned: Array[int] = []
	for slot in SLOTS:
		if enabled[slot] and not planned.has(times[slot]):
			planned.append(times[slot])
	planned.sort()
	var streak_text := ""
	if streak > 0:
		# Game-specific: the gift-day rule of section 6b
		if Economy.is_gift_day(streak + 1):
			streak_text = _t("Day %d of your streak brings a surprise box. Today's puzzle is ready!") % (streak + 1)
		else:
			streak_text = _t("Keep your %d-day streak going: today's puzzle is ready.") % streak
	last_config = {
		"times": planned,
		"last_day": last_day,
		"channel": _t("Daily puzzle"),
		"title": _t("Today's puzzle is waiting"),
		"text": _t("A new puzzle, the same for everybody. Solve it and start a streak."),
		"streak_text": streak_text,
	}
	var java := _android()
	if java == null:
		return
	java.configure(_context(), JSON.stringify(last_config))
	if JavaClassWrapper.get_exception() != null:
		push_warning("Reminders: %s" % str(JavaClassWrapper.get_exception()))


func _android() -> Object:
	if _java != null:
		return _java
	if not OS.has_feature("android") or not Engine.has_singleton("AndroidRuntime"):
		return null
	_java = JavaClassWrapper.wrap(JAVA_CLASS)
	if JavaClassWrapper.get_exception() != null:
		# An APK built without the receiver (Godot's own template): no reminders
		_java = null
	return _java


func _context() -> Object:
	return Engine.get_singleton("AndroidRuntime").getApplicationContext()


static func _t(text: String) -> String:
	return String(TranslationServer.translate(text))
