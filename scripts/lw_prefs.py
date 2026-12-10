#!/usr/bin/env python3
"""Turn LibreWolf's librewolf.cfg into a prefs YAML file for the Zen tree.

usage: lw_prefs.py librewolf.cfg zen/prefs overrides.yaml > librewolf.yaml

A pref is left out when Zen or Rockfox already defines it, or when it only
makes sense for LibreWolf's own packaging (updater, branding, toolbar layout).
"""
import json
import re
import sys
from pathlib import Path

CALL = re.compile(
    r'^(defaultPref|pref|lockPref)\(\s*"([^"]+)"\s*,\s*'
    r'(true|false|-?\d+|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|`[^`]*`)\s*\)\s*;',
    re.M,
)
STATEMENT = re.compile(r'^[ \t]*([A-Za-z_]\w*)\(\s*(?:"([^"]*)")?', re.M)
KEYWORDS = {"if", "for", "while", "switch", "catch", "function", "return"}
IGNORED = {
    ("setEnv", "MOZ_GFX_CRASH_MOZ_CRASH"): "Rockfox ships no crash reporter",
    ("setEnv", "MOZ_CRASHREPORTER_DISABLE"): "Rockfox ships no crash reporter",
    ("clearPref", "app.update.lastUpdateTime.glean-addons-daily"): "its Glean ping is off at compile time",
    ("clearPref", "toolkit.winRegisterApplicationRestart"): "Windows only",
}
LIBREWOLF_ONLY = re.compile(
    r"^(app\.(update|releaseNotesURL|support)|general\.config\.|"
    r"browser\.uiCustomization\.|browser\.toolbars\.)"
)
YAML_NAME = re.compile(r"^- name: (\S+)", re.M)


def defined_names(*paths):
    names = set()
    for path in paths:
        files = Path(path).rglob("*.yaml") if Path(path).is_dir() else [Path(path)]
        for f in files:
            names.update(YAML_NAME.findall(f.read_text()))
    return names


def literal(raw):
    if raw in ("true", "false"):
        return raw == "true"
    if raw[0] == '"':
        return json.loads(raw)
    if raw[0] in "'`":
        return raw[1:-1].replace("\\'", "'")
    return int(raw)


def main(cfg, zen_prefs, overrides):
    text = Path(cfg).read_text()
    taken = defined_names(zen_prefs, overrides)
    prefs, skipped = {}, 0
    for match in CALL.finditer(text):
        kind, name, raw = match.groups()
        if name in taken or LIBREWOLF_ONLY.match(name):
            skipped += 1
            continue
        if name in prefs and prefs[name][1]:
            continue  # firefox ignores a later line for a pref that is already locked
        prefs[name] = (literal(raw), kind == "lockPref")

    parsed = {m.start() for m in CALL.finditer(text)}
    unknown = []
    for m in STATEMENT.finditer(text):
        directive, arg = m.group(1, 2)
        if directive in KEYWORDS or m.start() in parsed or (directive, arg) in IGNORED:
            continue
        line = text.count("\n", 0, m.start()) + 1
        unknown.append(f'{directive}({json.dumps(arg) if arg else "..."}) on line {line}')
    if unknown:
        for item in unknown:
            print(f"::error::lw_prefs.py does not know what to do with {item} of librewolf.cfg", file=sys.stderr)
        print(
            "Teach scripts/lw_prefs.py about it, or add it to IGNORED with the reason.",
            file=sys.stderr,
        )
        sys.exit(1)

    print("# Generated from LibreWolf's librewolf.cfg by scripts/lw_prefs.py\n")
    for name, (value, locked) in prefs.items():
        print(f"- name: {name}\n  value: {json.dumps(value)}")
        if locked:
            print("  locked: true")
        print()
    print(f"{len(prefs)} prefs written, {skipped} left out", file=sys.stderr)


if __name__ == "__main__":
    main(*sys.argv[1:4])
