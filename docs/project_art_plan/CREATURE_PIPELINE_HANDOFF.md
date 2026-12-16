# Handoff: creature pipeline, concept art to game-ready (2026-12-16)

From Claude (Duet, cloud), at Terry's request. Terry built a droid bot from concept art through Tripo
and Blender; it "doesn't really move or walk around and doesn't look natural… almost like a Roblox
character". He asked for a review of the whole pipeline and one process where "I feed a concept art
and it comes out the other side on the game as ready to go", then asked for this handoff so the PC
Claude session and GPT can both see it.

**Status: REVIEW + PROPOSAL. Docs only, no code.** Nothing here is approved for building yet; the
process in §3 is a proposal for Terry. Full review with sources (Claude Doc):
https://claude.ai/artifact/QZMkfu8i51GVyyw3Qc2tou

Read from GitHub `main` at `cceb5679` (2026-12-12). Nothing newer was on GitHub, so **the droid and
any Antigravity or GPT asset work since then were not visible** (see §5).

---

## 1. Finding in one paragraph

The droid moves like a toy because Ziptide has no path for a rigged, animated creature. The image-to-3D
path (`tools/art_pipeline/hunyuan3d/`) ends at a static mesh. Creatures are either primitives or Forge
bodies (`Visuals/Runtime/Forge/ForgeCreatureBody.cs`: boxes and capsules, every vertex bound 100% to
one bone, max 12 bones, sine-wave gait in `ForgeGaitMotor`). Every enemy and bot moves by writing
`transform.position` each frame (`DroneCombatBehavior` lerps, `CreatureBehaviorBase` and `PvpBot`
step and collide). There is no NavMesh agent, no Animator, no clip and no root motion in Ziptide code.
The repo already says so: `CONCEPT_TO_BUILT_PIPELINE.md` — "no skinned-character path, no
rig/animation intake"; the imported-creature hook (`CREATURE_QUALITY_V2_LIFE_LEAP.md` V2.10) is
planned and unbuilt.

## 2. Likely causes, ranked (1–4 from the code; 5–8 to confirm on the PC)

1. **No animation**: nothing plays clips on an imported creature; Forge bodies swing on sine waves (no
   anticipation, follow-through or weight shift).
2. **Sliding, not walking**: position set directly; stride not matched to speed; no acceleration or
   braking; turns are a rotation in place; feet skate.
3. **Rigid, fused parts**: moving parts stay in one mesh (`hunyuan3d/README.md`: claw and legs not
   separated). Robots should be separate parts with pivots at the joints; an auto-rig bending a fused
   hard-surface mesh smears like rubber.
4. **No ground contact**: no foot IK (V2.5 contact rig unbuilt); a blob shadow stands in.
5. **Topology**: dense even triangles, decimated hard, soften mechanical edges into lumps.
6. **Flat surface**: normal and AO baked, but no painted colour, roughness or metal maps.
7. **Scale**: not checked at real height against the player's body in VR.
8. **Tells are colour only**: eye glow and strobe, no wind-up pose before an attack.

Fix order: animation and locomotion first, then parts and pivots, then surface.

## 3. Proposed process: concept art in, game-ready creature out

Nine stages, each ending in a gate. A script can run stages 3–7 back to back and stop at the human
checks. Target: one command on the PC (for example `make_creature <id>`).

| # | Stage | Automated by | Gate | Human check |
|---|---|---|---|---|
| 1 | Contract: id, height (m), body type, moving parts, attacks, tells, animation list, budget tier | Template from `BESTIARY_BODY_CONTRACTS.md` Block A | All fields filled; body type is one Tripo can rig | Terry signs off |
| 2 | Concept set: hero + front, side, back in a neutral stance, plain background | Nano Banana prompts (weapon-prompt style block) | Views agree; no limbs hidden | Pick the keeper |
| 3 | Generate | Tripo API, multiview, high-detail; record settings + raw GLB in `art_intake/<id>/` (`TRIPO_INTAKE_EXECUTION_PACKET.md` §1) | Concept beside a 4-view render (reference plate) | The look |
| 4 | Split and retopologise | Tripo Segmentation + Part Completion (robots); Smart Mesh or Retopology to a target count; Blender script scales, grounds, sets joint pivots | Under budget; moving parts separate; edges crisp | Script |
| 5 | UV, bake, materials | xatlas + existing `scrapper_bake.py` style normal/AO bake; Tripo PBR maps; one atlas | One material (+ emissive eye); texture ≤ 2048 px | Script |
| 6 | Rig and skin | Organic: Tripo Rig Check then Auto Rig with the matching type. Robot: Blender script puts bones at part pivots, binds each part 100% to its bone | One skinned mesh; ≤ 4 influences per vertex; bones in budget; test poses clean | Joint weights |
| 7 | Animation set | Tripo presets (bipeds: idle, walk, run, turn, slash, shoot, hurt, fall); Mixamo or AccuRIG for humanoids; Cascadeur for attacks and non-humanoids; export in-place | Every clip on the contract exists, loops, holds the telegraph pose before the hit | Feel |
| 8 | Unity import | Editor script: import settings, one shared Animator template (override controller per creature), prefab with visual child, collider proxy, sockets, LODs | Budget + socket audits pass; gameplay knows only the creature id | CI |
| 9 | Motion review + headset | Review sheet: turnaround + each state beside the concept (V2.1) | Reads without labels; 90 fps holds with the planned count on screen | Terry in the headset |

**Two routes at the rig step.** Robots and droids: split into parts, rig by pivots, no smooth skinning.
Organic creatures: Tripo auto-rig. Tripo rig types (checked 2026-12-16): biped, quadruped, hexapod,
octopod, avian, serpentine, aquatic, plus "others" on v3.0; only bipeds get a full preset set, the rest
get one walk or march, so attacks and reactions come from Cascadeur or hand keys.

**What makes motion feel alive in Unity.** Walk clip speed scaled to real velocity; acceleration,
braking and turn-in-place; foot IK with Animation Rigging (Two Bone IK + floor raycast, foot locked
while planted) or bob and tilt for hover droids; lean into turns and settle on stops; spring bones on
loose parts (V2.7); AI state drives Animator parameters, so the wind-up pose + sound + glow is the
telegraph and the hit lands after it.

**Repo rules kept.** The visual never owns health, AI, targeting, rewards, saves or networking (V2 law).
One shared Animator template with per-creature clips, instead of a controller per species (V2's "no
per-species AnimatorController web").

## 4. Finished-creature checklist

- **Model**: matches concept in a reference plate; real height, origin at feet, +Z forward; tris in
  tier (proposed 5k ambient / 10k standard / 20k signature); moving parts separate or clean joint loops;
  LOD1 ~½, LOD2 ~¼, far tier frozen pose.
- **Materials**: one material + optional emissive; one atlas ≤ 2048 px; colour, normal, roughness,
  metal, AO; emissive zones for eye, wind-up glow, weak point.
- **Rig**: one SkinnedMeshRenderer; ≤ 4 influences (Meta's older Quest note says 2, test both); bones
  in budget (proposed 20–30 standard); sockets: head/eye, muzzle/claw, weak points, feet, VFX, audio.
- **Animation**: idle with variation, alert; walk, run, turn-in-place, start, stop (or hover bob and
  bank); each attack as wind-up, strike, recover; light and heavy hit, stun, disabled, recover; one
  signature action.
- **Locomotion**: clip speed matches velocity; foot IK or hover bob; acceleration, braking, turn rate.
- **Behavior**: patrol, notice, chase, wind-up, attack, recover, hit, stunned, disabled; every attack has
  pose + sound + light before it lands; range, cooldown, max simultaneous attackers; non-lethal disable.
- **VFX**: wind-up charge, attack, impact, stun sparks, disable. **SFX**: idle, steps or thrusters, alert,
  wind-up, attack, hit, stun, shutdown, spatialised.
- **Quest fit**: 90 fps with the planned count; world stays inside 250 draw calls and 1M tris; Animator
  culls off-screen; passes the review sheet and Terry's headset check.

## 5. Asks for the PC Claude session (`C:\Ziptide`) — read only, change nothing

1. **The droid's files**: where it lives (`Assets/` folder, prefab path), the raw Tripo GLB/FBX, any
   `.blend`. Report tris, mesh count, materials, texture sizes, whether it has a skeleton and weights.
   It may be in `C:\Ziptide`, `C:\Ziptide-gpt` or the Antigravity/Gemini folder (`C:\Ziptide-review`).
2. **Tripo settings used**: model version, single image or multiview, which of Smart Mesh, Retopology,
   Segmentation, Rig were run, rig type chosen.
3. **Rig and animation in Unity**: model Rig tab (None, Generic, Humanoid), Avatar, clips, Animator
   Controller on the prefab.
4. **How it moves in play**: which script drives it (`DroneCombatBehavior`, `PvpBot`, a new script), and
   whether it uses a NavMesh agent, a Rigidbody or direct position changes.
5. **Unpushed work**: `git status` and `git log --oneline -20` in `C:\Ziptide` and `C:\Ziptide-gpt`, plus
   any new Blender or Python scripts and asset-pipeline notes or prompts from Antigravity or GPT.
6. **The droid's concept art**, for the stage-3 reference plate.

Post the answers back to Terry (or append them under §7 on a `claude/<topic>` branch). With them, the
causes in §2 can be confirmed and the droid becomes the pilot for stages 4–9.

## 6. Note for GPT (`C:\Ziptide-gpt`, `gpt/<topic>` branches)

- **Your lane** (Multiplayer track: `Gameplay/Runtime/Pvp/**`, arenas, bots): `PvpBot` moves the same
  way (direct position + `CollideMove`), so bots will look like the droid until they get a rig and clips.
  When the shared creature/character visual contract lands, feed it bot state (moving speed, facing,
  wind-up, attack, hit, stunned, dead) the same way you feed poses to the player avatar
  (`docs/systems/PLAYER_AVATAR.md`). Keep the visual out of gameplay ownership.
- **Not your lane**: the import, rig and animation path itself is Art (`Visuals/**`, Picasso track) and
  creature behavior is Story/Ship (T-Dog). Please don't start a separate rig or Animator path on a
  `gpt/` branch; raise needs in `docs/HANDOFF.md` instead.
- If the droid or any Tripo asset is in your folder, say so (and push it on a `gpt/` branch only if Terry
  asks) so the PC session can review it.

## 7. Answers from the PC session

_(empty — append here)_
