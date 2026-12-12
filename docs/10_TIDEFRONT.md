# 10 — TIDEFRONT (galaxy strategy layer)

## Claims, December 12 prototype

The Sandbox table is the current entry point. The ship and asynchronous services below are design targets.
Classic saves retain 12 worlds. New tables use 80 territories, ten sectors of eight and a six-sector or elimination win.
Gold gates connect neighboring sectors. Tap an owned world, then an adjacent target twice. Fleet tokens hold ships back.

### Local leagues and relay missions (flight-league candidate)

On the Sandbox board, LEAGUE opens setup. CREWS cycles 4 through 8; HUMANS cycles 1 through all seats.
ALLIANCE pairs odd-numbered seats against even-numbered seats and rounds an odd crew count up.
START twice replaces the local campaign, not the hosted duel. BACK cancels. Use a disposable profile first.
Play alone or pass one headset after END TURN. AI crews use the cautious, aggressive or balanced rules,
pay normal costs, and take their turns before production. Last surviving crew/team wins; alternatively
control four sectors individually or six as a team. If all humans are eliminated, the session ends.
WORKS costs 3 flux and 3 alloy on an owned world. It increases that world's yield by one per round;
the new owner inherits the upgrade on capture. First garden delivery grants +1 bloom, and a completed
five-gate flight grants +2 flux at creation of one-human leagues only. No real-time or offline income.
End a round, quit, then verify the correct human seat, works, fleets and stock on resume.

Local missions only: confirm a bordering world with a fleet. RELAY RUN offers three flight gates as an
alternative to a ground contract. For a destination with no surface scene, the flight run replaces the missing
mission if SpaceLane_Trial is available. Complete gates 1-3 once in order within 150 seconds. DOCK lets
you retry the lane without counting earlier gates again. RETURN abandons for no modifier. A timeout counts as
a loss. The table resolves the held order on return; closing the application mid-flight is not a mission checkpoint.

### Private duel test

Use two FullDevelopment clients with ZIPTIDE_PHOTON, NetBootstrap enabled and the same Photon app/version and region.
Leave other online games first. Load a profile on each. Select ONLINE at the Sandbox table.
Host selects HOST, guest enters the six digits and selects JOIN. Invitations are bearer codes; use trusted partners.
Cyan hosts and opens, red joins. Play goes through the table only. No away missions, AI, or pass-the-headset during a duel.
Each crew has 12 fleet slots. End both turns to advance one production round. Test crossing a gate and completing a sector.
Verify a repeated selection during a pending order spends only once. Check opponent inventory is absent on the guest.
Disconnect during red's turn. Both leave the duel, host selects ONLINE then RESUME and shares a fresh code.
Verify same turn, fleet, territory and stock. A different invited guest can take the red seat. LEAVE restores local play.
A new HOST requires a second confirmation if a duel exists. The old duel is replaced when paired.
Only one separate host checkpoint per profile (CLAIMS_DUEL1:), cleared on victory. If saving fails the UI warns.
No host migration, account binding, cloud saves or background turns. Host is trusted and holds full state.
Guest snapshot is redacted. Revisions reject repeated or stale orders; the guest polls for sync during an outstanding order.
Confirm actual Photon connection, suspend/resume, both clients' results and Quest frame time before release.

> Source brainstorm: `docs/GPT_ADDITIONS/2026-06-16_Ziptide_Planning/03_tidefront_multiplayer_plan.md`.
> This module is the curated summary; the source file has the full detail.

---

## Pitch

A holographic strategy map in the player's ship. Planets are nodes. Players
capture planets, gather resources, build defenses, build attack vessels, and
resolve attacks via **weighted probability**. Optional VR missions modify the
odds. This lets the universe feel large without rendering every planet conflict —
**a planet can matter strategically before it's built as a VR world.**

---

## Build order (do not skip ahead)

1. **Local Galaxy Sandbox** — no server. ~10 planets, 3 resources, neutral/enemy
   ownership, build-defense / build-vessel / attack-adjacent buttons, weighted
   resolution, ownership changes, local save.
2. **AI Opponents** — collect, build, attack weak neighbors, reinforce borders.
3. **Private Async Galaxy** — invite-only friends/family, async/timed turns,
   basic cloud persistence.
4. **Ranked League** — *only after private works.* Seasons, matchmaking,
   anti-ganging rules, rank scoring.

**Implementation guidance: metadata first.** Keep battle resolution
deterministic/testable from a seed — fits the existing pure-C# + EditMode-test
backbone (this is squarely Architect-lane data work when it starts).

---

## Core data (design-only — see [`docs/06_SCHEMAS.md`](06_SCHEMAS.md))

```text
PlanetNode
- planetId, displayName, biomeType, ownerId
- resourceType, resourceProductionRate
- defenseLevel, orbitalShieldLevel, stationedDefenseUnits
- specialTraitId, adjacentPlanetIds
- conflictState, instabilityLevel, bloomContaminationLevel
```

Suggested systems (separate strategy layer; keep off the Boot/world runtime):
`ConquestNode/PlanetNode`, `ConquestMap`, `ConquestState`, `ConquestRules`,
`ConquestResolver`, `ConquestAction`, `ConquestSaveData`, `ConquestAI`,
`ConquestPresentation`. Reuse existing `DefinitionRegistry<T>` / `SaveSystem`
where it fits rather than inventing parallel infra.

---

## Resources

Start with **three**; don't add currencies early.

| Resource | Use |
|----------|-----|
| **Flux** | energy, ship power, attack vessels |
| **Alloy** | structures, defenses, repairs |
| **Bloommatter** | risky biotech upgrades, special defenses, alien tools |

Possible later rare resource: **Gate Shards** (special travel, advanced tech).

---

## Battle resolution

Compare attack vs defense, roll weighted probability, optionally modified by VR
missions. **Clamp 10%–90%** so nothing is guaranteed (equal = 50%, each +1 ≈ +5%).

Outcomes are richer than win/lose: **Major Victory**, **Costly Victory**,
**Stalemate**, **Failed Attack**, **Counterstrike**.

- **Defenses:** Shield Spire, Drone Net, Gate Jammer, Decoy Beacon, Repair Swarm,
  Gravity Minefield, Resource Vault, Bloom Barrier (powerful but raises contamination).
- **Attack vessels:** Scout Skiff, Pulse Frigate, Shieldbreaker Barge, Gate Piercer,
  Siege Lantern, Drone Carrier, Null Ark (rare), Resource Harvester (non-attack).

---

## VR mission connection

Tidefront isn't just a menu — optional VR missions feed the strategy layer.
Attack-side (sabotage shield, scan grid, steal codes, plant beacon, disable
jammer, rescue drone) → reduce enemy defense / reveal value / +attack / better
odds / new route. Defense-side (repair tower, power grid, clear Bloom, recover
battery, shoot down drones) → +defense / reduce incoming / protect resources /
delay resolution.

Presentation lives on a **holographic table in the ship**: walk up, rotate/scale
the star map, tap a planet, drag a vessel from owned planet to target, confirm,
watch holographic ships resolve. Keep strategy inside VR.

---

## Multiplayer (far future)

- **Private Galaxy** — invite-only, custom rules, alliances, no serious ranking.
- **Public Ranked** — solo queue, no friend stacking, limited comms, seasons reset.
- **Squad Galaxy** — squads vs squads, separate ranking.

**Anti-ganging / balance:** no friend stacking in solo ranked, per-cycle attack
limits, dogpile defender bonus, adjacency rules, fog of war, no ranked trading,
same-target cooldown, bounty pressure. **Snowball control:** upkeep cost,
distance penalty, capture instability, underdog missions, season resets.

Ranks: Cadet → Navigator → Pathfinder → Vanguard → Star Captain → Gate Warden →
Architect. Score rewards holding/generating/attacking/defending/missions/underdog
wins; penalizes repeated failed and abandoned attacks.

---

## First testable checks (when prototyped)

- Attack odds clamp between 10% and 90%.
- Adjacent-only attack rule works.
- Resources deduct correctly; ownership changes on victory.
- Defense structures modify defense score.
- Dogpile shield activates after repeated attacks.

---

*Tidefront stays design-only until the content/registry architecture is stable.
Build it as metadata first; multiplayer is the last step, not the first.*
