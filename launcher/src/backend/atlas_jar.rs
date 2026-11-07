//! Atlas (`patch: choose-jar`): preparing from a client jar the player picked. `backend.rs` calls in
//! here where upstream takes the chosen Minecraft folder.
use super::prepare_store::{assets_folder, OwnerDownloader};
use super::*;

/// The folder a picked client jar stands for wherever a folder is wanted: the one it is in. A
/// folder stands for itself.
pub(super) fn folder_of(minecraft: &Path) -> PathBuf {
    match minecraft.is_file() {
        true => minecraft.parent().unwrap_or(minecraft).to_path_buf(),
        false => minecraft.to_path_buf(),
    }
}

/// Whether `minecraft` is a picked jar. One that has since been deleted still is, so that
/// `sources::from_jar` says so.
fn is_picked_jar(minecraft: &Path) -> bool {
    minecraft.is_file()
        || (!minecraft.is_dir()
            && minecraft
                .extension()
                .is_some_and(|e| e.eq_ignore_ascii_case("jar")))
}

/// Upstream's `prepare_store::prepare_minecraft_dir`, except that a picked jar is prepared from
/// (`sources::from_jar`) when the player's own install is asked for.
pub(super) fn prepare_minecraft_dir(
    request: &PrepareMinecraft<'_>,
    fetch: sources::Fetch,
    owner_download: OwnerDownloader<'_>,
    log: &dyn Fn(String),
) -> Result<PathBuf, String> {
    let jar = request.chosen;
    if request.from != MinecraftFrom::Install || !is_picked_jar(jar) {
        return super::prepare_minecraft_dir(request, fetch, owner_download, log);
    }
    let version = &request.pins.version;
    let others: Vec<PathBuf> = minecraft_folders()
        .into_iter()
        .filter(|d| d != request.linked)
        .collect();
    let found = sources::from_jar(jar, request.pins, request.linked, &others, fetch, log);
    if request.reused {
        return Ok(assets_folder(found, &folder_of(jar), version, log));
    }
    match found? {
        sources::Resolved::Folder(dir) => Ok(dir),
        sources::Resolved::NotFound(checked, incomplete) => Err(incomplete_or_not_found(
            version, &checked, jar, incomplete, "",
        )),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn settings_keep_the_picked_jar() {
        let picked = Settings::parse(r#"{"minecraft_jar": "/x/26.3.jar"}"#);
        assert_eq!(picked.minecraft_jar, Some(PathBuf::from("/x/26.3.jar")));
        assert_eq!(Settings::parse("{}").minecraft_jar, None);
        let text = serde_json::to_string(&picked).unwrap();
        assert_eq!(
            Settings::parse(&text).minecraft_jar,
            Some(PathBuf::from("/x/26.3.jar"))
        );
    }

    #[test]
    fn a_picked_jar_is_told_from_a_folder() {
        let dir = std::env::temp_dir().join(format!("horizon-atlas-jar-{}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(dir.join("folder.jar")).unwrap();
        let jar = dir.join("26.3.jar");
        fs::write(&jar, b"fake").unwrap();
        assert!(is_picked_jar(&jar));
        assert_eq!(folder_of(&jar), dir);
        assert!(!is_picked_jar(&dir));
        assert_eq!(folder_of(&dir), dir);
        // A folder named like a jar is a folder; a jar deleted since is still the player's pick.
        assert!(!is_picked_jar(&dir.join("folder.jar")));
        assert!(is_picked_jar(&dir.join("gone.JAR")));
        assert!(!is_picked_jar(&dir.join("gone")));
        fs::remove_dir_all(&dir).unwrap();
    }
}
