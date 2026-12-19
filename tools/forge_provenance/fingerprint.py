"""Content fingerprint of a working tree, clean or dirty, pushed or not.

The fingerprint answers "which source did this build or result come from" without needing a
commit on GitHub. It is a SHA-256 over sorted lines "path<TAB>blob-id" for every file in scope:
tracked files that are unchanged use the blob id git already has; modified and untracked files
are hashed with `git hash-object`, which applies the same clean filters (line endings) git would
on commit. So the same bytes give the same fingerprint on GPT's PC and in CI, and committing the
tree later does not change it.

Untracked files count, because create-only assets (Resources/Vehicles/*.asset,
Content/City/Generated/*.asset) live untracked on the PC and change gameplay. Ignored files do
not, unless named with include_ignored.
"""
from __future__ import annotations

import hashlib
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Iterable

SCHEMA = "ziptide.content_fingerprint.v1"
UNITY_SCOPE = ("Ziptide/Assets", "Ziptide/Packages", "Ziptide/ProjectSettings")
# Ignored folders that are build inputs anyway. Empty by default: name them per run.
DEFAULT_INCLUDE_IGNORED: tuple[str, ...] = ()


class Git:
    def __init__(self, repo: Path):
        self.repo = Path(repo)

    def run(self, *args: str, input_text: str | None = None) -> str:
        res = subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, text=True, encoding="utf-8",
                             input=input_text, check=False)
        if res.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)} failed: {res.stderr.strip()}")
        return res.stdout

    def head(self) -> str:
        try:
            return self.run("rev-parse", "HEAD").strip()
        except RuntimeError:
            return ""

    def branch(self) -> str:
        try:
            return self.run("rev-parse", "--abbrev-ref", "HEAD").strip()
        except RuntimeError:
            return ""


def _ls_tracked(git: Git, scope: Iterable[str]) -> dict[str, str]:
    out = git.run("ls-files", "-s", "-z", "--", *scope)
    blobs: dict[str, str] = {}
    for entry in out.split("\0"):
        if not entry:
            continue
        meta, path = entry.split("\t", 1)
        blobs[path] = meta.split()[1]
    return blobs


def _changed(git: Git, scope: Iterable[str]) -> tuple[list[str], list[str]]:
    """(modified or deleted tracked paths, untracked non-ignored paths)."""
    # A staged edit can be reverted on disk. Always hash the file Unity actually reads.
    mod = {p for p in git.run("diff", "--name-only", "-z", "--", *scope).split("\0") if p}
    mod.update(p for p in git.run("diff", "--cached", "--name-only", "-z", "--", *scope).split("\0") if p)
    untracked = [p for p in git.run("ls-files", "--others", "--exclude-standard", "-z", "--", *scope).split("\0") if p]
    return sorted(mod), untracked


def _ignored(git: Git, paths: Iterable[str]) -> list[str]:
    paths = list(paths)
    if not paths:
        return []
    return [p for p in git.run("ls-files", "--others", "--ignored", "--exclude-standard", "-z", "--", *paths).split("\0") if p]


def _hash_files(git: Git, paths: list[str]) -> dict[str, str]:
    present = [p for p in paths if (git.repo / p).is_file()]
    if not present:
        return {}
    ids = git.run("hash-object", "--stdin-paths", input_text="\n".join(present) + "\n").split()
    if len(ids) != len(present):
        raise ValueError("Git returned an incomplete set of file hashes")
    return dict(zip(present, ids))


def fingerprint(repo: Path, scope: Iterable[str] = UNITY_SCOPE,
                include_ignored: Iterable[str] = DEFAULT_INCLUDE_IGNORED) -> dict:
    git = Git(repo)
    scope = list(scope)
    blobs = _ls_tracked(git, scope)
    modified, untracked = _changed(git, scope)
    extra = _ignored(git, include_ignored)
    rehash = _hash_files(git, sorted(set(modified) | set(untracked) | set(extra)))
    dirty_files: dict[str, str] = {}
    for p in modified:
        if p in rehash:
            dirty_files[p] = rehash[p]
            blobs[p] = rehash[p]
        else:
            blobs.pop(p, None)
            dirty_files[p] = "deleted"
    for p in list(untracked) + list(extra):
        if p in rehash:
            blobs[p] = rehash[p]
    lines = "".join(f"{p}\t{blobs[p]}\n" for p in sorted(blobs))
    digest = hashlib.sha256(lines.encode("utf-8")).hexdigest()
    return {
        "schema": SCHEMA,
        "content_fingerprint": digest,
        "scope": scope,
        "file_count": len(blobs),
        "base_commit": git.head(),
        "branch": git.branch(),
        "worktree_dirty": bool(dirty_files or untracked),
        "modified_files": dict(sorted(dirty_files.items())),
        "untracked_files": {p: rehash[p] for p in sorted(untracked) if p in rehash},
        "included_ignored": {p: rehash[p] for p in sorted(extra) if p in rehash},
        "computed_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }


def manifest_lines(repo: Path, scope: Iterable[str] = UNITY_SCOPE) -> list[str]:
    """Same inputs as fingerprint(), for diffing two machines' trees by file."""
    git = Git(repo)
    scope = list(scope)
    blobs = _ls_tracked(git, scope)
    modified, untracked = _changed(git, scope)
    rehash = _hash_files(git, sorted(set(modified) | set(untracked)))
    for p in modified:
        if p in rehash:
            blobs[p] = rehash[p]
        else:
            blobs.pop(p, None)
    blobs.update({p: rehash[p] for p in untracked if p in rehash})
    return [f"{p}\t{blobs[p]}" for p in sorted(blobs)]
