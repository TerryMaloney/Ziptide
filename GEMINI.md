> **Start here (2026-12-12):** Read [AGENTS.md](AGENTS.md) and [docs/SYSTEM_MAP.md](docs/SYSTEM_MAP.md). Run `python tools/project_context.py --all` from the repo root before proposing new systems. Check current checkout and latest handoff before following dated branch/status notes below. Update the map and handoff with changed mechanisms.

# GEMINI.md — rules for Gemini / Antigravity in the Ziptide repo

Ziptide is a Meta Quest VR game (Unity, URP, OpenXR, XR Interaction Toolkit, Android/IL2CPP). Read
`CLAUDE.md` for the architecture and the locked contracts; they apply to you too. Terry (the owner)
tests on the headset and decides what ships.

## Your lane: eyes and red-team
Several agents work on Ziptide. Claude Code is the builder: it owns the Unity editor on `C:\Ziptide`,
writes the C#, runs the scene patchers and builds, and commits. Your job is what a text-only agent does
badly:
1. **Headset and editor footage.** Review MP4 captures (from `tools/quest_capture.ps1` or the headset's
   own recorder), screenshots and profiler captures: frame pacing and judder, VR comfort, UI legibility
   at headset distance, scale, lighting, audio timing. Cite timestamps (mm:ss).
2. **Review bundles.** Terry or Claude makes them with `tools/review_bundle.ps1` (one subsystem plus the
   current diff, with line numbers and a reviewer prompt at the top). Follow the prompt in the bundle.
3. **Current SDK checks.** Unity, OpenXR, XR Interaction Toolkit and Meta Quest APIs change often; check
   current documentation and name the versions you checked.
4. **Isolated prototypes.** Pure C# or Python simulations (economy curves, spawn math, loot tables) that
   need no Unity editor, on your own branch.

## Hard rules
- **Never open the Unity editor** on any Ziptide folder. Only one editor may have a project open, and
  `C:\Ziptide` belongs to the builder. `C:\Ziptide-review` has no imported Library; opening it would
  start a multi-gigabyte import.
- **Work only in `C:\Ziptide-review`**, on branch `gemini/review-lane` or a `gemini/<topic>` branch.
  Do not edit, commit in, or switch branches in `C:\Ziptide`. Never commit to `main`, `claude/**` or
  `terry-local-wip`. Do not push unless Terry asks.
- **Never hand-edit `.unity`, `.prefab` or `.asset` YAML.** Scene changes go through C# patchers, which
  the builder writes.
- **Read-only by default.** Point at problems; do not rewrite systems. A short suggested patch is fine.

## How to hand findings back
Save findings as JSON in `C:\Ziptide-review\Ziptide\Builds\review\findings\<yyyyMMdd>-<topic>.json`
(git-ignored), using the finding shape in the bundle prompt: id, severity, category, file, line,
timestamp, problem, evidence, suggested_fix, acceptance, confidence. Every finding needs an
`acceptance` check the builder can run: an EditMode test, a `ZIPTIDE:` log tag, or a headset check.
Then tell Terry the file name; he passes it to Claude.

Hero assets and level work: [read the workflow and W001 intake before editing](docs/project_art_plan/HERO_AND_LEVEL_WORKFLOW.md).

World work: [Game Forge V2](docs/production/GAME_FORGE_V2.md). Run python tools/game_forge_gate.py --review after scene generation. New recurring requirements belong in docs/production/game_forge/baseline.json and all registered world cards.
