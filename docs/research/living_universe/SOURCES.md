# Pilot 65 source register (prefix LU)

**How these were gathered.** Web searches and page reads on 2026-12-30 from a cloud container. "Read" means the
page itself was opened and paraphrased; "abstract" means only an abstract or a write-up of a talk; "search only"
means the item was seen in search results and is cited for its existence and title, not for claims. Members-only
GDC Vault videos were not watched. Claims in this pack lean on the **read** rows. IDs from earlier packs are
reused where they already cover a point (PR #133: X22, X23 Outer Wilds ship log; X26 Breath of the Wild triangles;
H5, H15, H25 home and possessions; R33, R41 interruption and hints).

| ID | Source | Kind | Depth | Used for |
|---|---|---|---|---|
| LU1 | Game Developer write-up of "Continuous World Generation in No Man's Sky", Innes McKendrick, GDC 2017 — https://gamedeveloper.com/programming/video-how-continuous-world-generation-works-in-i-no-man-s-sky-i- | DEV | abstract | voxel generation → polygonisation → population pipeline, real time |
| LU2 | GDC Vault "Building Worlds Using Math(s)", Sean Murray, GDC 2017 — https://gdcvault.com/play/1024514/ | DEV | search only | existence of the talk |
| LU3 | PC Gamer, "One year later, No Man's Sky is a better game but still lacks magic and mystery" — https://www.pcgamer.com/one-year-later-no-mans-sky-is-a-better-game-but-still-lacks-magic-and-mystery | PRESS | read | variety without wonder: "never saw the exact same thing twice" yet repetitive; "land, gather, leave, repeat" |
| LU4 | GamesRadar on Bruce Nesmith (FRVR interview) about Starfield — https://www.gamesradar.com/games/rpg/starfield-designer-admits-bethesdas-space-epic-isnt-the-same-caliber-as-fallout-and-elder-scrolls-because-its-full-of-procedural-generation-the-planets-start-to-feel-very-samey | DEV (former) | read | procedural planets "feel very samey"; travel between them tedious |
| LU5 | Grinblat and Bucklew, "Subverting Historical Cause & Effect: Generation of Mythic Biographies in Caves of Qud", PCG Workshop 2017 — https://pcgworkshop.com/archive/grinblat2017subverting.pdf | STUDY (design paper) | read | events first, causes rationalised after ("the effect causes the cause"); domains as threads; sites and items become historic |
| LU6 | GDC Vault "Procedurally Generating History in Caves of Qud" — https://gdcvault.com/play/1025379/Procedurally-Generating-History-in-Caves | DEV | search only | talk exists |
| LU7 | Raph Koster, "Did players destroy the UO ecology?" — https://www.raphkoster.com/?p=46439 | DEV | read | ecology AI cut for radial-search + pathfinding cost; the closed resource pool ran out ("the central bank ran out of wool") |
| LU8 | GamesBeat, "Dimming the Radiant AI in Oblivion" — https://gamesbeat.com/dimming-the-radiant-ai-in-oblivion/ | PRESS quoting DEV | read | NPCs killing a quest merchant for his stock; behaviour toned down because it broke quests |
| LU9 | GamesBeat, "Bethesda's Nesmith reflects on the difficult birth of Skyrim's Radiant Story system" — https://gamesbeat.com/bethesdas-nesmith-reflects-on-the-difficult-birth-of-skyrims-radiant-story-system/ | DEV | read | 30 defined player actions and reactions; generic job quests tired players; "just because a response was reasonable in the real world, it doesn't mean it's good in a game"; main quest by system "would play horribly" |
| LU10 | Game Developer, "Crafting the complex chaotic ecosystem of Rain World" — https://gamedeveloper.com/design/crafting-the-complex-chaotic-ecosystem-of-i-rain-world-i- | DEV | read | creatures stay alive off-screen; room attractiveness; geometry as the control lever; regions run 15–20 times to find trouble points; ~1,600 rooms |
| LU11 | PC Gamer, "The mind-bending science behind the planets of Elite Dangerous" — https://www.pcgamer.com/the-mind-bending-science-behind-the-planets-of-elite-dangerous | DEV interview | read | Stellar Forge: disc → clumping → chemistry by temperature; "fraction of a second on your CPU"; artists add detail and custom topography because physics alone is not enough |
| LU12 | Unknown Worlds, "Friday Subnautica dev blog" — https://unknownworlds.com/news/friday-subnautica-dev-blog | DEV | read | dropped procedural for one hand-crafted world: procedural areas "felt less special" and "never played well together" with crafted ones |
| LU13 | GamesBeat on Breath of the Wild's chemistry engine (GDC 2017) — https://gamesbeat.com/the-legend-of-zelda-breath-of-the-wild-makes-chemistry-just-as-important-as-physics/ | PRESS on DEV talk | read | three rules: elements change materials, elements change elements, materials don't change materials |
| LU14 | Sunshine-Hill and Badler, "Perceptually Realistic Behavior through Alibi Generation", AIIDE 2010 — https://ojs.aaai.org/index.php/AIIDE/article/view/12389 | STUDY | abstract | run a cheap perceptual simulation of only what a player could check; claims statistical indistinguishability |
| LU15 | Alan Zucconi, "The World Generation of Minecraft" — https://www.alanzucconi.com/?p=13702 | analysis | read (first 100k chars) | 1.18+ multi-noise: continentalness, erosion, weirdness etc.; biome = nearest ideal point |
| LU16 | Star Citizen "Server Meshing and Persistent Streaming Q&A" (Comm-Link 18397 mirror) — https://api.star-citizen.wiki/comm-links/18397 | DEV | read (part) | entity state persisted per shard in a graph database; stowed items global; "nothing replaces real players generating representative load" |
| LU17 | PC Gamer, "Dwarf Fortress' creator on how he's 42% towards simulating existence" — https://www.pcgamer.com/dwarf-fortress-creator-on-how-hes-42-towards-simulating-existence | DEV interview | read | mythology generation shaping land and civilisations (work in progress then); ~2,600-item feature list |
| LU18 | Wccftech, "Rockstar Talks About RDR2's Evolved NPCs" — https://wccftech.com/rockstar-talks-about-rdr2-evolved-npcs/ | DEV via press | read | conversations open activities; animals react to the player; a "consistent world". No schedule details |
| LU19 | Squirrel Eiserloh, GDC 2017 math talk on noise-based RNG (GDC Vault listing and public ports) | DEV | search only | positional hash noise as RNG; motivation for keyed streams |
| LU20 | Recast navigation erosion (Unreal API `rcErodeWalkableArea`) — https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Navmesh/rcErodeWalkableArea | FACT-DOC | search only | navmesh walkable area eroded by agent radius |
| LU21 | Unity Issue Tracker "Camera is jittering when at large world coordinates in VR" and Unity discussions on large world coordinates | FACT-DOC / forum | search only | float precision jitter at large coordinates in VR (floating origin needed for large maps) |
| LU22 | Kate Compton's "10,000 bowls of oatmeal" idea (perceptual uniqueness vs mathematical uniqueness), via course readings at CMU — https://ems.andrew.cmu.edu/2021s/60210a/category/deliverables-02/02-reading/index.html | secondary | search only | the problem name; original essay not opened |
| LU23 | Model synthesis / Wave Function Collapse (Wikipedia "Model synthesis"; WFC repos) | reference | search only | constraint-solving alternative to generate-then-repair |
| LU24 | Kenshi coverage (PC Gamer review; The Register 2019) | PRESS | search only | faction squads acting without the player (not verified here) |
| LU25 | Business Insider (NL), following RDR2 NPCs for a full day | PRESS | search only | NPC daily routines exist (not verified here) |
| LU26 | Raph Koster, "UO's resource system" — https://raphkoster.com/?p=517 | DEV | search only | background to LU7 |
| LU27 | PC Gamer, Subnautica 2 devs on exploration first | PRESS | search only | — |
| LU28 | Kotaku, "The two No Man's Skys" | PRESS | search only | — |

## Repository sources (read)

| ID | Path | Used for |
|---|---|---|
| REPO-1 | `Ziptide/Assets/Ziptide/Editor/Patching/CityBuilder.cs` (`BuildConnection`, `BuildLandmark`, `BuildHeroBuilding`) | connections are one straight slab between district anchors, `width` wide; railings only on elevated, bridge or tier > 0 |
| REPO-2 | `docs/worldspecs/ToxicCity.spec.json` | real W001 geometry for the read-only scan |
| REPO-3 | `docs/storyboard/WORLD_DATA.md` §0–1 | the five legal job step verbs; flags gating |
| REPO-4 | `docs/storyboard/W001_ToxicCity/README.md`, `W002_DryCistern/README.md` | anchors: districts, markers, jobs, pumps feed Toxic City |
| REPO-5 | `tools/worldspec_contract_gate.py` | the JOB_MARKER_MISSING class this factory also checks |
| REPO-6 | PRs #133 (discovery, home), #137 (ambient life, Terry's answers), #139 (motion checker contract) | rules reused, contract extended |

**Count:** 28 external entries (13 read in full or in part, 15 search only) and 6 repository sources. This pack is
narrower in sources than #131–#133 on purpose: those already cover discovery, home, companions and Quest
rendering; Pilot 65's weight here is the executable factory.
