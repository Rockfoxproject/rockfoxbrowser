#!/usr/bin/env python3
"""Check that the prefs in the security mode table still exist in Firefox.

usage: check_modes.py firefox-source-dir RockfoxModes.sys.mjs

A name that is gone, or whose type no longer matches the value in the table,
stops the build, so a mode never quietly does less than it says.
"""
import re
import sys
from pathlib import Path

TABLE = re.compile(r"kSecurityPrefs = \[\n(.*?)\n\];", re.S)
ENTRY = re.compile(r'^\s*\["([^"]+)",\s*(true|false|-?\d+|"[^"]*")\],?\s*$', re.M)
JS_PREF = re.compile(r'^\s*(?:sticky_)?pref\(\s*"([^"]+)"\s*,\s*(true|false|-?\d+|")', re.M)
STATIC_ENTRY = re.compile(r"^- name: (\S+)\n(?:(?!- name:).*\n)*?  type: (\S+)", re.M)
JS_GLOBS = ("browser", "toolkit", "services", "modules")


def kind_of_value(raw):
    if raw in ("true", "false"):
        return "bool"
    return "string" if raw.startswith('"') else "int"


def kind_of_static(name):
    low = name.lower()
    if "bool" in low:
        return "bool"
    if "int" in low:
        return "int"
    if "string" in low:
        return "string"
    return name


def firefox_prefs(source):
    found = {}

    def add(name, kind):
        found.setdefault(name, set()).add(kind)

    static = source / "modules/libpref/init/StaticPrefList.yaml"
    if static.is_file():
        for name, kind in STATIC_ENTRY.findall(static.read_text(errors="replace")):
            add(name, kind_of_static(kind))
    files = [source / "modules/libpref/init/all.js", source / "browser/app/profile/firefox.js"]
    for top in JS_GLOBS:
        files += sorted((source / top).glob("**/defaults/preferences/*.js"))
    for path in files:
        if path.is_file():
            for name, raw in JS_PREF.findall(path.read_text(errors="replace")):
                add(name, kind_of_value(raw))
    return found


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    source, module = Path(sys.argv[1]), Path(sys.argv[2])
    table = TABLE.search(module.read_text())
    entries = ENTRY.findall(table.group(1)) if table else []
    if not entries:
        sys.exit(f"::error::{module}: no preferences found in kSecurityPrefs")
    known = firefox_prefs(source)
    if not known:
        sys.exit(f"::error::No preferences found under {source}")
    problems = []
    for name, raw in entries:
        kinds = known.get(name)
        if not kinds:
            problems.append(f"{name} no longer exists in Firefox")
        elif kind_of_value(raw) not in kinds:
            problems.append(f"{name} is now {'/'.join(sorted(kinds))}, the table sets a {kind_of_value(raw)}")
    for problem in problems:
        print(f"::error::Rockfox security mode: {problem}", file=sys.stderr)
    if problems:
        sys.exit("Fix kSecurityPrefs in RockfoxModes.sys.mjs, or drop the entry.")
    print(f"{len(entries)} mode prefs checked against {len(known)} Firefox prefs", file=sys.stderr)


main()
