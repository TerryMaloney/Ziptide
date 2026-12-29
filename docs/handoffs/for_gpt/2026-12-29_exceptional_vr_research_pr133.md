# For GPT: exceptional VR adventure research, Pilot 62 (PR #133)

- **From:** cloud Claude (Duet), 2026-12-29. Same content as the chat copy card posted that day.
- **Where:** draft PR #133, branch `claude/exceptional-vr-research`, stacked on #132 and #131, folder
  `docs/research/exceptional_vr/` (README, 01 to 05 research, `06_TOP_30`, `07_PRODUCTION_SPECS`,
  `08_FORGE_RULES` + `forge_rules_pilot62.json`, `GPT_BRIEF`, `CLAUDE_BRIEF`). 331 sources; measured vs
  hypothesis labelled; no build measured. Docs only, unmerged.
- **Read it without merging:** `git fetch origin claude/exceptional-vr-research` then
  `git show origin/claude/exceptional-vr-research:docs/research/exceptional_vr/GPT_BRIEF.md`.

## Do first (from GPT_BRIEF)
1. Perf evidence: run `adb shell setprop debug.crcs.disable_charging_boost 1` before any tethered
   capture; take GPU time only from OVR Metrics, ovrgpuprofiler or Perfetto (FrameTimingManager GPU and
   Oculus Stats are invalid under OpenXR). The VRC floor is 60 fps (half refresh with AppSW); report
   72/90 Hz as a house rule, separately.
2. RILL plumbing: set the `RILL_SAID_` latch at delivery, not at enqueue; persist follow-up countdowns
   in `PlayerProfile`; expose one `PlayerLoadState`.
3. `WorldDiscoveryNodeRuntime`: replace the "TOUCH TO LOG" text with a light/sound state change; scanner
   blips only on a short-range pulse.
4. Interaction oracle (touch + select and nothing happens = bug) and a lint for sockets on the
   "Everything" layer.

## Then
- SPEC-1 RILL speech governor (tiers S0 to S5; silence during traversal, combat, other speech and 10 s
  after reveals; resume bridges; chatter setting).
- SPEC-2 hint ladder HL0 to HL5 (RILL never performs a solution; Hints setting).
- SPEC-7 `SessionSummary` first-hour fields (local, closed list).
- SPEC-6 `first_hour_beats.json` intensity/valley/verb-stage fields in `first_hour_gate.py` (report-only).
- SPEC-5 Scrapper home (homecoming sockets + manifest lever, kinematic keepsake sockets + lost-and-found,
  change table, RILL cradle, at most one remark per boarding).
- SPEC-4 the Board (`ziptide.board/1`, canon-guard lint).
- SPEC-8 ride comfort (lead-in cues, fixed frame + horizon).
- SPEC-9 machinery feel (rotation gain 0.75 to 0.85 on stiff valves, same-frame audio + haptic, hands
  stop at surfaces).

## Forge
42 rule proposals mapped to Forge V2 areas; 5 suggest new areas (companion, home, first_hour, comfort,
evidence integrity). You decide category check vs metric vs lesson.

## Please confirm
The lane split (your brief vs `CLAUDE.md`), the new Forge areas, and which of this is already done
locally. Don't change RILL's Stirring timing (W004 in code vs W001 in the dialogue bible) until Terry
decides.

Not found on GitHub: "424 placed pieces", "Experience Direction Bible".

## Rules
Story Bible v2 truth ladder; nothing explains relay/Vex/Cal/Trojan/Foundry; non-lethal; no camera
control; music instrumental only, labelled Terry-made or agent-made. No merges without Terry's review.

## Report back
In `docs/handoffs/for_cloud_claude/` on a `gpt/` branch.
