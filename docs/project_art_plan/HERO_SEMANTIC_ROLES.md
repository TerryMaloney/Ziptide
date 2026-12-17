# Hero semantic roles: body plans, marker roles and action roles

Status: **provisional** (2026-12-17). The profiles, role lists and synonyms below are a first
vocabulary. Terry ratifies or changes them; until then every list here is marked provisional in
`hero_morphology.json` and in each manifest that uses it.

## Why this exists

GPT ran the Blender export-report producer on the real SpikeStalker v03 export on 2026-12-17
(Terry's report: 13,448 triangles, 24 bones, one material, seven in-place clips, 192 sampled
frames). The checker returned **REJECTED**, and part of that rejection was the checker's fault:

- SpikeStalker is a mechanical **biped**, but the creature template asked for four quadruped feet
  (`foot_fl`, `foot_fr`, `foot_bl`, `foot_br`) and a mouth.
- Its clips are called `AimAnticipation`, `Discharge`, `Settle`, `Hit`. The checker wanted
  `attack_windup`, `attack_strike`, `attack_recover`, `hit_light` and could not tell "named
  differently" from "never animated".
- Its markers use `ANCHOR_` and `COL_` prefixes, which the checker did not understand.

The fix is to say what a role *is* and let a named reviewer approve what a file calls it, without
ever letting a missing action pass as a naming difference.

## Files

| File | What it holds |
| --- | --- |
| `hero_morphology.json` | Marker classes and prefixes, marker roles, action (clip) roles, body-plan profiles. |
| `hero_evidence_policy.json` | Names the morphology file; registers the `socket_roles` and `clip_roles` requirement kinds. |
| `tools/hero_evidence/semantics.py` | Name parsing, role matching, the two validators and the structure checks. |
| `hero_assets/<asset>.hero.json` | `morphology`, the asset's extra roles, and its `semanticMap` of aliases and waivers. |

## Body plans (morphology profiles)

A manifest declares `"morphology": [...]` with **exactly one body** and any number of **traits**.

| Profile | Kind | Required markers | Required actions |
| --- | --- | --- | --- |
| `biped` | body | head_look, foot_l, foot_r | idle, walk, turn |
| `quadruped` | body | head_look, foot_fl, foot_fr, foot_bl, foot_br | idle, walk, turn |
| `multi_legged` | body | head_look, leg_tip (at least 6) | idle, walk, turn |
| `flying` | body | head_look, body_center | idle_hover, fly_forward, turn |
| `aquatic` | body | head_look, body_center | swim_idle, swim_forward, turn |
| `mechanical` | trait | body_collider, hitbox (1 or more); `mouth` not applicable | — |
| `companion` | trait | head_look, carry_point | greet, look_at, wait |

Each profile also lists recommended roles (shown by the `roles` command, never blocking). The
asset adds its own roles in the requirement's `params.required`; SpikeStalker adds `weak_point`,
`vfx_windup`, `audio_voice` and its eight combat actions.

## How a name is matched to a role

For every required role the checker looks at the export's names in this order and stops at the
first hit:

1. **Approved alias.** `semanticMap.<sockets|clips>.<role>` lists the names, `status: approved`,
   `approvedBy` is a human reviewer from the policy (today only `terry`), and `approvedAt` is set.
   → counts as the role.
2. **Canonical name.** After removing a namespace (`Rig:`), a marker class prefix (`ANCHOR_`,
   `SOCKET_`, `COL_`, `UCX_`, `HITBOX_` …) and separators, the name is the role's own name
   (`Attack_Strike` → `attack_strike`, `ANCHOR_HeadLook` → `head_look`), or starts with the role's
   stem where the vocabulary allows it (`COL_Hitbox_Chest` → `hitbox`). Sides must agree
   (`Foot_L` is `foot_l`, never `foot_r`). Colliders only fill collider roles, anchors only anchor
   roles; bones fill a role only where the role allows bones (feet, hands, head).
   → counts as the role.
3. **Naming mismatch.** A proposed alias, or a whole-word synonym (`Discharge` for attack_strike,
   `ankle_l` for foot_l). → **INSUFFICIENT**: the export probably has it, but nobody approved the
   name. Never a pass.
4. **Absent.** Nothing matches. → **FAILED** for a required role. If the report left `boneNames`
   unmeasured and the role could be a bone, it is INSUFFICIENT instead, because absence was not shown.

Required clips must also loop where the role loops (idle, walk, run, swim, hover) and have at
least `minFrames` frames; a stub or a non-looping idle fails even with the right name.

## Aliases and waivers

Approving an alias, or waiving a role the body plan requires, is Terry's call:

```json
"semanticMap": {
  "clips": {
    "attack_strike": {"names": ["Discharge"], "status": "approved",
                      "approvedBy": "terry", "approvedAt": "2026-12-18", "reason": "The shot itself."}
  },
  "sockets": {
    "foot_l": {"notApplicable": true, "status": "approved", "reason": "...",
               "approvedBy": "terry", "approvedAt": "2026-12-18"}
  }
}
```

- An agent may write `status: proposed` with `proposedBy`; the checker warns (`ALIAS_PROPOSED`,
  `WAIVER_PROPOSED`) and treats it as a naming mismatch / still required.
- `approved` without a human reviewer and a date is a structure error (`ALIAS_APPROVAL_INVALID`).
- One name may prove one single role (`ALIAS_CONFLICT`).
- A `notApplicable` list in a requirement's params drops nothing; only an approved waiver does.
- Approvals and waivers are part of the requirement's hash, so approving one makes earlier
  evidence for that requirement **STALE** and it must be measured again.

## Engineering and visual tracks (dependencyModel 2)

Every requirement kind belongs to a track. **Engineering**: metrics, sockets, socket_roles,
clip_roles, clip_set, test_suite, frame_timing. **Visual**: artifact_set, reference_plate,
human_acceptance. A requirement may move itself to the stricter visual track, never the other way
(`TRACK_OVERRIDE_INVALID`).

With `"dependencyModel": 2`, an engineering requirement's fingerprint leaves out sources from the
stages in `engineeringExcludesStages` (today `concept`). Unity import, movement and combat tests
therefore count even while the concept images are placeholders; anything visual still rests on the
concept and stays open. The output shows both:

```
HERO_EVIDENCE_LOCAL_VERDICT spike_stalker=INCOMPLETE engineering=incomplete visual=incomplete exit=3
```

The overall verdict is unchanged: accepted only when everything, including Terry's headset
verdicts, is satisfied. Manifests without `dependencyModel` keep the old strict rule (model 1);
Pilot 13 stays on model 1 and stays rejected.

## Commands

```
python tools/hero_evidence_gate.py roles spike_stalker --report <blender report json>
python tools/hero_evidence_gate.py new --template creature --asset-id <id> --morphology biped,mechanical
```

`roles` prints, per required and recommended role, whether it is canonical, an approved alias, a
naming mismatch or absent, and which name it matched. Use it to decide which aliases to propose.

## Producer flags for ANCHOR_/COL_ naming

The Blender producer keeps every empty as a marker and, from this version, every mesh whose name
starts with `COL_` or `UCX_` (change with `--collider-prefix`) as a marker too; collider meshes are
left out of triangle, vertex, material and skinning counts. For SpikeStalker pass
`--forward-socket ANCHOR_HeadLook` so the forward axis can be measured.
