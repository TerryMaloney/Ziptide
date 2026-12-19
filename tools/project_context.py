"""Local-only discovery. No imports from sibling worktrees, writes, fetches or Unity startup."""
import argparse
import re
import subprocess
import sys
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
MAP = "docs/SYSTEM_MAP.md"
DOCS = ("AGENTS.md", "CLAUDE.md", "GEMINI.md", "docs/BOARD_INDEX.md",
        "docs/OPERATOR_START_HERE.md", "docs/HANDOFF.md", "docs/CURRENT_EXECUTION_CHECKLIST.md",
        "docs/WIRING_MAP.md", "docs/HOW_TO_CHANGE_ANYTHING.md", "docs/00_LOCKED_CONTRACTS.md",
        "docs/production/WORLD_FORGE_PHASE_1.md", "docs/production/WORLD_FORGE_PHASE_2.md",
        "docs/production/FORGE_DROP_STUDIO.md")
AREAS = ("Ziptide/Assets/Ziptide", "Ziptide/Assets/ZiptideNet")
DECL = re.compile(r"\b(?:class|struct|enum|interface|record)\s+([A-Za-z_]\w*)")
FACTORY = re.compile(r"(?:Author|Forge|Studio|Compiler|Registry|Factory|Builder|Manager|Definition|Service|Pool|Generator)\.cs$")


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], encoding="utf-8", errors="replace")


def sources(root):
    files = git(root, "ls-files", "-co", "--exclude-standard", "-z", "--", *AREAS)
    return sorted({f for f in files.split("\0") if f.endswith((".cs", ".asmdef", ".json"))
                   and (root / f).is_file()})


def routes(text):
    for line in text.splitlines():
        if line.startswith("| "):
            columns = [c.strip() for c in line.strip("|").split("|")]
            if columns[0] != "Need" and len(columns) == 3:
                yield columns[0], columns[1].split(), columns[2]


def check(root, files):
    errors = []
    names = defaultdict(list)
    for f in files:
        if f.endswith(".cs"):
            names[Path(f).stem].append(f)
    rows = list(routes((root / MAP).read_text(encoding="utf-8")))
    if not rows:
        errors.append("missing system routes")
    for area, stems, note in rows:
        if not stems or not note:
            errors.append("incomplete route: " + area)
        for stem in stems:
            if len(names[stem]) != 1:
                errors.append(f"{area}: {stem} resolves to {len(names[stem])} files")
    for doc in DOCS:
        path = root / doc
        if not path.is_file():
            errors.append("missing " + doc)
        elif doc in DOCS[:5] and MAP not in path.read_text(encoding="utf-8"):
            errors.append("missing routing link in " + doc)
    return errors


def changed(root, base, files):
    paths = set(git(root, "diff", "--name-only", "--no-renames", "-z", base, "--").split("\0"))
    untracked = set(git(root, "ls-files", "-o", "--exclude-standard", "-z").split("\0"))
    paths.update(untracked)
    added = set(git(root, "diff", "--name-only", "--no-renames", "--diff-filter=A", "-z", base, "--").split("\0"))
    added.update(untracked)
    return paths, sorted(f for f in added if f in files and
                         (FACTORY.search(f) or f.endswith((".asmdef", ".json"))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("term", nargs="?", help="literal term: filename, type, route or test")
    parser.add_argument("--all", action="store_true", help="also inspect local sibling checkouts")
    parser.add_argument("--check", action="store_true", help="validate routes in the guide checkout")
    parser.add_argument("--base", default="HEAD", help="local commit for cumulative drift checks")
    parser.add_argument("--category", action="append", help="scope lessons by Game Forge baseline category")
    args = parser.parse_args()
    files = sources(ROOT)
    rows = list(routes((ROOT / MAP).read_text(encoding="utf-8")))
    import json
    lessons=json.loads((ROOT/"docs/production/game_forge/lessons.json").read_text(encoding="utf-8-sig"))
    seen=set()
    for row in lessons:
        if (not all(row.get(k) for k in ("id","tags","status","question","lesson","evidence"))
            or row["id"] in seen or row["status"] not in ("verified","reported","hypothesis","retired")):
            raise ValueError("Invalid or duplicate lesson: "+str(row.get("id")))
        seen.add(row["id"])
    if args.check:
        errors = check(ROOT, files)
        paths, additions = changed(ROOT, args.base, files)
        if additions and MAP not in paths:
            errors.append("Review and update " + MAP + " for: " + ", ".join(additions))
        for error in errors:
            print("CONTEXT:", error)
        print(f"Context: {len(rows)} routes, {len(files)} local sources, {len(errors)} issues")
        return int(bool(errors))

    term = (args.term or "").casefold()
    if args.category:
        from forge_lessons import core
        contract=core.load_contract()
        valid=json.loads((ROOT/"docs/production/game_forge/baseline.json").read_text(encoding="utf8"))["checks"]
        if set(args.category)-set(valid):
            parser.error("Choose from "+", ".join(valid))
        scoped=core.applicable([core.normalise_lesson(r,contract) for r in lessons],{"categories":args.category})
        lessons=[r.raw for r in scoped]
    if term or args.category:
        matches=[row for row in lessons if row["status"]!="retired" and
                 term in " ".join(row["tags"]+[row["question"],row["lesson"],row["evidence"]]).casefold()]
        for row in matches[-5:]:
            print("LESSON",row["id"],row["status"],row["question"],row["lesson"],"See",row["evidence"])
    related = set()
    for area, stems, note in rows:
        if term and term in " ".join([area, *stems, note]).casefold():
            print(area + ": " + " ".join(stems) + " | " + note)
            related.update(stems)
    roots = [ROOT]
    if args.all:
        for line in git(ROOT, "worktree", "list", "--porcelain").splitlines():
            if line.startswith("worktree "):
                other = Path(line[9:]).resolve()
                if other != ROOT and (other / "Ziptide/Assets").is_dir():
                    roots.append(other)
    for root in roots:
        inventory = files if root == ROOT else sources(root)
        print("\n", root, git(root, "status", "--short", "--branch").splitlines()[0],
              git(root, "rev-parse", "--short", "HEAD").strip(), len(inventory), "sources")
        available = {Path(f).stem for f in inventory}
        missing = sorted({s for _, stems, _ in rows for s in stems} - available)
        if missing:
            print("Not in this checkout:", ", ".join(missing))
        if not term:
            print(git(root, "log", "-3", "--oneline").strip())
            continue
        for path in inventory:
            stem = Path(path).stem
            if term in path.casefold() or stem in related:
                print(" ", path)
            elif path.endswith(".cs"):
                data = (root / path).read_text(encoding="utf-8", errors="replace")
                hits = [s for s in DECL.findall(data) if term in s.casefold()]
                if hits:
                    print(" ", path, ":", ", ".join(hits))
    print("Discovery only. Trace callers with rg, inspect tests and read docs/SYSTEM_MAP.md before editing.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
