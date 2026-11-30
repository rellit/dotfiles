#!/usr/bin/env python3
"""Add --deploy[=TRACK] to a native app's tools/android/build_android.sh (skill android-build-tools layout).

  python3 ~/.claude/skills/android-play-deploy/patch_build_script.py <project> [--flavor-guard]

Idempotent: a script that already knows --deploy is left alone. Also copies templates/play_deploy.py to
tools/android/play_deploy.py (always, so a re-run updates it). --flavor-guard: the script has a FLAVOR
variable (Somnus); --deploy then only takes the Play flavor "ads".
"""
import argparse
import re
import stat
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent

USAGE_OLD = "#   --install          install the APK on the connected device via adb afterwards (APK only)\n"
USAGE_NEW = USAGE_OLD + """#   --deploy[=TRACK]   then upload the AAB to Google Play, write the release notes and send it for review
#                      (implies --aab, release only). TRACK: production (default, alias prod), beta, alpha,
#                      internal. Release notes: docs/store/release-notes.md or changelog_<version> strings;
#                      service account and options: tools/android/play_deploy.py --help
"""

PARSE_OLD = "\t\t--aab) FORMAT=\"aab\"; shift ;;\n"
PARSE_NEW = PARSE_OLD + """\t\t--deploy) DEPLOY="production"; FORMAT="aab"; shift ;;
\t\t--deploy=*) DEPLOY="${1#--deploy=}"; DEPLOY="${DEPLOY:-production}"; FORMAT="aab"; shift ;;
"""

VAR_OLD = 'FORMAT="apk"\n'
VAR_NEW = 'FORMAT="apk"\nDEPLOY=""\n'

CHECK_OLD = '[[ "$FORMAT" == "apk" || $INSTALL -eq 0 ]] || fail "--install needs an APK; AABs are installed through Google Play"\n'
CHECK_NEW = CHECK_OLD + '[[ -z "$DEPLOY" || "$MODE" == "release" ]] || fail "--deploy needs a release build (Play only takes the release key)"\n'
FLAVOR_GUARD = '[[ -z "$DEPLOY" || "$FLAVOR" == "ads" ]] || fail "--deploy uploads the Play flavor; leave out --flavor $FLAVOR"\n'

VERSION_OLD = """if [[ -n "$VERSION_CODE" ]]; then
	[[ "$VERSION_CODE" =~ ^[0-9]+$ ]] || fail "--version-code must be a number"
	[[ "$VERSION_CODE" -ge "$current_code" ]] || fail "versionCode must not shrink ($current_code -> $VERSION_CODE)"
	write_property "$VERSION_FILE" versionCode "$VERSION_CODE"
else
	VERSION_CODE="$current_code"
fi
if [[ -n "$VERSION_NAME" ]]; then
	write_property "$VERSION_FILE" versionName "$VERSION_NAME"
else
	VERSION_NAME="$(read_property "$VERSION_FILE" versionName)"
	[[ -n "$VERSION_NAME" ]] || fail "versionName missing in $VERSION_FILE"
fi
"""
VERSION_NEW = """NEW_CODE=""
if [[ -n "$VERSION_CODE" ]]; then
	[[ "$VERSION_CODE" =~ ^[0-9]+$ ]] || fail "--version-code must be a number"
	[[ "$VERSION_CODE" -ge "$current_code" ]] || fail "versionCode must not shrink ($current_code -> $VERSION_CODE)"
	NEW_CODE="$VERSION_CODE"
else
	VERSION_CODE="$current_code"
fi
NEW_NAME="$VERSION_NAME"
if [[ -z "$VERSION_NAME" ]]; then
	VERSION_NAME="$(read_property "$VERSION_FILE" versionName)"
	[[ -n "$VERSION_NAME" ]] || fail "versionName missing in $VERSION_FILE"
fi

# ---- Google Play: service account key and release notes are checked before anything is written or built,
# so missing release notes stop the run before the versionCode is bumped (skill android-play-deploy)
if [[ -n "$DEPLOY" ]]; then
	python3 "$ROOT/tools/android/play_deploy.py" --check --track "$DEPLOY" \\
		--version-code "$VERSION_CODE" --version-name "$VERSION_NAME" || fail "not ready for Google Play (see above)"
fi
[[ -z "$NEW_CODE" ]] || write_property "$VERSION_FILE" versionCode "$NEW_CODE"
[[ -z "$NEW_NAME" ]] || write_property "$VERSION_FILE" versionName "$NEW_NAME"
"""

INSTALL_OLD = """if [[ $INSTALL -eq 1 ]]; then
	step "Installing on device"
	adb install -r "$OUT"
fi
"""
INSTALL_NEW = INSTALL_OLD + """
if [[ -n "$DEPLOY" ]]; then
	step "Google Play ($DEPLOY)"
	python3 "$ROOT/tools/android/play_deploy.py" "$OUT" --track "$DEPLOY" \\
		|| fail "the build is fine, the upload is not; once fixed: tools/android/play_deploy.py $OUT --track $DEPLOY"
fi
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("project", type=Path)
    parser.add_argument("--flavor-guard", action="store_true")
    args = parser.parse_args()
    project = args.project.expanduser().resolve()
    script = project / "tools/android/build_android.sh"
    deploy = project / "tools/android/play_deploy.py"
    deploy.write_text((SKILL / "templates/play_deploy.py").read_text())
    deploy.chmod(deploy.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    print(f"wrote {deploy.relative_to(project)}")
    text = script.read_text()
    if "--deploy)" in text:
        print(f"{script.relative_to(project)} already has --deploy")
        return 0
    steps = [(USAGE_OLD, USAGE_NEW), (PARSE_OLD, PARSE_NEW), (VAR_OLD, VAR_NEW),
             (CHECK_OLD, CHECK_NEW + (FLAVOR_GUARD if args.flavor_guard else "")),
             (VERSION_OLD, VERSION_NEW), (INSTALL_OLD, INSTALL_NEW)]
    for old, new in steps:
        if text.count(old) != 1:
            print(f"ERROR: {script}: expected exactly one of:\n{old}", file=sys.stderr)
            return 1
        text = text.replace(old, new)
    # --help prints the header comment: lines 2 up to the one before "set -euo pipefail"
    lines = text.splitlines()
    end = next(i for i, line in enumerate(lines, 1) if line.startswith("set -euo pipefail")) - 1
    text = re.sub(r"-h\|--help\) sed -n '2,\d+p'", f"-h|--help) sed -n '2,{end}p'", text)
    script.write_text(text)
    print(f"patched {script.relative_to(project)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
