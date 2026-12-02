use crate::LauncherResult;
use oneclient_net::RequestClient;

#[derive(Debug, Clone, PartialEq, Eq, serde::Deserialize)]
pub struct ChangelogEntry {
    pub version: String,
    pub body: String,
}

#[tracing::instrument(level = "debug", skip(_net))]
pub async fn fetch_changelog(_net: &RequestClient) -> LauncherResult<Vec<ChangelogEntry>> {
    Ok(vec![ChangelogEntry {
        version: env!("CARGO_PKG_VERSION").to_string(),
        body: include_str!("../../../docs/ALPHA_CHANGELOG.md").to_string(),
    }])
}
