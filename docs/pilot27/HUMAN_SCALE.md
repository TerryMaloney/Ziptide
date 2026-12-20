# Human-scale spatial validation (Pilot 27, priority 1)

**Where this stands:** built and tested on GitHub against synthetic fixtures only. Nothing here has
run on a real Ziptide scene yet. It becomes scene evidence when GPT's local exporter writes the
`human_scale` section described in `QUALITY_EXPORT_SCHEMA.md`. GPT's local checkout may already
have different door, corridor and ship sizes from GitHub `main`; every number in a report comes
from the document it read, never from GitHub defaults.

```
python3 tools/forge_quality_gate.py check EXPORT.json --json-out report.json
python3 tools/forge_quality_gate.py profiles
python3 tools/forge_quality_gate.py selftest
```

## Two questions per element

1. **Forge comfort rule** for the element's classification. Missing it is `major`, or `minor` when
   the rule set is still provisional.
2. **Body fit and reach** for every configured player. A body that cannot pass, stand, turn or reach
   is `critical` (a child who cannot reach an adult control is `major`).

## Rule sets (independently configurable)

| Classification | Door | Corridor | Stair at hand height | Route headroom | Turning | Ramp max / transition | Landing | Status |
|---|---|---|---|---|---|---|---|---|
| `interior` | 1.2 x 2.2 m | 2.5 m | 1.0 m | 2.10 m | 1.5 m | 10 / 6 deg | 1.2 m | Forge rule (current) |
| `small_vehicle_gate` | 0.9 x 2.0 m | 1.2 m | 0.8 m | 2.0 m | 1.2 m | 12 / 8 deg | 1.0 m | **provisional placeholder** |
| `outdoor` | 1.5 x 2.5 m | 3.0 m | 1.2 m | 2.5 m | 2.0 m | 12 / 6 deg | 1.5 m | **provisional placeholder** |

Only the first row comes from the Forge rules in the Pilot 27 brief. The ramp, turning and landing
values in every row, and the whole of the other two rows, are my placeholders; findings against them
are reported `minor` and say "provisional". Override any value per document:

```json
"rules": {"small_vehicle_gate": {"door_width": 0.85, "provisional": false}}
```

## Player profiles (defaults; override with `player_profiles`)

| Profile | Posture | Head top (m) | Body width (m) | Depth incl. pack (m) | Arm reach (m) | Turning radius (m) |
|---|---|---|---|---|---|---|
| child | standing | 1.25 | 0.32 | 0.20 | 0.52 | 0.19 |
| short_adult | standing | 1.52 | 0.40 | 0.25 | 0.63 | 0.24 |
| average_adult | standing | 1.75 | 0.48 | 0.28 | 0.72 | 0.28 |
| tall_adult | standing | 1.95 | 0.53 | 0.31 | 0.80 | 0.31 |
| tall_adult_equipped | standing | 2.01 | 0.65 | 0.61 | 0.80 | 0.56 |
| seated_player | seated | 1.34 | 0.48 | 0.28 | 0.72 | 0.28 |
| standing_player | standing | 1.75 | 0.48 | 0.28 | 0.72 | 0.28 |
| leaning_player | leaning (0.30 m) | 1.75 | 0.48 | 0.28 | 0.72 | 0.28 |

These are round planning numbers, not measurements of anyone. `tall_adult_equipped` adds a 6 cm
helmet, a 30 cm backpack that rises 40 cm above the shoulders and 12 cm of suit width. Both hands
are modelled from shoulder points half a shoulder-width either side of the body centre; a control
can require `either`, `both`, `left` or `right`.

## What each check measures

| Element | Measured from colliders when not given | Signatures |
|---|---|---|
| Doors, boarding gates | clear width at body heights, clear height | `HS_OPENING_NARROW`, `HS_OPENING_LOW`, `HS_BODY_BLOCKED` |
| Corridors | width below the local ceiling at knee, hip, shoulder and head of every body; headroom; suited body at shoulder height | `HS_CORRIDOR_NARROW`, `HS_HEADROOM_LOW`, `HS_HEAD_STRIKE`, `HS_EQUIPMENT_INTERFERENCE` |
| Stairs | width at hand height along the nosing line; soffit clearance | `HS_STAIR_NARROW`, `HS_HEADROOM_LOW`, `HS_HEAD_STRIKE` |
| Ramps | segment slope, slope change at each vertex, level landing length, headroom | `HS_RAMP_STEEP`, `HS_RAMP_ABRUPT_TRANSITION`, `HS_RAMP_NO_LANDING`, `HS_HEADROOM_LOW` |
| Controls | distance from each shoulder, lean needed, eye line and hand path through geometry, height | `HS_CONTROL_UNREACHABLE`, `HS_CONTROL_LEAN`, `HS_CONTROL_OCCLUDED`, `HS_CONTROL_LOW` |
| Turning spaces | free radius at body heights against each body's turning sweep | `HS_TURNING_TIGHT`, `HS_TURNING_BLOCKED` |
| Moving doors | swing arc or slide path, sampled, against walls (frame excluded) and standing zones | `HS_DOOR_SWEEP_CLIP`, `HS_DOOR_SWEEP_PLAYER` |
| Climb crests | hold-to-hold gaps per body, kneeling and standing headroom past the lip, top-out depth | `HS_CLIMB_GAP`, `HS_CLIMB_CREST_BLOCKED`, `HS_CLIMB_CREST_LOW`, `HS_CLIMB_TOPOUT_SHALLOW` |

Width is measured only below the local ceiling, so a low beam reports as a headroom defect, not as
a zero-width corridor.

## Fixtures

`docs/pilot27/fixtures/human_scale_failing.json` is an MK2-style deck with one of each defect:
0.9 x 2.0 m crew door, 1.4 m corridor with a 1.95 m pipe beam and conduits at shoulder height, a
0.85 m stair under an upper-deck soffit, a 16 degree cargo ramp with no landings, a helm throttle
1.1 m away behind a console hood, a crew door that swings into its own use spot and a locker, a
skiff gate sized for nobody tall, and a shanty climb with a 1.1 m hold gap under an overhang.
It raises 21 signatures. `human_scale_passing.json` is the same deck fixed and raises none.

## Known limits

- Upright yaw-only boxes, like the Pilot 26 checks. A sloped ceiling exports as several boxes.
- Reach is a straight line from the shoulder; it does not model elbows around obstacles.
- The checks find geometry that cannot fit a body. They cannot say a space feels cramped,
  which stays Terry's call on the headset.
