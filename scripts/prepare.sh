#!/usr/bin/env bash
# Fetch Zen at the pinned commit and turn it into the Rockfox source tree in ./zen.
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"

repo=${ROCKFOX_REPO:-${GITHUB_REPOSITORY:-}}
[[ -n $repo ]] || { echo "Set ROCKFOX_REPO to owner/name of this repository." >&2; exit 1; }
# Static update manifest on the latest release; the query swallows the updater's own path.
update_url=${ROCKFOX_UPDATE_URL:-github.com/$repo/releases/latest/download/update-linux-x86_64.xml?}

zen_repo=$(jq -r .zen.repo upstream.json)
zen_tag=$(jq -r .zen.tag upstream.json)
zen_commit=$(jq -er .zen.commit upstream.json) || { echo "upstream.json has no zen.commit." >&2; exit 1; }

rm -rf zen
git init --quiet zen
git -C zen remote add origin "https://github.com/$zen_repo.git"
git -C zen fetch --quiet --depth 1 origin "$zen_commit"
git -C zen checkout --quiet --detach FETCH_HEAD
git -C zen tag "$zen_tag"
git -C zen submodule update --quiet --init --recursive --depth 1

# Minimal context keeps a patch working when Zen moves the lines around it
for patch in patches/zen/*.patch; do
  git -C zen apply --unidiff-zero -C1 "$root/$patch"
done

while IFS=$'\t' read -r file old new; do
  [[ -z $file || $file == \#* ]] && continue
  new=${new//@REPO@/$repo}
  new=${new//@UPDATE_URL@/$update_url}
  new=${new//@NL@/$'\n'}
  OLD=$old NEW=$new python3 - "zen/$file" <<'PY'
import os, sys
path = sys.argv[1]
text = open(path).read()
if os.environ["OLD"] not in text:
    sys.exit(f"{path}: '{os.environ['OLD']}' not found")
open(path, "w").write(text.replace(os.environ["OLD"], os.environ["NEW"]))
PY
done < patches/zen/replacements.tsv

python3 scripts/rebrand_strings.py zen/locales

jq --arg repo "$repo" '
  .name = "Rockfox" | .vendor = "Rockfox" | .appId = "rockfox" | .binaryName = "rockfox"
  | .updateHostname = "github.com"
  | .brands.release.brandShorterName = "Rockfox"
  | .brands.release.brandShortName = "Rockfox"
  | .brands.release.brandFullName = "Rockfox"
  | .brands.release.release.github.repo = $repo
  | .brands.twilight.release.github.repo = $repo' zen/surfer.json > zen/surfer.json.new
mv zen/surfer.json.new zen/surfer.json

cp -a overlay/. zen/
# DRM stays off, as LibreWolf ships it. Zen up to 1.27 has a file that only turns it on
media=zen/prefs/zen/media.yaml
[[ ! -f $media || $(grep '^- name:' "$media") != "- name: media.eme.enabled" ]] || rm "$media"
python3 scripts/lw_prefs.py vendor/librewolf/librewolf.cfg zen/prefs zen/prefs/rockfox/overrides.yaml \
  > zen/prefs/rockfox/librewolf.yaml
grep -q '^- name: media.eme.enabled$' zen/prefs/rockfox/librewolf.yaml ||
  { echo "Zen sets media.eme.enabled again, so DRM would be on by default." >&2; exit 1; }

if [[ -f signing/public_key.der ]]; then
  mkdir -p zen/build/signing
  cp signing/public_key.der zen/build/signing/public_key.der
  [[ ! -f signing/public_key_reserve.der ]] ||
    cp signing/public_key_reserve.der zen/build/signing/public_key_reserve.der
else
  echo "warning: signing/public_key.der is missing, the tree keeps Zen's update key" >&2
fi
