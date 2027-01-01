# Project map

## What Atlas is
`nezbut/horizon-atlas` is an unofficial fork of the **launcher** of Horizon (`horizon-rust/horizon`, Minecraft
Java rewritten in Rust; its version is `minecraft.version` in `research-lock.json`). It changes the launcher (`launcher/`) only; the game is Horizon's, unmodified, and
the launcher installs it exactly as upstream's does: from Horizon's signed lists (`releases.json` and friends,
fetched from `horizon_addresses::DIST_BASES`, `https://dl.playhorizon.dev/{tag}/{file}`, or `HORIZON_DIST`, verified
through upstream's root key and roles, `launcher/src/dist.rs`; upstream's docs/security.md, "Signed lists"). Atlas
plays offline without a Microsoft account
(several offline names, each with its own skin and cape, on a "Profile" tab), lets the player pick their own
client jar, installs beside the official launcher instead of over it, and updates itself from this repository's
releases, signed with Atlas's own key. Microsoft sign-in is not offered (Atlas has no Azure client ID of its own;
Horizon's may not be used): its buttons open a dialog that says so.

## What `main` is
An upstream commit (the current *base*: the tag `launcher@X.Y.Z` at it, or `main@<sha>` when Atlas sits on a commit
of upstream's main that no tag names, as Atlas 0.4.0 does) plus a linear stack of Atlas commits:
- seven **patches**, by exact subject, in history order:
  Since upstream's `launcher@0.2.70` the window's `impl Launcher` is split over many files (`launcher_*.rs`,
  `blocks_*.rs`, `glass_*.rs`, `frame.rs`, `startup.rs`); `main.rs` keeps the `Page` enum, the `Launcher` struct
  and the macOS menus. The seams below name the file each now lives in.
  - `patch: choose-jar`: its code is in files of its own since the sync to `launcher@0.2.181`, which upstream never
    touches: `sources/atlas_jar.rs` (`from_jar`; tests in `sources/atlas_jar_tests.rs`), `backend/atlas_jar.rs`
    (`prepare_minecraft_dir`: a picked jar goes to `from_jar`, anything else to upstream's function of that name in
    `prepare_store`; `folder_of`) and `atlas_jar.rs` (the window: picking, the blocky row, the glass folder menu's
    items). Seams: `backend::preparer` (calls `atlas_jar::folder_of` and `atlas_jar::prepare_minecraft_dir`),
    `backend::minecraft_dir`, `Settings::minecraft_jar` (`backend/settings.rs`), `launcher_play.rs`
    (`prepare_version` takes the jar first), `blocks_play.rs` (`atlas_jar_row`), `glass_home.rs`
    (`atlas_jar_items`, `atlas_jar_pick`), the `mod` lines in `sources.rs`, `sources_tests.rs`, `backend.rs` and
    `main.rs`, CLI `settings minecraft-jar` (`cli.rs`, its help in `cli/args.rs`, `cli/settings_output.rs`,
    `docs/launcher-commands.md`, which a test regenerates from the CLI). Accepts only the pinned release jar
    (sha1 from `research-lock.json`); the jar needs the `libraries` and `assets` of a launcher install next to it
    or in another launcher.
  - `patch: own-releases`: Atlas's own release source, `launcher/src/atlas_release_source.rs` (since Atlas 0.4.0;
    upstream lists its own launcher builds in its signed lists, which Atlas reads only for the game). Two URL
    templates, `LATEST` = `https://github.com/nezbut/horizon-atlas/releases/latest/download/{file}` and `FILES` =
    `https://github.com/nezbut/horizon-atlas/releases/download/{tag}/{file}`, overridden by `ATLAS_RELEASES_LATEST`
    and `ATLAS_RELEASES_FILES` (checked like `dist::bases_from`: https, a host, no user part, the placeholders; an
    invalid value is refused, never replaced). Discovery: `LATEST`'s `atlas-release.json` (`{"tag":
    "launcher@X.Y.Z"}`, at most 4 KiB), an update only when newer than `own_tag()`. Proof: that tag's `SHA256SUMS` and
    `SHA256SUMS.sig` from `FILES`, checked with `horizon_release_sign::verify` and Atlas's keys
    (`launcher/atlas-release-keys.txt`, created empty by this patch: it alone trusts nothing); the signature is bound
    to the tag. The archive (`launcher_asset()`) from `FILES` at the SHA-256 of the verified sums. Seams:
    `backend.rs` `releases_and_updates` (`atlas_release_source::own_update` puts Atlas's update, or
    `Updates::launcher_error`, in place of the one Horizon's list offers; a failed Horizon list is
    `Updates::horizon_error`, so neither failure hides the other), `stage_update` (calls
    `atlas_release_source::launcher_pinned`), the `#[cfg_attr(not(test), allow(dead_code))]` on upstream's
    `launcher_pinned` and `offered_stage` (Atlas no longer calls them; upstream's tests still do),
    `Updates { .., ..Updates::default() }` in `releases_and_updates_with`; `update_handoff.rs` `install`
    (`atlas_release_source::offered_stage`: the stage's sums and signature checked again with Atlas's keys, the
    SHA-256 from them, no Horizon list needed); `launcher_messages.rs` (`update_error` from `horizon_error`),
    `blocks_settings.rs` and `cli/system.rs` (`launcher_error`, `horizon_error` shown, never "up to date"); `lib.rs` (`pub
    mod atlas_release_source`); the `platform_assets_are_published` test in `backend.rs` reads `atlas-release.yml`
    (Atlas drops upstream's game workflows). "Update the launcher automatically" (off by default):
    `atlas_updates.rs` (Atlas's own `<data_dir>/atlas/settings.json`, the decision, the offer and the switch's row),
    seams in `launcher_messages.rs` (one condition before `update_launcher`), `frame.rs` (the glass rail's card and
    its dot), `blocks_chrome.rs` (the blocky sidebar), `glass_settings.rs` and `blocks_settings.rs` (the row under
    "Install new versions automatically"), `main.rs` (`mod atlas_updates`); its keys in every lang file.
  - `patch: branding`: a link to this repository, the first of the glass rail's links (`frame.rs`, one lang key in
    every `launcher/lang/*.json`), the window title and title-bar name "Horizon Atlas" (`titlebar.rs`; a second
    launch finds the open window by it, `startup.rs` `focus_open_window`) and the
    macOS app menu "Horizon Atlas Launcher" (`main.rs`).
  - `patch: own-keys`: Atlas's public key in `launcher/atlas-release-keys.txt` (its only key), and the test
    `atlas_key_is_atlas_own_and_not_upstream` in `atlas_release_source.rs` (Atlas's file holds exactly that key, and
    upstream's `horizon_release_sign::trusted_keys()` does not). Since Atlas 0.4.0
    `crates/horizon-release-sign/release-keys.txt` and the crate's tests are exactly upstream's: Atlas's key verifies
    only Atlas's launcher updates, upstream's keys never verify an Atlas release.
  - `patch: offline`: Atlas's own module `launcher/src/offline/` (offline names and their skins and capes, the
    one-time migration from Atlas 0.1.x, the game's offline session, the `horizon-launcher offline ...` CLI),
    the window's `atlas_ui.rs` (who plays, the account menu's offline rows, Atlas's dialogs) and
    `atlas_profile.rs` (the Profile tab); seams in `account.rs` (Atlas's own accounts file and keychain service;
    first line of `session_for_game`), `main.rs` (`Page::Profile`, `Page::ALL`, the `atlas` field),
    `launcher_setup.rs` (`AtlasUi::load`), `launcher_render.rs` (the Profile page, Escape, Atlas's dialog),
    `startup.rs` (`offline::cli::from_env` before `cli::run`; since 0.2.181 the one-window lock `launcher.lock` and
    its focus files sit in `atlas/`: in the shared data folder Atlas would raise the official launcher's window and
    close), `atlas_owner()` in `blocks_play.rs`, `glass_home.rs`
    and `glass_home_lists.rs` (Join), `atlas_play_owner()` in `home.rs` and `glass_home.rs` (for an offline name the
    big button says "Prepare & play", never "Sign in to play"), `switch_page.rs`, `frame.rs`, `owner_page.rs`, `servers_page.rs`
    and `servers_page/actions.rs` (`Field::AtlasName`), the test fixtures in `launcher_messages.rs` and
    `wardrobe_page.rs` that write an `accounts.json` (into `atlas/`), `lib.rs`; Atlas's `launcher/tests/owner_gate.rs`; its keys in every lang file.
  - `patch: no-sign-in`: without a client ID the Microsoft sign-in opens Atlas's dialog (seam at the top of
    `begin_sign_in` in `launcher_play.rs`, the dialog in `atlas_ui.rs`), and the glass top bar leaves out its Sign
    in with Microsoft button (one line in `frame.rs`), so the eight tabs fit at the default window width.
  - `patch: own-install`: Windows installs as "Horizon Atlas Launcher" (`installer.rs` constants, keys
    `...\Uninstall\HorizonAtlas` and `Software\Horizon\Atlas`, folder `%LOCALAPPDATA%\Programs\Horizon Atlas Launcher`),
    the option to remove an old Atlas copy from the official launcher's folder (`installer_atlas.rs`,
    `atlas_install.rs`, `setup_page.rs`), the one-time "Atlas now installs on its own" dialog, a picked folder that
    is the official launcher's gets Atlas's own inside it (`atlas_install::install_folder`), the uninstaller's data
    switch limited to `atlas/` (upstream's moved Cargo home in local app data is shared too, and stays); Linux menu entry `horizon-atlas.desktop` ("Horizon Atlas", `desktop.rs`),
    moved from the old entry by itself; `packaging/linux/appimage.sh`; the setup window's heading
    (`setup_page.rs`); its keys in every lang file. Upstream texts Atlas replaced stay as literals
    in a `const _` in `atlas_install.rs`: since 0.2.125 upstream's tests want `lang/en.json` to hold exactly the
    strings the code names (each patch adds its own there too, and only adds), and every one of them translated in
    `zh.json`.
- `atlas:` commits: `tools/atlas_sync.py` and its tests, `Taskfile.yml`, the three workflows,
  `tools/atlas_installer_e2e.ps1`, `install.sh`, README, AGENTS.md, CODEOWNERS, THIRD_PARTY_NOTICES,
  `docs/superpowers/` (specs, plans, roadmap, owner checklist), this skill.
`git log $(git merge-base main refs/remotes/upstream/main)..main` (or `refs/upstream/tags/launcher@<base>..main`
on a tag) lists exactly how Atlas differs from upstream (upstream's tags live in the `refs/upstream/tags/`
namespace, see below).

## Why issues exist
Upstream releases a launcher tag several times a day and changes the same files Atlas's patches touch. Replaying
the patches onto a new tag is a `git rebase --onto`; it works unless upstream changed the same lines. Then a human
has to resolve the conflict. The automation never guesses: it stops, publishes nothing, leaves `main` as it was,
and opens an issue that names the cause.

## Tools and workflows
- `Taskfile.yml` (go-task; `task --list`): `check` (fmt, clippy `-D warnings`, launcher tests with `owner_gate`,
  sync tool tests, actionlint; stops at the first failure), `test`, `test:sync`, `lint:workflows`, `build`,
  `status` (base, newer upstream tag, next version, `git status -sb`), `upstream:fetch` (from the environment's
  `UPSTREAM_GIT_URL` when set, else GitHub; `rehearse` fetches through it too), `rehearse -- <ref>`
  (replays the patches onto `<ref>` in a fresh scratch clone), `clone:sync` (brings `main` up to date after a
  sync; changes nothing when the clone has commits of its own), `run:scratch` / `run:copy` (the built launcher on
  scratch folders; `run:copy` starts with a copy of the real `accounts.json` and `skins/` to try the 0.1.x
  migration). No task commits or pushes. Builds honour `CARGO_TARGET_DIR`.
- `tools/atlas_sync.py`, run as `uv run tools/atlas_sync.py <command>` (or `./tools/atlas_sync.py`): its PEP 723
  script metadata asks for Python 3.11+ and no dependencies, and only `uv run <script>` reads it, so not
  `python3 tools/atlas_sync.py` (Ubuntu 22.04's python3 is 3.10). Tests: `tests/test_atlas_sync.py`, run with
  `task test:sync` (`uv run --python '>=3.11' python -m unittest discover -s tests -p 'test_atlas*.py'`).
  Commands: `new-tag` (newest upstream `launcher@N.N.N` newer than every upstream tag HEAD already holds, and only
  when that tag holds the upstream commit the stack sits on (`git merge-base --is-ancestor <base> <tag>`); else
  prints nothing. A tag cut from a branch that left upstream's main before that commit, such as a hotfix of an older
  release, is passed over with a line on stderr: rebasing onto it would move the stack backwards and replay
  upstream's commits as Atlas's), `base` (the upstream commit the stack sits on, the newest commit of HEAD's history that an
  upstream tag or `refs/remotes/upstream/main` also holds: named by the newest upstream tag at exactly that commit,
  else `main@<sha7>`), `next-version` (Atlas's next version: the highest
  own `launcher@*` tag, patch +1, first `0.1.0`), `rebase TAG` (`git rebase --onto TAG $(git merge-base HEAD TAG)`:
  the old base is the exact upstream commit the stack sits on, so a stack on a tag replays from that tag and one on
  `main@<sha>` from that commit; resolves by itself the
  conflicts that need no human: an upstream workflow file gets the Atlas commit's version when both sides
  changed it and is deleted when either side deleted it, `.github/actionlint.yaml` gets the Atlas commit's version
  (its runner labels are for Atlas's own workflows; upstream's are for the workflows Atlas drops), and a
  `launcher/lang/*.json` where the patch only adds keys gets upstream's file plus those keys; any other
  conflict aborts cleanly and prints `FAILED_PATCH=<subject>`; on success each resolved file goes to stderr as
  `resolved: <path> in "<commit>" (<how>)`, which the sync run's summary lists), `rebase-onto REF` (the same onto any ref, e.g.
  `upstream/main`, used by `main-check`), `resolve` (that resolution for the commit a hand-run rebase stopped on),
  `drop-workflows`, `title ATLAS UPSTREAM` (the release title, `Horizon Atlas X.Y.Z · based on Horizon launcher
  A.B.C`, or `... · based on Horizon main <sha7>` for `UPSTREAM` = `main@<sha>`), `release-notes ATLAS UPSTREAM
  ATLAS_RELEASES_JSON UPSTREAM_RELEASES_JSON` (the release body: what Atlas
  is, which Windows file to download, Horizon's own notes of every launcher release after the previous Atlas
  release's base, newest first and at most 10, each in a collapsed `<details>` block whose summary counts its
  changes, with `@login` quoted and `#N` linked to Horizon's issues, then the licence from `launcher/Cargo.toml`
  and the release's source; a missing or broken JSON file only leaves Horizon's notes out, never fails; on
  `main@<sha>` no Horizon notes, and the release after one whose base is not a version gets the new tag's notes
  only).
- `.github/workflows/atlas-sync.yml`: four times a day (04:17, 10:17, 16:17 and 22:17 UTC) and by hand (input `dry_run`, default true); `main-check` runs only on the 04:17 run and by hand.
  Jobs: `build` (no secrets; fetch, find tag, rebase, fmt, tests, bundle), `publish` (the only job with
  `SYNC_TOKEN`; pushes `main` with a lease and starts `atlas-release`; skipped on dry run), `report` (opens the
  issue with the default token), `main-check` (rebases onto upstream `main` and runs `cargo check`, never
  publishes), `report-main`. `build` and `main-check` install uv (`astral-sh/setup-uv`, pinned by commit, no
  cache) to run the sync tool; `publish` runs no repository code and has no uv. Both fetch upstream's tags and
  `main` from `${{ vars.UPSTREAM_GIT_URL || 'https://github.com/horizon-rust/horizon.git' }}`: the repository
  variable `UPSTREAM_GIT_URL` (set to `https://gitlab.com/horizon-rust/horizon.git` while GitHub hides
  horizon-rust/horizon; deleted when it is back) replaces GitHub. The drift notice compares from the exact upstream
  commit the stack sat on (`git merge-base HEAD <tag>`).
- `.github/workflows/atlas-release.yml`: inputs `version`, `upstream_tag` (`launcher@X.Y.Z`, or `main@<sha>` for a
  commit of upstream's main), `dry_run`. `meta`, `build` (Linux,
  macOS arm64 and Intel, Windows x64 and ARM64; Windows ARM64 is allowed to fail), `sign` (the only job with the
  signing key, environment `release`, restricted to `main`; a dry run signs with a throwaway key), `release`
  (writes the title and notes with `atlas_sync.py title` and `release-notes`, through uv, from this repository's
  release list (default token) and Horizon's, read with plain `curl -fsSL` from
  `${{ vars.UPSTREAM_RELEASES_URL || 'https://api.github.com/repos/horizon-rust/horizon/releases?per_page=100' }}`
  (GitHub's JSON shape; `https://dl.playhorizon.dev/releases.json` has it too), `[]` when a fetch fails; if the tool
  or uv fails, a fallback title and a one-line body pointing to the README and the release's source; verifies the
  signature as launchers do, with `verify --key` and Atlas's key from `launcher/atlas-release-keys.txt` (a dry run:
  the throwaway key), never upstream's `release-keys.txt`; its token only reads, since it runs the repository's code),
  `publish` (only when `dry_run` is `false`, environment `release`: the one job whose token writes; it runs no code
  from the repository, only `gh release create` with the built, signed and checked files plus `atlas-release.json`
  = `{"tag": "launcher@<version>"}`, made there after the checks and not in `SHA256SUMS`, 13 files in all, tag
  `launcher@<version>`, marked latest: launchers find the newest release through that file). Its tests run in a
  scratch home (`HORIZON_LAUNCHER_HOME` and the rest), as upstream's do since 0.2.70.
  It is a copy of upstream's `launcher.yml`, so upstream changes to that file do not reach it by themselves.
  Atlas's own step after `package.sh` renames the macOS app to `Horizon Atlas.app` (bundle id
  `io.github.nezbut.horizon-atlas`), signs it again and rebuilds the zip and `.dmg`; upstream's `packaging/macos/`
  is not patched.
- `.github/workflows/atlas-ci.yml`, for every push and pull request: `launcher` (Linux: the sync tool's tests
  through uv, fmt, launcher tests, `owner_gate`) and `windows` (launcher tests, a release build, then `tools/atlas_installer_e2e.ps1`, which
  installs, removes and uninstalls in a scratch profile and checks that the official launcher's install, keys
  and the shared data folder are never touched).
- Atlas's versions are its own (`0.1.0`, `0.1.1`...). The version and tag reach the build as
  `HORIZON_LAUNCHER_VERSION` / `HORIZON_LAUNCHER_TAG`; `launcher/Cargo.toml` is never edited.

## Git facts that matter
- Upstream's tags are copied to the **local** namespace `refs/upstream/tags/launcher@*` by
  `git fetch --no-tags upstream '+refs/tags/launcher@*:refs/upstream/tags/launcher@*'`. They are never pushed
  and never mixed with Atlas's own `launcher@0.1.x` release tags. Every runner and every clone fetches them again.
- Nothing stores the "current base": it is computed from the commit graph (the upstream commit the stack sits on:
  the newest commit of `main`'s history that an upstream tag or upstream's `main` holds, named by its tag or
  `main@<sha7>`). A rebase replays from `git merge-base HEAD <new ref>`. After a rebase and a push the next run
  knows the new base by itself.
- Rebasing rewrites the commits of the stack, so pushing the result to `main` needs `--force-with-lease`.
- For the same reason, after every successful sync a clone's `main` is both ahead of and behind `origin/main`.
  That is expected; `references/rebase-playbook.md` section 9 brings the clone up to date (never a plain `git pull`).

## Secrets and who reads them
- `RELEASE_SIGNING_KEY`: Ed25519 private key (base64 PKCS#8), in the environment `release`, read only by the
  `sign` job. The public key (32 raw bytes, base64) is in `launcher/atlas-release-keys.txt` (never in upstream's
  `crates/horizon-release-sign/release-keys.txt`).
- Repository variables (not secrets): `UPSTREAM_GIT_URL` (where `atlas-sync` fetches upstream; unset: GitHub) and
  `UPSTREAM_RELEASES_URL` (where `atlas-release` reads Horizon's release notes; unset: GitHub's API).
- `SYNC_TOKEN`: a fine-grained personal access token (Contents, Workflows, Actions, Issues: read and write, only
  this repository), a repository secret, read only by `publish`. It expires (at most a year): an authentication
  error in `publish` or in a checkout that uses it means it lapsed; the user makes a new one (steps are in
  `docs/superpowers/owner-checklist.md`, section 4).

## On the player's machine
- Linux (`install.sh`): the launcher is one file, `~/.local/share/horizon-atlas/horizon-atlas` (a symlink in
  `~/.local/bin`), with its own menu entry `horizon-atlas.desktop`. Self-update downloads the release archive into
  `~/.local/share/horizon-launcher/.launcher-update/<pid>-<nonce>/`, checks the signed SHA-256 (Atlas's key only),
  unpacks, checks again, copies the new binary next to the old one and renames it over it. It does
  so by itself only with "Update the launcher automatically" on (off by default): off, the launcher still checks
  and offers the new version, and downloads it when the player presses Update. Game builds update separately, from
  Horizon's signed lists, exactly as in upstream's launcher.
- Windows: `%LOCALAPPDATA%\Programs\Horizon Atlas Launcher\horizon-launcher.exe`, Start menu and Apps entry
  "Horizon Atlas Launcher". Atlas 0.1.x installed into the official launcher's folder
  (`...\Programs\Horizon Launcher`); a copy still running there shows a one-time dialog pointing to the new
  installer. macOS: `Horizon Atlas.app` (`install.sh` puts it in `~/Applications/Horizon Atlas/`); a self-update
  keeps the bundle where it is, so a 0.1.x `Horizon.app` keeps its name until reinstalled.
- Data: the data folder (`~/.local/share/horizon-launcher`, `%APPDATA%\horizon-launcher`, ...: settings,
  installed game builds, servers) is shared with the official launcher on purpose. Atlas's own data is its
  subfolder `atlas/`: `accounts.json` and `account-secrets.json` (Atlas's own accounts, none in 0.2.0),
  `offline.json` (offline names, their skin models, who plays), `skins/<name>.png` and `<name>.cape.png`,
  `windows-move-dismissed`, `settings.json` (Atlas's own settings: `auto_update_launcher`, off when missing). On the first start of 0.2.0 the names, selection and skins of Atlas 0.1.x are copied
  from the shared `accounts.json` and `skins/` (read only, once: `offline.json`'s existence marks it). Saves live in
  `~/.local/share/horizon` (the game's folder).
- For its own updates the launcher reads `github.com/nezbut/horizon-atlas/releases/latest/download/atlas-release.json`,
  then that tag's `SHA256SUMS` and `SHA256SUMS.sig` (`ATLAS_RELEASES_LATEST` and `ATLAS_RELEASES_FILES` replace the
  addresses); a failed check is shown in the window and by `horizon-launcher update --check`, never "up to date".
  Atlas 0.3.x found its updates through GitHub's API and the Atom feed, and accepts 0.4.0 (same signing format, same
  key).

## Where the reasoning is written down
`docs/superpowers/specs/2026-11-08-atlas-launcher-fork-design.md` (design and non-goals),
`docs/superpowers/plans/2026-11-08-atlas-launcher-fork.md` (what was built, with an "As built" section),
`docs/superpowers/specs/2026-11-11-atlas-0.2.0-offline-module-design.md` and
`docs/superpowers/plans/2026-11-11-atlas-0.2.0-offline-module.md` (0.2.0: the offline module, the separate install),
`docs/superpowers/owner-checklist.md` (what only the owner can do, and why), `docs/superpowers/ROADMAP.md`.
