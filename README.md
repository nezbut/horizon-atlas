<h1 align="center">Horizon Atlas</h1>

<p align="center">
  <b>Play <a href="https://github.com/horizon-rust/horizon">Horizon</a> without a Microsoft account.</b><br>
  A launcher for Horizon, Minecraft: Java Edition 26.4.1 rewritten in Rust: offline player names with your own skins
  and capes, the game prepared from your own copy of Minecraft, and every Horizon launcher release within hours.
</p>

<p align="center">
  <a href="https://github.com/nezbut/horizon-atlas/releases/latest/download/horizon-launcher-setup.exe"><img alt="Download Horizon Atlas for Windows (horizon-launcher-setup.exe)" src="https://img.shields.io/badge/Download%20Horizon%20Atlas-for%20Windows-7c5cff?style=for-the-badge&labelColor=2b2540"></a>
</p>

<p align="center">
  Other systems:
  <a href="#linux-and-macos">Linux</a> ·
  <a href="#linux-and-macos">macOS</a> ·
  <a href="https://github.com/nezbut/horizon-atlas/releases/latest/download/horizon-launcher-setup-arm64.exe">Windows on ARM</a> ·
  <a href="https://github.com/nezbut/horizon-atlas/releases/latest">all files</a>
</p>

<p align="center">
  <a href="#windows">How to install</a> · <a href="#first-run">First run</a> · <a href="#faq">FAQ</a> · <a href="README.ru.md"><b>Русский</b></a>
</p>

<p align="center">
  <a href="https://github.com/nezbut/horizon-atlas/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/nezbut/horizon-atlas?label=latest"></a>
  <a href="https://github.com/nezbut/horizon-atlas/releases"><img alt="Downloads" src="https://img.shields.io/github/downloads/nezbut/horizon-atlas/total"></a>
  <img alt="Minecraft: Java Edition 26.4.1" src="https://img.shields.io/badge/Minecraft-Java%2026.4.1-3c8527">
  <img alt="Windows, Linux, macOS" src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-555">
  <a href="#license"><img alt="Licence: LGPL-3.0-or-later" src="https://img.shields.io/badge/licence-LGPL--3.0--or--later-blue"></a>
</p>

<p align="center">
  <img src="docs/media/atlas/launcher.png" alt="Horizon Atlas: the Home page with Play, the account menu with an offline player name, and a saved server" width="100%">
</p>

> **Unofficial.** Made by a player. Not affiliated with, endorsed by or supported by Horizon's authors, Mojang or
> Microsoft: ask for help in this repository's [issues](https://github.com/nezbut/horizon-atlas/issues), not on
> Horizon's channels. You need your own copy of Minecraft: Java Edition.

## Features

- **Offline profiles, no Microsoft account.** In the **Profile** tab, add your player names, give each its own skin and cape, and pick who plays. From a terminal: `horizon-atlas offline list`, `add`, `select`, `rename`, `remove`, `skin`, `cape` if you installed with `install.sh` on Linux or macOS (it links `horizon-atlas` into `~/.local/bin`); otherwise run the launcher's own program with `offline …`.
- **Beside the official launcher.** Atlas installs as its own program, so the official Horizon launcher can stay installed next to it.
- **Your own Minecraft, found or chosen.** Atlas finds Minecraft 26.4.1 in the launchers on your computer, or you pick its `26.4.1.jar` with **Choose jar…**.
- **All of Horizon.** The game is Horizon's, unmodified: your worlds, mods, resource and shader packs, the fast native renderer ([Horizon's README below](#horizon)).
- **Always current.** Each Horizon launcher release becomes an Atlas release, usually within hours. The launcher shows
  when a new version is out and updates when you press **Update**; turn on **Update the launcher automatically** in
  Settings and it updates itself.
- **Signed updates.** Every update is checked against Atlas's signing key before it is installed.

## Install

### Windows

1. Download **[horizon-launcher-setup.exe](https://github.com/nezbut/horizon-atlas/releases/latest/download/horizon-launcher-setup.exe)**
   (the purple button at the top is the same file). A PC with an ARM processor (Snapdragon and the like: Settings →
   System → About → System type says "ARM-based processor") takes
   **[horizon-launcher-setup-arm64.exe](https://github.com/nezbut/horizon-atlas/releases/latest/download/horizon-launcher-setup-arm64.exe)** instead.
2. Open the downloaded file. Windows may say **"Windows protected your PC"**: the installer has no paid code-signing
   certificate, that's all. Click **More info**, then **Run anyway**.
3. Click **Install**. It installs **Horizon Atlas Launcher** for your Windows account only, in
   `%LOCALAPPDATA%\Programs\Horizon Atlas Launcher`, without administrator rights, with a Start menu entry (and a
   desktop one if **Desktop shortcut** is ticked).
4. Click **Launch Horizon Atlas** and go on with [First run](#first-run).

No need to download it again later: Atlas shows when a new version is out, and **Update** in its sidebar installs
it (or turn on **Update the launcher automatically** in Settings).

### Linux and macOS

On Linux (x86-64) and macOS (Apple Silicon), from a terminal:

```sh
curl -fsSL https://raw.githubusercontent.com/nezbut/horizon-atlas/main/install.sh | sh
```

It installs for your user only and puts `horizon-atlas` in `~/.local/bin`. Or download the file yourself: the
[AppImage](https://github.com/nezbut/horizon-atlas/releases/latest/download/horizon-launcher-linux-x86_64.AppImage) on
Linux, the `.dmg` for [Apple Silicon](https://github.com/nezbut/horizon-atlas/releases/latest/download/horizon-launcher-macos-arm64.dmg)
or [Intel](https://github.com/nezbut/horizon-atlas/releases/latest/download/horizon-launcher-macos-x64.dmg) on macOS.

On macOS the app is **Horizon Atlas**. It is not notarized, so macOS may refuse to open it the first time: right-click
it and choose **Open**, or run `xattr -dr com.apple.quarantine "<path to the app>"` (`install.sh` already does this).

## First run

1. Have Minecraft: Java Edition 26.4.1 installed once, in any launcher (the official one, Prism, Modrinth App and others work).
2. Open Atlas and, in the **Profile** tab, add a player name (and a skin and a cape, if you like).
3. On **Home**, press **Prepare & play**. It finds your copy of 26.4.1, prepares the game from it and starts it. If it cannot, press **Choose jar…** (in the menu of the folder button) and pick `versions/26.4.1/26.4.1.jar` in the folder of the launcher that downloaded 26.4.1, so that its `libraries` and `assets` are found too.

## New in 0.2.0: Atlas's own offline play

Since its version 0.2.59, the official Horizon launcher plays only with a Microsoft account that owns Minecraft: its
offline names are gone (the game itself still plays offline). From 0.2.0 on, Atlas no longer switches the official
launcher's offline mode on; it keeps offline play in a layer of its own:

- **The Profile tab** (new): several offline player names, one of them plays. Each name has its own skin, with classic
  or slim arms, and its own cape, as PNG pictures. Add, rename and remove names there.
- **The account menu** (top right) shows who plays and switches between your names.
- **Atlas's own data:** names, skins, capes and Atlas's accounts live in Atlas's own folder, apart from the official
  launcher's. Names, skins and capes from Atlas 0.1.x are copied over on the first start ([details](#coming-from-atlas-01x)).
- **Its own install:** Atlas installs beside the official launcher instead of over it ([Install](#install)).

The game shows your skin and cape to you; other players see the default skin.

<p align="center">
  <img src="docs/media/atlas/profile.png" alt="Horizon Atlas: the Profile tab with two offline names, the selected name's skin and cape, and the buttons to choose a skin, a cape and the arm model" width="100%">
</p>

### Coming from Atlas 0.1.x

Atlas updates itself to 0.2.0 as usual, and your worlds and settings stay where they are. Your offline names, the one you play as, and their skins and capes are copied into Atlas's own folder when Atlas 0.2.0 first starts, from the data folder it shares with the official Horizon launcher. The official launcher no longer has offline names: if its version 0.2.59 or newer was used to **Play** before that, it may already have removed them from the shared files, and then they can't be brought back.

Atlas 0.1.x also took the official launcher's place; to move it to its own:

- **Windows:** run the new `horizon-launcher-setup.exe`. It installs Horizon Atlas Launcher in its own folder, and its option **Remove the old Horizon Atlas install (from the Horizon Launcher folder)** (ticked) removes the old copy from the official launcher's folder. Your worlds and settings stay. Remove the old copy this way, not with the old "Horizon Launcher" entry in Windows' installed apps. Until you move, Atlas reminds you when it starts (or choose **Don't show again**).
- **Linux:** nothing to do: the menu entry becomes **Horizon Atlas** by itself.
- **macOS:** an update keeps the old app's name (`Horizon`). To get **Horizon Atlas**, quit Atlas first, then install again: `install.sh` replaces the old app in `~/Applications/Horizon Atlas` by itself; with the new `.dmg` or zip, move the old **Horizon** app to the Trash afterwards (unless it is the official launcher, which has the same name). If you pinned the old app to the Dock, you may need to pin the new one again.

## FAQ

**Do I need to own Minecraft?** Yes. Atlas prepares the game from your own copy of Minecraft: Java Edition 26.4.1 and does not download the game for you. Like Horizon, it only fetches from Mojang what preparing needs beside it: the server jar, and a library your launcher lacks. The jar must be the 26.4.1 release, with the `libraries` and `assets` its launcher downloaded next to it; a jar on its own fails with a "Missing …/libraries/…" error.

**Can I play on servers?** In single player, in LAN worlds and on servers that run in offline mode, yes. Online-mode servers (most public ones) check a Microsoft account, and Atlas doesn't support Microsoft sign-in yet, so they turn you away. Horizon is Minecraft 26.4.1, so a server must let 26.4.1 players in (a 26.4.1 server, or an older one with an up-to-date ViaVersion). Other players there see your offline skin only if the server has a skin plugin.

**Can I sign in with Microsoft?** Not yet. Atlas keeps its own accounts, apart from the official launcher's, and shows a short note where a Microsoft sign-in would start.

**Will my worlds work?** Horizon opens vanilla saves as they are and upgrades worlds from 1.8 to 26.2.

**Is it safe?** The source is open, every release is built by GitHub Actions from this repository, and the launcher installs an update only if its signature checks out. The Windows warning only means the installer has no paid code-signing certificate.

**Mods and shader packs?** As in Horizon: install them from the launcher's Mods page.

**Can I keep the official Horizon launcher too?** Yes, side by side. Atlas is its own program (Horizon Atlas Launcher on Windows, Horizon Atlas in the Linux menu and on macOS), and both launchers share your worlds and settings. Their accounts stay apart.

## For developers: how Atlas stays in sync

Atlas is a short list of small commits (patches: `choose-jar`, `own-releases`, `own-keys`, `branding`, `offline`, `no-sign-in`, `own-install`) on top of Horizon's launcher: a `launcher@X.Y.Z` tag, or a commit of Horizon's `main` when a change Atlas needs has no tag yet.
Four times a day a workflow checks for a newer Horizon launcher tag, replays the patches onto it, tests, and publishes a release. If a patch no longer applies, nothing is published and an issue names the patch.
Atlas's versions are its own (`0.x`); each release title says which Horizon launcher it is based on.

The everyday commands are in `Taskfile.yml` ([go-task](https://taskfile.dev)). The sync tool runs through
[uv](https://docs.astral.sh/uv/) (`uv run tools/atlas_sync.py <command>`), which brings the Python 3.11+ it needs:

- `task check`: every check (formatting, clippy, the launcher's tests, the sync tool's tests, actionlint).
- `task status`: the Horizon launcher tag Atlas is on, a newer one if there is, and Atlas's next version.
- `task rehearse -- <ref>`: replay the patches onto an upstream ref in a scratch clone, leaving yours alone.
- `task clone:sync`: bring your clone's `main` up to date after a sync.
- `task run:scratch`: start the built launcher on scratch folders, away from your real data.

## License

Atlas follows Horizon's licence. Since Horizon launcher 0.2.69 (Atlas 0.2.9) that is the GNU Lesser General Public
License, version 3 or any later version: [LICENSE](LICENSE), with the GNU GPL it builds on in
[LICENSES/GPL-3.0.txt](LICENSES/GPL-3.0.txt). Atlas 0.2.8 and earlier, built on Horizon's MIT releases, stay under the
MIT licence ([LICENSES/MIT.txt](LICENSES/MIT.txt)).

Horizon is by Ludovic Marie and the Horizon contributors; Atlas is built on their work and changes only the launcher.
Its changes are the `patch:` and `atlas:` commits in this repository. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)
for other credits.

---

*Below is Horizon's own README, unchanged.*

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/media/readme/title-dark.png">
    <img src="docs/media/readme/title-light.png" alt="Horizon" width="320">
  </picture>
</p>

<p align="center">
  <b>Minecraft 26.4.1, rewritten from scratch in Rust.</b><br>
  Play on existing worlds and servers.
</p>

<p align="center">
  <a href="https://playhorizon.dev/download"><img src="docs/media/readme/download-button.png" alt="Download the Horizon launcher for Windows, macOS and Linux" width="400"></a><br>
  <sub>You need your own copy of Minecraft: Java Edition. Download Horizon only from playhorizon.dev or this repository's <a href="https://github.com/horizon-rust/horizon/releases">Releases</a>. Other sources are not Horizon. See <a href="docs/security.md#official-download-sources">official download sources</a>.</sub>
</p>

<p align="center">
  <a href="https://playhorizon.dev/docs/install"><b>Install guide</b></a> ·
  <a href="https://playhorizon.dev/docs/"><b>Docs</b></a> ·
  <a href="https://playhorizon.dev/mods"><b>Mods</b></a> ·
  <a href="docs/design/mod-api/roadmap.md"><b>Modding Roadmap</b></a> ·
  <a href="#official-smp"><b>SMP</b></a> ·
  <a href="https://discord.gg/playhorizon"><b>Discord</b></a>
</p>

<p align="center">
  <img src="docs/media/readme/hero-lookout.webp" alt="A player's view from a wooden lookout over a village: a friend in diamond armour sneaks at the edge while a creeper flashes white behind her, another friend rides a horse between the houses below, and forest, snowy peaks and the sea run to the horizon" width="100%">
</p>

<p align="center">
  <img src="docs/media/readme/signs.webp" alt="Three wooden signs: 3.5x faster start than modded Java, 38 percent more FPS than Java with Sodium, and a mod API to port your mods to Rust" width="100%">
</p>

<p align="center">
  <sub>*<a href="benchmarks/perf/windows-9800x3d-5080-2026-10-29.md">October 2026 benchmark</a> of Horizon v0.2.97 against Java Edition 26.3 with Sodium, Lithium, FerriteCore and ImmediatelyFast on a Ryzen 7 9800X3D with an RTX 5080. More computers on the <a href="https://playhorizon.dev/benchmarks">benchmarks page</a>.</sub>
</p>

<h2 align="center">Official SMP</h2>

<p align="center">
  Our community survival server at <code>play.playhorizon.dev</code> runs on Horizon's own Rust server.<br>
  Everyone is welcome with Horizon or a compatible 26.4.1 client.
</p>

<h2 align="center">What you get</h2>

- **Vanilla Minecraft:** survival, creative and hardcore in every dimension, with vanilla terrain, mobs, villagers and redstone. Your existing worlds open as they are.
- **Multiplayer:** join vanilla and Horizon servers, play over LAN, or share a local world with friends by invite code. You can [host a server](https://playhorizon.dev/docs/hosting) too.
- **Mods & shaders:** Horizon's own mod system (content, native Rust, and sandboxed WebAssembly `.hmod` packages) plus WGSL shader packs. Browse the [catalogue](https://playhorizon.dev/mods), read the [Modding Book](docs/modding/src/introduction.md), or check the [Modding Roadmap](docs/design/mod-api/roadmap.md).
- **Beyond vanilla:** terrain up to 1,024 chunks away, HDR, controller support, graphics presets and dynamic lights.
- **Dedicated server:** Rust server software built for high performance, low memory usage, and near-instant startup. See the [server benchmarks](docs/performance/server-benchmarks.md).

<h2 align="center">What you need</h2>

- **Your own copy of Minecraft: Java Edition.** Horizon ships no Minecraft files. Sign in with a Microsoft account that owns Java Edition. The launcher can reuse a 26.4.1 installation or download the files it needs from Mojang.
- **Windows, macOS or Linux:** Windows on x64 or ARM64, macOS 12 or later, Linux on x86-64.
- **FreeBSD:** FreeBSD 15.1 or later on x86-64; [the client must be built from source](docs/native-client.md#freebsd), and there is no official launcher binary yet.

<h2 align="center">Made by the Horizon Team</h2>

<table align="center">
  <tr>
    <td align="center" width="140"><a href="https://github.com/kacpherek"><img src="https://github.com/kacpherek.png?size=160" width="80" alt="Kacper"><br><b>Kacper</b></a></td>
    <td align="center" width="140"><a href="https://github.com/Online5277"><img src="https://github.com/Online5277.png?size=160" width="80" alt="Cosmic"><br><b>Cosmic</b></a></td>
    <td align="center" width="140"><a href="https://github.com/levzzz5154"><img src="https://github.com/levzzz5154.png?size=160" width="80" alt="levzzz"><br><b>levzzz</b></a></td>
    <td align="center" width="140"><a href="https://github.com/rdbtCVS"><img src="https://github.com/rdbtCVS.png?size=160" width="80" alt="rdbt"><br><b>rdbt</b></a></td>
    <td align="center" width="140"><a href="https://github.com/dezer-x"><img src="https://github.com/dezer-x.png?size=160" width="80" alt="Anthony S"><br><b>Anthony S</b></a></td>
    <td align="center" width="140"><a href="https://github.com/NikitaMGrimm"><img src="https://github.com/NikitaMGrimm.png?size=160" width="80" alt="Nikita"><br><b>Nikita</b></a></td>
    <td align="center" width="140"><a href="https://github.com/ludovic111"><img src="https://github.com/ludovic111.png?size=160" width="80" alt="Ludovic Marie"><br><b>Ludovic Marie</b></a><br><sub>Founder</sub></td>
  </tr>
</table>

<p align="center">
  <sub>and everyone who has contributed</sub><br><br>
  <a href="https://github.com/horizon-rust/horizon/graphs/contributors">Everyone who has contributed to Horizon</a>
</p>

<p align="center">
  <sub>Sponsored by</sub><br><br>
  <a href="https://blacksmith.sh"><img src="docs/media/readme/blacksmith.png" alt="CI powered by Blacksmith" width="280" align="middle"></a>
  &nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://coderabbit.link/horizon">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/media/readme/coderabbit-dark.png">
      <source media="(prefers-color-scheme: light)" srcset="docs/media/readme/coderabbit-light.png">
      <img src="docs/media/readme/coderabbit-light.png" alt="Code reviews by CodeRabbit" width="260" align="middle">
    </picture>
  </a>
</p>

<p align="center">
  <a href="docs/native-client.md#run-from-a-checkout"><b>Build guide</b></a> ·
  <a href="docs/README.md"><b>Developer docs</b></a> ·
  <a href="CONTRIBUTING.md"><b>Contributing</b></a> ·
  <a href="GOVERNANCE.md"><b>Governance</b></a> ·
  <a href="https://opencollective.com/horizonrust"><b>Sponsor</b></a>
</p>

<sub>Horizon is released under the [GNU LGPL, version 3 or later](LICENSE), for the project's original work. Code merged before the move from MIT stays available under the [MIT licence](LICENSES/MIT.txt). Dependencies keep their own licences, see the [notices](THIRD_PARTY_NOTICES.md). Founded by [Ludovic Marie](https://lu4ovic.com) and built by the Horizon Team and [its contributors](https://github.com/horizon-rust/horizon/graphs/contributors) (GitLab period: [credits](docs/gitlab-period-credits.md)). You can support it on [Open Collective](https://opencollective.com/horizonrust) (fiscally hosted by [Open Source Collective](https://opencollective.com/opensource)), where every income and expense is public.</sub>

<sub>NOT AN OFFICIAL MINECRAFT PRODUCT. NOT APPROVED BY OR ASSOCIATED WITH MOJANG OR MICROSOFT. Minecraft is a trademark of Mojang Synergies AB; its code and assets belong to Mojang and Microsoft under the [Minecraft EULA](https://www.minecraft.net/en-us/eula).</sub>
