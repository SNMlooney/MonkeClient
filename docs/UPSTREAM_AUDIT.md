# Upstream audit

Audit baseline: `55be479a44232d9576619f9203e803b9bf4a0bb8` (Polyfrost OneLauncher / OneClient 2.14.0). Initial Git tree was clean. No user changes were present. Audit performed 2026-12-01 before implementation changes.

## Architecture

This is a native Rust application, not Tauri, Electron, or a web frontend. The workspace uses resolver 3, edition 2024, and documents Rust >=1.97. No toolchain file pins Rust; CI selects stable. Installed rustc/Cargo are 1.100.1. There is no package.json or JavaScript build.

Workspace packages: `oneclient_app`, `oneclient_auth`, `oneclient_cluster`, `oneclient_common`, `oneclient_content`, `oneclient_core`, `oneclient_db`, `oneclient_discord`, `oneclient_events`, `oneclient_java`, `oneclient_macro`, `oneclient_mc`, `oneclient_net`, `oneclient_polyplus`, `polyio`. Internal names will remain for compatibility.

- UI: Freya 0.5.4 with Skia, Winit, AccessKit, typed routes, state hooks, query cache and reusable controls. Entry: packages/oneclient_app/src/main.rs; library: src/lib.rs; routes: src/routes.rs. Assets, translations and JSON themes are embedded. AppShell, SettingsShell, ClusterShell and onboarding layouts already exist. The navigation is a responsive top bar, not a sidebar.
- Backend: Tokio services composed by oneclient_core; events and commands connect to Freya. The app preserves this architecture.
- Instances: clusters and dedicated/shared groups, create/edit/copy/delete confirmation, import/export, profile settings, repair/reset, icons, worlds, screenshots, logs, package management, sorting/filtering and session tracking are already implemented. Inspect packages/oneclient_cluster and core/clusters.
- Installation: oneclient_mc validates Minecraft metadata, plans libraries/assets and constructs launch arguments; core/game orchestrates actual processes and records sessions. Metadata includes Java requirements. Upstream supports Vanilla, Fabric, Forge, NeoForge, Quilt through its metadata service; live availability needs verification.
- Mods: oneclient_content has Modrinth and CurseForge providers, dependencies, updates, enable/disable, local manifests and content-addressed storage. Browser supports mods, modpacks, shaders, textures and worlds; MRPACK and CurseForge imports exist. Bundles use Polyfrost metadata. Preserve provider compatibility filters.
- Authentication: Microsoft browser PKCE with loopback callback and device-code flow, Xbox/XSTS, Minecraft token, entitlements/profile checks, refresh and local account switching. Offline identities already exist behind a Microsoft-account requirement; no new bypass will be added. Credentials are private atomic JSON with owner-only permissions, not encrypted keyring storage. Independent Microsoft registration/approval is a release blocker; upstream client authorization must not be assumed transferable. Auth error formatting currently includes some raw service bodies and warrants redaction.
- Java: executable probing and version/architecture resolution; Mojang, Microsoft, Adoptium, Zulu, Liberica, GraalVM, Corretto vendor integrations. No blanket Java-version substitution is needed.
- Downloads: oneclient_net bounded retries (three file attempts), range/resume support, event progress, size and checksum validation, atomic destination handling. Existing activity/notifications can be reused.
- Settings: recoverable JSON with migrations, damaged-file handling, global and named game profiles. SQLite/sqlx 0.9 with checked-in .sqlx query metadata and chronological migrations stores instances, content and actual game sessions.
- Existing statistics include real local playtime. No synthetic statistics are needed. No independent personal server CRUD page was identified.

## Identity and external services

Original directories are based on Polyfrost/OneClient (and OneClient-dev). Legacy relocation happens at startup; identifiers must be changed together to prevent adoption of upstream data. URL handlers, Windows IPC, desktop files, shortcut bundle IDs, tray strings and window app IDs require isolation too.

The updater uses cargo-packager-updater with a Polyfrost GitHub release endpoint and signing public key. It must not remain active in the fork. Changelog also comes from upstream releases and must become local. Sentry has an upstream fallback DSN and crash reporting defaults on; fork builds must remove that fallback and default off. Discord uses an upstream app identity. Microsoft and CurseForge ship upstream credentials/configuration; no right to reuse these is assumed. Modrinth is direct; Polyfrost metadata, bundles, legal documents, social/chat/wardrobe/Plus, crash-data, server status and optional cloud sync remain service dependencies until individually replaced or disabled. Do not blindly replace their protocol URLs with invented URLs.

## Build, packaging and verification baseline

Official commands: `cargo run -p oneclient_app`, `cargo build --release -p oneclient_app`. Packaging uses cargo-packager 0.11.8 with Cargo metadata (NSIS, app, dmg, deb, AppImage) and RPM metadata. Distribution also includes Flatpak and Nix, plus upstream publishing workflows for AUR/COPR/Flatpak, release, nightly, changelog, Crowdin. These automated publishers must be quarantined for an independent fork.

Linux CI requires C/C++ toolchain, cmake, pkg-config, clang, Python, Fontconfig/FreeType, GL, X11/Xcursor/Xi/Xrandr, xkbcommon and xkbcommon-x11, Wayland, D-Bus, and FUSE2 for AppImage tooling. Arch/CachyOS equivalents: `base-devel cmake clang python fontconfig freetype2 libglvnd libx11 libxcursor libxi libxrandr libxkbcommon libxkbcommon-x11 wayland dbus fuse2 libdecor`. Administrator installation is not authorized. Installed disk has ~333 GiB free. Initial compile found native libraries but Skia's GitHub binary download was blocked by sandbox DNS; rerun requested network access. No dependencies have been upgraded.

~1,783 test attributes occur across workspace sources. Freya headless tests, unit tests, HTTP/mock tests, archive checks and DB tests exist; this count is not a passing-test claim. Appropriate checks: fmt, check, clippy, workspace tests, debug/release build; no frontend npm checks apply. GUI/Wayland/NVIDIA and Minecraft authentication/launch require explicit runtime verification. Cross-platform packaging cannot be claimed verified on Linux.

## License and companion mod

LICENSE is GPL-3.0; manifests specify GPL-3.0-only. Preserve LICENSE, ATTRIBUTION.md, file notices and upstream changelog history. Fork modifications must remain GPL-compatible and source must accompany distribution as required. Existing SignPath, upstream signing and publication credentials do not transfer to the fork.

Minecraft-side integrations are fetched bundles, JVM mods and Plus services; Rust launcher code is not an in-game HUD framework. No suitable local Java/Kotlin companion-mod project was found in the workspace. A separate optional Fabric Java project, version-pinned and independently tested, is a future milestone; no HUD support is claimed here.
