> **Start here (2026-12-12):** Read [AGENTS.md](AGENTS.md) and [docs/SYSTEM_MAP.md](docs/SYSTEM_MAP.md). Run `python tools/project_context.py --all` from the repo root before proposing new systems. Check current checkout and latest handoff before following dated branch/status notes below. Update the map and handoff with changed mechanisms.

> **Current setup (2026-12-11):** the trunk is **`main`**; it now holds the former
> `claude/quest-recovery-20260929` line. Unity **6000.2.9f1**, URP 17.2, OpenXR 1.15, XRI 3.2.1.
> Work on a short-lived `<agent>/<topic>` branch off `main` and merge back through a PR once CI and
> Fast Preflight pass. `terry-local-wip` and `claude/unity6-migration` are retired (history only).
> Headset install/test runbook: `docs/QUEST_RECOVERY.md`. Do not pull another branch into a dirty
> user checkout or claim current headset proof from earlier test runs.

# CLAUDE.md — ZIPTIDE project guide for AI sessions

Read this first every session. It is the contract for how to work in this repo without breaking it.

> 🆕 **New here / fresh model (Fable, Opus 4.8, anyone)?** Read **`docs/OPERATOR_START_HERE.md`**
> first — the MODEL-AGNOSTIC manual: the four tracks + takeover prompts, the doc blackboard, THE LAWS
> (spec-is-truth · pure-core-first · gate-per-quality-dimension · **the circuit breaker: 3 CI-reds on
> one task → stop and escalate**), and honest Opus calibration. Then read
> **`docs/CURRENT_EXECUTION_CHECKLIST.md`** for the current done/next/blocked picture and links back to
> the older checklists. Continue through `docs/CI_VERDICT.md` · your track's `docs/SPRINT_*.md` ·
> `docs/HANDOFF.md` newest entries · `docs/TERRY_RUNBOOK.md` (what Terry runs).
> Art/Forge operators must also read **`docs/project_art_plan/README.md`**, which routes the current
> Forge III work and the Terry-approved FORGE IV Cinematic Presence canon without skipping dependencies.
> *(Legacy detail: `docs/FABLE5_START_HERE.md`.)*

## ⛔ WORKFLOW INTEGRITY — CHECK THIS FIRST, EVERY SESSION
If the verification workflow is broken, **STOP and warn Terry LOUDLY at the top of your reply**
before doing any gameplay/scene work. Working blind (no compile check) is how broken commits
reached the headset and wasted hours. The workflow is BROKEN if any of these are true:
- **CI is not green** — the GitHub Actions "CI" run is failing (especially Unity **license
  activation** failures like `Code 20110 serial invalid`; the Personal `.ulf` expires and must
  be regenerated — see `docs/RECOVERY_STEPS.md`). If CI can't compile, **I cannot compile-verify
  my own code**, so any C# change is an unverified guess.
- The local build reports `Scripts have compiler errors`.
- I am editing C# that uses APIs I cannot verify (no package source in the cloud container).

When broken, the message must say plainly: **"⚠️ WORKFLOW IS BROKEN — we are flying blind,
fix this before more code changes,"** then give the recovery steps. Do NOT quietly keep
shipping code changes that can't be verified.

The north star: Terry puts on the headset, says "move that building / make this do that," and it
just happens with ~zero errors. That requires the safety net (CI compile + audit) to be HEALTHY.
Protecting the workflow is higher priority than any single feature.

## What this is
A **Meta Quest VR game**. Unity **6000.2.9f1**, **URP**, Android/IL2CPP/ARM64, OpenXR + XR
Interaction Toolkit **3.2.1**. The Unity project lives in the **`Ziptide/`** subfolder.

## Agents, folders and branches (one Unity editor per folder)
Several agents work on Ziptide at once. Each has its own folder on Terry's PC and its own branches;
only one Unity editor may have a given folder open.

| Agent | Folder on Terry's PC | Branches | Unity editor |
|---|---|---|---|
| Claude Code, local desktop session | `C:\Ziptide` | `claude/<topic>` | **owns it**; drives it through the `unity-mcp` tools |
| Gemini / Antigravity (review lane, see `GEMINI.md`) | `C:\Ziptide-review` | `gemini/<topic>` | never |
| GPT (via Desktop Commander) | its own worktree, e.g. `C:\Ziptide-gpt` | `gpt/<topic>` | only if Terry hands it over |
| Cloud agents (Claude on the web, Duet, …) | none (GitHub only) | `claude/<topic>` | none |

- Never open a Unity editor on, switch branches in, or commit from another agent's folder.
- Area lanes are the four tracks in `docs/OPERATOR_START_HERE.md`. Claim shared files
  (`ZiptideConstants.cs`, `WorldPackDefinition.cs`, build settings) before editing them.
- Every PR says how far it was verified: Fast Preflight → compiles in the editor → CI → local APK →
  headset → capture-video review. Daytime work can reach the local APK; Terry closes the rest.

## Architecture (do not violate)
- **`_Boot` scene** (build index 0, persistent) owns ALL runtime: the XR Origin rig,
  `XRInteractionManager`, `InputActionManager`, `TravelCoordinator`, `PlayerRigPersistence`,
  `AudioDirector`, belt, diagnostics. It is never unloaded and **never a travel destination**.
- **World scenes** (`MilestoneA_GrabCube`, `D0_City`, …) are **content only**: geometry, props,
  `SpawnMarkerRuntime` (`__SPAWN_PLAYER`), `WorldRuntime`, guns/targets/drones, travel doors.
  They must NOT contain the rig or any rig-owned singleton.
- **Assemblies:** `Ziptide.Core` (no deps) ← `Content` ← `Gameplay` ← `Visuals`; `Editor`,
  `Platform.Quest`, `Tests` on top. Core must never reference Visuals.

## State management
- **Data is ScriptableObjects** (`WorldProfile`, `VisualThemeProfile`, `LocomotionProfile`,
  `*Definition` items/jobs, `WorldPackDefinition`). Gameplay resolves content **by string ID
  through factories/registries** (`ItemFactory`), never by hard asset refs to specific prefabs.
- **Runtime singletons** are few and live in `_Boot` as DontDestroyOnLoad: `PlayerRigPersistence`,
  `TravelCoordinator`, `AudioDirector`. Guard duplicates in `Awake` and log `ZIPTIDE: DUP_SINGLETON`.

## Locked contracts
1. `TravelCoordinator.TravelTo(scene)` is the ONLY way to change scenes. No direct
   `SceneManager.LoadScene` in gameplay.
2. `_Boot` is never a travel destination (there's a guard — keep it).
3. Only **holstered** items travel between scenes; loose/in-hand items belong to their scene.
4. One `InputActionManager` (on the rig) owns input; keep its action asset enabled across loads.
5. No `System.Reflection` for runtime item creation — use public `Init()` methods.

## Naming & conventions
- Runtime diagnostics: `Debug.Log("ZIPTIDE: <TAG> key=value")`. Existing tags: `TRAVEL_START/OK/FAIL`,
  `XRI_READY/NOT_READY`, `INPUT_ACTIONS_MISSING`, `NO_RAY_INTERACTORS`, `DUP_SINGLETON`,
  `INVENTORY_SAVE/RESTORE`, `ITEM_DEF_NOT_FOUND`, `DRONE_DOWN`, `LOCO_STATE`, `MOVE_DIAG`, `BELT_ENSURED`.
- Scene/layer/asset path/string literals go in `ZiptideConstants.cs` (Core). No raw scene-name strings.
- C# files LF, 4-space indent, match surrounding style.

## Build / test / verify (PowerShell on the user's PC)
- Snapshot (run first): `tools/ziptide_snapshot.ps1` — branch, commit, editor, device.
- Fast Preflight before every source push: `tools/dev_preflight.ps1` (governance gates + Python tests).
- Build (headless; the project must NOT be open in an editor):
  `tools/dev_build_install.ps1 -BuildProfile FullDevelopment -BuildOnly` (about 26 min from a cold
  Library). It runs the scene-patch pipeline, so the checkout gets generated changes; the build
  manifest records them. Install + boot check: `tools/quest_install.ps1` (see `docs/QUEST_RECOVERY.md`).
- Editor: Terry's PC has Unity 6000.2.9f1 **with Android** at `C:\Unity\Editors\6000.2.9f1`
  (Hub's install folder); the scripts find it. The Program Files copy has no Android support.
- Outside review: `tools/review_bundle.ps1` packs one subsystem + diff for Gemini (see `GEMINI.md`).
- CI (`.github/workflows/ci.yml`) compiles + runs EditMode tests on push to `main` and `claude/**`,
  and on PRs. Treat CI red as a blocker.
- **Cloud agents cannot run Unity or a headset.** The local session can (editor, headless builds).
  Gameplay is still verified by Terry on-device; diagnose from `ZIPTIDE:` logcat tags, not guesses.

## Working rules
- One issue-sized change per commit; small and reversible. Branch for features.
- Terry builds headset APKs from `main`. Land work there through a PR from your own branch once
  CI and Fast Preflight are green; do not push straight to `main`.
- **Auto-fix OK:** scripts, docs, audits, idempotent patchers, registry refresh, formatting.
- **Report-only (get confirmation):** XR rig ownership, scene travel, input actions, inventory
  persistence, deleting scene objects, build-settings changes, global material/shader changes.
- **Never** hand-edit `.unity`/`.prefab` YAML blind for anything non-trivial — it has corrupted
  scenes before. Prefer runtime ensures or editor patchers, and have the user verify in Unity.

## Key docs
- `docs/archive/BRANCH_INDEX.md` — **every branch on GitHub (none are ever deleted).** If Terry mentions
  something you cannot find on `main`, it is probably on an old branch: search them all with the
  commands at the top of that file before saying it does not exist. Refresh: `python tools/branch_index.py --fetch`.
- `docs/PIPELINE.md` — **THE SPINE: the one ordered route (story bible → live game), 12 stages
  with checkpoints; every doc serves exactly one stage; pipeline changes land ONLY through its
  amendment log (§A).** Check "current position" there first.
- `docs/CURRENT_EXECUTION_CHECKLIST.md` — **current cross-project done/next/blocked checklist.** It
  points back to the previous broad checklists and must be updated when meaningful status changes.
- `docs/EXCELLENCE_MAP.md` — **every aspect of the game: its state, its standard, its guardrail.**
  Check your aspect's row before building in it; the Definition of Done (`OPERATOR_START_HERE.md`)
  requires it. This is how quality stays EVEN across lanes and model generations.
- `docs/CONNECTIONS_AND_RECOVERY.md` — system map + every root cause + prevention plan (read this).
- `docs/D4_BOOT_ADDITIVE_WORLD_ARCHITECTURE.md` — boot/world contract.
- `docs/FABLE5_BACKLOG.md` — older expanded task queue · `docs/MASTER_CHECKLIST.md` — older broad
  build-state page. Use them for history/details; prefer the current checklist plus newest logs for state.
  *(The old `WORKLIST.md`/`04_TASK_QUEUE.md` are retired.)*
- `docs/project_art_plan/README.md` — **canonical art-plan index and execution order.** FORGE IV is
  `FORGE_IV_CINEMATIC_PRESENCE.md`; its completed CP-0 rules are in
  `CINEMATIC_PRESENCE_CONSTITUTION.md`. Do not skip unfinished Forge III/device gates.
- `docs/ZIPTIDE_MASTER_BUILD_PLAN.md` — long-term 80-world vision.
- `docs/systems/SKYSCAPE_DESIGN.md` — **the Prospect bar.** Terry named the skyscape as one of the
  biggest things that drove him to make this game — read before touching any sky/vista/atmosphere work.

Hero assets and level work: [read the workflow and W001 intake before editing](docs/project_art_plan/HERO_AND_LEVEL_WORKFLOW.md).

World work: [Game Forge V2](docs/production/GAME_FORGE_V2.md). Run python tools/game_forge_gate.py --review after scene generation. New recurring requirements belong in docs/production/game_forge/baseline.json and all registered world cards.
