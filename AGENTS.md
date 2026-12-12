# Ziptide: start here on every task

Scope: all agents. Preserve the user's directions, existing ownership and safety constraints. Read the architecture, locked contracts and workflow rules in CLAUDE.md; Gemini reviewers also follow GEMINI.md. Do not loop through the startup links.

## Before proposing or editing

1. Run git status -sb, git worktree list and python tools/project_context.py --all. Identify the active branch, dirty files, editor owner and exact build evidence. ProjectSettings/ProjectVersion.txt in the Unity folder wins over stale notes. Never switch, clean or commit a sibling checkout. A sibling's feature is not installed in yours.
2. Read docs/SYSTEM_MAP.md, the latest entry of docs/HANDOFF.md and the current block in docs/CURRENT_EXECUTION_CHECKLIST.md. Check docs/BOARD_INDEX.md for deeper references. Dated status and branch commands are snapshots, not instructions to roll back. Use docs/OPERATOR_START_HERE.md for the process, docs/00_LOCKED_CONTRACTS.md for invariants, docs/WIRING_MAP.md for both ends of a feature and docs/HOW_TO_CHANGE_ANYTHING.md for workflows.
3. Run python tools/project_context.py --all terrain (replace terrain with the task concept, synonyms or type). It scans actual local files, including untracked nonignored code, without network access. Check siblings before declaring an implementation absent. Inspect actual definitions, callers, build/profile gates, tests and saves with rg. Check relevant design and sprint docs for intent. Search is a heuristic, not evidence of runtime reachability.
4. State what already exists, what is missing and what to extend. Prefer data, existing authors, adapters and tests over parallel systems. For a new abstraction document why the nearest existing one cannot do the job. Trace author -> asset ID -> resolver -> runtime -> save or network -> player feedback -> evidence. Never infer device success from a passing compile.

## Before closing a change

- When a mechanism, entry point, consumer, status, schema or verification method changes, update the relevant row in docs/SYSTEM_MAP.md with exact source stems and limitations. Update its owning guide and wiring notes where appropriate. Record what changed, tested revision or evidence path, what is not connected and next owner in docs/HANDOFF.md. Update the execution checklist only for real project-wide changes. No new parallel status board.
- Run python tools/project_context.py --check before commit and tools/dev_preflight.ps1. For multiple commits use --check --base <local-start-commit> to include committed changes. Check the actual diff. The gate checks links, file stems and common new mechanism names, not prose truth or every changed behavior. Manually review coverage even when green.
- Keep unmerged experiments separate from trunk claims. Record local, CI, APK, device and visual evidence separately. If worktrees differ, refresh the local handoff and tell the next operator how to inspect the exact revision. Avoid copying generated assets or settings between worktrees.
