#!/usr/bin/env python3
""""More tools": bring the list of the other rellit Android tools up to date.

The same file in every rellit tool app (template: skill android-more-tools,
~/.claude/skills/android-more-tools/templates/tools/more_tools.py - copy it unchanged).
tools/android/build_android.sh runs it before the tests, so every build ships the current list and
says when a tool is missing. By hand: python3 tools/more_tools.py [--check]

Source of truth is the app registry of the website, rellit.de/packages/theme/src/data/apps.ts:
every entry with kind "app", except this app itself, ends up on the "More tools" page - published
or not. A published tool opens in the Play Store; one that is not on Google Play yet opens its
product page on rellit.de (https://<subdomain>.rellit.de) until apps.ts says published: true.
The icon of a tool is its Play Store icon (a square *icon*512*.png or *play_store*512*.png in that
tool's project folder, e.g. docs/store/icon-512.png), else the icon of its product page
(rellit.de/apps/<subdomain>/public/icon.webp).

Writes (committed, so a build without rellit.de next to it still has the list):
  app/src/main/assets/more_tools/catalog.json   {"self": ..., "tools": [...]}, generated
  app/src/main/assets/more_tools/<slug>.webp    icons, 192x192

Looks for missing tools and prints a warning for each (the build goes on):
  - a tool whose icon is nowhere on this machine (the page shows its initial instead)
  - a tool that is not on Google Play yet and has no product page in rellit.de/apps/
  - an Android app project next to this one (app/build.gradle*) that apps.ts does not list
  - a tool the Play Leitstand sees live in production that apps.ts still calls unpublished,
    or the other way round
  - this app itself missing from apps.ts

Options:
  --check        change nothing; exit 1 if the list in this project is out of date
  --rellit DIR   the rellit.de repository (default: $RELLIT_DIR, else next to this project)
  --project DIR  the project (default: the folder above tools/)

Needs Python 3.10+ and Pillow. Exit code 0 also with warnings; 1 if apps.ts cannot be read and the
project has no list yet, or with --check if it is stale.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
from pathlib import Path

OUT_DIR = "app/src/main/assets/more_tools"
CATALOG = OUT_DIR + "/catalog.json"
ASSET_PREFIX = "more_tools/"
APPS_TS = "packages/theme/src/data/apps.ts"
LEITSTAND = Path.home() / ".local/share/play-leitstand/snapshot.json"
LANGS = ("de", "en")
ICON_SIZE = 192  # 48 dp at xxxhdpi; the page shows the icons at 52 dp
WEBP_QUALITY = 90
# Folders never searched for a Play icon: build output, VCS, IDE, sources and launcher resources
SKIP_DIRS = {"build", "dist-tmp", "node_modules", "src", "res", "reference", "gradle", "screenshots",
             "raw_screenshots", "intermediates", "outputs"}
MAX_DEPTH = 4


def note(message: str) -> None:
    print(f"  {message}")


def warn(message: str) -> None:
    print(f"  WARNING: {message}")


# ---- apps.ts

def parse_apps_ts(text: str) -> list[dict]:
    """The `apps` array of apps.ts as Python data.

    apps.ts is TypeScript, but the array is a plain object literal: strings, true/false, nested
    objects, comments and trailing commas. A small tokenizer turns that into JSON, so no Node is
    needed for the build.
    """
    start = text.index("export const apps")
    i = text.index("[", text.index("=", start))
    tokens: list[str] = []
    depth = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
        elif text.startswith("//", i):
            i = text.find("\n", i)
            i = n if i < 0 else i
        elif text.startswith("/*", i):
            i = text.index("*/", i) + 2
        elif c in "\"'`":
            value, i = read_string(text, i)
            tokens.append(json.dumps(value, ensure_ascii=False))
        elif c.isalpha() or c in "_$":
            m = re.match(r"[A-Za-z_$][\w$]*", text[i:])
            word = m.group(0)
            tokens.append(word if word in ("true", "false", "null") else json.dumps(word))
            i += len(word)
        elif c.isdigit() or c == "-":
            m = re.match(r"-?\d+(\.\d+)?", text[i:])
            tokens.append(m.group(0))
            i += len(m.group(0))
        elif c in "[{":
            tokens.append(c)
            depth += 1
            i += 1
        elif c in "]}":
            if tokens and tokens[-1] == ",":
                tokens.pop()  # trailing comma
            tokens.append(c)
            depth -= 1
            i += 1
            if depth == 0:
                break
        elif c in ",:":
            tokens.append(c)
            i += 1
        else:
            raise ValueError(f"unexpected {c!r} in apps.ts at offset {i}")
    return json.loads("".join(tokens))


ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "0": "\0"}


def read_string(text: str, i: int) -> tuple[str, int]:
    """A JS string literal starting at text[i]: its value and the offset after it."""
    quote = text[i]
    j = i + 1
    out = []
    while text[j] != quote:
        if text[j] == "\\":
            follow = text[j + 1]
            if follow == "u":
                out.append(chr(int(text[j + 2:j + 6], 16)))
                j += 6
            else:
                out.append(ESCAPES.get(follow, follow))
                j += 2
        else:
            out.append(text[j])
            j += 1
    return "".join(out), j + 1


def find_rellit(project: Path, given: str | None) -> Path | None:
    # An explicit folder is taken as it is; only without one the usual places are tried
    explicit = given or os.environ.get("RELLIT_DIR")
    candidates = [Path(explicit).expanduser()] if explicit else [
        project.parent / "rellit.de",
        project.parent.parent / "rellit.de",
        Path.home() / "Entwicklung/rellit.de",
    ]
    for candidate in candidates:
        if (candidate / APPS_TS).is_file():
            return candidate
    return None


# ---- the other projects on this machine

def application_id(gradle: Path) -> str | None:
    m = re.search(r'applicationId\s*=?\s*"([^"]+)"', gradle.read_text(errors="ignore"))
    return m.group(1) if m else None


def index_projects(workspace: Path) -> dict[str, Path]:
    """Package name -> project folder, for every native Android app (app/build.gradle*) next to this one."""
    found: dict[str, Path] = {}
    for gradle in sorted(workspace.glob("*/app/build.gradle*")):
        package = application_id(gradle)
        if package:
            found.setdefault(package, gradle.parent.parent)
    return found


def play_icon(folder: Path | None) -> Path | None:
    """The tool's Play Store icon: a square PNG named *icon*512* (or *play_store*512*) in its project folder."""
    if folder is None or not folder.is_dir():
        return None
    from PIL import Image

    found = []
    for dirpath, dirnames, filenames in os.walk(folder):
        depth = len(Path(dirpath).relative_to(folder).parts)
        dirnames[:] = [] if depth >= MAX_DEPTH else sorted(
            d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        for name in filenames:
            low = name.lower()
            named = "icon" in low or "play_store" in low or "playstore" in low
            if low.endswith(".png") and named and "512" in low and "preview" not in low:
                found.append(Path(dirpath) / name)
    for path in sorted(found, key=lambda p: (len(p.relative_to(folder).parts), str(p))):
        try:
            with Image.open(path) as image:
                if image.size[0] == image.size[1] >= 192:
                    return path
        except OSError:
            continue
    return None


def web_icon(rellit: Path, app: dict) -> Path | None:
    for name in ("icon.png", "icon.webp"):
        path = rellit / "apps" / app["subdomain"] / "public" / name
        if path.is_file():
            return path
    return None


def leitstand_live() -> dict[str, bool] | None:
    """Package -> live in production, as the Play Leitstand saw it last (None: no Leitstand here)."""
    try:
        data = json.loads(LEITSTAND.read_text())
    except (OSError, ValueError):
        return None
    live = {}
    for app in data.get("apps", []):
        states = [t.get("state") for t in app.get("lifecycle") or [] if t.get("track") == "production"]
        live[app.get("pkg", "")] = "PUBLISHED" in states
    return live


# ---- output

def product_page(app: dict, lang: str) -> str:
    """Same as appUrl() in apps.ts."""
    return f"https://{app['subdomain']}.rellit.de" + ("/en" if lang == "en" else "")


def entry(app: dict) -> dict:
    return {
        "slug": app["slug"],
        "package": app["packageName"],
        "name": app["name"],
        "fullName": app.get("fullName", app["name"]),
        "tag": {lang: app["tag"][lang] for lang in LANGS},
        "description": {lang: app["description"][lang] for lang in LANGS},
        "published": bool(app.get("published")),
        "web": {lang: product_page(app, lang) for lang in LANGS},
    }


def render(own: dict, tools: list[dict]) -> str:
    return json.dumps({
        "_comment": "Generated by tools/more_tools.py from rellit.de (packages/theme/src/data/apps.ts) - "
                    "do not edit, the next build overwrites it. self is this app, tools are the other "
                    "rellit tools for More tools: published ones first, then the order of apps.ts.",
        "self": own,
        "tools": tools,
    }, ensure_ascii=False, indent=2) + "\n"


def encode_icon(source: Path) -> bytes:
    from PIL import Image

    with Image.open(source) as image:
        image = image.convert("RGBA").resize((ICON_SIZE, ICON_SIZE), Image.LANCZOS)
        if image.getextrema()[3][0] == 255:
            image = image.convert("RGB")  # no transparency: smaller file
        out = io.BytesIO()
        image.save(out, "WEBP", quality=WEBP_QUALITY, method=6)
        return out.getvalue()


def find_project(given: str | None) -> tuple[Path, str]:
    root = Path(given).resolve() if given else Path(__file__).resolve().parent.parent
    for gradle in (root / "app/build.gradle.kts", root / "app/build.gradle"):
        if gradle.is_file() and application_id(gradle):
            return root, application_id(gradle)
    raise SystemExit(f"ERROR: {root} is not an Android app (app/build.gradle.kts with an applicationId)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--rellit")
    parser.add_argument("--project")
    args = parser.parse_args()

    project, own_package = find_project(args.project)
    out_dir = project / OUT_DIR
    catalog_path = project / CATALOG

    rellit = find_rellit(project, args.rellit)
    if rellit is None:
        if catalog_path.is_file():
            warn("rellit.de not found (set RELLIT_DIR) - keeping the list of other tools from the last build")
            return 0
        print("ERROR: rellit.de not found (set RELLIT_DIR) and there is no list of other tools yet", file=sys.stderr)
        return 1
    apps = parse_apps_ts((rellit / APPS_TS).read_text())
    by_package = {a["packageName"]: a for a in apps}
    projects = index_projects(rellit.parent)

    own_app = by_package.get(own_package)
    if own_app is None:
        warn(f"{own_package} is not in {APPS_TS} - add it there (kind: \"app\")")
        own = {"slug": own_package.rsplit(".", 1)[-1], "package": own_package, "name": own_package.rsplit(".", 1)[-1]}
    else:
        own = {"slug": own_app["slug"], "package": own_package, "name": own_app["name"]}
        if own_app.get("kind") != "app":
            warn(f"{own_app['name']} has kind \"{own_app.get('kind')}\" in apps.ts - games use more_games.py")

    # ---- the list, published tools first
    candidates = [a for a in apps if a.get("kind") == "app" and a["packageName"] != own_package]
    candidates.sort(key=lambda a: not a.get("published"))
    changes: list[str] = []
    tools: list[dict] = []
    wanted: set[str] = set()
    for app in candidates:
        tool = entry(app)
        file_name = f"{app['slug']}.webp"
        icon_file = out_dir / file_name
        source = play_icon(projects.get(app["packageName"])) or web_icon(rellit, app)
        if source is not None:
            data = encode_icon(source)
            if not icon_file.is_file() or icon_file.read_bytes() != data:
                changes.append(f"icon {file_name}")
                if not args.check:
                    out_dir.mkdir(parents=True, exist_ok=True)
                    icon_file.write_bytes(data)
        if icon_file.is_file() or (args.check and source is not None):
            tool["icon"] = ASSET_PREFIX + file_name
            wanted.add(file_name)
        else:
            tool["icon"] = None
            warn(f"no icon for {app['name']} on this machine (Play icon *icon*512*.png in its project, "
                 f"or rellit.de/apps/{app['subdomain']}/public/icon.webp) - shown with its initial")
        if not app.get("published") and not (rellit / "apps" / app["subdomain"]).is_dir():
            warn(f"{app['name']} is not on Google Play and has no product page rellit.de/apps/{app['subdomain']} - "
                 "its card leads nowhere")
        tools.append(tool)

    if out_dir.is_dir():
        for path in sorted(out_dir.iterdir()):
            if path.suffix == ".webp" and path.name not in wanted:
                changes.append(f"removed {path.name}")
                if not args.check:
                    path.unlink()

    text = render(own, tools)
    old = catalog_path.read_text() if catalog_path.is_file() else ""
    if text != old:
        before = set(re.findall(r'"name": "([^"]+)"', old.split('"tools"', 1)[-1])) if old else set()
        after = {t["name"] for t in tools}
        changes.append("list: " + (", ".join([f"+{n}" for n in sorted(after - before)] +
                                             [f"-{n}" for n in sorted(before - after)]) or "texts or links changed"))
        if not args.check:
            catalog_path.parent.mkdir(parents=True, exist_ok=True)
            catalog_path.write_text(text)

    # ---- is a tool missing?
    for package, folder in sorted(projects.items()):
        if package != own_package and package not in by_package and package.startswith(("de.rellit.", "de.timhaller.")):
            warn(f"Android app {package} ({folder.name}) is not in {APPS_TS} - add it there "
                 "(kind \"app\" puts it on More tools)")
    live = leitstand_live()
    if live is not None:
        for package, is_live in sorted(live.items()):
            app = by_package.get(package)
            if app is None or app.get("kind") != "app":
                continue
            if is_live and not app.get("published"):
                warn(f"{app['name']} is live on Google Play, but apps.ts says published: false - "
                     "More tools links to its web page instead of the store (set published: true in rellit.de)")
            elif app.get("published") and not is_live:
                warn(f"{app['name']} is published in apps.ts, but the Play Leitstand sees no live production release")

    names = ", ".join(t["name"] + ("" if t["published"] else " (web)") for t in tools) or "none"
    print(f"  More tools: {len(tools)} ({names})")
    if not changes:
        return 0
    if args.check:
        for change in changes:
            note(f"out of date: {change}")
        return 1
    for change in changes:
        note(f"updated: {change}")
    note(f"commit {OUT_DIR}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
