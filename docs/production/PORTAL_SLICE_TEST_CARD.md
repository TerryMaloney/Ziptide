# PORTAL SLICE — test card (W000 brace → coupler → PUNCH IT → Toxic City)

The first playable slice: brace the cracked coupler mount with struts, repair the coupler, fly the
Ziptide and arrive in Toxic City. Built on `claude/portal-slice`; plan = the Claude Doc
"Ziptide first playable slice". **Verified so far: Fast Preflight + CI EditMode. Not yet on a headset.**

**Build:** the existing Golden profile already is the slice build (`_Boot`, `W000_DriftIn`,
`ToxicCity`; PUNCH IT routes straight to Toxic City). No new profile and no build-settings change.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\dev_build_install.ps1 -BuildProfile GoldenSlice -BuildOnly
```
Then install and capture as `docs/QUEST_RECOVERY.md` says.

## What should happen, in order

| # | Beat | Do | Proof tag |
|---|---|---|---|
| 1 | The coupler mount stands beside the gate coupler: three amber hubs, three faint gaps, a rack of four bars | walk up to it | `STRUT_BRACE_SPAWNED`, `REPAIR_WAITING id=gate_coupler reason=unbraced` |
| 2 | Linger near it without placing anything | wait ~12 s | `STRUT_RILL_CUE line=STRUT_MOUNT_INTRO` (RILL explains) |
| 3 | Try to pull the panel first | grab it | nothing comes off; label says *brace the mount first* |
| 4 | Hold a bar up to a gap and let go | 0.6, 0.8, 1.0 m bars | `STRUT_PLACED` (hubs turn green, haptic tick) |
| 5 | Drop a wrong bar near a gap twice | try the 1.2 m bar | bar returns to the rack; `STRUT_RILL_CUE line=STRUT_WRONG_GAP` on the second miss |
| 6 | Third strut in | — | `FRAME_BRACED`, `REPAIR_GATE id=gate_coupler open=True`, RILL reacts |
| 7 | Lift a placed strut out again | grab it | `STRUT_REMOVED`, gate closes until it's back |
| 8 | Repair: scan → panel → part → power | as before | repair lines; launch arms |
| 9 | PUNCH IT, fly, arrive | — | `TRAVEL_OK` … then `SLICE_COMPLETE dest=ToxicCity profile=GoldenSlice` |
| 10 | Quit after bracing, Continue | — | `STRUT_RESTORED` (struts come back in place) |

`problems.txt` should stay empty for this slice: the waiting state logs `REPAIR_WAITING`, never BLOCKED or FAIL.

## Feel notes wanted (tunable numbers)

- **Snap:** does a bar snap when you'd expect? Snap radius is 8 cm per end (`StrutBraceRules.DefaultSnapRadius`).
- **Reach:** can a child reach every hub? Hubs sit 0.75–1.35 m above the deck.
- **Comfort:** any reaching that feels awkward or backwards.
- **Readability:** can you read the "NN cm" labels and the mount label at arm's length?
- **Frame rate:** any hitch when struts appear or snap.
