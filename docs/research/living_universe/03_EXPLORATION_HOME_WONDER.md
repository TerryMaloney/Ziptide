# 03 · Exploration, home and wonder

PR #133 already researched curiosity, the Board, the Scrapper as home, keepsakes and rituals (sources X, H). This
section does not repeat it; it says how a generated universe of about 80 worlds feeds those systems, and adds the
travel and scale questions #133 did not cover.

## 1. Why players explore voluntarily, and come back

- Open questions pull harder than markers (#133 X2, X3, X22, X23). The factory makes questions from the world's own
  history: every discovery is a curiosity with at least 3 clues from at least 2 kinds of source (trace, rumour,
  scanner, view), spread across regions, and a payoff that changes an object (`discoveries[]`). [DEMO]
- Return visits need change. "Land, gather, leave, repeat" is the failure [LU3]. In the factory every world has at
  least one lever whose consequence a return visit can see; when a raw world has none, repair adds one
  (`no_revisit_change`, 18 of 100 raw worlds). [DEMO] After repair, 100/100 worlds showed a visible change on a
  400-day return. [DEMO]
- Attachment needs permanence (#133 H5, H25). The save format keeps every player delta by stable id and never drops
  one silently: deltas for vanished entities become orphans the game can hand back (fixture F18). [DEMO]

## 2. Optional systems, all fed by the same records (proposals)

| System | Fed by | Smallest version | Labour saved |
|---|---|---|---|
| **The Board** (#133) | `discoveries[].clues`, `history[].traces` | cards printed from clue records, blank card per open curiosity | clue writing becomes review, not authoring |
| **Exploration record** | regions visited, discoveries resolved, identity of each world | a Scrapper log plate per world showing its landmark silhouette and palette | none needed beyond art for 80 plates |
| **Specimens** | `species[]` (alien body plans per world, Terry Dec 29) | a jar shelf; one specimen per species, scanned not killed (all-ages, non-lethal) | species list is generated per world |
| **Souvenirs** | `traces[]`, settlement memory | a trace object that can be picked up becomes a souvenir with where / who / what (#133 two-of-three rule) | — |
| **Outposts and gardens** | `regions[]` with resources and no settlement | a buildable beacon in a stale-but-reachable region turns it into a place | gives stale regions a purpose |
| **Trade** | `trade[]` links, prosperity | the player can carry a good along an existing link; prosperity changes are visible next visit | — |
| **Relationships** | settlement memory ring | named NPC per settlement remembers 1–2 acts | — |
| **Photography** | identity, landmarks, consequences | a photo mode that tags which world and landmark are in frame | — |

All of these are optional and read-only on campaign state. [SPEC] None is needed for the smallest living-universe
implementation (see 07).

## 3. Planetary travel on constrained hardware

- **Seamless-feeling, not seamless.** No Man's Sky generates voxels, polygonises, textures and populates continuously
  in real time [LU1]; that is a large-team investment and costly on a phone-class GPU. [INF] ZIPTIDE already travels
  through `TravelCoordinator.TravelTo` between world scenes; the factory fits that model: a world exists as seed +
  spec until visited, and the arrival sequence (ziptide transit) hides the catch-up.
- **Cost of arrival is small.** [DEMO] Median 430 simulated days took about 7 ms in CPython on a server, about 2,900
  rule evaluations for a 400-day absence. That is not a Quest number (see 08), but it is small enough that catch-up
  can run during the travel fade.
- **Floating origin.** Unity's 32-bit positions jitter at large coordinates in VR [LU21, search only]; if any world
  grows past a few kilometres, keep the player near the origin and move the world. [INF] Current worlds use a
  300 m radius (ToxicCity spec), so this is a later concern.
- **Scale, silence, loneliness, awe.** Elite's planets are physically plausible but artists add the flair [LU11];
  Subnautica chose one special world [LU12]. [INF] For ZIPTIDE: generated space between authored places should be
  short and quiet (ambient life from PR #137, sound bed per world), and every world's main landmark visible on
  arrival (P3 in 01). Long empty travel is what Nesmith calls tedious [LU4].

## 4. Player-created stories

Player stories come from systems that remember: a settlement that grew because you fixed its pump, a market day you
happened on, a trade route you reopened. The factory's causal event log makes those stories retellable (each event
cites its cause). [SPEC] Surface them only through diegetic objects (the Board, log plates, an NPC's bark), never as
a feed, and cap how often they appear (Radiant Story's "really silly" lesson [LU9]).
