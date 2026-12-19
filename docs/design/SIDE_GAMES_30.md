# 30 IMPROVEMENTS FOR THE GAMES OUTSIDE THE CAMPAIGN

**Asked by Terry, 2026-12-19:** look at every game outside the regular campaign, find 30 improvements,
starting with the buttons and menus ("those big buttons work well for the most part but they're super
ugly"). Scope = the Lodge activities (Race, Fly, Arena, Grow, Build, Claims), the Proving Floors arenas
and PvP arena, the Sandbox Test Lab, and the online family arena. Branch: `claude/arena-multiplayer`.

Status key: ✅ built this pass (proof noted) · 🔨 next · ⬜ proposed.

## A. Menus and buttons (the research and the new kit)

What makes VR menus look and feel great (sources at the end):
- **Physical depth beats flat panels.** Build menus from 3D objects and use depth to draw attention: an
  element moving forward is the highlight, with no extra shaders (*Beat the Beats*, Road to VR).
  Floating flat overlays with no depth send conflicting cues (Meta).
- **Every state must read.** Clear hover so you know what you are about to select; a visible change on
  press (Meta hands UI best practices).
- **Dark backgrounds** make hover and selection more visible (Meta, eyes best practices).
- **Distinct sounds** for selecting a menu item, separate from grabbing objects (Meta).
- **Distance:** don't place panels at 0.5–0.8 m with no mode cue; people reach and miss (Meta).
- **One visual system with colour meaning** across menus and HUD; display + mono type pairing
  (Orbitron is the classic sci-fi display face); steep size contrast for hierarchy (sci-fi UI style refs,
  Quantum Break case study).
- **Diegetic where it fits:** Half-Life: Alyx puts UI on in-world objects (the wrist health watch); our
  wrist scanner and the Lodge field menu already follow that path.

| # | Improvement | Status |
|---|---|---|
| 1 | **Holo UI kit** (`HoloUi`, `HoloTile`): dark glass face on a glowing rim, accent tab, Orbitron titles + Jura labels, one shared unlit material with per-tile colour blocks (Quest-cheap). | ✅ PlayMode + rendered preview |
| 2 | **Hover lifts the tile 3.5 cm toward you** and scales it up 4.5 %, the rim brightens, with a soft tick and a light buzz in that controller. | ✅ |
| 3 | **Select presses it in**, flashes the rim white, plays a confirm chirp (a lower "deny" chirp on locked tiles) and a firm buzz. | ✅ |
| 4 | **Clear states:** idle (dim teal), hover (bright teal), selected (amber), go (green), live (amber glow), locked (red, with the reason as the sub line). | ✅ |
| 5 | **Staggered build-in:** tiles fly forward from behind the board one after another when the arena loads. | ✅ |
| 6 | **Match board redesign:** framed glass panel with corner brackets and a title bar, section headers (MODE / DIFFICULTY / OPPONENTS), a one-line description on every tile, START shows your current pick, a live mode card ("HOW IT WORKS") and a play-together hint. | ✅ |
| 7 | **Same kit on the Lodge field menu, the Claims table and the Home Hub,** so every menu in the game feels like one product. | 🔨 |
| 8 | **Simple glyph icons on tiles** (built from bars like the Lodge icons, or the FoundryScript symbol atlas) so kids who can't read yet can still pick a game. | ⬜ |

## B. Arenas and online play

| # | Improvement | Status |
|---|---|---|
| 9 | **Spike replaces the red orb bot** in every arena and mode, fully animated. | ✅ PlayMode proof |
| 10 | **2–4 headsets in one arena:** seats P1–P4, own spawns, synced hits, kills and scores, held weapons, tag callouts. | ✅ PlayMode proof |
| 11 | **TEAM vs SPIKES:** online co-op against host-run Spike waves, no friendly fire. | ✅ PlayMode proof (host + mirror) |
| 12 | **3-2-1 countdown** (big holo numbers + sound) at every match start and rematch; right now matches start instantly. | ✅ PlayMode proof |
| 13 | **Hit markers:** a small "+1" pop and hit tick on every confirmed hit, so you know you landed it. | ✅ PlayMode proof |
| 14 | **End-of-match podium card:** winner, everyone's score, best streak, with REMATCH / CHANGE MODE tiles, instead of one HUD line. | ✅ PlayMode proof |
| 15 | **Per-mode music:** taiko vs cyber groove by mode, plus a short victory stinger. | ⬜ |
| 16 | **Online modes beyond deathmatch:** King of the Hill and Team Deathmatch (2v2: kids vs dad) for humans. | ⬜ |
| 17 | **Spike variety:** difficulty shows on the body (tint, glow speed), plus a big "boss Spike" every fifth co-op wave. | ⬜ |
| 18 | **Readability for kids:** health pips above each Spike, a spawn-protection bubble, a respawn shimmer. | ✅ health pips (bubble/shimmer still ⬜) |
| 19 | **Room roster panel** on the board: who is in the room, their seat colour and their score. | ⬜ |

## C. Race (Slipstream) and Fly (relay rings)

| # | Improvement | Status |
|---|---|---|
| 20 | **Start lights and a ghost of your best lap** in Slipstream. | ⬜ |
| 21 | **3–4 player online races** (rooms are 2 today). | ⬜ |
| 22 | **Medal times** (bronze/silver/gold) and ring trails for the flight relay. | ⬜ |
| 23 | **Family leaderboard wall** in the Lodge: best lap, best relay, arena wins per local profile. | ⬜ |

## D. Claims (the war table)

| # | Improvement | Status |
|---|---|---|
| 24 | **Hold-to-commit** on attacks, and a short animated battle on the table before the result stamp. | ⬜ |
| 25 | **3–4 player Claims online** (private duels are 2 today). | ⬜ |
| 26 | **"Your turn" chime + buzz** and an optional turn timer for impatient brothers. | ⬜ |

## E. Sandbox, Grow, Build

| # | Improvement | Status |
|---|---|---|
| 27 | **Sandbox spawn pad:** spawn a Spike, a drone, a crate stack or a target wall from a holo menu (the playground mode kids ask for). | ⬜ |
| 28 | **Grow / Build hint ghosts** and a celebration when a delivery or belt line completes. | ⬜ |

## F. Across all of them

| # | Improvement | Status |
|---|---|---|
| 29 | **Kid mode** (parent toggle): slower Spike bolts, bigger hitboxes, longer spawn protection. | ⬜ |
| 30 | **UI sound family** generated with the local Stable Audio tool (`aud.ui.*`) to replace the synthesized blips, plus mode stingers. | ⬜ |

## Sources (menu research)

- Meta, hands UI best practices: https://developers.meta.com/horizon/design/hands-ui-best-practices/
- Meta, hands 3D best practices: https://developers.meta.com/vr/design/hands-3d-best-practices/
- Meta, eyes best practices: https://developers.meta.com/vr/design/eyes-best-practices/
- Meta, modern VR design patterns: https://developers.meta.com/vr/blog/lessons-from-the-frontlines-modern-vr-design-patterns/
- Road to VR, *Beat the Beats* UI: https://roadtovr.com/beat-the-beast-physical-ui-in-vr-lucas-hernanz/
- Road to VR, *Half-Life: Alyx* details: https://www.roadtovr.com/these-details-make-half-life-alyx-unlike-any-other-vr-game-inside-xr-design/
- Sci-fi UI style reference (Orbitron pairing, colour coding): https://chrislemke.github.io/website_designs/examples/Sci_Fi_Interface.html
- Quantum Break interface case study: https://behance.net/gallery/48690337/Quantum-Break-Interface
