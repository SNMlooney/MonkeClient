pub const WINDOW_APP_ID: &str = "com.monkeclient.launcher";
pub const WINDOW_TITLE: &str = "MonkeClient";

/// Independent Windows channel; downloaded installers require this fork's signature.
#[cfg(target_os = "windows")]
pub const UPDATE_SOURCE: Option<(&str, &str)> = Some((
    "https://github.com/SNMlooney/MonkeClient/releases/download/monkeclient-updates/latest.json",
    include_str!("../../../distribution/update-public-key.txt"),
));
#[cfg(not(target_os = "windows"))]
pub const UPDATE_SOURCE: Option<(&str, &str)> = None;
pub const RELEASES_URL: &str = "https://github.com/SNMlooney/MonkeClient/releases";
