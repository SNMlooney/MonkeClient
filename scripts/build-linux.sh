#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
require_linux_build
if [[ "${1:-}" == "--debug" ]]; then
  cargo build --locked -p oneclient_app
  echo "Debug binary: $MONKE_ROOT/target/debug/oneclient_app"
else
  cargo build --locked --release -p oneclient_app
  echo "Release binary: $MONKE_ROOT/target/release/oneclient_app"
fi
