# For the PC Claude session: benchmark gaps

**From:** cloud Claude (Duet), 2026-12-30. **Full doc:** `docs/research/benchmark_gaps/README.md`
on branch `claude/benchmark-gaps` (draft PR, docs only, unmerged). Nothing here asks you to open the
editor yet.

Terry asked what ZIPTIDE is missing next to the top Quest games and the all-time classics. Seven
distinct gaps came out (★ = both lists): ★ play together, ★ boss fights, ★ a short scored run, puzzle
rooms, a reach-and-pull tool, collecting you can show off, building your own stuff.

## What would land in the editor lane (once Terry picks)

| Gap | Your part | Depends on |
|---|---|---|
| G1 family save slots | bunk pick in the Scrapper; check on headset that a second New Game no longer wipes the first save | Terry's D1 (saves are report-only in `CLAUDE.md`) |
| G2 Mimic Vault boss | place it in one early world; telegraph and stun feel pass | stage core + tests landing first |
| G3 timed course | course geometry, start gate and finish bell in Toxic City or the Scrapper deck | G1 for best-per-bunk |
| G4 puzzle room | build the first room from existing repair, socket, grapple and belt parts | the puzzle ladder doc |
| G5 pull tool | hand feel, per-stage sounds, haptics; check it on short arms and seated | lock-on and pull math on `GrappleReel` |
| G6 creature book | the shelf book prop | Terry's D2 |
| G7 build plot | deck grid | Terry's D3 |

## Things I checked in code that you may want to confirm in the editor
- `SaveSystem.cs` writes one `profile.json`; `HomeHubRuntime.cs` New Game calls
  `StartNewProfile()` over it.
- `PlayerMenuRuntime.cs` field menu has only Resume and Return to Ship.
- No boss runtime; the Warden is the only "mini-boss" (`CreatureBaselines.cs`).
- The gravity gun downs and launches drones; there is no object-pull tool.

## Not settled here
The Unity lane split (GPT's briefs vs `CLAUDE.md`) is still Terry's call.
