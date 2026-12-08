#!/usr/bin/env python3
"""Say Rockfox, not Zen, in the interface strings that name the browser itself.

usage: rebrand_strings.py zen/locales

The strings are picked by their Fluent id, so the script works in every
language. Names of Zen's features, such as Little Zen or Zen Mods, are left alone.
"""
import re
import sys
from pathlib import Path

IDS = {
    "zen-boost-receive-title",
    "zen-share-confirm-description",
    "zen-share-overlay-add-folder",
    "zen-share-overlay-add-space",
    "zen-window-sync-migration-dialog-message",
    "library-downloads-menu-hide",
}
MESSAGE = re.compile(r"^(-?[A-Za-z0-9_-]+)\s*=")
ZEN = re.compile(r"\bZen\b")


def rebrand(text):
    current, present, changed, out = None, set(), 0, []
    for line in text.splitlines(keepends=True):
        match = MESSAGE.match(line)
        if match:
            current = match.group(1)
            present.add(current)
        elif line.startswith("#"):
            current = None
        if current in IDS and not line.lstrip().startswith("#"):
            new = ZEN.sub("Rockfox", line)
            changed += new != line
            line = new
        out.append(line)
    return "".join(out), present, changed


def main(root):
    total, locales, in_english = 0, 0, set()
    for path in sorted(Path(root).glob("*/**/*.ftl")):
        with open(path, encoding="utf-8", newline="") as source:
            text = source.read()
        new, present, changed = rebrand(text)
        if path.relative_to(root).parts[0] == "en-US":
            in_english |= present
        if changed:
            with open(path, "w", encoding="utf-8", newline="") as target:
                target.write(new)
            total += changed
            locales += 1
    for missing in sorted(IDS - in_english):
        print(f"::warning::rebrand_strings.py: {missing} is not in Zen's English strings any more", file=sys.stderr)
    print(f"{total} strings changed in {locales} locales", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1])
