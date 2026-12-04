use freya::prelude::*;

use super::{section_header, settings_page, settings_row};
use crate::components::{Button, IconType};
use crate::theme::{colors, text_size};

#[derive(PartialEq)]
pub struct SettingsAbout;

impl Component for SettingsAbout {
    fn render(&self) -> impl IntoElement {
        settings_page()
            .child(
                label().text("MonkeClient")
                    .font_size(text_size(32.))
                    .font_weight(FontWeight::BOLD)
                    .color(colors::fg_primary()),
            )
            .child(label().text(format!("{} · Alpha · Free and open source", env!("CARGO_PKG_VERSION")))
                .color(colors::fg_secondary()))
            .child(section_header("Credits"))
            .child(settings_row(IconType::InfoCircle, "WOWStudio",
                "MonkeClient branding and independent fork customization by WOWStudio.",
                label().text("MonkeClient")))
            .child(settings_row(IconType::InfoCircle, "Polyfrost · original launcher and design",
                "Built on Polyfrost OneLauncher / OneClient. Original notice: Design © 2026 Polyfrost. All rights reserved. MonkeClient is independently maintained; no official partnership with Polyfrost, Microsoft or Mojang is implied.",
                Button::new().secondary().text("Upstream source").on_press(|_| {
                    crate::platform::open_url("https://github.com/Polyfrost/OneLauncher");
                })))
            .child(settings_row(IconType::CodeSnippet02, "GPL-3.0-only",
                "Copyright and credits belong to their respective authors. Upstream copyright notices, LICENSE and ATTRIBUTION.md are preserved in the source distribution.",
                label().text("GPL-3.0")))
            .child(section_header("Alpha capabilities and limits"))
            .child(settings_row(IconType::Users01, "Microsoft accounts",
                if oneclient_common::constants::MICROSOFT_CLIENT_ID.is_empty() {
                    "Unavailable in this build. Independent Microsoft application registration and approval are required before sign-in can be verified."
                } else {
                    "An independent application ID was supplied at build time. End-to-end ownership verification and Minecraft launch still require runtime testing."
                }, label().text("Legitimate sign-in only")))
            .child(settings_row(IconType::RefreshCcw02, "Application updates",
                "Windows installers check MonkeClient releases and verify the release signature before installing. Automatic installation follows your update setting. Linux and macOS currently use manual downloads.",
                label().text("Signed Windows updates")))
            .child(settings_row(IconType::AlertTriangle, "Privacy and services",
                "Crash reporting is off by default and has no default destination. Minecraft, mod providers, and retained optional third-party integrations contact their own services. Accounts are stored locally with private file permissions.",
                label().text("Local data")))
            .child(settings_row(IconType::ClockRewind, "Tracked playtime",
                "Statistics record actual local Minecraft sessions. Playtime before this launcher tracked a session is not included.",
                Button::new().secondary().text("Statistics").on_press(|_| {
                    let _ = freya::router::RouterContext::get().push(crate::Route::Stats {});
                })))
    }
}
