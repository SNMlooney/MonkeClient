# Verification record

All work is local. No release publication, push, account credentials, mod redistribution or system package installation was performed.

## Recorded evidence

- Unmodified upstream locked check passed after allowing the Skia dependency download.
- An intermediate MonkeClient native debug build passed. The later checkpoint build passed in 9m10s.
- Completed workspace suite checkpoint: **1,554 passed, zero failed, 18 intentionally ignored**. Ignored network-dependent tests were not removed. See verification/workspace-tests-checkpoint.txt. Later safety/favorites changes require the final regression pass recorded in DEVELOPMENT_REPORT.md.
- New ZIP extraction safety tests passed with the PolyIO suite: **30 passed**. Cases cover absolute/parent paths, existing symlinks, hard-link replacement and preserving original files on size-limit failure. This does not certify resistance to a hostile local process racing filesystem operations.
- Real Freya CPU raster renders completed at **1280×720, 1366×768, 1920×1080** for About, Performance and Downloads. Headings were asserted visible. The 1280×720 renders were visually inspected. These exercise real page components with a test state provider, not the full native application shell.
- A disposable native startup created a **Wayland Vulkan window**, initialized SQLite and provisioned instance metadata under `/tmp/monkeclient-desktop-check`. It detected Intel and NVIDIA devices and selected the compositor-preferred Intel integrated GPU. The 25-second observation ended with intentional timeout exit 124. There was no observed panic; graceful shutdown and manual interaction were not verified by that test.
- LICENSE and ATTRIBUTION.md remain byte-for-byte identical to the upstream baseline. External Cargo versions, sources and checksums are unchanged. Every package inherits the workspace MSRV.
- JSON, icon size, Bash syntax and Linux desktop-entry validation were checked locally.

## Headless page renders

These are real renders of added components, **not native desktop screenshots** or proof of a Minecraft session. The RAM reading comes from the test machine; it is not a benchmark.

- [Performance, 1280×720](qa/performance-1280x720.png)
- [About, 1280×720](qa/about-1280x720.png)
- [Downloads, 1280×720](qa/downloads-1280x720.png)

Regenerate all nine resolutions locally with:

```sh
MONKECLIENT_SNAPSHOT_DIR=/tmp/monkeclient-rendered cargo test --locked -p oneclient_app --lib monke_tests::monke_pages_render_at_laptop_and_desktop_resolutions
```

## Runtime scenarios still needed

Independent Microsoft registration is unavailable and the user explicitly requested leaving sign-in disabled. Account success, rejection for missing ownership, session expiration/refresh, actual Minecraft launch/exit, GPU selection during gameplay, live provider installation and package installers therefore remain unverified.

The tests cover many inherited instance/settings/download/import behaviors, but do not replace manual first-run completion, account switching, keyboard navigation across every screen, long downloads, network disconnect/retry, Wayland resize/scale changes, X11, Windows and macOS testing. See DEVELOPMENT_REPORT.md for final command outcomes and known issues.

## Native KDE window checks

Isolated existing-settings and first-start runs both created actual Wayland windows at 1280×720, 1366×768 and 1920×1080 and closed normally with exit 0. These checks preceded the supplied OAuth ID. Screenshots: [Home](qa/native-home-1280x720.png) and [first startup](qa/native-first-run-1280x720.png). The first-start screenshot prompted clearer optional-Polyfrost-service wording in the final source. No Minecraft gameplay was tested.

The malformed-settings run also created/resized/closed normally and preserved the exact invalid input as settings.json.corrupt. Its first helper assertion incorrectly depended on logs initialized after recovery; the helper now checks the preserved file itself.

Reproduce with `python3 scripts/native-smoke.py --scenario existing`, `--scenario first-run`, or `--scenario invalid-settings`. Add `--release` for an optimized binary. Requires an existing KDE session, dbus-python, PyGObject and Spectacle; the helper does not install these or change persistent compositor settings.

## Final owner-configured verification

Public Microsoft client ID configured; native debug build passed. Final approved workspace suite: **1,564 passed, 0 failed, 18 ignored**; see verification/workspace-tests-configured.txt. Configured native launcher passed all three window sizes and normal exit 0; see verification/native-configured.json and [configured Home screenshot](qa/native-configured-1280x720.png). Neither real Microsoft sign-in nor Minecraft API approval/gameplay was tested. Debug archive rebuilt and SHA256 verified.
