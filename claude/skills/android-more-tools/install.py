#!/usr/bin/env python3
"""Copy the "More tools" templates of this skill into an Android app project.

  python3 ~/.claude/skills/android-more-tools/install.py <project> \
      --namespace de.timhaller.wasserwaage --slug wasserwaage --name Wasserwaage \
      [--package de.timhaller.wasserwaage.moretools] [--module app] [--test-module app] [--r-package X]
      [--sdk 35 | --jvm-test]

Writes (overwrites, so run it again after the templates changed):
  tools/more_tools.py                                       the generator (executable)
  <module>/src/main/java/<package path>/MoreTools.kt        catalog, links, opening, the 7-10 starts rule
  <module>/src/main/java/<package path>/MoreToolsDialog.kt  the info dialog and MoreToolsPromoHost
  <module>/src/test/java/<package path>/MoreToolsTest.kt    Robolectric test of list and links
                                                            (--jvm-test: plain JUnit + org.json, no Robolectric)
Source folders named kotlin/ instead of java/ are used when the module has them.
Then run: python3 <project>/tools/more_tools.py
"""

from __future__ import annotations

import argparse
import re
import stat
from pathlib import Path

SKILL = Path(__file__).resolve().parent
TEMPLATES = SKILL / "templates"


def source_root(module: Path, kind: str) -> Path:
    for lang in ("java", "kotlin"):
        if (module / "src" / kind / lang).is_dir():
            return module / "src" / kind / lang
    return module / "src" / kind / "java"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("project", type=Path)
    parser.add_argument("--namespace", required=True, help="namespace of the module (BuildConfig, R)")
    parser.add_argument("--slug", required=True, help="this app's slug in rellit.de apps.ts")
    parser.add_argument("--name", required=True, help="this app's name in apps.ts")
    parser.add_argument("--package", help="package of MoreTools.kt (default: <namespace>.moretools)")
    parser.add_argument("--module", default="app", help="Gradle module that gets the code (default: app)")
    parser.add_argument("--test-module", help="module for the test (default: --module); it must see app's assets, "
                        "so in multi-module apps with the code in a feature module: app")
    parser.add_argument("--sdk", type=int, help="Robolectric SDK to pin in the test, like the app's other tests")
    parser.add_argument("--jvm-test", action="store_true", help="app without Robolectric: plain JUnit test (needs org.json)")
    parser.add_argument("--r-package", help="package of the R class with the more_tools_* strings "
                        "(default: --namespace; the module's namespace when the code is not in app)")
    args = parser.parse_args()

    project = args.project.expanduser().resolve()
    package = args.package or f"{args.namespace}.moretools"
    module = project / args.module
    path = package.replace(".", "/")

    tools = project / "tools/more_tools.py"
    tools.parent.mkdir(parents=True, exist_ok=True)
    tools.write_text((TEMPLATES / "tools/more_tools.py").read_text())
    tools.chmod(tools.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    code = (TEMPLATES / "kotlin/MoreTools.kt").read_text()
    code = re.sub(r"^package MORETOOLS_PACKAGE.*$", f"package {package}", code, count=1, flags=re.M)
    main_file = source_root(module, "main") / path / "MoreTools.kt"
    main_file.parent.mkdir(parents=True, exist_ok=True)
    main_file.write_text(code)

    dialog = (TEMPLATES / "kotlin/MoreToolsDialog.kt").read_text()
    dialog = re.sub(r"^package MORETOOLS_PACKAGE.*$", f"package {package}", dialog, count=1, flags=re.M)
    dialog = re.sub(r"^import APP_R_PACKAGE\.R.*$", f"import {args.r_package or args.namespace}.R", dialog,
                    count=1, flags=re.M)
    dialog_file = main_file.parent / "MoreToolsDialog.kt"
    dialog_file.write_text(dialog)

    test = (TEMPLATES / ("kotlin/MoreToolsJvmTest.kt" if args.jvm_test else "kotlin/MoreToolsTest.kt")).read_text()
    test = re.sub(r"^package MORETOOLS_PACKAGE.*$", f"package {package}", test, count=1, flags=re.M)
    test = re.sub(r"^import APP_NAMESPACE\.BuildConfig.*$", f"import {args.namespace}.BuildConfig", test, count=1, flags=re.M)
    config = f'@Config(sdk = [{args.sdk}], qualifiers = "de-rDE")' if args.sdk else '@Config(qualifiers = "de-rDE")'
    test = re.sub(r'^@Config\(qualifiers = "de-rDE"\).*$', config, test, count=1, flags=re.M)
    test = re.sub(r'"SELF_NAME".*$', f'"{args.name}"', test, flags=re.M)
    test = re.sub(r'"SELF_SLUG"\) // adjust.*$', f'"{args.slug}")', test, flags=re.M)
    test = test.replace("SELF_SLUG", args.slug)
    test = re.sub(r"\s*// adjust\b.*$", "", test, flags=re.M)
    test_file = source_root(project / (args.test_module or args.module), "test") / path / "MoreToolsTest.kt"
    test_file.parent.mkdir(parents=True, exist_ok=True)
    test_file.write_text(test)

    for f in (tools, main_file, dialog_file, test_file):
        print(f"wrote {f.relative_to(project)}")
    print(f"next: python3 {tools.relative_to(project)}  (writes app/src/main/assets/more_tools/)")


if __name__ == "__main__":
    main()
