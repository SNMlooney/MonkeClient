#!/usr/bin/env bash
set -euo pipefail
MONKE_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd -- "$MONKE_ROOT"
require_command() {
  command -v "$1" >/dev/null 2>&1 || { echo "Missing prerequisite: $1. See docs/BUILDING.md." >&2; exit 1; }
}
require_rust() {
  require_command rustc
  require_command cargo
  echo "Using $(rustc --version)"
  # Every package inherits the workspace MSRV, so Cargo rejects older compilers.
}
require_linux_build() {
  require_rust
  for tool in cc c++ cmake pkg-config python3 clang; do require_command "$tool"; done
  for lib in fontconfig freetype2 x11 xcursor xi xrandr xkbcommon xkbcommon-x11 wayland-client wayland-egl dbus-1 gl; do
    pkg-config --exists "$lib" || { echo "Missing native library: $lib. See docs/BUILDING.md." >&2; exit 1; }
  done
}
