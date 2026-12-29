# ZIPTIDE · The illusion of a living world (research)

**Status:** RESEARCH ONLY, 2026-12-29. No code, scene, prefab or Unity project changes. Nothing here is
authorised to build until Terry sequences it; several items need his decision first (§3).
**Requested by:** Terry, relaying GPT's research assignment *"The illusion of a living world"*.
**Folder note:** the repo had no research folder yet, so this one is new: `docs/research/living_world/`.
It sits beside the existing research in `docs/design/` (for example `VR_TECHNIQUE_RESEARCH.md` and
`CITY_STREETSCAPE_AND_AMBIENT_LIFE.md`), which it builds on rather than replaces.

---

## 1. Executive summary

ZIPTIDE does not need a big simulation to make Toxic City feel alive. Every game that does this well,
including the Quest titles, keeps a handful of characters "real" and builds the rest from motion,
sound and change. The evidence points to five moves:

1. **Spend simulation only where the player can see it.** Assassin's Creed Unity drew 10,000 people
   with 40 full AIs; Saints & Sinners runs 8–10 active characters on Quest [N5, N44]. For Toxic City:
   machines that work, one hero (the Dockmaster), four to six workers on stations, distant silhouettes,
   and sound from more people than you see. People should glance at you and look away, keep their
   distance, and remember what you did; they should never stare, repeat a line, or vanish when you
   look back [N3, N10, N14, N36, N42].
2. **The biggest graphics win is free.** Render straight to the screen (no HDR, post-processing, depth
   or opaque textures, SSAO), on Vulkan with multiview and fixed foveation; bake the light; get shine
   back from box-projected reflection probes [G16, G26, G59]. The repo's own performance budget (72 fps,
   ≤120 draw calls, ≤150k triangles) matches Quest 1-era guidance, well below Meta's Quest 3/3S figures
   [G1, G2, G18].
3. **Make the relay restoration the city's turning point.** Let players live with the broken city
   first, do the last step with their own hands, then let light, sound and people spread outward for
   about 40 seconds, with one quiet wrong note where the canon handshake lands [E52, E24, E57]. Every
   change persists. It stays secondary to the first Ziptide, which is the hour's peak.
4. **Sound carries population, navigation and the before/after.** Sparse beds, many small emitters,
   unlocalised crowd murmur, a relay buzz with a missing beat that fills in when you fix it [E26, E29,
   E33]. Music stays instrumental, which conflicts with the current score genome (§3).
5. **Openings: hands first, a real job, comfort first, mystery without exposition.** Valve cut
   Alyx's opening because VR players fidgeted through scenes; Meta's data ties early fun to return
   rates [O1, O54]. ZIPTIDE's canonical W000 route already fits; it needs a vista, a startup sound
   grammar, a small decision and its no-sender mystery.

**Generative-AI NPCs at runtime: not supported by the evidence on Quest** (latency of seconds, memory
and battery cost, control risk) [N53–N60]. Use AI only at authoring time.

---

## 2. Documents

| File | Research section | What's in it |
|---|---|---|
| `01_ILLUSION_OF_LIFE.md` | 1 | Game-by-game techniques, real against staged, what players notice and what breaks immersion |
| `02_SCALABLE_NPC_INTELLIGENCE.md` | 2 | The minimum cast, data contracts (archetypes, stations, bark rules, event broadcasts, facts), pseudocode, build order, the generative-AI verdict |
| `03_STANDALONE_VR_GRAPHICS.md` | 3 | Quest 3S configuration, lighting, materials, water, fog, windows, budgets, desktop-only list, shader sketches, ranked list |
| `04_ENVIRONMENTAL_STORYTELLING.md` | 4 | The evidence, an original Work Order framework, **50 Toxic City opportunities** with cost and payoff |
| `05_CINEMATIC_SOUND.md` | 5 | The evidence, a Toxic City sound map, a Quest audio architecture, startup sequences, instrumental music |
| `06_THE_WORLD_REACTS.md` | 6 | Toxic City before, during and after the relay, system by system; the 40-second cascade; comfort rules; data contract |
| `07_FIRST_TEN_MINUTES.md` | 7 | What great openings do, and a beat-by-beat first ten minutes that fits the canonical route |
| `08_PRODUCTION_PRIORITIZATION.md` | 8 | The ranked matrix; top 20; 10 illusions; 10 mechanics; 10 mistakes; 10 things to avoid |
| `GPT_INTEGRATION_BRIEF.md` | — | The short version for GPT |
| `SOURCES.md` | — | Every source, with a working link and an evidence class (about 270 entries) |

**Evidence labels used throughout:** [FACT-DOC] documentation · [DEV] developer testimony · [STUDY]
experiment or measurement · [PRESS] journalism or analysis · [REC] this research's recommendation.
**No benchmark in these documents was produced for ZIPTIDE.** Every figure is quoted from its source.

---

## 3. Decisions for Terry

| # | Decision | Why it's needed | Where |
|---|---|---|---|
| 1 | **Music: partly decided (Terry, 2026-12-29).** Terry handles most of the music himself. Agents may add music, but every track must be labelled as Terry's or agent-made, so he can later pull up all of it and perfect it. Still open for Terry's own tracks: whether the wordless choir in the score genome (`FIRST_HOUR_MUSIC_DIRECTION.md` §1a) and PR #130's Toxic Venice brief stays. Background NPC speech (walla) is separate | The labelling rule needs a home; the choir is his call | 05 §1 |
| 2 | **Update the performance budget?** The repo doc says 72 fps / ≤120 draw calls / ≤150k triangles; Meta's Quest 3/3S figures support about 90 Hz / ≤200 draw calls / ≤1.0M triangles | Every art and level decision leans on it | 03 §6 |
| 3 | **Allow city-wide "shift phases"** as a narrow exception to the streetscape doc's "no NPC schedules" rule | Lets the cast change with the relay without per-person schedules | 02 §1 |
| 4 | **Work-order choices in the first hour?** A spare part *to spec* or a scavenged fit *to need* at the W000 coupler, and power routing at the W001 relay | Teaches the bible's core choice early; touches story canon | 07 §3, 06 §4 |
| 5 | **Is Toxic City revisitable?** The older W001 beat sheet says Cal never returns; Forge V and GPT's brief plan return visits | Decides how much of the *after* state is worth building | 06 §8 |
| 6 | **When to move to Unity 6000.3 LTS?** It brings Quest-optimised Forward+ and on-tile post without Meta's forks | Several graphics wins wait on it; build settings are report-only | 03 §2 |

---

## 4. Canon kept

- Story Bible v2 (canon since 2026-12-12) and the W001 docs: the relay's wrong handshake stays a
  seed, the relay's true nature, Vex Bootstrapper, Cal's identity, the Trojan Project and the Foundry
  are never explained in W001; the waker log and the Choir's notebook stay untranslated.
- All-ages, non-lethal tone: Toxic City tells its stories through the living, never through corpses.
- The freedom contract (no camera, locomotion or input taken for drama) and the first-level route
  order are unchanged.
- Ownership follows `FORGE_V_LIVING_STAGE.md` §8: story flags, world states, ambient life and marks stay
  with their existing owners.

---

## 5. What could not be verified

- No developer source was found for NPC techniques in Breath of the Wild, Star Wars Outlaws, Metro
  Exodus or Red Matter 2, or for GTA V's pedestrian system (one speculative analysis only).
- No first-party rendering talk was found for Red Matter 2, Arkham Shadow, Asgard's Wrath 2 or Lone
  Echo; their entries rest on interviews and press.
- Meta's two performance pages disagree (draw calls and triangles); the stricter figure is used.
- Quest 3S memory, Adaptive Probe Volume per-vertex support in 6000.2, and Steam Audio on Quest were not
  confirmed.
- Unity issue UUM-149765 (Vulkan 4× MSAA cost on Quest) has no fix listed.
- No source compares 72 Hz with 90 Hz comfort on Quest, and none measures what makes a moment
  shareable.
- Not confirmed: the Breath of the Wild composer interview, Red Dead Redemption 2's audio talk, and
  developer testimony on power restoration in Prey, Metroid Prime or Dead Space.
- The phrases "used future" and "skeleton tableau" have no primary source here; they are critics'
  shorthand.
- GPT's local work (relay restoration, tender, ferries, mystery call) is not on GitHub, so it was not
  read; these documents may need reconciling with it.
