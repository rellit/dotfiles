#!/usr/bin/env python3
"""Upload a release AAB to Google Play, write its release notes and send it for review.

Usage: tools/android/play_deploy.py [AAB] [options]
  AAB                  the bundle to upload (default: dist/<slug>-<version>-<code>-release.aab for the
                       version in version.properties, as tools/android/build_android.sh release --aab writes it)
  --track T            production (default, alias prod), beta (open testing, alias open), alpha
                       (closed testing, alias closed), internal, or the name of a custom closed track
  --rollout F          staged rollout to the fraction F (0 < F < 1) instead of everyone
  --validate           do everything except publishing: Google checks the edit, then it is thrown away
  --replace-in-review  if other changes are still in review, withdraw them and send everything again
                       (default: stop with an error and change nothing)
  --no-review          commit without sending for review; send it from the Play Console later
  --draft              put the release in the track as a draft (no rollout, nothing sent for review);
                       countries/regions and sending it for review are then done in the Play Console
  --check              only check what can be checked offline: service account key and release notes
  --version-code N, --version-name X
                       with --check: the version to check (default: taken from the AAB name)

Release notes (native Android apps; skill android-play-deploy), German and English, at most 500 characters
each, from the first of:
  1. docs/store/release-notes.md, the section "## <versionName> (<versionCode>)" with a "### de" and a
     "### en" part (several lines become "• " lines);
  2. the string resource changelog_<versionName with _ for .> (e.g. changelog_1_0_2) in the app module's
     values folders: German from values-de (or values, when the app's default language is German and
     English lives in values-en), English from values (or values-en).
Every de-* listing language gets the German text, every en-* language the English one.

New app: for an app that has never been published Google only takes draft releases ("Only releases
with status draft may be created on draft app"). The script then switches to --draft by itself, in the
same edit, so the bundle is uploaded only once. Afterwards, in the Play Console: the track's
countries/regions, then edit the draft release, check it, save, and send the changes for review in the
Publishing overview. The app itself can only be created in the Play Console.

Credentials: the JSON key of a Google Cloud service account that is invited in the Play Console
(Users and permissions) with release rights for the app. Path: $PLAY_SERVICE_ACCOUNT_JSON, default
~/.android-keystores/play-service-account.json (mode 600, never inside a repository).
Uses only the Python standard library and openssl. App module: $APP_MODULE, default app.
Derived from the godot-android-game version (same API part); kept in step by hand.
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
API = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
UPLOAD_API = "https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications"
TOKEN_URL = "https://oauth2.googleapis.com/token"
SCOPE = "https://www.googleapis.com/auth/androidpublisher"
DEFAULT_KEY = Path.home() / ".android-keystores" / "play-service-account.json"
NOTES_LIMIT = 500
TRACK_ALIASES = {"prod": "production", "open": "beta", "closed": "alpha"}


class DeployError(Exception):
    pass


class ApiError(DeployError):
    def __init__(self, status: int, body: str):
        self.status = status
        self.body = body
        message = body.strip()
        try:
            data = json.loads(body)
            error = data.get("error")
            if isinstance(error, dict):
                message = error.get("message") or message
            elif error:
                message = f"{error}: {data.get('error_description', '')}".rstrip(": ")
        except ValueError:
            pass
        super().__init__(f"HTTP {status}: {message}")


# ---- project files

APP_MODULE = os.environ.get("APP_MODULE", "app")


def package_name() -> str:
    for name in ("build.gradle.kts", "build.gradle"):
        gradle = ROOT / APP_MODULE / name
        if gradle.is_file():
            match = re.search(r'applicationId\s*=?\s*"([^"]+)"', gradle.read_text(encoding="utf-8"))
            if match:
                return match.group(1)
    raise DeployError(f"no applicationId in {APP_MODULE}/build.gradle.kts")


def read_properties(path: Path) -> dict[str, str]:
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"\s*([\w.]+)\s*[=:]\s*(.*?)\s*$", line)
        if match and not line.lstrip().startswith(("#", "!")):
            values[match[1]] = match[2]
    return values


def project_version() -> tuple[int, str]:
    path = ROOT / "version.properties"
    if not path.is_file():
        raise DeployError("version.properties missing (skill android-build-tools)")
    props = read_properties(path)
    code, name = props.get("versionCode", ""), props.get("versionName", "")
    if not code.isdigit() or not name:
        raise DeployError("no versionCode / versionName in version.properties")
    return int(code), name


AAB_NAME = re.compile(r"(?P<slug>[^-]+)-(?P<name>.+)-(?P<code>\d+)-release\.aab")


def default_aab() -> Path:
    code, name = project_version()
    found = sorted((ROOT / "dist").glob(f"*-{name}-{code}-release.aab"))
    if len(found) != 1:
        raise DeployError(f"no release AAB for {name} ({code}) in dist/; build it with "
            "tools/android/build_android.sh release --aab, or name the file")
    return found[0]


def aab_version(aab: Path) -> tuple[int, str]:
    match = AAB_NAME.fullmatch(aab.name)
    if not match:
        raise DeployError(f"{aab.name} is not a release AAB from build_android.sh (<slug>-<version>-<code>-release.aab)")
    return int(match["code"]), match["name"]


# ---- release notes

NOTES_FILE = "docs/store/release-notes.md"


def notes_text(lines: list[str]) -> str:
    lines = [line.strip().lstrip("•-* ").strip() for line in lines if line.strip()]
    return lines[0] if len(lines) == 1 else "\n".join(f"• {line}" for line in lines)


def notes_from_markdown(code: int, name: str) -> dict[str, str] | None:
    path = ROOT / NOTES_FILE
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    heading = re.search(rf"^##\s+{re.escape(name)}\s*\((\d+)\)\s*$", text, re.M)
    if not heading:
        return None
    if int(heading[1]) != code:
        raise DeployError(f"{NOTES_FILE}: the section for {name} says versionCode {heading[1]}, the build is {code}")
    end = re.search(r"^##\s", text[heading.end():], re.M)
    body = text[heading.end():heading.end() + end.start()] if end else text[heading.end():]
    notes = {}
    for part in re.finditer(r"^###\s+(de|en)\s*$(.*?)(?=^###\s|\Z)", body, re.M | re.S):
        lines = [line for line in part[2].splitlines() if not line.strip().startswith("<!--")]
        if notes_text(lines):
            notes[part[1]] = notes_text(lines)
    missing = [lang for lang in ("de", "en") if lang not in notes]
    if missing:
        raise DeployError(f"{NOTES_FILE}: the section for {name} ({code}) has no " + " and no ".join(f"### {m}" for m in missing))
    return notes


def android_string(path: Path, key: str) -> str | None:
    if not path.is_file():
        return None
    match = re.search(rf'<string\s+name="{re.escape(key)}"[^>]*>(.*?)</string>', path.read_text(encoding="utf-8"), re.S)
    if not match:
        return None
    value = re.sub(r"<[^>]+>", "", match[1]).strip()
    if len(value) >= 2 and value[0] == value[-1] == '"':
        value = value[1:-1]
    value = re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t"}.get(m[1], m[1]), value)
    return value.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'").replace("&amp;", "&")


def notes_from_resources(name: str) -> dict[str, str] | None:
    res = ROOT / APP_MODULE / "src" / "main" / "res"
    key = "changelog_" + re.sub(r"[^0-9A-Za-z]", "_", name)
    if (res / "values-de").is_dir():
        german, english = res / "values-de" / "strings.xml", res / "values" / "strings.xml"
    else:
        german, english = res / "values" / "strings.xml", res / "values-en" / "strings.xml"
    notes = {"de": android_string(german, key), "en": android_string(english, key)}
    if not any(notes.values()):
        return None
    missing = [lang for lang, text in notes.items() if not text]
    if missing:
        raise DeployError(f"the string {key} has no {' and no '.join(missing)} text in {APP_MODULE}/src/main/res")
    return notes


def release_notes(code: int, name: str) -> dict[str, str]:
    notes = notes_from_markdown(code, name) or notes_from_resources(name)
    if not notes:
        raise DeployError(f"no release notes for {name} ({code}): add a section \"## {name} ({code})\" with "
            f"\"### de\" and \"### en\" to {NOTES_FILE}")
    for language, text in notes.items():
        if len(text) > NOTES_LIMIT:
            raise DeployError(f"the {language} release notes for {name} ({code}) have {len(text)} characters, "
                f"Google Play takes {NOTES_LIMIT}")
    return notes


# ---- Google authentication (service account JWT, signed by openssl)

def key_path() -> Path:
    return Path(os.environ.get("PLAY_SERVICE_ACCOUNT_JSON") or DEFAULT_KEY).expanduser()


def load_key() -> dict:
    path = key_path()
    if not path.is_file():
        raise DeployError(f"no service account key at {path} (set PLAY_SERVICE_ACCOUNT_JSON, setup: "
            "see the godot-android-game skill, section 14 – same key for all apps)")
    if path.stat().st_mode & 0o077:
        print(f"WARNING: {path} is readable by others; run: chmod 600 {path}", file=sys.stderr)
    try:
        key = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        key = {}
    if key.get("type") != "service_account" or not key.get("client_email") or not key.get("private_key"):
        raise DeployError(f"{path} is not the JSON key of a service account")
    return key


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def sign_rs256(data: bytes, private_key_pem: str) -> bytes:
    # The key reaches openssl through a pipe, so it is never written to disk
    read_fd, write_fd = os.pipe()
    try:
        os.write(write_fd, private_key_pem.encode())
        os.close(write_fd)
        write_fd = -1
        result = subprocess.run(["openssl", "dgst", "-sha256", "-sign", f"/dev/fd/{read_fd}"],
            input=data, capture_output=True, pass_fds=(read_fd,))
    finally:
        os.close(read_fd)
        if write_fd >= 0:
            os.close(write_fd)
    if result.returncode != 0 or not result.stdout:
        raise DeployError("openssl could not sign with the service account key: " + result.stderr.decode(errors="replace").strip())
    return result.stdout


def access_token(key: dict) -> str:
    now = int(time.time())
    header = b64url(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    claims = b64url(json.dumps({"iss": key["client_email"], "scope": SCOPE, "aud": TOKEN_URL,
        "iat": now, "exp": now + 3600}).encode())
    signature = b64url(sign_rs256(f"{header}.{claims}".encode(), key["private_key"]))
    body = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": f"{header}.{claims}.{signature}"}).encode()
    return http("POST", TOKEN_URL, body, {"Content-Type": "application/x-www-form-urlencoded"})["access_token"]


def http(method: str, url: str, data=None, headers: dict | None = None, timeout: int = 60) -> dict:
    request = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read()
    except urllib.error.HTTPError as error:
        raise ApiError(error.code, error.read().decode(errors="replace")) from None
    except urllib.error.URLError as error:
        raise DeployError(f"{url.split('?')[0]} not reachable: {error.reason}") from None
    return json.loads(body) if body.strip() else {}


# ---- Google Play Developer API

class Play:
    def __init__(self, token: str, package: str):
        self.token = token
        self.package = package

    def call(self, method: str, path: str, body=None, params=None, upload: Path | None = None) -> dict:
        url = f"{UPLOAD_API if upload else API}/{self.package}/{path}"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        headers = {"Authorization": f"Bearer {self.token}"}
        if upload:
            headers |= {"Content-Type": "application/octet-stream", "Content-Length": str(upload.stat().st_size)}
            with upload.open("rb") as stream:
                # Google recommends a long timeout for bundle uploads
                return http(method, url, stream, headers, timeout=900)
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        return http(method, url, data, headers)


def notes_for_listings(play: Play, edit: str, notes: dict[str, str]) -> list[dict]:
    languages = [listing["language"] for listing in play.call("GET", f"edits/{edit}/listings").get("listings", [])]
    default = play.call("GET", f"edits/{edit}/details").get("defaultLanguage")
    if default and default not in languages:
        languages.append(default)
    result = []
    for language in languages:
        if language.startswith("de"):
            result.append({"language": language, "text": notes["de"]})
        elif language.startswith("en") or language == default:
            result.append({"language": language, "text": notes["en"]})
    return result


def is_draft_app(error: DeployError) -> bool:
    # Google's answer for a non-draft release of an app that has never been published
    return isinstance(error, ApiError) and error.status == 400 and "draft app" in str(error).lower()


def commit_params(args: argparse.Namespace, draft: bool) -> dict:
    if args.no_review:
        return {"changesNotSentForReview": "true"}
    if args.replace_in_review:
        return {"changesInReviewBehavior": "CANCEL_IN_REVIEW_AND_SUBMIT"}
    # A draft goes nowhere by itself; a plain commit is what worked for a never-published app (Wacky Bridge 1.0.0)
    return {} if draft else {"changesInReviewBehavior": "ERROR_IF_IN_REVIEW"}


def deploy(aab: Path, track: str, args: argparse.Namespace, notes: dict[str, str]) -> None:
    package = package_name()
    code, name = aab_version(aab)
    play = Play(access_token(load_key()), package)
    draft = args.draft
    edit = play.call("POST", "edits", {})["id"]
    try:
        release_notes_list = notes_for_listings(play, edit, notes)
        print(f"  release notes for {', '.join(n['language'] for n in release_notes_list) or 'no language'}")
        print(f"  uploading {aab.name} ({aab.stat().st_size / 1e6:.0f} MB) …", flush=True)
        bundle = play.call("POST", f"edits/{edit}/bundles", params={"uploadType": "media"}, upload=aab)
        if int(bundle.get("versionCode", -1)) != code:
            raise DeployError(f"Google Play read versionCode {bundle.get('versionCode')} from the bundle, the file name says {code}")
        release = {"name": f"{code} ({name})", "versionCodes": [str(code)], "status": "completed",
            "releaseNotes": release_notes_list}
        if draft:
            release["status"] = "draft"
        elif args.rollout:
            release |= {"status": "inProgress", "userFraction": args.rollout}
        try:
            play.call("PUT", f"edits/{edit}/tracks/{track}", {"track": track, "releases": [release]})
        except DeployError as error:
            if draft or not is_draft_app(error):
                raise
            # The bundle is already in this edit, so only the release changes
            print("  the app has never been published, Google only takes a draft release: switching to --draft",
                flush=True)
            draft = True
            release = {key: value for key, value in release.items() if key != "userFraction"} | {"status": "draft"}
            play.call("PUT", f"edits/{edit}/tracks/{track}", {"track": track, "releases": [release]})
        if args.validate:
            play.call("POST", f"edits/{edit}:validate")
            play.call("DELETE", f"edits/{edit}")
            kind = " as a draft" if draft else ""
            print(f"OK: Google Play accepts {name} ({code}) for {track}{kind}. Nothing was published (--validate).")
            return
        play.call("POST", f"edits/{edit}:commit", params=commit_params(args, draft))
    except BaseException:
        try:
            play.call("DELETE", f"edits/{edit}")
        except DeployError:
            pass
        raise
    if draft:
        print(f"Committed {name} ({code}) to {track} as a draft release; nothing was sent for review.")
        print(f"  Next, in the Play Console ({track}): add countries/regions if the track has none, edit the draft "
            "release, check it and save, then send the changes for review in the Publishing overview.")
        return
    rollout = f", rollout to {args.rollout:.0%}" if args.rollout else ""
    if args.no_review:
        print(f"Committed {name} ({code}) to {track}{rollout}; send it for review in the Play Console.")
    else:
        print(f"Sent {name} ({code}) to {track}{rollout} for review. Without managed publishing it goes "
            "live once Google approves it.")


def hint(error: DeployError) -> str:
    text = str(error)
    lower = text.lower()
    if "already have changes in review" in lower or "changes_already_in_review" in lower:
        return "Other changes are still in review. To withdraw them and send everything again: --replace-in-review"
    if "sent for review automatically" in lower or "changesnotsentforreview" in lower:
        return ("Google does not take this for review automatically (e.g. after a rejection). Commit with --no-review "
            "and send it for review in the Play Console.")
    if "version code" in lower and "already" in lower:
        return "This versionCode is already on Google Play: raise it (build_android.sh --bump) and build again."
    if "draft app" in lower:
        return ("The app has never been published, so Google only takes draft releases: run again with --draft, then "
            "add countries/regions and send the draft for review in the Play Console.")
    if "targeting no countries" in lower:
        return ("This track has no countries or regions. For production that means the app has not been released "
            "there yet (still in testing): pick its testing track, e.g. --track alpha, or open production in the Play Console.")
    if isinstance(error, ApiError) and (error.status == 401 or error.status == 403 and any(
            word in lower for word in ("permission", "has not been used", "disabled", "unauthorized"))):
        return ("Is the service account invited in the Play Console (Users and permissions) with release rights for "
            "this app (rights are granted per app, check them for a new one), and the Google Play Android Developer "
            "API enabled in its Cloud project? New rights can take a while to arrive.")
    return ""


def main() -> int:
    if {"-h", "--help"} & set(sys.argv[1:]):
        print(__doc__.strip())
        return 0
    parser = argparse.ArgumentParser(usage="tools/android/play_deploy.py [AAB] [options] (see --help)", add_help=False)
    parser.add_argument("aab", nargs="?", type=Path)
    parser.add_argument("--track", default="production")
    parser.add_argument("--rollout", type=float)
    parser.add_argument("--validate", action="store_true")
    parser.add_argument("--replace-in-review", action="store_true")
    parser.add_argument("--no-review", action="store_true")
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--version-code", type=int)
    parser.add_argument("--version-name")
    args = parser.parse_args()
    track = TRACK_ALIASES.get(args.track, args.track)
    try:
        if args.rollout is not None and not 0 < args.rollout < 1:
            raise DeployError("--rollout takes a fraction between 0 and 1, e.g. 0.2")
        if args.draft and args.rollout is not None:
            raise DeployError("a draft has no rollout; set it in the Play Console when you send the draft")
        if args.check and args.version_code is not None and args.version_name:
            aab, (code, name) = None, (args.version_code, args.version_name)
        else:
            aab = (args.aab or default_aab()).resolve()
            if not aab.is_file():
                raise DeployError(f"{aab} not found")
            code, name = aab_version(aab)
        package = package_name()
        notes = release_notes(code, name)
        key = load_key()
        print(f"Google Play: {package} {name} ({code}) → {track}{' (draft)' if args.draft else ''}")
        print(f"  service account {key['client_email']}")
        for language, text in notes.items():
            print(f"  {language}: " + text.replace("\n", "\n      "))
        if args.check:
            return 0
        deploy(aab, track, args, notes)
    except DeployError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        extra = hint(error)
        if extra:
            print(f"  {extra}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
