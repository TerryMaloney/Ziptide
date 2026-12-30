# 03 · Animation production automation and the Blender-to-Unity workflow

**Pilot 64, sections 3 and 7 (workflow).** The cheapest sustainable pipeline for a tiny team, with the
licence and hardware facts that decide it, and a Blender-to-Unity workflow demonstrated in real Blender.
Labels as in `01`.

**What this file does not repeat.** PR #134 `research_notes/B_assets_and_vlm_qa.md` already evaluated
Tripo, Meshy, Rodin, Hunyuan3D, Mixamo, AccuRIG, Rokoko Vision, FreeMoCap, UniRig, Puppeteer and
HY-Motion (with sources). PR #122 `CREATURE_PIPELINE_HANDOFF.md` has the nine-stage concept-to-creature
process. This file adds the motion side: what produces clips, what is licence-safe for a commercial game,
and how clips become checkable evidence.

---

## 1. The recommendation

**Generate first-pass clips from the contracts in Blender, polish only what the headset says matters, and
check every export.** Concretely:

1. **Contract** (station JSON) → `validate-interaction` (does every body reach every socket).
2. **First pass from data, in Blender, by script.** The verb gives the phases and timing, the station gives
   the socket positions, the body gives the rig size, the personality gives the tempo. A Blender script
   keys IK targets at the sockets with that timing and bakes. Demonstrated in this PR
   (`tools/performance_forge/blender_demo.py`, §3) [MEAS-LOCAL].
3. **Base library for generic motion** (idle variants, stand, walk if D1 allows) from Mixamo or AccuRIG:
   free, humanoid only (PR #134 notes B, sources 16 and 17). Retarget with Unity's Humanoid Avatar.
4. **Polish by hand where it shows**: Blender keyframes on the phases the player watches (inspect, press,
   hand-over). Cascadeur is optional and paid (decision D4).
5. **Export FBX for Unity and a sampled clip JSON** for the motion checker (`blender_export_clip.py`).
6. **Check** with `tools/motion_qa_check.py check` (offline, seconds).
7. **Unity import, then a second check from an editor bake** (records what the IK actually did at the real
   station); this needs the editor owner (decision D2).
8. **Headset** (Terry): feel, timing, readability. The checker never replaces this.

## 2. Tools: licence, cost, hardware, verdict

Only rows with a new fact are sourced here; the rest cite PR #134.

| Tool | Produces | Commercial use for ZIPTIDE | Cost | Runs on | Reproducible | Verdict |
|---|---|---|---|---|---|---|
| **Blender (Python, IK, NLA, FBX)** | rigs, keyed and IK-baked clips, FBX, the clip JSON | Blender is GPL; output files are the user's (Blender Foundation licence FAQ, not re-read this pass) [FACT-DOC, not re-verified] | free | PC; also runs headless in the cloud as the `bpy` module (this PR used bpy 5.3.1) [MEAS-LOCAL] | yes: scripts in the repo | **Core.** |
| **Unity Humanoid retargeting** | one clip on many humanoid bodies | part of Unity | free | editor | yes | **Core for humanoids**; keeps pose, not contact (fixture 07) [PF18, MEAS-LOCAL]. |
| **Unity Animation Rigging** | runtime IK, aim, multi-parent, damped transform | Unity package | free | Quest (Burst jobs; cost unmeasured on Quest) | yes | **Core**; not in the project yet (D3) [PF11]. |
| **Mixamo** | humanoid clips, auto-rig | free and royalty-free for games; bipedal humanoids only | free | web | download is fixed | **Use for generic humanoid idles** (PR #134 notes B [16]). |
| **AccuRIG 2.0** | humanoid auto-rig, about 32 free motions | free; ActorCore account to export | free | Windows | yes | Optional (PR #134 notes B [17]). |
| **Cascadeur** | physics-assisted keyframing and AutoPosing | **Free plan: non-commercial only**, export .casc only, 300 frames and 120 joints per scene. **Indie:** commercial use if revenue or funding is under $100k per year; site shows $8/month billed yearly ($96/year) or $19 monthly, sale prices lower. The page also carries an older line that conflicts with the plan listing [PF24, page read] | paid for us | Windows, macOS, Linux | yes | **Only with Terry's yes (D4)**; not needed for the first pilot. |
| **Rokoko Vision** | video mocap | free tier 30 s per month, no custom retarget; Basic $10 to $12 per month | paid for us | web | no (cloud) | Skip (PR #134 notes B [19]). |
| **FreeMoCap** | multi-camera markerless mocap | AGPLv3 software (alpha); the recordings are our own data [INF: AGPL covers the program, not its output] | free | local PC, webcams | yes | **The only licence-clean local video route found.** Pilot only after D5 (PR #134 notes B [20]). |
| **WHAM** | single-video world-grounded human motion | code MIT, but needs the SMPL body model: "you need to register for SMPL" [PF22, page read]; the SMPL-X model licence allows "non-commercial scientific research" only and prohibits "incorporation in a commercial product" [PF20, page read]; commercial licences via Meshcapade [PF20b] | free code, paid model licence | GPU (VRAM not measured) | yes | **Blocked for shipping** unless a SMPL commercial licence is bought (D5). |
| **GVHMR** | single-video world-grounded human motion | own licence: education, research and non-profit only; commercial use by email to the authors [PF21, LICENSE read] | n/a | GPU | yes | **Blocked for shipping.** |
| **MoMask** (text to motion) | humanoid motion from text | code MIT; depends on SMPL, SMPL-X and datasets with their own licences [PF23, page read] | n/a | CPU demo possible ("No GPU is required") | yes | **Research only** (SMPL and dataset licences) [INF]. |
| **HY-Motion 1.0** (text to motion) | humanoid motion from text | Tencent licence terms per PR #134 notes B [23] | n/a | GPU | yes | Research only until its licence is read for game use. |
| **Meta Movement SDK** | body and face tracking of the *player*, retarget samples | Oculus SDK licence [PF25, page read] | free | Quest | n/a | Not a content tool for NPCs; ignore for this pilot. |
| **Tripo rig and animate** | auto-rig types beyond humanoid, preset clips | free plan outputs not licensed for commercial use (PR #134 notes B [1]) | paid | cloud | partly | Already in PR #122's creature route. |
| **Final IK and other Asset Store IK** | runtime IK | paid | paid | Quest | yes | **Excluded** (no paid services); Animation Rigging covers the need. |

**The licence finding that matters most.** Almost every open video-to-motion and text-to-motion model of
the last few years outputs or trains on the SMPL family of body models, and the SMPL-X model licence
forbids commercial products [PF20]. A model's MIT code licence does not clear that. For a commercial game
the safe local routes are hand keying, contract-driven generation, Mixamo-style libraries with game
terms, and markerless capture that does not depend on SMPL (FreeMoCap) [INF, from PF20 to PF23].

**Local RTX 3060 12 GB.** Blender, FreeMoCap and the motion checker fit easily [INF]. WHAM and GVHMR
inference memory was not measured; do not plan around them anyway (licence). Nothing in the recommended
pipeline needs a GPU.

## 3. Demonstrated: contract to clip to check, in real Blender

`tools/performance_forge/blender_demo.py` (Blender 5.3.1 as the `bpy` module, run in the cloud):

1. reads `dispatch_station.interaction.json` (sockets) and `action_library.json` (the stamp verb's
   phase durations);
2. builds a posted-worker rig for two bodies (`humanoid_adult`, `humanoid_short`), an IK arm, and a stamp
   prop that attaches to the hand by a keyed Copy Location constraint;
3. keys the IK target at the dock, windup, pad and dock again, using each phase's mid duration scaled by
   a personality tempo (`brisk_veteran` 1.25 → 62 frames; `careful_rookie` 0.8 → 80 frames);
4. writes FBX with this pipeline's Unity settings and a `ziptide.motion_clip/1` JSON with phase markers;
5. `motion_qa_check.py check` derives 4 contract contacts and passes both.

**It caught real bugs on the way** [MEAS-LOCAL]:

- the generator's first rest pose put the fingertips inside the counter for 19 frames
  (`collider_penetration`, 6 findings);
- Blender's IK with a pole target in this setup left the wrist 10 to 14 cm short of the target on every
  frame (debug run: 0.121 m at frame 1); the stamp then snapped 10 cm into the hand at attach
  (`discontinuity`). Removing the pole and giving the rest pose a slight elbow bend fixed both
  (0.000 m). The pole-target cause was not investigated further; treat pole setup as a known trap.

Outputs are committed in `docs/production/performance_forge/blender_demo/` (clips, reports, FBX) so the
editor owner can try a Humanoid import without building anything.

## 4. Blender-to-Unity workflow (the rules the scripts encode)

| Step | Rule | Why |
|---|---|---|
| Units and axes | metres; character faces -Y in Blender; export `axis_forward='-Z'`, `axis_up='Y'`, `apply_scale_options='FBX_SCALE_ALL'` | Unity Y-up, +Z forward; the clip JSON uses Unity axes (x, y, z) = (-x, z, -y) of Blender |
| Bones | `add_leaf_bones=False`, `use_armature_deform_only=True`, primary axis Y, secondary X | no stray end bones; IK and helper bones stay out (Unity bakes IK to FK on import and still evaluates leftover IK nodes [PF16]) |
| Skin | one skinned mesh per character, ≤4 influences per vertex | Unity guidance [PF16]; PR #132 04 §5 |
| Clips | one action per `verb.phase` or per verb with phase markers; 30 fps; in place (root motion only for approach and exit) | the runner advances on phase markers; contact IK is relative to the station, not the clip |
| Baking | `bake_anim=True`, step 1, `bake_anim_simplify_factor=0.0` for contact-critical clips | simplification moves contact frames |
| Markers | Blender timeline markers → phase markers in the clip JSON and AnimationEvents in Unity | one source for both |
| Props | `PROP_<id>` empties; held by a keyed constraint, not by parenting changes | the exporter samples them; Unity re-creates the hold with Multi-Parent |
| Custom properties | bone `zt_role`, `zt_contact_offset`; armature `zt_clip` (contacts, attachments, interaction) | the exporter writes them into the clip JSON |
| Unity import | Humanoid for humans (shared Avatar), Generic for creatures; keyframe reduction with tight error for contact clips | contact accuracy survives compression; check with an editor bake |
| Check | `motion_qa_check.py check` on the Blender export, then again on a Unity editor bake | the first finds authoring errors, the second finds runtime IK and station placement errors |

The option names above are the ones Blender 5.3's FBX exporter accepted in this PR's run
(`export_fbx_for_unity`). Blender's manual now lists the FBX add-on page as "FBX (Legacy)" in its
development docs [PF29, listing only; page not readable here], so re-check the options when Blender
ships a new FBX exporter.

## 5. Proposed Unity editor bake (not built; for the editor owner)

An editor-only script plays a character's routine at a station in Play mode, samples bone and prop world
positions every frame (after Animation Rigging has run), and writes the same `ziptide.motion_clip/1` JSON
with `source.kind = "unity_editor_bake"` and the phase markers the runner fired. That one file lets the
offline checker verify what the player would see, including IK and the real socket transforms.
