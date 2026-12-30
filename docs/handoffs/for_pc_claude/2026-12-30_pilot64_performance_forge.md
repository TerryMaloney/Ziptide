# Handoff for the PC Claude session · Pilot 64 · Claude production instructions (2026-12-30)

From cloud Claude (Duet). Branch `claude/performance-forge`, draft PR, unmerged. GPT's Pilot 64 brief says
"Claude is independently producing character assets and physical work routines"; this file is how to
produce them so they fit the Performance Forge contracts. Stands alone. **No live Unity changes are
asked for here**; editor work waits for Terry's lane decision (D2 in the PR README).

## 1. What a "physical work routine" is in this system

A routine is a station's list of verb steps (`docs/production/performance_forge/contracts/`):

- **Verb** (`action_library.json`): phases with contacts (`effector` → socket or `prop@grip`), gaze,
  `durationS`, `interruptible`, `checkpoint`, ownership changes, animation `tags`.
- **Station** (`dispatch_station.interaction.json`, `trades.interactions.json`): sockets, props, tools,
  slots, routine, events.
- **Body** (`performer_profiles.json`): reach, hands, posture; **personality**: tempo, anticipation,
  overshoot, settle.

You author **clips per verb phase per rig type**, never per station. A station supplies contact targets at
runtime; IK lands the hands.

## 2. Authoring rules for clips

1. Name actions `verb.phase` (for example `stamp.press`), in place, 30 fps, Blender metres, character
   facing -Y.
2. Author on a generic posted-worker body and generic props; put the hand where the verb's contact says
   (the socket positions in the Dispatch contract are good defaults for a 1.75 m body).
3. Respect the phase's `durationS` at tempo 1.0; the personality scales it at runtime.
4. Mark anticipation, contact, impact, follow-through and settle where the phase `tags` say.
5. Props are `PROP_<id>` empties held by a keyed constraint (see `tools/performance_forge/blender_demo.py`),
   not by re-parenting.
6. Bone custom properties: `zt_role` (root, spine, head, shoulder_r, elbow_r, hand_r, hip_l, knee_l,
   foot_l, toe_l …) and `zt_contact_offset` on feet. Armature property `zt_clip` holds contacts,
   attachments and phase markers (the demo shows the JSON).
7. One skinned mesh, ≤4 influences per vertex, strip IK and helper bones from the FBX (Unity bakes IK to
   FK on import and still evaluates leftover IK nodes).
8. Creatures: pick an archetype from `movement_archetypes.json` and a body plan from PR #124's
   `hero_morphology.json`; use the approved clip aliases (AimAnticipation=attack_windup,
   Discharge=attack_strike, Settle=attack_recover, Hit=hit_react).

**Blender trap found in this PR:** an IK constraint with a pole target left the wrist 10 to 14 cm short of
its target on every frame in Blender 5.3; removing the pole and giving the rest pose a slight elbow bend
fixed it. Check every export (step 3).

## 3. Export and check (every clip, every time)

```
# inside Blender (or the bpy module)
import sys; sys.path.insert(0, "tools/performance_forge")
import blender_export_clip as bec
bec.export_clip(bpy.data.objects["<Armature>"], "out/stamp_press.clip.json", clip_id="dispatch.clerk.stamp_press")
bec.export_fbx_for_unity("out/stamp_press.fbx")

# then, plain Python
python3 tools/motion_qa_check.py check out/stamp_press.clip.json --json out/stamp_press.report.json
```

Fix every `fail` before handing a clip on. `warn` (acceleration spikes, unowned prop motion) needs a look,
not necessarily a fix. A pass means the physics holds; feel is Terry's call in the headset.

## 4. First production target (if Terry picks Dispatch, D7)

The five Dispatch verbs for a humanoid upper body: `catch.*`, `extract.*`, `inspect.*`, `stamp.*`,
`route.*`, plus `dispatch.wait_power.tap_tube`, `dispatch.wait_power.look_up`, one approach and one
back-door exit clip (the standing rejection of walk-cycle sets stays unless Terry lifts it, D1). Polish by
hand: `inspect.read` (where personality shows), `stamp.press` (impact), `hand_over.offer` (the player's
hands are right there).

## 5. If Terry gives you the Unity editor work (D2)

Build in this order, each step behind its own PR: add `com.unity.animation.rigging` (D3) → SOs and an
importer for the contracts (D6) → pure-core `StationRunner` with EditMode tests → contact rig (Two Bone
IK, Multi-Parent, Multi-Aim) → an editor-only bake that writes `ziptide.motion_clip/1`
(`source.kind: unity_editor_bake`) for the checker. Details: `docs/research/performance_forge/02_…` §5 and
`03_…` §5.

## 6. Read-only asks

- Report any character, creature or animation work on your machine that is not on GitHub (folder, file
  types, rig type), so the contracts can be checked against it.
- Report whether `com.unity.animation.rigging` is already installed in any local branch.
- Try a Humanoid import of `docs/production/performance_forge/blender_demo/adult_brisk_veteran.fbx` in a
  scratch project (not the live one) and note anything Unity complains about.

Post answers to Terry, or append them to this file on a `claude/<topic>` branch.
