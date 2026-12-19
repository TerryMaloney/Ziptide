# Interface and arm-HUD audit (Pilot 27, priority 4)

`tools/forge_quality/interface.py` reads an `interface` section: world-space text, panels, symbols and controls as
the exporter sees them, an optional interaction event log, and an optional arm-HUD block with pose trajectories.
Field names are in `QUALITY_EXPORT_SCHEMA.md`.

**What it never judges:** font size, contrast, whether text is legible at a distance, whether a panel looks good,
how a control feels to press. Those stay human acceptance items for Terry on the headset.

## What it catches

| Signature | Meaning | Needs |
|---|---|---|
| `UI_TEXT_MIRRORED` | text or a canvas reads mirrored from an intended approach point (faces away, or negative scale) | element axes + approach points |
| `UI_TEXT_HIDDEN` | single-sided text faces away, so it is not drawn at all | same + `double_sided: false` |
| `UI_TEXT_UPSIDE_DOWN` / `UI_TEXT_SIDEWAYS` | rotated more than 135 / 45 degrees as the reader sees it | same |
| `UI_TEXT_GRAZING` | read too far off its face (minor, default 60 degrees) | same |
| `UI_SYMBOL_INVERTED` | an arrow points more than 90 degrees away from what it indicates | `glyph_dir` + `points_to` |
| `UI_DUPLICATE_OWNER` | two elements fill one role in the same state (competing menus) | `role`, `owner`, `active_in` |
| `UI_NO_DISMISS` | a panel follows the player or blocks the view and cannot be closed | `follows_player`/`blocks_view`, `dismiss` |
| `UI_VOLUME_OVERLAP` | interaction volumes of two live controls overlap | volumes + states |
| `UI_CONTROL_UNREACHABLE` | no approach point reaches the control with any of its modes | volumes + approach points |
| `UI_CONTROL_OCCLUDED` | every line of sight to a ray control is blocked (geometry or another control in front) | geometry |
| `UI_TARGET_TOO_SMALL` | ray target under 1.5 degrees, touch target under 3 cm (both provisional) | volumes |
| `UI_MODE_MISMATCH` | the label promises an action the control does not take (PUNCH on a ray button) | label + modes |
| `UI_NO_FEEDBACK` / `UI_NO_HOVER_FEEDBACK` | nothing happens on activation (declared, or missing from the event log) / on hover | feedback or event log |
| `UI_STUCK_DISABLED` | a repeatable control is still disabled after its cooldown | event log |
| `UI_MULTI_ACTIVATION` | one press fires more than once | event log |
| `HUD_NO_HYSTERESIS` | the arm HUD hides at the same angle it shows, or has no dwell or hold | config |
| `HUD_FLICKER` | shows shorter than 0.4 s, or more than four show/hide changes in a second | config + trajectories |
| `HUD_FALSE_ACTIVATION` | shows while the player is climbing, steering, swinging or walking | same |
| `HUD_MISSED_ACTIVATION` | a deliberate look never shows it | same |
| `HUD_SLOW_ACTIVATION` | shows more than 0.35 s after the arm settles (major past 0.7 s) | same |
| `HUD_DROPS_WHILE_READING` | hides while the reading pose is still held | same |
| `HUD_TEXT_MIRRORED` / `HUD_TEXT_UPSIDE_DOWN` | the HUD text, as mounted on the arm, reads wrong from the eye | same |

Facing uses Unity's own axes: the exporter writes `transform.TransformVector(Vector3.right)` and `(Vector3.up)`, so a
negative scale shows up as a flipped vector and a mirrored canvas is caught without special cases. Text reads correctly
when the reader sees `right` pointing to their right and `up` pointing up.

## Arm HUD activation model

The checker runs a show/hide state machine over pose samples (head position and forward, wrist position, wrist right and
up). Everything that decides activation is configuration, so GPT can export the game's real values:

- `display_axis`, `text_right_axis`, `text_up_axis`: which wrist-local axes the display faces and the text runs along
  (`+y` is the back of the wrist in the fixtures; any axis or vector works, and either arm).
- `on_angle` / `off_angle`: the display must face the eye within `on_angle` to show; it hides past `off_angle`.
  The gap between them is the hysteresis.
- `gaze_on_angle` / `gaze_off_angle`: how far off the head's forward the display may be (180 = no gaze gate).
- `max_elevation_deg`: how far above eye level the display may be (blocks the overhead hand on a ladder).
- `max_distance`, `dwell_s` (time the conditions must hold before showing), `hold_s` (time they must fail before hiding).
- Limits are in `hud.limits` and default to latency 0.35 s, shortest show 0.4 s, two changes a second, 0.1 s false show.

`python3 tools/forge_quality_gate.py hud-sweep FILE` evaluates a grid of show angle, gap and dwell against the
trajectories and prints which settings pass all of them. On the six modelled trajectories, 21 of 72 settings pass, all
with a dwell and a gap of at least 10 degrees; none without a dwell survives the hammer swing. That is a starting
range for a headset session, not a result.

## Fixtures

`interface_failing.json` is a small synthetic dock hub built to reproduce the July 14 device complaints in
`docs/DEVICE_STABILIZATION_FORENSIC_PLAN.md`, plus the other defect classes:

| Complaint | Check that catches the fixture's copy |
|---|---|
| DS-02 competing developer warp menus, one cannot be dismissed | `UI_DUPLICATE_OWNER`, `UI_NO_DISMISS` |
| DS-03 backward developer board | `UI_TEXT_MIRRORED` (negative scale) |
| DS-09 Arena Match Board hard to select | `UI_TARGET_TOO_SMALL`, `UI_VOLUME_OVERLAP` |
| DS-11 PUNCH IT cannot be punched | `UI_MODE_MISMATCH` |
| DS-14 mirrored door text | `UI_TEXT_MIRRORED` |

It also carries three synthetic right-arm HUD configurations: one threshold with no gap and no dwell (flickers, shows
on the ladder and at the helm), a tuned one with the text axis flipped (reads mirrored), and one too narrow with a
long dwell (misses a relaxed glance, slow on a direct look). `interface_passing.json` fixes every element and carries
the tuned reference configuration, which passes all six trajectories.

The arm poses are a parametric model (deliberate look, relaxed glance, walking, ladder climb, helm steering, hammer
swing), not recorded play.

## What the GitHub copy shows (static source analysis, confirm locally)

- **No right-arm HUD exists in the GitHub copy.** I searched `Ziptide/Assets` for wrist, forearm, arm-menu and HUD code;
  the only arm device is the left-wrist Pulse scanner (`WristScanner.cs`, charged by holding the right hand within
  0.18 m with a hold time). The right-arm HUD Terry tested is in GPT's local checkout, so its real configuration and
  behaviour are unknown here. Every HUD configuration in the fixtures is synthetic and marked so.
- Several July complaints have source changes on GitHub since: `WorldTravelStation` now enables only the label face on
  the player's side (DS-14), `DevWarpBoard` documents a yaw-flipped label fix and a single-bootstrap source scan
  (DS-02/03), and the arena tiles are 0.55 by 0.28 m (DS-09). These checks are the regression guard; whether the
  local build still shows the complaints needs an export from the local scene.
- **PUNCH IT (DS-11) is unchanged on GitHub:** `ShipCastOffRuntime` still launches from
  `XRSimpleInteractable.selectEntered` on the tile, with no contact or speed check, while RILL's line says "punch it".
  Whether a poke or direct interactor on the local rig can select it, and whether that feels like a punch, needs local
  confirmation and Terry's acceptance.

## What GPT's exporter and runtime need to provide

1. **Scene export, per world-space text or panel:** id, owner script, role (for menus), states it is present in,
   position, `TransformVector(right)`, `TransformVector(up)`, lossy scale, double-sided or not, and for viewer-side
   labels which face is active from each approach. Approach points: spawn, door approaches, seat eye points.
2. **Per control:** interaction modes the rig can actually use on it (ray, poke, direct grab, contact), the collider as a
   box, feedback it declares, cooldown and whether it is repeatable.
3. **Runtime log lines** (one per event): `ZIPTIDE: UIEVT t=<s> control=<id> kind=<hover_enter|hover_exit|select_enter|
   select_exit|select_rejected|activate|enabled|disabled|feedback> channel=<visual|haptic|audio>`.
4. **Arm HUD:** the real activation configuration as exported values, and pose samples at 30 Hz or more:
   `ZIPTIDE: HUDPOSE t= head= head_fwd= wrist= wrist_right= wrist_up= shown=<0|1>`, with the activity Terry was doing
   noted per run. Logging `shown` lets the checker compare its model with what the game did, sample by sample.

## Human acceptance still needed

Readability, attractiveness, and whether the HUD appears when Terry expects it are his call on the headset. A clean
report here means only that the declared geometry and the modelled poses raise none of the defects above.
