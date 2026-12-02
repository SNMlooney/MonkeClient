#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
require_linux_build
cargo fmt --all -- --check
cargo check --locked --workspace
cargo clippy --locked --workspace --all-targets
cargo test --locked --workspace --no-fail-fast -j "${MONKECLIENT_TEST_JOBS:-2}"
