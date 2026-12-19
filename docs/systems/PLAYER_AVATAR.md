# Player avatar: the salvage suit

The player character as other players see them, and as you see your own body in first person.
Owner: Claude (art and avatar lane). Networking, room flow and scoring are GPT's; GPT feeds poses into
this avatar.

## What ships

| | |
|---|---|
| Prefabs | `Assets/Ziptide/Resources/Avatars/SuitAvatar_goliath.prefab`, `SuitAvatar_apex.prefab` |
| Load by id | `SuitAvatar.Spawn("goliath" \| "apex", parent)` (Resources, no hard prefab refs) |
| Component | `Ziptide.Gameplay.SuitAvatar` (`Gameplay/Runtime/Player/Avatar/SuitAvatar.cs`) |
| Body estimate | `Ziptide.Gameplay.SuitBodySolver` (pure, EditMode-tested) |
| Meshes | `Assets/Ziptide/Avatars/Meshes/SuitAvatarParts.fbx`, built by `tools/art_pipeline/avatar/build_suit_avatar.py` (Blender, original geometry: no third-party assets) |
| Materials | `Assets/Ziptide/Avatars/Materials/Suit_*.mat` (URP Lit) |
| Rebuild prefabs | menu **Ziptide > Avatars > Build Suit Avatar Prefabs** (`SuitAvatarAuthor.EnsureAuthored`) |

**Looks** (Terry's concept sheets in `concepts/cal_goliath_suit/`):

- `goliath`: Goliath Salvage Rig Mk IV. Round bubble helmet with green visor, olive chest rig, twin
  O2 tanks, orange hazard tape on shoulders, wrists, thighs and knees.
- `apex`: Apex-Goliath hybrid. Faceted angular helmet with a glowing visor band and crest, dark armour
  plates, slim pack, cyan light strips.

The two differ in helmet shape, chest and back silhouette, and warm against cold accent colour, so they
read apart across an arena. Limbs, gloves (from `cal_first_person_hands_v1`) and boots share meshes.

## Frame, scale, anchors

- Units are metres and the scale is 1. **+Z is forward, +Y is up, +X is the avatar's right.**
- The prefab root is the point on the floor under the eyes. Its rest pose stands there facing root +Z.
- Every part is a direct child of the root and is placed in WORLD space each frame, so the root may sit
  anywhere. Don't scale the root: the body is built from the real metre measurements below.

| Child | Anchor (its origin) | Feed it |
|---|---|---|
| `Helmet` | the EYE point | the headset pose (XR camera transform) |
| `Hand_L`, `Hand_R` | the controller GRIP pose | each XRI controller transform (left/right) |
| `Torso`, `Pelvis` | waist pivot | solved |
| `UpperArm_*`, `Forearm_*`, `Thigh_*`, `Shin_*` | the joint they hang from, bone along local +Z | solved |
| `Foot_*` | ankle, toe along +Z | solved |

Proportions (`SuitBodyDims.Default`): eyes 1.65 m, eyes to neck (0, -0.13, -0.08) in head space, torso
0.46 m, shoulders ±0.19 m, upper arm 0.29 m, forearm 0.27 m, grip to wrist (0, 0.01, -0.075) in hand
space, hips ±0.095 m, thigh 0.465 m, shin 0.455 m, ankle 0.08 m.

## Feeding poses (GPT)

Remote players: one avatar per peer, fed from `PlayerPoseMsg`.

```csharp
var avatar = SuitAvatar.Spawn(lookIdForThisPeer);          // "goliath" or "apex"
// every time a pose arrives (any rate; 20 Hz today), world space:
avatar.SetTrackedPose(m.headPos, m.headRot,
                      m.lHandPos, m.lHandRot, leftTracked,
                      m.rHandPos, m.rHandRot, rightTracked);
// after a respawn or teleport:
avatar.Snap();
// when the peer leaves:
Destroy(avatar.gameObject);
```

- **Smoothing:** the avatar eases toward each new pose (`remoteSmoothing`, 18/s), which hides a 20 Hz
  feed. The first pose, and the first after `Snap()`, are applied instantly.
- **Tracking loss, the lightweight fallback:** pass `leftTracked/rightTracked = false` for a hand with no
  trustworthy pose. It drops to the avatar's side over 0.25 s and comes back when tracking returns. If
  no pose arrives at all for `handStaleSeconds` (0.5 s), both hands rest while the body holds its last
  pose. Removing a peer that has gone quiet (3 s in `PvpOnlinePresence`) stays the presence layer's job.
- **Hands are authoritative:** a hand always sits exactly on its controller pose, because that is where
  the gun is. If a player reaches further than the suit's arm, the arm goes straight toward the hand and
  `LastPose.rightReachClamped` is true.
- **Floor:** the feet stand on whatever a downward raycast from the head hits (`floorMask`); with no hit
  they stand at head height minus 1.65 m.
- `PlayerPoseMsg` has no tracked flags today. Until it does, pass `true` for both hands (the controller
  pose is always sent).

Local player (first person):

```csharp
var me = SuitAvatar.Spawn(myLook);
me.BindLocal(xrCamera.transform, leftController.transform, rightController.transform);
```

PlayerAvatarRig.Wear binds both controllers. BindLocal renders only the two glove branches for the owner. Other suit parts still pose; unbinding restores previously visible renderers. Separate preview and network instances retain full armor. See ../project_art_plan/ANTIGRAVITY_HERO_BRIEFS.md.

## Budget (actual)

| Look | Triangles | Materials | Renderers | Colliders |
|---|---|---|---|---|
| goliath | 10,528 | 10 | 15 | 0 |
| apex | 9,240 | 10 | 15 | 0 |

Shadows are off and probes are off. Eight players come to about 85k triangles. If the arena needs more
headroom, the next step is a reduced LOD1 (helmet and torso), not removing parts.

## Captures

Front, side, back (`docs/systems/player_avatar/front.png`, `side.png`, `back.png`): goliath on the
right of the front view, apex on the left. In game (`in_game_toxic_city.png`): both suits on the
Dispatch approach in Toxic City, goliath aiming two-handed, apex waving with the left hand untracked
(resting by the fallback).

Known polish items: a small jagged seam where the upper arm meets the elbow cap; no LOD yet; flat
materials (no texture maps).

## Verified and not verified

- Verified in the editor: EditMode tests (`SuitAvatarTests`: solver behaviour, both prefabs' anchors,
  budget, no colliders, looks differ, the remote pose lands on the helmet and hands, local mode hides the
  helmet) and front, side, back and in-scene captures.
- **Not verified on Quest:** frame cost with several avatars, how the emissive accents read through the
  headset, the feel of first-person arms, and the solver against real head and hand motion. GPT's
  `ConquestHandoffTests` (PlayMode, on GPT's branch) should run once the avatar is wired into the presence
  layer.
