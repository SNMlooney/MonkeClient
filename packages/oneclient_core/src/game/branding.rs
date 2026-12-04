//! MonkeClient's own display adapter, separate from downloaded third-party mods.
use std::path::{Path, PathBuf};

use sha2::{Digest, Sha256};

use crate::LauncherResult;
use oneclient_common::domain::GameLoader;

const AGENT: &[u8] = include_bytes!("../../assets/monke-branding-agent.jar");
const PRESENTATION: &[u8] = include_bytes!("../../assets/monke-branding-mod.jar");
const ADD_MODS: &str = "-Dfabric.addMods=";

async fn asset(root: &Path, name: &str, bytes: &[u8]) -> LauncherResult<PathBuf> {
    let hash = Sha256::digest(bytes)
        .iter()
        .take(8)
        .map(|byte| format!("{byte:02x}"))
        .collect::<String>();
    let path = root.join(format!("{name}-{hash}.jar"));
    if tokio::fs::read(&path).await.ok().as_deref() != Some(bytes) {
        polyio::write_atomic(&path, bytes).await?;
    }
    Ok(path)
}

fn add_arguments(arguments: &mut Vec<String>, agent: &Path, presentation: &Path) {
    let existing = arguments
        .iter()
        .rev()
        .find_map(|arg| arg.strip_prefix(ADD_MODS))
        .unwrap_or_default()
        .to_string();
    arguments.retain(|arg| !arg.starts_with(ADD_MODS));
    let path = presentation.to_string_lossy();
    let separator = if cfg!(windows) { ';' } else { ':' };
    let combined = if existing.is_empty() {
        path.into_owned()
    } else if std::env::split_paths(&existing).any(|item| item == presentation) {
        existing
    } else {
        format!("{existing}{separator}{path}")
    };
    arguments.push(format!("{ADD_MODS}{combined}"));
    let agent_argument = format!("-javaagent:{}", agent.display());
    if !arguments.contains(&agent_argument) {
        arguments.push(agent_argument);
    }
}

pub(super) async fn apply(loader: GameLoader, arguments: &mut Vec<String>) -> LauncherResult<()> {
    if !matches!(loader, GameLoader::Fabric | GameLoader::Ornithe) {
        return Ok(());
    }
    let root = oneclient_common::paths::data_dir()?.join("branding");
    let agent = asset(&root, "agent", AGENT).await?;
    let presentation = asset(&root, "presentation", PRESENTATION).await?;
    add_arguments(arguments, &agent, &presentation);
    tracing::info!("MonkeClient in-game presentation adapter enabled");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn existing_extra_mods_and_agents_are_preserved_without_duplicates() {
        let mut arguments = vec![
            "-Xmx4G".into(),
            "-Dfabric.addMods=other.jar".into(),
            "-javaagent:other-agent.jar".into(),
        ];
        add_arguments(
            &mut arguments,
            Path::new("agent.jar"),
            Path::new("monke.jar"),
        );
        add_arguments(
            &mut arguments,
            Path::new("agent.jar"),
            Path::new("monke.jar"),
        );
        assert_eq!(
            arguments
                .iter()
                .filter(|arg| arg.starts_with(ADD_MODS))
                .count(),
            1
        );
        assert_eq!(
            arguments
                .iter()
                .filter(|arg| *arg == "-javaagent:agent.jar")
                .count(),
            1
        );
        assert!(arguments.contains(&"-javaagent:other-agent.jar".into()));
        let mods = arguments
            .iter()
            .find_map(|arg| arg.strip_prefix(ADD_MODS))
            .unwrap();
        assert_eq!(
            std::env::split_paths(mods).collect::<Vec<_>>(),
            vec![PathBuf::from("other.jar"), PathBuf::from("monke.jar")]
        );
    }

    #[tokio::test]
    async fn immutable_assets_repair_corruption_without_touching_mods_or_user_data() {
        let scratch = std::env::temp_dir().join(format!("monke-branding-{}", uuid::Uuid::new_v4()));
        let path = asset(&scratch, "agent", b"own-asset").await.unwrap();
        assert_eq!(tokio::fs::read(&path).await.unwrap(), b"own-asset");
        tokio::fs::write(&path, b"corrupt").await.unwrap();
        assert_eq!(asset(&scratch, "agent", b"own-asset").await.unwrap(), path);
        assert_eq!(tokio::fs::read(&path).await.unwrap(), b"own-asset");
        tokio::fs::remove_dir_all(scratch).await.unwrap();
    }
}
