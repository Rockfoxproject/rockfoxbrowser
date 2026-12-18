#!/usr/bin/env python3
"""Move upstream.json to the newest stable Zen and LibreWolf releases.

Writes changed, branch and title to $GITHUB_OUTPUT. changed is false when nothing
moved, or when a pull request for the same versions exists, open or closed.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PINS = ROOT / "upstream.json"
LIBREWOLF_REPO = "https://codeberg.org/librewolf/source.git"
ZEN_TAG = re.compile(r"\d+(\.\d+)+[a-z]?")
LIBREWOLF_TAG = re.compile(r"\d+(\.\d+)+-\d+")


def retry(call, attempts=3):
    for attempt in range(1, attempts + 1):
        try:
            return call()
        except (subprocess.CalledProcessError, OSError):
            if attempt == attempts:
                raise
            time.sleep(10 * attempt)


def output(cmd):
    return retry(lambda: subprocess.run(cmd, check=True, stdout=subprocess.PIPE, text=True).stdout.strip())


def version_key(tag):
    version, _, release = tag.partition("-")
    return tuple(int(n) for n in re.findall(r"\d+", version)), int(release or 0)


def latest_zen(repo):
    tag = output(["gh", "api", f"repos/{repo}/releases/latest", "--jq", ".tag_name"])
    if not ZEN_TAG.fullmatch(tag):
        raise ValueError(f"{repo} latest release {tag!r} is not a stable version tag")
    return tag


def surfer_version(git, commit):
    return json.loads(git("show", f"{commit}:surfer.json"))["version"]


def zen_source(repo, tag):
    """Return the commit to build and the Firefox it targets.

    A release tag can sit on Zen's dev branch, ahead of the stable branch that releases are
    built from, with patches for a Firefox beta. Then the newest stable commit inside the tag
    is used instead.
    """
    with tempfile.TemporaryDirectory() as tmp:

        def git(*args):
            return output(["git", "-C", tmp, *args])

        git("init", "--quiet")
        git("remote", "add", "origin", f"https://github.com/{repo}.git")
        git("fetch", "--quiet", "--filter=blob:none", "--no-tags", "origin",
            "+refs/heads/stable:refs/remotes/origin/stable", f"+refs/tags/{tag}:refs/tags/{tag}")
        commit = git("rev-parse", f"refs/tags/{tag}^{{commit}}")
        version = surfer_version(git, commit)
        if version["version"] != version["candidate"]:
            commit = git("merge-base", commit, "refs/remotes/origin/stable")
            version = surfer_version(git, commit)
        if version["version"] != version["candidate"]:
            raise ValueError(f"Zen {tag} has no commit that targets a stable Firefox")
        return commit, version["version"]


def newest_zen(pins):
    zen = pins["zen"]
    tag = latest_zen(zen["repo"])
    if version_key(tag) <= version_key(zen["tag"]):
        if tag != zen["tag"]:
            print(f"::warning::{zen['repo']} latest release {tag} is older than {zen['tag']}, keeping {zen['tag']}")
        return zen["tag"], zen["commit"], pins["firefox"]
    commit, firefox = zen_source(zen["repo"], tag)
    return tag, commit, firefox


def latest_librewolf(firefox):
    """The newest LibreWolf release made for a Firefox that is not newer than ours.

    Its patches carry the context lines of that Firefox, so 162.0.1-1 does not apply to 162.0.
    """
    limit = version_key(firefox)[0]
    refs = output(["git", "ls-remote", "--tags", "--refs", LIBREWOLF_REPO])
    tags = [line.split("refs/tags/")[1] for line in refs.splitlines()]
    tags = [t for t in tags if LIBREWOLF_TAG.fullmatch(t) and version_key(t)[0] <= limit]
    if not tags:
        raise LookupError("no LibreWolf release found")
    return max(tags, key=version_key)


def newest_librewolf(current, firefox):
    try:
        tag = latest_librewolf(firefox)
    except (subprocess.CalledProcessError, LookupError, OSError) as error:
        print(f"::warning::Keeping LibreWolf {current}: {error}")
        return current
    return tag if version_key(tag) > version_key(current) else current


def vendor_librewolf(tag):
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            ["git", "clone", "--quiet", "--depth", "1", "--branch", tag,
             "--recurse-submodules", "--shallow-submodules", LIBREWOLF_REPO, tmp],
            check=True,
        )
        source = Path(tmp)
        config = source / "settings" / "librewolf.cfg"
        if not config.is_file():
            raise FileNotFoundError(config)
        copies = [(config, ROOT / "vendor/librewolf/librewolf.cfg")]
        for line in (ROOT / "patches/firefox/series").read_text().splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            name = line.split()[0]
            if name.startswith("rockfox-"):
                continue
            found = next((source / "patches").rglob(name), None)
            if found is None:
                print(f"::warning::LibreWolf {tag} no longer ships {name}, keeping the old copy")
            else:
                copies.append((found, ROOT / "patches/firefox" / name))
        for src, dst in copies:
            shutil.copy(src, dst)


def vendor_ok(tag):
    try:
        vendor_librewolf(tag)
        return True
    except (subprocess.CalledProcessError, OSError) as error:
        print(f"::warning::Could not vendor LibreWolf {tag}: {error}")
        return False


def proposed(branch):
    count = output(["gh", "pr", "list", "--state", "all", "--head", branch, "--json", "number", "--jq", "length"])
    return count != "0"


def finish(**values):
    print(", ".join(f"{key}={value}" for key, value in values.items()))
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            for key, value in values.items():
                out.write(f"{key}={value}\n")


def main():
    pins = json.loads(PINS.read_text())
    current_zen, current_librewolf = pins["zen"]["tag"], pins["librewolf"]
    zen_tag, zen_commit, firefox = newest_zen(pins)
    librewolf = newest_librewolf(current_librewolf, firefox)

    while True:
        zen_moved = zen_tag != current_zen
        if not zen_moved and librewolf == current_librewolf:
            return finish(changed="false")
        branch = f"upstream/zen-{zen_tag}-{zen_commit[:7]}-librewolf-{librewolf}"
        if proposed(branch):
            print(f"{branch} was already proposed")
            return finish(changed="false")
        if librewolf == current_librewolf or vendor_ok(librewolf):
            break
        librewolf = current_librewolf

    pins["zen"]["tag"] = zen_tag
    pins["zen"]["commit"] = zen_commit
    pins["firefox"] = firefox
    pins["librewolf"] = librewolf
    pins["revision"] = 1 if zen_moved else pins["revision"] + 1
    PINS.write_text(json.dumps(pins, indent=2) + "\n")
    finish(changed="true", branch=branch, title=f"Update upstream: Zen {zen_tag}, LibreWolf {librewolf}")


if __name__ == "__main__":
    main()
