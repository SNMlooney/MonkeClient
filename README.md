<div align="center">
<img src="packages/oneclient_app/assets/monke-icon.png" width="112" alt="MonkeClient monkey logo" />

# MonkeClient

Maintained and customized by WOWStudio, with original Polyfrost launcher and design credits preserved.

**Free, open-source Minecraft launcher · 0.1.0 Alpha**

A native Rust launcher built on Polyfrost OneLauncher / OneClient, with independent branding and a purple-and-black interface.
</div>

MonkeClient is under active development. It is **not ready for a public alpha release** until independent Microsoft authentication is configured and real Minecraft launches have been verified. No Microsoft, Mojang or Polyfrost partnership is implied.

## Features

- Supplied purple monkey icon and Monke Dark theme; existing theme editor, light mode and accessibility controls retained.
- Separate launcher data, URL handlers and desktop identity from upstream OneClient.
- Persistent instance favorites, a Favorites filter, and favorites-first ordering within instance groups.
- Existing instance creation, editing, copying, deletion confirmation, import/export, Java selection, named settings profiles, repair, mods, resource packs, shaders and logs.
- Existing Modrinth browsing and installation architecture; CurseForge requires your authorized API configuration in Settings → APIs.
- Reusable Monke Profiles save current defaults through the existing named-profile store and can be applied to global defaults or selected in instance settings.
- Performance center with memory presets, validated custom heap and desktop memory headroom. Streaming preset can hide the launcher during gameplay.
- Streamer Mode for account details in launcher menus and account management; does not hide logs, paths, chat, server addresses or Minecraft itself.
- Downloads & activity page backed by real launcher events and transfer measurements.
- Existing local playtime statistics record actual sessions, rather than fabricated historical playtime.
- About page and bundled alpha changelog; Windows releases support signed automatic updates from the MonkeClient release channel. Linux and Mac releases use manual downloads.

Existing launcher features are inherited implementations, not claims that all provider, game-version and platform combinations have been verified. See [development report](DEVELOPMENT_REPORT.md) for actual results.

## Build and run on Linux

Requires Rust **1.97 or later**, a C/C++ toolchain, CMake, Clang, pkg-config, Python and native graphics libraries. There is no JavaScript frontend build. Full package prerequisites and troubleshooting are in [docs/BUILDING.md](docs/BUILDING.md).

```sh
# From this repository:
./scripts/dev.sh
# Equivalent:
cargo run --locked -p oneclient_app

# Optimized native build:
./scripts/build-linux.sh
# Equivalent:
cargo build --locked --release -p oneclient_app

# Checks and tests:
./scripts/check.sh

# Host-library Linux archive (builds release first):
./scripts/package-linux.sh
```

The internal executable and Cargo crate remain `oneclient_app` to preserve upstream integration. The packaged local archive calls its executable `monkeclient`. No binary downloads or official MonkeClient release URLs exist yet.

## Desktop test packages

Native Windows x64, Linux x64, Intel Mac and Apple Silicon Mac builds are prepared through the **Build desktop test packages** GitHub workflow (manual, or when the prepared installer branch is pushed). The portable packages include matching source, credits, setup instructions and checksums. Native builds and live chat/gameplay must pass before these are treated as verified releases. See [desktop delivery and test steps](docs/DESKTOP_RELEASE.md).

## Microsoft accounts

The legitimate Microsoft/Xbox/Minecraft authentication and ownership checks are preserved. The upstream public application ID has been removed; authorization to reuse it has not been established. The project owner has supplied a public application ID in `.cargo/config.toml`. Its Minecraft API approval and live sign-in remain unverified. You can override it at compile time:

```sh
MONKECLIENT_MICROSOFT_CLIENT_ID='<your-approved-public-application-id>' cargo run --locked -p oneclient_app
```

Sign-in opens the Microsoft device verification page automatically. Enter the code displayed in MonkeClient; **Open in browser** reopens that same page. Browser PKCE remains a fallback when device authorization is unavailable and requires a matching registered redirect URI.

No application secret belongs in a native launcher. Supplying an ID alone does not establish Minecraft API approval or prove the sign-in flow works. Missing configuration produces an explicit error. See [service configuration](docs/SERVICES.md).

## Data safety and privacy

Linux debug data defaults to `$XDG_DATA_HOME/MonkeClient/MonkeClient-dev` (normally `~/.local/share/MonkeClient/MonkeClient-dev`), and release data to `MonkeClient/MonkeClient`. Accounts and settings use private atomic files. No upstream data is automatically adopted. Existing user-selected game directories and Minecraft installations must not be pointed at for destructive tests.

Crash reporting is off by default and has no default destination. Optional upstream chat is clearly labeled **Polyfrost community**, with a notice identifying Polyfrost's support service and WOWStudio's independent maintenance. Other optional retained Polyfrost integrations still depend on Polyfrost services and their terms. Do not enable or distribute a service configuration without authorization. Settings may be overridden with `MONKECLIENT_SETTING_<KEY>`; overrides do not overwrite saved preferences.

## Platforms and limitations

CachyOS/Arch Linux and KDE Wayland are the primary target. Native build results, GUI evidence and unverified areas are recorded in [DEVELOPMENT_REPORT.md](DEVELOPMENT_REPORT.md). Windows/macOS checks are configured in CI, but local Linux development does not verify installers on those systems.

A personal server-list manager, verified optimization-mod recommendations, companion HUD mod, independent cloud services, signed updates and full cross-platform release packaging remain future work. Downloads & activity is session history, not a durable queue with cancel/retry controls. Do not expect measured FPS claims or bundled performance mods.

## Contributing and license

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [development plan](DEVELOPMENT_PLAN.md) and [progress](PROGRESS.md).

Licensed **GPL-3.0-only**; [LICENSE](LICENSE) remains unchanged. MonkeClient is independently maintained from [Polyfrost OneLauncher / OneClient](https://github.com/Polyfrost/OneLauncher), baseline commit `55be479a44232d9576619f9203e803b9bf4a0bb8`. Preserve [ATTRIBUTION.md](ATTRIBUTION.md), upstream source notices and third-party licenses. The original release history remains in [CHANGELOG.md](CHANGELOG.md); fork changes are tracked separately at its beginning. Upstream signing, trademarks and service credentials are not assumed to transfer.
