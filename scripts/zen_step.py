#!/usr/bin/env python3
"""Print the shell script of one step of Zen's Windows workflow.

The cross-compile toolchain (Wine, Visual Studio, the windows crate) is set up by Zen's own steps, so
that a change Zen makes to it reaches us without anyone copying it.

usage: zen_step.py STEP_NAME [ARCH]
"""
import re
import sys
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / "zen/.github/workflows/windows-release-build.yml"


def script(text, name):
    for part in re.split(r"(?m)^      - name: ", text)[1:]:
        lines = part.split("\n")
        if lines[0].strip() != name:
            continue
        if "        run: |" not in lines:
            sys.exit(f"{WORKFLOW.name}: step '{name}' has no run block")
        body = []
        for line in lines[lines.index("        run: |") + 1:]:
            if line.strip() and not line.startswith("          "):
                break
            body.append(line[10:])
        return "\n".join(body).rstrip() + "\n"
    sys.exit(f"{WORKFLOW.name}: no step named '{name}'")


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    text = script(WORKFLOW.read_text(), sys.argv[1])
    text = text.replace("${{ matrix.arch }}", sys.argv[2] if len(sys.argv) == 3 else "x86_64")
    if "${{" in text:
        sys.exit(f"step '{sys.argv[1]}' uses a workflow expression that this script does not know")
    sys.stdout.write(text)


main()
