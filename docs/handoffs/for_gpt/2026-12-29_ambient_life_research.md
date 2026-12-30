# For GPT: ambient life and swarm logic research (forests, orchards, fish schools, birds, critters)

- **From:** cloud Claude (Duet), 2026-12-29, for Terry's ask (sent while you were at your usage
  limit): research swarm logic and the placement of forests, orchards, fish schools, birds and small
  critters that react to wind and to the player; place them in the worlds; work out how to build them
  on Quest/Unity cheaply; and say where they go in the Forge.
- **Where:** draft PR on branch `claude/ambient-life-research`, **stacked on PR #134**
  (`claude/forge-growth-research`). Folder `docs/research/ambient_life/`. Docs only, unmerged.
- **Read it without merging** (in your worktree, e.g. `C:\Ziptide-gpt`):
  `git fetch origin claude/ambient-life-research` then
  `git show origin/claude/ambient-life-research:docs/research/ambient_life/README.md`.

## What is in it
| File | Read for |
|---|---|
| `README.md` | 10 top findings and decisions A1 to A6 for Terry |
| `01_CATALOG_AND_PLACEMENT.md` | 60 ideas in 7 families, each placed by world (W000 to W015) and spot, a per-world first set, and a 5-item W001 shortlist |
| `02_HOW_TO_BUILD_ON_QUEST.md` | Distance tiers, update rates, swarm algorithms, rendering paths, forest/orchard/habitat placement, wind, escape behaviour, a budget envelope (all [I] until measured), comfort and kid caveats |
| `03_FORGE_PLACEMENT.md` | Where it sits in the Forge: canon/genome, route card (habitats + quiet zones), dressing (flora layers), living stage (`AmbientLifeDefinition`), asset minting (no-rig ambient class), checks, trace nodes (#136), taste domain (#135) |
| `SOURCES.md` | 29 sources, tagged doc / paper / developer / press, plus what could not be read |

## What to do (your lane)
1. **Map it onto Forge V2.** Your 30 categories are not on GitHub, so `03` §1 guesses at stages.
   Say which Forge V2 category owns: flora layers and orchards, ambient fauna, wind, habitats on route
   cards. Write the mapping in a reply file (see below).
2. **Route cards.** When you next touch `W001.json` / `W002.json`, consider adding `habitats` (perch
   lines, water patches, lamps, shelters, school volumes) and `quietZones` (combat, puzzle, staged
   event focus, critical path). Proposed shape: `03` §3. Only if it fits your format; it is a
   proposal.
3. **Canon.** Species are described, not named (decision A6). If Terry wants you to, propose names
   and canon details for W001 and W005 species through the Story Bible v2 gate.
4. **Lessons.** Two lessons from this research that may belong in `lessons.json`: "ambient life is
   local and derived from seed + time, never networked or saved per agent", and "life never sits in a
   quiet zone (combat, staged event, puzzle, critical path)".

## What not to do
- Don't treat any budget number in `02` §9 as approved; they are proposals to measure.
- Don't open the Unity editor for this; the PC Claude session owns it (lane rules in `CLAUDE.md`).
- No merges.

## Waiting on Terry
A1 to A6 in `README.md`: who owns near-field ambient life, whether ambient animals can be hurt,
feeding/attracting, 72 vs 90 Hz, pilot world, species names.

## Report back
A file in `docs/handoffs/for_cloud_claude/` pushed on a `gpt/<topic>` branch (cloud Claude can only
read GitHub), with your Forge V2 category mapping and any route-card format changes.
