# ZIPTIDE — CURRENT EXECUTION CHECKLIST

## Pilot 27 | 2026-12-18

PC engineering only. Compare the QA orbital helm and canal workboat to the Pilot 26 baseline. Keep the old campaign ground berths until clearances and transfers are verified. Check docs/pilot27/LOCAL_INTEGRATION.md for open risks.


## ▶ Current state — 2026-12-11 (read this block; everything below it is history)

Update THIS block when the state changes (replace it, don't stack another note on top). Every
claim names its evidence on the same line.

**Local opening campaign, 2026-12-17 (not trunk):** Game Forge V2 route and production checks in docs/production/GAME_FORGE_V2.md. Pilot 19: 1732 EditMode and 250 Python gate tests passed (C:/ZiptideAI/FamilyQA/edit19b.xml and forge19tests.err). Local preflight still blocked by five existing SpaceLane and W011 findings (forge19.txt). Verify wreck reach in Quest, then pump feedback and real BioRefiner input/output before marking playable.

**Trunk, engine and tooling**
- Trunk is `main` (merge `e780f59a`, then PR #105 → `c9576738`). Protected: PR + `EditMode tests` +
  `Patch scenes + world audit (no APK)` + `Governance + Python gates` required, admins included.
- Unity 6000.2.9f1 · URP 17.2 · OpenXR 1.15 · XRI 3.2.1. Last CI on the working line: EditMode and
  patch + world audit green in CI run 48811386879. CI APK job on `main`: run 48827748934 (pending when written).
- Terry's PC (RTX 3060) builds locally: FullDevelopment APK built 2026-12-11 by
  `tools/dev_build_install.ps1`, evidence `Ziptide/Builds/sessions/20261211-063801-040-f2d14e`
  (AUDIT_OK blockers=0 warnings=180). **Not installed on the Quest yet.**
- The local Claude session drives the Unity editor through `unity-mcp`. Agents, folders and branches:
  `CLAUDE.md`. Every branch (never deleted): `docs/archive/BRANCH_INDEX.md`.

**Next, in order**
1. Headset (needs Terry at home + USB): install and boot-check the 2026-12-11 APK, then the W000
   checklist — `recovery/HEADSET_CUTOFF_20260930.md` §3–6. RUN-02 is still open.
2. Level 1 map (Toxic City ring city) up to concepts `concepts/toxic_city_kit/K1–K7`: the layout's
   structure matches K1 (editor capture 2026-12-11), but wedges are sparse, everything is flat grey,
   and the harbour quay, stilt houses and beached ships are thin or missing.
3. SLV-01 Scrapper: the current hull is the 84-renderer primitive Stage-1 blockout from
   `ShipHullBuilder.cs` (editor capture 2026-12-11); the Tier-C hero mesh in
   `project_art_plan/SHIP_SCAVENGER_VISUAL_SPEC.md` is not started.
4. Duet's work awaiting review: PR #106 (Arc Caster) and branch `claude/portal-slice`.

**Blocked or open**
- Every headset/device gate (Terry + USB).
- Unity AI generators: no models available until Terry signs in to Unity AI in the editor.
- `ToxicCity.unity` re-bake still held: it inlines ~1,464 material instances against a cap of 60
  (commit `1e5d1c8c` heads-up).
- Unity 6 debt: deprecated XRI `ActionBased*` providers and `FindObjectOfType` calls (editor console);
  the URP global settings asset names types this URP version lacks.

**Where things live:** tasks `PROJECT_TODO.md` · headset runbooks `QUEST_RECOVERY.md`,
`TERRY_RUNBOOK.md` · track boards `SPRINT_*.md` · art `project_art_plan/README.md` · vision `GAME_PLAN.md`.

---

## History — status notes from 2026-07-11 to 2026-09-30 (not current)

> **2026-09-30 cutoff:** Source **91d837c2** passed Unity EditMode and generated-scene audit in CI **36709452926**. Android/USB/headset gates remain open. [Exact-revision commands and headset checklist](recovery/HEADSET_CUTOFF_20260930.md). Stop runtime expansion here; tutorial profile-lifecycle follow-up is preserved as an unapplied patch in `recovery/drafts/20260930_profile_lifecycle.patch`.

> **2026-09-30 CI correction:** W000 source 2b26c383 compiled; 1,591/1,592 NUnit cases passed, including all 26 MissionResume cases (run 36708562947). The event-hygiene gate found the new machine-stage subscription lacked explicit teardown. Added retained handlers, duplicate-binding protection, explicit unsubscribe and a behavioral teardown case. Fresh CI required; no further gameplay expansion until green.

> **2026-09-30 first-contract integration:** W000 opts into logical + physical resume, permanent completion receipts and save preparation for pause/quit/travel. Schema 5 / checkpoint format 2; 26 new NUnit cases. Local preflight passes; fresh Unity CI and device gates remain required. Baseline c34002db is Unity-CI green (36662089872). [Implementation and limits](architecture/FIRST_CONTRACT_RESUME_20260930.md). SAVE-03/04/05/07 remain open beyond this bounded rollout.

> **2026-09-29 verification recovery:** Checkpoint code compiled; all 28 new checkpoint cases passed. One legacy photo test hard-coded schema 3 and is corrected for schema 4. GameCI CLI pinned to previously proven v0.1.69 to avoid a latest-release lookup 403. Fresh CI required. [First-contract integration specification](architecture/FIRST_CONTRACT_RESUME_DESIGN_20260929.md) is ready; runtime expansion waits for green verification.

> **2026-09-29 checkpoint foundation:** Added opt-in logical capture/restore APIs, stable step-ID/revision fields, schema-4 per-world checkpoint storage and 28 NUnit cases. [Implementation and remaining integration](architecture/CHECKPOINT_FOUNDATION_20260929.md). No automatic scene resume or payout receipts yet; SAVE-03/04/05/07 remain open. Fresh Unity verification required.

> **2026-09-29 mission guards:** Three bounded fixes added: current objective progress text, duplicate scoped IDs, and total per-job pickup demand. Fourteen regression cases; fresh Unity CI required. [Identity/replay audit](architecture/MISSION_IDENTITY_REPLAY_AUDIT_20260929.md) records the next checkpoint prerequisites. Previous save-result candidate ed82c7bd is fully Unity-CI green (36621171988).

> **2026-09-29 save-result follow-up:** SaveSystem now offers TrySave/TryAutosaveNow; failed writes return false, retain the prior timestamp and cannot emit SAVE_AUTOSAVE. Existing void callers remain compatible. Three disk-store regression tests added. Reward patch 0c36bfc4 passed Unity EditMode in run 36620111632; this follow-up needs its own CI. See [handoff](handoff_queue/20260929_save_results.md).

> **2026-09-29 engineering start:** [State ownership audit](architecture/STATE_OWNERSHIP_AUDIT_20260929.md) and [mission persistence design](architecture/MISSION_PERSISTENCE_CONTRACT.md) recorded. ORG-02/SAVE-01 are partially audited, not closed. Numeric reward guards and 11 regression cases added; current candidate requires Unity CI. Next: finish identity/replay inventory and save-result failure contract.

> **2026-09-29 active delivery backlog:** [PROJECT_TODO.md](PROJECT_TODO.md) — 138 tracked tasks, dependencies and acceptance evidence. Recovery Unity CI is green; Android and device gates remain open. Terry cannot test today; source/contract work continues.

> **2026-09-29 recovery entry point:** [QUEST_RECOVERY.md](QUEST_RECOVERY.md).
> Recovery branch: `claude/quest-recovery-20260929`, based on `claude/unity6-migration`.
> Unity 6000.2.9f1. Earlier branch/build commands below are historical; preserve local changes
> and use the recovery runbook. CI/device acceptance must be established for this candidate.

## History — the 2026-07-11 checklist and its later sections (not current)

**Status date:** 2026-07-11  
**Purpose:** the current cross-project checklist for any future operator. Read this after `docs/OPERATOR_START_HERE.md`. It records what is actually complete, what is waiting on Terry, what is blocked by another track, and the next safe work.

> This is the CURRENT status layer, not a replacement for the deeper sources of truth. When detail is needed, follow the linked boards and historical plans below. When this file conflicts with an older unchecked row, prefer the newest implementation log, `HANDOFF.md`, and `CI_VERDICT.md`, then correct this file.


## 2026-08-05 — CI is green on Unity 6, and Unity AI's ToxicCity pass has been harvested

Read **`docs/HANDOFF.md` rb139** first. Short version:

- ✅ **rb138's "the workflow is broken" is OUT OF DATE.** All six workflows read
  `UNITY_VERSION: 6000.2.9f1` (`91829227`), the licence activated, and **CI run `30771260557` on
  `15d94a29` passed in 13m6s** — compile and EditMode both run. `ProjectVersion.txt` is committed at
  `6000.2.9f1`. We are not flying blind.
- ✅ **Fast Preflight is un-blocked** (`3b67aee9`). It had been red on every commit of this branch:
  Unity 6's API Updater fully-qualified the XRI type names in `HolsterSocketInteractor.cs`, so two
  evidence tokens in `docs/first_hour/first_hour_bindings.json` no longer matched. The binding was
  intact; the contract was stale. All 16 fast-preflight gates now pass locally, 244/244 gate tests OK.
- ✅ **The build scripts were aimed at the wrong editor** (`2cafb483`). `dev_build_install.ps1` and
  `level1_test.ps1` both defaulted `$UnityExe` to `2022.3.62f3`. Both now resolve from
  `ProjectVersion.txt` and fail loudly listing installed editors, so an engine bump can't strand them
  again.
- ✅ **One real regression reverted** (`2cafb483`): `ToxicCityExit_WorldPack.sceneName` had been
  changed `W000_DriftIn → MilestoneA_GrabCube` by the AI pass. Note it was **invisible on the golden
  route** — `RecoveryBuildAndroid.PatchAndValidateGoldenRoute` force-pins that field before asserting
  on it — but live on the FullDevelopment path Terry actually tests.
- ✅ **NEW: `docs/THE_RATCHET.md`** (Stage 5, law; PIPELINE amended to v1.1) + harvest 001 in
  `docs/ratchet/`, + **`Ziptide/Assets/Plans/_ZIPTIDE_HOUSE_RULES.md`**. The structural finding:
  **`docs/` is outside `Assets/`, so Unity AI has never been able to read any of this project's
  laws.** The house-rules file is the fix and the reason passes will now compound.
- ⛔ **NEXT — Terry, headset.** `ToxicCity.unity` is deliberately **not committed**: the re-bake
  inlined ~1,464 material instances into the scene (474k-line diff) against a hard cap of 60. It is
  reproducible from the committed layout asset, so nothing is at risk. Build from the working tree,
  report framerate, then the material fix lands with real numbers. Commands in `TERRY_RUNBOOK.md`
  §0c.
- ⚠️ **Held for Terry's call:** `DynamicsManager.asset` `m_AutoSyncTransforms 0 → 1` (a global physics
  change that rode in on the Unity 6 migration) and `ToxicCity_WorldProfile` spawn `(0,0,0)` with the
  default 4×4 play area (needs eyes in Unity).
- 🕳️ **Three new gate gaps claimed** (EXCELLENCE_MAP queue 17–19): scene material-count blocker,
  cross-domain-edit guard, `tools/ratchet_gate.py`.

## 2026-07-31 — the last PlayMode red has a real fix; the headset test has not happened yet

Read **`docs/HANDOFF.md` rb133** first. Short version:

- **The `ApplyProcessors` NRE is fixed at its real cause** (`e0fad407`): the repair was correct but
  only ran after a travel, so cold boot and scene-load-only PlayMode tests never swept the
  zero-binding left-hand turn/snap placeholders. Now swept at install, on every scene load, and in
  the post-travel repair (`LocomotionInertActionSweep`).
  **PROVEN: PlayMode 43/43 three times** on byte-identical Unity source — runs `30624847856`,
  `30625474855`, `30626042812`. The same lane read 41/43 → 40/43 → 42/43 before the fix, the failure
  moving between tests each run. CI is **run-level success** on `8c8af7dc` (run `30623881031`).
  **The recovery PlayMode red that has been open since rb36 is closed.**
- **Every WorldPack is now validated at build time** (`d55c81fa`), WARN-first — MISS_LEDGER #21's
  open half. The ratchet condition is met (clean audit job on `8c8af7dc`), so promoting
  `WORLD_PACK_INVALID` to blocker is the next safe step — best done when no bake is imminent.
- **Terry did not get on the headset.** `tools/level1_test.ps1` + `tools/quest_capture.ps1` and
  `docs/production/TONIGHT_TEST_CARD.md` (20 ordered beats, honest ✅/🟨/❌) are ready and unchanged.
- Still unbuilt: W002 defend wave / garden plot / glyph plate · pause+settings board ·
  title + legal/credits · all music and VO · all final art.

## ⚠ 2026-07-29 — OPERATOR TAKEOVER IN FLIGHT

Terry is driving home to test on the headset. The full takeover packet is **`docs/HANDOFF.md`
entry rb130** — read it before anything else. Short version:

- Head `30f3ed84`. **CI, Fast Preflight and Golden Android are green (run-level).**
- **One open red, pre-existing and diagnosed:** `Recovery PlayMode Observation` 41/43 — four
  uncatalogued `[RuntimeInitializeOnLoadMethod]` bootstraps. Fix shape is written out in rb130 §4.
  Does not block the headset test.
- **Built today:** the five Catch keepers as geometry · the tender's tool arms (were dead code) ·
  the lighting law derived from the sun bearing · THE BOUNDS LADDER (graduated flight correction +
  40 no-repeat RILL lines) · THE CITY'S COMPASS (lantern route + sightline triple, both CI-enforced
  laws) · `scrap` registered in the economy · two stale evidence tokens refreshed.
- **Not built:** zipline · berths 1–5 quay pads · W002 defend wave/garden/glyph plate · pause board ·
  title/credits · all music and VO · all final art.
- **Nothing is in a scene yet** — Terry must run `LEVEL1_BAKE_AND_SMOKE.md` §1 steps 1–6 in order
  (step 2 before step 3) before any of it exists to play.

## 1. Operating truth

- Branch: `terry-local-wip`.
- Latest gameplay/quality-code proof: `e8d18d67732032d79a2806f1e517d19d1aa9330d`, CI run `29170675599`, Unity EditMode green. Later branch commits are unrelated descendants and preserve this cleanup.
- Picasso is the active independent Art/Forge track and owns `Visuals/**`, Forge, water, art authors/audits, and `SPRINT_ART.md`.
- Architect, T-Dog, and Reasonbox are useful historical workstream names, not exclusive permanent accounts. The official model is one non-art operator plus Terry, while active concurrent claims still control file ownership.
- Never hand-edit `.unity` or `.prefab` YAML. Write an idempotent author/patcher; Terry runs it and commits generated artifacts.
- CI red is priority zero. Three reds on one task triggers the circuit breaker.

## 2. Read order and previous checklists

1. `docs/OPERATOR_START_HERE.md` — laws, verification, ownership, definition of done.
2. **This file** — current cross-project status and order.
3. `docs/CI_VERDICT.md` — whether the latest tested gameplay head is green.
4. Active board for the work:
   - General Story/Ship/gameplay: `docs/SPRINT.md`
   - Art/Picasso: `docs/SPRINT_ART.md`
   - Multiplayer: `docs/SPRINT_MULTIPLAYER.md`
   - Architecture/history: `docs/SPRINT_ARCHITECTURE.md`
5. `docs/HANDOFF.md` newest entries — current claims and collisions.
6. Deeper roadmap/history when needed:
   - `docs/GAME_PLAN.md` — milestone roadmap M0–M8.
   - `docs/EXCELLENCE_MAP.md` — quality state and missing gates.
   - `docs/PRIORITIES.md` — prior cross-track ordering.
   - `docs/MASTER_CHECKLIST.md` — reconciled broad inventory.
   - `docs/FABLE5_BACKLOG.md` — older expanded queue/history; use newer logs for current state.
   - `docs/first_hour/OPUS_LAUNCH_KIT.md` and `docs/first_hour/envelopes/*.json` — exact first-hour ownership/contracts.

## 3. Immediate work order — now through the next PC/headset session

### A. Work that can proceed without Terry or Picasso

- [x] Establish and synchronize the current checklist, `SPRINT.md`, `MASTER_CHECKLIST.md`, and `EXCELLENCE_MAP.md`.
- [x] Implement the locked asynchronous-travel design. **Code/CI green `c7b5d52`, run `29167548682`; device frame-pacing comparison pending.**
- [x] Add the WARN-only UI readability/reach build audit. **Code/CI green `a6803ab`, run `29168358234`; generated-scene/device calibration pending.**
- [x] Write `docs/design/HAPTIC_COVERAGE.md` from inspected existing owners. **Documentation-level gap closed; runtime/device coverage remains deliberately open.**
- [x] Build the canonical creature behavior-readability gate. **Seven shipped IDs, ≥3 active states each, telegraph/counter/resolution, source/factory evidence and APK pre-build blocker; code/CI green `d9b6caf`, run `29169591530`.**
- [x] Build plant and vehicle catalog-breadth audits without touching Picasso visual assets. **Structural CI/APK gate green `b7a6cfa`, run `29170323869`; content warnings remain for unsurfaced plants, three missing vehicle families and no garage.**
- [x] Harden `AudioDirector` transition/disposal ownership. **Retired persistent sources now release clips; overlapping fades are serialized; code/CI green `e8d18d6`, run `29170675599`; long-session Quest memory soak remains device evidence.**
- [x] Exhaust the independent CI-only queue. **PlayMode/travel round-trip work was correctly deferred because the existing workflow proves EditMode only; no unproven second CI lane was introduced.**
- [ ] After each code push, wait for/read `docs/CI_VERDICT.md`; do not stack unverified code.
- [ ] Continue only with explicitly claimed gameplay/content rows or Terry/Picasso-dependent work; the §7 independent queue is complete.

### B. Picasso’s next work when usage returns

- [ ] FORGE III F3.3 commit 3: runtime `ZiptideWater` + device normal baker/build hook.
- [ ] FORGE III F3.3 commit 4: `WaterAuthor` + optional `waterRects`; W001 canals/Tidefront placement.
- [ ] `FH-A01-SIGNATURE-CREATURE-PRESENTATION`: W001 species passport and complete review artifacts.
- [ ] Do not jump to later FORGE III envelopes before the current water envelope is closed and verified.

### C. Terry’s next PC/headset batch

- [ ] Run `Ziptide → First Hour → Author W000 Surfaces`; commit generated `W000_DriftIn.unity`.
- [ ] Run `docs/GPT_ADDITIONS/2026-07-11_GPT56_FIRST_HOUR/FHS07_TERRY_CHECKLIST.md`.
- [ ] Async travel: run five representative trips; compare crest/frame hitch, verify spawn/XRI/holstered inventory, and check `TRAVEL_TIMEOUT`.
- [ ] Inspect the next build log for `ZIPTIDE: UI_AUDIT`; verify W000/Home/comfort/helm labels and targets in-headset before any audit warning is promoted to a blocker.
- [ ] Use `docs/design/HAPTIC_COVERAGE.md` during the same pass: note whether XRI already pulses on grab/select and which silent P0 verb is most noticeable—holster, release, UI select, repair or zipline.
- [ ] Sample the seven entries in `docs/design/CREATURE_BEHAVIOR_READABILITY.md`; confirm their state changes are actually recognizable and fairly timed in-headset.
- [ ] Inspect `ZIPTIDE: CATALOG_BREADTH_AUDIT` after the authored build. Confirm the three starter rides are present by biome; treat plant/vehicle breadth warnings as named content debt, not build failure.
- [ ] During repeated world travel, inspect `ZIPTIDE: HEALTH_SWEEP ... clips=` and total memory; retired world music should no longer remain pinned by `AudioDirector`.
- [ ] Clear queued one-time authors/rebakes in `docs/TERRY_RUNBOOK.md`, including W002 interiors/WorldSpecs/SpaceLane as applicable.
- [ ] Build/install the consolidated APK and perform the device checklist; blocker findings reorder all model work.
- [ ] Start Meta paperwork that does not depend on code: developer app ID, privacy URL, Data Use Checkup, IARC.
- [ ] Decide English-only launch versus a text-table/localization seam before W013–W080 scale.

## 4. First-hour vertical slice

| Envelope | Current state | Remaining gate |
|---|---|---|
| FH-X01 contract asset | ✅ CI green | none |
| FH-X02 progression core | ✅ CI green | none |
| FH-S01 observation | ✅ CI green | headset evidence |
| FH-S02 holster | ✅ CI green | headset evidence |
| FH-S03 travel | ✅ CI green | headset evidence |
| FH-M01 scanner result | ✅ CI green | normal scanner device check |
| FH-S04 repair/scan | ✅ CI green | headset repair/identity check |
| FH-S05 creature resolution | ⛔ unbuilt | wait for Picasso FH-A01, then one additive creature-disable adapter |
| FH-S06 zipline | ✅ CI green | headset arrival/release check |
| FH-S07 Home/W000 surfaces | 🟡 code + CI green | Terry author bake + headset check |
| FH-A01 signature creature | ⛔ Picasso queue | art/CI/bake/device acceptance |
| FH-S08 W001 orchestration | ⛔ final integration | every dependency above + required bake/device evidence |

**First-hour next order:** Picasso FH-A01 → Story/Ship FH-S05 → Terry bakes/tests accumulated surfaces → FH-S08 final orchestration only after all dependency evidence exists.

## 5. Picasso / art status

### Complete or substantially complete

- [x] ART-1 skyscapes and atmosphere foundation.
- [x] ART-2 Asset Forge and forged-asset photo/CI loop.
- [x] FORGE II: textures/baking, weapons, avatar pieces, building kit, flora, class budgets, six forged creature bodies.
- [x] FORGE III F3.1 light script.
- [x] FORGE III F3.2 grade.
- [x] FORGE III F3.1b practical fixtures, halos, pools, and deterministic placement.
- [x] FORGE III F3.3 water surface/motion/foam booth proof.

### Short term

- [ ] Finish F3.3 runtime and authoring.
- [ ] Build FH-A01 signature creature.
- [ ] F3.4 grounding decals and blob shadows.
- [ ] F3.5 VFX vocabulary.
- [ ] F3.6 reactive props.

### Midterm

- [ ] F3.7 signage/wayfinding.
- [ ] F3.8 macro variation.
- [ ] F3.9 art-conformance ratchet; pilot W002 to zero unconformed visuals.
- [ ] Finish/device-verify remaining creature motion polish through `CREATURE_QUALITY_V2_LIFE_LEAP.md` after FORGE III.

### Long term

- [ ] W001 and Chapter 1 shipped-quality at 72 FPS.
- [ ] VO/audio/VFX integration and stronger world-presence layers.
- [ ] Consider FORGE IV diegetic UI art only in a Terry-approved cross-lane window.

## 6. Historical workstreams — done and remaining

### Reasonbox-associated systems

**Done:** free-flight/ship handling, space combat v1, ground vehicles v1, garden genetics/plant systems, ecology scheduling/emerge-burrow, furnished interiors and per-room culling.

**Remaining:**
- [ ] Device proof and tuning for flight, SpaceLane, vehicles, gardens, ecology, and interiors.
- [ ] Space-enemy variety.
- [ ] Vehicle catalog content: Rover, GravSled, Walker and a garage/catalog surface.
- [ ] Plant catalog surfacing beyond the original three-seed world-pack ladder; reconcile starter asset tending drift.
- [ ] Giant crops/breeding visibly playable.
- [ ] Richer habitat/species behavior and world-state transformation.

### Architect-associated systems

**Done:** WorldSpec/validator/compiler, lot/building grammar, enterable building builder, GamePool core, art registry, reachability gates, first-hour contract/progression core, durable CI verdict, async travel code/CI, synchronized project dashboards, WARN-only UI readability/reach build audit, documentation-level haptic coverage inventory, canonical creature behavior-readability CI/APK gate, plant/vehicle catalog structural CI/APK audit, and `AudioDirector` transition/resource cleanup.

**Remaining:**
- [ ] Terry exports/commits `docs/worldspecs/*.spec.json`.
- [ ] W002 building/interior proof and re-bake.
- [ ] Adopt GamePool at named gameplay/MP hot-spawn sites with device verification.
- [ ] Async-travel device frame-pacing and restoration verification.
- [ ] UI audit generated-scene/device calibration; then decide whether any warning can graduate to blocker.
- [ ] Haptic source/device audit for remaining `❓` owners, then one owner-scoped P0 runtime task—not a broad new system.
- [ ] Catalog breadth content closures: seed-dispenser/almanac/world-pack surfacing plan, deliberate starter-plant migration/reseed, missing vehicle families and garage.
- [ ] Localization architecture decision before large content scaling.

### T-Dog-associated integration work

**Done:** Quality Bar P0–P5, terrain/vistas/POIs/routes/dressing, gardens/build sockets, improved ship hull, tutorial design, async-travel design, broad scene/gameplay integration and device fixes.

**Remaining:**
- [ ] Consolidated Quest test/fix round.
- [ ] Bake pending generated surfaces/scenes.
- [ ] Weapon feel, owner-scoped haptics, UI device readability, collision and comfort tuning.
- [ ] Make the ship the primary world-select/travel hub.
- [ ] Integrate later-world systems and content without duplicate owners.

## 7. Independent CI-only queue while Terry is away

The ordered queue is complete. Item 8 was a conditional feasibility check and correctly stopped because the current workflow has no proven PlayMode lane.

1. [x] Async travel implementation — code/CI green; device comparison pending.
2. [x] Reconcile `SPRINT.md`, `MASTER_CHECKLIST.md`, and `EXCELLENCE_MAP.md` against implementation logs.
3. [x] UI readability/reach audit — WARN-only build-scene processor + tests green; real-scene/device calibration pending.
4. [x] Haptic coverage checklist — evidence inventory and implementation order documented; runtime/device rows remain open.
5. [x] Creature behavior-count/readability gate — one canonical catalog, source/factory evidence, CI tests and APK blocker green.
6. [x] Plant/vehicle catalog breadth audit — structural CI/APK blockers green; exact surfacing/asset/garage debt remains warning-level content work.
7. [x] `AudioDirector` unload/disposal leak hardening — stopped sources release clips, one transition owner, lifecycle tests green `e8d18d6`, run `29170675599`; device memory soak remains.
8. [x] PlayMode scaffold/TravelCoordinator feasibility — **deferred by contract**: existing CI runs `testMode: editmode` only, with no proven PlayMode assembly/job/history. See `GPT_ADDITIONS/2026-07-11_GPT56_PLAYMODE_FEASIBILITY/PLAYMODE_FEASIBILITY_LOG.md`.

Do not take:

- Picasso-owned `Visuals/**`, water, Forge, art authors/audits, or `SPRINT_ART.md`.
- FH-S05 before FH-A01.
- FH-S08 before all dependency and device gates.
- Photon/hardware-dependent work without Terry’s two-headset setup.
- Scene YAML edits.

## 8. Midterm project checklist

- [ ] W001/Chapter 1 art and sound at shipped quality.
- [x] Asynchronous travel code/CI; **device comfort/frame-pacing gate remains open**.
- [ ] Make credits meaningfully spendable across ship, tools, vehicles, garden/factory systems.
- [ ] Expand ship/space-combat enemy and mission variety.
- [ ] Finish vehicle garage/catalog and garden/ecology breadth.
- [ ] Complete Photon combat sync, room-code UX, avatars/voice when hardware is available.
  - [x] Code: 2-4 headset family arena (seats, hits, kills, shots, held weapons) + TEAM vs SPIKES co-op, 2026-12-19 (docs/FAMILY_ARENA.md). PlayMode-proven over a fake transport.
  - [ ] Device: two or more real headsets in one room (Terry's family session).
  - [ ] Voice chat; room-code picker.
- [ ] Hazard stingers, music stems, RILL/Transmission VO pipeline.
- [ ] Continue WorldSpec-driven W013+ authoring only after system hooks and quality gates are stable.

## 9. Long-term checklist

- [ ] Author and audit W013–W080 against the locked story bible.
- [ ] Complete all campaign branches, Transmission fragments, and four endings.
- [ ] Ship the ship as the persistent hub/world selector and progression sink.
- [ ] Complete multiplayer Arena, Photon online, and Tidefront program.
- [ ] Performance/soak hardening across all worlds and modes.
- [ ] Accessibility, localization decision, release-build hygiene, entitlement/Platform SDK.
- [ ] Meta Store assets, certification, QA matrix, and accepted submission.

## 10. Update contract

Every operator closing a meaningful chunk must:

1. Check off or rewrite the relevant row here.
2. Update its active sprint board in the same commit when required by that board.
3. Add a `HANDOFF.md` entry with Did / Next / Heads-up / Commits.
4. Add Terry-only bake/device work to `TERRY_RUNBOOK.md`.
5. Preserve links to older checklists rather than deleting history.
6. Record CI/test/device evidence honestly: code-green is not device-green.
