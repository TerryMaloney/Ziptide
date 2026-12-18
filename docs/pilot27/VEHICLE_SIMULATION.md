# Skiff and ship continuous checks (Pilot 27, priority 2)

**Where this stands:** both validators run on recorded tick-by-tick runs. On GitHub they have only
run on synthetic courses (`docs/pilot27/fixtures/skiff_*.json`, `ship_*.json`). They say nothing
about GPT's local skiff or ship until they read a run recorded there, either from an editor
export or from `ZIPTIDE: QTICK` log lines (below). No vehicle complaint is closed by them.

```
python3 tools/forge_quality_gate.py check run.json
python3 tools/forge_quality_gate.py telemetry logcat.txt --geometry scene_export.json --kind headset_log --out run.json
```

## Skiff

### Live defect vs latent hazard

Every tick names the system that set the skiff's height that frame (`authority`). That is how the
validator separates the two things Pilot 26 kept getting mixed up:

| Signature | Severity | Meaning |
|---|---|---|
| `SK_OVERHEAD_CAPTURE` | critical | The legacy downward ray (from 4 m above, as in `VehicleRuntime.TryGroundYAt` on GitHub main) took a bridge, roof or bank as ground **and was the movement authority that frame**. |
| `SK_LEGACY_PROBE_LATENT` | minor | The legacy ray *would* take a non-water surface here, but water owned the height. Only a hazard if the legacy path runs again. |
| `SK_AUTHORITY_VIOLATION` | major | Something other than the declared owner moved the skiff (for example a safety script snapping the transform). |
| `SK_AUTHORITY_UNLABELLED` | minor | Ticks carry an authority the validator doesn't know. Without labels the live/latent split is impossible. |

The clean skiff fixture still reports `SK_LEGACY_PROBE_LATENT` under the bridge on purpose: it
proves the validator tells the two apart.

### Everything else it checks

| Signature | What it measures |
|---|---|
| `SK_WATERLINE_LOST` | hull height vs water top + hover (major above 0.15 m, critical above 1 m) |
| `SK_LEFT_WATER` | mounted skiff over no water at all |
| `SK_VERTICAL_JUMP` | height speed above 2.5 m/s (sudden vertical displacement) |
| `SK_STATE_DESYNC` | transform vs internal state more than 5 cm apart (Pilot 26 desync) |
| `SK_RIDER_DETACHED` | rider eye more than 15 cm off the seat eye |
| `SK_HULL_PENETRATION` | hull volume inside a bank, pier, wall or boom |
| `SK_TUNNELLED` | both frames clear, the path between them through a collider (frame-time spikes) |
| `SK_CONTROLLER_LOSS_RUNAWAY` | still moving above 0.5 m/s a second after the controller dropped |
| `SK_REVERSE_WRONG_WAY` | reverse throttle moved the skiff forward |
| `SK_INVALID_EXIT` | dismount point is on water, a perch, inside geometry, under low headroom, or too high/low |
| `SK_DOCK_RECOVERY_FAILED` | recovery did not leave the skiff afloat, clear, at a dock |
| `SK_DT_SENSITIVE` | the same inputs at different frame times end more than 0.5 m apart |

Courses in the fixtures: passing under a road bridge, spawning under it, turning into a side
junction, ramming the bank, reversing, losing the controller, dismounting beside a bollard,
mounting, dock recovery, a frame spike at a boom gate, and the same straight at steady and spiky
frame times.

### One finding from GitHub source (static source analysis, confirm locally)

`VehicleRuntime.TryFindSafeDismount` on GitHub main tries four fixed offsets (1.6 m to the sides,
1.8 m fore and aft), casts down from 2 m above each, and takes the first non-water hit. It never
checks the floor around the feet, headroom, or whether the point is inside a prop. In the fixture,
a skiff 1.6 m from the bank puts the player's feet exactly on the bank edge next to a bollard
(`perch`, `inside_geometry`). The reference fix (`validated_exit`) tries a ring of points and keeps
only one that passes the same exit test. GPT's local dismount may already differ.

## Ship

All checks are in the ship's own frame, so they work whether the ship moves through the world or,
as `ShipFlightRuntime` does on GitHub, the ship and rig stay put and the world moves.

| Signature | Kind | What it measures |
|---|---|---|
| `SH_MODE_DISCONTINUITY` | run | ship jumps (over 25 m/s implied, or 15 deg) at a landed/flying change |
| `SH_CONTROL_DRIFT` | run | a helm control sits more than 3 cm from where the ship's transform puts it (world-space drift) |
| `SH_HELM_DROPPED` | run | the helm let go while the hand still gripped it, including at a mode change |
| `SH_RELEASE_IGNORED` | run | still held 0.2 s after the grip was released |
| `SH_REGRAB_FAILED` | run | a regrab did not take hold within 0.2 s |
| `SH_RIDER_NOT_FOLLOWING` | run | seated eye more than 5 cm off the seat (moving parent not followed) |
| `SH_SEAT_TRANSITION_STALL` | run | rider not at the new seat 0.35 s after a seat change |
| `SH_PASSENGER_CLIP` | run | a passenger's body (with suit and pack) inside interior geometry |
| `SH_PASSENGER_LEFT_BEHIND` | run | a standing passenger slides through the ship without walking |
| `SH_SEAT_BLOCKED` | static | a seated tall, equipped body overlaps interior geometry |
| `SH_EQUIPMENT_CLIP` | static | stowed equipment inside walls |
| `SH_RAMP_SWEEP_CLIP` | static | ramp leaf passes through interior, equipment or world geometry while deploying |
| `SH_RAMP_FOOT_UNSUPPORTED` | static | deployed ramp foot more than 15 cm off the ground, or over nothing |
| `SH_DOCK_CLEARANCE` | static | hull hits (critical) or passes within 0.5 m of (major) the dock on approach |
| `SH_CRANE_SWEEP_CLIP` | static | crane load path through the world or the docked ship |

GitHub main has no grabbable helm: its helm is TAKE THE HELM / DOCK tiles. The helm fields follow
the Pilot 27 brief's description of GPT's local ship. GPT should confirm the control and seat
names before wiring the exporter.

## Telemetry contract (`ZIPTIDE: QTICK`)

One line per frame, only while a capture is switched on (a development toggle; never in normal
play, because a line per frame is heavy on Quest). Values are Unity world metres, seconds, degrees.

Skiff:

```
ZIPTIDE: QTICK v=1 kind=skiff run=<id> t=<s> dt=<ms> pos=x,y,z yaw=<deg> auth=<authority>
  spd=<m/s> thr=<-1..1> ctl=<1|0> mounted=<1|0> state=x,y,z eye=x,y,z [ev=<event>] [exit=x,y,z] [dock=<id>]
```

- `pos` is `transform.position`; `state` is `_state.position` (or whatever the local code keeps).
- `auth` is the system that set the height this frame: `water`, `edge_block` (move refused),
  `ground_ray` (legacy probe), `safety_snap`, `physics`, `recover`, `none`.
- `ev` is `mount`, `dismount`, `dismount_blocked` or `recover`; `exit` is the dismount feet position.

Ship:

```
ZIPTIDE: QTICK v=1 kind=ship run=<id> t=<s> dt=<ms> mode=<landed|takeoff|flying|landing> ship=x,y,z yaw=<deg>
  c.<ControlName>=x,y,z ... helm=<ControlName>:<grip 1|0>:<held 1|0> seat=<seatId> eye=x,y,z
  [p.<id>.pos=x,y,z p.<id>.profile=<profile> p.<id>.moving=<1|0>] [ev=release+regrab_attempt+seat_change]
```

- `ship` and `c.*` and `eye` are in the same frame (world, or the lane root while flying).
- Geometry (hull, seats with `local` and `eye_local`, controls with `local`, interior colliders)
  comes from the scene export's `ship_runs.ship`, not the log.

`telemetry` hashes both the log and the geometry file. If the geometry is a fixture, the result
is capped at `synthetic_fixture` however real the log is.

## Known limits

- Hull is an upright box; skiff pitch/roll and ship pitch/roll are not modelled.
- Swept volumes are sampled (5 degree ramp steps, 0.2-0.25 m path steps).
- The reference controllers are simple kinematics. They exist to build fixtures, not to predict
  how the game's FlightModel feels.
- Thresholds are my starting values in `DEFAULT_LIMITS`; a document's `limits` overrides them.
