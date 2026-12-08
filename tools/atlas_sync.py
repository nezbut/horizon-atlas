#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Find new upstream launcher tags and replay Atlas's patches onto them; write a release's title and notes.

Upstream tags live in refs/upstream/tags/ (fetched with
`git fetch upstream '+refs/tags/launcher@*:refs/upstream/tags/launcher@*'`),
so they never mix with this repository's own launcher@X.Y.Z release tags. The stack may also sit on a commit of
upstream's main (refs/remotes/upstream/main) that no tag names: its base is then written main@<sha>.
"""

import json
import os
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

ATLAS_REPO = "nezbut/horizon-atlas"
UPSTREAM_REPO = "horizon-rust/horizon"
UPSTREAM_RELEASES_URL = f"https://github.com/{UPSTREAM_REPO}/releases"
UPSTREAM_ISSUES_URL = f"https://github.com/{UPSTREAM_REPO}/issues"
NOTES_SECTIONS = 10
NOTES_CUT_PREFIX = "Your launcher updates itself"
BASE_IN_TITLE_RE = re.compile(r"based on Horizon launcher (\d+\.\d+\.\d+)")
FENCE_RE = re.compile(r" {0,3}(`{3,}|~{3,})")
HEADING_RE = re.compile(r"^( {0,3})(#{1,5})(?=[ \t]|$)")
HEADING_TEXT_RE = re.compile(r" {0,3}#{1,6}(?:[ \t]+(.*?))?[ \t#]*$")
DETAILS_TAG_RE = re.compile(r"<(/?details)\b", re.IGNORECASE)
CODE_SPAN_RE = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)")
MENTION_RE = re.compile(r"(?<![\w`/])@[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})")
ISSUE_RE = re.compile(r"(?<![\w&/\[])#(\d+)(?!\w)")
UPSTREAM_REFS = "refs/upstream/tags"
UPSTREAM_MAIN = "refs/remotes/upstream/main"
TAG_RE = re.compile(r"launcher@(\d+)\.(\d+)\.(\d+)")
# An upstream base that is a commit of upstream's main, not a launcher tag.
MAIN_BASE_RE = re.compile(r"main@([0-9a-f]{7,40})")
WORKFLOWS_DIR = ".github/workflows"
# actionlint's runner labels for the workflows in the tree, which in Atlas are only Atlas's own.
ACTIONLINT_CONFIG = ".github/actionlint.yaml"
OWN_PREFIX = "atlas-"
LANG_DIR = "launcher/lang"
LANG_ENTRY_RE = re.compile(
    r'[ \t]*(?P<key>"(?:[^"\\]|\\.)*")[ \t]*:[ \t]*(?P<value>"(?:[^"\\]|\\.)*")(?P<comma>[ \t]*,)?(?P<trail>[ \t\r]*)'
)
MAX_RESOLVE_ROUNDS = 50
REPORT_CHARS = 50_000
REPORT_FILES = 6
REPORT_COMMITS = 8
REPORT_BLOCKS = 3
REPORT_BLOCK_LINES = 80
REPORT_PATCH_LINES = 120
REPORT_CONTEXT = 3
TRUNCATED = (
    f"(truncated) The report was cut at {REPORT_CHARS:,} characters; "
    "reproduce the rest in a scratch clone with the atlas-issues skill."
)
GUIDANCE = """\
### How to fix

- Keep upstream's new code and re-apply only Atlas's seam (a constant, a condition, a key); a wide patch conflicts again at the next tag.
- Verify with `cargo fmt --check` and `cargo test --release --lib --bins` in `launcher/`.
- The step-by-step handling of this issue is in `.claude/skills/atlas-issues`.
"""


def parse_launcher_tag(name: str) -> tuple[int, int, int] | None:
    match = TAG_RE.fullmatch(name)
    if match is None:
        return None
    major, minor, patch = match.groups()
    return int(major), int(minor), int(patch)


def latest_launcher_tag(names: list[str]) -> str | None:
    versions = [(parsed, name) for name in names if (parsed := parse_launcher_tag(name))]
    if not versions:
        return None
    return max(versions)[1]


def next_atlas_version(tags: list[str]) -> str:
    newest = latest_launcher_tag(tags)
    if newest is None:
        return "0.1.0"
    major, minor, patch = parse_launcher_tag(newest)
    return f"{major}.{minor}.{patch + 1}"


def parse_main_base(name: str) -> str | None:
    """The commit of an upstream base written `main@<sha>` (7 to 40 hex digits), or None."""
    match = MAIN_BASE_RE.fullmatch(name)
    return match[1] if match else None


def release_title(atlas_version: str, upstream_tag: str) -> str:
    sha = parse_main_base(upstream_tag)
    if sha is not None:
        return f"Horizon Atlas {atlas_version} · based on Horizon main {sha[:7]}"
    upstream_version = upstream_tag.removeprefix("launcher@")
    return f"Horizon Atlas {atlas_version} · based on Horizon launcher {upstream_version}"


def _quote_refs(text: str) -> str:
    # Quoted mentions notify nobody; a bare #123 in Atlas's release would link to Atlas's own issue 123.
    # A <details> or </details> tag of upstream's would open or close the block each release's notes sit in.
    text = DETAILS_TAG_RE.sub(r"&lt;\1", text)
    text = MENTION_RE.sub(lambda match: f"`{match[0]}`", text)
    return ISSUE_RE.sub(lambda match: f"[#{match[1]}]({UPSTREAM_ISSUES_URL}/{match[1]})", text)


def _quote_refs_outside_code(line: str) -> str:
    pieces, at = [], 0
    for span in CODE_SPAN_RE.finditer(line):
        pieces += [_quote_refs(line[at : span.start()]), span[0]]
        at = span.end()
    pieces.append(_quote_refs(line[at:]))
    return "".join(pieces)


def _closes_fence(fence: str, line: str) -> bool:
    closing = FENCE_RE.match(line)
    return (
        closing is not None
        and closing[1][0] == fence[0]
        and len(closing[1]) >= len(fence)
        and not line[closing.end() :].strip()
    )


def clean_upstream_notes(body: str) -> str:
    """Upstream's release notes without their install footer, headings one level down, refs safe to repost."""
    lines = body.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out = []
    fence = None
    for line in lines:
        if line.startswith(NOTES_CUT_PREFIX) or line.strip() == "---":
            break
        if fence is not None:
            out.append(line)
            if _closes_fence(fence, line):
                fence = None
            continue
        opening = FENCE_RE.match(line)
        if opening:
            fence = opening[1]
            out.append(line)
            continue
        out.append(_quote_refs_outside_code(HEADING_RE.sub(r"\1#\2", line, count=1)))
    if fence is not None:
        out.append(fence)
    while out and not out[-1].strip():
        out.pop()
    while out and not out[0].strip():
        out.pop(0)
    return "\n".join(out)


def load_releases(path: Path) -> list[dict]:
    """A GitHub release list saved as JSON; a missing, empty or malformed file is no releases."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    return [release for release in data if isinstance(release, dict)]


def launcher_license(repo: Path) -> str | None:
    try:
        with (repo / "launcher" / "Cargo.toml").open("rb") as manifest:
            package = tomllib.load(manifest).get("package")
    except (OSError, ValueError):
        return None
    license_id = package.get("license") if isinstance(package, dict) else None
    return license_id if isinstance(license_id, str) and license_id.strip() else None


def _text(release: dict, key: str) -> str:
    value = release.get(key)
    return value if isinstance(value, str) else ""


def _published_launcher_releases(releases: list[dict]) -> dict[tuple[int, int, int], dict]:
    found = {}
    for release in releases:
        version = parse_launcher_tag(_text(release, "tag_name"))
        if version is not None and release.get("draft") is not True:
            found.setdefault(version, release)
    return found


def _dotted(version: tuple[int, int, int]) -> str:
    return ".".join(map(str, version))


def _previous_atlas(
    version: tuple[int, int, int], atlas_releases: list[dict]
) -> tuple[tuple[int, int, int], tuple[int, int, int] | None] | None:
    """(version, upstream base) of the newest published Atlas release below `version`.

    The base is None when that release's title does not name one.
    """
    published = _published_launcher_releases(atlas_releases)
    older = {found: release for found, release in published.items() if found < version}
    if not older:
        return None
    newest = max(older)
    match = BASE_IN_TITLE_RE.search(_text(older[newest], "name"))
    return newest, parse_launcher_tag(f"launcher@{match[1]}") if match else None


def _change_count(notes: str) -> int:
    """Top-level list items of cleaned notes, outside code fences and the Contributors section."""
    count, fence, contributors = 0, None, False
    for line in notes.split("\n"):
        if fence is not None:
            if _closes_fence(fence, line):
                fence = None
            continue
        opening = FENCE_RE.match(line)
        heading = HEADING_TEXT_RE.fullmatch(line)
        if opening:
            fence = opening[1]
        elif heading:
            contributors = (heading[1] or "").strip().lower() == "contributors"
        elif not contributors and line.startswith(("- ", "* ")):
            count += 1
    return count


def _upstream_section(version: tuple[int, int, int], release: dict | None) -> str:
    """One upstream release's notes in a collapsed block; GitHub renders its Markdown only between blank lines."""
    dotted = _dotted(version)
    notes = "" if release is None else clean_upstream_notes(_text(release, "body"))
    count = _change_count(notes)
    summary = f"<b>Horizon launcher {dotted}</b>"
    if count:
        summary += f": {count} change{'s' if count > 1 else ''}"
    text = notes or ("No notes yet." if release is None else "No notes.")
    link = f"[Official release notes]({UPSTREAM_RELEASES_URL}/tag/launcher%40{dotted})"
    return f"<details>\n<summary>{summary}</summary>\n\n{link}\n\n{text}\n\n</details>"


def release_notes(
    atlas_version: str,
    upstream_tag: str,
    atlas_releases: list[dict],
    upstream_releases: list[dict],
    license_id: str | None,
    repository: str,
) -> str:
    """The release body: what Atlas is, what to download, upstream's notes since the previous Atlas release's
    base (newest first), and where this release's licence and source are.

    `upstream_tag` may also be a commit of upstream's main, `main@<sha>`: no launcher release, so no notes."""
    sha = parse_main_base(upstream_tag)
    upstream_version = upstream_tag.removeprefix("launcher@")
    version = parse_launcher_tag(f"launcher@{atlas_version}")
    upstream = parse_launcher_tag(f"launcher@{upstream_version}")
    if version is None or (upstream is None and sha is None):
        raise ValueError(f"not X.Y.Z: {atlas_version!r} or {upstream_tag!r}")

    published = _published_launcher_releases(upstream_releases)
    previous = _previous_atlas(version, atlas_releases)
    base = previous[1] if previous else None
    if sha is not None:
        covered = []
    elif base is None:
        covered = [upstream]
    elif base < upstream:
        covered = sorted({found for found in published if base < found <= upstream} | {upstream}, reverse=True)
    else:
        covered = []

    sections = [_upstream_section(found, published.get(found)) for found in covered[:NOTES_SECTIONS]]
    if sections:
        sections.insert(
            0, "Horizon's own notes for its official launcher, as published. What Atlas adds (above) still applies."
        )
    if len(covered) > NOTES_SECTIONS:
        more = len(covered) - NOTES_SECTIONS
        plural = "s" if more > 1 else ""
        sections.append(
            f"And {more} older Horizon launcher release{plural}: see [Horizon's releases]({UPSTREAM_RELEASES_URL})."
        )
    if sha is not None:
        sections.append(
            f"Horizon's `main` at commit `{sha[:7]}` is not a launcher release: Horizon has published no notes for it."
        )
    elif not covered:
        sections.append(f"Nothing: Atlas {_dotted(previous[0])} was already based on Horizon launcher {_dotted(base)}.")

    site = f"https://github.com/{repository}"
    license_file = f"[LICENSE]({site}/blob/launcher%40{atlas_version}/LICENSE)"
    licence = f"{license_id} ({license_file})" if license_id else f"see {license_file}"
    based = f"Horizon's launcher from its `main` at commit `{sha[:7]}`" if sha else f"Horizon launcher {upstream_version}"
    return "\n\n".join(
        [
            f"Horizon Atlas {atlas_version} is {based} with Atlas's changes: play "
            "without a Microsoft account (offline names with skins and capes), your own copy of Minecraft, and its "
            "own install beside the official launcher.",
            "**Windows:** download `horizon-launcher-setup.exe` below and run it "
            "(`horizon-launcher-setup-arm64.exe` on ARM). **Linux and macOS:** see "
            f"[Install]({site}#install). Already installed? Atlas shows the new version: press **Update** in its "
            "sidebar, or turn on **Update the launcher automatically** in Settings.",
            "## What changed in Horizon",
            *sections,
            f"---\nLicence: {licence}. Source code of this release: [launcher@{atlas_version}]"
            f"({site}/tree/launcher%40{atlas_version}). Unofficial: not affiliated with Horizon's authors, Mojang or "
            "Microsoft. You need your own copy of Minecraft: Java Edition.",
        ]
    )


def _git(repo: Path, *args: str, check: bool = True, text: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=check,
        capture_output=True,
        text=text,
        env={**os.environ, "LC_ALL": "C", "GIT_EDITOR": "true"},
    )


def _upstream_tag_names(repo: Path, merged_into_head: bool = False) -> list[str]:
    args = ["for-each-ref", "--format=%(refname)"]
    if merged_into_head:
        args.append("--merged=HEAD")
    args.append(f"{UPSTREAM_REFS}/launcher@*")
    refs = _git(repo, *args).stdout.split()
    return [ref.removeprefix(f"{UPSTREAM_REFS}/") for ref in refs]


def _commit(repo: Path, ref: str) -> str | None:
    found = _git(repo, "rev-parse", "--verify", "-q", f"{ref}^{{commit}}", check=False)
    return found.stdout.strip() if found.returncode == 0 else None


def base_commit(repo: Path) -> str | None:
    """The upstream commit Atlas's stack sits on: the newest commit of HEAD's history that one of upstream's tags or
    its main (when fetched) also holds."""
    candidates = [f"{UPSTREAM_REFS}/{name}^{{commit}}" for name in _upstream_tag_names(repo, merged_into_head=True)]
    if _commit(repo, UPSTREAM_MAIN) is not None:
        found = _git(repo, "merge-base", "HEAD", UPSTREAM_MAIN, check=False)
        if found.returncode == 0:
            candidates.append(found.stdout.strip())
    if not candidates:
        return None
    newest = _git(repo, "merge-base", "--independent", *candidates).stdout.split()
    return newest[0] if newest else None


def current_base(repo: Path) -> str | None:
    """The upstream base, named: the newest upstream tag at the commit the stack sits on, else `main@<sha7>`."""
    commit = base_commit(repo)
    if commit is None:
        return None
    listing = _git(
        repo, "for-each-ref", "--format=%(refname) %(objectname) %(*objectname)", f"{UPSTREAM_REFS}/launcher@*"
    ).stdout
    at = [
        ref.removeprefix(f"{UPSTREAM_REFS}/")
        for ref, *objects in (line.split() for line in listing.splitlines())
        if commit in objects
    ]
    return latest_launcher_tag(at) or f"main@{commit[:7]}"


def _newer_tag(repo: Path) -> str | None:
    """The newest upstream launcher tag, when it is newer than every upstream tag the stack already holds."""
    newest = latest_launcher_tag(_upstream_tag_names(repo))
    if newest is None:
        return None
    held = latest_launcher_tag(_upstream_tag_names(repo, merged_into_head=True))
    if held is not None and parse_launcher_tag(newest) <= parse_launcher_tag(held):
        return None
    return newest


def _holds_base(repo: Path, tag: str) -> bool:
    """Whether `tag` holds the upstream commit the stack sits on (true when there is none)."""
    base = base_commit(repo)
    if base is None:
        return True
    ancestor = _git(repo, "merge-base", "--is-ancestor", base, f"{UPSTREAM_REFS}/{tag}^{{commit}}", check=False)
    return ancestor.returncode == 0


def new_tag(repo: Path) -> str | None:
    """The newest upstream launcher tag, when it is newer than every upstream tag the stack already holds and holds
    the commit the stack sits on. A tag cut from a branch that left upstream's main before that commit (a hotfix of
    an older release) is passed over: rebasing onto it would move the stack backwards and replay upstream's commits
    as if they were Atlas's."""
    tag = _newer_tag(repo)
    return tag if tag is not None and _holds_base(repo, tag) else None


def _is_upstream_workflow(path: str) -> bool:
    return path.startswith(f"{WORKFLOWS_DIR}/") and not Path(path).name.startswith(OWN_PREFIX)


def _unmerged_paths(repo: Path) -> list[str]:
    listing = _git(repo, "diff", "--name-only", "--diff-filter=U", "-z", check=False).stdout
    return [path for path in listing.split("\0") if path]


def drop_upstream_workflows(repo: Path) -> list[str]:
    """Remove upstream's workflow files (Atlas's own are named atlas-*) in one commit."""
    listing = _git(repo, "ls-files", "-z", "--", WORKFLOWS_DIR).stdout
    paths = sorted(path for path in listing.split("\0") if _is_upstream_workflow(path))
    if not paths:
        return []
    names = [path.removeprefix(f"{WORKFLOWS_DIR}/") for path in paths]
    _git(repo, "rm", "-q", "--", *paths)
    _git(repo, "commit", "-q", "-m", f"atlas: drop upstream workflows ({', '.join(names)})")
    return names


def _fenced(text: str, language: str = "") -> str:
    # A fence longer than any backtick run inside, so a Markdown file in a conflict cannot close it.
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    fence = "`" * max(3, longest + 1)
    return f"{fence}{language}\n{text.rstrip(chr(10))}\n{fence}"


def _conflict_blocks(text: str) -> list[tuple[int, int, list[str]]]:
    """(first line number, last line number, lines) of each conflict block, with its context."""
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    blocks = []
    index = 0
    while index < len(lines):
        if not lines[index].startswith("<<<<<<<"):
            index += 1
            continue
        end = next((n for n in range(index + 1, len(lines)) if lines[n].startswith(">>>>>>>")), None)
        if end is None:
            break
        first = max(0, index - REPORT_CONTEXT)
        last = min(len(lines), end + 1 + REPORT_CONTEXT)
        blocks.append((first + 1, last, lines[first:last]))
        index = end + 1
    return blocks


def _capped(lines: list[str], limit: int) -> str:
    text = "\n".join(lines[:limit])
    if len(lines) > limit:
        text += f"\n... ({len(lines) - limit} more lines)"
    return text


def _file_report(repo: Path, path: str, old_ref: str, new_ref: str) -> list[str]:
    out = [f"### `{path}`", ""]
    log = _git(repo, "log", "--format=%h %s", f"{old_ref}..{new_ref}", "--", path, check=False)
    commits = log.stdout.splitlines()
    out.append(f"Upstream commits that changed it between the old base and `{_short_ref(new_ref)}`:")
    out.append("")
    if commits:
        shown = commits[:REPORT_COMMITS]
        if len(commits) > REPORT_COMMITS:
            shown.append(f"... ({len(commits) - REPORT_COMMITS} more commits)")
        out += [_fenced("\n".join(shown)), ""]
    else:
        out += ["(none: the path was not changed upstream under this name)", ""]

    try:
        text = (repo / path).read_text(errors="replace")
    except OSError:
        text = ""
    blocks = _conflict_blocks(text)
    if blocks:
        out.append(
            "The conflict as it stands in the working tree: `<<<<<<<` is upstream's new code, `|||||||` the original, "
            "`=======` to `>>>>>>>` the Atlas patch's version."
        )
        out.append("")
        for number, (first, last, lines) in enumerate(blocks[:REPORT_BLOCKS], start=1):
            out += [f"Block {number} of {len(blocks)} (lines {first}-{last}):", ""]
            out += [_fenced(_capped(lines, REPORT_BLOCK_LINES)), ""]
        if len(blocks) > REPORT_BLOCKS:
            out += [f"({len(blocks) - REPORT_BLOCKS} more blocks)", ""]
    else:
        out += ["No conflict markers in the file: it was deleted, renamed or is binary on one side.", ""]

    shown_patch = _git(repo, "show", "REBASE_HEAD", "--format=", "--", path, check=False).stdout
    out.append("What the Atlas patch changes in this file:")
    out.append("")
    if shown_patch.strip():
        out += [_fenced(_capped(shown_patch.splitlines(), REPORT_PATCH_LINES), "diff"), ""]
    else:
        out += ["(the patch does not change this file)", ""]
    return out


def _short_ref(ref: str) -> str:
    return ref.removeprefix(f"{UPSTREAM_REFS}/")


def _cut_report(body: str, tail: str, limit: int) -> str:
    if len(body) + len(tail) <= limit:
        return body + tail
    notice = f"\n\n{TRUNCATED}\n\n"
    room = limit - len(tail) - len(notice) - 200
    cut = body[:room]
    cut = cut[: cut.rfind("\n")] if "\n" in cut else cut
    opener = None
    for line in cut.splitlines():
        if opener is None:
            match = re.match(r"`{3,}", line)
            opener = match.group() if match else None
        elif line.strip() == opener:
            opener = None
    closing = f"\n{opener}" if opener else ""
    return cut + closing + notice + tail


def conflict_report(repo: Path, old_base: str, new_ref: str) -> str:
    """Markdown for an issue: where the rebase stopped, what upstream changed there and what the patch changes.

    Call it while the rebase is stopped on a conflict (the commit being replayed is REBASE_HEAD).
    """
    stopped = _git(repo, "rev-parse", "--verify", "-q", "REBASE_HEAD", check=False)
    if stopped.returncode != 0:
        raise ValueError("no rebase is stopped on a conflict in this repository")
    commit = stopped.stdout.strip()
    subject = _git(repo, "log", "-1", "--format=%s", commit).stdout.strip()
    short = _git(repo, "rev-parse", "--short", commit).stdout.strip()
    old_ref = f"{UPSTREAM_REFS}/{old_base}"
    if _git(repo, "rev-parse", "--verify", "-q", f"{old_ref}^{{commit}}", check=False).returncode != 0:
        old_ref = parse_main_base(old_base) or old_base
    paths = sorted(_unmerged_paths(repo), key=lambda path: (_is_upstream_workflow(path), path))

    body = [
        f"## Conflict in the patch `{subject}` (`{short}`)",
        "",
        f"- Atlas is based on `{old_base}`; the rebase onto `{_short_ref(new_ref)}` stopped on this patch.",
        f"- Conflicting files ({len(paths)}):",
    ]
    body += [f"  - `{path}`" for path in paths]
    body.append("")
    for path in paths[:REPORT_FILES]:
        body += _file_report(repo, path, old_ref, new_ref)
    if len(paths) > REPORT_FILES:
        body += [f"({len(paths) - REPORT_FILES} more conflicting files are not shown.)", ""]
    return _cut_report("\n".join(body), "\n" + GUIDANCE, REPORT_CHARS)


@dataclass
class _LangFile:
    lines: list[str]
    entries: list[tuple[str, str, int]]  # key, value, line index
    brace: int  # the line index of `{`


def _lang_file(text: str) -> _LangFile | None:
    """A JSON object of strings written one `"key": "value"` entry per line, or None."""
    lines = text.split("\n")
    entries = []
    braces = []
    for index, line in enumerate(lines):
        bare = line.strip(" \t\r")
        if bare in ("", "{", "}"):
            if bare == "{":
                braces.append(index)
            continue
        match = LANG_ENTRY_RE.fullmatch(line)
        if match is None:
            return None
        try:
            entries.append((json.loads(match["key"]), json.loads(match["value"]), index))
        except ValueError:
            return None
    try:
        pairs = json.loads(text, object_pairs_hook=list)
    except ValueError:
        return None
    keys = [key for key, _, _ in entries]
    if len(braces) != 1 or len(set(keys)) != len(keys):
        return None
    if pairs != [(key, value) for key, value, _ in entries]:
        return None
    return _LangFile(lines, entries, braces[0])


def _with_comma(line: str, wanted: bool) -> str:
    match = LANG_ENTRY_RE.fullmatch(line)
    if (match["comma"] is not None) == wanted:
        return line
    return line[: match.end("value")] + ("," if wanted else "") + match["trail"]


def merge_added_keys(base_text: str, upstream_text: str, patch_text: str) -> str | None:
    """Upstream's translation file plus the keys the patch adds, or None when the patch does anything else.

    The three texts are one launcher/lang/*.json file at the merge base, in upstream's new version and in
    the patch. Each added line is copied from the patch, after the key that precedes it there (or the
    nearest earlier one upstream still has, or `{`); upstream's lines stay as they are, except a comma.
    """
    base, upstream, patch = (_lang_file(text) for text in (base_text, upstream_text, patch_text))
    if base is None or upstream is None or patch is None:
        return None
    base_values = {key: value for key, value, _ in base.entries}
    patch_values = {key: value for key, value, _ in patch.entries}
    kept = [key for key, _, _ in patch.entries if key in base_values]
    if kept != list(base_values) or any(patch_values[key] != value for key, value in base_values.items()):
        return None
    upstream_lines = {key: index for key, _, index in upstream.entries}
    added = [key for key, _, _ in patch.entries if key not in base_values]
    if not added or any(key in upstream_lines for key in added):
        return None

    inserts: dict[int, list[str]] = {}
    anchor = upstream.brace
    for key, _, index in patch.entries:
        if key in base_values:
            anchor = upstream_lines.get(key, anchor)
        else:
            inserts.setdefault(anchor, []).append(patch.lines[index])
    entry_lines = set(upstream_lines.values())
    merged = []  # (line, is an entry)
    for index, line in enumerate(upstream.lines):
        merged.append((line, index in entry_lines))
        merged += [(patch_line, True) for patch_line in inserts.get(index, [])]
    last_entry = max(at for at, (_, entry) in enumerate(merged) if entry)
    text = "\n".join(
        _with_comma(line, at != last_entry) if entry else line for at, (line, entry) in enumerate(merged)
    )

    try:
        pairs = json.loads(text, object_pairs_hook=list)
    except ValueError:
        return None
    expected = {key: value for key, value, _ in upstream.entries}
    expected.update((key, patch_values[key]) for key in added)
    if len(pairs) != len(expected) or dict(pairs) != expected:
        return None
    return text


@dataclass
class RebaseResult:
    ok: bool
    failed_patch: str | None
    base: str
    # On success: each conflict resolved on the way, as (the commit's subject, the path, how).
    resolved: list[tuple[str, str, str]] = field(default_factory=list)


def _rebase(repo: Path, *args: str) -> subprocess.CompletedProcess:
    # diff3: a conflict block also shows the original code, between upstream's and the patch's.
    return _git(repo, "-c", "merge.conflictStyle=diff3", "rebase", *args, check=False)


def _is_lang_file(path: str) -> bool:
    pure = PurePosixPath(path)
    return str(pure.parent) == LANG_DIR and pure.suffix == ".json"


def _stage_bytes(repo: Path, path: str, stage: int) -> bytes | None:
    shown = _git(repo, "show", f":{stage}:{path}", check=False, text=False)
    return shown.stdout if shown.returncode == 0 else None


def _stage_text(repo: Path, path: str, stage: int) -> str | None:
    data = _stage_bytes(repo, path, stage)
    if data is None:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def _resolve_workflow(repo: Path, path: str) -> str | None:
    # Both changed it: the Atlas commit's version wins (a later commit renames it to atlas-*, and drop-workflows
    # removes upstream-named files anyway). Either side deleted it: the deletion wins.
    atlas = _stage_bytes(repo, path, 3)
    if atlas is None or _stage_bytes(repo, path, 2) is None:
        if _git(repo, "rm", "-q", "--", path, check=False).returncode != 0:
            return None
        return "an upstream workflow: deleted"
    (repo / path).write_bytes(atlas)
    if _git(repo, "add", "--", path, check=False).returncode != 0:
        return None
    return "an upstream workflow: the Atlas commit's version kept"


def _resolve_actionlint(repo: Path, path: str) -> str | None:
    # Upstream's labels name runners for its own workflows, which Atlas drops: the Atlas commit's version wins, also
    # when upstream deleted the file. Only an Atlas commit that deletes it deletes it.
    atlas = _stage_bytes(repo, path, 3)
    if atlas is None:
        if _git(repo, "rm", "-q", "--", path, check=False).returncode != 0:
            return None
        return "actionlint's runner labels: deleted, as the Atlas commit does"
    (repo / path).write_bytes(atlas)
    if _git(repo, "add", "--", path, check=False).returncode != 0:
        return None
    return "actionlint's runner labels: the Atlas commit's version kept"


def _resolve_lang(repo: Path, path: str) -> str | None:
    # Index stages of a stopped rebase: 1 the merge base, 2 upstream's code (HEAD), 3 the patch being replayed.
    texts = [_stage_text(repo, path, stage) for stage in (1, 2, 3)]
    if None in texts:
        return None
    merged = merge_added_keys(*texts)
    if merged is None:
        return None
    (repo / path).write_bytes(merged.encode("utf-8"))
    if _git(repo, "add", "--", path, check=False).returncode != 0:
        return None
    return "upstream's translations plus the keys the patch adds"


def _resolve_stop(repo: Path) -> tuple[list[tuple[str, str]], list[str]]:
    """Resolve, in a stopped rebase, the conflicts that need no human: ((path, how) resolved, paths left unmerged)."""
    resolved, left = [], []
    for path in _unmerged_paths(repo):
        if _is_upstream_workflow(path):
            how = _resolve_workflow(repo, path)
        elif path == ACTIONLINT_CONFIG:
            how = _resolve_actionlint(repo, path)
        elif _is_lang_file(path):
            how = _resolve_lang(repo, path)
        else:
            how = None
        if how is None:
            left.append(path)
        else:
            resolved.append((path, how))
    return resolved, left


def _stopped_subject(repo: Path) -> str | None:
    """The subject of the commit a rebase stopped on, or None when none is stopped."""
    stopped = _git(repo, "rev-parse", "--verify", "-q", "REBASE_HEAD", check=False)
    if stopped.returncode != 0:
        return None
    return _git(repo, "log", "-1", "--format=%s", stopped.stdout.strip()).stdout.strip()


def rebase_onto(repo: Path, new_ref: str, report: Path | None = None) -> RebaseResult:
    """Replay Atlas's commits after its upstream base onto `new_ref` (a tag's ref, or a branch like upstream/main).

    The commits replayed are those after the exact upstream commit the stack sits on, `git merge-base HEAD
    new_ref` (for a stack on a tag, that tag). Conflicts that need no human are resolved on the way; on any other
    the rebase is aborted and the patch it stopped on named. On success `base` is `new_ref`, otherwise the
    unchanged old base (`current_base`).
    """
    base = current_base(repo)
    if base is None:
        raise ValueError(f"HEAD has no upstream launcher tag in {UPSTREAM_REFS}/ or upstream main as an ancestor")
    old = _git(repo, "merge-base", "HEAD", new_ref, check=False)
    if old.returncode != 0:
        sys.stderr.write(old.stderr or f"HEAD and {new_ref} have no commit in common\n")
        return RebaseResult(ok=False, failed_patch=None, base=base)
    done = _rebase(repo, "--onto", new_ref, old.stdout.strip())
    rounds = 0
    resolved = []
    while done.returncode != 0 and rounds < MAX_RESOLVE_ROUNDS:
        subject = _stopped_subject(repo) or "(unknown commit)"
        settled, left = _resolve_stop(repo)
        if not settled or left:
            break
        resolved += [(subject, path, how) for path, how in settled]
        done = _rebase(repo, "--continue")
        rounds += 1
    if done.returncode == 0:
        return RebaseResult(ok=True, failed_patch=None, base=new_ref, resolved=resolved)
    failed_patch = _stopped_subject(repo)
    if failed_patch is not None:
        if report is not None:
            try:
                report.write_text(conflict_report(repo, base, new_ref))
            except Exception as error:  # the abort and the patch's name matter more than the report
                sys.stderr.write(f"could not write the conflict report: {error}\n")
    _git(repo, "rebase", "--abort", check=False)
    if failed_patch is None:
        sys.stderr.write(done.stderr)
    return RebaseResult(ok=False, failed_patch=failed_patch, base=base)


def rebase_patches(repo: Path, new_tag: str, report: Path | None = None) -> RebaseResult:
    if parse_launcher_tag(new_tag) is None:
        raise ValueError(f"not an upstream launcher tag: {new_tag!r}")
    result = rebase_onto(repo, f"{UPSTREAM_REFS}/{new_tag}", report)
    if result.ok:
        result.base = new_tag
    return result


def _tag_objects(repo: Path, prefix: str) -> dict[str, str]:
    listing = _git(
        repo, "for-each-ref", "--format=%(refname) %(objectname)", f"{prefix}/launcher@*"
    ).stdout
    return {
        ref.removeprefix(f"{prefix}/"): obj
        for ref, obj in (line.split() for line in listing.splitlines())
    }


def _own_release_tags(repo: Path) -> list[str]:
    # A fetch can auto-follow upstream's tags into refs/tags/; those are the same
    # objects as in refs/upstream/tags/, while Atlas's own releases never are.
    upstream = _tag_objects(repo, UPSTREAM_REFS)
    return [
        name for name, obj in _tag_objects(repo, "refs/tags").items() if upstream.get(name) != obj
    ]


def main(argv: list[str], repo: Path | None = None) -> int:
    usage = (
        "usage: atlas_sync.py [--repo PATH] new-tag | base | next-version | rebase TAG [--report FILE] | "
        "rebase-onto REF [--report FILE] | resolve | conflict-report OLD_BASE_TAG NEW_REF | drop-workflows | "
        "title ATLAS UPSTREAM | release-notes ATLAS UPSTREAM ATLAS_RELEASES_JSON UPSTREAM_RELEASES_JSON"
    )
    argv = list(argv)
    if "--repo" in argv:
        at = argv.index("--repo")
        if at + 1 >= len(argv):
            print(usage, file=sys.stderr)
            return 2
        repo = Path(argv[at + 1])
        del argv[at : at + 2]
    repo = repo or Path(__file__).resolve().parent.parent
    command, args = (argv[0], argv[1:]) if argv else ("", [])
    if command == "new-tag" and not args:
        tag = new_tag(repo)
        if tag is not None:
            print(tag)
        elif (passed := _newer_tag(repo)) is not None:
            print(
                f"{passed} is passed over: it does not hold the upstream commit Atlas sits on ({current_base(repo)})",
                file=sys.stderr,
            )
        return 0
    if command == "base" and not args:
        base = current_base(repo)
        if base is None:
            print("no upstream launcher tag is an ancestor of HEAD", file=sys.stderr)
            return 1
        print(base)
        return 0
    if command == "next-version" and not args:
        print(next_atlas_version(_own_release_tags(repo)))
        return 0
    if command in ("rebase", "rebase-onto") and (len(args) == 1 or (len(args) == 3 and args[1] == "--report")):
        report = Path(args[2]) if len(args) == 3 else None
        rebase = rebase_patches if command == "rebase" else rebase_onto
        result = rebase(repo, args[0], report)
        if result.ok:
            # stderr, so stdout stays the new base alone; atlas-sync.yml puts these lines in the run's summary.
            for subject, path, how in result.resolved:
                print(f'resolved: {path} in "{subject}" ({how})', file=sys.stderr)
            print(result.base)
            return 0
        if result.failed_patch is not None:
            print(f"FAILED_PATCH={result.failed_patch}")
        return 1
    if command == "resolve" and not args:
        if _git(repo, "rev-parse", "--verify", "-q", "REBASE_HEAD", check=False).returncode != 0:
            print("no rebase is stopped on a conflict in this repository", file=sys.stderr)
            return 2
        resolved, left = _resolve_stop(repo)
        for path, _ in resolved:
            print(f"resolved: {path}")
        for path in left:
            print(f"unmerged: {path}")
        return 1 if left else 0
    if command == "conflict-report" and len(args) == 2:
        try:
            print(conflict_report(repo, args[0], args[1]))
        except ValueError as error:
            print(error, file=sys.stderr)
            return 1
        return 0
    if command == "drop-workflows" and not args:
        for name in drop_upstream_workflows(repo):
            print(name)
        return 0
    if command == "title" and len(args) == 2:
        print(release_title(args[0], args[1]))
        return 0
    if (
        command == "release-notes"
        and len(args) == 4
        and parse_launcher_tag(f"launcher@{args[0]}")
        and (parse_launcher_tag(f"launcher@{args[1].removeprefix('launcher@')}") or parse_main_base(args[1]))
    ):
        # Missing or unreadable release lists only shorten the notes: they never fail a release.
        print(
            release_notes(
                args[0],
                args[1],
                load_releases(Path(args[2])),
                load_releases(Path(args[3])),
                launcher_license(repo),
                os.environ.get("GITHUB_REPOSITORY") or ATLAS_REPO,
            )
        )
        return 0
    print(usage, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
