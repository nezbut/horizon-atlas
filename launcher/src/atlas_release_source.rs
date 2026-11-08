//! Atlas's own launcher releases (`patch: own-releases`). Horizon's signed lists (`dist.rs`) give
//! the game's builds; Atlas's launcher updates come from Atlas's releases instead, checked with
//! Atlas's keys alone (`launcher/atlas-release-keys.txt`), which verify nothing else.
//!
//! - Discovery: [`LATEST`] with `{file}` = [`POINTER`] (`{"tag": "launcher@X.Y.Z"}`) names the
//!   newest release. Only a launcher tag newer than this launcher is an update.
//! - Proof: that tag's `SHA256SUMS` and `SHA256SUMS.sig` from [`FILES`], signed for exactly that
//!   tag: a pointer that names another release can't pass that release off as this one.
//! - The archive for this platform: from [`FILES`], at the SHA-256 the verified `SHA256SUMS` lists.
use crate::backend::{self, Pinned, Release, Staged, Updates};
use horizon_release_sign::{PublicKey, SIGNATURE, SUMS};
use std::ffi::OsStr;
use std::path::Path;

/// Replaces [`LATEST`]: one https URL template with `{file}`.
pub const LATEST_VAR: &str = "ATLAS_RELEASES_LATEST";
/// Replaces [`FILES`]: one https URL template with `{tag}` and `{file}`.
pub const FILES_VAR: &str = "ATLAS_RELEASES_FILES";
/// The newest release's files.
pub const LATEST: &str = "https://github.com/nezbut/horizon-atlas/releases/latest/download/{file}";
/// A release's files.
pub const FILES: &str = "https://github.com/nezbut/horizon-atlas/releases/download/{tag}/{file}";
/// The file in which the newest release names its tag.
pub const POINTER: &str = "atlas-release.json";
/// The most [`POINTER`] may be.
const MAX_POINTER: u64 = 4 << 10;
const KEYS: &str = include_str!("../atlas-release-keys.txt");

/// The keys Atlas's releases are signed with. A file that doesn't parse gives none, and with none
/// every update is refused rather than trusted.
pub fn keys() -> Vec<PublicKey> {
    horizon_release_sign::parse_keys(KEYS).unwrap_or_default()
}

/// Where Atlas's releases are read: [`LATEST`] and [`FILES`], or their variables.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Source {
    pub latest: String,
    pub files: String,
}

impl Source {
    /// The built-in templates, each replaced by its variable. An invalid value is refused, never
    /// replaced by the default.
    pub fn built_in() -> Result<Self, String> {
        Self::from_values(
            std::env::var_os(LATEST_VAR).as_deref(),
            std::env::var_os(FILES_VAR).as_deref(),
        )
    }

    fn from_values(latest: Option<&OsStr>, files: Option<&OsStr>) -> Result<Self, String> {
        Ok(Self {
            latest: template(LATEST_VAR, latest, LATEST, false)?,
            files: template(FILES_VAR, files, FILES, true)?,
        })
    }
}

/// `var`'s `value` as a template, or `default` without one: one https address with a host and no
/// user part (no placeholder in the host either), `{file}`, and `{tag}` exactly when `tagged`.
fn template(
    var: &str,
    value: Option<&OsStr>,
    default: &str,
    tagged: bool,
) -> Result<String, String> {
    let Some(value) = value else {
        return Ok(default.to_owned());
    };
    let refused = |what: String| {
        format!("{var} is {what}: Atlas's updates are not checked until it is fixed or removed.")
    };
    let value = value
        .to_str()
        .ok_or_else(|| refused("not valid text".into()))?
        .trim();
    let host = value
        .strip_prefix("https://")
        .and_then(|rest| rest.split(['/', '?', '#']).next());
    let named = |host: &str| {
        !host.contains(['@', '{', '}']) && !host.split(':').next().unwrap_or("").is_empty()
    };
    let placeholders = value.contains("{file}") && value.contains("{tag}") == tagged;
    if !host.is_some_and(named) || !placeholders || value.contains(char::is_whitespace) {
        let wanted = match tagged {
            true => "{tag} and {file}",
            false => "{file} and no {tag}",
        };
        return Err(refused(format!(
            "{value:?}, not one https:// address with a host, {wanted}"
        )));
    }
    Ok(value.to_owned())
}

/// Whether `tag` names an Atlas launcher release: `launcher@`, then a version of digits, dots and
/// a pre-release's letters.
fn release_tag(tag: &str) -> bool {
    tag.strip_prefix(backend::LAUNCHER_TAG_PREFIX)
        .is_some_and(|version| {
            version.starts_with(|c: char| c.is_ascii_digit())
                && version
                    .bytes()
                    .all(|b| b.is_ascii_alphanumeric() || b == b'.' || b == b'-')
        })
}

/// Whether `tag` is a launcher release newer than the launcher `own`.
fn newer(tag: &str, own: &str) -> bool {
    release_tag(tag) && backend::compare_launcher_versions(tag, own).is_gt()
}

fn not_offered(tag: &str) -> String {
    format!("{tag} is not a launcher update Atlas's releases offer.")
}

/// The tag [`POINTER`] names at `source.latest`. A missing or unreadable pointer, or one that names
/// no launcher release, is an error.
fn latest_tag(source: &Source) -> Result<String, String> {
    #[derive(serde::Deserialize)]
    struct Pointer {
        tag: String,
    }
    let url = horizon_release_sign::dist::fill(&source.latest, "", POINTER);
    let bases = std::slice::from_ref(&source.latest);
    let body = crate::dist::small_from(bases, "", POINTER, MAX_POINTER, |_| Ok(()))?
        .ok_or_else(|| format!("{url} answered 404: Atlas's releases name no newest version."))?;
    let pointer: Pointer = serde_json::from_slice(&body)
        .map_err(|e| format!("{url} is not {{\"tag\": \"launcher@X.Y.Z\"}}: {e}"))?;
    if !release_tag(&pointer.tag) {
        return Err(format!(
            "{url} names {:?}, which is not a launcher release.",
            pointer.tag
        ));
    }
    Ok(pointer.tag)
}

/// The files `sums` lists, when one of `keys` signed it for exactly `tag`.
fn verified(
    tag: &str,
    sums: &[u8],
    signature: &[u8],
    keys: &[PublicKey],
) -> Result<Vec<(String, String)>, String> {
    horizon_release_sign::verify(tag, sums, &String::from_utf8_lossy(signature), keys)
        .map_err(|e| format!("Atlas's release {tag} was refused: {e}"))
}

/// A release's `SHA256SUMS` and `SHA256SUMS.sig`, as read.
type Proof = [Vec<u8>; 2];

/// `tag`'s `SHA256SUMS` and signature from `source`, proven with `keys`: the files it lists, and
/// the pair as read (the stage keeps it for the handoff's own check).
fn proof(
    source: &Source,
    tag: &str,
    keys: &[PublicKey],
) -> Result<(Vec<(String, String)>, Proof), String> {
    let bases = std::slice::from_ref(&source.files);
    let names = [SUMS, SIGNATURE];
    crate::dist::small_set_from(bases, tag, &names, crate::dist::MAX_SUMS, |files| {
        let [sums, signature] = [&files[0], &files[1]].map(|f| f.clone().unwrap_or_default());
        Ok((verified(tag, &sums, &signature, keys)?, [sums, signature]))
    })?
    .ok_or_else(|| format!("{tag} has no {SUMS} among Atlas's releases."))
}

/// The archive `asset` of `tag` from `source`, at the SHA-256 the verified `listed` gives it.
fn archive(source: &Source, tag: &str, listed: &[(String, String)], asset: &str) -> Option<Pinned> {
    let (name, sha256) = listed.iter().find(|(name, _)| name == asset)?;
    Some(Pinned {
        bases: vec![source.files.clone()],
        tag: tag.to_owned(),
        name: name.clone(),
        sha256: sha256.clone(),
        size: None,
    })
}

/// Atlas's launcher update for this launcher ([`update_in`] with the built-in source and keys).
pub(crate) fn check() -> Result<Option<Release>, String> {
    let source = Source::built_in()?;
    update_in(
        &source,
        &backend::own_tag(),
        backend::launcher_asset(),
        &keys(),
    )
}

/// The release [`POINTER`] names, when it is newer than `own` and its signed `SHA256SUMS` lists
/// `asset`, this platform's archive. None when there is no newer release or none for this
/// platform; anything that can't be read or proven is an error, never "up to date".
fn update_in(
    source: &Source,
    own: &str,
    asset: Option<&str>,
    keys: &[PublicKey],
) -> Result<Option<Release>, String> {
    let tag = latest_tag(source)?;
    let Some(asset) = asset.filter(|_| newer(&tag, own)) else {
        return Ok(None);
    };
    let (listed, _) = proof(source, &tag, keys)?;
    let Some(pinned) = archive(source, &tag, &listed, asset) else {
        return Ok(None);
    };
    Ok(Some(Release {
        name: tag.clone(),
        body: String::new(),
        date: String::new(),
        time: String::new(),
        asset: Some((
            horizon_release_sign::dist::fill(&source.files, &tag, &pinned.name),
            0,
        )),
        tag,
        withdrawn: false,
        prerelease: false,
        nightly: None,
        minecraft: None,
    }))
}

/// `game` (Horizon's list and its game update) with Atlas's launcher update from `check` in place
/// of the one Horizon's list offers. Neither failure hides the other's answer: Atlas's is
/// `launcher_error`, never "up to date", and the list's is `horizon_error`.
pub(crate) fn own_update(
    game: Result<Updates, String>,
    check: impl FnOnce() -> Result<Option<Release>, String>,
) -> Updates {
    let mut updates = game.unwrap_or_else(|e| Updates {
        horizon_error: Some(e),
        ..Updates::default()
    });
    (updates.launcher, updates.launcher_error) = match check() {
        Ok(release) => (release, None),
        Err(e) => (None, Some(e)),
    };
    updates
}

/// The archive `asset` of Atlas's `tag` with the `SHA256SUMS` and signature that prove it, when
/// `tag` is an update of the launcher `own` (`backend::stage_update`).
pub(crate) fn launcher_pinned(
    tag: &str,
    own: &str,
    asset: &str,
) -> Result<(Pinned, Proof), String> {
    pinned_in(&Source::built_in()?, tag, own, asset, &keys())
}

fn pinned_in(
    source: &Source,
    tag: &str,
    own: &str,
    asset: &str,
    keys: &[PublicKey],
) -> Result<(Pinned, Proof), String> {
    if !newer(tag, own) {
        return Err(not_offered(tag));
    }
    let (listed, proof) = proof(source, tag, keys)?;
    let pinned = archive(source, tag, &listed, asset)
        .ok_or_else(|| format!("{tag} has no {asset} among Atlas's releases."))?;
    Ok((pinned, proof))
}

/// `staged` as Atlas's keys still prove it for the launcher `own` (`update_handoff`): the stage's
/// `SHA256SUMS` and signature checked again for its tag, and the archive's SHA-256 taken from those
/// sums, never from whoever started the handoff. Horizon's list is not read.
pub(crate) fn offered_stage(work: &Path, staged: &Staged, own: &str) -> Result<Staged, String> {
    let asset = backend::launcher_asset().unwrap_or_default();
    offered_stage_with(work, staged, own, asset, &keys())
}

fn offered_stage_with(
    work: &Path,
    staged: &Staged,
    own: &str,
    asset: &str,
    keys: &[PublicKey],
) -> Result<Staged, String> {
    let stage = backend::stage_folder(work, &staged.payload).ok_or_else(|| {
        format!(
            "{} is not a launcher update this launcher downloaded.",
            staged.payload.display()
        )
    })?;
    if !newer(&staged.tag, own) {
        return Err(not_offered(&staged.tag));
    }
    let read = |name: &str| std::fs::read(stage.join(name)).map_err(|e| e.to_string());
    let listed = verified(&staged.tag, &read(SUMS)?, &read(SIGNATURE)?, keys)?;
    let (_, sha256) = listed
        .iter()
        .find(|(name, _)| name == asset)
        .ok_or_else(|| format!("{} has no {asset} among Atlas's releases.", staged.tag))?;
    Ok(Staged {
        sha256: sha256.clone(),
        ..staged.clone()
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use horizon_release_sign::{sha256_hex, sums_file, SigningKey};

    const ASSET: &str = "horizon-launcher-linux-x86_64.tar.gz";
    const OWN: &str = "launcher@0.4.0";
    const NEW: &str = "launcher@0.4.1";

    fn key() -> SigningKey {
        SigningKey::generate().unwrap().0
    }

    /// Serves an Atlas release over the loopback: `atlas-release.json` naming `pointer`, and under
    /// `tag` the archive `served`, a `SHA256SUMS` listing `listed`'s SHA-256 for it, and that list
    /// signed by `by` for `signed_for`.
    fn publish(
        pointer: &str,
        (tag, signed_for, by): (&str, &str, &SigningKey),
        served: &[u8],
        listed: &[u8],
    ) -> Source {
        let sums = sums_file(&[(ASSET.into(), sha256_hex(listed))]);
        let base = crate::dist::tests::serve(vec![
            (
                format!("latest/{POINTER}"),
                format!("{{\"tag\": \"{pointer}\"}}").into_bytes(),
            ),
            (format!("{tag}/{SUMS}"), sums.clone().into_bytes()),
            (
                format!("{tag}/{SIGNATURE}"),
                by.sign(signed_for, sums.as_bytes()).into_bytes(),
            ),
            (format!("{tag}/{ASSET}"), served.to_vec()),
        ]);
        Source {
            latest: base.replace("{tag}", "latest"),
            files: base,
        }
    }

    /// The stage `update_handoff` checks: the proof as staged, and a payload in its stage folder.
    fn stage(work: &Path, tag: &str, proof: &Proof) -> Staged {
        let stage = backend::new_stage_folder(work).unwrap();
        std::fs::write(stage.join(SUMS), &proof[0]).unwrap();
        std::fs::write(stage.join(SIGNATURE), &proof[1]).unwrap();
        Staged {
            tag: tag.into(),
            payload: stage.join("download.tar.gz"),
            // Whoever started the handoff says nothing: Atlas's signed sums do.
            sha256: "a".repeat(64),
        }
    }

    #[test]
    fn an_atlas_signed_newer_release_is_found_and_staged() {
        let atlas = key();
        let keys = [atlas.public()];
        let archive = b"Atlas's launcher";
        let source = publish(NEW, (NEW, NEW, &atlas), archive, archive);
        let found = update_in(&source, OWN, Some(ASSET), &keys)
            .unwrap()
            .expect("0.4.1 is newer than 0.4.0");
        assert_eq!(found.tag, NEW);
        assert_eq!(
            found.asset.unwrap().0,
            horizon_release_sign::dist::fill(&source.files, NEW, ASSET)
        );
        let (pinned, proof) = pinned_in(&source, NEW, OWN, ASSET, &keys).unwrap();
        assert_eq!(pinned.sha256, sha256_hex(archive));
        let work = tempfile::tempdir().unwrap();
        let to = work.path().join("download.tar.gz");
        pinned.download(&to, &|_| {}).unwrap();
        assert_eq!(std::fs::read(&to).unwrap(), archive);
        // The handoff proves the stage again, with the SHA-256 from Atlas's signed sums.
        let staged = stage(work.path(), NEW, &proof);
        let checked = offered_stage_with(work.path(), &staged, OWN, ASSET, &keys).unwrap();
        assert_eq!(checked.sha256, sha256_hex(archive));
        // A platform Atlas's release has no archive for is offered nothing.
        let other = update_in(&source, OWN, Some("horizon-launcher-other.zip"), &keys);
        assert!(other.unwrap().is_none());
    }

    #[test]
    fn a_release_signed_with_another_key_is_refused() {
        let (atlas, upstream) = (key(), key());
        let archive = b"Atlas's launcher";
        let source = publish(NEW, (NEW, NEW, &upstream), archive, archive);
        let keys = [atlas.public()];
        assert!(update_in(&source, OWN, Some(ASSET), &keys).is_err());
        assert!(pinned_in(&source, NEW, OWN, ASSET, &keys).is_err());
        // Without a key (this patch alone), nothing is trusted.
        assert!(update_in(&source, OWN, Some(ASSET), &[]).is_err());
        let work = tempfile::tempdir().unwrap();
        let sums = sums_file(&[(ASSET.into(), sha256_hex(archive))]);
        let signature = upstream.sign(NEW, sums.as_bytes());
        let staged = stage(
            work.path(),
            NEW,
            &[sums.into_bytes(), signature.into_bytes()],
        );
        assert!(offered_stage_with(work.path(), &staged, OWN, ASSET, &keys).is_err());
    }

    #[test]
    fn an_archive_that_does_not_match_the_signed_sums_is_refused() {
        let atlas = key();
        let keys = [atlas.public()];
        let source = publish(NEW, (NEW, NEW, &atlas), b"tampered", b"Atlas's launcher");
        let (pinned, _) = pinned_in(&source, NEW, OWN, ASSET, &keys).unwrap();
        let work = tempfile::tempdir().unwrap();
        assert!(pinned
            .download(&work.path().join("download.tar.gz"), &|_| {})
            .is_err());
    }

    #[test]
    fn a_release_not_newer_than_this_launcher_is_no_update() {
        let atlas = key();
        let keys = [atlas.public()];
        let archive = b"Atlas's launcher";
        for tag in [OWN, "launcher@0.3.17"] {
            let source = publish(tag, (tag, tag, &atlas), archive, archive);
            assert!(update_in(&source, OWN, Some(ASSET), &keys)
                .unwrap()
                .is_none());
            assert!(pinned_in(&source, tag, OWN, ASSET, &keys).is_err());
        }
        let source = publish(NEW, (NEW, NEW, &atlas), archive, archive);
        let (_, proof) = pinned_in(&source, NEW, OWN, ASSET, &keys).unwrap();
        let work = tempfile::tempdir().unwrap();
        let staged = stage(work.path(), NEW, &proof);
        assert!(offered_stage_with(work.path(), &staged, NEW, ASSET, &keys).is_err());
    }

    #[test]
    fn a_signature_made_for_another_tag_is_refused() {
        let atlas = key();
        let keys = [atlas.public()];
        let archive = b"Atlas's launcher";
        // 0.4.1's files, signed for 0.4.2, offered as 0.4.1.
        let source = publish(NEW, (NEW, "launcher@0.4.2", &atlas), archive, archive);
        assert!(update_in(&source, OWN, Some(ASSET), &keys).is_err());
        // A pointer that names 0.4.2 where 0.4.1's signed files lie.
        let source = publish(
            "launcher@0.4.2",
            ("launcher@0.4.2", NEW, &atlas),
            archive,
            archive,
        );
        assert!(update_in(&source, OWN, Some(ASSET), &keys).is_err());
        // A stage of 0.4.1 handed over as 0.4.2.
        let source = publish(NEW, (NEW, NEW, &atlas), archive, archive);
        let (_, proof) = pinned_in(&source, NEW, OWN, ASSET, &keys).unwrap();
        let work = tempfile::tempdir().unwrap();
        let staged = stage(work.path(), "launcher@0.4.2", &proof);
        assert!(offered_stage_with(work.path(), &staged, OWN, ASSET, &keys).is_err());
    }

    #[test]
    fn a_pointer_that_names_no_launcher_release_is_an_error() {
        let atlas = key();
        let keys = [atlas.public()];
        for pointer in [
            "v2026.12.01",
            "nightly-2026-12-01-abcdef0",
            "launcher@0.5.0/x",
            "",
        ] {
            let source = publish(pointer, (NEW, NEW, &atlas), b"a", b"a");
            assert!(
                update_in(&source, OWN, Some(ASSET), &keys).is_err(),
                "{pointer:?}"
            );
        }
        // No pointer at all.
        let base = crate::dist::tests::serve(Vec::new());
        let source = Source {
            latest: base.replace("{tag}", "latest"),
            files: base,
        };
        assert!(update_in(&source, OWN, Some(ASSET), &keys).is_err());
    }

    #[test]
    fn an_invalid_template_in_the_variables_is_refused() {
        let os = |text: &str| Some(OsStr::new(text).to_owned());
        let source = |latest: Option<std::ffi::OsString>, files: Option<std::ffi::OsString>| {
            Source::from_values(latest.as_deref(), files.as_deref())
        };
        assert_eq!(
            source(None, None).unwrap(),
            Source {
                latest: LATEST.into(),
                files: FILES.into()
            }
        );
        let mirror = source(
            os("https://mirror.example/atlas/latest/{file}"),
            os("https://mirror.example:8443/atlas/{tag}/{file}"),
        )
        .unwrap();
        assert_eq!(
            mirror.files,
            "https://mirror.example:8443/atlas/{tag}/{file}"
        );
        for files in [
            "http://mirror.example/{tag}/{file}",
            "https:///{tag}/{file}",
            "https://user@mirror.example/{tag}/{file}",
            "https://{tag}.example/{file}",
            "https://mirror.example/{file}",
            "https://mirror.example/{tag}",
            "https://a.example/{tag}/{file} https://b.example/{tag}/{file}",
            "",
        ] {
            let refused = source(None, os(files)).unwrap_err();
            assert!(refused.contains(FILES_VAR), "{files:?}: {refused}");
        }
        for latest in [
            "http://mirror.example/{file}",
            "https://mirror.example/{tag}/{file}",
            "https://mirror.example/latest",
        ] {
            let refused = source(os(latest), None).unwrap_err();
            assert!(refused.contains(LATEST_VAR), "{latest:?}: {refused}");
        }
    }

    fn release(tag: &str) -> Release {
        Release {
            tag: tag.into(),
            name: String::new(),
            body: String::new(),
            date: String::new(),
            time: String::new(),
            asset: Some((String::new(), 0)),
            withdrawn: false,
            prerelease: false,
            nightly: None,
            minecraft: None,
        }
    }

    #[test]
    fn a_failed_atlas_check_is_an_error_not_up_to_date() {
        // Horizon's list offered its own launcher: Atlas's check decides, and it failed.
        let game = || {
            Ok(Updates {
                horizon: Some(release("v2026.12.01")),
                launcher: Some(release("launcher@0.2.200")),
                ..Updates::default()
            })
        };
        let failed = own_update(game(), || Err("boom".into()));
        assert!(failed.launcher.is_none());
        assert_eq!(failed.launcher_error.as_deref(), Some("boom"));
        assert!(failed.horizon.is_some() && failed.horizon_error.is_none());
        // Up to date by Atlas's check: Horizon's launcher is never offered.
        let current = own_update(game(), || Ok(None));
        assert!(current.launcher.is_none() && current.launcher_error.is_none());
        // Horizon's list failing doesn't hide Atlas's update, and is said.
        let found = own_update(Err("list down".into()), || Ok(Some(release(NEW))));
        assert_eq!(found.launcher.unwrap().tag, NEW);
        assert_eq!(found.horizon_error.as_deref(), Some("list down"));
        assert!(found.horizon.is_none());
    }

    /// `patch: own-keys`: Atlas's key verifies Atlas's launcher updates and nothing else. It is the
    /// one key of Atlas's file, and not one of upstream's release keys, which verify the game.
    #[test]
    fn atlas_key_is_atlas_own_and_not_upstream() {
        let atlas =
            horizon_release_sign::parse_keys("OAIgGOxMjzfWZG8VPh1NN5tCKXV54/MmdJBoo/hWfMs=")
                .unwrap();
        assert_eq!(keys(), atlas);
        assert!(!horizon_release_sign::trusted_keys().contains(&atlas[0]));
    }
}
