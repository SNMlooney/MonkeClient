#!/usr/bin/env bash
# Run from the owner's normal terminal to publish all desktop release assets.
set -euo pipefail
cd "$(dirname "$0")/.."
repo="SNMlooney/MonkeClient"
key_path="$HOME/.local/share/monkeclient-release/update-signing.pem"
version=$(python3 -c 'import tomllib; print(tomllib.load(open("Cargo.toml", "rb"))["workspace"]["package"]["version"])')
tag="v$version"
if [[ ! -f "$key_path" ]]; then
  echo "Missing release signing key: $key_path. Restore your backup; do not generate a replacement for an existing channel." >&2
  exit 1
fi
if [[ -n $(git status --porcelain) ]]; then
  echo "Commit the reviewed release changes before publishing." >&2
  exit 1
fi
if ! gh auth status --hostname github.com >/dev/null 2>&1; then
  gh auth login --hostname github.com --web --git-protocol https --scopes workflow
fi
gh auth setup-git
# Confirm this key matches the public key without printing key material.
python3 - "$key_path" <<'PY'
import base64, importlib.util, pathlib, sys
spec = importlib.util.spec_from_file_location('sign_update', 'scripts/sign-update.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
expected = base64.b64decode(pathlib.Path('distribution/update-public-key.txt').read_text().strip()).decode()
if module.public_key(pathlib.Path(sys.argv[1]))[0] != expected:
    raise SystemExit('The private key does not match this release; publishing stopped.')
PY
gh secret set MONKECLIENT_UPDATE_KEY --repo "$repo" < "$key_path"
git push origin HEAD:refs/heads/monkeclient/game-branding-installer
if git rev-parse --verify "refs/tags/$tag" >/dev/null 2>&1; then
  if [[ $(git rev-list -n 1 "$tag") != $(git rev-parse HEAD) ]]; then
    echo "Tag $tag already points to another commit. Increase the release version." >&2
    exit 1
  fi
else
  git tag -a "$tag" -m "MonkeClient $version"
fi
git push origin "refs/tags/$tag"
echo "Release builds started. The release appears only after all native builds pass:"
echo "https://github.com/$repo/actions"
