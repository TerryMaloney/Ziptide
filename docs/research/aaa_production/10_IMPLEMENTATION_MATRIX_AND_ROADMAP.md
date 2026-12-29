# 10 · Ranked implementation matrix and roadmap

**Pilot 61 synthesis.** One ranked list across all nine research sections, a phased roadmap, and the
full decision list. Each row points to the section that holds the evidence and the detail; this file
adds the cross-section ranking only. Living-world items from PR #131 (`living_world/08`) are not
re-ranked here; where a row depends on one, it says so.

All ranks are **[REC]**, built from **[INF]** cost classes. No cost below was measured on a Quest 3S.
"Runtime" means frame, memory or voice cost on device; "Build" means team effort. L / M / H are
relative classes with the reason given in the source section.

---

## 1. How the ranking works

- **Perceived value** asks: will a first-time player notice within the first hour, and does it read as
  "expensive" or "alive" rather than merely correct? Evidence strength raises a row; testimony alone
  ranks below measured studies at equal cost.
- **Cost** adds build effort and runtime cost, and counts dependencies (a row that unlocks ten others
  ranks up).
- **Lane** follows `CLAUDE.md`: **PC** = Claude Code with the Unity editor (`C:\Ziptide`); **GPT** = GPT
  in its worktree; **Cloud** = cloud Claude (docs, Python, data, PRs); **Story** = story lane; **Terry**
  = decides or verifies on the headset.
- **Gate** = must happen first. **T#** = a Terry decision from §4.

---

## 2. The matrix (top 40)

| # | Item | Perceived payoff | Build | Runtime | Evidence | Detail | Lane | Gate |
|---|---|---|---|---|---|---|---|---|
| 1 | **Quest 3S measurement baseline (MP-1)**: fixed stand, scripted test route (test builds only), OVR Metrics CSV, RenderDoc, ABABAB runs | None directly; makes every later choice honest | L | none | FACT-DOC Q-set | 02 §32 | PC + Terry | T1 frame target |
| 2 | **Bake W001/W002 lighting with probe groups** in the scene patchers | The whole scene stops looking like a level editor | M | L (lowers real-time light cost) | DEV V4 V5, PRESS V11 V31 | 01 #1 | PC | T3 |
| 3 | **`Ziptide/Surface` house shader**: multiview, SRP Batcher, FP16, motion-vector pass, world state as global uniforms | Consistent materials; protects every later effect | M | negative to L | FACT-DOC Q2 Q3 Q25 Q28 | 02 §2, §27 | PC | 1 |
| 4 | **One key light per space; baked fills; light the path one step brighter** | Mood and wayfinding without markers | L | L | DEV V37 V38 V4 | 01 #2, #6 | PC | 2 |
| 5 | **Grounding**: baked AO footprints, vertex AO at bases, blob shadows on movers | Nothing floats; presence | L | L | STUDY V40 V41 | 01 #3, 02 §5 | PC | 2 |
| 6 | **Box-projected probe specular with specular occlusion** | Wet steel, brass and glass read as real | L | L–M | DEV V4 V5 G59 | 01 #4 | PC | 2, 3 |
| 7 | **Analytic height fog as a scale tool**, landmarks in haze | City feels huge; cistern feels bottomless | L | very L | STUDY V43, DEV Q10 | 01 #5, 02 §11 | PC | 3 |
| 8 | **Trim sheets with packed masks + ASTC block size per texture class** | Even detail; sharpness where it counts | M | negative | FACT-DOC Q4 Q5, DEV Q31 | 02 §8, §22 | PC + GPT (art) | 3 |
| 9 | **Overdraw and alpha rules** (queue order, model instead of cut-out, no URP soft particles or Decal Projector) | Stable frame; no silent depth texture | L | negative | FACT-DOC Q2 Q34 G38 | 02 §28 | PC + all | — |
| 10 | **Sound leads, motion confirms**: every story beat gets two channels and a designed recovery | Players see what matters without losing control | L | L | STUDY C1 C5 C7 | 03 §1–3 | Story + PC | — |
| 11 | **Dialogue timing in line data** (gap and overlap fields), fragments and subtext; rewrite the dock loader and Dockmaster lines with 05's checklist | People sound like people, not a play | L | none | STUDY D1 D2, DEV D-set | 05 §2–5, §9 | GPT + Story | GPT's real lines |
| 12 | **Contingent glance + 1–3 s hold + look away; breathing and weight shift** on hero NPC and workers | NPCs feel present and polite, not staring | L | L | STUDY P1 P6 P10, N14 | 04 §3, §4.2 | PC | T5 |
| 13 | **Hands stop at surfaces**, with a faint ghost past a threshold | Body ownership; the world feels solid | M | L | STUDY F3 F4 F5 | 07 §1.2, §4.7 | PC | T6 |
| 14 | **Valve and lever resistance recipe**: hand held back + rising vibration frequency | Repairs feel physical | M | L | STUDY F3, FACT-DOC F6 F7 | 07 §4.3 | PC | 13 |
| 15 | **Chamfers, wear by use and seam bands** at the 2–20 cm scale (Quest 3S ≈ 20 ppd) | Props look machined and used, not boxy | M | L | FACT-DOC V46, DEV V34 V18 V36 | 01 #7–9, #19 | GPT (art) + PC | Blender export check |
| 16 | **Moment TC-01 First Breath on the Quay** (the Constitution's W001 arrival Awe Node) | The first "wow" | L | L | 03 evidence | 03 TC-01 | PC + Story | Forge V LS-2, 2, 7 |
| 17 | **Moment DC-01 The Late Drip** (pilot for the sound-lead pattern) | Scale and dread from one droplet | L | L | 03 evidence | 03 DC-01 | PC | W002 hall reverb zone |
| 18 | **Five mixer snapshots carry dynamic range**; weapon sidechain; no auto-HDR system | Loud moments land; quiet ones breathe | L | L | DEV A5 A7 | 06 §1.1, §8.1 | PC (audio) | T7 |
| 19 | **Machine personality**: one signature rhythm per Toxic City zone; startup/idle/stress/failure grammar | The city works; navigation by ear | M | L–M (voices) | DEV A-set | 06 §4–5 | PC (audio) + Terry | voice cap T7 |
| 20 | **RILL's chime that completes as memory states advance** (Dormant → Integrated), non-vocal | A companion that grows without explaining | L | L | REC on canon | 06 §3.3 | PC (audio) | RillLineAuthor states |
| 21 | **Emissive practicals with a 2–3 warmth hierarchy; the relay strobe the only red** | Night life and depth for almost nothing | L | L | DEV G22, V31 | 01 #10 | PC | 2 |
| 22 | **Juice tied to success**: feedback on hits, repairs and pickups, never noise alone; audio and haptics within ~50 ms | Rewards feel earned | L | L | STUDY F31, F29 | 07 §1.11, §4.8 | PC | — |
| 23 | **Arc Caster feel**: audible hop count (one rising tick per chain jump), diegetic charge light, vent gesture | The signature tool feels premium | M | L | REC on A/F evidence | 06 §6.2, 07 §4.1, 01 #24 | PC | PR #106 merged |
| 24 | **Water flow maps + baked shoreline + tide** | The canals become the signature surface | M | L–M (+2 fetch, ~21 ALU per Valve) | DEV Q9 | 02 §15 | PC | 3 |
| 25 | **Wet surfaces tied to LS-5 wetness** | Rain-slick quays; dripping cistern | M | L–M | STUDY Q33 | 02 §14, 01 #18 | PC | 3, Forge V LS-5 |
| 26 | **Interior mapping upgrade** (atlas, mid-plane, lit-window ratio follows the relay) | City scale and the outage story through windows | L | L | DEV/STUDY Q46 G50 | 02 §10, 01 #25 | PC | shader exists |
| 27 | **Frame–subject–landmark composition** at every arrival; frames double as occluders | Postcard moments without the camera | L | lowers | DEV V38 V30 | 01 #13, #44 | GPT (levels) | — |
| 28 | **Metric scale lint** (doors, rails, steps, eye height) + scale anchors beside giant things | The body believes the space | L | none | STUDY V44 | 01 #14–15, 09 X9 | Cloud (Python) + PC | Pilot 27 human-scale |
| 29 | **Souvenir shelf** (A4) + **cockpit trinket** (A3) + **keep everything the player built** | "My ship, my story" | L–M | L | STUDY L1 | 08 A3, A4 | PC + Cloud | T10 |
| 30 | **RILL relationship lines keyed to existing flags** (A5, ~9 lines) | A companion who noticed what you did | L | none | DEV/STUDY L-set | 08 A5 | Story + Terry | T10 |
| 31 | **Moments TC-06 Hold Still, TC-04 Shutters, SP-06 Ship Night, SP-02 Debris Shell Hush** | Mystery, anticipation, a peak-end for the hour | L–M | L | 03 evidence | 03 §8 ranks 3–7 | PC + Story | 16, 17 |
| 32 | **W002 darkness with one hero light** (headlamp as the only shadowed light) + directional lightmaps in W002 only | Real tension and wonder in the dark | M | M | DEV V3 V4, FACT-DOC Q37 | 01 #22, 02 §3 | PC | 2, T3 |
| 33 | **Scrapper cockpit as a hero interior** + space vista as far meshes through a frame | Every trip feels expensive | M | M | DEV V13, G67 | 01 #40–41, 02 §30 | GPT (art) + PC | T4 |
| 34 | **Weight lag on held salvage and two-hand objects** (start small) | Weight without haptic gloves | M | L | STUDY F2 | 07 §1.3 | PC | T6 |
| 35 | **Synthetic voice direction recipe** + spatial dialogue mix (no cone attenuation, little late reverb) | Lines sit in the world and stay clear | L | L | FACT-DOC D17–D21, DEV D24, STUDY D29 | 05 §7–8 | GPT/Cloud (batch) + Terry | T12 |
| 36 | **Forge V2 X5 music provenance + X8 model-review ceiling** | Protects Terry's music lane and the evidence bar | L | none | FACT-DOC M-set | 09 X5, X8 | Cloud | — |
| 37 | **Forge V2 X4 dialogue static checks** (caption fit, cooldowns, reachable triggers) | Fewer broken or repeating lines | L | none | REC | 09 X4 | Cloud | 11 |
| 38 | **Forge V2 X1 FLIP screenshot regression** on 10 frozen W001 views, calibrated on Terry's first 20 calls | Catches visual regressions agents can't see | M | none (CI/editor) | STUDY M-set (FLIP) | 09 X1 | PC (captures) + Cloud | 2, 3 |
| 39 | **Cinematic moment evidence (X3) and character performance evidence (X6)** | Moments proven to fire without taking control | M | none | REC | 09 X3, X6 | Cloud + PC | 16, 12 |
| 40 | **SpaceWarp per heavy zone**, only if artefacts pass | Large headroom, if it works | H | integration-heavy | FACT-DOC Q27 Q28 G8 | 02 §26 | PC | 1, 3 |

Rows 41+ (the rest of 01's ranked 50, 02's ranked 30, 03's 20 moments, 04's 11 techniques, 07's
tuning table and 08's systems) keep the order their own documents give.

### What not to spend on now [REC]

- Photoreal faces, lip sync, ARKit blendshape sets, performance capture (04 §3; canon already rejects them).
- Real-time cascaded shadows beyond one tested key light; post-processing; HDR; URP soft particles; the
  URP Decal Projector; the GPU Resident Drawer on 6000.2 (02).
- Automatic HDR audio mixing systems; head-locked music for wonder beats (06 §1.1, §10).
- Fine microdetail the 3S can't resolve; parallax occlusion mapping beyond 1–3 hero quads (01 #19, 02 §9).
- Any metric presented as a substitute for Terry's headset verdict (09 §6).
- Runtime generative AI for NPC speech (PR #131, unchanged).

---

## 3. Roadmap [REC]

Phases are ordered by dependency, not dates. Each phase ends with Terry's headset pass.

**Phase 0 — no Unity, can start now (Cloud, GPT, Story)**
1. GPT pushes its dock loader and Dockmaster lines to a `gpt/` branch; rewrite them with 05 §2, §5, §9
   and add gap/overlap fields (row 11).
2. Forge V2 X5 (music labels in `third_party_manifest.json`) and X8 (model-review ceiling) (row 36).
3. X4 dialogue static checks over `RillLineAuthor.cs` and bark tables (row 37).
4. Add a `moments` list to GPT's W001/W002 route cards naming the 20 moment ids at their route positions
   (03 §9).
5. Story lane reviews draft RILL/Cal/Dockmaster lines in 03 §4, 05 §5 and 08 A5.
6. Terry decides T1–T4 (frame target, choir references, bake ownership and shadow, planet size).

**Phase 1 — the foundation (PC lane, measured)**
MP-1 baseline (1) → `Ziptide/Surface` (3) → light bake with probes (2) → key light, grounding, probe
specular, emissive hierarchy (4, 5, 6, 21) → height fog (7) → trim sheets and ASTC table (8) → overdraw
rules enforced (9). Re-measure with MP-1 after each step.

**Phase 2 — Toxic City's first hour feels authored**
Chamfer/wear/seam pass on near-field kit (15); interior mapping hook (26); water flow and wetness (24,
25); composition at arrivals (27); scale lint (28). Moments TC-01, TC-06, TC-04 (16, 31). Mixer
snapshots, zone machine rhythms, relay sound (18, 19). Dockmaster and workers with the gaze/breath layers
(12); rewritten barks voiced with the 05 recipe (11, 35). Hands stop at surfaces; valve resistance;
juice rules; Arc Caster feel (13, 14, 22, 23).

**Phase 3 — Dry Cistern, the ship and attachment**
W002 darkness with one hero light and directional lightmaps (32); DC-01, DC-03, DC-04. Scrapper cockpit
and space vistas (33); SP-06, SP-02. RILL chime states (20) and A5 lines (30). Souvenir shelf and
cockpit trinket (29). Weight lag trial (34).

**Phase 4 — the safety net scales up**
X1 FLIP regression on W001 (38), then X3 and X6 as moments and characters land (39), X7 persistence
checks with the souvenir shelf, X2 art consistency once X1 is stable, X9 arm fatigue once telemetry
exists. SpaceWarp evaluation (40) only after the frame budget is known.

---

## 4. Full decision list for Terry

| # | Decision | Options | Recommendation | Detail |
|---|---|---|---|---|
| T1 | Frame target | 72 Hz (Constitution Law 2, Forge V) / 90 Hz (Dec 11 budget work, PR #131) | Pick one; update the budget doc to match | 03 §7, #131 |
| T2 | Vocal music in agent-facing docs | Keep / strike the choir in the score genome, PR #130's brief and `ADAPTIVE_AUDIO.md` stem C | Strike for agents; your own tracks stay yours | 06 §10 |
| T3 | Light bake owner; real-time shadow | PC lane or agent patchers; one shadowed key light or blob only | PC lane; A/B one shadow on W001 | 01 §7 |
| T4 | Giant planet over W001 | Dim ≈12° growing across Chapter 2 / half the sky | Canon call | 01 §7 |
| T5 | Upper-body rig for hero NPC and workers | Allow / keep the rejection | Allow for those two tiers | 04 §8 |
| T6 | Hands at surfaces; weight lag; belt return | Stop / pass through; on / off; return / stay | Stop, on (small), return | 07 §7 |
| T7 | Loudness; voice cap | −16 / −18 ±2 LUFS; 8/12 or 24/16 voices | Test both loudness levels; measure the cap | 06 §10 |
| T8 | Editor evidence producer; Forge category count | PC Claude Code / GPT worktree; 30 / 31 | PC Claude Code; GPT confirms the list | 09 §9 |
| T9 | Moment wrapper scope; creature stand-ins | Staged events only / also acts and NPC responses | Wrap all three; ecology lane signs off stand-ins | 03 §7 |
| T10 | Attachment additions | `placedKeepsakes` save field, two mark kinds, nine RILL lines | Read the lines; gameplay lane signs off the field | 08 §5 |
| T11 | Glyph plate plays the missing beat once in W002 | Keep / cut | Your call | 06 §4.2 |
| T12 | Synthetic voice vendor, licence, RILL VO casting; `voSource` label | — | Your call; label every clip | 05 §10 |
| T13 | Arc Caster reload | Vent gesture / cooldown only | One-gesture vent, tested under pressure | 07 §7 |
| T14 | Head-locked music | Keep 2D for the slice / world-anchored bed for wonder beats | Keep 2D; test a world-anchored bed | 06 §10 |
| T15 | Carried from PR #131 | Toxic City revisits; shift phases; first-hour work-order choices; Unity 6000.3 | Unchanged | #131 README §3 |
