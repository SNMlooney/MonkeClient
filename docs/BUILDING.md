# Building MonkeClient

## Requirements

The audited foundation requires Rust >=1.97 and edition 2024. Development here uses rustc/Cargo 1.100.1. Every package inherits the minimum compiler version. Dependencies remain pinned in Cargo.lock; do not update them to troubleshoot a missing native package. Stable rustfmt and clippy are used. There is no Node/npm dependency.

CachyOS/Arch package names (an administrator may install these if missing; development scripts never run this command):

```sh
sudo pacman -S --needed base-devel cmake clang python pkgconf fontconfig freetype2 libglvnd libx11 libxcursor libxi libxrandr libxkbcommon libxkbcommon-x11 wayland dbus libdecor
# Optional for AppImage tooling only:
sudo pacman -S --needed fuse2
```

Ubuntu equivalents are listed in `.github/workflows/check.yml`. Native compilation needs access to crates.io, the pinned plusrenderer Git dependency and Skia release assets on GitHub. A Skia download failure may trigger a much larger source build. Preserve TLS certificate validation; resolve network access rather than disabling it.

## Commands

Run these from the repository; scripts locate its root automatically:

```sh
./scripts/dev.sh
./scripts/build-linux.sh --debug
./scripts/build-linux.sh
./scripts/check.sh
./scripts/package-linux.sh --debug
./scripts/package-linux.sh
./scripts/package-source.sh
```

Debug binary: `target/debug/oneclient_app`. Release binary: `target/release/oneclient_app`. Archives: `target/dist/MonkeClient-linux-<architecture>-<version>[-debug].tar.gz`, with SHA256 sidecars. Packaging retains a staging directory for inspection and never installs files globally. These archives depend on host native libraries; they are not universal Linux binaries. A debug archive is explicitly named as such.

Optional cargo-packager configuration is retained in `packages/oneclient_app/Cargo.toml` for `deb`, `appimage`, `nsis`, `app`, `dmg`. The upstream CI used cargo-packager 0.11.8. No system-wide installer is run by our scripts; these formats require separate testing before distribution. Do not use archived upstream release recipes, signing configuration or download hashes.

`distribution/arch/PKGBUILD` builds a local binary package from files you provide beside it: the compiled release binary renamed `monkeclient`, the desktop entry, the 128px icon renamed `com.monkeclient.launcher.png`, LICENSE and ATTRIBUTION.md. Run `makepkg` without root after copying those files. Its SKIP checksums are only for local inputs; generate checked hashes and review GPL source-distribution obligations before redistribution. No AUR publishing happens automatically.

## Desktop and isolation

The application ID is `com.monkeclient.launcher`, with matching icon and desktop-entry identity. Runtime protocol schemes are `monkeclient` (release) and `monkeclient-dev` (debug); upstream URL handlers are not overwritten. Window minimum is 800×600; target QA sizes are 1280×720, 1366×768 and 1920×1080.

For a disposable manual session, redirect XDG config/data/cache into a fresh directory under `/tmp` while keeping the real Wayland runtime directory:

```sh
mkdir -p /tmp/monkeclient-manual/{config,data,cache}
XDG_CONFIG_HOME=/tmp/monkeclient-manual/config \
XDG_DATA_HOME=/tmp/monkeclient-manual/data \
XDG_CACHE_HOME=/tmp/monkeclient-manual/cache \
  cargo run --locked -p oneclient_app
```

Use a new disposable directory for each first-start test. Do not redirect an existing production configuration or import a personal Minecraft installation for tests. No KDE shortcuts, drivers, kernel or global performance settings are changed. Wayland/NVIDIA rendering must be verified on the actual desktop; headless snapshots alone cannot establish compositor compatibility.

## Common issues

- Missing `pkg-config` package: scripts print the exact library name; install its matching development package with administrator approval.
- DNS/download failure: allow required network destinations and retry once. Do not change dependency versions or TLS settings.
- Memory pressure while linking tests: `cargo test --locked --workspace -j 2`; `MONKECLIENT_TEST_JOBS` controls the check script's test jobs.
- Missing Microsoft configuration: see SERVICES.md. This is a release blocker, not a network workaround.
- Corrupt settings: upstream recovery preserves a damaged copy and salvages valid fields. Back up data before manual recovery or migration.

Source archives include explicit project source/build/documentation locations and a file manifest, excluding runtime data and private tool/environment directories. Archive ownership metadata is normalized. External dependency sources and their redistribution obligations must still be reviewed for a public release.
