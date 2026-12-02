#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
require_linux_build
exec cargo run --locked -p oneclient_app -- "$@"
