# Issue and red-run catalogue

Titles below are exactly what the workflows write (`.github/workflows/atlas-sync.yml`). Match the title first.

## Issues opened by the automation

### `Sync to launcher@X.Y.Z failed: <patch subject>`  (e.g. `... failed: patch: choose-jar`)
- **Cause:** a rebase conflict. Upstream changed the same lines that the named patch touches. The run published
  nothing and `main` is unchanged; Atlas stays on its previous base until this is fixed. (`atlas_sync.py` already
  resolved what needs no human: upstream workflow files, `.github/actionlint.yaml` (Atlas's runner labels kept),
  and `launcher/lang/*.json` where the patch only adds keys. What the issue lists is a real conflict.)
- **Do:** reproduce with `references/rebase-playbook.md` (scratch clone, rebase onto the tag in the title). The named
  patch is the first to conflict; later ones may too. Resolve each by keeping upstream's new code and re-applying
  only Atlas's seam. Typical hot spots: `launcher/src/backend.rs` (and its tests in `backend/`;
  `releases_and_updates`, `stage_update`, `launcher_pinned`, `offered_stage`), `update_handoff.rs` (`install`),
  `cli.rs` (and `cli/settings_output.rs`), `docs/launcher-commands.md`, `main.rs` (the `Page` enum, the `Launcher`
  struct, the menus), the window's `impl Launcher` files (`launcher_play.rs`: `prepare`, `choose_folder`,
  `begin_sign_in`; `launcher_setup.rs`: `Launcher::new`, `update_launcher`; `launcher_messages.rs`: what a check
  result starts; `launcher_render.rs`: the page match, Escape, the dialogs; `startup.rs`: `main`'s CLI hooks;
  `blocks_play.rs`, `blocks_settings.rs`, `blocks_chrome.rs`, `glass_settings.rs`, `glass_home.rs`,
  `glass_home_lists.rs`), `frame.rs` (the glass rail, its update card and links, the top bar), `sources.rs`,
  `account.rs` (Atlas's accounts path, keychain service, the first line of `session_for_game`), `switch_page.rs`,
  `owner_page.rs`, `servers_page.rs` (`Field`), `titlebar.rs`, `installer.rs`, `setup_page.rs`, `desktop.rs`,
  `launcher/lang/*.json` (only when the patch does more than add keys: keep upstream's lines and re-apply only
  Atlas's change), `THIRD_PARTY_NOTICES.md`, `README.md` (keep both sides). When upstream moves code out of a file,
  the conflict's upstream side is empty: take upstream's file (`git checkout --ours <file>` after checking that
  only the conflict differs from `HEAD`), then re-apply each of the patch's seams, by Edit, where the code lives
  now. Atlas's own files (`launcher/src/offline/`, `atlas_ui.rs`, `atlas_profile.rs`, `atlas_updates.rs`,
  `atlas_release_source.rs`, `atlas_install.rs`, `installer_atlas.rs`, `launcher/atlas-release-keys.txt`) never
  conflict, but upstream may change an API they call (`dist::small_set_from`, `backend::Pinned`, `Staged`,
  `stage_folder`): that shows up as a compile error after the rebase. If upstream adds another path that offers or
  installs one of its own `launcher@` builds as an update, it must go through Atlas's source instead. A new upstream
  test can pin upstream's behaviour where Atlas changed it on purpose: give it Atlas's value in the patch that changed
  it.
- **Known resolutions:** `launcher@0.2.54` conflicted in the old `offline-play` patch (gone since Atlas 0.2.0),
  `branding` (lang files) and the notices file. `launcher@0.2.56` conflicted in `choose-jar` only in
  `launcher/lang/cs.json`; that kind is now merged automatically. `launcher@0.2.59` (upstream removed its
  offline names, commit `1e789800af`) was the reason for Atlas 0.2.0: `offline-play` was replaced by the
  `offline`, `no-sign-in` and `own-install` patches, and `choose-jar` needed upstream's renamed
  `horizon_prepare` -> `prepare` / `horizon_platform::prepare` path. `launcher@0.2.70` (upstream's mod API, PR
  16941: `main.rs` lost ~5300 lines to `launcher_*.rs`, `blocks_*.rs`, `startup.rs` and others) conflicted in
  every patch but `own-keys`; each seam moved to the file its code went to (the list in `project-map.md`), Atlas's
  own files compiled unchanged, two new upstream tests in `backend/release_loading_tests.rs` got Atlas's launcher
  repository, upstream's new owner gates on Home (Join, "Sign in to start") read `atlas_owner()`, and
  `atlas-release.yml` took the tests' scratch home but not `verify --repository "$GITHUB_REPOSITORY"`. Atlas 0.4.0
  (upstream's `main` at `9d34ec81cf`, signed lists; GitHub hid horizon-rust/horizon) replaced `own-releases` with
  Atlas's own release source (upstream deleted `github.rs`, `signed.rs` and `LAUNCHER_REPO`) and `own-keys` with
  `launcher/atlas-release-keys.txt`; `choose-jar` conflicted in `cli.rs` and `docs/launcher-commands.md`,
  `own-install` in `lib.rs` (beside `atlas_release_source`) and its `releases_page` lost `LAUNCHER_REPO`, and the
  Atlas section of `AGENTS.md` sits above upstream's new heading `# Horizon`.

### `Sync to launcher@X.Y.Z failed: the rebase did not start or finish`
- **Cause:** the rebase failed without naming a conflicting patch (a missing ref, a dirty tree, a git error).
  The body ends with the tail of git's stderr.
- **Do:** read that tail, then reproduce with the same commands in a scratch clone. If a normal rebase works
  there, the failure was in the runner (fetch of the tags, a transient network error): tell the user to re-run
  `atlas-sync`.

### `Sync to launcher@X.Y.Z failed: cargo fmt or the tests`
- **Cause:** the patches applied cleanly but `cargo fmt --check` or `cargo test --release --lib --bins` failed
  in `launcher/` on the rebased tree. Usual reasons: upstream changed an API that an Atlas patch uses (compile
  error), a language test (since 0.2.70 upstream's tables are sparse: a translation must keep its `{holes}` and
  not be empty, missing and stale keys are only counted), upstream changed a test that pins behaviour Atlas
  changes on purpose (Atlas's `launcher/tests/owner_gate.rs`: `play` and the MCP server play offline without an
  owner), `docs/launcher-commands.md`
  out of step with the CLI (`HORIZON_WRITE_DOCS=1 cargo test --manifest-path launcher/Cargo.toml
  the_launcher_reference` rewrites it), or formatting drift.
- **Do:** rebase in the scratch clone, run the failing command, read the failure, fix it in the patch that owns
  the code. Prefer amending the owning patch commit (so the next sync conflicts, if ever, on a meaningfully
  named patch); if that is not possible in this environment, add one `atlas: ...` fix commit and say so.

### `Atlas's patches do not apply to or build on upstream's main`  (label `sync-main`)
- **Cause:** the daily early-warning job rebased the patches onto upstream's current `main` (with the same
  automatic resolution as the sync: `atlas_sync.py rebase-onto upstream/main`) and either the rebase conflicted
  or `cargo check --release` failed. Nothing is broken today: it will bite at the next
  upstream launcher tag.
- **Do:** reproduce (rebase onto `refs/remotes/upstream/main`), tell the user what will conflict and why, and
  whether a cheap fix exists now. Usually the right move is to wait for the next tag and resolve then; do not
  push anything for this issue alone. The user closes it when a later sync succeeds.

### `Upstream changed the launcher's build in launcher@X.Y.Z: compare atlas-release.yml`
- **Cause:** a notice, not a failure: between the old base and the new tag upstream changed
  `.github/workflows/launcher.yml`, `packaging/` or `tools/ci/sign_release.sh`. `atlas-release.yml` is a copy
  of `launcher.yml`, so those changes do not reach it. The sync itself carried on.
- **Do:** `git diff <old base> refs/upstream/tags/launcher@NEW -- .github/workflows/launcher.yml` (the notice names
  the old base: a tag, or `main@<sha>`, whose commit is `<sha>`).
  Port what matters into `.github/workflows/atlas-release.yml` and keep Atlas's differences: the `meta` job and
  inputs (`version`, `upstream_tag` which also takes `main@<sha>`, `dry_run`), no `tools/release_train.py`,
  `macos-15` instead of upstream's self-hosted Mac mini, `--latest=true`, the macOS arm64 test skip,
  `verify --key` with Atlas's key from `launcher/atlas-release-keys.txt` (the key the launcher checks its updates
  with; a dry run passes its throwaway key) instead of upstream's `--repository "$GITHUB_REPOSITORY"`, the `release`
  environment on `sign` and `publish` (`publish` gated on `dry_run == 'false'`, upstream's on `main` too: here
  `meta` already makes every run off `main` a dry run), `atlas-release.json` made and uploaded by `publish`, the
  `setup-uv` and `Notes` steps of `release` (the title and body from `uv run tools/atlas_sync.py title` and
  `release-notes`, fed by this repository's release list and Horizon's, read with `curl -fsSL` from
  `UPSTREAM_RELEASES_URL` or GitHub's API, with fallbacks), `tools/ci/sign_release.sh` left as upstream's (its
  signing format is what every Atlas release since 0.1.0 checks), and
  the macOS rename: `package.sh` runs with `MACOS_NOTARY_PROFILE=''`, then Atlas's own step renames the app to
  `Horizon Atlas.app`, sets the bundle id and names, signs again (and notarizes when a profile is set) and
  rebuilds the zip and `.dmg`. `packaging/` and `sign_release.sh` are upstream files and already updated by the
  rebase, but that step re-implements the end of `package.sh` (signing, zip, `.dmg`): when the notice names
  `packaging/macos/`, compare `package.sh` between the two tags and carry its changes into the step, keeping the
  asset names. Lint with `uvx --from actionlint-py actionlint .github/workflows/atlas-release.yml`.

## Red runs that open no issue (the user pastes a screenshot or the log)

- **atlas-release, `build macos` fails in the test `an_app_bundle_updates_in_place`:** known. On GitHub's macOS 15
  arm64 runner the test's stand-in binary (a copy of `/usr/bin/true`, universal x86_64 + arm64e, re-signed ad
  hoc) is killed (`Killed: 9`, exit 137); a binary built on the runner runs, and the whole sign / zip / unzip /
  verify round trip passes. Upstream runs its macOS jobs on its own Mac mini, never on GitHub's runner. Atlas
  skips that one test on the native arm64 job only (`matrix.name == 'macos'` in `atlas-release.yml`); the Intel
  job runs it under Rosetta. If a *different* test fails on macOS, diagnose before skipping.
- **atlas-release, `build windows-arm64` fails:** allowed. The release goes out without the ARM64 files and the
  run warns.
- **atlas-release, `sign` fails:** the secret `RELEASE_SIGNING_KEY` is missing from the environment `release`, the
  environment is not restricted correctly, or the run is not on `main` (then it is a dry run with a throwaway
  key and should not fail). The `release` job fails if the signature does not verify with Atlas's key in
  `launcher/atlas-release-keys.txt` (or that file holds no key: then launchers would refuse the release too; never
  "fix" it by adding upstream's keys or Atlas's key to `release-keys.txt`); `publish` then does not run.
- **atlas-release, `publish` fails:** it only runs `gh release create`. A tag `launcher@<version>` that already
  exists (a release made by hand, or a re-run after a partial publish) is the usual cause: check the releases page.
- **atlas-release failed after `publish` pushed `main`:** the next scheduled run finds no newer tag and does not
  retry. The user re-runs `atlas-release` with the version and tag shown in the sync run's summary.
- **`publish` fails on the push (`stale info` / lease):** `main` on GitHub changed while the run was in
  progress. Nothing was lost; the user re-runs `atlas-sync`.
- **Authentication error in `publish` or in a checkout that uses `SYNC_TOKEN`:** the token expired or lost a
  permission. The user creates a new fine-grained token and replaces the repository secret.
- **atlas-ci red on a push:** read which job and step. Usually fmt or a test; reproduce in a scratch clone
  (`task check`). The `windows` job runs the launcher's tests on Windows (the installer's Windows-only tests are
  there), a release build, then `tools/atlas_installer_e2e.ps1`, which prints the scenario and the check that
  failed. Its checks guard the hard limits (the official launcher's exe, shortcuts and registry keys, and the
  shared data folder, stay untouched): fix the installer, never loosen a check to get green.
- **atlas-release, the macOS rename step fails:** Atlas's step after `package.sh` (rename to
  `Horizon Atlas.app`, `PlistBuddy`, re-sign, rebuild zip and `.dmg`) checks its own result. Usual cause: upstream
  changed `packaging/macos/package.sh` or `Info.plist` (the app's name, the asset names, signing); compare them
  between the old base and the new tag and adapt the step, keeping the asset names the self-updater expects.
- **A sync run is green but nothing was released:** expected when there was no newer upstream tag, or on a dry run.
  The summary says which ("New upstream launcher tag: none" / "Dry run: would push ...").
