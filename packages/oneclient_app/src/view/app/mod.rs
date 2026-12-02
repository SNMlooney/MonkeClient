mod analytics;
mod clusters;
mod debug;
mod home;
mod stats;
mod wardrobe;

pub mod browser;
pub mod cluster;
pub mod settings;

use crate::hooks::{settled_or_loading, use_clusters, use_game_snapshot};
use crate::i18n::t;
use crate::state::{GameState as GameSnapshot, LauncherInit};
use oneclient_core::clusters::{Cluster, DirTarget};
use oneclient_events::LaunchStage;

/// Read account availability once at the top level of each launch surface.
pub fn use_launch_account_ready() -> bool {
    let account = crate::hooks::use_current_account();
    crate::hooks::try_default_account(&account).is_some_and(|account| !account.needs_sign_in())
}

pub fn account_launch_state(
    state: (&'static str, bool),
    account_ready: bool,
    sign_in_configured: bool,
) -> (&'static str, bool) {
    if !state.1 || account_ready {
        return state;
    }
    if sign_in_configured {
        ("Sign in to play", false)
    } else {
        ("Sign-in disabled", false)
    }
}

pub fn launch_button_state(
    game: &GameSnapshot,
    cluster_id: i64,
    syncing: bool,
    shared_dir_taken: bool,
) -> (&'static str, bool) {
    let state = match game.stage(cluster_id) {
        Some(LaunchStage::Checking) => (t("oneclient.app.launch.checking"), false),
        Some(LaunchStage::Waiting) => (t("oneclient.app.launch.waiting"), false),
        Some(LaunchStage::Downloading) => (t("oneclient.app.launch.downloading"), false),
        Some(LaunchStage::Launching) => (t("oneclient.app.launch.launching"), false),
        Some(LaunchStage::Running) => (t("oneclient.app.launch.running"), false),
        // The click's own flag held for a beat after a failure so a burst of clicks starts one game
        _ if game.is_launch_pending(cluster_id) => (t("oneclient.app.launch.launching"), false),
        _ if game.is_checking_updates(cluster_id) => (t("oneclient.app.launch.checking"), false),
        _ if game.is_syncing_shared(cluster_id) => (t("oneclient.app.launch.syncing"), false),
        // Core refuses it anyway the shared game dir holds one game at a time
        _ if shared_dir_taken => (t("oneclient.app.launch.folder_in_use"), false),
        _ => (t("oneclient.app.launch.launch"), true),
    };
    // Block launching while the startup bundle download is still running
    if syncing && state.1 {
        return (state.0, false);
    }
    state
}

/// Whether another shared cluster is starting or running in the shared game dir
/// dedicated clusters never collide so any number of them may run alongside
pub fn shared_dir_taken(game: &GameSnapshot, clusters: &[Cluster], cluster_id: i64) -> bool {
    let Some(this) = clusters.iter().find(|c| c.id == cluster_id) else {
        return false;
    };

    this.dir_target != DirTarget::Dedicated
        && (game.shared_sync_touches(&this.dir_target)
            || clusters.iter().any(|c| {
                c.id != cluster_id
                    && (game.is_active(c.id) || game.is_launch_pending(c.id))
                    && c.shares_dir_with(this)
            }))
}

pub fn use_shared_dir_taken(cluster_id: i64) -> bool {
    let game = use_game_snapshot();
    let clusters = settled_or_loading(&use_clusters()).unwrap_or_default();
    shared_dir_taken(&game, &clusters, cluster_id)
}

pub fn launch_syncing(launcher: &LauncherInit, uses_bundles: bool) -> bool {
    launcher.fetching || (uses_bundles && launcher.syncing_bundles)
}

pub(crate) use analytics::{analytics_body, analytics_placeholder};
pub(crate) use clusters::{
    BUNDLE_CARD_H, BUNDLE_COLUMNS, CellCard, ClusterPickerButton, ClusterPickerModal,
    CreateInstanceModal, DeleteInstanceModal, bundle_blurb, cell_card, file_keys, package_names,
};
pub use clusters::{Clusters, ExportInstanceModal};
pub use debug::Debug;
pub use home::Home;
pub use stats::Stats;
pub use wardrobe::Wardrobe;

#[cfg(test)]
mod account_launch_tests {
    use super::account_launch_state;

    #[test]
    fn missing_account_explains_sign_in_availability() {
        assert_eq!(
            account_launch_state(("Launch", true), false, false),
            ("Sign-in disabled", false)
        );
        assert_eq!(
            account_launch_state(("Launch", true), false, true),
            ("Sign in to play", false)
        );
    }

    #[test]
    fn legitimate_cached_accounts_and_game_progress_are_preserved() {
        assert_eq!(
            account_launch_state(("Launch", true), true, false),
            ("Launch", true)
        );
        assert_eq!(
            account_launch_state(("Running", false), false, false),
            ("Running", false)
        );
    }
}
