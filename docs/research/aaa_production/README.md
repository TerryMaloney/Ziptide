# ZIPTIDE · AAA-feel production on Quest 3S (Pilot 61 research)

**Status:** RESEARCH ONLY, 2026-12-29. No code, scene, prefab, asset or Unity project changes. Nothing
here is authorised to build until Terry sequences it, and several items wait on his decisions (§4).
**Requested by:** Terry, relaying GPT's *Pilot 61: Advanced Cinematic VR Production Research*.
**Stacked on PR #131** (`claude/living-world-research`, `docs/research/living_world/`). This pack does
not repeat it: where #131 already covers a topic, these documents cite it (for example
`living_world/03 §5.1 [G16]`) and go further. #131's source IDs (N, G, E, O) are reused as is.
**Platform assumed:** Unity 6000.2.9f1, URP 17.2, OpenXR, XRI 3.2.1, standalone Meta Quest 3S.

---

## 1. The central question, answered in one page

*How can a tiny human-led team using several AI agents make a standalone VR game that players read as a
polished AAA production?*

Players judge "expensive" from a short list of things they can feel, and most of them cost authoring
discipline rather than frame time. The evidence across all nine sections points to the same pattern:
**spend on light, contact, timing and response; refuse to spend on raw detail, faces and simulation.**

1. **Light decides how good it looks, and ZIPTIDE has no baked light yet.** The repo's scene patchers
   bake no lightmaps, probes or reflection probes (01 §1). Lighting, not texture count, was the visible
   gap between Metro Awakening on Quest 3 and PS VR2 [V11]; new lighting defined Metroid Prime
   Remastered [V31]. Bake W001/W002 with probes, one key light per space, grounded contact shadows and
   box-projected probe specular. That costs authoring time, not frame time (01 ranks 1–5).
2. **One house shader and a handful of rules protect the frame budget.** A single multiview,
   SRP-Batcher, half-precision `Ziptide/Surface` family with world-state as global uniforms; trim sheets
   with packed masks; an ASTC block size per texture class; analytic height fog; and an overdraw rule
   set (02 §33 ranks 1–5). Several URP conveniences silently switch the depth texture back on (soft
   particles, the Decal Projector) and alpha test is not free on Adreno, so decals, steam and fades need
   mesh or custom versions [Q34, G38, Q2]. The GPU Resident Drawer is not an option on 6000.2 Forward
   [G30, Q23]. Quest 3S shows about 20 pixels per degree [V46], so detail below a few millimetres turns
   to shimmer: put the effort into 2–20 cm features, chamfers, wear and seams instead.
3. **Cinema without the camera: sound turns the head, motion confirms, and every beat can be missed.**
   Forced rotation scored worst of eight guidance methods [C5]; audio plus a moving cue brought 7 of 7
   viewers to a target, motion alone missed 2 of 7 [C1]; about half of observers miss an unexpected
   event they are not watching for [C7]. So every story moment has two channels, a recovery, a cap of
   about 45 seconds, and can be walked away from (03). Twenty original moments are designed.
4. **Characters and dialogue live on timing, not polygons.** Contingent glances held 1–3 s, then a
   deliberate look-away, breathing and weight shift, and one gesture on the stressed word (04 §3) beat a
   face budget; random gaze on a realistic avatar scored worst of all [P1]. The "play reading" sound is
   mostly turn-taking: real replies start about 200 ms after a question, long gaps mean reluctance,
   overlaps are common [D1, D2]. Lines that state what both speakers know, in full sentences, with the
   speaker standing still, read as a script. Store gap and overlap timing in the line data, write
   fragments and subtext, and time lines to work beats (05).
5. **Feel and ownership come from response and from never undoing the player's work.** Hands that stop
   at surfaces [F3, F5], hand lag up to about 20 cm read as weight [F2], resistance from held-back hands
   plus rising vibration [F3], and juice that follows success rather than noise [F31] (07). The IKEA
   effect vanishes if the build is taken apart [L1]; keep everything the player
   built, placed or repaired, and let them carry keepsakes home by hand (08). Most of that plumbing
   already exists in the repo.

**And for the team itself:** extend Game Forge V2 with nine new evidence kinds rather than a new
framework (09). Screenshot regression with NVIDIA's FLIP on frozen views, calibrated against Terry's own
calls; model reviews only pairwise and never for counting or geometry; music and voice provenance
labels. No metric replaces Terry's headset verdict.

---

## 2. Documents

| File | Section | What's in it |
|---|---|---|
| `01_WHY_GAMES_LOOK_EXPENSIVE.md` | R1 | 13 games studied; 12 cross-cutting principles; 18 "reads as cheap" tells; **the ranked 50**; top-10 before/after for Toxic City and Dry Cistern |
| `02_ADVANCED_QUEST_GRAPHICS.md` | R2 | 31 techniques, each with URP implementation, shader sketch, cost (cited or "measure"), stereo notes, limits and on-device check; one A/B measurement protocol (MP-1); ranked 30 |
| `03_CINEMATIC_VR_DIRECTION.md` | R3 | 13 principles; attention toolkit; 7 missed-event recovery patterns; **20 original playable moments** (8 Toxic City, 6 Dry Cistern, 6 ship/space); `CinematicMomentDefinition` wrapping Forge V staged events |
| `04_BELIEVABLE_CHARACTERS.md` | R4 | Gaze, saccade, blink, listening, posture, gesture, face, IK, secondary and crowd evidence; a layered **performance architecture** for hero NPCs, workers, crowds, RILL and creatures; Blender rig/export rules; budgets with tests |
| `05_DIALOGUE_AND_PERFORMANCE_BIBLE.md` | R5 | Diagnosis; 14 writing rules; voice sheets; **16 weak-vs-improved pairs**; work-while-talking patterns; synthetic-voice direction recipe; spatial dialogue mix; review checklist |
| `06_CINEMATIC_AUDIO.md` | R6 | Dynamic range, loudness, acoustic scale, machine personality, impacts, occlusion, reverb cost, transitions, silence, fatigue; **original sound identity** for ships, gates, RILL, districts, machinery, combat and discovery; maker-labelled music slots |
| `07_VR_GAME_FEEL.md` | R7 | Grabbing, hands, weight, resistance, haptics, weapons, climbing, vehicles, controls, inventory, rewards; **20-row tuning table** (cited values or "find by test"); test methods; Arc Caster, zipline, valves, skiff, belt |
| `08_PLAYER_ATTACHMENT.md` | R8 | Ownership, VR embodiment, home and ship, companions, revisits; seven attachment systems that extend existing owners (marks, `NpcFacts`, cosmetic locker, trophy shelf, RILL flags) |
| `09_AI_PRODUCTION.md` | R9 | Image metrics, regression, gameplay agents, spatial checks, provenance, style consistency, model judges, multi-agent work; **nine Game Forge V2 extensions (X1–X9)**; the agent workflow with handoff points |
| `10_IMPLEMENTATION_MATRIX_AND_ROADMAP.md` | — | **The ranked cross-section implementation matrix** and a phased roadmap |
| `GPT_HANDOFF.md` / `CLAUDE_HANDOFF.md` | — | Short versions for GPT's worktree and for the PC Claude Code (Unity) lane |
| `sources/SOURCES_*.md` | — | **322 new sources** with links and evidence classes: V 48, Q 52, C 34, P 40, D 29, A 30, F 31, L 24, M 34 |

**Evidence labels:** [FACT-DOC] official documentation · [DEV] developer testimony · [STUDY] academic or
measured · [PRESS] journalism or analysis · [INF] this research's inference · [REC] recommendation.
**No benchmark in this pack was produced for ZIPTIDE, and no ZIPTIDE build was measured.** Every figure
is quoted from its source with its hardware; where no source gives a Quest cost the text says "no
published figure" and gives a way to measure it (02 §32 MP-1 is the shared recipe).

**How sources were gathered.** Six research passes on 2026-12-29 opened pages with a web fetch tool and
paraphrased what each said. Entries marked "abstract only", "session description only" or
"search-confirmed" (about 30) were not read in full and are leaned on lightly. Links were checked when
fetched; this container's shell could not re-check them afterwards, so a few may have moved.

---

## 3. Canon kept

- Story Bible v2 and the W001/W002 docs. Nothing here explains the relay's wrong handshake, the relay's
  true nature, Vex Bootstrapper, Cal's identity, the Trojan Project or the Foundry; the waker log and the
  Choir's notebook stay untranslated. Lines and sounds may *notice*; they never *explain*.
- All-ages, non-lethal tone (stun and disable, never kill; no corpses).
- The freedom contract (`FORGE_V_LIVING_STAGE.md` §0): no moment takes the camera, locomotion or input.
  The Cinematic Presence Constitution's laws and Forge IV's rules are cited where moments use them (03 §0).
- Ownership follows Forge V §8 and `CLAUDE.md` lanes; every proposal extends an existing owner (marks,
  world states, `NpcFacts`, cosmetic locker, Forge V2 evidence) rather than adding a parallel system.
- **Music:** instrumental only, no vocals or musical vocalisations; every track labelled Terry-made or
  agent-made (Terry, 2026-12-29). Agent music rows in 03 and 06 are placeholders for Terry's slots.
- Draft lines for Cal, RILL, the Dockmaster and workers are direction for the story lane, not canon.

---

## 4. Decisions for Terry

Grouped; the full list with recommendations is in `10_IMPLEMENTATION_MATRIX_AND_ROADMAP.md` §4.

| # | Decision | Recommendation | Where |
|---|---|---|---|
| 1 | **Frame target: 72 Hz or 90 Hz.** The Constitution (Law 2) and Forge V say 72; the Dec 11 budget work and PR #131 point to 90 | Pick one; every budget in this pack is written against "the project target" | 03 §7, #131 decision 2 |
| 2 | **Vocal music still named in three places** (score genome's wordless choir, PR #130's Toxic Venice brief, `ADAPTIVE_AUDIO.md` stem C "Halo-style choir") against today's instrumental-only rule | Strike them from agent-facing docs; your own tracks stay your call | 06 §10 |
| 3 | **Who owns the light bake** (PC Claude Code in the editor, or an agent lane through patchers), and **one real-time shadow or blob shadows only** | PC lane owns the bake; test one shadowed key light on W001 against blob-only | 01 §7 |
| 4 | **The giant planet over W001**: dim and about 12° (W001 README) or half the sky (`CITY_VISUAL_SPEC` §2a) | Decide canon; three ranked items depend on it | 01 §7 |
| 5 | **Upper-body rig for the Dockmaster and workers** (no legs, no walk cycle), a narrow exception to the "no skinned humanoids with walk sets" rejection | Allow for hero and worker tiers only | 04 §8 |
| 6 | **Hands stop at surfaces** (with a ghost past a threshold), **weight lag** on salvage, **belt items return** when dropped | Yes to all three, tested | 07 §7 |
| 7 | **Loudness −16 LUFS or −18 ±2** and **voice cap 8/12 or 24/16** | Test both loudness levels on the headset; measure, then set one cap | 06 §10 |
| 8 | **Who produces Unity editor evidence** (PC Claude Code, per `CLAUDE.md`, or GPT's worktree, as Pilots 26–27 assume); Forge category count 30 or 31 | PC Claude Code produces editor evidence; GPT confirms the category list | 09 §9 |
| 9 | **Forge V grammar**: let `CinematicMomentDefinition` wrap acts and NPC responses as well as staged events; creature moments need ecology-lane agreement | Yes, as a wrapper; ecology lane signs off creature stand-ins | 03 §7 |
| 10 | **New save field** `WorldState.placedKeepsakes`, two new mark kinds, nine proposed RILL lines | Read the lines; gameplay lane signs off the field | 08 §5 |
| 11 | **Dry Cistern glyph plate plays the relay's missing beat once, complete** (explains nothing, but is a hint) | Your call; easy to veto | 06 §4.2 |
| 12 | **Synthetic voice**: vendor, licence and RILL's VO casting; `voSource` label like the music label | Your call; label every clip | 05 §10 |
| 13 | Carried from PR #131: Toxic City revisits, shift phases, first-hour work-order choices, the Unity 6000.3 move | Unchanged | #131 README §3 |

---

## 5. What could not be verified

- No ZIPTIDE build or Quest 3S frame was measured. All Quest costs are "no published figure" plus a
  test, or quoted figures from other hardware, labelled.
- **The dock loader dialogue is not on GitHub** (searched docs, C#, JSON, assets and the Dec 19 GPT
  snapshot branch). It is most likely in GPT's local worktree. Every "weak" example in 05 is an
  original stand-in written in the stiff style described; run GPT's real lines through 05 §2 and §9.
- GPT's route cards (`W001.json`, `W002.json`), its 30–31 Forge categories, the Arc Caster code (draft
  PR #106) and the skiff were not readable here; designs touching them are built from descriptions.
- Unavailable or empty: Half-Life: Alyx developer commentary transcripts, Digital Foundry's Alyx review,
  Oculus Story Studio blog posts (redirected), Lone Echo GDC 2018 slides, Valve's GDC 2016 slides, the
  rendering half of Camouflaj's GDC 2025 talk, and first-party rendering detail for Asgard's Wrath 2 and
  Metro Awakening on Quest.
- No developer-voice source for Batman trophy rooms, Subnautica base attachment, Mass Effect 2 loyalty
  design, Majora's Mask schedules or Hades keepsakes; no study measuring whether souvenirs raise retention.
- No published FLIP threshold for game regression; all thresholds are left null until calibrated.
- Several study figures come from older headsets (Rift CV1, Vive) and need retesting on Quest 3S
  controllers.
- Canon housekeeping noticed, not changed: Cal's ship is "the Scrapper" in Story Bible v2 and "Toxic
  City Scavenger" in `SHIPS_AND_FACTIONS.md`; RILL is "it" and "her" in different docs; Cal's voice is
  deliberately ambiguous per `THE_TRANSMISSION.md` §4 while older docs say "she".
