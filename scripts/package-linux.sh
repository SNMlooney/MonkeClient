#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
require_linux_build
require_command tar
if [[ "${1:-}" == "--debug" ]]; then
  profile=debug
  suffix=-debug
  ./scripts/build-linux.sh --debug
else
  profile=release
  suffix=
  ./scripts/build-linux.sh
fi
arch="$(uname -m)"
version="$(python3 -c 'import tomllib; print(tomllib.load(open("Cargo.toml", "rb"))["workspace"]["package"]["version"])')"
name="MonkeClient-linux-${arch}-${version}${suffix}"
mkdir -p target/dist
stage="$(mktemp -d "$MONKE_ROOT/target/dist/stage.XXXXXXXX")"
mkdir -p "$stage/$name/icons"
install -m755 "target/$profile/oneclient_app" "$stage/$name/monkeclient"
install -m644 LICENSE ATTRIBUTION.md README.md "$stage/$name/"
install -m644 packages/oneclient_app/icons/128x128.png "$stage/$name/icons/com.monkeclient.launcher.png"
install -m644 distribution/linux/com.monkeclient.launcher.desktop "$stage/$name/"
install -m644 docs/BUILDING.md "$stage/$name/BUILDING.md"
tar --owner=0 --group=0 --numeric-owner -czf "target/dist/$name.tar.gz" -C "$stage" "$name"
sha256sum "target/dist/$name.tar.gz" > "target/dist/$name.tar.gz.sha256"
echo "Archive: $MONKE_ROOT/target/dist/$name.tar.gz"
echo "Staging retained for inspection: $stage"
echo "This archive uses host native libraries. It is not an AppImage or an installed package."
