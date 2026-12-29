# 09 · AI production: evidence a tiny team can trust

**Research 9, Pilot 61.** What automated visual evaluation, gameplay agents, spatial checks, screenshot
regression, provenance, style checks and multi-agent workflows can and cannot do for ZIPTIDE, and how
to **extend Game Forge V2** with them without building a competing framework.

Labels: **[FACT-DOC] [DEV] [STUDY] [PRESS]** cite `sources/SOURCES_M.md` (M-numbers). **[INF]** is
inference by this research; **[REC]** is a recommendation. No figure here is a measured ZIPTIDE result.

> **The rule this whole document serves.** No automated metric, bot or model replaces Terry's headset
> verdict. The existing contracts already say so (Pilot 26 `PROVENANCE.md` §2: `human_visual` is the
> top tier; Pilot 27 `QUALITY_EXPORT_SCHEMA.md`: only `human_acceptance` closes a headset complaint;
> `HERO_ACCEPTANCE_TEMPLATES.md`: passing tests never stand in for a headset verdict, the Pilot 13
> SpikeStalker lesson). Every extension below keeps that ceiling.

---

## 1. Evidence by topic

### 1.1 Image-difference metrics

| Metric | What it measures | Known limits | Evidence |
|---|---|---|---|
| **SSIM** | Loss of structural information between a test image and a reference | Built and validated on compression artefacts; a classic baseline | M1 [STUDY] |
| **LPIPS** | Distance between deep-network features; matches human similarity judgements far better than PSNR or SSIM | Needs a neural network to run; answers "how similar", not "where" | M2 [STUDY] |
| **FLIP** | What a viewer sees when flipping between two images: colour differences filtered by contrast sensitivity at a given **pixels per degree**, amplified by edge and point differences; per-pixel error in [0,1] plus a weighted histogram | No masking model (can overstate differences in busy texture); not designed for HDR input; default viewing setup 67 PPD on a 4K monitor | M3 [STUDY], M4 [FACT-DOC] |
| **Unity GTF thresholds** | Per-pixel deltaE, average error, ratio of incorrect pixels, RMSE | Package version carries "exp"; thresholds are raw, not perceptual pooling | M5, M6 [FACT-DOC] |

[INF] For ZIPTIDE, FLIP is the best fit for **regression** because it produces a *map* (where did it
change?) and models viewing distance, which matters in a headset. LPIPS is a useful second opinion for
"did the look drift?" across many frames. Neither knows what the image *should* look like.

### 1.2 Screenshot regression in practice

| Finding | Evidence |
|---|---|
| Unity's Graphics Test Framework stores references per colour space / platform / graphics API with a shared fallback, and needs async loading on Android | M5 [FACT-DOC] |
| Unreal keeps ground truth per platform/RHI/shader model, allows **alternatives** for valid driver differences, defaults to a Low tolerance because TAA adds per-pixel variation, has global and *local* error limits, and an option to disable noisy features; new ground truth is approved through source control | M7 [FACT-DOC] |
| Exact-match golden tests blocked a team on pixel noise; float results vary with driver and flags; keep "no more than 10-15!" end-to-end golden smoke tests and test algorithms with programmatic checks | M8 [DEV] |
| Quest capture: MQDH screenshots single eye (default) or both; MP4 up to 3 min; the cast "Original (1:1)" view is the uncropped compositor image, roughly square per eye | M9 [FACT-DOC] |
| `adb exec-out screencap -p > screen.png`; `screenrecord` caps at 180 s, no audio | M10 [FACT-DOC] |
| ZIPTIDE already has `tools/quest_capture.ps1` (S = screenshot, R = record, M = mark in the log) and `tools/reference_plate.py` (concept-vs-render SVG plate with hashes) | repo |

### 1.3 Gameplay agents

| Finding | Evidence |
|---|---|
| A navmesh bot never found a wall missing its collider; an RL agent walked through it. Timeout positions exposed all five stuck traps | M11 [STUDY] |
| RL is a complement, not a replacement ("Not all problems are better solved with RL"); training took 50 to 1000 million frames | M11 [STUDY] |
| Curiosity-rewarded agents cover a large 3D map; their coverage data, visualised, helps spot issues | M12 [STUDY] |
| Navmeshes become intractable with grapples, jetpacks and double jumps; RL navigated large Unity maps at ≥90% success | M13 [STUDY] |
| King's supervised player model predicts level difficulty in about five minutes per level, vs about a week of human testers | M14 [PRESS reporting DEV] |
| Rare built a framework so the whole team could write automated gameplay tests for a live game | M15 [DEV, preview] |
| Unity ML-Agents exists as the platform for this in Unity | M16 [STUDY] |
| XRI's Interaction Simulator turns keyboard/mouse into simulated headset and controller input; documented as an Editor testing tool, not as an automated-test driver | M17 [FACT-DOC] |

[INF] For a one-person team the cost of RL training (M11's frame counts) is out of proportion. The
cheap, proven pieces are **scripted route bots** (ZIPTIDE's `RouteSoftlockAnalyzer` already searches
position × keys × pickups exhaustively, PR #125) plus **random-walk "stuck finders"** that drive the
real rig with seeded simulated input and record where they time out, which is M11's stuck-trap
finding without the training bill.

### 1.4 Spatial and ergonomic checks for VR

| Finding | Evidence |
|---|---|
| Keep hands relaxed at chest level; avoid holding hands above heart level or excessive reaching; no gestures closer than 10 cm to the headset; include rest | M20 [FACT-DOC] |
| Avoid extended direct interaction with far objects; repetitive motion tires; support standing, seated and assistive-device play (no numeric distances given) | M19 [FACT-DOC] |
| Consumed Endurance turns tracked arm poses into an arm-fatigue score that correlates strongly with perceived exertion | M21 [STUDY] |
| ZIPTIDE already has Terry's reach numbers (primary 0.55–0.95 m; ray up to 1.15 m) and the Pilot 27 human-scale checker with eight body profiles | `HERO_ACCEPTANCE_TEMPLATES.md`, Pilot 27 `HUMAN_SCALE.md` |

### 1.5 Automated glitch spotting

A CNN detected four texture-glitch classes (stretched, low-res, missing, placeholder) at 88% detection
with 8.7% false positives, trained on generated data (M18 [STUDY]). [INF] One false positive in about
twelve clean frames is fine for a triage list Gemini reads, and unusable as a gate.

### 1.6 Provenance and AI labelling

| Finding | Evidence |
|---|---|
| C2PA records creation as `c2pa.actions` with `c2pa.created`, an IPTC `digitalSourceType` (`trainedAlgorithmicMedia`, `compositeWithTrainedAlgorithmicMedia`) and a `softwareAgent` | M22 [FACT-DOC] |
| Human edits to AI output use `humanEdits`; prompts and references can be recorded as ingredients but may hold sensitive data; audio supports temporal regions; formats that cannot embed a manifest use a sidecar | M23 [FACT-DOC] |
| Steam asks for disclosure of AI content that ships and is consumed by players (pre-generated vs live-generated), not behind-the-scenes tools | M24 [PRESS] |
| ZIPTIDE already records AI provenance: `docs/licensing/third_party_manifest.json` has category `ai-generated-art` (Hunyuan3D hull, with model version and commit); `docs/project_art_plan/keeper_sidecars/*.json` record generator, date and hash per concept image | repo |

### 1.7 Style consistency

CLIP learned visual concepts from 400 million image-text pairs and transfers zero-shot (M25 [STUDY]).
Style-retrieval research exists because general image features find **similar content**, not similar
style (M26 [STUDY], abstract only). [INF] A CLIP distance between a new asset render and the art
bible's keepers will mostly say "same kind of object", not "same hand painted it". Deterministic
measures (palette and value histograms against the slot palettes the keeper sidecars already name, e.g.
`palette_slots` in `family_relay_reed.json`) are more honest for a gate; embeddings are a hint.

### 1.8 Models as judges

| Finding | Evidence |
|---|---|
| Strong LLM judges agree with human preferences over 80% of the time, but show **position**, **verbosity** and **self-enhancement** bias and limited reasoning | M27 [STUDY] |
| Multimodal judges agree with humans on **pair comparison** but diverge on **scoring** and **ranking**; they hallucinate and are inconsistent | M28 [STUDY] |
| VLMs average 58% on trivially easy visual tasks (overlapping circles, counting line crossings); they fail where shapes overlap or sit close | M29 [STUDY] |

[INF] So: ask a vision model *"which of these two captures looks more like the keeper?"* (pairwise,
order swapped, two runs) and never *"score this 1–10"* or *"does the zipline intersect the building?"*.
Geometry questions belong to the spatial gates, which already exist.

### 1.9 Multi-agent software work

| Finding | Evidence |
|---|---|
| Role-specialised agents with a structured chain of phases (ChatDev) | M30 [STUDY] |
| Standard operating procedures as prompt sequences, a role assembly line and **verification of intermediate results** to stop cascading hallucination (MetaGPT) | M31 [STUDY] |
| Multi-agent systems fail in 14 ways in three groups: system design, inter-agent misalignment, task verification (1,600+ traces, 7 frameworks) | M32 [STUDY] |
| Agent capability on real repositories was about 2% at SWE-bench's publication; capability changes fast and must be re-measured, not assumed | M33 [STUDY] |
| Human-AI guidelines: show how often the system is wrong (G2), make correction cheap (G9), scope down when unsure (G10), explain why (G11) | M34 [STUDY/DEV] |

[INF] ZIPTIDE's own history matches M32's third group exactly: Pilot 25 "passed thousands of automated
tests while the headset showed the defects" (Pilot 26 `PROVENANCE.md`). The fix it chose (tiers,
fingerprints, a verifier separate from the producer) is the MetaGPT lesson (M31) applied to games.

---

## 2. What Forge V2 and Pilots 26–27 already cover

| Need | Already covered by | Path (unmerged PR branches, read-only copies) |
|---|---|---|
| Level areas (navigation, recovery, encounters, materials, crafting, branches, continuity, replay) | Forge V2 route report `ziptide.forge_route_report/1`, eight areas, category map of GPT's 30 categories | `forge-v2-contract-fixes/docs/project_art_plan/FORGE_V2_EVIDENCE_CONTRACT.md` |
| Hero asset acceptance (concept → performance → headset verdicts) per class | Hero templates: ship, vehicle, weapon, suit, machinery, creature, companion, level | `…/HERO_ACCEPTANCE_TEMPLATES.md` |
| Gameplay scenarios with seeded fixtures, refusing self-graded records | `ZIPTIDE_GV` records, 25 scenarios, kinds `design_intent` → `measured_headset` | `gameplay-verification/docs/production/gameplay_verification/GAMEPLAY_VERIFICATION_CONTRACT.md` |
| Lessons: capture, applicability, contradictions, promotion to checks, effectiveness, staleness | Lesson contract + gate | `forge-lessons/docs/production/game_forge/LESSON_VERIFICATION_CONTRACT.md`, `lesson_contract.json` |
| Build identity and evidence tiers (static → human_visual) | Content fingerprint, `stamp`/`verify`, acceptance matrix | `pilot27-quality/docs/pilot26/PROVENANCE.md`, `acceptance_matrix.json` |
| Spatial checks (vehicles, ziplines, climbs, interiors, grips, HUD) | `ziptide.spatial_export.v1` | `pilot27-quality/docs/pilot26/SPATIAL_EXPORT_SCHEMA.md` |
| Human scale: doors, corridors, stairs, ramps, controls, turning, door sweeps, climb crests × 8 body profiles | `ziptide.quality_export.v1` `human_scale` | `pilot27-quality/docs/pilot27/HUMAN_SCALE.md`, `QUALITY_EXPORT_SCHEMA.md` |
| Report envelope that refuses over-claiming | `ziptide.quality_report.v1` | same, "The report envelope" |
| Journey route graph, soft-locks, dead objectives | `journey` section | `pilot27-quality/docs/pilot27/JOURNEY.md` |
| UI facing, mirrored text, duplicate owners, no-dismiss panels | `interface` section | `pilot27-quality/docs/pilot27/INTERFACE.md` |
| Frame-time truth (VrApi `Stale`, OVR Metrics, FrameTimingManager), 72 FPS p95/p99 rule | Performance evidence | `pilot27-quality/docs/pilot26/PERFORMANCE_EVIDENCE.md`, Pilot 27 `PERFORMANCE.md` |
| Third-party and AI asset licensing | Manifest + gate | `docs/licensing/third_party_manifest.json`, `tools/third_party_license_gate.py` (on `main`) |
| Concept-vs-render plate | `tools/reference_plate.py` (on `main`) | |
| Capture on device | `tools/quest_capture.ps1` (on `main`) | |

**Count discrepancy to resolve.** Forge V2's contract says 30 categories (Dec 17); Pilot 26
`PROVENANCE.md` §5 says GPT now has 31 including SCALE. The route report reads the count from each
report, so either works, but the doc should say one number.

## 3. Gaps

| Gap | Why it matters | Covered by |
|---|---|---|
| **No image-regression evidence.** `appearance.unity_captures` proves captures *exist*, not that a look did not drift | AAA polish is mostly "nothing got worse while we added things" | X1 |
| **No art-consistency evidence** beyond Terry's keeper verdict | Many agents produce assets; drift is gradual | X2 |
| **No evidence for staged moments** (Research 3's cinematic moments, Forge V LS-2) beyond the freedom-contract test | A moment can fire and still be missed | X3 |
| **No dialogue evidence**: the dock loader "sounds like someone reading lines in a play" (Pilot 61 brief) | Naturalness is judged by ear; cheap structural checks still catch a lot | X4 |
| **Music is not in the provenance ledger**; Terry wants every track labelled Terry-made or agent-made | Agents may add music; Terry must be able to pull up all of it | X5 |
| **Character life** (gaze, blink, idle variety) has no measured fields; templates cover clips, contact, foot slide | Research 4's performance architecture needs acceptance | X6 |
| **Attachment persistence** (Research 8: marks, souvenirs) has no GV scenarios | A lost souvenir is a broken promise | X7 |
| **Model reviews have no evidence kind**: they are used informally with no ceiling | M27–M29 failure modes | X8 |
| **Arm fatigue** is not measured; reach is | Long VR sessions with raised arms tire players (M20, M21) | X9 |

---

## 4. Extensions (new evidence kinds and fields inside the existing contracts)

Every extension states: **where it plugs in**, a **JSON sketch**, the **producer**, the **verifier**, what
**Terry still judges**, and **failure modes**. All thresholds are provisional until Terry confirms them,
the same rule `forge_level_evidence.json` already follows.

### X1. Visual regression (FLIP) — `appearance.visual_regression`

**Plugs into:** a new requirement in the hero manifest's appearance stage (next to
`appearance.unity_captures`), and a `visual_regression` section in `ziptide.quality_export.v1`. Tier
`rendered` (rank 3) for editor captures, `real_headset` (rank 5) for device captures, per Pilot 26 §2.

```json
"visual_regression": {
  "captureSet": "w001_contact_sheet_v1",
  "views": [
    {"id": "w001_overlook_dusk", "camera": {"pos": [12.0, 4.6, -3.2], "yawDeg": 214, "pitchDeg": -6, "fovDeg": 90},
     "freeze": {"timeOfDay": 0.82, "seed": 20261229, "particles": "paused", "npcs": "pose_snapshot", "taa": "off"},
     "reference": {"path": "Builds/Regression/ref/w001_overlook_dusk.png", "sha256": "<hex>", "approvedBy": "Terry", "approvedAt": "2026-12-29T09:00:00-08:00", "build_id": "<apk or fingerprint>"},
     "test": {"path": "Builds/Regression/run/w001_overlook_dusk.png", "sha256": "<hex>"},
     "flip": {"ppd": 67, "meanError": 0.000, "p99Error": 0.000, "histogramWeighted": [], "errorMapPath": "Builds/Regression/run/w001_overlook_dusk.flip.png"},
     "localMax": {"tile": 64, "worstTileMean": 0.000, "worstTileRect": [0, 0, 64, 64]}}
  ],
  "thresholds": {"meanError": null, "worstTileMean": null, "provisional": true},
  "incomplete": {}
}
```

- **Capture set.** Use the world contact-sheet views FORGE IV already defines (arrival, route,
  interaction, vista, night/practical, effects; `FORGE_IV_CINEMATIC_PRESENCE.md`) as fixed camera
  bookmarks. Keep the set small (M8: 10–15 end-to-end goldens per world, not hundreds).
- **Determinism.** Freeze time of day, seed every random source (`DeterministicRandom` exists), pause
  particles, snapshot NPC poses, turn off TAA and auto-exposure for the capture (M7's "disable noisy
  features"). Without this, every diff is noise.
- **Local, not only global.** Report the worst tile as well as the mean (M7's local error): a broken
  sign in one corner disappears in a whole-frame mean.
- **PPD.** For editor captures reviewed on a monitor, keep FLIP's default 67 PPD (M3). For device
  captures, compute PPD from the capture's per-eye horizontal pixels divided by the per-eye horizontal
  field of view from Meta's Quest 3S specification [INF; no figure was opened in this session, so none
  is given]. Record the PPD used; a diff at another PPD is a different measurement.
- **Thresholds.** No source gives a FLIP threshold for game regression. Calibrate: for the first 20
  diffs, record FLIP numbers *and* Terry's "same / changed / worse" call; set `meanError` and
  `worstTileMean` at the lowest values that never pass a pair Terry called worse. Until then the
  requirement is `INSUFFICIENT`, never `PASS`.

**Producer:** PC Claude Code in `C:\Ziptide` (owns the editor; editor captures via a batch-mode
capture runner using the GTF `ImageAssert` path or a plain `RenderTexture` read, M5). Device captures:
Terry with `tools/quest_capture.ps1` or MQDH single-eye screenshots (M9), stamped with `--apk`.
**Verifier:** a new `visual-diff` subcommand in `tools/forge_quality_gate.py` (cloud Claude can write
it; Python only) that recomputes FLIP from the two PNGs with NVIDIA's published reference
implementation (M4; adding that dependency is Terry's call) and refuses any report whose numbers it
cannot reproduce. **Terry judges:** whether a flagged change is a regression or an improvement, and
approves new references (as Unreal approves ground truth through source control, M7). **Failure modes:**
noisy features left on; references approved on a different build (caught by `build_id` + `verify
--strict`); threshold creep by approving every new frame as the reference (require Terry's name on
every `approvedBy`, never an agent's); editor vs device colour differences (never compare an editor
capture with a device capture; separate reference sets, as GTF separates by platform and API, M5);
stereo (always the same eye).

### X2. Art consistency — `appearance.art_consistency` (reported, does not block)

**Plugs into:** hero manifest appearance stage as a *reported* requirement, like
`animation.self_intersection` (reported, does not block). Also usable on world contact sheets.

```json
"art_consistency": {
  "against": {"keeperId": "keeper.family.relay_reed.v1", "palette": "docs/project_art_plan/palettes/w001.json"},
  "palette": {"inPaletteRatio": 0.0, "deltaE2000Tolerance": null, "offPaletteTopColours": [[0,0,0]]},
  "value": {"lumaHistogram16": [], "keyLuma": 0.0, "darkestQuartileLuma": 0.0},
  "silhouette": {"contactSheetPath": "…", "blackFillAreaRatio": 0.0},
  "embedding": {"model": "<name and version>", "styleDistanceToKeepers": 0.0, "advisory": true},
  "remaining_uncertainty": "embedding distance reflects content as much as style (M26)"
}
```

**Producer:** PC Claude Code renders the turnaround and contact sheet (existing); a Python step computes
palette and value histograms (deterministic). **Verifier:** `forge_quality_gate.py` recomputes from the
PNGs. **Terry judges:** whether it belongs in ZIPTIDE; the keeper verdict stays his (`concept.keeper`).
**Failure modes:** palette files that are themselves AI drift (pin them, hash them); lighting changes
read as palette drift (measure under a fixed neutral light rig); embedding distance treated as a gate
(it is advisory by schema: the gate ignores `embedding` for verdicts).

### X3. Cinematic moment — GV scenario family `GV-MOMENT-*`

**Plugs into:** `gameplay_verification_contracts.json` as new scenarios (kinds `measured_playmode`,
`measured_headset`), and Forge V LS-2 acceptance, which already requires the freedom contract to be
tested.

```json
{"scenario": "GV-MOMENT-01", "world": "W001", "kind": "measured_playmode", "subject": "w001_relay_cascade",
 "seed": "20261229",
 "metrics": {"triggered": true, "cameraWritesDuringMoment": 0, "locomotionDisabledFrames": 0, "inputGatedFrames": 0,
             "playerFacingWithin60DegAtPeak": true, "secondsFirstCueToPeak": 0.0, "recoveryBeatFiredWhenMissed": true,
             "completedAfterPlayerLeft": true, "maxLightRampPerSecond": 0.0, "flashesInAnySecond": 0},
 "incomplete": {"emotionalRead": "headset only"}}
```

Run each moment twice in PlayMode: once with the bot looking at the moment, once facing away (the
missed-event path; `living_world/06` §4 "Missed it?"). Headset telemetry adds a
`ZIPTIDE: MOMENT id=… phase=… gazeDeg=…` line per phase [REC]. **Producer:** GPT or PC Claude Code
(PlayMode fixture in the Unity checkout that owns the scene). **Verifier:**
`gameplay_verification_gate.py` (unchanged rules: passed test case, listed fixture, matching mode).
**Terry judges:** did it land; did it feel forced. **Failure modes:** a bot that "looks" by rotating the
camera directly, bypassing the freedom contract test (fixtures must drive simulated input, M17);
flash counts measured in the editor at a different frame rate from the device (re-check on device per
`living_world/06` §5).

### X4. Dialogue review — `dialogue_lines` section + `dialogue_naturalness` acceptance

**Plugs into:** a `dialogue_lines` section in `ziptide.quality_export.v1` (static checks over
`RillLineAuthor.cs`, bark tables and job scripts) and a new human-acceptance aspect
`dialogue_naturalness` on the level and companion templates.

```json
"dialogue_lines": {
  "source": {"path": "Ziptide/Assets/Ziptide/Editor/Patching/RillLineAuthor.cs", "sha256": "<hex>"},
  "lines": [
    {"id": "dock_loader_greet_02", "speaker": "DOCK_LOADER", "chars": 0, "words": 0, "captionCards": 0,
     "hasVo": false, "voSeconds": null, "triggerReachable": true, "cooldownSeconds": 0,
     "duringPhysicalWork": true, "interruptible": true, "repeatsSharingFirstThreeWords": 0}
  ],
  "checks": {"captionCardsMax": 2, "captionCharsPerLine": 38},
  "model_review": {"ref": "see X8"}
}
```

Structural checks a gate can run: caption fit (two cards of 2 × 38 characters, from
`RILL_PROFOUND_LINES.md` §1.6), trigger reachability, cooldowns, every line has a caption twin, lines
spoken during physical work are interruptible, repeated openings across a speaker's lines. Naturalness
itself (subtext, rhythm, "reading lines in a play") is **not measurable here**; a model review may
suggest rewrites (X8) but never passes a line. **Producer:** cloud Claude (static parse, Python).
**Verifier:** the quality gate. **Terry judges:** every line by ear, in the headset, in context.
**Failure modes:** counting short lines as natural (short is not natural); a model "improving" lines
toward its own style (M27 self-enhancement): keep model suggestions out of the source file until Terry
reads them.

### X5. Music provenance — extend `third_party_manifest.json`

**Plugs into:** the existing licensing manifest and `tools/third_party_license_gate.py`, which already
carries `ai-generated-art`. Add category `music` and these fields per track entry:

```jsonc
{
  "id": "music-w001-relay-motif-v1",
  "category": "music",
  "madeBy": "terry",                       // "terry" | "agent"
  "agent": null,                           // when madeBy == "agent": {"name": "...", "tool": "...", "toolVersion": "...", "session": "..."}
  "repositoryPath": "Ziptide/Assets/Ziptide/Audio/Music/w001_relay_motif_v1.ogg",
  "sha256": "<hex>",
  "instrumentalOnly": true,                // the rule: no vocals, no hums, no wordless singing
  "instrumentalVerifiedBy": "Terry",       // a person, never a tool
  "c2paSidecar": "…/w001_relay_motif_v1.c2pa.json",   // optional; digitalSourceType per M22/M23
  "terryPolishStatus": "untouched",        // "untouched" | "in_progress" | "final"
  "distributionStatus": "hold-verification"
}
```

Gate rules [REC]: every audio file under the music folder has an entry; `madeBy` is required;
`madeBy: "agent"` requires `agent.tool` and can never be `approved` for distribution until
`instrumentalVerifiedBy` names Terry; a `c2paSidecar`, where present, uses `trainedAlgorithmicMedia`
for generated tracks and `humanEdits` once Terry reworks one (M23). A `--list-music` command prints
every track grouped by `madeBy` and `terryPolishStatus`, which is the "pull up all music and perfect it"
view Terry asked for. **Producer:** whichever agent adds a track writes its entry in the same commit;
Terry's tracks get entries from Terry or the agent committing them for him. **Verifier:** the existing
license gate, extended. **Terry judges:** the music itself, and that it has no voice in it. **Failure
modes:** tracks added outside the music folder (scan all `AudioClip` importers tagged as music, not
one folder); recipe fields leaking prompts with personal data (M23 warns; keep prompts out of the
public manifest).

### X6. Character performance — fields on the creature and companion templates

**Plugs into:** the `.Movement` and `.Follow` / `.Interact` test categories as `hero.*` properties
(the templates' existing mechanism), plus Forge V LS-3's RILL blocking tests.

```json
"hero.performance": {
  "blinkIntervalSecondsP5": 0.0, "blinkIntervalSecondsP95": 0.0,
  "gazeTargetSwitchesPerMinute": 0.0, "lookAtPlayerShare": 0.0,
  "idleVariantsSeen": 0, "sameIdleRepeatMax": 0,
  "lookAtInsideComfortBubbleFrames": 0, "behindHeadFrames": 0,
  "visemeCoverageRatio": 0.0, "lipSyncOffsetMsP95": 0.0
}
```

The comfort-bubble and behind-head counts come straight from Forge V LS-3 (0.6 m bubble, never behind
the head). The rest are measured, not judged: they show that blinking, gaze and idle variety *exist and
vary*. Target ranges belong to Research 4 and stay provisional. **Producer:** PlayMode fixtures in the
editor checkout. **Verifier:** hero evidence checker. **Terry judges:** presence ("does it feel alive"),
the companion template's existing headset verdict. **Failure modes:** passing numbers on a lifeless
character (SpikeStalker v01: tests passed, headset rejected).

### X7. Attachment persistence — GV scenarios for Research 8

| Scenario | Question | Kinds |
|---|---|---|
| `GV-MARK-01` | Re-applying marks is a no-op; save → load → apply gives the same marks | measured_editmode |
| `GV-MARK-02` | A hand-placed keepsake is at the same marker within 1 mm after travel away and back | measured_playmode |
| `GV-SOUV-01` | A souvenir dropped in another world is re-granted at the cargo hatch, never duplicated (uses `ResourceConservation`) | measured_editmode, measured_playmode |
| `GV-SOUV-02` | Shelf mounts survive save/load and travel | measured_playmode |

Add `CVG-SOUVENIR-LOSS` to `campaign_verification_gaps.json` once A4 exists. **Producer:** the lane
that builds A1/A4. **Verifier:** existing gate. **Terry judges:** that it feels like his shelf.

### X8. Model review — a new evidence kind with a low ceiling

**Plugs into:** the lesson contract's evidence kinds and the quality envelope's methods, as
`model_review`, tier `static` (rank 0), confidence ceiling **low** (the same ceiling the lesson
contract gives relayed reports).

```jsonc
"model_review": {
  "model": "<name and version>", "producerModel": "<model that made the asset>",
  "promptSha256": "<hex>", "inputs": [{"path": "…", "sha256": "<hex>"}],
  "mode": "pairwise",                      // pairwise only for images (M28)
  "orderSwapped": true, "runs": 2, "runsAgree": true,
  "question": "Which capture is closer to the keeper's silhouette and palette?",
  "answer": "B", "rationale": "…",
  "forbiddenQuestions": ["count", "intersection", "score_1_to_10"],
  "claims_not_covered": ["rendered", "real_headset", "human_visual"]
}
```

Rules: pairwise only (M28); both orders, two runs, disagreement = no finding (M27 position bias); the
judging model differs from the producing model (M27 self-enhancement); no counting or geometry
questions (M29); never closes a requirement. Track agreement with Terry over time and report it, which
is Amershi G2 (tell the user how often the system is wrong, M34). **Producer:** any agent. **Verifier:**
envelope check refuses `model_review` claiming anything above `static`. **Terry judges:** everything the
review touched. **Failure modes:** reviews pasted as verdicts in chat (only the envelope counts);
rationale that sounds confident and is wrong (M28 hallucination).

### X9. Arm fatigue — `human_scale.sustained_raise` (reported)

**Plugs into:** Pilot 27 human-scale section, fed by headset pose telemetry (the `ZIPTIDE: QTICK`
contract Pilot 27 wrote).

```json
"sustained_raise": {"interaction": "w001_relay_panel", "handAboveShoulderSecondsMax": 0.0,
                    "handAboveHeartSecondsTotal": 0.0, "consecutiveReachesOver0_9m": 0,
                    "source": "headset_telemetry", "profile": "average_adult"}
```

Reported only: M20 gives direction (chest level, avoid above heart), not seconds; M21's metric needs
the full biomechanical model, which is more than a gate should carry [INF]. A static pre-check is
possible today: any repeated interaction whose control sits above shoulder height for the
`child` and `short_adult` profiles is a `minor` finding. **Terry judges:** comfort over a full session.

### Cost of the extensions [INF]

| Extension | Build effort | Runtime cost | Measure |
|---|---|---|---|
| X1 | Medium: capture runner + gate subcommand + calibration | None in the shipped game (capture is a dev build path) | Capture time per view in batch mode |
| X2 | Low: histograms in Python | None | — |
| X3 | Medium: one fixture per moment | One log line per phase in dev builds | `ZIPTIDE: MOMENT` count per run |
| X4 | Low: static parse | None | — |
| X5 | Low: manifest fields + gate rules | None | — |
| X6 | Medium: fixtures per character | Dev-build telemetry only | — |
| X7 | Low: four fixtures | None | — |
| X8 | Low: envelope rules | None | — |
| X9 | Low once QTICK exists | Telemetry in dev builds | — |

---

## 5. The multi-agent workflow, with handoff points

Lanes come from `CLAUDE.md` (agents, folders and branches) and `GEMINI.md` (eyes and red-team).

| Who | Folder / reach | Owns | Never |
|---|---|---|---|
| **Terry** | Headset, PC | Decisions, headset verdicts, approving references and keepers, music, merges | — |
| **PC Claude Code** | `C:\Ziptide`, the Unity editor (via `unity-mcp`) | C# changes, patchers, editor captures, headless builds, local APK | Editing another agent's folder |
| **GPT** | Its worktree (e.g. `C:\Ziptide-gpt`), `gpt/<topic>` | Game Forge V2 (30 categories, route cards W001/W002), `lessons.json`, `project_context.py`, the spatial/quality exporters and build provenance hooks (Pilot 26 §4) | Pushing to `main`; Unity editor only if Terry hands it over (`CLAUDE.md`) |
| **Gemini** | `C:\Ziptide-review`, `gemini/<topic>` | Reviewing MP4s, screenshots and profiler captures; current SDK checks; findings JSON with an `acceptance` check | Opening Unity; committing outside its branch |
| **Cloud Claude** | GitHub branches and PRs only | Research, contracts, Python gates and their tests, docs | Running Unity or a headset; claiming headset proof |

**The loop (one feature, end to end):**

| # | Handoff | From → to | Artifact that crosses | Check before accepting |
|---|---|---|---|---|
| H1 | Brief | Terry → lane owner | Task with acceptance and required evidence tier | Lessons searched first (`forge_lessons_gate.py applicable`) |
| H2 | Contract | Cloud Claude → GPT / PC Claude | PR adding fields or scenarios (X1–X9), gate tests green in CI | GPT confirms field names against its local framework (no competing framework) |
| H3 | Build | GPT or PC Claude Code → evidence inbox | Code on a branch; exporter output; fingerprint | `forge_provenance_gate.py fingerprint`; dirty tree named |
| H4 | Evidence | Producer → gate | Stamped results (`stamp --tier … --claim …`) | `verify --strict`; producer ≠ verifier (M31) |
| H5 | Device run | Terry → Gemini | APK hash, MP4s and screenshots from `quest_capture.ps1`, logcat | Captures stamped with `--apk` |
| H6 | Review | Gemini → Terry → builder | `findings/<date>-<topic>.json`, each finding with `acceptance` | Each finding names a test, log tag or headset check |
| H7 | Verdict | Terry → acceptance record | `acceptance` block: who, when, which complaints, which build | Only this closes a headset complaint |
| H8 | Learning | Any agent → lessons inbox → GPT | 1–5 lessons per attempt; recurring defects promoted to checks | Lesson gate (`check`, `promote`) |

**Failure modes this loop guards against (from M32's three groups):**

- *System design:* two agents editing one owner. Guard: one owner per file; claims for shared files
  (`ZiptideConstants.cs`, `ZiptideFlags.cs`, `WorldPackDefinition.cs`).
- *Inter-agent misalignment:* a contract written without seeing GPT's framework (Forge V2's own status
  line admits this). Guard: H2 needs GPT's confirmation before H3.
- *Task verification:* tests that prove something other than the claim (Pilot 25 pattern P3). Guard:
  tiers, claims named in stamps, the circuit breaker (3 CI reds on one task → stop and escalate).

---

## 6. What Terry must still judge (no metric substitutes)

Look (keeper, likeness, art consistency), motion and presence of every character, whether a moment
landed, every line of dialogue by ear, all music (and that it is instrumental), comfort over a full
session, scale in the headset, and the approval of every new regression reference. The extensions make
these judgements **faster and better aimed** (FLIP maps point at where to look; Gemini's timestamps
point at when), not optional.

## 7. Roadmap [REC]

1. **X5** (music labels) and **X8** (model-review ceiling): docs and Python only, no Unity; cloud Claude.
2. **X4** static dialogue checks: Python over `RillLineAuthor.cs` and bark tables.
3. **X1** on one world: 10 W001 views, editor captures by PC Claude Code, FLIP calibration with Terry's
   calls on the first 20 diffs.
4. **X7** with Research 8's A4/A1, **X3** with the first staged moment, **X6** with the first Research 4
   character, **X2** after X1 is stable, **X9** once `QTICK` telemetry exists.

## 8. Handoffs

**For GPT (copy-ready):** Pilot 61 Research 9 proposes nine extensions to existing contracts (no new
framework): X1 `appearance.visual_regression` (FLIP, Terry-approved references), X2
`appearance.art_consistency` (reported), X3 `GV-MOMENT-*` scenarios, X4 `dialogue_lines` export
section, X5 `music` category in `third_party_manifest.json` with `madeBy` terry/agent, X6
`hero.performance` properties, X7 `GV-MARK-*`/`GV-SOUV-*` scenarios, X8 `model_review` evidence kind
capped at tier `static`, X9 `human_scale.sustained_raise`. Please confirm: (1) whether any of your 30
(or 31) Forge V2 categories already measure any of these, and under which names; (2) the category
count; (3) whether your exporter can freeze time, seeds, particles and TAA for captures; (4) whether
you or PC Claude Code produce editor evidence, given `CLAUDE.md` says the editor is PC Claude Code's.

**For PC Claude Code:** first deliverable is the X1 capture runner for 10 W001 contact-sheet views with
the freeze settings above, writing PNGs and a `visual_regression` section; no thresholds until Terry
calibrates.

**For cloud Claude:** X5 and X8 gate rules and tests; then `forge_quality_gate.py visual-diff` (pending
Terry's OK to add the FLIP reference implementation as a dependency).

## 9. Unresolved decisions for Terry

1. Approve FLIP as the regression metric, and adding NVIDIA's reference implementation as a Python
   dependency for the gate.
2. Who produces editor evidence: PC Claude Code (per `CLAUDE.md`) or GPT in its own worktree (as the
   Pilot 26–27 exporter docs assume).
3. The first capture set: which 10 W001 views.
4. Music: confirm the `madeBy` / `terryPolishStatus` fields and that agent-made tracks stay
   `hold-verification` until you listen.
5. Whether model reviews (X8) are wanted at all, given their low ceiling.
6. Forge V2 category count: 30 or 31.
