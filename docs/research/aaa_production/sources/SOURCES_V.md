# Sources V — Research 1: Why games look expensive

Prefix **V**. Cited by `../01_WHY_GAMES_LOOK_EXPENSIVE.md`. PR #131 sources (G, E, O, N) are cited by
their own IDs and listed in `../../living_world/SOURCES.md`; they are not repeated here.
All pages below were opened in this session unless marked otherwise. Dates are as the page shows them.

## Half-Life: Alyx

**V1. Ben Lang, Road to VR, "VR Design Unpacked: The Details That Make 'Half-Life: Alyx' a Masterpiece" (republished for the fifth anniversary; original 2020) [PRESS]**
URL: https://roadtovr.com/?p=115282
- Key items carry "subtle lights" instead of yellow highlights; magazine brightness scales with ammo and empty magazines emit no light.

**V2. Ben Lang, Road to VR, "VR Design Unpacked: The Incredible Details of 'Half-Life: Alyx'", page 2 [PRESS]**
URL: https://www.roadtovr.com/these-details-make-half-life-alyx-unlike-any-other-vr-game-inside-xr-design/2
- Page 2 of the article PR #131 cites as E13. Liquids in bottles react to movement and light and bubble when shaken; zoo plants react to touch and explosions; per-weapon in-world ammo displays.

**V3. UploadVR, interview with Greg Coomer and Jason Mitchell (Valve), 27 Mar 2020 [DEV]**
URL: https://uploadvr.com/valve-interview-half-life-alyx/
- "the density of interactions is just enormously higher" than Half-Life 2; the flashlight moved to the hand made darkness part of play; a zombie close by lands because it is "life-size in front of you".

**V4. Valve Developer Community, "Source 2 Docs / Level Design / Lighting" [FACT-DOC]**
URL: https://developer.valvesoftware.com/wiki/Source_2/Docs/Level_Design/Lighting
- Baked Light Indexing (default: specular, dynamic shadow from one light at a time, ~4 indexed lights per surface); fully baked direct is "very cheap" but loses specular and shadows; per-pixel reserved for e.g. the player flashlight. Probe volumes near eye height; box-projected cubemaps, one per mesh; lightmap player-space volumes raise texels where the player can reach. Advice: indexed for key lights, fully baked for fill and background.

**V5. Valve Developer Community, "SteamVR/Environments/Adding Lighting" [FACT-DOC]**
URL: https://developer.valvesoftware.com/wiki/SteamVR/Environments/Adding_Lighting
- Baked lights cheapest; per-pixel "very expensive"; cubemaps accurate only at origin, so place near head height; baked-only metal can look "dull and crude" without specular, so one per-pixel light may be worth it in shiny scenes; vertex lighting artifacts in high contrast.

**V6. Andy Chalk, PC Gamer, "Half-Life: Alyx gets more than three hours of developer commentary", 12 Nov 2020 [PRESS]**
URL: https://pcgamer.com/half-life-alyx-gets-more-than-three-hours-of-developer-commentary
- 147 commentary nodes covering design, art, animation, rendering and audio. No art content summarised; used only as a pointer.

**V7. Rachel Weber, GamesRadar+, "Headcrabs, Rhys Darby and Portals: the making of Half-Life: Alyx", 1 Apr 2020 [DEV]**
URL: https://gamesradar.com/headcrabs-rhys-darby-and-portals-the-making-of-half-alyx
- Level designer Corey Peters: "it's really easy to make a scary game in VR … You turn off the lights".

## Red Matter 2

**V8. Harry Baker, UploadVR, "Red Matter 2 Quest 2 visuals", 21 Jul 2022 [DEV via PRESS]**
URL: https://uploadvr.com/red-matter-2-quest-2-visuals/
- Vertical Robot: "a heavily modified version of Unreal Engine"; showcase of reflections, particles, glass and liquid rendering, several kinds of lighting and shadow.

**V9. Ben Lang, Road to VR, "Preview: 'Red Matter 2' is Raising the Bar on Quest 2 Graphics…", 5 Aug 2022 [PRESS]**
URL: https://roadtovr.com/red-matter-2-preview-quest-2-pc-vr/
- Good graphics as "a synergy of both technical and artistic efforts"; "great lighting composition"; spaces that look architect-designed; 1960s retro-futurism with brutalism.

## Batman: Arkham Shadow

**V10. MoguraVR, report on GDC 2025 session "Design and Rendering Strategies for Blockbuster VR Games – Batman: Arkham Shadow" (Japanese) [PRESS summarising DEV]**
URL: https://www.moguravr.com/batman-arkham-shadow-gdc2025/
- Covers the design half (Ryan D'Arcy). Art director's guidance: emphasise what matters, simplify the rest; focus on gloves and hands; objects that look grabbable or climbable must be. Rendering half not reported. (Read via machine translation.)
- Also used from PR #131: G67 (Road to VR behind-the-scenes, Matt Kohr) and G68 (UploadVR, Payton on shadows; this session also read the "no real-time shadows until 2022" and "Magical" details on that page).

## Metro Awakening

**V11. David Heaney and Don Hopper, UploadVR, "Metro Awakening Graphics Comparison: Quest 3 vs PlayStation VR2", 6 Oct 2024 [PRESS]**
URL: https://uploadvr.com/metro-awakening-graphics-comparison-quest-3-vs-playstation-vr2
- Lighting is the largest difference; on PS VR2 metals and skin reflect light, light interacts with smoke, weapon fire lights nearby objects; textures and geometry "very similar".

## Assassin's Creed Nexus VR

**V12. Ubisoft, "How Assassin's Creed Nexus VR lets players become master assassins", 12 Jun 2023 [DEV]**
URL: https://www.ubisoft.com/en-gb/game/assassins-creed/news/1tUEbPctwiUTkxV7xsLT5t/how-assassins-creed-nexus-vr-lets-players-become-master-assassins
- David Votypka: open environments, "if you can see it, you can climb it"; vignette only near objects; a "subliminal grid" underfoot at heights.

## Lone Echo

**V13. Hayden Dingman, Meta Quest Blog, "VR Classics: Lone Echo", 15 Oct 2021 [PRESS]**
URL: https://www.meta.com/blog/vr-classics-lone-echo/
- "does scale like few other VR games"; Saturn outside the station; the station "feels lived in, scuffed and scratched", toy dinosaurs, sticky notes; machinery that "thunks into place".

**V14. David Jagneaux, Tech at Meta, "Back from the Future: How Ready At Dawn Crafted 'Lone Echo'", 30 Sep 2021 [DEV]**
URL: https://tech.facebook.com/reality-labs/2021/9/how-ready-at-dawn-crafted-lone-echo-vr-adventure/
- Art director Nathan Phail-Liff: an "awe-inspiring backdrop that allows for an immersive sense of presence".

**V15. 80.lv, "Ready At Dawn at GDC18: Shifting to VR", 13 Apr 2018 [PRESS summarising DEV]**
URL: https://80.lv/articles/ready-at-dawn-at-gdc18-shifting-to-vr
- Summary of Phail-Liff's GDC 2018 talk: comfort-first art, fidelity under performance targets. No slide content in the text. (Companion to PR #131's G77.)

## Alien: Isolation

**V16. Xav de Matos, Engadget, "Making everything new, old again in Alien: Isolation", 19 Mar 2014 [DEV]**
URL: https://www.engadget.com/2014/03/19/making-everything-new-old-again-in-alien-isolation/
- Al Hope: deconstructing the film so new content "would still look and feel as though it were from the film"; "lo-fi sci-fi"; computers deliberately "slow, clunky"; tracker not "a magical device masquerading as standard video game radar"; footage degraded through VHS.

**V17. Andy Kelly, PC Gamer, "The making of Alien: Isolation", 29 Jan 2015 [DEV]**
URL: https://www.pcgamer.com/the-making-of-alien-isolation
- About three terabytes of Fox archive material (blueprints, continuity Polaroids, set photos); lo-fi realistic sci-fi over shiny futurism.

## Dishonored

**V18. Kirill Tokarev, 80.lv, "Asset & Material Production in Dishonored 2" (Yannick Gombart, Arkane), 13 Apr 2017 [DEV]**
URL: https://80.lv/articles/asset-material-production-in-dishonored-2/
- "imbed a painterly look into the art to avoid noise"; focus on medium-sized details in tiling textures; "Some parts need to be noisy and contrast with other parts very calm"; wear where "someone using your asset" would damage it; grey diffuse + mask + engine colour for variation; avoid grid-looking walls.

**V19. Shaun Prescott, PC Gamer, "Balancing art direction and level design in Dishonored 2", 10 Nov 2016 [DEV]**
URL: https://www.pcgamer.com/balancing-art-direction-and-level-design-in-dishonored-2
- Sébastien Mitton: "We have doors that are two metres, we can't do it taller" (Clockwork Soldier height); flat, usable rooftops; detail corrections enabled by the Void Engine.

## BioShock

**V20. John Gaudiosi, Unreal Engine blog, "BioShock", 21 Aug 2007 [DEV]**
URL: https://www.unrealengine.com/en-US/blog/bioshock
- Jon Chey: Rockefeller Center as the architectural source; Levine photographed "every lighting fixture, door knob, and Diego Rivera mural".

**V21. Gamersyde, "The water of BioShock" (2007) [PRESS]**
URL: https://www.gamersyde.com/news_the_water_of_bioshock-4271_en.html
- A 2K video interviewing FX artist Stephan Alexander and graphics programmer Jesse Johnson about the water effects. Page has no technique detail; used only for "dedicated people for a signature effect".

**V22. Justin McElroy, Engadget, interview with Shawn Robertson (lead artist, Irrational), 10 Jun 2011 [DEV]**
URL: https://www.engadget.com/2011/06/10/lead-artist-shawn-robertson-talks-the-aesthetic-evolution-of-bio/
- On BioShock Infinite (same studio): "the last thing we want is geometry for geometry's sake"; "the core of what a BioShock game is is a sense of space".

## Prey (2017)

**V23. 80.lv, "Art Production of Prey" (Eric Beyhl, lead environment artist; Karen Segars, lead architect), 18 Jul 2017 [DEV]**
URL: https://80.lv/articles/art-production-of-prey/
- "we only had a few wall sets to build the entire station": four modular sets; "Lighting is something that gets blocked in pretty much immediately".

**V24. Jeff Cork, Game Informer, "A Deeper Look At Prey's Striking 'Neo Deco' Design", 21 Dec 2016 [DEV]**
URL: https://gameinformer.com/b/features/archive/2016/12/21/a-deeper-look-at-preys-striking-neo-deco-design
- Era layering (1960s aluminium, Neo Deco wood and leather, quilted insulation and gold foil); Jessie Boyer: "layer this all together, it really starts to paint a picture of a world in contrast".

## Dead Space (2008 and 2023)

**V25. 80.lv, "The technological reason behind the ribbed suit design in Dead Space", 28 Nov 2024 [DEV, via artbook]**
URL: https://80.lv/articles/the-technological-reason-behind-the-ribbed-suit-design-in-dead-space
- Art director Ian Milham (quoted from The Art of Dead Space): "a serrated texture like that gives a lot for the light to play around on"; "gave the shadows a lot to do".

**V26. Motive / EA, "Inside Dead Space #3: Aboard the Ishimura" (undated; game released 27 Jan 2023) [DEV]**
URL: https://www.ea.com/ea-studios/motive/news/inside-dead-space-3-aboard-the-ishimura
- Catherine Stewart: every space "from the paneling to the lighting, is designed to be a little off"; Roy Tuazon: "busy, it's dark, shapes are everywhere", ship "treated like a main character"; one seamless environment.

**V27. Samuel Tolbert, Windows Central, Dead Space remake interview, 14 Oct 2022 [DEV]**
URL: https://www.windowscentral.com/gaming/dead-space-remake-interview
- David Robillard: "Lighting is probably one of the big ones. We have a lot of local dynamic lights"; higher-fidelity volumetrics; no camera cuts.

**V28. Motive / EA, "Art developer livestream" (undated page) [DEV]**
URL: https://www.ea.com/ea-studios/motive/news/art-developer-livestream
- Art pillars "Horror", "Immersion", "A Lived in World"; updated Ishimura light fixtures; volumetric fog. Topic list only, no quotes by speaker.

## Nintendo Switch

**V29. VGC, "The secrets of Witcher 3's lavish Switch port" (Piotr Chrzanowski, CD Projekt Red), 19 Aug 2019 [DEV]**
URL: https://www.videogameschronicle.com/features/interviews/the-secrets-of-witcher-3s-lavish-switch-port/
- Kept "all the effects including the rendering effects"; character draw distance about 20% shorter; fewer shadow cascades; textures compressed and reduced within 3.5 GB.

**V30. Nick Summers, Engadget, "How Panic Button became masters of the Switch port", 11 Jun 2019 [DEV]**
URL: https://www.engadget.com/2019/06/11/panic-button-nintendo-switch-port-interview/
- Added a large building to block an expensive view in Wolfenstein II; loads hidden in elevators and narrow passages; shaders, lighting and particles improved after feature parity.

**V31. Alana Hagues, Nintendo Life, "Digital Foundry's technical analysis of Metroid Prime Remastered", 14 Feb 2023 [PRESS]**
URL: https://www.nintendolife.com/news/2023/02/video-digital-foundrys-technical-analysis-of-metroid-prime-remastered
- Summary of DF: new light sources and glowing natural features are the defining upgrade; 900p docked, 600p handheld, 60 fps; "one of the best-looking Switch titles".

**V32. Stan Cohen, Zelda Universe, "Takizawa explains how The Wind Waker HD inspired the visual style for Breath of the Wild", 14 Mar 2017 [DEV via PRESS]**
URL: https://zeldauniverse.net/2017/03/14/takizawa-explains-how-the-wind-waker-hd-inspired-the-visual-style-for-breath-of-the-wild/
- GDC 2017: "an information-dense, mature art style"; a style that "guarantees playability from all aspects, including visibility and action".

**V33. Engadget, Breath of the Wild GDC 2017 talk report, 12 Mar 2017 [PRESS]**
URL: https://www.engadget.com/2017/03/12/breath-of-the-wild-gdc-talk/
- "cell-drawn yet detailed look is a purposeful balance between playability and helpful realism" (article summary).

## Technique and craft sources

**V34. Robert Yang, Radiator Blog, "Bevels in video games", 11 Jul 2017 [DEV, practitioner essay]**
URL: https://www.blog.radiator.debacle.us/2017/07/bevels-in-video-games.html?m=1
- Bevels are "basically what make a 3D game world look expensive"; Fresnel on angled faces; modelled bevels are hard to change; Insomniac's Ultimate Trim keeps texel density consistent.

**V35. Morten Olsen (Insomniac Games), "The Ultimate Trim: Texturing Techniques of Sunset Overdrive", GDC 2015 [DEV]**
URL: https://gdcvault.com/play/1022323/The-Ultimate-Trim-Texturing-Techniques
- Session description: a standard trim layout and normal-map structure that improved production speed, memory and performance for a small team; UV script and custom shader. Abstract only.

**V36. Naughty Dog, Uncharted 4 tech art slides (Waylon; Andrew) [DEV]**
URL: https://www.advances.realtimerendering.com/other/2016/naughty_dog/NaughtyDog_TechArt_Final.pdf
- Unified wetness function: wetness and porosity masks, puddle regions, darkening toward squared base colour, flat normals above ~98% wetness; vertex-colour wind and distance morphs; give artists few parameters covering ~80% of cases. Slides do not name the event.

**V37. Game Developer, "Last of Us lighting artist offers devs a tip: set the mood with a single light" (Gabe Betancourt, Naughty Dog, via 80 Level), 18 Apr 2017 [DEV]**
URL: https://gamedeveloper.com/art/-i-last-of-us-i-lighting-artist-offers-devs-a-tip-set-the-mood-with-a-single-light
- "Less is more"; "The key light is master"; too many lights give "muddy, confusing direction".

**V38. Robert Yang, Radiator Blog, "GDC 2018: How to light a level" (talk with David Shaver, Naughty Dog), 31 Mar 2018 [DEV]**
URL: https://www.blog.radiator.debacle.us/2018/03/gdc-2018-how-to-light-level-slides-and.html
- Key, fill, rim roles; use layout to limit approach directions, then light for them; rank exits; "Don't light everything the same"; flatten fill specular; keep a consistent lighting language.

**V39. Adrian Courrèges, "DOOM (2016) – Graphics Study", 9 Sep 2016 [PRESS, technical analysis]**
URL: http://www.adriancourreges.com/blog/2016/09/09/doom-2016-graphics-study/
- Decals stored in an atlas and applied as meshes render in the clustered forward pass; static 128×128 cubemaps as fallback; SSAO also used for specular occlusion to avoid bright artifacts in occluded areas. PC analysis; used for principles only.

## Perception studies

**V40. Adams, Gagnon, Creem-Regehr, Stefanucci, Bodenheimer, "Stay in Touch! Shape and Shadow Influence Surface Contact in XR Displays" (IEEE TVCG; arXiv 2201.01889) [STUDY]**
URL: https://ar5iv.arxiv.org/html/2201.01889
- Light (non-photorealistic) vs dark cast shadows for ground-contact judgements: larger benefit in AR (84 vs 77%, 88 vs 78%) than VR (83 vs 81%). Small sample (six participants, many trials).

**V41. Slater, Khanna, Mortensen, Yu, "Visual realism enhances realistic response in an immersive virtual environment", IEEE Computer Graphics and Applications 29(3):76–84, 2009 [STUDY]**
URL: https://scispace.com/pdf/visual-realism-enhances-realistic-response-in-an-immersive-400fyshcxd.pdf
- Pit room rendered with ray casting (no shadows or reflections) vs real-time ray tracing (dynamic shadows and reflections): RT higher on presence items (two significant), significant skin-conductance increase, heart-rate measures indicating more stress. Record page: https://diposit.ub.edu/items/85f3229e-3a22-488a-bc8d-5c1167663008/full

**V42. Hvass, Larsen, Vendelbo, Nilsson, Nordahl, Serafin, "Visual Realism and Presence in a Virtual Reality Game", 3DTV-CON 2017 [STUDY]**
URL: https://vbn.aau.dk/ws/files/259706003/3DTV_CON.pdf
- n=50; polygon count and texture resolution cut to one fifth in the low condition; high realism significantly higher on all three SUS presence items and on two physiological measures. The two variables were confounded. A related IEEE VR 2017 poster reports the same finding: https://vbn.aau.dk/da/publications/the-effect-of-geometric-realism-on-presence-in-a-virtual-reality-

**V43. Dong, Chen, Zhang, Zhang, Zhang, Zhang, "The foggy effect of egocentric distance in a nonverbal paradigm", Scientific Reports 11:14398, 2021 [STUDY]**
URL: https://pmc.ncbi.nlm.nih.gov/articles/PMC8277830
- Simulated grey fog in VR led to overestimated distances, more with denser fog; up to ~25% at 35–45 m in Experiment 3.

**V44. Leyrer, Linkenauger, Bülthoff, Mohler, "The Importance of Postural Cues for Determining Eye Height in Immersive Virtual Reality", PLOS ONE, 2015 [STUDY]**
URL: https://pmc.ncbi.nlm.nih.gov/articles/PMC4436369
- Virtual eye height −50 / 0 / +50 cm gave distance estimates of 5.23 / 4.04 / 3.17 m for 4–6 m targets (standing, n=54).

**V45. Hibbard, Goutcher, Hornsey, Hunter, Scarfe, "Luminance contrast provides metric depth information", Royal Society Open Science 10:220567, 2023 [STUDY]**
URL: https://pmc.ncbi.nlm.nih.gov/articles/PMC9929495
- "Dark is deep" local luminance cue (what ambient occlusion mimics) affects perceived depth and combines with disparity when consistent. Stereo display, not VR.

## Platform

**V46. Meta, Meta Quest 3S product page (tech specs) [FACT-DOC]**
URL: https://www.meta.com/quest/quest-3s/?intern_source=blog
- 1832×1920 per eye, Fresnel lenses, Snapdragon XR2 Gen 2, 8 GB RAM, 72/90/120 Hz, 96°×90° FOV, about 20 PPD. (Answers PR #131's open item on Quest 3S RAM.)

## Asgard's Wrath 2 (session pages only)

**V47. GDC 2024 session page, "Asgards Wrath 2: How We Built VR's Largest Open-World RPG (Presented by Meta)" [FACT-DOC]**
URL: https://schedule.gdconf.com/session/asgards-wrath-2-how-we-built-vrs-largest-open-world-rpg-presented-by-meta/903519
- Speaker listed as Chris Pruett (Meta); description only, no techniques.

**V48. Meta, Meta Connect 2024 developer session page, "Asgard's Wrath 2" (Nick Kitten, Dan Halpern, Sanzaru) [FACT-DOC]**
URL: https://developers.facebook.com/m/meta-connect-developer-sessions/asgards-wrath-2/
- "a AAA 135+ hour Unreal Engine 4 game for the Meta Quest 2"; promises UE tips and performance tooling; no techniques in the page text.

## Looked at, not used
- foro3d.com Asgard's Wrath 2 article: generic, cites no primary source, and an appended update makes unverifiable claims.
- Eurogamer Digital Foundry Half-Life: Alyx review: blocked; Epic's Metro Awakening developer interview: failed to load; combineoverwiki Alyx commentary transcript: blocked.
- PCGH Alien: Isolation interview: no usable art or lighting content.
