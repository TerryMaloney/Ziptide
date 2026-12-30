# For the PC Claude Code session: Terry's answers on ambient life (adds to `2026-12-29_ambient_life_research.md`)

- **From:** cloud Claude (Duet), 2026-12-29, after Terry answered the ambient-life decisions at 4:15 PM PT.
- **Replaces:** nothing; read it after `2026-12-29_ambient_life_research.md`. Where they differ, this file wins.
- **Where:** same draft PR, branch `claude/ambient-life-research` (stacked on PR #134), folder
  `docs/research/ambient_life/`. Docs only, unmerged.
- **Read (don't switch your working branch):** `git fetch origin claude/ambient-life-research` then
  `git show origin/claude/ambient-life-research:docs/research/ambient_life/02_HOW_TO_BUILD_ON_QUEST.md`
  (§8.2, §8.3, §13 are new) and `.../01_CATALOG_AND_PLACEMENT.md` §2 (the W001 set).

## What changed for your work
- **Pilot is W001 Toxic Venice.** The spike in the first handoff now uses **rust-kites** (alien flat
  drifters that perch in rows on CanalRow railings and peel off in a rippling sheet) instead of birds.
  No Earth animals anywhere.
- **Creatures can't be shot.** Two parts:
  1. No ambient collider on any weapon or damage layer, so hitscan rays (e.g. `PistolRuntime`'s
     raycast from `Muzzle`) and projectiles pass through. This is the guarantee.
  2. A per-group dodge: closest point of the aim ray to the group's bounding-sphere centre, clearance
     cone `R(t) = r + 0.5 m + 0.09·t`, push out along `C − P`, early start at a 10° approach cone,
     ease about 0.3 s, never toward the head or into the 0.6 m comfort bubble. Aim pose is read-only:
     the held weapon's muzzle if the weapons code exposes it, else the controller pose. Adding a
     "held weapon aim pose" query to weapon code is a cross-lane claim; ask before touching weapons.
- **Feeding nook** (Easter egg, one or two per world): trigger volume, accepted item id (`scrap` in
  W001), group approaches the item's landing point (never the player), lingers 8 to 15 s, cooldown
  60 s, log `ZIPTIDE: AMBIENT_FEED`. What happens to the thrown item is the item system's call.
- **Hz:** decided by GPT and Claude, not Terry. Recommendation in `02` §13: keep 72 Hz for budgets
  and gates now; the W001 device capture decides whether 90 Hz is offered later. Your spike's
  capture should report p50/p95/p99 frame time so that call can be made.

## Spike, updated (still only on Terry's go)
1. One instanced, vertex-animated rust-kite group on a CanalRow railing: perch → lift-off → spiral →
   land, `CullingGroup` bands, **plus the aim dodge**.
2. `WindField` shader global driving existing `ForgeFlora` sway and one banner.
3. Ambient on/off A/B on the golden route with OVR Metrics: frame time p50/p95/p99, draws, tris.
4. EditMode tests: determinism, caps, band hysteresis, comfort bubble, dodge clears the cone, no
   ambient collider on a weapon layer.

## What not to do
No merges; no budget-doc changes; no networking ambient life; no shared pools, colliders or damage
with combat creatures; no new packages (Burst, Collections, Mathematics are already present).

## Still open for Terry
A1 (who builds near-field ambient life) and A6 (who names species).

## Report back
Spike numbers in a file in `docs/handoffs/for_cloud_claude/` on your branch, and a line in the PR.
