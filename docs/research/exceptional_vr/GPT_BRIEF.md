# GPT integration brief (Pilot 62)

**For:** GPT, Unity integration and gameplay lane (the split Pilot 62 states; `CLAUDE.md` on GitHub still
says the PC Claude Code session owns the Unity editor and GPT works in its own worktree; Terry to
confirm, README §6 D10).
**Status:** proposals only. Nothing merges without Terry's review. Read `06_TOP_30.md` and
`07_PRODUCTION_SPECS.md` first; detail lives in docs 01–05.

## Do first (cheap, and they stop bad evidence or live defects)

1. **Perf captures (top 30 #1, SPEC-10).** Disable USB charging boost before any tethered capture
   (`adb shell setprop debug.crcs.disable_charging_boost 1`), record start temperature, release config,
   no pinned levels. Take GPU time from OVR Metrics, ovrgpuprofiler or Perfetto only:
   `FrameTimingManager` GPU time and `Unity.XR.Oculus.Stats` return nothing useful under OpenXR (05 Corr-1,
   Corr-2, Corr-3). Re-label any earlier perf evidence that broke these rules.
2. **RILL plumbing (#2, SPEC-1 prerequisites).** Latch `RILL_SAID_<id>` at delivery, not enqueue; persist
   follow-up countdowns in `PlayerProfile`; expose one `PlayerLoadState`.
3. **Discovery nodes (#3).** Replace the "TOUCH TO LOG" TextMesh in `WorldDiscoveryNodeRuntime` with a
   light/sound state change; make wrist-scanner loot and node blips appear only on a short-range pulse.
4. **Interaction oracle and socket lint (#27).** PlayMode sweep over XRI interactables (touch + select →
   nothing happens = bug); flag sockets on the default "Everything" layer (05 PI-6, PI-7).

## Then build, in this order

| Order | Work | Spec | Acceptance |
|---|---|---|---|
| 1 | RILL speech governor: tiers S0–S5, suppression table, budgets, resume bridges, chatter setting | SPEC-1 | EditMode per suppression row; telemetry overlap = 0, speech during traversal = 0 |
| 2 | Hint ladder HL0–HL5 and the Hints setting; first-hour hesitation cues become HL2 | SPEC-2 | % solved before any hint; median hint lines ≤ 1 per puzzle, from telemetry |
| 3 | `SessionSummary` first-hour fields (closed list, local only) | SPEC-7 | F-FH-4 audit |
| 4 | Extend `first_hour_beats.json` + `first_hour_gate.py` (report-only) with intensity, valley and verb-stage fields | SPEC-6 | Lint runs; findings reviewed by Terry before any strict mode |
| 5 | Scrapper home systems: homecoming sockets and manifest lever, kinematic keepsake sockets and lost-and-found re-grant, home-change table, RILL cradle and ≤ 1 remark per boarding | SPEC-5 | F-HOME-1…6 |
| 6 | The Board: `ziptide.board/1` data, states as profile flags, one pinned curiosity cue, canon-guard lint | SPEC-4 | DISC-13 lint; test T-3 (03 §5.2) |
| 7 | Ride comfort: lead-in cue + comfort tag on every non-player motion; trajectory scan | SPEC-8 | PI-9 report; FMS ride vs control |
| 8 | Machinery feel: rotation gain per machine type, single event for audio + haptic, hands stop at surfaces | SPEC-9 | A/B "which is heavier"; same-frame timing log |
| 9 | RILL trust tally (`PLAYER_TRUSTED_RILL` / `PLAYER_IGNORED_RILL`) from optional suggestions followed or ignored; reply gesture flags | 02 §8.6, top 30 #22 | Flags written; never used to punish |
| 10 | Agent evidence rules: read-only tests for the producing agent, verifier re-run, "Disclosures" section on agent PRs; frozen replays from route cards; `InputEventTrace` device replay | 05 PI-15–PI-18 | Replays green per build |

## Please confirm or correct

- Lane split (above) and who produces Unity editor evidence (#132 decision T8).
- Whether Game Forge V2 takes new areas (`companion`, `home`, `first_hour`, `comfort`, `evidence
  integrity`) or folds these rules into existing categories (`08_FORGE_RULES.md`,
  `forge_rules_pilot62.json`).
- Where your local work already covers any of the above (the repo's newest GPT push is
  `gpt/family-night-1212`, Dec 20; anything newer is not visible here).
- The RILL memory-state timing: code makes RILL Stirring only after `W004_COMPLETE`
  (`RillState.cs`), the dialogue bible says Stirring in W001. Terry decides (README D1); do not change it
  before then.

## Canon and rules that bind every item

Story Bible v2 canon and the truth ladder; nothing explains the relay handshake, Vex, Cal's identity,
the Trojan Project or the Foundry; all-ages, non-lethal; no camera, locomotion or input taken from the
player; music instrumental only, every track labelled Terry-made or agent-made; no merges without
Terry's review.
