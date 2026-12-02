# MonkeClient progress

## Completed
- Recorded clean baseline `55be479a44232d9576619f9203e803b9bf4a0bb8`.
- Audited native Rust/Freya workspace, existing functionality, licensing, service and data identity risks.
- Checked Rust/Cargo 1.100.1 and disk availability (~333 GiB).
- Attempted unmodified `cargo check --locked -p oneclient_app`; sandbox DNS blocked Skia download. Network-enabled rerun started.

## Current work
- Establish native build; isolate fork identity and prevent upstream self-update/telemetry.

## Discovered issues / release blockers
- Independent Microsoft OAuth configuration/approval not supplied; authentication must not be advertised as verified.
- Upstream Sentry, CurseForge credential, update endpoint, protocol/data identity and publishing workflows must be addressed.
- Runtime Minecraft ownership/launch and graphical checks not yet performed.

## Remaining
See DEVELOPMENT_PLAN.md. No release, remote push or system-package installation authorized or performed.

## Milestone: upstream check and fork isolation
- Unmodified upstream locked check passed after Skia network access (1m23s).
- Version set to 0.1.0-alpha; internal package names retained.
- Separate MonkeClient data/legacy paths, protocol handler, IPC and window identity.
- Upstream updater has no configured source; changelog uses bundled local alpha notes.
- Removed inherited Microsoft/CurseForge application credentials and default Sentry destination. Microsoft login/refresh now fails clearly when independent configuration is absent. Authentication response bodies no longer appear in error variants.
- Crash reporting, upstream Discord presence and auto-update default off.
- Upstream publishing workflows archived under docs/upstream-workflows, outside workflow execution.
- Original SVG monkey mark rendered locally into PNG/ICO/ICNS assets; GPL notices preserved.
- Dark palette implemented through existing theme architecture.

## Milestone: features and privacy
- Added real About, Performance and Downloads & activity routes using Freya controls.
- Memory presets save the existing global profile; custom heaps reserve desktop memory, and launch validates inherited/per-instance heaps. Streaming can hide the launcher while playing.
- Added scoped Streamer Mode: account-menu names, avatars/player models and account-management details are hidden; logs, paths, chat, servers and Minecraft itself are explicitly outside scope.
- Credential/browser/device-code Debug implementations omit sensitive values; settings and provider config Debug omit keys. Settings now use private atomic JSON and old settings permissions are tightened.
- First MonkeClient debug build succeeded (2m36s); locked checks through initial pages passed. Latest privacy/render tests are being rebuilt.
- First full test run exposed share-scheme compatibility, an unused localization key and tests that assumed a configured OAuth ID. Share schemes are now accepted without taking over upstream URL registration; cancellation fixtures now construct local PKCE test sessions without production credentials.
- Added Linux scripts, desktop entry, local Arch recipe and nonpublishing Linux/Windows/macOS checks. Archived old binary-download and publication recipes.
- Applied standard cargo fmt across the upstream workspace after identifying existing formatting differences; these extra source diffs are formatting only.

## Registration decision and archive hardening
- User confirmed there is no independently approved Microsoft application registration; keep sign-in disabled. Login buttons now show a clear unavailable state; ownership/refresh logic remains intact.
- New CurseForge API requests fail with a settings instruction if no authorized key is configured; public CDN requests remain possible without fabricated credentials.
- ZIP extraction now rejects absolute/parent paths and linked destinations, writes entries through scratch files, and preserves original files when extraction fails. Regression cases cover symlink escape, hard-link replacement and size-limit failure. This is not a claim of a complete hostile-local-process/TOCTOU audit.
- A release-build Skia download hit sandbox DNS restrictions; rerun with approved build network access.

- Added an explicit Explore launcher action for the unconfigured-auth onboarding state. Users can inspect settings and instances without being stranded at disabled sign-in; it creates no account and does not relax game-launch authentication.
- Corrected suite passed all 408 app unit tests, including real Freya layout renders at three resolutions, and the auth/privacy tests. Remaining workspace tests were still running at this checkpoint.

## Milestone: instance favorites
- Added persistent favorite instance IDs in existing launcher settings (legacy settings default to an empty set).
- Instance context menus can favorite/unfavorite; the Instances page has a Favorites filter and retains the chosen sort order within favorite and nonfavorite groups.
- Favorites affect navigation/display only, not launch selection, instance files or authentication. Settings roundtrip regression covers persistence.

## Milestone: native runtime and accessibility
- Disposable native startup created a Wayland Vulkan window and SQLite database, detected both Intel and NVIDIA GPUs, and selected the compositor-preferred Intel GPU. Observation ended intentionally after 25s (exit 124); no manual gameplay or graceful-shutdown claim.
- All 30 PolyIO tests, including new archive escape/data-preservation regressions, passed.
- Final all-target workspace check and Clippy completed; a callback test convenience-method mismatch was corrected without dependency changes.
- Increased normal action-text contrast to 4.5:1 with safe black/white fallbacks for custom accents and the requested default hover purple. Added a sampled custom-accent contrast regression.

- Fixed the empty Instances page so it only reports syncing while real fetching/sync activity is present; otherwise it offers an honest create/import empty state.

## Milestone: reusable Monke Profiles
- Performance now saves current defaults as uniquely named profiles through the existing SQLite-backed profile implementation and lists confirmed saved profiles.
- Existing profiles can be applied to global defaults with actual memory validation; instance-specific overrides are preserved. No duplicate storage or new database migration was introduced.
- The profile name is checked for duplicates/reserved global name/length before creation; backend errors remain visible.

## Verified regression checkpoint
- Completed workspace suite: 1561 passed, 0 failed, 18 ignored. Includes callback-state validation, response-token redaction, ZIP escape/data-preservation and contrast checks. Monke Profiles and final branding/empty-state edits are in the following final pass.

## Performance-mod research
- Investigated the seven requested projects using current author-maintained Modrinth metadata. Project-level loader/version unions are explicitly not treated as per-release compatibility.
- Identified custom licensing/redistribution review requirements for Sodium and Entity Culling. No jars are bundled or automatic installation offered; exact-version and gameplay verification remain required. See docs/PERFORMANCE_MOD_RESEARCH.md for primary sources.

## Final-source verification
- Workspace regression suite completed successfully: **1,562 passed, 0 failed, 18 ignored** across 49 targets. Full sanitized output is in docs/verification/workspace-tests-final.txt.
- Final-source debug build passed and produced a checked Linux archive. SHA256 verification and native shared-library resolution passed.
- Source packaging uses an explicit public project-file manifest, excludes private tool/environment/runtime directories, and normalizes archive owner metadata.
- Optimized build is now running alone from the frozen source; older outdated link was deliberately cancelled (exit 130).

## Native desktop verification and sign-in guidance
- Native KDE/Wayland QA measured actual launcher frames at 1280×720, 1366×768 and 1920×1080, captured only its focused window, and closed normally with exit 0. This used isolated existing-settings data, not a real account or Minecraft session.
- Optimized native release compilation passed in 22m48s before the following small launch-state refinement; the final rebuild is in progress.
- Launch surfaces now distinguish missing accounts and unconfigured sign-in from a ready-to-launch state while preserving legitimate cached accounts and active-game labels. Two focused regression cases were added.
- Documented owner-controlled Microsoft registration, compile-time configuration and the separate unverified Minecraft API approval gate in docs/SERVICES.md. No registration or credentials were fabricated.

## Owner-supplied authentication configuration
- Owner supplied public Microsoft application ID a79857d1-874e-4788-990a-c5c484f896b0 and requested a quick finish. Configured it in .cargo/config.toml with force=false so explicit environment overrides win. No secret is stored.
- Rebuilding with the ID enables the existing browser/device sign-in UI; Minecraft API approval and actual authentication are not claimed verified. No account login is opened automatically.
- Latest unprivileged workspace run failed local mock-server/socket tests under the sandbox; rerunning with approved local-network access. The previous approved complete run passed 1562 tests, and the two added launch-state tests passed separately.
- Full standalone-source metadata verification found 15 workspace packages (not an assumed count); source extraction and offline locked metadata succeeded.

## Final quick handoff
- Owner-configured native debug build passed. Approved final workspace suite: **1,564 passed, 0 failed, 18 ignored** across 49 targets. Full output: docs/verification/workspace-tests-configured.txt.
- Configured native KDE launcher passed all three exact requested sizes and normal shutdown (exit 0).
- Refreshed owner-configured debug Linux archive and verified SHA256. Final optimized build was cancelled to honor quick finish; an older compiled release checkpoint must not be confused with the configured debug binary.
- Reports and source archive prepared locally; nothing published. Live sign-in, Minecraft API approval and real gameplay remain unverified.

## User installation
- At the owner's explicit request, installed the verified configured debug alpha to ~/.local/share/monkeclient/monkeclient, with ~/.local/bin/monkeclient and a matching KDE application menu entry/icon. No root, system-package installation or Minecraft data modification.
- Installed copy is independent of the checkout; stripped debug symbols reduce it to about 350 MiB. Desktop entry validation and KDE menu-cache refresh passed.
- Reusable installer: python3 scripts/install-user.py. Live Microsoft sign-in and Minecraft API approval remain unverified.

## WOWStudio presentation
- Owner requested WOWStudio presentation in place of upstream promotional branding. Footer now says “MonkeClient by WOWStudio”; About has explicit WOWStudio and original Polyfrost launcher/design credits. The original design copyright notice is retained in Credits.
- Service-status and optional-service consent copy now uses accurate third-party wording instead of representing those services as WOWStudio-operated. Third-party terms, endpoints, GPL notices and upstream attribution are preserved.
- Upstream language tables cannot override fork-owned footer/support/consent copy. Current fork-specific copy falls back to English until translated independently.

- WOWStudio follow-up validation: native debug build passed and all 412 launcher tests passed. Installed binary updated in place without modifying personal settings or Minecraft data. Existing open windows require reopening.

- WOWStudio native first-start check passed at 1280×720, 1366×768 and 1920×1080, with normal exit 0. Footer screenshot: docs/qa/wowstudio-first-run-1280x720.png.
