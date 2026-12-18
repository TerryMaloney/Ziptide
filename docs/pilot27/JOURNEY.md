# Journey route graph and room purpose (Pilot 27, priority 3)

`tools/forge_quality/journey.py` reads a `journey` section (the critical path as data) and a `rooms` section
(room layout as data) and explores every state the player can reach: location, story flags, carried items and
the last save. It needs nothing from Unity. Field names are in `QUALITY_EXPORT_SCHEMA.md`.

**Evidence class.** A journey file written by hand from source code is `static_source_analysis`. A journey
file written by GPT's local exporter from the live content is `exported_scene_analysis`. Neither says what a
player experiences on the headset; that still needs a run log and Terry's acceptance.

## What it catches

| Signature | Meaning | How it is found |
|---|---|---|
| `JR_MISSING_PREREQ` | a step needs a flag or item nothing in normal play grants | static, over every step and travel link |
| `JR_CIRCULAR` | flags that can only be earned by steps that already need them | least fixpoint, then a cycle search |
| `JR_UNREACHABLE_STEP` | a step that is never possible in any reachable state | state exploration |
| `JR_ITEM_NOT_HOLDABLE` | a step needs an item in a hand, but the item only ever exists as an inventory entry | state exploration + item form |
| `JR_GOAL_UNREACHABLE` | the route cannot be finished from a new game (names the furthest milestone and the blockers) | backward search from the goal |
| `JR_SOFT_LOCK` | ordinary play reaches a state the route can no longer be finished from | first edge from a finishable to an unfinishable state |
| `JR_RELOAD_SOFT_LOCK` | loading a save reaches such a state (flags and items not saved together) | reload modelled as an edge |
| `JR_LOST_CRITICAL_ITEM` | an accident (dropping it, carrying it in a hand through travel) loses a critical item for good | accident edges, then the autosave that makes it permanent |
| `JR_SAVE_INCONSISTENT` | a flag says an item was found, but the item is gone and was not spent | every reachable state (minor when a recovery step can still return it) |
| `JR_DEAD_OBJECTIVE` | an objective can be shown but its completion flag is never earned | state exploration |
| `JR_MISSING_GUIDANCE` | a critical step or an objective has no marker, line or sign | static |
| `JR_DUPLICATE_REWARD` | a reward step has no latch, or a reload replays it after the reward was kept | static + reload edge |
| `JR_OUT_OF_ORDER` | a milestone can be completed before an earlier one | every edge that sets a milestone flag |
| `JR_DEV_SHORTCUT_IN_RELEASE` / `_WRITES_SAVE` / `_INCONSISTENT` | development shortcuts in release builds, writing the normal save, or setting a flag without its item | static |
| `RM_UNREACHABLE`, `RM_NO_RETURN` | an accessible room that cannot be reached, or cannot be left | graph search |
| `RM_NO_PURPOSE`, `RM_DEAD_END_NO_PAYOFF` | a room with no stated purpose, an optional dead end with nothing in it | static |
| `RM_CRITICAL_NO_APPROACH`, `RM_CRITICAL_NO_EXIT` | a critical interaction with no place to stand, or no way to walk away afterwards | exporter data (or the human-scale checks) |

Every soft lock, reload soft lock, item loss and out-of-order finding carries a **witness path**: the shortest
sequence of steps from a new game to the problem, so it can be replayed by hand in the editor.

## Fixtures

- `journey_passing.json`: the first hour as `docs/design/FIRST_HOUR_DIRECTORS_CUT.md` describes it (Home →
  orbital salvage → Toxic City → second half → joined key → departure → W002 → return home), with the fixes
  proposed below. No blocking findings; three minor notes say a recovery step returns each lost story item.
- `journey_failing.json`: eleven copies of that route, each broken in one place, plus a broken room layout.
  Every copy raises its own defect (tested one by one). Flags added only to break a copy are marked synthetic.
- `journey_github_model.json`: what the **GitHub copy** of the code does, every step citing its file. It is a
  record, not a verdict: GPT's local checkout may already differ, so every finding below needs local confirmation.

## What the GitHub copy shows (static source analysis, confirm locally)

These come from reading `TerryMaloney/Ziptide@main`, not from running anything. GPT has incorporated parts of
PR 128 locally with other changes, so each needs checking against `C:\Ziptide-gpt` before anyone acts on it.

1. **The second half can never be joined (critical).** `ToxicCity_WorldPack.asset` places `artifact_half_b` as a
   pack collectible. `JobDirector.CreateCollectibles` makes it a `CollectibleRuntime`, whose `OnGrabbed` sets
   `ARTIFACT_HALF_B` and destroys the object. Nothing creates an `artifact_half_b` item. `ArtifactJoinRuntime`
   only joins halves that are **held in hands** as items, so the join, the key, the key socket and the first
   Ziptide are all unreachable; RILL's join hint repeats forever. *Fix to review:* spawn the second half
   through `ItemFactory.Create("artifact_half_b", …)` (as `SpaceSalvageItemRuntime` does for the first half), or
   give `CollectibleRuntime` an item-backed mode for story items.
2. **Carried story items are not in the save (critical).** `InventoryState` is a static in-memory list of
   holstered items; `PlayerProfile` has no carried-item field. After quitting and loading, the flags say the
   halves (or the key) were found, but the objects are gone, and `SpaceSalvageItemRuntime` will not offer the
   first half again. `KeySocketRuntime.Seat` sets `KEY_SEATED` without saving, so a load right after seating
   can also return a profile with `ARTIFACT_JOINED` and no key. *Fix to review:* keep critical story items in
   the profile, or add a recovery step that returns a missing story item when its flag is set and its spent flag
   is not (the "lost items" rule in `docs/design/AFFORDANCE_SHEEN_AND_LOST_ITEMS.md`).
3. **Travelling with a story item in a hand loses it (critical).** `InventoryState.SaveBeforeTravel` keeps only
   holstered items; a hand-held half or key is left in the unloading scene, and the travel autosave then makes the
   loss permanent. *Fix to review:* holster story items automatically before travel, or the recovery step above.
4. **W002's exit goes to the test room (critical for "return home").** `W002_DryCisternExit_WorldPack.asset` has
   `sceneName: MilestoneA_GrabCube` (`ZiptideConstants.SceneTestRoom`). `WorldStubGenerator.FirstOtherBuildSceneName`
   falls back to the test room when no other build scene is found. The test room scene references no world pack.
   *Fix to review:* point W002's exit at `W000_DriftIn` (or the berth), and make the generator fail loudly instead of
   falling back to the test room.
5. **W002 can be finished before the key (major).** `W002_DryCistern_WorldPack` requires only
   `toxiccity_complete`, and the berthed ship's boarding station lists every authored pack. The design's first
   Ziptide is the seated key; on GitHub the boarding station gets there first. *Decision for Terry/GPT:* add
   `KEY_SEATED` to W002's `flagsRequired`, or accept the boarding route as intended.
6. **Order differs from the design (major).** The W000 exit pack leads straight to Toxic City without the
   salvage leg, and the second half sits on the flats rather than being the contract's payment, so the join can
   happen before the job. These may be deliberate; they are listed so the choice is explicit.
7. **Development warps write the normal save (major, development builds only).** `DevWarp` travels through
   `TravelCoordinator`, which calls `SaveSystem.AutosaveNow("travel")`. A warp to W002 during a headset test can
   leave the real profile in a state ordinary play never makes. *Fix to review:* a separate development profile
   slot, or skip the autosave when the travel came from `DevWarp`.
8. **Latent, not a defect today:** the second half's placement has an empty `placementId`. If the Toxic City job
   ever gets `checkpointRevision > 0`, `CollectibleRuntime` routes the pickup through
   `JobDirector.TryCollectPlacement("")`, which refuses it, and the half can no longer be picked up at all.

None of these were fixed here: they are gameplay and runtime code, which is GPT's lane.

## What GPT's exporter needs to write

The checker only knows what the journey file declares. For it to say anything about the local build, GPT's
exporter (or a hand-maintained file next to the world packs) needs to write, per world pack and story runtime:
the steps with their `requires_*`, `grants_*`, `consumes_items`, `saves`, `guidance` and `source`; the travel links
with their gating flags and whether they autosave; the item list with `form` (`holdable` or `abstract`),
`witness_flag` and `spent_flag`; the persistence policy (what the profile keeps on load and on travel); and the
development shortcuts with the build types they exist in. Rooms come from the scene: each accessible room's
purpose tag, its connections (one-way where a drop or a closing door makes it one-way), and for each critical
interaction whether the human-scale checks found a stand point and a way out.

## Human acceptance still needed

Whether the route is clear, whether guidance is noticed, whether the join feels earned: those need Terry on the
headset. A clean journey report means only that the declared route has no logical dead ends.
