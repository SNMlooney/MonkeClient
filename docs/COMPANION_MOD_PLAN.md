# Optional MonkeClient companion mod investigation

The audited workspace has no local Gradle-based Java/Kotlin HUD mod project. Upstream launcher bundles contain Minecraft-side mods, while Polyfrost Plus, OneConfig-related integrations and plusrenderer are service/rendering integrations rather than a ready-to-fork HUD source tree here. A Rust renderer preview does not imply a working in-game client mod.

Keep the launcher primarily Rust. Build a separate optional JVM mod with a real mod-loader entry point. Start with one explicitly supported Fabric/Minecraft version and the Java toolchain required by that version. Independently verify loader mappings and APIs before choosing dependency versions; do not claim cross-version support from a launcher manifest alone.

## First complete milestone

1. Add an isolated `companion/` Gradle project with GPL-compatible source and licensing, pinned Gradle wrapper, Fabric Loom, loader/API and mappings; verify official compatibility before committing versions.
2. Implement a small FPS and session-time overlay using the loader's supported HUD/render callback. Read actual frame-rate and elapsed-session values; do not simulate results.
3. Persist visibility, text color and position in a validated local mod configuration. Provide a keyboard-accessible configuration screen and reset action. Coordinates are an optional later feature because of streaming privacy.
4. Build a real distributable JAR and run it in a disposable owned Minecraft instance. Test startup, resize, GUI scale, menus, world join/leave and graceful absence of optional dependencies.
5. Install only after an explicit user action, checking Minecraft/loader compatibility and a release checksum through the existing launcher provider infrastructure. The companion must not be required for ordinary Minecraft launch.
6. Avoid telemetry, credentials, multiplayer automation, combat assistance, server-rule bypasses and anti-cheat evasion. Do not integrate tokens with the HUD.

Subsequent independent milestones: armor/potion state, editable HUD positions, ping returned by the legitimate client connection, keystrokes/CPS from actual input events, privacy settings and supported replay integration. Each needs gameplay testing and clear server-policy compatibility. No companion functionality or successful mod build is claimed by this launcher development session.
