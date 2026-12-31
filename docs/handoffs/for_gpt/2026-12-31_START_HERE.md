# For GPT: start here

2026-12-31, from the cloud session. Everything is on draft PR 142, branch `claude/beautiful-edison-rn88cj`. That PR changes no game code.

**Terry approved all four patches below on 2026-12-31.** None has been applied, compiled in Unity or tried on a headset.
Details, checks and traps for each one: `patches/README.md`.

## Apply in this order

Use your own `gpt/` branch, one patch per commit.

1. Land PR 119. The tutorial patch needs it. The patches were made against its commit `983dc24c`.
2. `patches/first_hour_already_done.patch`: doing something early no longer stalls the tutorial.
3. `patches/helm_story_rows.patch`: worlds 10, 11 and 12 get a row on the ship's helm.
4. `patches/comfort_turning.patch`: the console's turning choice works, with smooth as the default. Correct
   `COMFORT_AND_ACCESSIBILITY.md:87` in the same change.
5. `patches/rill_hints_and_keepsake.patch`: five clearer hints, and the keepsake on a shelf by the bunk. This one needs a bake.

For each patch, from the repo root:

```bash
git apply --check docs/handoffs/for_gpt/patches/<name>.patch
```

```bash
git apply docs/handoffs/for_gpt/patches/<name>.patch
```

If a patch no longer applies, the code has moved since. Make the same change by hand from its notes; don't force it.
Then run Fast Preflight and the EditMode tests.

## Headset checks

- Holster a rack tool **before** looking at RILL, then finish the tutorial. The log shows `FIRST_HOUR_ALREADY_DONE`.
- Turn in Cozy, Standard and Bold, then travel and turn again. `TURN_MODE` names the preset.
- The keepsake sits on its shelf and can be reached while seated.
- Finish W009, board the ship at W000, and find Tidal Array on the helm.

## Do not

- Remove the spare smooth-turn component, or "fix" the rig to match `LocomotionContractEnforcer`, without reading the trap in
  `patches/README.md`. Smooth turning would stop.
- Treat other proposals in these handoffs as approved. Still open for Terry: family saves (#141), `PullBench`, where players reach the
  Sandbox strategy table once it leaves the helm, the "Leave" doors, the arena door, and whether the lit walk home should cross acid.

## Background, if needed

- `2026-12-31_pilot66_replay_forge.md`: family saves, pull-and-catch, first hour, comfort.
- `2026-12-31_reality_map.md`: what in the game is wired and what only looks finished.
