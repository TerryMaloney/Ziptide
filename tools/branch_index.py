#!/usr/bin/env python3
"""branch_index - write docs/archive/BRANCH_INDEX.md, a searchable index of every branch on origin.

Ziptide keeps every old branch (Terry's rule, 2026-12-11: archive, never delete). Work from many
agents and months lives on them, so when Terry mentions something that is not on `main`, it is
probably on one of these branches. This index lists each branch newest first, with its last
commit, how many of its commits are not on `main`, and its pull request, plus the git commands
for searching all of them at once.

Read-only on git, except `--fetch`, which runs `git fetch --prune origin`. Uses `gh` for the
pull-request column when it is installed and signed in; otherwise that column is left blank.

Usage:  python tools/branch_index.py [--fetch] [--out docs/archive/BRANCH_INDEX.md]
Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TRUNK = "origin/main"

FAMILIES = {
    "main": "The trunk. Headset builds come from here; work lands through PRs with CI green.",
    "claude/": "Claude Code sessions (local and cloud). claude/quest-recovery-20260929 became main on 2026-12-11.",
    "gpt/": "GPT / Codex sessions: features, fixes, gates and isolated build candidates.",
    "gemini/": "Gemini / Antigravity review lane (see GEMINI.md).",
    "fable/": "Fable-era planning packets (post-recovery integration, slice and hero-ship packets).",
    "planning/": "Design and planning documents that were proposed through PRs.",
    "recovery/": "July 2026 recovery work (audits and fixes before the Unity 6 line).",
    "archive/": "Things preserved on purpose, e.g. archive/local-stash/* = stashes from Terry's PC.",
    "wip/": "Snapshots of uncommitted local work, saved before switching branches.",
    "terry-local-wip": "The old shared build branch (retired 2026-12-11; last commit 2026-08-02).",
    "gpt56-staging/": "GPT staging branches from July 2026 (Field Camera, F3.6 wiring, F3.7 signage).",
    "docs/": "Documentation-only branches (handoffs, art plan, Quest checkpoint staging).",
    "cursor/": "Cursor agent work from February 2026 (early AGENTS.md and a C# compile check).",
    "(other)": "Unprefixed branches, e.g. gpt-fullsend-* GPT full-send work.",
}


def git(*args: str) -> str:
    result = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


def family_of(name: str) -> str:
    for prefix in FAMILIES:
        if prefix.endswith("/") and name.startswith(prefix):
            return prefix
        if name == prefix:
            return prefix
    return name.split("/")[0] + "/" if "/" in name else "(other)"


def pull_requests() -> dict[str, str]:
    if not shutil.which("gh"):
        return {}
    result = subprocess.run(
        ["gh", "pr", "list", "--state", "all", "--limit", "1000", "--json", "number,headRefName,state"],
        cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode != 0:
        return {}
    prs: dict[str, list[str]] = {}
    for pr in json.loads(result.stdout or "[]"):
        prs.setdefault(pr["headRefName"], []).append(f"#{pr['number']} {pr['state'].lower()}")
    return {head: ", ".join(entries) for head, entries in prs.items()}


def cell(text: str, limit: int = 110) -> str:
    text = " ".join(text.split()).replace("|", "\\|")
    return text if len(text) <= limit else text[: limit - 1] + "…"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fetch", action="store_true", help="git fetch --prune origin first")
    parser.add_argument("--out", default="docs/archive/BRANCH_INDEX.md")
    args = parser.parse_args()

    if args.fetch:
        git("fetch", "--prune", "--quiet", "origin")

    rows = []
    fmt = "%(refname:short)%09%(committerdate:short)%09%(authorname)%09%(subject)"
    for line in git("for-each-ref", "--sort=-committerdate", f"--format={fmt}", "refs/remotes/origin").splitlines():
        ref, date, author, subject = (line.split("\t") + ["", "", ""])[:4]
        if ref in ("origin", "origin/HEAD"):
            continue
        name = ref[len("origin/"):]
        ahead = int(git("rev-list", "--count", f"{TRUNK}..{ref}").strip() or 0)
        rows.append((name, date, author, ahead, subject))

    prs = pull_requests()
    counts: dict[str, int] = {}
    for name, *_ in rows:
        counts[family_of(name)] = counts.get(family_of(name), 0) + 1

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out = [
        "# Branch index (archive)",
        "",
        f"Generated {today} by `python tools/branch_index.py --fetch` - rerun it to refresh.",
        f"**{len(rows)} branches on origin. None are deleted:** old work is archived by keeping its branch.",
        "The trunk is `main`. A branch with 0 commits \"not on main\" is fully contained in `main`.",
        "",
        "## Finding something Terry mentions",
        "If Terry refers to a feature, doc, plan or fix you cannot find on `main`, it is probably on one",
        "of these branches. Search all of them at once (Git Bash; run `git fetch origin` first):",
        "",
        "```bash",
        "git log --remotes=origin --oneline -i --grep='<word>'          # commit messages",
        "git grep -i -l '<text>' $(git for-each-ref --format='%(refname)' refs/remotes/origin) -- docs   # file contents",
        "git log --remotes=origin --oneline -S'<code>'                    # when code appeared or vanished",
        "git show origin/<branch>:<path>                                  # read a file without switching",
        "```",
        "",
        "Never check out an old branch in another agent's folder (see CLAUDE.md); read it with",
        "`git show`, or use `git worktree add` in a folder of your own.",
        "",
        "## Branch families",
        "",
        "| Prefix | Branches | What it is |",
        "|---|---:|---|",
    ]
    for prefix, count in sorted(counts.items(), key=lambda item: -item[1]):
        out.append(f"| `{prefix}` | {count} | {cell(FAMILIES.get(prefix, ''), 200)} |")
    out += [
        "",
        "## All branches, newest first",
        "",
        "| Branch | Last commit | Author | Not on main | PR | Last commit message |",
        "|---|---|---|---:|---|---|",
    ]
    for name, date, author, ahead, subject in rows:
        out.append(f"| `{name}` | {date} | {cell(author, 30)} | {ahead if ahead else 'merged'} | "
                   f"{prs.get(name, '')} | {cell(subject)} |")
    out.append("")

    target = REPO / args.out
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(out), encoding="utf-8", newline="\n")
    print(f"BRANCH INDEX: {target.relative_to(REPO).as_posix()} ({len(rows)} branches)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
