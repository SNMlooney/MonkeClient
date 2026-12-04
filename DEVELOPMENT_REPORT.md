# MonkeClient development report

**Version:** 0.1.0-alpha. **Status:** development alpha; configured native Linux debug build verified. Authentication and gameplay are not yet verified. The project is not declared stable or ready for public release.

Upstream baseline: `55be479a44232d9576619f9203e803b9bf4a0bb8`, OneClient 2.14.0 / Polyfrost OneLauncher. Initial Git tree was clean. User changes were not overwritten; no commits or pushes were made. The user initially chose to leave sign-in disabled, then supplied public application ID a79857d1-874e-4788-990a-c5c484f896b0 and requested a quick finish. The ID is now an overridable Cargo build default. Its ownership, Microsoft configuration and Minecraft API approval have not been independently verified.

## Implemented work

1. Audited the native Rust/Freya workspace, backend services, SQLx/SQLite, auth, mods, Java, downloads, packaging, service identities, licensing and CI; findings are in docs/UPSTREAM_AUDIT.md.
2. Established upstream compilation and MonkeClient debug builds using installed Rust/Cargo 1.100.1 and existing native libraries. External dependency versions/checksums are unchanged. All workspace packages inherit Rust >=1.97.
3. Set the workspace to 0.1.0-alpha, retaining internal crate/binary names to preserve the working architecture. Added independent window/package ID `com.monkeclient.launcher`, separate data paths, protocol schemes, Windows IPC and shortcut identity. Removed the upstream NSIS migration that deleted the old OneClient executable.
4. Created an original monkey SVG, PNG sizes, ICO/ICNS and reproducible icon-generation script. Applied the purple/black theme through existing Freya palettes; updated window/onboarding/package/English UI branding while retaining upstream service, bundle and file-format references.
5. Added About with independent-fork attribution, version, service/privacy explanations and actual limitations. Bundled the alpha changelog locally. Disabled upstream launcher updating by leaving no update source or signing identity configured.
6. Added a Performance page: detected system RAM, RAM-aware preset choices and validated custom allocations through existing controls, conservative profile recommendations and saved global heap settings. Balanced, Maximum FPS, Visual Quality, Modded and Streaming presets change real memory preferences; Streaming also uses the inherited hide-while-playing setting. They make no FPS claims, install no mods and add no arbitrary JVM flags. Launch validates per-instance/inherited heap headroom.
Monke Profiles now saves current defaults through the existing SQLite store, checks duplicate/reserved names, lists confirmed profiles, and applies profiles to global defaults without changing per-instance overrides. Profile-save failures produce notifications.
7. Added scoped Streamer Mode persisted in existing settings. It hides account-menu names, account-management details and avatars/player models. It does not hide logs, paths, chat, server addresses, all possible error text or Minecraft itself, and does not alter launch credentials.
8. Added persistent instance favorites, favorite/unfavorite context actions, Favorites filtering and stable favorites-first ordering within existing groups. The selected sort remains meaningful within each partition.
9. Added Downloads & activity using the existing real notification/task/transfer event pipeline. Corrected unknown-size progress so receiving bytes does not fabricate completion or a total. No durable queue/cancel/retry capability is claimed; the original operation is the retry path.
10. Removed inherited Microsoft client and CurseForge key configuration. Microsoft browser/device/refresh entry points report an explicit missing-registration error; Unconfigured builds disable sign-in controls with an explanation; the final owner-configured build enables the preserved sign-in flow. Unconfigured onboarding can explicitly Explore launcher without creating an account; game launch still requires a legitimate account. CurseForge requests fail clearly until an authorized key is supplied, while public CDN requests can proceed without an empty/fabricated key.
11. Made crash reporting off by default with no default destination; disabled unconfigured reporting/Discord UI controls. Preserved PKCE, ownership checks, legitimate token refresh and TLS. Hardened error-callback CSRF ordering and removed raw auth response-body/parser-value logging. Credentials, browser/device sessions, settings, provider configuration and profile-query keys have redacted Debug output. Settings now use private atomic JSON and restrict legacy settings permissions.
12. Hardened ZIP extraction against traversal/absolute paths and existing linked destinations, with scratch-file publication that preserves existing files on failed extraction and avoids modifying other hard-link targets. Added regression tests; no claim of a complete hostile-local-process race audit is made.
13. Reused existing instance management, Java detection/install, provider search/dependency/update logic, modpack import/export, named settings profiles, session tracking, repair, logs, reduced-motion and keyboard infrastructure. These are preserved implementations, not newly verified gameplay claims.
14. Added local Linux dev/build/check/archive scripts, desktop integration and a local Arch binary recipe. Archived upstream publishing workflows and binary-download recipes instead of redirecting them to invented fork URLs. Added nonpublishing Linux checks and Windows/macOS checks for future CI.
15. Investigated all seven requested performance-mod candidates against author-maintained Modrinth metadata; documented exact-version and licensing gates without bundling or inventing compatibility. See docs/PERFORMANCE_MOD_RESEARCH.md.
16. Rewrote project documentation, contribution/security guidance, issue/PR templates and preserved upstream changelog history. Documented the companion-mod investigation and phased Java/Fabric plan; no companion mod is claimed built.

## Architecture and modified files

No launcher-core rewrite or frontend framework change was made. New code fits existing Freya routes, shared palette, event store, JSON preferences, global game profiles and Rust service architecture. No new database migration was needed for favorites/privacy preferences; reusable Monke Profiles use the existing SQLite-backed named-profile implementation. Native executable remains `oneclient_app`; archive staging renames it to `monkeclient`.

Primary functional changes are in common paths/constants/memory/performance; app constants/routes/themes/navigation/notifications/account UI; auth data/errors/PKCE callback handling; core launch/settings/reporting/changelog; net provider configuration; and PolyIO archive extraction. Existing source files were normalized with `cargo fmt` after the baseline showed formatting differences. Those additional source diffs are formatting-only.

A changed-file inventory is saved to docs/MODIFIED_FILES.txt; use `git diff` to inspect each change, including the archived workflows/packaging.

## Verification outcomes

See docs/QA.md and docs/verification for recorded evidence. Checkpoint results are distinguished from the final owner-configured build.

| Check | Recorded result |
|---|---|
| Upstream locked app check | Passed after Skia download access |
| Native debug builds | Passed, including owner-configured client ID; latest build 22.25s |
| Workspace suite checkpoint | 1,562 passed, 0 failed, 18 ignored; two later launch-state tests also passed |
| PolyIO archive regression suite | 30 passed |
| Added-page headless rendering | Passed at 1280×720, 1366×768, 1920×1080 |
| Native Wayland window QA | Existing-settings and first startup: measured all three requested sizes, normal exit 0 |
| Licensing/dependency audit | Original license/attribution unchanged; external dependency pins unchanged |
| Final all-target check and Clippy | Passed; inherited warnings remain |
| Final formatting | Passed |
| Final-source debug build/archive | Configured debug binary and archive passed; SHA256 verified |
| Owner-configured workspace tests | Passed: 1,564 tests, 0 failures, 18 intentionally ignored across 49 targets |
| Release build/package | Optimized checkpoint compiled in 22m48s. Later link cancelled for quick finish; no final configured release archive claimed |
| Minecraft authentication and gameplay | Public client ID configured; live sign-in, approval, ownership and gameplay unverified |
| Windows/macOS builds/installers | Not locally verified |

The initial suite failures (share-scheme support, an unused translation key, auth cancellation fixtures) were corrected. A later new callback test initially used an unavailable reqwest query convenience feature; it now uses existing URL query construction, without adding/upgrading dependencies. Known inherited compiler/lint warnings include the Freya route derive, unused dependency declarations and style suggestions. Warnings are not hidden or promoted to passing gameplay claims.

## Data and platform limitations

- Microsoft application configuration/approval and real ownership/refresh/launch testing remain P0 release blockers. No cracked authentication or credential collection was introduced.
- Optional Polyfrost metadata/bundles/legal/social/cloud/wardrobe and translation services remain upstream dependencies and may retain service branding; an independent public release must decide how to support or disable them. Remote translations may still contain upstream product names. New pages are currently English.
- No official update service, public release URLs, signing identity or independent cloud service exists. No automatic application update can replace the fork with upstream.
- Downloads & activity is session-local history. Per-file cancel, explicit durable queues and independent retry controls remain unfinished.
- A standalone personal server manager/status protocol, compatibility-verified optimization-mod recommendations and a companion HUD mod remain unfinished. Existing named settings profiles and tracked sessions are preserved rather than reimplemented.
- Linux is the tested build environment. Native startup used the Intel GPU selected by Wayland; NVIDIA was detected, but discrete-GPU rendering and Minecraft GPU selection are unverified. X11 and other desktop environments require testing.
- Credentials are private local files, not encrypted OS keyring data. Custom commands, logs and imported/mod-generated content can contain private information; no automatic diagnostic uploads were added. Full telemetry payload redaction and filesystem concurrency audits are still needed before enabling reporting or claiming comprehensive data safety.
- No system packages were installed. The environment already supplied the native build libraries. Skia/test dependency downloads required approved network access. Optional cargo-packager was not initially available; AppImage/DEB/NSIS/DMG outputs are not implied by a native build.

Windows installer process checks still refer to the retained `oneclient_app` executable name. Side-by-side behavior with upstream OneClient must be tested before distributing Windows installers.

## Exact commands and artifacts

From the project root:

```sh
# Launch MonkeClient:
./scripts/dev.sh
# Equivalent:
cargo run --locked -p oneclient_app

# Build optimized native binary:
./scripts/build-linux.sh
# Equivalent:
cargo build --locked --release -p oneclient_app

# Full checks:
./scripts/check.sh

# Host-library Linux archive:
./scripts/package-linux.sh
```

Debug binary: `target/debug/oneclient_app`. An older checkpoint release binary exists at `target/release/oneclient_app`; it predates the supplied client ID and final UI refinements. Rebuild with `./scripts/build-linux.sh` before using it. The current verified configured binary is the debug binary. Generated archives belong under `target/dist/` with SHA256 sidecars; the verified debug archive is `target/dist/MonkeClient-linux-x86_64-0.1.0-alpha-debug.tar.gz` (about 329 MiB) with its `.sha256` sidecar. Its contents and native shared-library resolution were checked. These are local artifacts, not published releases or universal AppImages.

## Recommended next milestones

1. Finish real browser/device sign-in and registration configuration checks with the owner; preserve tokens locally and never include them in reports.
2. Confirm Minecraft API approval for the supplied Microsoft application, then verify legitimate sign-in, ownership rejection, refresh/expiration, launching, actual process exit and playtime recording with owned Minecraft.
3. Decide retained Polyfrost services/bundles/cloud behavior and audit telemetry/import paths before a public alpha.
4. Test live Modrinth installation/update/dependencies, modpack import, Java selection and offline/error recovery in disposable instances.
5. Verify Linux packaging and cross-platform CI, configure authenticated signed releases only after approval, and provide corresponding GPL source/notices with distributions.
6. Extend complete features: further Monke Profiles management, server management, download retry/cancel controls and optional version-pinned JVM companion mod.

## Final handoff

The final configuration uses the owner's public Microsoft application ID through `.cargo/config.toml` with `force=false`; environment overrides still work. Run `./scripts/dev.sh`, then Settings → Accounts → Add Microsoft account. No password, client secret or token was requested or stored in the repository. Sign-in controls being enabled is not proof that authentication succeeds. Browser loopback registration and Minecraft API authorization still require live testing.

The unprivileged last workspace rerun failed tests requiring local sockets. This was not recorded as passing; the approved rerun passed all 1,564 tests (18 ignored). Full output: docs/verification/workspace-tests-configured.txt. Optional upstream service consent now explicitly identifies Polyfrost policies and explains the decline path, rather than presenting them as mandatory MonkeClient terms.

Source archive validation extracted only project files, confirmed SQLx offline query data, excluded tool/runtime/credential paths, and successfully resolved all 15 workspace packages with offline locked Cargo metadata. The source archive is target/dist/MonkeClient-source-0.1.0-alpha.tar.gz with a SHA256 sidecar. It is regenerated after final documentation updates.

The final owner-configured debug binary also passed isolated native KDE/Wayland checks at 1280×720, 1366×768 and 1920×1080, with normal exit 0. Evidence: docs/verification/native-configured.json. The debug Linux archive checksum was verified after rebuilding with the supplied client ID. No live authentication was attempted and no account tokens were collected.

## Permanent user installation

At the user's subsequent explicit request, installed the configured alpha executable under `~/.local/share/monkeclient/monkeclient`, a command at `~/.local/bin/monkeclient`, and a validated KDE application-menu entry at `~/.local/share/applications/com.monkeclient.launcher.desktop`. The icon and GPL notices are installed alongside it. KDE's menu cache was refreshed successfully. No root was used. The installed executable is independent of the repository and survives reboots; it uses the verified debug profile with debug symbols stripped (about 350 MiB). Run it from the KDE menu or `~/.local/bin/monkeclient`. Automatic updates remain disabled.

## WOWStudio branding follow-up

At the user's request, the onboarding footer now reads “MonkeClient by WOWStudio”. About → Credits identifies WOWStudio's fork customization and retains Polyfrost's original launcher/design credit, including the original design copyright notice. Optional-service UI uses neutral third-party wording instead of implying WOWStudio owns upstream services. Required license/copyright notices, actual legal documents and service URLs remain accurate. Upstream language downloads cannot overwrite the fork-owned footer and support/consent wording.

Native debug compilation passed (22.54s); all 412 launcher library/UI tests passed, including page rendering at all three resolutions and translation-key checks. Updated the permanent user installation with the new binary and validated/refreshed its KDE menu entry. Close and reopen any previously running MonkeClient window to see the updated executable.

## December 3 icon, login and branding update

Installed the supplied transparent purple monkey icon and rebuilt the local debug executable. Automatic Microsoft sign-in now opens the same device verification page the owner confirmed works manually, avoiding the screenshot's loopback redirect mismatch in the normal device flow. Closed/error login recovery, callback reads and safe OAuth diagnostics were improved. Remaining everyday OneClient labels were rebranded; at the owner's request, upstream chat remains available as **Polyfrost community**, with persistent third-party service attribution and unmodified messages. The configured browser PKCE fallback still needs a matching registered redirect.

Final launcher suite: 412 passed. Rebranding core suite: 399 passed with one socket test explicitly filtered. The full workspace attempt passed 1,528 tests and failed 41 due to this environment's denied sockets/network; 18 were ignored. No live gameplay success is claimed. The final build and user installation succeeded. See [dated verification report](docs/verification/2026-12-03-readiness.md) for exact scope and limitations.

## Desktop candidate and chat follow-up

Added a fallback from Polyfrost's player directory to the existing official Minecraft Java resolver; separated missing profiles, lookup failures and service-side enrollment errors. Friend responses accept valid empty/null success replies, reject self-adds/overlapping submissions, and guard account switches. Chat delivery now shows errors. Social sessions remain idle while declined/disabled and resume after explicit valid acceptance. No live friend request/message was sent.

The targeted library suite passed 492 tests (416 app, 33 common, 43 service), with four socket-based WebSocket tests explicitly filtered for this environment. Workspace Clippy and six packaging privacy/integrity tests passed. Both debug and optimized Linux builds passed, and the installed debug launcher was updated. The optimized build took 15m17s. Portable native packaging, matching source/checksums and a manual four-target GitHub artifact workflow are prepared. Windows/Mac native jobs and live friend/message/gameplay verification remain pending; the GitHub connection was offered but is not confirmed. See [desktop release instructions](docs/DESKTOP_RELEASE.md) and [candidate verification](docs/verification/2026-12-03-release-candidate.md).

## December 4 desktop release and Windows updater preparation

Version 0.2.0-alpha adds native release publication for Windows NSIS/ZIP, Linux AppImage/tar.gz, both Mac app ZIPs, and standalone corresponding source. Windows has an independent owner-controlled HTTPS update channel and pinned public key; saved update preferences persist, with automatic updates enabled for new Windows settings. OpenSSL signs updater-compatible Ed25519 envelopes. Only the public key is committed; the private key lives outside the checkout with mode 0600. NSIS supports passive updates, shortcut preservation, custom paths and launcher-unlock waiting. Linux/Mac remain manual-update packages. Historical disabled-updater statements above describe earlier builds. See docs/DESKTOP_RELEASE.md for current behavior and publication steps. Native CI, public upload and real Windows update verification remain required; local preparation alone does not establish a published release.
