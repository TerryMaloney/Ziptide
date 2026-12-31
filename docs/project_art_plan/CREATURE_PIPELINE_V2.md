# Creature pipeline v2: gated by Terry's eye, never built from an empty scene (2026-12-31)

**Status:** proposed, docs only. Stacked on PR #122 (`CREATURE_PIPELINE_HANDOFF.md`). Where this file and
§3 of that handoff differ, this file wins. Nothing here has been installed, bought or tried.

**Inputs.** (1) The Dec 16 review in `CREATURE_PIPELINE_HANDOFF.md`. (2) The PC Claude session's research
note `RESEARCH_20261231.md` (in Terry's Google Drive, written after Terry turned down Kedgeback v01 on
looks). Claims from that note are marked *(PC note)*; it holds the full source list.

## 1. What Kedgeback v01 taught us

| Lesson | What went wrong *(PC note)* | Rule from now on |
|---|---|---|
| Typed, not sculpted | Body was placed as shapes by coordinates from an empty scene | Never start from an empty scene: start from image-to-3D output or a licensed anatomical base |
| Missing views | Three hero pictures, no side, front or back; everything else was guessed | No 3D work until a matching turnaround (side, front, back, top, head) is approved |
| Late comparison | Animation, sizes and export were built on a body nobody had approved, then the rebuild was squeezed onto the same skeleton | Each step waits for Terry's yes on the step before it |
| Typed motion | No footage or capture; foot-slide and joint checks passed but say nothing about looking like an animal | Every core clip is matched side by side to chosen real footage |
| Self-grading | The builder judged and approved its own work | The builder never grades: another agent compares it blind with the drawing, then Terry decides |

Why the Signal Keeper went better *(PC note)*: one detailed character drawing with sizes measured off it,
and a head compared at every stage. A coat hid most anatomy and it mostly stands still; a bare
four-legged runner hides nothing, so the same method alone is not enough for creatures.

Outside evidence *(PC note, heads only, so a strong hint for creatures)*: in the BlenderFaceBench study,
agents editing an existing average head scored about three times better than agents starting from an
empty scene, and a single-picture image-to-3D result scored below the unedited average head. More
repair rounds did not reliably help, and some runs handed in a version worse than their own best.

## 2. The process

Each gate is **Terry's yes on a picture or clip**. Number checks only guard against breakage; they never
pass a step on their own. No later work starts before a gate is passed.

| Step | Work | Gate (Terry looks at) | Maps to Dec 16 stage |
|---|---|---|---|
| 0 Contract | Id, height, body type, moving parts, attacks, tells, clip list, budget tier | Contract signed | 1 |
| 1 Drawing | One hero, then side, front, back, top and head views in a neutral stance | Approves the design | 2 |
| 2 Rough form | 3 or 4 grey bodies from those views (image-to-3D tool, or a licensed animal base). Never empty | Grey models beside the drawing from every side; picks one or none | 3 |
| 3 Sculpt | Fix anatomy, face, paws or feet; keep every version | Grey turntable and face close-up | new |
| 4 Game model | Clean mesh with joint loops, detail baked from the sculpt, one material, then paint | At game size in Unity on Quest settings | 4, 5 |
| 5 Motion test | Skeleton plus walk, run and one attack, each matched to chosen footage | Side by side with the footage | 6, 7 |
| 6 The rest | Other clips, LODs, sounds, Unity prefab, sockets | Headset | 7, 8, 9 |

Rules:
- At most three repair rounds per step, then change method instead of trying harder.
- Keep every version, so a worse round can be rolled back.
- The builder (whichever agent made it) does not grade. GPT or Antigravity compares it blind with the
  drawing; Terry decides.
- Robots and droids keep the Dec 16 route: split into parts, rig by pivots, no smooth skinning.
- The Dec 16 Unity rules still hold: the visual never owns health, AI, targeting, rewards, saves or
  networking; one shared Animator template with per-creature clips.

## 3. Tools, with licence flags *(PC note; nothing checked here at the source yet)*

| Job | Option | Flag |
|---|---|---|
| Drawing to 3D | Tripo (online, paid plan) | Needs Terry's account. Reviews put it near $20 a month with commercial use on paid plans; confirm on Tripo's own pricing page before relying on that. Gmail shows no Tripo mail in the last 90 days, so it may not be set up |
| Drawing to 3D | TRELLIS.2 (Microsoft, MIT) | Depends on nvdiffrast, which is non-commercial. Settle that before shipping any output. Official build wants 24 GB and Linux; community builds claim 12 GB |
| Drawing to 3D | Pixal3D (Tencent ARC, listed MIT) | Dependencies not checked; fit on the 12 GB card not confirmed |
| Drawing to 3D | Hunyuan3D | Stays on Terry's existing licence hold |
| Drawing to 3D | BLIP-3D | Non-commercial: ruled out |
| Skeleton | Rigify (in Blender), UniRig (MIT) | Rigify as default; UniRig for odd bodies |
| Motion by hand | Cascadeur Pro | Paid. PR #139 recommended skipping Cascadeur Indie; Pro is a separate decision, only if motion stays weak after the trial |
| Motion from video | MoCapAnything V2 (MIT) | Trained on Truebones animal motion with its own terms; check those first |
| Animal capture sets | MANN dog, PhysFauna | Non-commercial: study only |
| Bought animal pack | Unity Asset Store big-cat packs | Unity's store terms bar using assets as inputs to AI programs; an agent reshaping a bought model may break them. Get a clear answer first, or use a commissioned artist |

## 4. First trial (proposed, waits on Terry)

One creature, one approved drawing set, grey bodies only, no animation:
- **A:** Tripo from several views (needs a Tripo account).
- **B:** a local, permissively licensed image-to-3D tool from the same views (licence flags above).
- **C:** a human-made animal base with a clear licence, reshaped.

All three rendered in one picture at the same angles. Terry picks a route, or rejects all three.
The drawing set (step 1) comes first in every case, and costs nothing.

## 5. Open decisions for Terry

1. How the first trial runs: all three routes, or the free routes (B and C) only.
2. Which creature goes first (Kedgeback v02 is the obvious candidate).
3. Who compares blind at the gates: GPT or Antigravity.
