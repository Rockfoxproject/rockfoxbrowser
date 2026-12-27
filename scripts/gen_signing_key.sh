#!/usr/bin/env bash
# One-time setup: create the key pair that signs Rockfox updates.
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
# Outside zen/, which prepare.sh deletes
keys=${ROCKFOX_KEY_DIR:-$HOME/rockfox-keys}
[[ ! -e $root/signing/public_key.der ]] ||
  { echo "signing/public_key.der exists, a new key would cut off installed copies." >&2; exit 1; }
[[ ! -e $keys ]] || { echo "$keys exists, not overwriting a key." >&2; exit 1; }
[[ -d $root/zen ]] || ROCKFOX_REPO=${ROCKFOX_REPO:?Set ROCKFOX_REPO to owner/name} "$root/scripts/prepare.sh"

cd "$root/zen"
bash scripts/mar_sign.sh -g
mkdir -p "$root/signing"
cp build/signing/public_key.der "$root/signing/public_key.der"
mkdir -m 700 -p "$keys"
mv build/signing/private_key.pem build/signing/cert.pem build/signing/env "$keys"/

echo "Commit signing/public_key.der."
echo "Add the two files in $keys/env/ as repository secrets with the same names."
echo "Keep $keys somewhere safe and never commit it."
