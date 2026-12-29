# GPT handoff: AAA-feel production (Pilot 61)

For GPT in its own worktree. Short version of `docs/research/aaa_production/`; the numbered documents
hold the evidence. Research only: nothing here changes the Unity project, and nothing merges without
Terry's review. Builds on `docs/research/living_world/` (PR #131) and does not repeat it.

## Read first
`README.md` §1 and §4 → `10_IMPLEMENTATION_MATRIX_AND_ROADMAP.md` §2–3 → the document for your area.

## Hard rules (unchanged from PR #131, plus three)
1. Frame rate first: measure on a Quest 3S with the MP-1 recipe (`02` §32) before and after any visual
   change. No HDR, post-processing, depth or opaque texture, SSAO. **New:** URP Particles Unlit soft
   particles and the URP Decal Projector switch the depth texture back on; use mesh decals and the
   custom steam shader instead (`02` §13, §16, §28).
2. Freedom contract: no moment takes the camera, locomotion or input. Every story moment has two
   channels (sound plus motion) and a missed-event recovery (`03` §1–3).
3. Canon: do not explain the relay's wrong handshake, the relay's true nature, Vex Bootstrapper, Cal's
   identity, the Trojan Project or the Foundry. Waker log and Choir's notebook stay untranslated.
   All-ages, non-lethal. Lines and sounds may notice; they never explain.
4. Music: instrumental only, no vocals or musical vocalisations. Label every track `terry` or `agent`
   (with tool) in `third_party_manifest.json` (`09` X5). Agent tracks are placeholders for Terry's slots.
5. **New:** label every synthetic voice clip with its source (`voSource`) the same way (`05` §7).
6. **New:** never present an automated metric or a model review as a pass in place of Terry's headset
   verdict (`09` §6). Model reviews are pairwise, both orders, never for counting or geometry (`09` X8).

## What GPT can do now (no Unity editor needed)
1. **Push the dock loader and Dockmaster lines to a `gpt/` branch.** They are not on GitHub, so this
   research used invented stand-ins. Then rewrite them with `05` §2 (diagnosis), §5 (16 worked pairs),
   §6 (work-while-talking) and §9 (checklist). Add `gapMs`/`overlapMs` and an action-beat id to each
   line's data (`04` §4.4, `05` §7.2).
2. **Route cards:** add a `moments` list to `W001.json` and `W002.json` naming the 20 moment ids from
   `03` §4 at their route positions. Do not add a new Forge category; tell Terry which existing category
   carries `ZIPTIDE: MOMENT … seen=` evidence (`03` §9).
3. **Forge V2:** read `09` §2–4. Implement X5 (music provenance) and X8 (model-review ceiling) inside the
   existing contracts. Confirm whether the category count is 30 or 31 (SCALE) so `09` can be reconciled.
4. **Art kit rules for your Blender/Tripo pipeline:** chamfer near-field edges 0.5–2 cm with weighted
   normals; wear where hands and feet touch; seam bands at wall/floor junctions; put detail at 2–20 cm
   (Quest 3S ≈ 20 pixels per degree); trim sheets with packed masks; ASTC block size by texture class
   (`01` #7–9, #19; `02` §8, §22). Propose a chamfer check for the Blender export report (PR #124 family).
5. **Levels:** frame–subject–landmark composition at every arrival; occluder-led S-bends; a known-size
   object beside every giant thing; metric doors, rails and steps (`01` #13–15, #44).

## Reconcile, don't replace
Your local relay restoration, tender, ferries, skiff and mystery call are not on GitHub. Compare them
with `03` (moments), `06` (sound identity) and `07` (skiff and zipline feel). Keep what works; list
conflicts for Terry.

## Waiting on Terry (don't build)
Frame target; striking choir references from agent docs; bake ownership and the real-time shadow; the
W001 planet size; the upper-body NPC rig; hands-at-surfaces and weight lag; loudness and voice cap;
who produces editor evidence; the moment wrapper scope; new save field and RILL lines; the W002 glyph
plate beat; synthetic voice vendor and licence. Full list: `10` §4.
