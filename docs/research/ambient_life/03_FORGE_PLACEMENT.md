# 03 · Where ambient life goes in the Game Forge

Date: 2026-12-29, revised the same day with Terry's answers (alien species per world, aim dodge,
feeding nooks, Toxic Venice pilot; Hz handed to GPT and Claude). Read against: `docs/PIPELINE.md` (the 12-stage spine; changes only through its §A
amendment log), PR #134 `docs/research/game_forge_growth/` (have/missing map and ranked roadmap),
PR #135 taste ledger (`docs/production/game_forge/taste/`), PR #136 forge trace
(`docs/production/game_forge/trace/`), `FORGE_V_LIVING_STAGE.md` (LS-1 to LS-6) and the fidelity
bands in `CINEMATIC_PRESENCE_CONSTITUTION.md`. GPT's local Forge V2 (30 categories, route cards
W001/W002, `lessons.json`) is still not on GitHub, so its category names below are **guesses to
confirm** (PR #134 roadmap item 1).

Nothing here changes `PIPELINE.md`. If Terry accepts it, the stage additions go in through the §A
amendment log like every other pipeline change.

---

## 1. The short answer

Ambient life is not one Forge step. It is **one data spec read at three Forge points**, plus checks:

| # | Forge point | `PIPELINE.md` stage | What ambient life adds there | Who |
|---|---|---|---|---|
| 1 | **Canon / genome** | Stage 0 Canon, Stage 3 Genome schemas | Per world: which life exists (species list, wind character, habitat types, "this world is still" or "this world teems"). Lives beside `nativeCreatureIds` / `nativePlantIds` in the world's biome data and the story catalog's `forgeBiome` seed | GPT proposes in Story Bible v2 work; Terry approves; Cloud Claude adds schema fields |
| 2 | **Greybox / route card** | Stage 5 Assembly line (greybox-first, PR #134 roadmap item 4) | **Habitat anchors** (perch lines, water patches, school volumes, lamp sets, shelters) and **life-free / quiet zones** (combat arenas, puzzle spaces, staged-event focal lines, the critical path). Checked before art, like traversal | GPT (route cards) + PC Claude (editor tests) |
| 3 | **Dressing** | Stage 5 | Flora layers (canopy → understory → ground cover → edges), orchard blocks, reeds along water, all through `ScatterField` rules; wind response painted per flora asset | PC Claude (authors) |
| 4 | **Living stage** | Stage 7 Cross-cutting excellence passes (FORGE V) | The `AmbientLifeDefinition`: species groups by tier (T0–T2 near/mid, owned per decision A1) and LS-4 far lanes (T3); `WindField`; quiet-flag wiring to `StageDirector` | PC Claude (runtime) |
| 5 | **Asset minting** | Stage 5 / 6 | Ambient species assets: tiny triangle budgets, **no rig**, vertex-animation spec (procedural or VAT), LOD1 + impostor card. A separate, lighter class than PR #124's creature templates | Nano Banana → Hunyuan/Tripo → Blender (existing route) |
| 6 | **Checks and evidence** | Every stage's checkpoint | Budget, band, comfort, determinism, quiet-zone tests; lanes on/off contact sheets; device capture; Terry's headset verdict | Cloud Claude (Python gates), PC Claude (EditMode tests, captures) |

---

## 2. Where it sits in the PR #134 map and roadmap

| PR #134 item | How ambient life uses it |
|---|---|
| §2.2 **greybox gate** (MISSING) / roadmap 4 | Habitat anchors and quiet zones are route-card data; the greybox gate can check "no moving life inside a quiet zone" and "every species has at least one habitat anchor" before art exists |
| §2.3 **kitbash part libraries** (HAVE) | Flora already comes from `ForgeRecipeLibrary` and `ForgeFlora`; ambient species bodies can come from `ForgeBodyLibrary`-style recipes too, since they need no rig |
| §2.4 **run digest** / roadmap 5 and 6 | Add ambient fields to the digest: tier counts, draws, ambient ms, flee events, quiet-zone violations; device capture compares ambient on/off |
| §3 **dependency graph** / roadmap 3 (PR #136) | New trace nodes, §5 below |
| §3 **taste capture** / roadmap 7 (PR #135) | Terry's "inhabited vs noise" verdicts become taste records, §6 below |
| §4 **tiered routing** / roadmap 10 | Generating habitat anchors from tagged geometry and filling species lists from the bible are mechanical: good jobs for a local model later, checked by gates |

**Roadmap position** [I]: ambient life should **not** jump the queue. Proposed order:

1. Now (docs, S): this folder. Terry has answered A2, A3, A5 and A7; A1 and A6 are open; A4 is for
   GPT and Claude (`README.md`).
2. With roadmap item 4 (greybox gate): add `habitats` and `quietZones` to the route-card schema
   (GPT owns route cards) and two greybox checks.
3. With FORGE V LS-4 on W001 (FORGE V's pilot) plus the W001 shortlist in `01`: `WindField`,
   `AmbientLifeDefinition`, director, three species. Effort M.
4. After the pilot's device capture: W005 forest and orchard layers; hero boids for W013 later. Effort M.

FORGE V's own order (LS-1 → LS-2 → LS-5 → LS-3 → LS-4 → LS-6) puts LS-4 late. The near tiers and
`WindField` do **not** depend on world states or staged events, so they could start earlier if Terry
wants life in W001 sooner; only the quiet flag needs LS-2's `StageDirector`, and a simple quiet-zone
volume can stand in until then. That is a sequencing call for Terry.

---

## 3. The data spec (proposal) [I]

One file per world, JSON as the authoring format if decision 1 of PR #134 (source of truth) allows
it, otherwise the same fields on a ScriptableObject. Example for W001:

```json
{
  "schema": "ziptide.ambient_life/1",
  "worldId": "W001",
  "status": "proposed",
  "source": "docs/research/ambient_life/01_CATALOG_AND_PLACEMENT.md",
  "wind": { "baseStrength": 0.35, "gustiness": 0.5, "directionDeg": 220, "character": "humid_canal" },
  "species": [
    {
      "id": "w001_rust_kite",
      "workingName": "Rust-kites (placeholder, naming is open)",
      "kind": "flyer",
      "systemBodyPlan": "lantern.flyer",
      "tiers": ["T0", "T1", "T2"],
      "build": { "T0": "fsm", "T1": "lead_noise", "T2": "path" },
      "groupSize": [6, 14],
      "maxGroupsActive": 3,
      "escape": { "alertDistanceM": 6, "fleeDistanceM": 3.5, "returnAfterS": 20, "habituationStep": 0.1 },
      "wind": { "shelterAbove": 0.85, "noTakeoffIntoHeadwindAbove": 0.7 },
      "habitats": ["perch_line"],
      "aimDodge": { "enabled": true, "baseClearanceM": 0.5, "coneSlope": 0.09, "approachHalfAngleDeg": 10, "mode": "flee_perpendicular" },
      "activity": { "day": 0.9, "night": 0.1 },
      "render": { "maxTris": 250, "animation": "procedural_wing_hinge", "lod1": true, "impostor": true },
      "audio": "group_flutter",
      "photoSubject": true,
      "weaponColliders": false
    }
  ],
  "habitats": [
    { "id": "canalrow_rail_east", "type": "perch_line", "source": "tag:railing", "district": "CanalRow", "species": ["w001_rust_kite"], "quiet": false },
    { "id": "canalrow_feeding_nook", "type": "feeding_nook", "district": "CanalRow", "species": ["w001_sludge_skimmer"], "acceptsItemIds": ["scrap"], "cooldownS": 60, "quiet": false }
  ],
  "quietZones": [
    { "id": "market_patrol", "reason": "combat", "shape": "capsule" },
    { "id": "dock_arrival_focus", "reason": "staged_event", "shape": "capsule" }
  ],
  "farLanes": "see FORGE V LS-4 AmbientLifeDefinition lanes (<=4, P3/P4 only)",
  "caps": { "tier0Agents": 12, "tier1Agents": 300, "tier2Agents": 500, "draws": 12, "heroBoidGroups": 0 }
}
```

Every number above is a placeholder to tune in the headset [I]. `weaponColliders` is always false and
`aimDodge` is on for every T0–T2 species (Terry: they can't be shot). `systemBodyPlan` points to the
star system's shared body-plan library (`01` §1.4), so each world's species is a variant, not a new
model. At most two `feeding_nook` habitats per world (Terry: "a spot or two").

**Validation (the repo's `Validate()` idiom):** ids unique; every species has at least one habitat
that exists; caps within the world budget; tiers only from T0–T3; T3 only via LS-4 lanes (so LS-4's
`AMBIENT_LANE_OVERBAND` rule still holds); no habitat inside a quiet zone; FID < alert distance;
group sizes inside caps; `weaponColliders` false; `aimDodge` present for T0–T2 species; ≤2 feeding
nooks, each off the critical path; every species uses a body plan from its own system's library.

---

## 4. Checks (gates) to add, all report-only first

Following PR #134's rule: a new check prints measurements and becomes blocking only after Terry
confirms thresholds.

| Check | Where | Fails when |
|---|---|---|
| `ambient_spec_gate.py` | CI, Python | schema or validation rules in §3 break |
| Greybox: habitats reachable and outside quiet zones | EditMode, with the greybox gate | a habitat sits in a combat arena, puzzle space or on the critical path |
| Determinism | EditMode | same seed and time give different positions |
| Band and cap | EditMode | an agent of a far-only species comes inside T2 distance; any cap exceeded |
| Comfort | EditMode | any agent inside 0.6 m of the head sample points; a group over 30 members inside 5 m crossing the view faster than a set angular speed |
| Can't be shot | EditMode | any ambient collider sits on a weapon layer; after the settle time a member is still inside the aim clearance cone (`02` §8.2) |
| Feeding nooks | Python + EditMode | more than two per world; a nook on the critical path or in a quiet zone; a nook species that approaches the player instead of the item |
| Alien, not Earth | contact sheet + taste record | (human read) a species reads as an Earth bird, fish or mammal, or shares shape language with an enemy |
| Quiet flag | EditMode / PlayMode | a quiet zone or staged event leaves groups unthinned |
| Budget audit | build audit | `AMBIENT_*` over 80% (`PERF_BUDGET_WARN`) or over cap |
| Device capture | PC + headset | ambient-on frame time pushes the golden route past the target |
| Contact sheets | CI booth | (human/agent read) on/off pair per world; FORGE V LS-4 already asks for it |

The ratchet (`THE_RATCHET.md`) applies: any ambient defect Terry finds in the headset (a rust-kite
clipping a wall, a school in his face, a creature that can still be hit) becomes a new check.

---

## 5. Trace nodes for PR #136

The forge trace reads repo files and links them by hash. Ambient life adds [I]:

| Node id | Reads | Depends on |
|---|---|---|
| `ambient:W001` | `docs/worldspecs/ambient/W001.ambient.json` (path proposal) | `story:world:W001`, `route:W001` (habitats and quiet zones) |
| `ambient:W001/species:w001_rust_kite` | the species entry | `ambient:W001`, its asset hero/export nodes |
| `ambient:wind:W001` | the wind block | `ambient:W001`, weather acts when LS-5 exists |

So if Terry changes W001's story beat or the route card moves the Market patrol, the trace marks the
ambient spec **stale** and the quiet-zone check reruns. `trace_config.json` would gain one adapter
entry (`ambientSpecDir`).

---

## 6. Taste records for PR #135

Ambient life is mostly a taste call ("alive" versus "busy", "cute" versus "creepy"). Proposed taste
`domain: "ambient_life"`, recorded only from Terry's own words (the ledger's rule), for example:

- keep / reject of a species look from its contact sheet;
- headset verdicts on density ("too many rust-kites on the Market roofs");
- comfort calls on hero schools;
- his answers of 2026-12-29 (A2, A3, A5, A7), recorded from his own words, and A1 and A6 when he makes them.

Retrieval (GPT's `project_context.py`) can then show past ambient calls before the next world's
species list is generated.

---

## 7. What each agent does next (summary of the handoffs)

| Agent | Next step | Waits on |
|---|---|---|
| **Terry** | Open decisions A1 (who builds near-field life) and A6 (who names species) in `README.md` | — |
| **GPT** | Map this to Forge V2 categories (which category owns flora layers, which owns fauna, which owns wind); agree the 72/90 Hz call with Claude (`02` §13); if Terry hands naming to you, propose canon species and the system body-plan families (`01` §1.4, §3) through the Story Bible v2 gate; add `habitats` and `quietZones` to the route-card format in W001/W002; push them with Forge V2 (PR #134 item 1) | A1, A6 |
| **PC Claude** | When asked: a W001 spike measuring cost on the Quest (one instanced, vertex-animated rust-kite group with the aim dodge + `CullingGroup` bands + `WindField` shader global), ambient on/off, OVR Metrics; check particle GPU instancing in URP 17.2 on device | Terry's go |
| **Cloud Claude** | Schema + `ambient_spec_gate.py` + trace adapter + taste domain, report-only, once the spec shape is accepted | A1, PR #134 decision 1 |
