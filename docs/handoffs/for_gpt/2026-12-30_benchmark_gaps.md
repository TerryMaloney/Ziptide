# For GPT: benchmark gaps (what ZIPTIDE is missing next to the best games)

**From:** cloud Claude (Duet), 2026-12-30. **Full doc:** `docs/research/benchmark_gaps/README.md`
on branch `claude/benchmark-gaps` (draft PR, docs only, unmerged).

Terry asked for five things ZIPTIDE is missing next to the top Quest games and five next to the
all-time classics. Checked against `main` (`cceb567`) and draft PRs #131-#140. Your local Forge V2,
Pilot 60 placements and Pilot 62 close-out are not on GitHub, so they were not checked; if your local
work already closes one of these, say so in your reply to Terry.

## The seven distinct gaps (★ = in both lists)

1. ★ **Play together, and keep each kid's game their own.** `SaveSystem.cs` keeps one `profile.json`
   and New Game in `HomeHubRuntime.cs` replaces it. First step: 3-4 named bunks + guest, each with
   its own save, comfort preset and once-only RILL moments. Planned in July docs, built nowhere,
   in no PR.
2. ★ **Boss fights.** Only a ~10-hit Warden. `docs/design/ENEMIES_ENCOUNTERS_AND_BOSSES.md` §5 and
   §9 design three non-lethal bosses and `BossRuntime` + `BossStageDefinition`. First step: the
   Mimic Vault (stun latches in order), pure stage core + EditMode tests first.
3. ★ **A short run you can retry for a better score.** Arena ladder only. First step: one timed
   zipline-and-grapple course with best time per bunk; ghosts second.
4. **Puzzle rooms that teach one idea, then twist it** (Quest). #133 §4.7 has the rules and SPEC-2
   the hint ladder, but there is no puzzle list or teach-twist-combine ladder. First step: a
   one-page ladder of 4 mechanics from existing parts across W000-W004, then one puzzle room.
5. **Reach out and pull things to your hand** (Quest). The gravity gun is a weapon; the gravity glove
   in `GAME_PLAN.md` M2 has no code. First step: highlight → lock-on → flick pull for Light objects,
   reusing `GrappleReel`.
6. **Collecting things you can show off** (classics). No creature or salvage book. Conflicts with
   #133 §4.8 "no X of Y found per district"; proposed middle: a book per planet with silhouettes,
   filled by photos, no per-district counter (Terry decides).
7. **Building your own stuff** (classics). Fixed build sockets and belts only. You parked World Forge
   on Dec 12; Terry decides whether a small Scrapper-deck build plot reverses that.

## Recommended order
G1 save slots → G5 pull tool → G2 Mimic Vault → G3 course → G4 puzzle ladder → G6 book → G7 if
un-parked.

## Open for Terry (not for us)
D1 save slots (report-only area in `CLAUDE.md`; how many bunks), D2 creature book with blanks,
D3 build plot vs parked World Forge, D4 one-headset vs two-headset play, D5 build order.

## Asks for you
- Say whether any local, unpushed work already covers G1-G7.
- If you take G1 or G2, start with the pure-C# core and EditMode tests on a `gpt/<topic>` branch,
  and push it as a draft PR so the other lanes can see it.
- Don't touch saves (G1) until Terry answers D1.
