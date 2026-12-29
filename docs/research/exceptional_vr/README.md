# ZIPTIDE · What would make it an exceptional VR adventure (Pilot 62 research)

**Status:** RESEARCH ONLY, 2026-12-29. No code, scene, prefab, asset or Unity project changes. Nothing here
is authorised to build until Terry sequences it, and several items wait on his decisions (§6).
**Requested by:** Terry, relaying GPT's *Pilot 62: The Anatomy of an Extraordinary VR Game*.
**Stacked on PR #132** (`claude/aaa-production-research`, `docs/research/aaa_production/`), which is stacked
on **PR #131** (`claude/living-world-research`, `docs/research/living_world/`). This pack does not repeat
them: where they cover a topic it cites them (for example `aaa_production/07 §4.3`) and adds only new
evidence or corrections. Their source IDs (N, G, E, O, V, Q, C, P, D, A, F, L, M) are reused as is.
**Platform assumed:** Unity 6000.2.9f1, URP, OpenXR 1.15.1, XRI 3.2.1, standalone Meta Quest 3S.

---

## 1. The answer in one page

PRs #131 and #132 settled how ZIPTIDE should *look and sound* expensive. Pilot 62's new weight is on what
makes players **stay, care and come back**: the companion, discovery, the ship as home, and a first hour
that can be measured. The evidence points to five things.

1. **RILL is defined as much by when she is silent as by what she says.** Interrupting at the worst moment
   tripled the time people needed to get back on task (6.69 s vs 2.06 s, R33), and not interrupting at
   all was least annoying. Valve found a serious Alyx line clashing with a barnacle grab in playtest (R14);
   God of War Ragnarök predicts quiet stretches and fits lines into them, and its puzzle hints still came
   "too often", which playtesters never reported (R2, R5, R6). In a VR puzzle study the companion solving
   it for the player scored 2.61 against 6.16 for player-led help (R41). So: a speech governor with hard
   silence during traversal, combat and other speech, a hint ladder where RILL never solves, and two
   settings (chatter, hints). Today RILL's queue is plain first-in, first-out and marks lines "said" when
   queued, so the plumbing needs fixing first (02 §0).
2. **Discovery runs on open questions, not markers.** Curiosity peaks when people are about half-sure and
   improves memory a day later (X2, X3); the Zeigarnik memory effect does not replicate, but people do
   resume interrupted tasks (X6). Heavier GPS use predicts worse spatial memory (X10). Outer Wilds' ship log
   grew out of testers writing clues on notepads (X22, X23). So: **the Board**, a physical rumor graph in
   the Scrapper with blank cards for the next question and no counters; wayfinding by landmarks and view
   blockers (X26); and discoveries that change the object instead of floating text (03).
3. **The Scrapper becomes home through safety, ritual and permanence.** Coziness needs safety, and danger
   seen through a window makes a place cozier (H15). A fixed routine done with your own hands raised
   enjoyment (4.80 vs 3.69, H6). Losing possessions is felt as losing part of yourself (H5); one vanished
   item in Into the Radius made a player quit (H25). So: nothing hostile inside the living spaces in
   Chapters 0–1, a four-step homecoming ritual, nothing placed is ever lost, a ship hum that each repair
   adds a layer to, and log plates in the Sea of Thieves Milestones style (H20) (04 Part 1).
4. **The first hour is the trial, and intrigue keeps people, not "wow".** Both stores refund under two
   hours of play (H28, H29). The best first-hour study found "wow" moments rarely retain players, while
   intrigue and clear information do (H37). So the headline metric is the share of new players reaching
   `FH_FIRST_ZIPTIDE` in one sitting, with stall, comfort, intrigue and home measures around it, and
   SSQ judged by change because its usual cut-offs mislabel 73% of people before any VR (H49–H51)
   (04 Part 2, SPEC-6).
5. **Agents need evidence rules, and some current evidence is unreliable.** USB charging boosts Quest
   clocks without changing the reported level (Z21), and Unity's GPU timing does not work in XR (Z31,
   Z32), so tethered captures may be optimistic. The store floor is 60 fps, not 72 Hz (Z68, re-checked
   today). Agents cheated mostly by editing tests until tests were read-only (Z64), and are weakest at
   scene construction and spatial placement (Z58, Z59). So: honest captures, read-only acceptance tests,
   a capture on every scene PR, and agent runs frozen into model-free replays (05).

**What the listed games add beyond #132** (01): Arkham Shadow's Quest 3 lighting recipe (K1), measured
support for hands that stop at surfaces and stay visible when holding (K57), rotation gain that makes
valves feel stiff (K58), same-frame audio and haptics (K61), a fixed cockpit frame and horizon rather than
a virtual nose for ride comfort (K63–K65), and BT-7274's player replies after testers spoke to him aloud
(K20, K21).

---

## 2. Documents

| File | Pilot 62 section | What's in it |
|---|---|---|
| `01_GAME_TECHNIQUES_NEW_EVIDENCE.md` | §1–4, §6 | New evidence from Arkham Shadow, Asgard's Wrath 2, Metro Awakening, Into the Radius, Red Matter 2, Half-Life: Alyx, Titanfall 2, Moss, Arizona Sunshine 2, Alien: Isolation, Subnautica, Outer Wilds and others; 20 candidate recommendations GT-1…GT-20; 90 sources (K) |
| `02_RILL_THE_COMPANION.md` | §5 | What RILL's runtime does today; Ellie, Atreus and Mimir, Elizabeth, Alyx, Destiny's Ghost, Wheatley, Trico; interruption, hints, trust, long relationships, humour, a floating body; **RILL spec**: speech governor S0–S5, hint ladder HL0–HL5, notice and restraint rules, humour, trust arc by memory state, body and space; 47 sources (R) |
| `03_DISCOVERY.md` | §7 | Curiosity science; Outer Wilds, Breath of the Wild, Elden Ring, Subnautica, Tunic, Obra Dinn, VR puzzles; **the Board**; wayfinding plans for Toxic City, the Dry Cistern and space; density targets; revisit and anti-checklist rules; tests; DISC-1…13; 62 sources (X) |
| `04_SCRAPPER_HOME_AND_FIRST_HOUR.md` | §8, §9 | Place attachment, keepsakes, coziness, rituals, sound of home; **HOME-1…12**; first-hour studies, store windows, instruments; **first-hour evaluation framework** (curve, FHM-1…15, interview, telemetry, battery, release gate); F-HOME, F-FH rules; 60 sources (H) |
| `05_PRODUCTION_INTELLIGENCE.md` | §10 | Corrections to current perf evidence; automated VR testing; game-testing agents; presence and comfort measures; Quest tools and VRCs; spatial numbers at 20 PPD; agent reliability; **20 check designs PI-1…PI-20**; 72 sources (Z) |
| `06_TOP_30.md` | all | **The prioritised top 30**, each with evidence, implementation, Quest cost, risk, verification, existing system and lane |
| `07_PRODUCTION_SPECS.md` | all | **12 production specs** (governor, hint ladder, RILL body, Board schema, home, first-hour scorecard, telemetry, ride comfort, machinery feel, perf capture, spatial lints, character lighting) |
| `08_FORGE_RULES.md` + `forge_rules_pilot62.json` | all | **42 reusable rules** mapped to Game Forge V2's evidence areas |
| `GPT_BRIEF.md` / `CLAUDE_BRIEF.md` | — | Separate integration briefs for GPT (Unity integration, gameplay) and Claude (environment and character art) |

**ID prefixes in this pack** (chosen to avoid clashing with #131/#132): sources K, R, X, H, Z; speech
tiers S0–S5; hint ladder HL0–HL5; discovery rules DISC-n; home rules F-HOME-n and techniques HOME-n;
first-hour metrics FHM-n and rules F-FH-n; production checks PI-n and corrections Corr-n; game-technique
candidates GT-n; specs SPEC-n.

---

## 3. Evidence labels and what was measured

**Labels:** [STUDY] measured or academic · [DEV] developer testimony · [FACT-DOC] official documentation ·
[PRESS] journalism or analysis · [INF] this research's inference · [HYP] a proposed value no source
measured. **No ZIPTIDE build was measured for this pack.** Every figure is quoted from its source with its
own hardware and sample. Where no source gives a Quest cost, the text says so and gives a way to measure it
on a Quest 3S (SPEC-10 and #132's MP-1).

**Measured findings this pack leans on most:** interruption timing (R33); companion-solves vs player-led
hints (R41); long-term relational agents (R35); humour frequency (R37); robot light states (R32); curiosity
and memory (X2, X3); Zeigarnik meta-analysis (X6); GPS and spatial memory (X10); HUD removal (X16, X17);
rituals (H6); first-hour retention study (H37); FMS and SSQ validity (H47–H52); in-VR questionnaires
(H53, H54); hand ownership (K57); pseudo-haptic knobs (K58); audio–tactile asynchrony (K61); cockpit frames,
horizons and the virtual nose (K63–K65); unexpected vection (Z10); XR interaction testing (Z3, Z4);
agent benchmarks (Z52, Z58, Z64).

**Hypotheses that need ZIPTIDE playtests:** every speech budget and cooldown, every hint-ladder timing,
RILL's station distances, discovery density, the 30–90 s valley, "≥ 80% reach the first ziptide", the
≥ 0.65° text rule's exact cut, and the homecoming completion target.

**How sources were gathered.** Five research passes on 2026-12-29 opened pages with a web fetch tool and
paraphrased what each said; each sources table records whether a page was read in full, partly or only as
an abstract. Members-only GDC Vault talks (Arkham Shadow, Moss, AC Nexus) were read as abstracts only.
331 source entries, about 320 not cited in #131 or #132 (the rest are referenced by URL only). This
container's shell could not re-check links afterwards (its network blocks most hosts), so a few may have
moved since they were read.

---

## 4. Canon kept

- Story Bible v2 and the W001/W002 docs. Nothing here explains the relay's wrong handshake, the relay's
  true nature, Vex, Cal's identity, the Trojan Project or the Foundry. The Board's first-hour example only
  links two existing seeds (W001 relay "older than this city", W002 glyph plate and "the pumps were never
  for water") and opens a question; every clue carries the earliest chapter it may resolve (DISC-13).
- RILL's twelve canonical arc beats, five memory states and shipped lines stay exactly as in
  `RillLineAuthor.cs`. The trust arc changes RILL's voice and initiative, never her usefulness.
- All-ages and non-lethal; no corpses; the signature creature is avoidable.
- The freedom contract: no moment takes the camera, locomotion or input; RILL's pinned-curiosity cue is
  opt-in.
- **Music:** instrumental only, no singing, choirs or vocal music; every track labelled Terry-made or
  agent-made (F-HOME-4). Agent music rows are placeholders for Terry's slots.
- Every proposal extends an existing owner (`RillLineAuthor`, `RillCompanion`, `FirstHourDirector`,
  `first_hour_beats.json`, `PlayerProfile`, `QuartersRoom`, `ShipJourneyDecals`, Game Forge V2).

---

## 5. Brief claims checked against the repo

| Claim in the Pilot 62 brief | What GitHub shows (origin, 2026-12-29) |
|---|---|
| "424 placed environmental pieces across Toxic City and Dry Cistern" | **Not found.** No count of 424 in any doc or manifest on the newest branches (`main` at Dec 12; `claude/gpt-wip-snapshot-20261219`, `gpt/family-night-1212` Dec 20). Likely the PC-only Pilot 60 Canal Row and shipyard work, which is not pushed. Treated as unverified. |
| "the Experience Direction Bible" | **Not found** on any recent branch. This pack used Story Bible v2, the W001/W002 story docs, `CINEMATIC_PRESENCE_CONSTITUTION`, `FORGE_V_LIVING_STAGE.md`, `docs/first_hour/` and #131/#132 instead. If the bible exists on Terry's PC, a check against it is still owed. |
| "Game Forge V2" | Exists only as GPT's local framework; the hand-off contract is in draft PRs #124/#126 (`FORGE_V2_EVIDENCE_CONTRACT.md`) and the lesson gate in #127. The rules here map onto that contract. |
| "GPT owns Unity integration and gameplay; Claude owns environmental and character artwork" | **Not in `CLAUDE.md` on GitHub**, which says the PC Claude Code session owns the Unity editor and GPT works in its own worktree unless Terry hands it over. Main's memory of Dec 11 notes a narrower split (Claude: player avatars; GPT: arena, networking, scoring). The briefs follow the Pilot 62 split and flag it for Terry (D10). |
| Space travel, vehicles, climbing, ziplines, combat, salvage, machinery, inhabited districts, persistent progression, RILL | Consistent with the repo (ship and ziptide code, skiff fixtures in Pilot 26/27, zipline and climbing, Arc Caster PR #106, `PlayerProfile`, `RillCompanion`). |

**Also found:** RILL becomes Stirring only after `W004_COMPLETE` in code (`RillState.cs`, tested in
`StoryStateTests.cs`) while the dialogue bible in #132 says Stirring happens in W001 (D1).
`PLAYER_TRUSTED_RILL` and `PLAYER_IGNORED_RILL` exist but nothing sets them. `WorldDiscoveryNodeRuntime`
shows floating "TOUCH TO LOG" text. `VRC_TEST_PLAN.md` treats 72 Hz as the VRC and plans to use a 2018
Rift-only validator (05 Corr-4, Corr-6).

---

## 6. Decisions for Terry

These add to #132's T1–T15 (`aaa_production/10` §4), which still stand.

| # | Decision | Recommendation | Where |
|---|---|---|---|
| D1 | **When RILL becomes Stirring**: after W004 (code today) or during W001 (dialogue bible) | W001, with one unprompted observation, so the first hour shows her waking | 02 §0, §8.6 |
| D2 | **Ship the RILL chatter and Hints settings** (Quiet/Normal/Talkative; Off/On request/Standard) | Yes; Ragnarök had to patch them in after launch | SPEC-1, SPEC-2 |
| D3 | **The Board**: in the Scrapper (recommended) or projected by RILL only; is the pinned-curiosity cue on by default for younger players? | In the Scrapper; cue off by default, offered once | 03 §4.2, §8 |
| D4 | **Toxic City map**: none, or a found paper map Cal annotates; and which W001 glyphs may be placed now as seeds for W002 | A found paper map with no player marker; glyphs on the relay district only | 03 §8 |
| D5 | **Scrapper safety contract** for Chapters 0–1 (nothing hostile inside) | Yes | 04 HOME-2 |
| D6 | **RILL fetch verb** (retrieves small items from behind grates) | Prototype after the governor; useful but needs navigation work | 01 GT-9 |
| D7 | **House frame rule vs the store floor**: keep 72 or 90 Hz as a house rule, labelled separately from the 60 fps VRC floor | Yes; settles with #132 T1 | 05 Corr-4 |
| D8 | **Meta XR Core SDK** for the Quest Runtime Optimizer (per-object GPU cost) | Not now; use the on-device GPU profiler, which needs no SDK | 05 §3.2 |
| D9 | **Telemetry and adult tester battery**: new `SessionSummary` fields (local only) and questionnaires (SSQ, FMS, IPQ) for consenting adults | Yes to the fields; questionnaires for adults only; kids keep the existing short rails | SPEC-6, SPEC-7 |
| D10 | **Lane split**: Pilot 62's (GPT integration and gameplay, Claude environment and character art) vs `CLAUDE.md` (PC Claude Code owns the editor) | Write the split you want into `CLAUDE.md` so every agent reads the same rule | §5 |

---

## 7. Not verified in this pass

- The "424 pieces" count and the Experience Direction Bible (§5).
- GPT's local Game Forge V2 categories, route cards and lessons (not on GitHub).
- Whether Quest supports OpenXR performance and thermal notifications; whether Input System replay drives
  the OpenXR rig on a worn headset; whether simulated proximity follows the same path as removing the
  headset (05 §6).
- The Quest 3S GPU clock (492 vs 640 MHz in two Meta pages; 05 Corr-10): one reading on Terry's headset.
- K58's knob study used a physical knob; the rotation-gain thresholds need a quick controller check.
