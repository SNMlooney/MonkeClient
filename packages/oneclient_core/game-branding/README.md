# MonkeClient game presentation adapter

This project contains MonkeClient's own Java instrumentation agent and a separate Fabric resource companion. It adapts PolyPlus's in-game presentation at class-load time and retains the original downloaded mod and its integrity/hash data.

- UI string constants and display annotations use MonkeClient. Service-status labels continue to identify Polyfrost.
- Menu/footer/watermark images use the exact supplied PNG; a narrow render bridge avoids flattening it through upstream's monochrome icon tint. The wordmark is an outlined Poppins asset.
- Runtime class names, mod IDs, protocol URLs, networking, Microsoft authentication, privacy/consent implementation and copyright notices are preserved. It does not accept terms, log in, send messages or enable telemetry.
- The agent and helper are separate JARs. The helper is loaded alongside Compose through Fabric's additional-mod property; compile-time type stubs are never included in either shipped JAR.
- Rust materializes content-addressed copies of its own bundled JARs and adds the agent/additional-mod launch arguments for Fabric/Ornithe. Existing user-supplied additional mods and Java agents are preserved. Other loaders are left alone.

Rebuild with `python3 scripts/build-game-branding.py` using a JDK that supports `--release 8` and fontTools. Ordinary Rust builds use the checked-in outputs and need no Java compiler. Run `python3 scripts/test-game-branding.py` for a real `-Xverify:all` JVM smoke test of labels, annotations, render routing, assets, untouched credits/endpoints and consent behavior. The Painter stub is only a compile-time descriptor; Compose supplies the real runtime class.

The adapter was audited against the locally installed PolyPlus 2.5.4 / OneConfig 1.10.4 for Minecraft 1.21.11. This is not a claim that every historical mod/loader combination has been tested. No downloaded JAR, world, account, launcher profile or mod configuration is edited. Close Minecraft and restart the launcher/game to load the new agent. In-game GUI verification still requires an actual game session.
