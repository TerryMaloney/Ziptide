# 08 · Production prioritization

**Research section 8.** A ranked implementation matrix for everything recommended in 01–07, and the
short lists GPT's brief asked for.

Labels: **[FACT-DOC] [DEV] [STUDY] [PRESS]** cite `SOURCES.md`; **[REC]** is this document's
recommendation. **The scores are judgement, not measurement.** No ZIPTIDE build was profiled; costs are
relative classes taken from the cited sources and must be confirmed with OVR Metrics on a Quest 3S.

---

## 1. How to read the matrix

- **Visual / Immersion / Gameplay:** 0 (none) to 3 (large) perceived improvement.
- **CPU / GPU / Memory:** cost class: — (none or saves), L (low), M (medium), H (high).
- **Difficulty:** L / M / H for a solo developer with AI agents.
- **Reuse:** how much carries to later worlds: L / M / H.
- **Quest:** ✓ suited to standalone Quest 3S; ⚠ only with care.
- **Evidence:** **A** official docs or measurement · **B** developer testimony or study · **C** this
  research's inference from documented constraints.

Ranking puts frame-rate safety first (a missed frame rate is the most common store failure [O58] and
costs comfort [O74–O76]), then what players feel most per unit of cost.

---

## 2. The 20 highest-return improvements (ranked)

| # | Recommendation | Vis | Imm | Game | CPU | GPU | Mem | Diff | Reuse | Quest | Evid. | Doc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Frame config: Vulkan, multiview, fixed foveation, **no intermediate textures** (HDR, post, depth/opaque texture, SSAO off) | 1 | 3 | 0 | — | — | — | L | H | ✓ | A | 03 §2 |
| 2 | **Baked lightmaps + light probes** for the whole city | 3 | 2 | 0 | — | — | M | M | H | ✓ | A | 03 §3 |
| 3 | **Machines that move with purpose** (crane, sweeper, skiff, lift) on loops with stops | 2 | 3 | 1 | L | L | L | L | H | ✓ | B | 01 §5, 02 §6 |
| 4 | **Relay world states + restoration cascade** (`relay_dark` → `relay_restored`) | 3 | 3 | 2 | L | L | L | M | H | ✓ | B/C | 06 |
| 5 | **Box-projected reflection probes** as the specular source | 3 | 2 | 0 | — | L | L | L | H | ✓ | B | 03 §4 |
| 6 | **Opaque toxic water** shader (scrolling normals, Fresnel probe, glow, vertex foam) | 3 | 2 | 0 | — | L | L | M | M | ✓ | C | 03 §5.1 |
| 7 | **Zone sound map**: sparse beds, emitters, random one-shots, outdoorness blend | 0 | 3 | 1 | L | — | L | M | H | ✓ | B | 05 §3–4 |
| 8 | **Bark table + facts** (shared by NPCs and RILL asides) with anti-repeat | 0 | 3 | 1 | L | — | L | L | H | ✓ | B | 02 §4 |
| 9 | **The Dockmaster as a hero NPC**: glance, one gesture, lines that remember you | 1 | 3 | 1 | L | L | L | M | M | ✓ | B | 02 §3 |
| 10 | **Environmental storytelling set** (the 42 low-cost opportunities, Work Order framework) | 2 | 3 | 1 | — | L | L | L | M | ✓ | B | 04 |
| 11 | **Trim sheets, atlases, static batching, SRP Batcher** | 2 | 0 | 0 | — | — | — | M | H | ✓ | A/B | 03 §4 |
| 12 | **Material fog + height fog + atmospheric tint** | 3 | 2 | 0 | — | L | — | L | H | ✓ | B/C | 03 §5.2 |
| 13 | **Lantern wayfinding + the relay's goal sound** | 1 | 2 | 3 | — | L | L | L | H | ✓ | B | 05 §4.6, spatial script |
| 14 | **First ten minutes polish**: porthole vista, five-layer coupler startup, the no-sender tone | 2 | 3 | 2 | L | L | L | M | M | ✓ | B | 07 |
| 15 | **Interior mapping** on tower windows, lit ratio tied to the world state | 2 | 2 | 0 | — | L | L | M | H | ✓ | B | 03 §5.3 |
| 16 | **Mechanical startup sound grammar** reused for every repair | 0 | 3 | 1 | — | — | L | L | H | ✓ | B/C | 05 §5 |
| 17 | **Event broadcast with roles** (combat, toxic surge, relay restored) | 1 | 2 | 1 | L | — | — | M | H | ✓ | B | 02 §4 |
| 18 | **Impostors, skyline layers, far-plane Lantern**, frozen LOD on rides | 3 | 2 | 0 | — | L | M | M | H | ✓ | B | 03 §5.3 |
| 19 | **Workstations with 4–6 workers** (reservations, pair barks) | 1 | 2 | 0 | L | L | L | M | H | ✓ | B | 02 |
| 20 | **Forge V LS-6 marks** (your traces persist) | 1 | 2 | 1 | — | — | L | L | H | ✓ | B/C | 06 §3 |

**Below the line (do later, measure first):** one short real-time shadow (Vis 3, GPU M–H, G68);
SpaceWarp as a fallback (high integration cost, G8, G10); higher render scale once 1–12 free up GPU
(G76); fake light shafts (overdraw, G54, G57); the optional cheap occlusion upgrade (05 §4.4).

---

## 3. The 10 most effective inexpensive visual illusions

| # | Illusion | What it fakes | Evidence |
|---|---|---|---|
| 1 | **Box-projected reflection probes** | Wet, glossy materials and depth | G59, G66 |
| 2 | **Interior mapping** | Thousands of rooms behind glass | G50 |
| 3 | **Material height fog with a Lantern tint** | Atmosphere, distance, hidden LOD seams | G59, REC |
| 4 | **Emissive lanterns, windows and signs** instead of lights | A lit city at zero light cost | G22 |
| 5 | **Glow cards on emissive sources** | Bloom without a post pass | G16 |
| 6 | **UV-scroll emissive** | Flowing pipes, live screens, warning strips | REC |
| 7 | **Vertex-colour weathering** | Unique rust and tide lines on shared meshes | REC |
| 8 | **Mesh decals** (grime, tide lines, posters) | Detail without unique textures or depth tricks | G38 |
| 9 | **Impostors and layered skyline cards** | A metropolis beyond the playable core | G51, G63 |
| 10 | **Distant silhouette movers** (Forge V LS-4 lanes) | A population far larger than the cast | N5, `FORGE_V_LIVING_STAGE.md` §5 |

(The strongest non-visual illusion, walla and distant hails, is in 05 §4.1.)

---

## 4. The 10 most important living-world mechanics

| # | Mechanic | Why | Evidence |
|---|---|---|---|
| 1 | **World states with a restoration cascade** | The world visibly changes because of you | E52, E55, E56 |
| 2 | **Machines on loops with stops** | "The city works" at almost no cost | N44, REC |
| 3 | **Bark table with anti-repeat and facts** | Lines imply a world; no "arrow in the knee" | N1, N2, N15, N42 |
| 4 | **Glance, one person at a time** | Being noticed, without staring | N10, N14, N47, N48 |
| 5 | **Personal space and stepping aside** | VR users react bodily to it | N10, N12, N13 |
| 6 | **Event broadcast with roles** | One system makes the cast react together | N24 |
| 7 | **Memory of the player** (facts and LS-6 marks) | "The world sees the player" | N31, N40 |
| 8 | **Workstations with reservations** | Purposeful movement, never one endless loop | N15, N16, N17 |
| 9 | **Simulation level of detail + off-screen spawning** | Spend only what's seen; never pop | N9, N36, N44 |
| 10 | **Shift phases** (if Terry approves the exception) | Visible rhythm without per-person schedules | N17, N20, N41 |

---

## 5. The 10 most common mistakes small VR teams make

| # | Mistake | Evidence |
|---|---|---|
| 1 | **Missing or unstable frame rate**, found late | Meta: "we see a lot of issues with frame rate" (O58); Bravo Team's late frame-rate work "stripped visual effects, reduced enemy numbers" (O61); Red Matter: "Optimize from the start" (O30) |
| 2 | **Long, watch-only openings** | Alyx's intro cut from 1–2 h (O1); Asgard's Wrath 2's ~2 h onboarding "too long" (O34) |
| 3 | **Testing only with people who know the game** | Owlchemy: "essentially useless" for first-time play (O43); Valve tests silently with no hints (O6) |
| 4 | **Camera motion and acceleration without comfort options** | The Climb's prototype "very nauseating" without options (O39); Schell's moving train cut (O42); Meta's comfort guidance (O51–O53) |
| 5 | **Copying realism instead of VR conventions** | Bravo Team's "Hollywood realism" (O61); realistic detail hid interactables (O48); incorrect arms are worse than none (O3, O40) |
| 6 | **Weak, inconsistent interactions and physics bugs** | Physics bugs far more jarring in VR (O39); interaction is among the top review topics (O76) |
| 7 | **Ignoring the non-performance store checks** (pause on headset removal, grip to grab, focus-aware, entitlement check) | Meta's common failures list (O58) |
| 8 | **Cutting too late** | Asgard's Wrath 2 (O34, O35); Arkham Shadow cut an enemy and a gadget to focus (O32) |
| 9 | **Breadth before one slice is proven on a headset** | Valve built "one room at a time" and tested greybox before art (O2, O6); "art risk is lower than gameplay risk" (O6); postmortems repeatedly cite scope and late content (O71) |
| 10 | **Simulating what nobody sees** | Smoother simulation goes unnoticed (N41); every feature must then be supported everywhere (N20) |

---

## 6. Ten things ZIPTIDE should not spend on at this stage

| # | Avoid for now | Why | Evidence |
|---|---|---|---|
| 1 | **Runtime generative-AI NPCs** | Seconds of latency, memory and battery on Quest, control and reception risks | N53–N60 (02 §7) |
| 2 | **Per-person daily schedules and needs** | Huge support cost, little noticed | N20, N41; streetscape doc rejection |
| 3 | **Skeletal walking crowds with facial animation** | Faces are the most watched, most expensive part; Quest caps ~10 active | N4, N28, N44 |
| 4 | **Full-screen post, SSAO, SSR, volumetric fog, planar reflections, transparent water** | Tile-GPU copies and resolves; no depth texture | G13, G16, G26, G38 |
| 5 | **Version-fragile rendering tech on 6000.2** (GPU Resident Drawer, Adaptive Probe Volumes, Meta's URP forks) | Unvalidated or version-bound on Quest; wait for 6000.3 LTS | G11, G17, G30, G35, G36 |
| 6 | **Ray-traced or simulated acoustics** | CPU-heavy; GPU offload Windows-only | E47 |
| 7 | **Visible arms or full-body avatars** | Valve abandoned them; "incorrect arms are worse than no arms" | O3, O40 |
| 8 | **Long cutscenes and choreographed scenes** | VR players fidget; keep them active | O1, O54 |
| 9 | **More worlds or modes before W001 and W002 are proven on a headset** | The first-level contract already says W001 proves the product and W002 the framework; Blade & Sorcery shelved multiplayer until the core worked | `FIRST_LEVEL_PRODUCT_CONTRACT.md` §0, O68 |
| 10 | **Unique textures and hero meshes for every building** | Use kits and trim sheets; save hero pieces for identity | E5, G53, G59 |

---

## 7. Suggested order for Toxic City [REC]

1. **Frame safety:** settings in 03 §2; agree the budget (03 §6) with Terry; measure on a Quest 3S.
2. **Light and surfaces:** bake, probes, trim sheets, water, fog (ranks 2, 5, 6, 11, 12).
3. **The city works:** machines on loops, the zone sound map, the relay's goal sound (3, 7, 13).
4. **The city changes:** world states and the cascade, marks (4, 20).
5. **Someone lives here:** bark table, the Dockmaster, then workers and the event broadcast (8, 9, 17, 19).
6. **The stories:** the low-cost storytelling set, then the eight M-cost pieces (10).
7. **The opening:** the first-ten-minutes polish, tested with strangers (14).

Each step ends with a headset check and a contact-sheet comparison, per the existing proof ladder in
`CLAUDE.md`.
