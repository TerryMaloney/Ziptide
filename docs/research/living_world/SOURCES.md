# Living-world research: sources

Every claim in this folder cites an ID from this file: **N** (NPCs and living world), **G** (graphics),
**E** (environmental storytelling, sound, world reaction) and **O** (openings and production).

**How these were gathered (2026-12-29).** Four research passes opened each link during this session and
paraphrased what the page actually said. A few entries say "search-confirmed" or "abstract only": for
those the URL was seen in a search result or only the session abstract was read, so lean on them
lightly. Entries that were judged weak or contradicted are marked as such and are not used for
recommendations.

**Evidence classes.** [FACT-DOC] official engine or platform documentation · [DEV] developer testimony
(talks, interviews, developer blogs) · [STUDY] experimental or academic finding, or a measurement ·
[PRESS] journalism, analysis or encyclopedic summary.

Figures appear only where a source states them, attributed to that source. Nothing here is a ZIPTIDE
benchmark: no ZIPTIDE build was measured for this research.

## N — Living world, NPCs and crowds (research sections 1 and 2)

#### Dialogue and barks

**N1. Elan Ruskin, "AI-driven Dynamic Dialog through Fuzzy Pattern Matching" (Valve, GDC 2012), slide PDF [DEV]**
URL: https://cdn.fastly.steamstatic.com/apps/valve/2012/GDC2012_Ruskin_Elan_DynamicDialog.pdf. Vault page: https://gdcvault.com/play/1015528/AI-driven-Dynamic-Dialog-through
- How it works: world facts are merged into a flat query (concept, who, speaker memory, world state) and matched against rules made of criteria. The rule with the most matching criteria wins, so specific lines override general ones, and ties are broken at random.
- What a response can do: change a fact in memory or the world, or trigger a follow-up concept on another character. Facts can expire, which stops running gags from repeating too soon.
- Conversations: the follow-up line is chosen only after the previous line finishes, so a conversation ends naturally if the situation changes.
- Scale: the Left 4 Dead series had "over ten thousand lines". Rules are bucketed by speaker, concept and map, and lookup takes under a microsecond with about 50 rules per bucket.
- On writers: "Writers make dialog. That's what you pay them for!" Writers preferred spreadsheets and script files over a visual tool.

**N2. Valve Developer Community, "Response System" [FACT-DOC]**
URL: https://developer.valvesoftware.com/wiki/Response_System
- Parts: concepts (such as TLK_DANGER and TLK_STARE), criteria, rules, response groups and responses.
- Anti-repeat controls: by default no response repeats until all have been used. Other controls are `norepeat`, `respeakdelay` ("may not be used unless the concept hasn't been spoken in at least X seconds"), `speakonce`, `matchonce` and weight.
- Used in HL2 companions, TF2, L4D/L4D2 (followups), Portal 2, CS:GO, and Half-Life: Alyx (its own rules file).

**N42. Spirit AI (Medium), "Arrow to the Knee: Dynamic Dialog Variation in Immersive Games" [PRESS/blog; no author or date on page]**
URL: https://medium.com/spirit-ai/arrow-to-the-knee-dynamic-dialog-variation-in-immersive-games-634b54e5609e
- Skyrim's guard line became a joke and "broke immersion", and mods were made to replace it.
- Suggested fixes: line sets per character type, fragmenting lines and recombining them by trait, randomised tagged templates, and lines keyed to world state.

#### Crowd perception and variety (academic)

**N3. McDonnell, Larkin, Dobbyn, Collins and O'Sullivan, "Clone Attack! Perception of Crowd Variety" (SIGGRAPH 2008 / ACM TOG) [STUDY]**
URLs: https://research.gold.ac.uk/id/eprint/15203 and https://history.siggraph.org/?p=112831
- Appearance clones are much easier to spot than motion clones.
- Appearance clones can be masked by colour variation, random orientation and motion.
- How noticeable a repeated motion is does not depend on which model performs it.
- Proximity to the viewer and characteristic motion affect how easily clones are detected.

**N4. McDonnell, Larkin, Hernandez, Rudomin and O'Sullivan, "Eye-catching Crowds: Saliency based selective variation" (ACM TOG 28(3), SIGGRAPH 2009) [STUDY]**
URL: https://www.tara.tcd.ie/items/9ffa2d7e-2a7a-4da5-8082-071b60ca0471
- Eye-tracking showed that "the head and upper torso attract the majority of first fixations." This held across orientation, motion, sex, age, size and clothing.
- Varying colour only on the salient parts worked as well as varying the full body.
- Head accessories, top texture and face texture were equally effective. Changing facial geometry was less effective.

**N13. Pelechano, Stocker, Allbeck and Badler, "Being a Part of the Crowd: Towards Validating VR Crowds Using Presence" (AAMAS 2008) [STUDY]**
URLs: https://core.ac.uk/download/76389531.pdf and https://repository.upenn.edu/entities/publication/ceae05ae-8964-40b3-b902-9ff633c23a29
- Four crowd models were compared in immersive VR. Presence questionnaires showed no significant difference between them.
- Observed behaviour: participants stepped back after collisions, sidestepped approaching agents, turned their heads to watch agents, and one waved back at an agent.
- Participant quote: "I felt bad whenever I bumped into someone."

**N18. Brom, Šerý and Poch, "Simulation Level of Detail for Virtual Humans" (Intelligent Virtual Agents 2007, Springer) [STUDY]**
URLs: https://www.springerprofessional.de/en/simulation-level-of-detail-for-virtual-humans/2882154 and https://core.ac.uk/works/16904818
- Simulation LOD is the counterpart to graphical LOD: it lowers simulation fidelity where nobody is watching.
- It supports several levels of detail and was tested in a storytelling game with dozens of complex characters (prototype "IVE").

#### VR proxemics and gaze (academic)

**N10. Bailenson, Blascovich, Beall and Loomis (2003), "Interpersonal distance in immersive virtual environments", Personality and Social Psychology Bulletin [STUDY]**
URL: https://vhil.stanford.edu/publications/avatars-and-agents/interpersonal-distance-immersive-virtual-environments
- Participants kept more distance from virtual humans approaching from the front than from the back.
- They gave more personal space to agents that made mutual gaze.
- They moved farthest away when an agent invaded their personal space.

**N11. Bailenson, Blascovich, Beall and Loomis (2001), "Equilibrium theory revisited: Mutual gaze and personal space in virtual environments", PRESENCE [STUDY]**
URL: https://vhil.stanford.edu/publications/avatars-and-agents/equilibrium-theory-revisitedmutual-gaze-and-personal-space-virtual
- All participants kept more space around agents than around similar-sized nonhuman objects.
- Female participants kept more distance from agents that made eye contact. Male participants showed no such difference.

**N12. Llobera, Spanlang, Ruffini and Slater (2010), "Proxemics with multiple dynamic characters in an immersive virtual environment", ACM TAP 8(1) [STUDY]**
URL: https://diposit.ub.edu/dspace/handle/2445/54024
- Design: 12 male participants. Characters approached one at a time or in fours.
- Arousal: skin-conductance responses rose as characters came closer, with some evidence of larger responses for four characters than for one. Responses habituated over repeated visits.
- No physiological difference was found between humanoid characters and human-sized cylinders.

**N14. Garau, Slater, Bee and Sasse, "The Impact of Eye Gaze on Communication using Humanoid Avatars" (UCL / BT; CHI 2001) [STUDY]**
URL: https://discovery-pp.ucl.ac.uk/20325/2/maia1.pdf
- The avatar with gaze tied to conversation turn-taking ("inferred gaze") "significantly outperforms" the avatar with random gaze.
- Random gaze was no better than audio only. Participants said random-gaze avatars "just kind of sat there".
- Note: the fetched text did not state the venue or year. CHI 2001 is my recollection and is unverified.

#### Assassin's Creed and Ubisoft crowds

**N5. François Cournoyer, "Massive Crowd on Assassin's Creed Unity: AI Recycling" (GDC 2015) [DEV]**
URL: https://www.gdcvault.com/play/1022141/Massive-Crowd-on-Assassin-s
- Techniques: AI LOD, pooling that can "swap from low-res NPCs to high-res NPCs without the player noticing", and a "simplistic AI brain" for the thousands of background NPCs.
- Limits and result: 40 full AIs and 120 high-res models, giving 10,000 crowd NPCs on screen.

**N6. Christine Blondeau, "Postmortem: Developing Systemic Crowd Events on Assassin's Creed Unity" (GDC 2015) [DEV]**
URL: https://www.gdcvault.com/play/1022211/Postmortem-Developing-Systemic-Crowd-Events
- Non-player-centric systemic events create spontaneous gameplay. Only the abstract was read.

**N7. Jamin Warren, Killscreen, "Assassin's Creed Unity: making the crowd the main character" (June 2014) [PRESS + DEV quotes]**
URL: https://www.killscreen.com/assassins-creed-unity-making-crowd-main-character
- James Therien (Ubisoft): "We have 5000 people in a crowd at once."
- Moods change facial expression and gait.
- "Crowd stations" are small incidents such as a beating, a murder scene or a purse theft.
- More than 70 animators worked on crowd variety.

**N8. Charles Lefebvre, "Virtual Insanity: Meta AI on Assassin's Creed: Origins" (GDC 2018) [DEV]**
URL: https://gdcvault.com/play/1025296/Virtual-Insanity-Meta-AI-on
- Meta AI is a systemic engine that gives people, animals and vehicles needs and drives.
- Entities switch between virtual and real states, form groups, and keep items over time.

**N9. Ubisoft News, "Assassin's Creed Origins: Building Living Worlds Through Artificial Intelligence" (2 May 2018; quotes Lefebvre) [DEV]**
URL: https://news.ubisoft.com/en-us/article/322805/assassins-creed-origins-building-living-worlds-through-artificial-intelligence
Three simulation states:

| State | When | Update rate |
|---|---|---|
| Virtual | Out of view | Every 5 to 15 s, depending on distance |
| Bulk | Visible, less detail | Every other frame when seen, 1/s when unseen |
| Real | Within 80 m | Every frame |

- NPCs show status tags (travelling, sleeping, eating, working), and routines feed stealth gameplay.
- The article says "it would be impossible to provide every NPC with a personal quest."

**N49. Roxanne Blouin-Payer, "Helping It All Emerge: Managing Crowd AI in Watch Dogs 2" (GDC 2017 AI Summit) [DEV]**
URLs: https://gdcvault.com/play/1024152/Helping-It-All-Emerge-Managing and https://gamedeveloper.com/design/video-how-i-watch-dogs-2-i-created-a-reactive-crowd-of-npcs
- Goal: reactive characters that produce "unique, unscripted, but ultimately memorable anecdotes".
- Game Developer: "The responsive crowd is what makes messing with technology so enjoyable."
- Only the abstract was read, so no specific techniques were verified.

#### Hitman

**N22. Kasper Fauerby, "Crowds in Hitman: Absolution" (GDC 2012) [DEV]**
URL: https://gdcvault.com/play/1015315/Crowds-in-Hitman
- About 1,200 characters on screen at 30 fps on that console generation. Each one can be interacted with individually.

**N23. Mika Vehkala, "Creating the AI for the Living, Breathing World of Hitman: Absolution" (GDC Europe 2013) [DEV]**
URL: https://gdcvault.com/play/1019353/Creating-the-AI-for-the
- Covers the AI and animation software layers for social stealth. Abstract only.

**N24. Tommy Thompson, "The AI of Hitman (2016)", Game Developer (2019) [PRESS analysis]**
URL: https://gamedeveloper.com/design/the-ai-of-hitman-2016-
- Crowd agents run a simple state machine (idle, walk, pending walk) and can be promoted to full behaviour-tree AI.
- Player actions emit "behaviour zones" that pulse "within a certain radius and angle", telling nearby agents to look, avoid, become alert, get scared or go prone.
- Exit paths for "panic flows" are precomputed.
- Group "situations" give each NPC a role.
- Routines "need to be predictable and reliable", and some reactions are deliberately delayed.

#### Alien: Isolation, F.E.A.R., Dishonored

**N25. Tommy Thompson, "The Perfect Organism: The AI of Alien: Isolation", Game Developer [PRESS analysis]**
URL: https://www.gamedeveloper.com/design/the-perfect-organism-the-ai-of-alien-isolation
- A director/alien split: the director knows where the player is, and the alien must find the player with its own senses.
- A "menace" gauge pulls the alien back to give the player rest.
- The search route deliberately backtracks so it looks like double-checking.
- The behaviour tree has 100+ nodes, with branches unlocked over time but never because the player died.
- The alien teleports only twice in a 12 to 18 hour campaign, both times for cutscenes.

**N15. Jeff Orkin, "Three States and a Plan: The A.I. of F.E.A.R." (GDC 2006) [DEV]**
URL: https://pages.cs.wisc.edu/~dyer/cs540/handouts/gdc2006_orkin_jeff_fear.pdf
- The character FSM has only three states: Goto, Animate and UseSmartObject. A GOAP planner sits on top.
- "Flanking" emerges from each AI picking the nearest valid cover.
- Squad barks are chosen after the squad has decided what to do, which creates an impression of communication (the paper calls this "smoke and mirrors").
- A survivor saying "I need reinforcements" makes players expect enemies that no system actually spawns.
- Lines can also explain why an AI isn't acting ("I've got nowhere to go!").

**N26. PC Gamer, "How Dishonored 2's guards came to be driven by a Left 4 Dead-like mastermind AI" (GDC 2017 talk by Laurent Couvidou) [PRESS reporting DEV]**
URL: https://www.pcgamer.com/au/dishonored-2s-guards-are-driven-by-a-left-4-dead-like-mastermind-ai
- A "crew mastermind" assigns roles (captain, flanker, shooter) on top of each guard's own rule-based AI.
- In the article's words, it is an invisible AI that whispers "stand here" and "you're the captain now".

**N27. AV Club, "Dishonored 2 director Harvey Smith on how to make video games feel alive" [DEV]**
URL: https://www.avclub.com/dishonored-2-director-harvey-smith-on-how-to-make-video-1798254246
- Players want a "sealed ecosystem" that responds to what they do.
- Arkane's approach is "less characters but each one is a little deeper", with rooms and notes that reveal who lives there.

#### Half-Life: Alyx and VR titles

**N28. UploadVR, Valve interview on Half-Life: Alyx (Jason Mitchell, Greg Coomer) [DEV]**
URL: https://uploadvr.com/valve-interview-half-life-alyx/
- On close contact: Valve knows VR "is not a perfect reproduction" of human interaction, and "we still limit the amount of time that you spend with those characters."
- On the Vortigaunt: it is "extra great because he's not a human", so its animation flaws are less exposed than a human's would be.
- On density: "the density of interactions is just enormously higher" than in HL2.
- On threats: "we don't make things come from behind you … generally."
- Combat AI lives longer in VR, so the Combine were given more varied behaviour.

**N29. PC Gamer, "How fidgeting playtesters convinced Valve to drastically shorten Half-Life: Alyx's intro" (Dario Casali, Erik Wolpaw) [DEV]**
URL: https://pcgamer.com/how-fidgeting-playtesters-convinced-valve-to-drastically-shorten-half-life-alyxs-intro
- The original intro had about 35 minutes of choreographed scenes. VR players grew fidgety, picked things up, threw cups and opened doors, so the scenes were cut.
- In VR, players walk into characters and put their heads inside them.
- Alyx has far fewer face-to-face meetings than earlier games. Russell talks through a headset.

**N30. SteamDB, Half-Life: Alyx developer AMA [DEV]**
URL: https://steamdb.info/blog/half-life-alyx-developer-team-ama
- Combine soldier AI was revisited from HL1.
- "Some creatures respond to audio more than others."
- Playtesters reported a headcrab carrying a bucket as a bug, although it was intended.

**N44. Unreal Engine developer interview, "The Walking Dead: Saints & Sinners Chapter 2" (Peter Akemann, Skydance) [DEV]**
URL: https://www.unrealengine.com/developer-interviews/the-walking-dead-saints-sinners-2-continues-to-raise-the-vr-bar
- On-screen limit: raised from 8 to 10 on Quest. PC and console support 20+.
- Off-screen pool: "many more Walkers … in play but only burns cycles processing the most important ones", using Unreal's Significance system.
- Spawning is always off-screen and almost never pops in or out.
- A few enemies up close are enough to overwhelm the player.
- Perception is light-based.

**N45. Meta blog, "Best on Quest 3" (Red Matter 2, Espire 2, Saints & Sinners) [DEV]**
URL: https://www.meta.com/blog/best-on-quest-3-red-matter-2-walking-dead-saints-sinners-espire-2/
- Espire 2 used the Quest 3 headroom for "hundreds of these atmospheric particles" and ambient cockroaches and birds.
- Saints & Sinners: "the number of walkers that we're able to render on screen simultaneously". No figure is given.

**N46. Jamie Feltham, UploadVR, "Lone Echo's Olivia Rhodes is VR's best character yet" (8 Mar 2019) [PRESS]**
URL: https://uploadvr.com/lone-echo-olivia-rhodes/
- Liv "isn't afraid to get right up to the player's eyes and make sure they meet her own."
- She reacts to the player's actions (hand wave, banging on the pod).
- No developer quotes in the article.

**N47. John Scott Tynes, "VR Cinematic Storytelling Part Three: Character Presence", Game Developer blog (4 May 2017) [DEV blog]**
URL: https://gamedeveloper.com/game-platforms/vr-cinematic-storytelling-part-three-character-presence
- Head and eye look-at was driven by bone overrides aimed at the HMD and could be toggled by animation events. It "only works within fairly narrow limits."
- Characters "look their best close up". At a distance a face was only a few pixels tall.
- In testing with hundreds of people, viewers mirrored posture, and "When he gestures, they look in that direction."

#### Animation detail

**N48. Joakim Hagdahl, "Animation – Details" (realtime-animation-tips) [DEV]**
URL: https://sites.google.com/view/realtime-animation-tips/tutorials/animation-details
- Head tracking should spread down the spine with decreasing strength. Eyes take the last 15 to 20% of the movement.
- NPCs can look ahead along their path or glance at each other while passing.
- A "glance system" briefly breaks tracking so look-at doesn't feel robotic.
- Additive layers can show states such as hurt or carrying with fewer animations.

**N52. Unity Scripting Reference, AnimatorCullingMode (Unity 6.1) [FACT-DOC]**
URL: https://docs.unity3d.com/6000.1/Documentation/ScriptReference/AnimatorCullingMode.html
- AlwaysAnimate.
- CullUpdateTransforms: "Retarget, IK and write of Transforms are disabled when renderers are not visible."
- CullCompletely: "Animation is completely disabled when renderers are not visible."

#### Rockstar

**N31. Wccftech, "Rockstar Explains How The New NPC Interaction System in RDR2… Came To Be" (Imran Sarwar, Official Xbox Magazine) [DEV]**
URL: https://wccftech.com/rockstar-explains-npc-interaction-rdr2/amp/
- "The gang know when Arthur is in camp and when he's caused trouble out in the world."
- AI was upgraded for "better memories".
- Greet/antagonise options depend on the person's type and the situation.

**N32. GamesRadar, "A fundamental Red Dead Redemption 2 system provided the basis for how GTA 6's NPCs work…" (Jason Schreier report; Rob Nelson quotes) [PRESS]**
URL: https://www.gamesradar.com/games/grand-theft-auto/a-fundamental-red-dead-redemption-2-system-provided-the-basis-for-how-gta-6s-npcs-work-but-it-was-nearly-cut-because-of-an-ambitious-rockstar-studio-head/
- The aim button doubles as greet/antagonise.
- Prototyped by VP of animation Mark Tennant around 2014–15. Nelson: "This will revolutionize the way our games and our worlds work."

**N33. Wccftech, "Rockstar worked 100-hour weeks… NPCs have 80-page scripts each" [PRESS quoting DEV]**
URL: https://wccftech.com/rockstar-worked-100-hours-weeks-rdr2/
- Lazlow Jones: "even the peds have 80-page scripts each."
- About 1,200 actors, about 700 of them voices. The article does not attribute the cast figures.

**N34. Business Insider NL, following RDR2 NPCs for a full day (DefendTheHouse YouTube) [PRESS / player observation]**
URL: https://businessinsider.nl/red-dead-redemption-2-following-npcs-for-full-day-video-2018-11
- A shepherd works from about 8 a.m., goes to the bar around 9:15 p.m. and sleeps after midnight.
- A construction worker drinks from a flask and passes out at a bar table.

**N35. Randen Banuelos, "Breaking down GTA V's pedestrian dialogue system: an analysis with speculative examples", Game Developer (24 Sep 2024) [PRESS, explicitly speculative]**
URL: https://gamedeveloper.com/design/breaking-down-gta-v-s-pedestrian-dialogue-system-an-analysis-with-speculative-examples
- The author's inference: archetypes weighted by district spawn zones, a dialogue pool per archetype (greet, bumped, too close, gun seen, ambient), and short NPC-to-NPC replies that end exchanges.
- These are not confirmed by Rockstar.

#### CD Projekt Red

**N36. Tom's Hardware, "Not a Bug: Cyberpunk Deletes Idling Cars, Scared Crowds" [PRESS]**
URL: https://www.tomshardware.com/news/cyberpunk-deletes-idling-cars-scared-crowds
- Stopped cars and fleeing NPCs vanish when the player looks away (first reported by Gareth Damian Martin; reproduced by Tom's).
- Jarred Walton: NPCs are "cardboard cutouts … there's zero intelligence to them."

**N37. PC Gamer, "As CDPR resurrected Cyberpunk 2077, it focused on one word: 'believability'" (Gabe Amatangelo) [DEV]**
URL: https://pcgamer.com/as-cdpr-resurrected-cyberpunk-2077-it-focused-on-one-word-believability
- "Believability was the north star."
- NPC actions were defined in "volumes" with very specific properties, and Amatangelo pushed for systemic replacements.

#### Bethesda

**N38. UESP, "Oblivion Fan Interview" (unnamed Bethesda developer) [DEV]**
URL: https://en.uesp.net/wiki/General:Oblivion_Fan_Interview
- Radiant AI aimed for Fargoth-style behaviour "without any scripting".
- "We have the behaviors, and we're trying to maximize the players perception of what's happening."
- About 1,000 NPCs.

**N39. GamesBeat, "Dimming the Radiant AI in Oblivion" (quotes Emil Pagliarulo) [PRESS + DEV quote]**
URL: https://gamesbeat.com/dimming-the-radiant-ai-in-oblivion/
- Radiant AI was toned down because unpredictable NPCs "screws up our quests!"
- Example: addicts murdered a skooma dealer who was needed for a quest.
- The author, after 200+ hours, found the shipped NPCs "sedated".

**N40. PC Gamer, "Skyrim's version of Radiant AI was developed from a drawing Todd Howard made on a napkin" (Bruce Nesmith) [DEV]**
URL: https://www.pcgamer.com/games/the-elder-scrolls/skyrims-version-of-radiant-ai-was-developed-from-a-drawing-todd-howard-made-on-a-napkin/
- About 30 monitored player actions trigger condition-checked quests, such as a relative seeking revenge.
- "The world sees the player."

**N41. FRVR Blog (Lewis White, 16 Oct 2025), Nesmith on the FRVR Podcast [DEV]**
URL: https://frvr.com/blog/news/elder-scrolls-designer-explains-that-radiant-ai-is-an-enormous-investment-for-bethesda-but-every-improvement-actually-makes-it-less-noticeable-to-players/
- Radiant AI was an "enormous" investment.
- Skyrim's smoother version is less noticed than Oblivion's glitchy one. Nesmith admits he cannot fully back this claim with evidence.

#### Warhorse (Kingdom Come)

**N19. Petr Smrcek, "Supporting Thousands of NPCs in Kingdom Come: Deliverance & KCD II" (GDC 2026 session page) [DEV]**
URL: https://schedule.gdconf.com/session/supporting-thousands-of-npcs-in-kingdom-come-deliverance-kingdom-come-deliverance-ii/915120
- KCD II has nearly 2,400 NPCs, about half in one city, with daily routines that continue far from the player.
- AI LOD manages frame time and memory, while scripting stays "largely unaware of LOD changes".

**N20. GamesRadar, KCD horses / Matej Marko (Warhorse AI programmer, GDC) [DEV]**
URL: https://gamesradar.com/games/rpg/kingdom-come-deliverance-had-to-add-complex-pathfinding-for-just-2-npcs-that-owned-horses-if-you-want-to-do-this-feature-you-have-to-support-it
- A "Long Distance Move" behaviour handles trips such as home to work or the pub.
- "Only two NPCs in the whole game own a horse… If you want to have this feature, you have to support it."

**N21. Wccftech, KCD2 dynamic NPC routines (Martin Ziegler, Epic Games Store interview) [DEV]**
URL: https://wccftech.com/kingdom-come-deliverance-2-dev-talks-about-dynamic-npc-routines-and-emergent-storytelling-for-side-quests/
- NPCs "alter this routine if there was violence or theft in the region recently", staying home or carrying weapons.

#### Other games

**N43. GameSpot, "The Last Of Us 2's Enemy AI Is Getting A Big Upgrade" (Anthony Newman) [DEV + PRESS]**
URL: https://www.gamespot.com/articles/the-last-of-us-2s-upgraded-enemy-ai-will-make-for-/1100-6470119/
- New "vague knowledge" state between aware and unaware.
- Newman: "We all know human beings, we interact with human beings every day."
- GameSpot's own text: enemies have names, and companions call out and mourn when they find bodies.

**N16. Kenneth Forbus and Will Wright, "Some notes on programming objects in The Sims" (2001) [DEV/FACT-DOC]**
URL: https://qrg.northwestern.edu/papers/Files/Programming_Objects_in_The_Sims.pdf
- Each object carries its own behaviours. Each behaviour has a procedure, an availability check, and advertisements of which motives it satisfies.
- Sims pick "the behavior that maximizes their current happiness".
- Advertisements fade with distance. Over-weighted advertisements make behaviours "addictive".

**N17. Game Developer, "GDC 2012: Sims team's Graham says ambient AI tells better stories" [DEV via PRESS]**
URL: https://gamedeveloper.com/programming/gdc-2012-i-sims-i-team-s-graham-says-ambient-ai-tells-better-stories
- Criticises endless loops, citing a Dragon Age NPC "fixing a wagon forever".
- Ultima VII had schedules in 1992.
- Rat Race used "a very simple utility-based design".
- Ambient AI "can be done simply and cheaply".

**N50. Elan Ruskin, "Marvel's Spider-Man: A Technical Postmortem" (GDC 2019) [DEV]**
URL: https://gdcvault.com/play/1026496
- Covers how pedestrians, traffic, street vignettes and random crimes grew from simple beginnings into part of the living city. Abstract only.

**N51. GamesRadar, Spider-Man 2 NYC walla recording (Jerry Berlongieri, Insomniac senior audio designer) [DEV]**
URL: https://gamesradar.com/marvels-spider-man-2-developer-created-the-sounds-of-new-york-city-by-getting-a-bunch-of-people-to-talk-and-walk-around-in-circles
- Distant street voices come from "walla" groups recorded walking in circles past microphones.
- "The sounds of NYC come to life through many, many sonic layers."
- Pedestrians switch from group murmur to solo lines when approached.

**N61. CEDEC 2017 Nintendo BotW talks, community translation (Matt Walker), GitHub gist [PRESS translation of DEV talks]**
URL: https://gist.github.com/idbrii/e39fe96279aa1670319bfa521d907399
- Village music is placed as dense, unique emitters, so places feel distinct.
- Ambient sound emitters were placed procedurally with rules (birds only around trees).
- **No NPC-schedule content.**

#### Generative AI NPCs

**N53. Ubisoft News, NEO NPC (March 2024; Virginie Mosser, Mélanie Lopez Malet) [DEV]**
URL: https://news.ubisoft.com/en-us/article/5qXdxhshJBXoanFZApdG3L/how-ubisofts-new-generative-ai-prototype-changes-the-narrative-for-npcs
- Built with an Inworld LLM and Nvidia Audio2Face, with writers authoring backstories.
- Filters for toxic input. Bias correction was needed (a character drifted flirtatious).
- A prototype "not yet ready" for a game. No latency figures given.

**N54. PC Gamer (Andy Chalk), "Ubisoft shows off AI-powered NEO NPCs at GDC…" [PRESS]**
URL: https://www.pcgamer.com/software/ai/ubisoft-shows-off-ai-powered-neo-npcs-at-gdc-it-could-be-the-start-of-a-fantastic-paradigm-shift-but-lets-be-honest-it-probably-wont
- Calls the announcement "an overexcited sales pitch" and says the NPCs "aren't yet ready to step into the spotlight."
- No hands-on play.

**N55. Wccftech (14 May 2024), Inworld's Nathan Yu interview [DEV]**
URL: https://wccftech.com/inworld-reckons-costs-are-going-to-go-down-a-lot-and-its-gen-ai-npc-tech-will-run-locally-even-on-consoles/
- At the time it ran on Inworld's servers.
- Yu: "the costs are going to go down significantly"; hybrid local/cloud is possible.
- If local inference hurts rendering, "that becomes a nonstarter conversation for a lot of studios."

**N56. Tom's Hardware (20 Aug 2024), "Nvidia's first AI NPC debuts in Mecha BREAK — Minitron 4B model only requires 2GB of VRAM" [PRESS]**
URL: https://tomshardware.com/tech-industry/artificial-intelligence/nvidias-first-ai-npc-debuts-in-mecha-break-minitron-4b-model-only-requires-2gb-of-vram
- Runs locally on RTX GPUs (2060 and up).
- About 300 ms locally versus "a few seconds" in the cloud.

**N57. Sports Illustrated (videogames.si.com), Nvidia Covert Protocol hands-on [PRESS]**
URL: https://videogames.si.com/features/covert-protocol-hands-on
- About 3 s per reply (cloud). Delivery was monotonous, and progression felt like "guess the prompt".
- Voice actors Yuri Lowenthal and Cissy Jones raised labour concerns.

**N58. Khan et al. (KAUST), "AIvaluateXR / LoXR: Performance Evaluation of Locally Executing LLMs on XR Devices", arXiv:2502.15761v2 [STUDY]**
URL: https://arxiv.org/html/2502.15761v2
- Setup: 17 models (0.5B–7B) on Quest 3, Magic Leap 2, Vivo X100s Pro and Vision Pro. Quest 3 ran CPU-only via llama.cpp (no GPU support).
- Quest 3 results:
  - Highest error count ("frequent retries")
  - About 2.35 GB average memory
  - About 9.7% battery lost per 10-minute run
- This was a benchmark with no game rendering at the same time.

**N59. UploadVR (21 Jul 2023), Qualcomm/Meta on-device Llama [PRESS]**
URL: https://uploadvr.com/meta-qualcomm-llama-ai-quest-on-device
- Qualcomm did not name Quest or XR2 and gave no figures.
- UploadVR noted that even quantised 7B models need about 3.5 GB and heavy compute, while VR must hold at least 72 fps.

**N60. 80.lv, GDC 2026 State of the Game Industry (reported 13 Nov 2026) [PRESS reporting survey]**
URL: https://80.lv/articles/gdc-2026-survey-55-of-developers-consider-ai-s-impact-on-games-negative/
- 2,300+ respondents.
- 40% use generative AI.
- 55% view AI's impact on games as negative, 35% mixed, 8% positive.

#### Sources found but NOT verified for the requested claims

- **Zelda: Breath of the Wild NPC schedules:** no developer source found. A GameSpot gallery and the CEDEC translation (N61) were checked and say nothing on schedules, so any claim about them is unverified.
- **Star Wars Outlaws, Metro Exodus, Red Matter 2:** no developer source on NPC or crowd techniques was fetched. Red Matter 2 appears only in N45, about rendering.
- **GTA V:** no Rockstar technical source. N35 is explicitly speculative.
- **Bobby Anguelov:** search found his GDC "AI Arborist" behaviour-tree session (gdcvault 1024703), but the page was not fetched or used.
- **Damian Isla:** not covered.
- **NME on NEO NPC fan reaction:** the fetch failed, so it is not used.
- **TLOU2 in general:** no source on ambient or civilian life. The claim about names and mourning comes from GameSpot's text (N43), not a quoted developer.

## G — Standalone VR graphics (research section 3)

#### Meta platform docs and Meta developer blog

- **G1** Meta, "Unity perf" (performance targets). https://developers.meta.com/horizon/documentation/unity/unity-perf/ [FACT-DOC]. Gives example draw-call ranges per frame. Quest 3/3S: Busy 200–300, Medium 400–600, Light 700–1,000. Quest 2/Pro: 80–200 / 200–300 / 400–600. "Internally recommended" triangles per frame: Quest 3/3S 1.3M–1.8M, Quest 2/Pro 750k–1M. Interactive apps "must achieve a minimum of 72 FPS"; media apps can aim for 60. Results vary with pipeline state changes, thread capacity and graphics-API use. Advice: lock CPU/GPU levels before profiling.
- **G2** Meta, "Device optimization comparison". https://developers.meta.com/vr/resources/device-optimization-comparison/ [FACT-DOC]. Quest 3 GPU is "~2.5x Quest 2 GPU". XR2 Gen 2, 8 GB RAM, 2064×2208 per eye. Quest 3 targets 72 Hz with 90 Hz recommended. Draw calls "under 200" on Quest 3 (under 100 on Quest 2). Triangles "under 1.5M" (750K on Quest 2). ASTC is advised, and bloom, AO and SSR are to be limited on Quest 2. **This page does not agree with G1** (see Synthesis §d.4). It has no Quest 3S column.
- **G3** Meta, VRC.Quest.Performance.1. https://developers.meta.com/horizon/resources/vrc-quest-performance-1/ [FACT-DOC]. "Interactive applications must use a refresh rate of 72 Hz, 80 Hz, 90 Hz, 96 Hz, 100 Hz or 120 Hz". "Apps must maintain a rendering rate of at least 60 fps". Tested with OVR Metrics over the content or 45 minutes, whichever is shorter. While AppSW is in use, an app may render at half the refresh rate, provided it generates motion vectors that minimise artifacts.
- **G4** Meta, "Render scale" (OS). https://developers.meta.com/horizon/documentation/unity/os-render-scale/ [FACT-DOC]. Default eye buffer at scale 1.0: Quest 2 1440×1584; Quest 3 and Quest 3S 1680×1760 per eye. Scaling up to physical screen resolution is ~1.09 on Quest 3S (no Quest 3 figure given). Too low a scale can fail VRC.Quest.Performance.4. Dynamic Resolution overrides the value.
- **G5** Meta, "Dynamic resolution (Unity)". https://developers.meta.com/horizon/documentation/unity/dynamic-resolution-unity/ [FACT-DOC]. "enabling dynamic resolution is a prerequisite for accessing the highest GPU levels." Unity does not support it on GLES, only Vulkan. With FFR/ETFR enabled, the runtime raises foveation before lowering resolution. Known URP issues: Forward+ light misalignment, RenderObjects shifting, and an extra intermediate pass when scale ≠ 1.0. Profile with it off. Configured on OVRCameraRig (Meta XR Core SDK).
- **G6** Meta, "Fixed foveated rendering (Unity)". https://developers.meta.com/horizon/documentation/unity/unity-fixed-foveated-rendering/ [FACT-DOC]. Levels Off/Low/Medium/High/HighTop (HighTop behaves as High under OpenXR). With dynamic FFR the chosen level becomes a maximum. The "Meta XR Subsampled Layout" feature needs Vulkan and OpenXR plugin ≥1.9.0; it reduces bandwidth and removes peripheral pixelation.
- **G7** Meta, "Fixed foveated rendering" (OS). https://developers.meta.com/horizon/documentation/unity/os-fixed-foveated-rendering/ [FACT-DOC][STUDY]. "FFR can result in a 25% gain in performance with pixel-intensive applications." In one ALU-bound example: 6.5% at Low, 11.5% at Medium, 21% at High. Simple shaders that aren't fill-bound may see little gain, and Low can be a net loss. Compositor layers are not affected by FFR. Change levels at scene transitions, because a mid-scene change is noticeable.
- **G8** Meta, "Application SpaceWarp (Unity)". https://developers.meta.com/horizon/documentation/unity/unity-asw/ [FACT-DOC]. "up to 70 percent additional compute", based on initial testing. Materials must be modified, and unmodified materials produce artifacts. Semi-transparent objects: "motion vectors cannot correctly be blended between objects". Vulkan only. Unity 2022.3.15f1+, 6000.0.9f1+ or 6000.4.0f1+ (the last is recommended). Toggle with `OVRManager.SetSpaceWarp`.
- **G11** Meta, "Vulkan subpasses (Unity)". https://developers.meta.com/horizon/documentation/unity/vulkan-subpasses/ [FACT-DOC]. Unity **6000.0.40–6000.2.x** needs Meta's `17.0.4-subpass` URP fork branches. 6000.3+ supports subpasses natively with RenderGraph (On-Tile Post Process renderer feature). Tile-compatible effects: tonemapping, colour adjustments/curves/LUT, lift-gamma-gain, split toning, white balance, channel mixer, SMH, film grain, vignette. Bloom, DoF and motion blur cannot work this way. **Before 6000.3, Dynamic Resolution and AppSW are incompatible with these branches.**
- **G13** Meta, "Advanced GPU pipelines" (Quest tiling). https://developers.meta.com/vr/documentation/unity/po-advanced-gpu-pipelines/ [FACT-DOC][STUDY]. GMEM is 1 MB on XR2 and ~2 MB on XR2 Gen 2. Clear or invalidate every attachment: "It is absolutely critical that either one or the other is done." Invalidate depth at the end of the pass (DONT_CARE). Avoid storing MSAA subsamples, and resolve in hardware instead. In an example capture (1216×1344, 2×MSAA, 10.62 ms total), loads cost ~1.5 ms and StoreDepthStencil 0.871 ms. A full-screen pass without depth in direct mode gets no FFR. A separate tonemap pass adds a fixed store cost. On Adreno 540/650, subpass reads of 2 MSAA subsamples are ~free but 4 are not.
- **G14** Meta, "MSAA analysis for Meta Quest". https://developers.meta.com/horizon/documentation/native/android/mobile-msaa-analysis/ [FACT-DOC][STUDY]. "you should almost always use MSAA … however you should not go over 4x". "better to spend GPU time on higher resolution render targets than further increase MSAA." Overhead is 0.5–1.5 ms/frame depending on content and GPU level. Example: normal fragment at GPU level 2, render 2.65→3.15 ms and resolve 0.17→0.44 ms. Expect ~10–15% added time for a medium-complexity app. 2× was not tested.
- **G15** Meta blog, Trevor Dasch, "Common Rendering Mistakes". https://developers.meta.com/vr/blog/common-rendering-mistakes-how-to-find-them-and-how-to-fix-them/ [DEV/FACT-DOC]. "We recommend 4x MSAA". Use alpha-to-coverage instead of cutout. Mipmaps and trilinear on all textures, anisotropic on environment floors. A mip bias of −0.7 on high-detail textures. Make solid UI opaque to avoid shimmer. (No date shown.)
- **G16** Meta blog, Trevor Dasch, "PC Rendering Techniques to Avoid when Developing for Mobile VR" (19 Nov 2019). https://developers.meta.com/vr/blog/pc-rendering-techniques-to-avoid-when-developing-for-mobile-vr/ [DEV]. Avoid: deferred (resolve "~1ms … to 3ms+"), depth pre-pass, HDR ("will double your resolve cost"), post-processing (each pass "immediately removes about 1ms"), real-time cascaded shadows ("1-4x" geometry processing), depth/framebuffer sampling, geometry shaders, and naive mirrors ("tripled your draw calls"). Alternatives: colour grading in the fragment shader, bloom faked with billboards, blob/planar shadows. Written for Quest 1; the update note says Quest 2 makes shadow maps easier to budget.
- **G17** Meta, "Forward+ rendering (Unity)". https://developers.meta.com/vr/documentation/unity/unity-forward-plus-rendering/ [FACT-DOC][STUDY]. Stock Forward+ "is slow on Quest devices" because of reflection-probe work. **For Unity 6000.0–6000.2 use Meta's `6000.0/forward-plus` URP fork branch; 6000.3+ built-in URP has the Quest optimisations.** Disable Probe Blending and Probe Atlas Blending. Forward+ starts to win "at around 5 lights". Viking Village: ~7.5 ms for both paths at 5 lights; at 30 lights, Forward ~12 ms vs Forward+ ~8.5 ms. For few dynamic lights, "stick with a Forward renderer".
- **G18** Meta, "Unity mobile performance intro" (legacy guidance). https://developers.meta.com/horizon/documentation/unity/unity-mobile-performance-intro/ [FACT-DOC, dated]. ASTC; "Always use mipmaps"; trilinear; one anisotropic lookup per fragment. "Always use baked lightmaps rather than precomputed GI." Non-directional lightmapping. Light probes for dynamic objects. "Avoid alpha tested / pixel discard transparency." "50,000 static triangles per-eye per-view is a conservative target." 16-bit depth buffer for most scenes. These numbers are Quest 1-era; do not use them as Quest 3 budgets.
- **G19** Meta blog, Gabor Szauer, "Tech Note: Unity Settings for Mobile VR" (12 Apr 2018). https://developers.meta.com/horizon/blog/tech-note-unity-settings-for-mobile-vr/ [DEV, dated]. ASTC; Single Pass (multiview) "one of the most important options"; 4× MSAA (2× if 4× is too costly); hard shadows only or none; 2-bone skinning; Forward path. Its GLES3 advice is superseded by G26/G27 (Vulkan).
- **G20** Meta blog, Joe Rozek (Arm), "Top Tips from Arm for VR Asset Optimization" (2 Oct 2020). https://developers.meta.com/horizon/blog/top-tips-from-arm-for-vr-asset-optimization/ [DEV]. Start ASTC at "5x5 or 6x6" and use larger blocks for assets that cover little of the view. Mipmaps. Micro-triangles of 1–10 px are wasteful. Avoid long thin triangles. Alpha-to-coverage instead of blending/sorting.
- **G21** Meta design guide, "Art and performance". https://developers.meta.com/horizon/design/art-and-performance/ [FACT-DOC]. Bake static lighting into lightmaps and probes; "Dynamic shadows can have a huge impact on performance"; "Dense foliage can cause significant overdraw"; full-screen motion blur and bloom "add significant fill-rate overhead". The triangle budget is a per-frame total.
- **G22** Meta design guide, "Lighting and effects". https://developers.meta.com/horizon/design/lighting-and-effects/ [FACT-DOC]. "Bake lighting whenever possible"; use real-time lights sparingly; emissive materials for glow/neon; avoid sudden brightness changes for comfort.
- **G23** Meta blog, Elie Arabian & Matt Ostgard, "VR Unity Sample for Developing High Quality Visuals on Quest" (7 Jan 2020). https://developers.meta.com/horizon/blog/vr-unity-sample-for-developing-high-quality-visuals-on-quest-how-to-get-started-tips-from-arabian-art-studios/ [DEV]. Lighting fully baked offline (V-Ray) into textures. Static geometry uses the (L)URP **Unlit** shader ("only one texture lookup"). No dynamic Unity lights. Light probes and reflection probes for dynamic objects. Objects combined to cut draw calls; large surfaces cut up to help occlusion culling. Caveat: flashlight-style dynamic lights would not look good in this pipeline.
- **G24** Meta blog, "Showdown on Quest Part 2: How We Optimized the PC VR demo for Meta Quest 2". https://developers.meta.com/vr/blog/showdown-on-quest-part-2-how-we-optimized-the-pc-vr-demo-for-meta-quest-2/ [DEV]. Budget "13.9 ms for 72 FPS or 11.1 ms for 90 FPS". Use static lights only, because dynamic lights caused fill-rate hitches. Window reflections were dropped as too expensive. Disable lightmap directionality and use "Fully Rough" to cut instructions. 2-bone skinning. A PSO cache prevents hitches. Explosion-material noise levels cut from 7 to 2. As a last resort, pixel density 1.0→0.9.
- **G25** Meta, "Unreal sample: rendering techniques". https://developers.meta.com/vr/documentation/unreal/unreal-sample-rendering-techniques [FACT-DOC]. Distance-field baked shadows ("Same texture memory as standard lightmaps", with sharp edges at any distance). Cubemap portal: "Lower cost but lacks stereo parallax" vs a per-eye stereo portal. LUT colour grading. Cascaded shadows with PCF 2×2.
- **G57** Meta blog, "Best on Quest 3: Devs Making the Most of Our Most Powerful Headset Yet". https://www.meta.com/blog/best-on-quest-3-red-matter-2-walking-dead-saints-sinners-espire-2/ [DEV]. Red Matter 2 (Norman Schaar): textures to ~16× more pixels, dynamic shadows, better filtering. Espire 2 (Digital Lode): volumetric light shafts plus "hundreds of these atmospheric particles", PBR, textures 4–16×. TWD:S&S (Guy Costantini): dynamic shadows and more walkers on screen.
- **G73** Meta blog, Hayden Dingman, "Rebuilding 'Resident Evil 4'…" (15 Nov 2021). https://developers.meta.com/horizon/blog/rebuilding-resident-evil-4-what-it-took-to-bring-capcoms-classic-to-oculus-quest-2/ [DEV]. Higher-resolution redrawn textures and geometry cleaned up for close viewing. The colour palette was broadened because "muted colors looked very flat in 3D", and red undertones were pushed for depth. No rendering-pipeline numbers.
- **G78** Meta blog, FusionPlay, "Overcoming Graphics and Design Challenges in Across the Valley" (28 Feb 2024). https://developers.meta.com/horizon/blog/across-the-valley-graphics-design-challenges/ [DEV]. The outline shader renders every object twice, and turning it off could "double the performance", so outlines were painted into textures. LOD freezing at fixed action points avoids pop-ins and "save[s] 30% performance". Grass reduced by 95% and hand-placed. 90 fps target.
- **G64** Meta, Asgard's Wrath 2 success story. https://developers.meta.com/horizon/discover/success-stories/asgards-wrath-2 [DEV]. Only about process: about a year spent iterating "visual fidelity and object counts", and key staff moved to optimisation late in development. No techniques.

#### Unity official docs and staff posts

- **G9** Unity OpenXR 1.15, "SpaceWarp prerequisites". https://docs.unity3d.com/Packages/com.unity.xr.openxr@1.15/manual/features/spacewarp/spacewarp-prerequisites.html [FACT-DOC]. Unity 6.1+, OpenXR 1.11.0+, URP 17.0.3+ on the RenderGraph path (not compatibility mode), Vulkan, a device package that supports `XR_FB_space_warp`. Right-handed-NDC motion vectors (Android XR) need 6000.1.13f1+ and OpenXR 1.15.1+.
- **G10** Unity 6.2 Manual, "SpaceWarp". https://docs.unity3d.com/6000.2/Documentation/Manual/xr-graphics-spacewarp.html [FACT-DOC]. Custom shaders need an `XRMotionVectors` pass. In Shader Graph, only the URP Lit and Unlit targets are compatible. "Spacewarp can cause artifacts when applied to transparent objects". **Particle systems are not warped.** Objects without it render at half rate. It "doesn't work at all" at ~18 fps or less.
- **G12** Unity Discussions, oliverschnabel and AljoshaD (Unity), "Performant and Energy-Efficient Rendering with Render Graph and On-Tile Post Processing for Untethered XR in Unity 6.3" (7 Jan 2026). https://discussions.unity.com/t/performant-and-energy-efficient-rendering-with-render-graph-and-on-tile-post-processing-for-untethered-xr-in-unity-6-3/1703007 [DEV/FACT-DOC]. Unity 6.3 feature built with Meta. Supported: colour grading, vignette, HDR with tonemapping, dithering, film grain. Not bloom: "Bloom needs to sample neighboring pixels so it can't work." Works with foveated rendering. No ms figures in the text.
- **G26** Unity 6.0 Manual, "Optimize for untethered XR devices in URP". https://docs.unity.com/en-us/engine/6000.0/manual/xr/graphics/untethered-device-optimization [FACT-DOC]. Vulkan ("more stable and provides better performance compared to OpenGL ES"), multiview, foveated rendering, Forward path (deferred G-buffer is "slow on tile-based GPUs"). Avoid post-processing. "2X MSAA value provides a good balance". Disable depth priming, Opaque Texture, Depth Texture, SSAO and HDR. No geometry shaders.
- **G27** Unity OpenXR Meta 2.5, "Graphics settings". https://docs.unity3d.com/Packages/com.unity.xr.meta-openxr@2.5/manual/get-started/graphics-settings.html [FACT-DOC]. Vulkan first. URP Asset: Terrain Holes off, HDR off. Renderer: Post-processing off, Intermediate Texture = Auto.
- **G28** Unity 6.0 Manual, "Enable foveated rendering". https://docs.unity.com/en-us/engine/6000.0/manual/xr/graphics/foveated-rendering/enable [FACT-DOC]. Enable it in the XR provider settings, then set `XRDisplaySubsystem.foveatedRenderingLevel` (0–1) after about 3 frames. On Quest the value maps to discrete levels. With dynamic foveation, the value is a maximum.
- **G29** Unity 6.0 Manual, "Foveated rendering support reference". https://docs.unity.com/en-us/engine/6000.0/manual/xr/graphics/foveated-rendering/support [FACT-DOC]. Not supported on the Built-in RP. FFR is compatible with `XRSettings.renderViewportScale` dynamic resolution. Dynamic foveation needs OpenXR plugin ≥1.19 and Vulkan (ZIPTIDE is on 1.15).
- **G30** Unity 6 Manual (URP), "GPU Resident Drawer". https://docs.unity3d.com/6/Documentation/Manual/urp/gpu-resident-drawer.html [FACT-DOC]. Requires **Forward+**, compute support "except OpenGL ES", the SRP Batcher, and BatchRendererGroup variants set to "Keep All" (longer builds). Works best when many objects share a mesh. Brings its own GPU occlusion culling. Disabling static batching may help.
- **G31** Unity 6.7 Manual, "Choose a method for optimizing draw calls". https://docs.unity.com/en-us/engine/6000.7/manual/analysis/graphics-performance-profiling/reduce-draw-calls/optimizing-draw-calls-choose-method [FACT-DOC]. URP recommendations: SRP Batcher Enable; GRD Enable; material GPU-Instancing checkbox Disable ("to avoid extra shader variants"); Static batching Disable ("isn't compatible with the BRG API or GPU Resident Drawer").
- **G32** Unity 6.7 Manual, "Make a URP shader compatible with the SRP Batcher". https://docs.unity.com/en-us/engine/6000.7/manual/materials-and-shaders/shaders/writing-custom-shaders-urp/in-universalrp-srp-batcher [FACT-DOC]. All material properties go in `CBUFFER_START(UnityPerMaterial)`. The SRP Batcher cuts per-draw CPU setup, not draw count. (The fetched summary's MaterialPropertyBlock note was general knowledge, not page text; treat it as [INFERENCE].)
- **G33** Unity 6.2 Manual, "Lighting Mode". https://docs.unity3d.com/6000.2/Documentation/Manual/lighting-mode.html [FACT-DOC]. Subtractive "renders simple lighting and low-fidelity shadows, but has a low performance impact" and is recommended for low-end hardware. Shadowmask "has fewer real-time shadows and less performance impact" than Distance Shadowmask, which "has the most performance impact". No cost figure is given for Baked Indirect.
- **G34** Unity 2020.1 Manual, "Directional lightmaps". https://docs.unity3d.com/2020.1/Documentation/Manual/LightmappingDirectional.html [FACT-DOC]. Directional mode means "two textures, and shaders sample both". Non-Directional uses a single texture, is "faster to decode", and needs less memory, but "These optimizations reduce visual quality." (Older manual version; the concept is unchanged.)
- **G35** Unity 6.7 Manual, "Adaptive Probe Volumes concept". https://docs.unity.com/en-us/engine/6000.7/manual/lighting-overview/lighting/probevolumes/concept [FACT-DOC]. APV samples "per-pixel rather than per GameObject" from the 8 nearest probes. Bricks are 4×4×4. Default spacing is 1, 3, 9 or 27 m. Supports streaming and scenario blending. Probes can't be placed manually. No mobile or XR guidance.
- **G36** Unity Roadmap, "Adaptive Probe Volumes (APV) per-vertex quality". https://activation.unity3d.com/roadmap/1972-adaptive-probe-volumes-apv-per-vertex-quality [FACT-DOC]. Released (dated 2 Apr 2025) so that creators can "efficiently run light probe lit environments on mobile devices". Still: "Performance on lower-end platforms may still require further optimizations." The Unity version that ships it isn't stated on the page; confirm in 6000.2 [INFERENCE: likely 6000.1+, so verify].
- **G37** Unity 6.2 Manual (URP), "Reflection probes introduction". https://docs.unity3d.com/6000.2/Documentation/Manual/urp/lighting/reflection-probes-introduction.html [FACT-DOC]. Blend Distance semantics. An object is affected by at most 2 probes. Under indirect draw calls, probes are unsupported in Forward/Deferred and supported in Forward+. Box projection isn't covered on this page.
- **G38** Unity 6.0 Manual, "Decal Renderer Feature reference". https://docs.unity.com/en-us/engine/6000.0/manual/visual-effects/decals/renderer-feature-decal/reference [FACT-DOC]. "Screen space decals are recommended for mobile platforms that use tile-based rendering". DBuffer "requires the DepthNormal prepass, which makes the technique less efficient on GPUs that implement tile-based rendering" and doesn't support GLES. Screen Space reconstructs normals from the depth texture: Low takes 1 depth sample, Medium 3, High 5.
- **G39** Unity 6.2 Manual, "Choose a shader in URP". https://docs.unity3d.com/6000.2/Documentation/Manual/urp/shaders-in-universalrp-choose.html [FACT-DOC]. Unlit is "optimal for lower-end hardware". Simple Lit: "when performance is more important than photorealism". Lit is "the most computationally heavy shading model in URP". Baked Lit strips real-time variants and is "faster to calculate".
- **G40** Unity 6.2 Manual, "Occlusion culling". https://docs.unity3d.com/6000.2/Documentation/Manual/OcclusionCulling.html [FACT-DOC]. Most beneficial "when a Project is GPU-bound due to overdraw" and in compartmentalised scenes. Runtime CPU cost "can offset the CPU time that it saves". Dynamic objects can be occluded but cannot occlude.
- **G41** Unity 6.2 Manual (URP), "Shader stripping". https://docs.unity3d.com/6000.2/Documentation/Manual/urp/shader-stripping.html [FACT-DOC]. Turning off features in the URP Asset strips their variants (e.g. Cast Shadows), which "speeds up builds, and reduces memory usage and file sizes".
- **G46** Unity Issue Tracker UUM-149765, "Vulkan MSAA costs more GPU time than GLES3 on Meta Quest devices". https://issuetracker.unity.com/issues/24044/vulkan-msaa-costs-more-gpu-time-than-gles3-on-meta-quest-devices [FACT-DOC][STUDY]. With 4× MSAA, eye-buffer GPU time rises by ~5.0 ms on Vulkan vs 3.3 ms on GLES3, and StoreColor is ~3× slower. Status "Third Party Issue … a driver bug when resolving MSAA textures"; Meta notified. Repro versions include 6000.0.81f1 and 6000.3.21f1. No fixed version listed.
- **G47** Unity Discussions, "Vulkan performing much worse than OpenGL ES due to excessive buffer copies on Quest 2/3". https://discussions.unity.com/t/vulkan-performing-much-worse-than-opengl-es-due-to-excessive-buffer-copies-on-quest-2-3/1561926 [DEV/STUDY, user measurements]. The OP measured ~6+ ms extra with MSAA (~2 ms without) from repeated per-bin stores. Unity staff (ThomasZeng): "Based on our internal testing, the vulkan performance is on par with GLES"; keep color/depth stores to a minimum via Render Graph. A user reports it still occurs in 6.3 (Dec 2025). No resolution found.
- **G48** Unity Discussions, "Terrible build performance on Quest 3 with URP and Meta SDK…". https://discussions.unity.com/t/terrible-build-performance-on-quest-3-with-urp-and-meta-sdk-conflicting-information-in-meta-documentation/1598096 [DEV, community; roles unverified]. AljoshaD: "Ideally, you render directly to the backbuffer and not use intermediate textures that require a final blit" (Forward+, HDR off, no opaque/depth copy, no post, render scale 1.0); "the Forward renderer is indeed not supported with Entities so you need F+". Another user reports ~20% gain moving from the Oculus loader to OpenXR. Sample scenes ship SSAO, which "tank[s] performance on Quest".
- **G49** Unity Discussions, "Unity 6 GPU Resident Drawer/GPU occlusion culling compatibility with Android". https://discussions.unity.com/t/unity-6-gpu-resident-drawer-gpu-occlusion-cullling-compatibility-with-android/1539448 [DEV, community]. No staff answer. It confirms only the doc wording that GRD excludes GLES. Nothing Quest-specific.

#### GPU vendor and platform references

- **G42** Android Developers, "Lighting for mobile games with Unity". https://developer.android.com/games/optimize/lighting-for-mobile-games-with-unity [FACT-DOC]. "For mobile titles, it's best to use Baked lights over Mixed." Mixed is "Expensive" and Real time "Very expensive". Light probes for moving objects. Blob-shadow quads or painted shading. Lightmap resolution 5–10 to start; in the Armies demo, 15→12 cut lightmaps from 7 to 4. Shadow-map cost is proportional to vertices drawn with shadows.
- **G43** Android Developers Blog, "Optimizing performance for Android XR" (Oct 2025). https://android-developers.googleblog.com/2025/10/optimizing-performance-for-android-xr.html [FACT-DOC]. 72 fps minimum, 90 fps optional with an 11 ms budget. Disable HDR and post. Disable depth/opaque textures unless needed, since they "add GPU copy operations". Vulkan subsampling with foveation adds about 0.5 ms of performance. Illustrative example: GPU frame 13→9 ms with foveation. Illustrative GRD example: 200 trees on one mesh → ~5–10 draw calls. (Android XR, not Quest, but the same URP/OpenXR stack.)
- **G44** Arm, "Understanding Render Passes" v1.0 (doc 102479, 2021). https://documentation-service.arm.com/static/6560a5942c8b3557fee70a16 [FACT-DOC][STUDY]. Clear or invalidate at pass start. Clears after the first draw are "not free". Mark transient attachments DONT_CARE. In a 1440p60 example, naive 4× MSAA costs ~7.9 GB/s (~790 mW) vs ~884 MB/s (~88 mW) with an inline tile resolve. (Mali, but the tile-memory principle applies to Adreno; see G13.)
- **G45** Mesa/freedreno docs, "Low Resolution Z Buffer (Adreno)". https://docs.mesa3d.org/drivers/freedreno/hw/lrz.html [FACT-DOC, reverse-engineered driver docs]. LRZ (Adreno's early coarse depth test) cannot be used when late-z is required. Draws that write depth but use `discard` "cannot contribute to LRZ during the BINNING pass". Changing depth-compare direction mid-pass disables LRZ (pre-a650).

#### Technique references

- **G50** Joost van Dongen, "Interior Mapping: real rooms without geometry" (blog, 23 Sep 2018), summarising his CGI 2008 paper. https://joostdevblog.blogspot.com/2018/09/interior-mapping-real-rooms-without.html [DEV/STUDY]. Per pixel, a ray goes from the camera into the building and is intersected with three axis-aligned planes (ceiling/floor, two walls); the nearest hit selects the texture. "Calculating the intersection between an infinite plane and a ray is only a few steps and eats little performance." Limitation: furniture is flat. UE4 ships it as InteriorCubeMap. SimCity (2013) used an atlas variant.
- **G51** Unity Discussions, Amplify Creations, "Amplify Impostors – Next Generation Billboards" (2018 beta thread). https://discussions.unity.com/t/amplify-impostors-next-generation-billboards/707589 [DEV, vendor]. Octahedral (blends 3 views, ghosting up close), hemi-octahedral (upper hemisphere only) and spherical (cheapest, noticeable popping). Supports shadows and depth intersection. The vendor says it "works well on mobile, or even the Nintendo Switch". No benchmarks. SRP status unclear in the 2018 thread; check the current Asset Store page (https://assetstore.unity.com/packages/tools/utilities/amplify-impostors-119877, URL confirmed in search).
- **G52** SideFX, "Labs Vertex Animation Textures 3.0". https://www.sidefx.com/docs/houdini/nodes/out/labs--vertex_animation_textures-3.0.html [FACT-DOC]. Modes: Soft-body, Rigid-body, Dynamic remeshing (fluid), Particle sprites. Position, rotation and colour textures. Unity path is a `URP_VAT3` folder. Being replaced by a new VAT node in H23.
- **G53** Roblox Creator Docs, "Develop polished assets" (trim sheets). https://create.roblox.com/docs/tutorials/curriculums/environmental-art/develop-polished-assets [FACT-DOC, other engine]. A trim sheet tiles on one axis and packs many surface treatments into one texture, adding visual complexity without extra textures. Applied across a modular kit for cohesion.
- **G54** tech-artists.org, "Opinions on godrays in VR". https://www.tech-artists.org/t/opinions-on-godrays-in-vr/13910 [DEV, practitioner forum]. On Quest, "everything I have found so far is way too expensive/useless". The proposed approach is cone mesh plus trigonometry from sun and camera. Limit transparency, use opacity masks, and note that accurate godrays can distract.
- **G55** Alex Vlachos (Valve), "Advanced VR Rendering", GDC 2015. https://media.steampowered.com/apps/valve/2015/Alex_Vlachos_Advanced_VR_Rendering_GDC2015.pdf [DEV, PC VR]. 4× MSAA minimum (8× if possible) with forward rendering. Geometric specular AA from normal derivatives. Roughness stored in normal-map mips. The hidden-area stencil mesh cuts fill by ~17%. Adaptive quality: "If you've got GPU cycles to burn, BURN THEM." 8× anisotropic by default.

#### Game case-study sources

- **G58** UploadVR, "Red Matter 2 Quest 3 enhancements". https://uploadvr.com/red-matter-2-quest-3-enhancements [PRESS]. Higher render resolution, 4K "console quality" textures, dynamic shadows with better filtering, anisotropic filtering, improved LODs. Adaptive 72↔90 fps in combat. Quest 2 got dynamic resolution. The PSVR2 version keeps 120 fps and a bloom pass.
- **G59** UploadVR, "Red Matter Quest port". https://uploadvr.com/red-matter-quest-port/ [DEV via PRESS]. Norman Schaar: "Parallax corrected reflections, the raytraced laser reflection, multiple point light reflections". "Any depth cue that you can add will help, even if the player only realizes on a subconscious level." Shaders compiled on first launch. Polycounts reduced by hand. A modified Merge Tool merges draw calls and builds atlases. A/B debug menus with a fixed camera. "Optimize from the start".
- **G60** GamesBeat, "Red Matter's developers pull off a near-perfect Oculus Quest port". https://gamesbeat.com/red-matters-developers-pull-off-a-near-perfect-oculus-quest-port/ [DEV via PRESS]. Same Schaar Q&A, plus: "There is one thing that is better than optimizing: not having to!"
- **G61** Android Central, "Here's what eye-tracked foveated rendering on the Quest Pro looks like". https://www.androidcentral.com/gaming/virtual-reality/heres-what-eye-tracked-foveated-rendering-on-the-quest-pro-looks-like [PRESS]. Vertical Robot claims ETFR gave Red Matter 2 30% more resolution on Quest Pro (developer claim, not verified by the article).
- **G62** Road to VR, "New Footage Shows 'Red Matter 2' Pushing the Limits of Quest 2 Graphics". https://roadtovr.com/red-matter-2-quest-2-graphics-technical-showcase/ [PRESS]. The writer (not the developers) describes "ray-traced reflections, volumetric lights, reflective transparency". No developer technique quotes.
- **G63** Game Developer, Ben Hopkins (Owlchemy Labs), "Building big games on little headsets" (11 Apr 2023). https://gamedeveloper.com/blogs/building-big-games-on-little-headsets [DEV]. "MSAA x4" in all Quest titles. An MSAA cost visualiser and an on-device A/B framework. ~100 objects per atlas texture. Blend shapes morph between 3 meshes in the vertex shader to share draws. Procedural normals on particle quads. Skybox replaced by a tessellated quad at the far plane with noise moved to the vertex shader.
- **G65** MIXED, "Watch Meta's GDC talk about how Asgard's Wrath 2 was created". https://mixed-news.com/en/asgards-wrath-2-development-gdc-session-2024/ [PRESS summarising a GDC talk]. The game was "optimized from the ground up on all levels of design". Environments were "divided into separate zones to make it run well on the headset".
- **G66** Road to VR, "Meta's Biggest Quest Game Finally Gets Graphics Update Worthy of Quest 3". https://roadtovr.com/asgards-wrath-2-quest-3-graphics-update-visuals-comparison/ [PRESS]. Several GB of enhanced textures and improved specularity ("less like cardboard"). The enhanced features can't run in 90 Hz mode, so players choose Performance or Graphics mode.
- **G67** Road to VR, "'Batman: Arkham Shadow' Behind-the-scenes – Insights & Artwork from Camouflaj" (p.2). https://roadtovr.com/batman-arkham-shadow-behind-the-scenes-insights-artwork-from-camouflaj/2/ [DEV via PRESS]. Matt Kohr: "Larger outdoor areas needed to take a more spartan approach to set dressing"; "Small indoor areas allowed us to layer dense set dressing"; lighting "emphasize[s] the important paths and highlight[s] our combat arenas".
- **G68** UploadVR, "Batman Arkham Shadow is Quest 3 exclusive". https://www.uploadvr.com/batman-arkham-shadow-quest-3/ [DEV via PRESS]. Real-time shadows from Batman, enemies and the environment, spending a "decent amount of the CPU and the GPU" on them. Payton: "We have to deliver on shadows."
- **G69** foro3d.com, "Arkham Shadow Graphics Pipeline: Optimizing for VR on Quest Three" (20 May 2026). https://foro3d.com/en/2026/mayo/pipeline-grafico-de-arkham-shadow-optimizacion-para-vr-en-quest-3.html [PRESS, **UNVERIFIED / low reliability**]. Claims "all shadows and reflections were baked", which contradicts G68's first-party real-time shadow statement. Cites no primary source except a vague "GDC 2025 talk". **Do not rely on it.** It is listed only so it isn't mistaken for evidence.
- **G70** UploadVR, "Assassin's Creed Nexus VR preview interview". https://www.uploadvr.com/assassins-creed-nexus-vr-preview-interview/ [DEV via PRESS]. David Votypka: Quest 3 gets "further draw distances and higher detail" and "textures look crisper"; 90 Hz on Quest 3.
- **G71** GamesBeat, "How Skydance devs straddled the massive performance gap between Meta Quest and PSVR 2 (Shawn Kittelsen interview)". https://gamesbeat.com/how-skydance-devs-straddled-the-massive-performance-gap-between-meta-quest-and-psvr-2-shawn-kittelsen-interview/ [DEV via PRESS]. Base built for Quest, with PS5 layering effects on top. Fire effects authored twice (mobile vs console/PC). Avoided ASW on Quest to keep the feel consistent. "It's a massive performance gap."
- **G72** Unreal Engine, "The Walking Dead: Saints & Sinners 2 continues to raise the VR bar". https://www.unrealengine.com/en-US/developer-interviews/the-walking-dead-saints-sinners-2-continues-to-raise-the-vr-bar [DEV]. On-screen characters on Quest went from 8 to 10 (PC/console 20+). A significance system gives full processing only to important walkers. Off-screen spawning avoids pop.
- **G74** UploadVR, "Porting to Oculus Quest: how devs optimize" (Polyarc *Moss*, Schell *I Expect You To Die*). https://uploadvr.com/porting-oculus-quest-vr-optimize/ [DEV via PRESS]. PC levels had 400–500 draw calls, cut to 130 on Quest via atlasing. Medium FFR gained ~"10 frames per second". Particle overdraw cut. Moss rebuilt its art ("a second level of all of our artwork", ~6–9 man-months) with simpler shaders.
- **G75** Unreal Engine, "Vader Immortal…". https://www.unrealengine.com/en-US/spotlights/vader-immortal-virtual-reality-experience-face-to-face-with-vader-himself [DEV]. Auto-generated LODs customised for Quest, overdraw view modes, and set dressing done in-headset from the player's position.
- **G76** Mighty Coconut, "Walkabout Mini Golf Quest 3 Update" (7 Dec 2023). https://www.mightycoconut.com/blog/quest3 [DEV]. Render scale 1.5 on Quest 3 (1.33 on Quest 2) at 90 fps (80 on Quest 2), "the same resolution scale as PCVR and PSVR2".
- **G77** Medium, Ready At Dawn, "Ready At Dawn at GDC 2018". https://medium.com/ready-at-dawn/ready-at-dawn-at-gdc-2018-d3b29e44d2de [DEV]. Lone Echo art talk about "pushing the expectations of visual fidelity under daunting performance targets". No rendering specifics are retrievable without the slide deck (unverified).
- **G56** AUTOMATON, "Steam Frame developer interview…". https://automaton-media.com/en/interviews/steam-frame-developer-interview-standalone-vr-gaming-making-half-life-alyx-work-apk-support-and-future-steamos-ambitions/ [DEV via PRESS]. Valve on Half-Life: Alyx on standalone: "early foveated rendering and eye tracking experiments (along with 16 GB of RAM) gave us an indication that it could work"; assets unchanged. (Steam Frame hardware, not Quest.)
- **G79** UploadVR, "Quest 3 higher default rendering resolution". https://uploadvr.com/quest-3-higher-default-rendering-resolution [PRESS]. 1440×1584 → 1680×1760 per eye (~30% more). Meta's pancake-lens clarity claims: +25% centre and +50% edges.

**Count:** 79 numbered source slots (G1–G79, with some numbers unused). About 70 are usable evidence. G62, G69 and G77 are weak or unusable and are flagged.

**Not found or unverifiable in this pass:** a first-party GDC Vault talk on Red Matter 2's rendering; primary Camouflaj or Sanzaru rendering talks; any Lone Echo rendering specifics; Half-Life: Alyx rendering internals beyond Valve's 2015–2016 GDC talks; a Unity statement that GRD is validated on Quest; Meta guidance on APV.

## E — Environmental storytelling, sound, the world reacts (research sections 4, 5 and 6)

#### Research 4: Environmental storytelling

**E1. "What Happened Here? Environmental Storytelling" (Harvey Smith, Arkane; Matthias Worch, LucasArts), GDC 2010, Level Design Workshop.** https://www.gdcvault.com/play/1012647 . Fetched (session page). Description: "This lecture examines the game environment as a narrative device." Covers how players piece together implied events; tools = props, scripted events, texturing, lighting, scene composition; proposes using dynamic game systems so the environment reacts. [DEV]

**E2. Nieman Storyboard, "Harvey Smith on environmental storytelling and embedding narrative" (2011-01-14).** https://niemanstoryboard.org/2011/01/14/harvey-smith-on-environmental-storytelling-and-embedding-narrative/ . Fetched. Smith: player infers past events from clues ("What happened here?"); "In games, we explore"; environmental storytelling "fundamentally integrates player perception and active problem solving, which builds investment"; meaning forms between elements (McCloud): "What's important is what happens between the panels"; push vs pull narrative (miner's body and gear in a cave as pull); "It has to be possible to miss some things to make finding them meaningful"; "Every anonymous environmental storytelling moment wastes the opportunity to say something about the game." [DEV, reported by PRESS]

**E3. Henry Jenkins, "Game Design as Narrative Architecture" (2004, in First Person, MIT Press; author's MIT page).** https://web.mit.edu/~21fms/People/henry3/games&narrative.html . Fetched. Four spatial narrative modes: evoked (spaces call up known genres), enacted (micronarratives), embedded (story hidden in objects/traces, player reassembles like a detective), emergent (systems). Quotes: "spaces ripe with narrative possibility"; "The game world becomes a kind of information space, a memory palace"; designers "may embed narrative information within their mise-en-scene"; "essential narrative information must be redundantly presented across a range of spaces and artifacts." [STUDY (academic essay)]

**E4. Don Carson, "Environmental Storytelling: Creating Immersive 3D Worlds Using Lessons Learned from the Theme Park Industry," Gamasutra (2000).** https://www.gamedeveloper.com/design/environmental-storytelling-creating-immersive-3d-worlds-using-lessons-learned-from-the-theme-park-industry . Fetched. Story as rulebook ("you do not break them!"); answer "Where am I?" fast: "if your audience can not answer this question in the first 15 seconds, you are already lost"; cause-and-effect vignettes ("a crashed vehicle, a piano dropped from a great height"); "Following Saknussemm" (trail left by a predecessor or a creature); "designing the familiar" in alien settings; "Texture maps are not wallpaper, but our tool to trick the eye"; restraint: "Don't be afraid to loose [sic] large areas of your map in shadow"; contrast and asymmetry (nudge one pillar); put the best decoration at destinations to pull players forward. [DEV (Disney Imagineering background)]

**E5. Game Developer, "Skyrim's Modular Approach to Level Design" (Joel Burgess & Nate Purkeypile, GDC 2013 write-up).** https://gamedeveloper.com/design/skyrim-s-modular-approach-to-level-design . Fetched. Kits set architecture; "allow other elements to establish the specific identity of any given space"; players "were quicker to react negatively to repeated detail elements, as opposed to broad architectural repetition"; copied "fully lit and cluttered rooms" in Oblivion felt cookie-cutter; repetition causes "art fatigue" that "erodes the authenticity of the world"; use few "Hero Pieces"; Fallout 3 introduced "highly architectural, destroyed environments" built from modules. Does NOT discuss skeleton tableaux. [DEV]

**E6. Joel Burgess, GDC 2013 slides "Modular Level Design for Skyrim."** https://www.slideshare.net/JoelBurgess/gdc2013-kit-buildingfinal . Search-confirmed only (not read). Primary slides behind E5. [DEV]

**E7. Game Developer, "Gamefest: Designing Rapture To Make Sense In BioShock" (Hogarth de la Plante & Jean-Paul LeBreton, 2K Marin; July 2008).** https://www.gamedeveloper.com/design/gamefest-designing-rapture-to-make-sense-in-i-bioshock-i- . Fetched. Rapture treated as a real city: "we didn't want a lava room or a ramp world"; arbitrary pieces confused navigation; "Making the fantastic believable is important"; each space starts from a fictional function (e.g. high-rent apartment tower); loop = function, form, gameplay function, mise-en-scene; wayfinding borrowed from real architecture (mall concourse); signature architecture to "express the spirit of the place"; created a "level architect" role (artist + designer paired day one). [DEV]

**E8. Game Developer, "How Gone Home's design constraints lead to a powerful story" (Steve Gaynor).** https://www.gamedeveloper.com/design/how-i-gone-home-i-s-design-constraints-lead-to-a-powerful-story . Fetched. Stripped to "exploring the space" and "finding stuff that tells a story"; lived-in house "dense with artifacts people leave behind in their daily lives"; recognisable "touchstones" let the mind fill gaps; "having immovable constraints is really important"; got there "by removing as much as possible." [DEV]

**E9. PC Gamer, "The making of What Remains of Edith Finch" (Ian Dallas).** https://www.pcgamer.com/the-making-of-what-remains-of-edith-finch . Fetched. House aimed to be sublime, intimate, murky; balance "most represented in the clutter on the walls"; a home goes from sterile to lived-in to chaotic: "It begins to look almost like the bark of a tree." [DEV]

**E10. Game Developer, "Weaving 13 prototypes into 1 game for What Remains of Edith Finch" (Ian Dallas, GDC 2018).** https://www.gamedeveloper.com/design/video-weaving-13-prototypes-into-1-game-for-i-what-remains-of-edith-finch-i- . Fetched. 13 stories each with own style/mechanic; heavy prototyping and discarding; mechanics new yet understandable without tutorials. [DEV]

**E11. Road to VR, "Valve Explains the Deceptively Simple Design Process That Made Half-Life: Alyx Excellent" (Robin Walker).** https://roadtovr.com/valve-half-life-alyx-game-design-interview-robin-walker/ . Fetched. Built "one room at a time," each playtested, revised or cut; VR players behave consistently: "everyone looks at the vent, everyone pokes their head under the desk," unlike HL2 where few explored side detail, which justified investing in those spots; development as a "budget" to spend where most players get value; "then players explored more, so we put more art in it"; ammo placement: "always feel like you have ammo, but never as much as you'd like." [DEV]

**E12. Engadget, "How Valve brought Half-Life to VR" (2020-03-31; Dario Casali, Kerry Davis).** https://www.engadget.com/2020/03/31/half-life-alyx-valve-interview-vr/ . Fetched. Avoided buttons ("the least VR thing you can do"); movement is "one of the highest friction areas"; gravity gloves reduce need to walk to objects; doors open both ways (usability over realism); Portal-style teleport would cause queasiness. [DEV]

**E13. Road to VR, "VR Design Unpacked: The Incredible Details of Half-Life: Alyx" (Ben Lang).** https://roadtovr.com/?p=223727 . Fetched (page showed date "March 23, 2026"; original likely 2020; date unverified). Near every object has unique shake sound; gravity-glove stages each have their own sound; wearables work (hats block barnacles, gas mask blocks spores, never stated); key items lit with subtle lights rather than yellow highlights; empty magazines emit no light. [PRESS]

**E14. PC Gamer, Fallout 3 lead artist Istvan Pely on its sparse post-apocalypse.** https://www.pcgamer.com/games/fallout/fallout-3s-lead-artist-says-its-sparse-vision-of-post-apocalypse-is-messy-and-theres-lots-of-inconsistency-but-i-like-that-because-it-mimics-the-real-world . Fetched. Sparseness "helps reinforce that feeling that humanity is just scraping by"; admits "lots of inconsistency" but likes its real-world "randomness." No skeleton discussion. [DEV]

**E15. PCGamesN, "Fallout 4's finest stories aren't spoken but scattered all over the floor, like Gone Home."** https://www.pcgamesn.com/fallout-4/fallout-4s-finest-stories-arent-spoken-but-scattered-all-over-the-floor-like-gone-home . Fetched. Author's analysis: NPC lives pieced together from belongings and terminals; skeleton-with-gun as player inference. No developer quotes; "tableaux" term absent. [PRESS]

**E16. GamesRadar+, "Dishonored got it right, The Order got it wrong" (Ashley Reed, 2015-04-10).** https://gamesradar.com/dishonored-got-it-right-order-got-it-wrong-best-and-worst-environmental-storytelling . Fetched. Good: purposeful details; layered lore; Dishonored's overheard NPC chatter unrelated to the player makes Dunwall feel lived in. Bad: set dressing that reads as painted backdrop; collectibles irrelevant to world; reused graffiti assets losing impact; confusing visual change; repetitive NPC lines. [PRESS]

**E17. GamesRadar+, "Improve games by throwing those infuriating audio logs in the bin" (Steve Hogarty, 2017-03-14).** https://www.gamesradar.com/improve-games-remove-infuriating-audio-logs . Fetched. Audio logs tell instead of show; exist because they are cheap; implausible (why record and drop them?); rewards for collecting them signal "something has gone terribly wrong"; prefers object-based storytelling (Jensen's apartment, Deus Ex). [PRESS]

**E18. Electron Dance, "The Beautiful Dead" (Joel Goodwin, 2013-11-12).** https://www.electrondance.com/the-beautiful-dead/ . Fetched. Critique of corpse-and-log worlds: "the only people you encounter are dead or to be put down"; quotes Randy Smith's self-critique of "a space station conveniently populated only by audio logs and corpses"; "We can't keep doing that forever." [PRESS]

**E19. Wikipedia, "The Image of the City" (Kevin Lynch, MIT Press, 1960).** https://en.wikipedia.org/wiki/The_Image_of_the_City . Fetched. Five elements: paths, edges (real or perceived boundaries, shorelines, walls), districts (areas with shared traits), nodes (enterable focal points; "the most successful node seemed both to be unique in some way"), landmarks (reference points not entered, with a memorable aspect). [PRESS (secondary summary of primary book)]

**E20. Game Developer, "The image of a game space" (Dario D'Ambra, 2015-11-02).** https://gamedeveloper.com/design/the-image-of-a-game-space . Fetched. Applies Lynch's identity / structure / meaning to games; quotes Lynch: an ordered environment "may serve as a broad frame of reference, an organizer of activity or belief or knowledge." [PRESS]

**E21. American Cinematographer, "Discussing the Set Design of Blade Runner" (1982 interviews, online 2020-10-08).** https://theasc.com/articles/blade-runner-set-design . Fetched. Ridley Scott: "you'll just have to 'retrofit' things on the face of the building"; "You wear your guts on the outside"; exposed systems make "a picture of a textured city." Syd Mead: "a panel refitted here, a larger unit clapped on because the old one didn't work"; street level as "leftover space as you built higher and higher"; "this overlaying process of putting pipes and ductwork and signs on the buildings"; unreadable foreign signage adds density without distracting. [DEV (film)]

**E22. BFI Sight and Sound, "Alien encounter: on the set of Ridley Scott's sci-fi horror" (Philip Strick, orig. Winter 1978/79, repub. 2024-11-08).** https://bfi.org.uk/sight-and-sound/features/alien-encounter-set-ridley-scotts-sci-fi-horror . Fetched. Flight deck "a litter of beer-cans, oriental pinups, comics"; hold "the size of a Greek temple, with monstrous metal pillars"; Scott: "Smoke mutes the colour and creates a three-dimensional sense." Ron Cobb designed interiors. Note: the phrase "used future" does NOT appear here; I could not verify a primary source for that phrase in this session. [PRESS with DEV quotes]

**E23. Creative Bloq, "The art of Alien film series."** https://www.creativebloq.com/art/digital-art/the-art-of-alien-film-series-how-a-fearful-future-was-crafted . Fetched. Cobb's Nostromo emphasised "plausibility and function" (Fox caption); original look described as "industrial grunge." [PRESS]

**E24. Game Developer, "A key tip about keys and doors from BioShock's lead level designer" (Bill Gardner).** https://gamedeveloper.com/design/a-key-tip-about-keys-and-doors-from-i-bioshock-s-i-lead-level-designer . Fetched. "too often when designers create sequences, they present players with the solution before the problem"; lead players to the blockage first; make the switch that solves it prominent. [DEV]

**E25. PC Gamer, "How level designers make us feel smart."** https://pcgamer.com/how-level-designers-make-us-feel-smart . Fetched. Rand Miller: "we gave you the goal before we branched open the path"; red beam landmark: "everyone would head over that direction"; Matt West (Ubisoft): lights at hall ends draw attention; widening paths pull, narrowing pushes; dead ends take "the wind right out of your sails"; "The player is the best storyteller." Ben Edney (Warframe): main routes "open, clear of obstacles, and generally inviting," side spaces "tighter... utilitarian." [DEV]

#### Research 5: Cinematic sound design

**E26. A Sound Effect, Half-Life: Alyx sound (Jennifer Walden, Apr 2020; Roland Shaw, Dave Feise, Kelly Thornton, Mike Morasky).** https://asoundeffect.com/half-life-alyx-vr-sound/ . Fetched. Scale and detail matter more in VR; most props give audio feedback; layered fine details (humming lights, dripping pipes); players move slower in VR so ambience layering rewards exploration; ambience fades through doorways (stairwell effect); global "how outdoors is the player?" value: outdoors full and unfiltered, indoors quieter and muffled; fixed-rotation 4-channel ambiences (stay put when turning, move when walking); impulse responses recorded in concrete bunkers (flutter echo = urban); per-sound DSP "voice graphs" where low-pass cutoff follows distance; HRTF: older simple sounds needed extra frequency content to localise; Jeff sequence: sound had to telegraph creature distance/direction and make the noises that attract it believable; few hand-grab sounds for clarity plus velocity-layered physics impacts; mid-game climax uses a loud directional repeating sound from the goal's direction, kept playing and variably occluded so players always know where the goal is; surveyed players' output levels; strider opening used as dynamic-range benchmark; Source 2 audio hierarchy with inheritance. [DEV]

**E27. PC Gamer, "Seeing with your ears: the audio of Alien: Isolation" (Jody Macgregor, 2015; Jeff van Dyck).** https://pcgamer.com/the-audio-of-alien-isolation . Fetched. References Dead Space "fear emitters" crossfading music to tension near monsters; alien vent sounds first placed randomly felt wrong, so they were tied to the alien's tracked real position: "he actually is up there"; ambience recedes when alien near so player hears own breathing; distant sounds narrow and gain width as they approach; distance filtering of highs and lows needed or "the soundscape sounds wrong." [DEV]

**E28. Kill Screen, "How the sound designers of The Last of Us built a quiet armageddon" (Kyle Lemmon, May 2013; Phil Kovats).** https://www.killscreen.com/how-sound-designers-last-us-built-quiet-armageddon/ . Fetched. Theme "natural reclamation of an overrun modern society"; silence "a powerful narrative tool that can be used to help sell the tension"; "a naturally quiet world" so human disturbance stands out; "All sounds had to be real sounds that lived in the world"; sound "portals" route enemy noise through doorways, reverb indicating direction and distance. Listen mode not covered here. [DEV]

**E29. A Sound Effect, "The Last of Us Part II" sound (Jennifer Walden; Justin Mullens, Rob Krekel, Beau Jimenez, Maged Khalil Ragab, Mike Hourihan, Grayson Stone, Neil Uchitel).** https://www.asoundeffect.com/the-last-of-us-part-ii-sound/ . Fetched. Ambience regions authored to match layouts, reverb per region; beds intentionally sparse, most sound from emitters: "the only way to hear the ambience of an area is to move around inside of it"; hundreds of overlapping emitters per area built from beds, quads, splines then refined; "Sounds need to emit from where they would be realistically in the world"; soundstage widens/tightens at open/enclosed transitions; dialogue intelligible while "believably obstructed or occluded"; Seraphite whistle language as learnable enemy communication; clicker "jolts" tagged to animation frames drive Listen Mode; stalkers silent after retreat (deliberate information denial); weapon-Foley priority list when many items carried. [DEV]

**E30. Game Developer, "Limbo sound design: ambiguity is the key to atmosphere" (Martin Stig Andersen).** https://gamedeveloper.com/audio/-i-limbo-i-sound-design-ambiguity-is-the-key-to-atmosphere . Fetched. "everything should be open to interpretation"; "The more identity the sounds had, the more I would distort them"; avoided voices and animal sounds because strong associations could "almost destroy the atmosphere"; rarely used music to steer emotion. [DEV]

**E31. Audiokinetic blog, "Interview with Martin Stig Andersen... on Playdead's LIMBO."** https://audiokinetic.com/en/blog/interview-with-martin-stig-andersen-composer-and-sound-designer-on-playdeads-limbo . Fetched. Long near-silences; "let only selected objects make sound at any given instant"; ambiences broken into fragments and regenerated with randomised trigger rate, volume, filter, pitch; no separate music track, one "completely unified sound environment"; states/RTPCs (exhaustion attenuates footsteps); attenuation drives volume, reverb, low-pass; heel/toe sample recombination. [DEV]

**E32. Designing Sound, "Red Dead Redemption: exclusive interview with audio director Jeffrey Whitcher" (2010-08-20).** https://designingsound.org/2010/08/20/red-dead-redemption-exclusive-interview-with-audio-director-jeffrey-whitcher/ . Fetched. Note: this is Red Dead Redemption (2010), not RDR2; I did not verify an RDR2 primary audio source. Region and sub-area ambiences; wildlife respects weather and time of day; flies at outhouses "sell stench and decay"; distant crows leave players "not quite sure what to expect"; swamp mixed with "off-putting sounds"; composers hand-tuned "almost 1000 individual musical transitions"; system "constantly evolve[s] and randomize[s]"; runtime mix protects "speech intelligibility"; no "one, flat level." [DEV]

**E33. A Sound Effect, Hitman (2016) sound design (Bjørn Jacobsen).** https://asoundeffect.com/hitman-season-one-sound-design . Fetched (page is an intro to a video; partial). "Fake Crowd": counts NPCs in an area and plays a crowd sound there, deliberately avoiding "allowing the player to actually determine the source of the crowds talking or noise"; situational trigger tool with retrigger properties. [DEV]

**E34. Kill Screen, "Dead Space 3's fear system" (Jamin Warren / Creators Project).** https://www.killscreen.com/dead-space-3s-fear-system-most-horrifying-audio-youll-ever-not-see/ . Fetched. Objects carry a fear value 0 to 1 ("Zero means nothing's happening. You're safe."); raising it changes music, breathing, dissonance. [DEV (team, unnamed)]

**E35. GameSpot, Ghost of Tsushima sound team (Bradley D. Meyer, Josh Lord).** https://www.gamespot.com/articles/ghost-of-tsushima-sound-team-breaks-down-the-games/1100-6480186/ . Fetched. "We built a system where the sound travels on three splines pointing towards the player's current objective"; gusts "reactive to the current environment" (grass on one side, bamboo on the other). [DEV]

**E36. GameSpot, "Sound Byte: Meet the Composer - Austin Wintory."** https://gamespot.com/articles/sound-byte-meet-the-composer-austin-wintory/1100-6371141/ . Fetched. Cello "forms the basis of the entire score," with bass flute and harp; electronics made to feel "very organic and instrument-like"; score moves from electronic desert music toward instrumental textures as life appears; orchestra "emerges gradually as you make your way towards the mountain." [DEV]

**E37. Game Developer, Winifred Phillips, "Horizontal resequencing and dynamic transitions... From Spyder to Sackboy" (GDC 2021; 2021-09-15).** https://www.gamedeveloper.com/audio/horizontal-resequencing-and-dynamic-transitions-for-game-music-composers-from-spyder-to-sackboy-gdc-2021- . Fetched. Horizontal resequencing: "the sequence of a musical composition can be rearranged" via segments with "digital markers that indicate convenient and logical points" to switch; transitions can be overt or hidden. Vertical layering named but not defined in this article. [DEV]

**E38. Meta, "Meta XR Audio SDK" (Unity overview).** https://developers.meta.com/horizon/documentation/unity/meta-xr-audio-sdk-unity/ . Fetched. "head-related transfer function (HRTF) based object and ambisonic spatialization"; room acoustics simulation; replaces Oculus Spatializer; free plugins for Unity, Unreal, FMOD, Wwise; supports Quest 1/2/Pro/3/3S. No performance figures on page. [FACT-DOC]

**E39. Meta, "Meta XR Audio SDK Unity: Room Acoustics."** https://developers.meta.com/horizon/documentation/unity/meta-xr-audio-sdk-unity-room-acoustics . Fetched. Shoebox model gives "realistic spatial early reflections and reverb"; "Lock Position To Listener" recommended unless single room; per-wall frequency-dependent materials; Clutter Factor 0 to 1; reverb level offset; "There should only ever be one instance of the Room Acoustics component in a scene"; avoid perfect cubes; room properties can change at runtime via triggers; "For large spaces and outdoor areas, it should be complimented with a separate reverb"; Voice Limit setting (higher = more memory; set above max simultaneous sounds); set Default Speaker Mode to Stereo; Acoustic Ray Tracing exists as heavier option. [FACT-DOC]

**E40. Meta, audio best practices (bp-audio).** https://developers.meta.com/vr/resources/bp-audio/ . Fetched. "Spatial by default"; dynamic mixing to direct attention; "Designing sounds within distinct audio frequency ranges" reduces overlap and cognitive load; "Overlapping sounds can make it difficult to separate the contents, which can be tiring"; spatial audio "requires sufficient CPU and low enough latency"; "loud or jarring sounds can cause discomfort or even pain." [FACT-DOC]

**E41. Unity 6 Manual, Audio Mixer overview.** https://docs.unity.com/en-us/engine/6000.0/manual/audio/mixer/overview . Fetched. Groups hierarchy; snapshots "capture the state of every parameter setting" and can be transitioned at runtime to "define moods or themes for the mix"; ducking ("automatically lowering the volume of one category when another plays"); exposed parameters by string name; 3D attenuation and environmental reverb are applied at the AudioSource before the mixer. [FACT-DOC]

**E42. Unity Manual, Audio Reverb Zone.** https://docs.unity.com/en-us/engine/6000.7/manual/audio/reference/class-audio-reverb-zone . Fetched. Reverb based on listener position, to "gradually change from a point where there is no ambient effect to a place where there is one, for example when you are entering a cavern"; full inside Min Distance, none outside Max Distance, blended between; zones can be mixed. [FACT-DOC]

**E43. Unity Manual, Audio Low Pass Filter.** https://docs.unity.com/en-us/engine/6000.7/manual/audio/reference/filters/class-audio-low-pass-filter . Fetched. Cutoff 0 to 22000 Hz, default 5000; Q 1 to 10; Rolloff curve can drive cutoff by source-listener distance; door example: "the high frequencies of a sound being emitted from behind a door will be filtered out by the door"; subtle listener low-pass to match visual fog. [FACT-DOC]

**E44. Unity 6 Manual, Audio project settings (Audio Manager).** https://docs.unity.com/en-us/engine/6000.0/manual/unity-editor/editor-settings-reference/comp-manager-group/class-audio-manager . Fetched. Max Virtual Voices default 512; Max Real Voices default 32 (over-limit sounds become virtual, "aren't mixed"); DSP buffer Best Latency 256 / Good Latency 512 / Best Performance 1024 samples ("Some platforms use a predefined buffer size"); Spatializer Plugin and Ambisonic Decoder Plugin selectors. [FACT-DOC]

**E45. FMOD Studio API docs, "Virtual Voice System" (documentation.help mirror of official FMOD docs).** https://documentation.help/fmod-studio-api/virtualvoices.html . Fetched. Quiet/far sounds become virtual and keep timing; real/virtual chosen by audibility; "Channels with a high priority will never be stolen by those with a lower priority, ever"; use few priority levels; typical games: hundreds to 1000+ virtual, 32 to 128 real; vol0virtual threshold suggested "a small non-zero amount, such as 0.001"; Studio per-event instance limits and stealing. Note: mirror, not fmod.com (fmod.com pages returned empty to the fetcher). [FACT-DOC (mirror)]

**E46. Audiokinetic blog, "How to get a hold on your voices: Optimizing for CPU" (Mathieu Jean).** https://www.audiokinetic.com/en/how-to-get-a-hold-on-your-voices-optimizing-for-cpu-part-1 . Fetched. Playback limits at actor/bus/global levels ("useful to avoid triggering sounds in the first place"); bus limits reserve room for VO/music; "Offset priority by X at max distance" so far sounds die first; volume threshold "as high as you can tolerate"; virtual voice behaviour "should almost always be Kill if finite else virtual"; "The bulk of the sounds in the game will be culled through this mechanism" (attenuation + threshold); rely on voice counts for profiling. [FACT-DOC / DEV (vendor engineer)]

**E47. Steam Audio Unity integration User's Guide (Valve).** https://valvesoftware.github.io/steam-audio/doc/unity/guide.html . Fetched. HRTF binaural by default; raycast occlusion; frequency-dependent transmission through materials; real-time ray-traced reflections or baked for static sources; baked pathing probes solve portaling; ray tracing and reverb CPU-intensive, baking recommended; GPU offload (Radeon Rays, TrueAudio Next) Windows 64-bit only; Android not mentioned on this page (platform support unverified here). [FACT-DOC]

#### Research 6: The world reacts

**E48. Game Developer, "Designing Prey's sci-fi space station to be like a mega-dungeon" (Ricardo Bare, 2017-05-04).** https://gamedeveloper.com/design/designing-i-prey-i-s-sci-fi-space-station-to-be-like-a-mega-dungeon- . Fetched. "one big mega-dungeon, but in space, with lots of immersive, simulation-based systems"; station as an interconnected ecosystem that was "until recently, fully functional"; layered history (corporate luxury over older brutalist prison); against single-key locks: "a living, dynamic world, where there are tons of solutions possible." Power-restoration specifics not in this article (unverified here). [DEV]

**E49. Game Developer, "5 design lessons learned from The Legend of Zelda: Breath of the Wild" (Holly Green).** https://gamedeveloper.com/design/5-design-lessons-learned-from-i-the-legend-of-zelda-breath-of-the-wild-i- . Fetched. Towers first enforced linearity, were moved to pull players off-path; triangle rule (Fujibayashi, Yonezu, CEDEC 2017): over-or-around choice and view blocking for surprise; three triangle sizes (landmark / view-block / pacing). [PRESS citing DEV]

**E50. Matt Walker's translation of Nintendo CEDEC 2017 field-design talk (gist).** https://gist.github.com/idbrii/e39fe96279aa1670319bfa521d907399 . Fetched. Evenly spread towers made players feel steered; replaced with structures of varied visibility that exert "gravity" in different directions; triangles reveal gradually, rectangles hide fully; chain of interest (hill, bridge hiding tower, tower); before/after heat maps of player paths show traffic spread more evenly. [DEV (fan translation)]

**E51. GDC Vault, "Change and Constant: Breaking Conventions with The Legend of Zelda: Breath of the Wild" (GDC 2017).** https://gdcvault.com/play/1024562/Change-and-Constant-Breaking-Conventions . Search-confirmed only. [DEV]

**E52. Game Developer, "Live, die, repeat: How Outer Wilds piques curiosity in an ambivalent solar system" (Alex Beachum, Loan Verneau).** https://www.gamedeveloper.com/design/live-die-repeat-how-i-outer-wilds-i-piques-curiosity-in-an-ambivalent-solar-system . Fetched. Curiosity as sole driver (no collectibles/upgrades); "Everything is on its own clock and things are changing and happening whether you're there or not"; a meteor hitting the starting village failed because players didn't know the village yet: players must be familiar with a place before its change matters; knowledge as progression. [DEV]

**E53. GameSpot, "Far Cry 4 to have deeper faction conflicts and a more reactive open world" (Dan Hay, 2014).** https://www.gamespot.com/articles/far-cry-4-to-have-deeper-faction-conflicts-and-a-more-reactive-open-world/1100-6420616/ . Fetched. Taking an outpost can prompt characters to react and call with new work; characters should respond to open-world actions and "talk to each other." Pre-release intentions only. [DEV]

**E54. PC Gamer, "Harvey Smith talks chaos, open worlds, and the differences between Dishonored 2 and Prey."** https://pcgamer.com/harvey-smith-talks-chaos-open-worlds-and-the-differences-between-dishonored-2-and-prey . Fetched. Old chaos rule: "Just kill less than 20% of the people and you're low chaos" felt simplistic; Dishonored 2 endings "procedural" with high/low variants; characters tagged "a murderous guy, a guilty guy and a sympathetic guy"; killing sympathetic ones raises chaos more. Rats/weepers world-state details not covered here (unverified in this session). [DEV]

**E55. GamingBolt, "Death Stranding Players Can Transform the World's Terrain by Building Roads, Highways, Bridges, and More" (2019-09-19).** https://gamingbolt.com/death-stranding-players-can-transform-the-worlds-terrain-by-building-roads-highways-bridges-and-more . Fetched. From TGS demo: roads, highways, bridges, safehouses where nothing was; structures form along heavily travelled routes; likes improve them; co-op construction via dropped supplies. GamingBolt summary, no direct quotes. [PRESS]

**E56. Game Informer, "Hideo Kojima answers our questions about Death Stranding" (2019-09-16).** https://gameinformer.com/interview/2019/09/16/hideo-kojima-answers-our-questions-about-death-stranding . Fetched. "you can see the tracks and traces, so you can feel or think about the other people"; the "I'm not the only one" realisation as the most successful part; "I didn't want to give any negative in this game"; "indirect communication"; heavily liked objects "will remain." [DEV]

**E57. Chirico, Ferrise, Cordella & Gaggioli (2018), "Designing Awe in Virtual Reality: An Experimental Study," Frontiers in Psychology 8:2351.** https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2017.02351/full . Fetched. n=36, within-subject, Oculus Rift DK2, Unity scenes (Forest, Mountains, Earth-from-space, Neutral), 3 min each; awe built from vastness + an unexpected reveal on a standard path; all awe scenes beat Neutral, Mountains strongest (r = 0.546 vs Neutral; Forest 0.294; Earth 0.419); Earth view lowered physical presence; need-for-accommodation ratings did not differ. Caveats: small exploratory sample, single-item awe measure, some reporting inconsistencies. [STUDY]

**E58. Ariely (1998), "Combining Experiences Over Time...," Journal of Behavioral Decision Making 11:19-45.** https://people.duke.edu/%7Edandan/webfiles/PapersUpside/Retrospective%20Pain%20Evaluations.pdf . Fetched. Reviews Kahneman et al.: overall evaluation predicted by "a weighted average of the most extreme part of the experience (its peak) and its final (end) intensity"; Ariely finds end intensity and the trend of the latter half matter; duration neglect only partly supported. Pain-domain evidence; transfer to games is [INFERENCE]. [STUDY]

**E59. Meta, "Locomotion: Comfort and Usability."** https://developers.meta.com/horizon/design/locomotion-comfort-usability/ . Fetched. "Users experience less discomfort when they can predict camera movements"; high optic flow increases vection; vignettes, temporal/peripheral occlusion, reduced texture detail lower it; keep accelerations brief and infrequent; soft camera collisions. No flash/brightness guidance on this page. [FACT-DOC]

**E60. Meta, "Locomotion best practices."** https://developers.meta.com/horizon/design/locomotion-best-practices/ . Fetched. "Keep acceleration events brief and infrequent"; consistent frame rate "to prevent judder"; vignettes; opaque peripheral geometry, simpler textures; independent visual backgrounds that move only with head movement. [FACT-DOC]

**E61. Meta, Health and safety best practices overview (bp-overview).** https://developers.meta.com/horizon/resources/bp-overview/ . Fetched. "Certain types of flashing or patterned images are believed to be capable of triggering photosensitive seizures"; points to ISO 9241-391:2016; reduce VIMS by "minimizing sensory mismatches"; design for breaks. [FACT-DOC]

**E62. W3C, WCAG 2.2 Understanding SC 2.3.1 "Three Flashes or Below Threshold."** https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html . Fetched. General flash = opposing luminance changes of 10% or more of max where darker state below 0.80; red flash uses saturated red R/(R+G+B) >= 0.8; pass if no more than three flashes in any one second, or flashing area <= 0.006 sr within a 10-degree field (25% of field). Written for screens; VR field-of-view mapping is [INFERENCE]. [FACT-DOC]

**E63. Microsoft, Xbox Accessibility Guideline 118: Photosensitivity (archived page).** https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/118 . Fetched. Fails at roughly >3 flashes per second, ~20%+ of screen, or extended flashing; red flash rule; high-contrast striped patterns; lists Harding FPA test as a tool; "eliminating game content that can potentially cause photosensitive seizures is preferred over splash-screen warnings"; fixes: lower contrast, lower frequency, smaller area, desaturate red; test all games. [FACT-DOC]

**E64. Game Developer, "Half-Life 2's animated architecture" (Justin Reeve, 2018).** https://gamedeveloper.com/design/half-life-2-s-animated-architecture . Fetched. NPCs act as walls, doors, windows that open and close routes; "Human architecture enriches the gameplay experience." Does not cover power-up sequences. [PRESS]

**Not verified this session (do not cite as fact):** Breath of the Wild composer interview (Wakai/Kataoka) on minimal piano field music: nintendoeverything URL redirect-looped, unread. RDR2-specific audio talk; Subnautica audio interview; Metroid Prime and Dead Space power-restoration developer quotes; Half-Life 2 developer commentary text (combineoverwiki page returned empty); the "used future" phrase for Alien; Bethesda "skeleton tableaux" developer testimony (only press/analysis found, E15, E18). The "skeleton in bathtub" cliché is a commonly repeated critique but I found no primary developer source naming it; treat as [PRESS]-level folklore.

## O — Openings and production (research sections 7 and 8)

#### Openings, onboarding, playtesting

**O1** — "How fidgeting playtesters convinced Valve to drastically shorten Half-Life: Alyx's intro" — PC Gamer
https://pcgamer.com/how-fidgeting-playtesters-convinced-valve-to-drastically-shorten-half-life-alyxs-intro — **[DEV via PRESS]**
Level designer Dario Casali: the intro originally ran "an hour to two hours" before the first gun, incl. ~35 min of choreographed scenes. In playtests, VR players got restless during scenes — picked up objects, threw cups, looked in corners, tried doors; patience was lower than in flatscreen Half-Life. Valve condensed scenes to be punchier. Casali: "We couldn't have predicted that until we started playtesting." / "We need to contract this, we need to have more of what players really want, which is interactions." Writer Erik Wolpaw: staging characters in VR took longer because players walk into ("interpenetrate") characters and need clear guidance on where to stand.

**O2** — "Valve Explains the Deceptively Simple Design Process That Made 'Half-Life: Alyx' Excellent" — Road to VR (Robin Walker interview)
https://roadtovr.com/valve-half-life-alyx-game-design-interview-robin-walker/ — **[DEV via PRESS]**
Built "one room at a time": each room asks "what new thing happens here?", is playtested, iterated, then the team moves on; rooms can be remixed/cut. Walker frames development as a fixed budget to spend where it gives most value to most players. Observation: in Half-Life 2 ~75–80% of players ran through rooms without looking at anything and only 5–10% examined a given object; in VR nearly everyone examined the vent and looked under the desk — which justified investing in detail. Item placement tuned by tracking pickups across playtesters; goal "always feel like you have ammo, but never as much as you'd like." Art investment followed the loop: test greybox → add art → players explore more → add more art. The first area built (after the quarantine zone) served as the tutorial and was playtested before any art.

**O3** — "Valve Talks Half-Life: Alyx And Why Arms Don't Work In VR" — Game Informer
https://www.gameinformer.com/index.php/interview/2020/03/23/valve-talks-half-life-alyx-and-why-arms-dont-work-in-vr — **[DEV via PRESS]**
Walker: visible arms abandoned; invisible arms used only for physics detection ("if you get it wrong, it stands out an enormous amount"); players' brains "edit out" missing arms. Locomotion went better than feared; Budget Cuts showed teleport wouldn't ruin the experience. Rooms have ~20–30 physically simulated objects. Brad Kinley: playtesters responded strongly to two-handed play; reloading is a physical gesture that needed heavy testing ("reloading under pressure feels different from reloading in an empty room"); they tested "as early as humanly possible," often daily. Players tried to open things not made openable and to put on a hat found on the ground.

**O4** — "Create graffiti, wear a traffic cone hat, and 8 other fun things to do in the Half-Life: Alyx intro" — PC Gamer
https://pcgamer.com/create-graffiti-wear-a-traffic-cone-hat-and-8-other-fun-things-to-do-in-the-half-life-alyx-intro — **[PRESS]**
Catalogues the intro's optional interactions in order: throw cans at citizens from the balcony; throw bottles at a Metro Cop who ignores you; feed/tap a jarred Snark; spin a globe (world lore); draw graffiti with markers in the laundromat with cops outside; find Dog sketches/photo; throw things at and try to catch pigeons; wear a traffic cone; try to ride a bike.

**O5** — Recap: Half-Life: Alyx "Entanglement" — TV Tropes
https://tvtropes.org/pmwiki/pmwiki.php/Recap/HalfLifeAlyxEntanglement — **[PRESS, low reliability — fan wiki, used only for event order]**
Order: no-combat balcony/greenhouse tutorial with a call from Eli at your own pace → lookout during generator raid → arrest by Combine → prisoner van crash → Russell frees Alyx via drone, gives headset → escape through alleys → Russell's base: pistol + gravity gloves (gun tossed, fires on landing) → set out to intercept the train.

**O6** — "The Making of Half-Life 2" design process slides (GDC 2006, "HL2 Design Process") — Valve
https://cdn.fastly.steamstatic.com/apps/valve/2006/GDC2006_HL2DesignProcess.pdf — **[DEV]**
Fun treated as engineering loop: goals → ideas → playtest experiments → evaluate. Testers get no hints and no answers; designers attend; questions non-leading; watching what testers *don't* experience is informative. Build ~15 minutes of rough gameplay, playtest, use results to set next week's priorities; 1–2-week increments. "Art risk is lower than gameplay risk." At Alpha: add no major new elements; cut the worst problems; add density with existing elements; pacing/difficulty only judgeable once whole game exists. "We felt done as soon as playtesting was no longer painful to watch." (Slides contain no playtest counts and nothing specific about the opening.)

**O7** — "Half-Life 2 devs explore when developers should ignore playtester feedback" — Game Developer
https://gamedeveloper.com/production/-i-half-life-2-i-devs-explore-when-developers-should-ignore-playtester-feedback — **[DEV via PRESS]**
Marc Laidlaw: testers liked early combat, but Valve delayed combat until after the player witnessed the enemy's brutality so the player's violence reads as reaction. Testers would have been happy getting the crowbar immediately, but would have missed the beloved moment of Barney handing it over. "Players won't ask for content to be withheld" — designers must trust the full arc and pacing.

**O8** — "Point Insertion: the perfect opening" — PCGamesN
https://www.pcgamesn.com/half-life-2/point-insertion-perfect-opening — **[PRESS]**
Sequence: G-Man wake → nearly empty train, Breen's broadcast ("it's safer here") → station: shackled Vortigaunts sweeping, cop strikes you if close → Citadel dominates skyline, cameras, graffiti → metro cop: "Pick up that can" (petty authority + physics tutorial) → plank-sprinting, ducking, box-stacking → chase across rooftops. Analysis: controls taught through story moments, no objective markers, oppression shown not told; returning to these streets late pays off.

**O9** — "Valve's 'Secret Weapon'" — Mark Brown, Game Maker's Toolkit (Substack)
https://gmtk.substack.com/p/valves-secret-weapon — **[PRESS, secondary analysis with Valve quotes]**
Playtesting as Valve's "secret weapon" (Newell). Examples: Portal testers felt early chambers were "a tutorial" → GLaDOS added to give purpose; a tester ignored a nearby box for half an hour → clean white visual language; HL2 gravity gun moved earlier; Portal 2 cut a paint that made testers sick; Alyx turned covering your mouth into a mechanic; HL2's opening was *lengthened* despite testers liking it, to build emotional weight. Quotes: Ambinder "We see our game designs as hypotheses and our playtests as experiments…"; Kim Swift "Probably the most important thing that we learned since coming to Valve is playtesting."

**O10** — Portal Postmortem slides (GDC 2008) — Valve
https://cdn.fastly.steamstatic.com/apps/valve/2008/GDC2008_PortalPostMortem.pdf — **[DEV]**
Small team; "Delta theory" (shrink the gap between told story and played story); the story must never intrude on gameplay; trim narrative fat; "If players can't recall the story, it isn't working"; "Funny dialog is funny once"; environmental storytelling (back-of-house scribbles) over logs; Companion Cube went through two iterations (first killed by hazards frustrating players); GLaDOS boss failed three times before the simple, high-drama Fire Pit worked. "Embrace your constraints as fuel for creativity." (Contains no detailed walkthrough of the first chambers.)

**O11** — "How Miyamoto built Super Mario Bros.' legendary World 1-1" — Game Developer (reporting Eurogamer interview)
https://gamedeveloper.com/design/how-miyamoto-built-i-super-mario-bros-i-legendary-world-1-1 — **[DEV via PRESS]**
1-1 was designed as a tutorial that lets players "gradually and naturally understand what they're doing," learn quickly what the game is about, and "start to play more freely." Nintendo does this in all its games because "once the player realizes they need to do, it becomes their game." (The page gives no layout specifics.)

**O12** — "GDC 17: Breaking conventions with Breath of the Wild" — Thumbsticks
https://www.thumbsticks.com/gdc-17-breaking-conventions-breath-of-the-wild — **[DEV via PRESS]**
Fujibayashi: rediscover the essence of Zelda, then break conventions; inspired by NES Zelda where "Every time the screen scrolled there was something new to discover." Removed "impassable walls" by making them climbable; glide to descend anywhere; prototyped in 2D around "there's a simple goal, can you reach it?" (Page does not discuss the Great Plateau or first vista.)

**O13** — "5 design lessons learned from The Legend of Zelda: Breath of the Wild" — Game Developer
https://gamedeveloper.com/design/5-design-lessons-learned-from-i-the-legend-of-zelda-breath-of-the-wild-i- — **[DEV via PRESS]**
"Triangle" terrain design: the largest shapes are landmarks / visual markers; medium shapes block sightlines to create surprise; small ones set pacing; towers repurposed to encourage off-path exploration; "active multiplicative" chemistry gameplay. (No Great Plateau specifics.)

**O14** — "Great Plateau" — Wikipedia
https://en.wikipedia.org/wiki/Great_Plateau — **[PRESS, encyclopedic]**
The Great Plateau is the opening area/tutorial; relies on exploration and hints rather than instruction; four shrines teach the Sheikah Slate runes before the paraglider is granted; critics (ScreenRant) called it "the best Zelda tutorial." Page has no developer quotes and does not describe the shrine-exit vista.

**O15** — Ken Levine on openings — PC Gamer
https://pcgamer.com/games/fps/the-bioshock-series-has-some-of-gamings-best-intros-because-lead-dev-ken-levine-knows-if-you-have-a-mediocre-beginning-youre-done/ — **[DEV via PRESS]**
Levine (to IGN): "I knew it was important to capture the gamer right away—and to really immerse them in that mystery and the WTF of it." / "if you have a mediocre beginning, you're done." Team spent heavily on openings because "everybody will see it."

**O16** — "One of the best opening sequences in gaming almost didn't happen" — Business Insider India (citing Rolling Stone)
https://www.businessinsider.in/One-of-the-best-opening-sequences-in-gaming-almost-didnt-happen/articleshow/54354160.cms — **[DEV via PRESS]**
After a negative late focus test showing players lacked a character to connect with, the plane-crash opening was added cheaply. Levine: "We came up with a very cheap way to add the opening scene with the plane crash. I wrote one line." Sequence: cigarette + one line → crash → swim to lighthouse → bathysphere descent with Andrew Ryan narration.

**O17** — "A Father's Love – Building The Last of Us Episode 1" — Naughty Dog blog
https://www.naughtydog.com/blog/building_the_last_of_us_opening_scene — **[DEV]**
Original plan: play Joel fetching Sarah; switching to *play as Sarah* made "everything kind of fell into place"; child's perspective made it "creepier, scarier." Every sound needs a source and emotional purpose (Kovats). Warm soft lighting first to build the bond, then harsher shadows pushing player toward light (Pangilinan). Car ride uses brief vignettes (burning house, family asking for help); Joel not stopping characterizes him. After the crash, control shifts to Joel — you become "the father instead of the daughter."

**O18** — "The Last of Us creators compare their game's beginning and ending" — GamesBeat
https://gamesbeat.com/the-last-of-us-creators-compare-their-blockbuster-games-beginning-and-ending/ — **[DEV via PRESS]**
Straley: avoided conspiracy backstory; "exposition-y storytelling just gets in the way"; more intriguing "to play through these events as they truly would happen to somebody." Druckmann: "The opening shot of the game is Sarah and the closing shot is Ellie."

**O19** — "Live, die, repeat: How Outer Wilds piques curiosity…" — Game Developer
https://www.gamedeveloper.com/design/live-die-repeat-how-i-outer-wilds-i-piques-curiosity-in-an-ambivalent-solar-system — **[DEV via PRESS]**
Alex Beachum: an early build opened with something from space crashing into the village; it "super didn't work at all" because players didn't yet know the village, so there was no contrast. "you can't expect someone to be curious about something specific unless they're already familiar with everything in their immediate vicinity." Final opening: player acts first (get launch codes) then launches. Team repeatedly asked "Are [players] ready to learn? Will they care about this information?" Loan Verneau: players care more about lore when it concerns people who share the player's situation.

**O20** — "Sparking Curiosity-Driven Exploration Through Narrative in Outer Wilds" — GDC Vault (2021)
https://gdcvault.com/play/1027008/Independent-Games-Summit-Sparking-Curiosity — **[DEV]**
Kelsey Beachum's talk on designing a missionless, objective-free open world driven by curiosity and a nonlinear story. (Description only fetched; talk body not reviewed.)

**O21** — Firewatch Game Narrative Review (GDC 2019 student review, Aimee Zhang)
https://media.gdcvault.com/gdc2019/GameNarrativeReview/Aimee%20Zhang_Firewatch%20GDC%20Game%20Narrative%20Review.pdf — **[PRESS, analysis]**
The prologue alternates text passages with choices (light early: drinks, naming the dog; darker later: Julia's decline, Henry's drinking) and interactive hiking toward the tower; reviewer: it "allows the player to feel a sense of responsibility for his actions."

**O22** — "Why game design should feel like taking your player out on a date" — Game Developer (Sean Vanaman, GDC 2014)
https://www.gamedeveloper.com/design/why-game-design-should-feel-like-taking-your-player-out-on-a-date — **[DEV via PRESS]**
Writing should stay out of gameplay's way or become the gameplay; Firewatch radio lines short with natural break points so they don't interrupt agency; a good line in a long cutscene is often dismissed because the player isn't taking part.

**O23** — "Crash Sequence Update" — Unknown Worlds (Subnautica)
https://unknownworlds.com/news/crash-sequence-update — **[DEV]**
The game "used to start with a simple fade up from black"; replaced with an ejection-from-the-Aurora crash sequence ("a little more intense!") to answer how the Life Pod got there.

**O24** — "The Design of Subnautica" — GDC Vault (2019, Charlie Cleveland)
https://gdcvault.com/play/1026273/contactUs — **[DEV]**
Talk description: design pillars, capturing emotion in early prototypes, using player fears, mysterious tooltips, radio signals as structure in a sandbox, story beats that guide without directing. (Description only.)

**O25** — "'EA was a bit freaked out': The making of Dead Space" — PC Gamer
https://pcgamer.com/ea-was-a-bit-freaked-out-the-making-of-dead-space — **[DEV via PRESS]**
Diegetic UI: holographic inventory/comms projected from the suit, ammo on weapons, health on Isaac's spine. Wanat carved "claustrophobic 90-degree bends"; Schofield: "If you listen, you'll actually hear enemies crawl through the vents." Testing showed players had moved on from RE4 tank controls. (Article does not describe the arrival sequence or first enemy.)

**O26** — "How Ready At Dawn crafted Lone Echo" — Meta Tech blog
https://tech.facebook.com/reality-labs/2021/9/how-ready-at-dawn-crafted-lone-echo-vr-adventure/ — **[DEV]**
Locomotion modeled on astronauts: brief acceleration windows; Robert Duncan: "your inner ear can't perceive velocity," sudden speed changes are the problem. Three parts: hand grabs, wrist thrusters, EVA pack. Prototypes tried "magical grabbing," vacuum grabbing, grappling hooks before settling. Companion Liv added so embodying an android wouldn't feel isolating; designed to mirror player feelings (Dana Jan). For the sequel, onboarding includes breadcrumbs, intro dialogue, recap video.

**O27** — Lone Echo behind-the-scenes (Ru Weerasuriya) — Road to VR
https://roadtovr.com/lone-echo-echo-arena-interview-ready-at-dawn-ru-weerasuriya-behind-the-scenes/3/ — **[DEV via PRESS]**
Movement maps hand-to-eye distance so pushing off surfaces feels intuitive; players who reported VR discomfort handled Echo Arena's fast movement: "Even after the headset came off, there was no moment of feeling nauseous."

**O28** — Lone Echo — Wikipedia
https://en.wikipedia.org/wiki/Lone_Echo — **[PRESS, encyclopedic]**
Premise: you are Jack, a service android on Kronos II orbiting Saturn, with Captain Olivia Rhodes; early tasks are repairing systems with scanner and plasma cutter; an anomaly hits; team grew from small to 15 to ~60. UploadVR quoted calling it a "landmark achievement in … locomotion, UI, and interaction."

**O29** — "Preview: 'Red Matter 2' … Doubling Down on Interactivity" — Road to VR
https://www.roadtovr.com/?p=108988 — **[PRESS]**
Core loop is physical interaction (buttons, knobs, levers) for environmental puzzles; a multi-tool "grabber" shaped like the real controller with grab/scan/hack/flashlight modes buffers the hand–object haptic mismatch; almost anything interactive-looking can be picked up, else scanned for info.

**O30** — "Red Matter's developers pull off a near-perfect Oculus Quest port" — GamesBeat
https://gamesbeat.com/red-matters-developers-pull-off-a-near-perfect-oculus-quest-port/ — **[DEV via PRESS]**
Two-person team, ~8 months for the Quest port. Hand-reduced polycount of every mesh; modified Unreal merge tool to cut draw calls/build atlases; debug A/B camera comparisons; parallax-corrected reflections as depth cues; compile all shaders on first launch to avoid mid-game stutter. Advice: "Optimize from the start, keep your framerate in check at all times."

**O31** — Red Matter Quest review — UploadVR
https://uploadvr.com/red-matter-quest-review/ — **[PRESS]**
Praise for hands that mirror real hands with "expected heft"; "measured space hop" locomotion; lighting (scanner light bounce) as the visual standout; no performance hit noted (no figures).

**O32** — "Batman: Arkham Shadow behind-the-scenes" — Road to VR
https://www.roadtovr.com/batman-arkham-shadow-behind-the-scenes-insights-artwork-from-camouflaj/ — **[DEV via PRESS]**
Grapnel gun as IP-provided distance-traversal solution; keep action "in front of the player whenever possible" (no offscreen attacks); cut a robo-dog enemy and a gadget to "focus the team's energy on the most impactful features."

**O33** — Arkham Shadow interview (Ryan Payton, Ryan Darcey) — Android Central
https://www.androidcentral.com/gaming/virtual-reality/batman-arkham-shadow-gameplay-story-interview — **[DEV via PRESS]**
Combat was the riskiest pillar, tackled first: "If we couldn't prove that we could deliver on the combat then this game wasn't worth pursuing." No teleport option (would break combat). Player starts with grapple gun to signal verticality. A prototype where players drew the Bat Signal by hand "really didn't feel like I was Batman" → replaced.

**O34** — "How We Built VR's Largest Open-World RPG" (Asgard's Wrath 2 GDC 2024) — MIXED
https://mixed-news.com/en/asgards-wrath-2-development-gdc-session-2024/ — **[DEV via PRESS]**
Creative director Mathew Kraemer: onboarding of about **two hours was too long**; features that didn't work should have been cut earlier. Studio ~140 staff + up to 180 contractors.

**O35** — Meta GDC learnings (Sanzaru + Jesse Schell) — Meta Developers blog
https://developers.meta.com/horizon/blog/approach-vr-and-mr-development-gdc/ — **[DEV]**
Sanzaru: players waited too long to reach the open world; "It's crucial to hook the players earlier"; cut non-working features early; track why players quit; build debug jump-to/save-state tools in package builds.

**O36** — Asgard's Wrath 2 success story — Meta Developers
https://developers.meta.com/horizon/discover/success-stories/asgards-wrath-2 — **[DEV / FACT-DOC]**
Optimization split from feature development; engineering–QA pipeline for frame drops; near launch people moved from features to optimization; minigames and sidequests that missed the bar were cut; >25,000 bugs fixed in a few months; ~a year on visual fidelity/object counts; height recalibration for seated/standing.

**O37** — Ben Snow interview (Vader Immortal) — Meta blog
https://www.meta.com/blog/star-wars-vader-immortal-interview-may-4-sale/ — **[DEV]**
Kept Vader at original-trilogy height after testing player-height scales; Skywalker Sound on his walk/breathing; first Vader encounter specifically tested "to make sure the player's first interaction with Vader was suitably impressive."

**O38** — "Interview with SUPERHOT VR Game Designer" — Road to VR
https://roadtovr.com/interview-superhot-vr-game-designer-joy-slow-motion-full-body-experience/ — **[DEV via PRESS]**
Dropped teleport entirely to focus on body presence; dodging via head position; low-fi visuals as a "blank slate"; threat (guns aimed at your head) increases presence.

**O39** — "Five Years of VR: Lessons Developers Learned from Oculus Rift to Quest 2" — Meta Developers blog
https://developers.meta.com/horizon/blog/five-years-of-vr-lessons-developers-learned-from-oculus-rift-to-quest-2/ — **[DEV]**
~20 studios. Highlights: Weerasuriya — players expect to interact with everything; a working drawer builds presence. Rothmann (GORN) — curate what is interactive; "A good VR game is a continual conversation between the player and designer"; avoid billboard particles. Mark Choi — "First impressions are one of the most important factors." Holden Link — each shipped game may come from a dozen discarded prototypes. Kaczmarczyk — stable 90 FPS was hard even on high-end PC. Beardsmore (Coatsink) — early The Climb prototype with no comfort options was very nauseating. Lingad (Sanzaru) — teleport conflicted with fast combat. Brendan Walker (Polyarc) — "Invest early in making your game controllable in non-VR." Eric Anderson (Cyan) — physics bugs like falling through floors are far more jarring in VR. Bill Muehl — "there's no 'one size fits all' for player movement." Van Bouwel (Cubism) — "don't use more buttons on the controller than you need."

**O40** — "Lessons from the Frontlines: Modern VR Design Patterns" (Chris Pruett, 2017) — Meta Developers blog
https://developers.meta.com/vr/blog/lessons-from-the-frontlines-modern-vr-design-patterns/ — **[FACT-DOC/DEV]**
Don't accelerate/rotate/lock the camera; fixed-velocity on/off movement; snap turns of 30–40° "surprisingly comfortable"; cut to black instead of animating vection-heavy transitions (e.g., getting into a car); fade proportional to head-in-wall depth; HUD/subtitles attached to world objects; stylized hands; "Incorrect arms are worse than no arms at all"; don't stop hands at collisions.

**O41** — "Making Great VR: Six Lessons Learned From I Expect You To Die" — Schell Games
https://schellgames.com/blog/making-great-vr-six-lessons-learned-from-i-expect-you-to-die — **[DEV]**
Treat 72 fps as minimum, aim 90+; "frame rates below 60 fps are no longer feasible"; avoid camera movement; if you must move, don't accelerate; keep horizon level; a small game with rich object interactions beats a big game with weak ones; roughly double audio effort; seated design avoids proprioceptive disconnect; no body beats a misplaced body.

**O42** — "Level Design Deep Dive: Making an I Expect You To Die VR puzzle level on a budget" — Game Developer
https://www.gamedeveloper.com/business/level-design-deep-dive-making-an-i-i-expect-you-to-die-i-vr-puzzle-level-on-a-budget — **[DEV]**
"The expensive part of creating levels was iteration time." ~1 week, couple of people, to prototype a moving train; some staff got sick → moving train dropped. No character modeler/rigger/animator → voice + a phone + pneumatic tubes stood in for NPCs; cardboard "brownbox" mockups before VR; temp VO from coworkers; cut rocket-launcher ideas ("you gotta cut scope somewhere"). Players still mourned characters they rarely saw.

**O43** — Developer Perspectives: Job Simulator — Meta Developers blog
https://developers.meta.com/horizon/blog/developer-perspectives-job-simulator — **[DEV]**
Owlchemy: removed button mappings (crouch/jump); testing focused on the "first-time user experience" — once a tester knows the game, their testing is "essentially useless"; "observing users actually playing the game in person is our best resource"; tests ~2×/week in dev, ~daily in polish; VR analytics unreliable (headsets set down inflate sessions).

**O44** — Owlchemy Labs case study: Job → Vacation — Meta Developers blog
https://developers.meta.com/horizon/blog/owlchemy-labs-case-study-lessons-learned-from-job-to-vacation/ — **[DEV]**
Top rule "Don't make people sick!"; zone-based teleport; characters at edge of play space so players opt in; waving at bots to start conversation — most players did it unprompted; strong multisensory feedback because unclear mechanics are inaccessible.

**O45** — Voices of VR #315: Job Simulator & hand presence (Alex Schwartz) — Voices of VR
https://voicesofvr.com/315-job-simulator-and-the-magic-of-hand-presence/ — **[DEV]**
Hand presence is what makes VR click; "tomato presence" — hide the hand when holding an object; inputs reduced to analog trigger + 1:1 motion + one menu button; diegetic exit (burrito "exit"); must prototype, a list of ideas "would just fall flat on its face."

**O46** — "Job Simulator dev: If your VR game doesn't let players do something funny, you've failed" — MCV/Develop
https://mcvuk.com/development-news/job-simulator-dev-if-your-vr-game-doesnt-let-players-do-something-funny-youve-failed/ — **[DEV via PRESS]**
"you don't need to have many, many, many tens of hours of gameplay"; anticipate absurd player actions and reward them (photocopying your hands prints a copy); "If our game doesn't take that into account, we've failed."

**O47** — GDC 2019 "Lessons Learned from Job Simulator to Vacation Simulator" — GDC Vault
https://gdcvault.com/play/1025757/Lessons-Learned-from-Job-Simulator — **[DEV]** — Reimer & Eiche; advanced object/character interaction, zone teleport, accessibility. (Description only.)

**O48** — "Valve shares advice on designing great VR game interactions" (Yasser Malaika, GDC Europe 2015) — Game Developer
https://gamedeveloper.com/design/valve-shares-advice-on-designing-great-vr-game-interactions — **[DEV via PRESS]**
"Don't cross the streams" (don't use head for pointing); abstract/cartoony hands immersed better; realistic detail in Aperture demo drowned out interactable cues → players tried static objects; "Is this meaningful?" for intricate gestures; "Bring interaction to the user, not vice versa."

**O49** — "'Text looks rubbish' and other VR design lessons learned on EVE: Valkyrie" — Game Developer
https://gamedeveloper.com/design/-text-looks-rubbish-and-other-vr-design-lessons-learned-on-i-eve-valkyrie-i- — **[DEV via PRESS]**
Scaled world 1.5× because "Fast flight simply diminishes the sense of scale"; speed particles; "dial everything up to 11 in terms of feedback… then tune back"; a huge carrier-laser finale was often missed because players looked elsewhere; most content 0.5–10 m and within ~94° of eyeline; playtests ≥3×/week; give access to cool features early, avoid grinds.

**O50** — Walkabout Mini Golf course design principles (Don Carson) — UploadVR
https://www.uploadvr.com/principles-of-course-design-in-walkabout-mini-golf/ — **[DEV]**
Answer "Where am I?" and "How do I relate to this environment?"; establishing shots that meet expectations then surprise; open with sweeping vistas; scattered vignettes; consistent world rules; Gravity Sketch blockouts; each course ~15–18 months concept→release.

#### Meta platform docs (comfort, onboarding, VRC, refresh)

**O51** — Locomotion best practices — Meta
https://developers.meta.com/horizon/design/locomotion-best-practices/ — **[FACT-DOC]**
Teleport nodes for slopes/stairs; smooth turning opt-in; vignettes during motion; acceleration "brief and infrequent"; three comfort tiers (Recommended / Comfortable / Advanced); customizable locomotion.

**O52** — Locomotion comfort & usability — Meta
https://developers.meta.com/horizon/design/locomotion-comfort-usability/ — **[FACT-DOC]**
Scripted movement and "world pulling" listed as vection triggers; soft camera collisions; quantized velocities; walk ~1.4 m/s, run ~2.8 m/s; consistent frame rate (ATW is not a substitute); vignettes, cockpit geometry, peripheral occlusion; teleport disorientation mitigated with blinks/spatial audio; "Seated mode is important for accessibility and should be supported unless fundamentally incompatible"; let users choose seated/standing early, e.g. in the tutorial; default height from system-reported player height; artificial turning since chairs may not spin.

**O53** — Comfort — Meta
https://developers.meta.com/horizon/design/comfort/ — **[FACT-DOC]**
Motion sickness from sight–motion mismatch; avoid "sudden acceleration, rapid direction changes, and unnatural camera movements"; favor teleport + snap turn; adapt to standing/sitting/lying/vehicle; keep content in FOV; avoid repetitive motion. No numeric thresholds.

**O54** — Growth Insights: Building Competency in New User Onboarding — Meta
https://developers.meta.com/horizon/blog/growth-insights-series-building-competency-new-user-onboarding/ — **[FACT-DOC with Meta internal data]**
In Action games on the Horizon Store, a player with >30 min first-day play is **three times as likely to return** as one with <5 min (top-performing titles, Meta internal data). Up to **40% of new adult users sit for ≥10 minutes** in their first month in top apps. Comfort settings before gameplay/saves; teach one skill at a time; consequence-free practice; toggle-grip; keep story brief and skippable; keep users active rather than in non-interactive cutscenes; keep text in focal area.

**O55** — Growth Insights: More Best Practices (Recall & Progression) — Meta
https://developers.meta.com/horizon/blog/growth-insights-series-best-practices-user-onboarding-recall-progression/ — **[FACT-DOC]**
"Three Times Rule": most users need three successful repetitions to internalize an action; immediate retry; reward success immediately; contextual hints after inactivity; preview progression systems in onboarding (e.g., RE4 VR shows the shotgun early); examples: I Expect You To Die III praise, Population: One guided reload.

**O56** — Seven design decisions for VR/MR games — Meta
https://developers.meta.com/vr/resources/seven-design-decisions/ — **[FACT-DOC]**
"Shorten the time to fun"; sense of achievement ideally "within the first 30 minutes"; avoid long non-interactive cinematics; controller diagrams; relaxed untimed object-interaction practice; summon dropped items; comfort settings grouped with "Comfort"/"Immersive" presets; standing + seated with quick height recalibration.

**O57** — Hands onboarding best practices — Meta
https://developers.meta.com/horizon/design/hands-onboarding-best-practices/ — **[FACT-DOC]**
Demonstrate gestures with looping 3D hands, not text; 1–2 gestures per chunk then a reward; require successful input for critical gestures; low-pressure practice space; strong visual feedback (hands have no haptics); on-demand replay; specific corrections after repeated failure; guide gaze with light/sound.

**O58** — Common VRC failures — Meta
https://developers.meta.com/horizon/resources/publish-common-vrc-failures/ — **[FACT-DOC]**
"we see a lot of issues with frame rate" (check with OVR Metrics Tool). Other common fails: store art with text/banners (Asset.2), non-representative screenshots (Asset.5), not pausing when headset removed / Universal Menu opened (Functional.2), no offline notice (Functional.7), grip vs trigger for grabbing (Input.2), focus-aware rendering (Input.4), entitlement check within 10 s (Security.1), minimum permissions (Security.2), play-mode/roomscale 6.5'×6.5' (Tracking.1), hand-tracking hide/switch/system-gesture (Input.6–8).

**O59** — VRC.Quest.Performance.1 — Meta
https://developers.meta.com/horizon/resources/vrc-quest-performance-1/ — **[FACT-DOC]**
Immersive apps must maintain a rendering rate of at least 60 fps (30 fps with Application SpaceWarp + motion vectors); allowed refresh rates 72/80/90/96/100/120 Hz; tested by playing content length or 45 min, checking OVR Metrics for "extended periods of rendering rate below 60 fps"; loading screens/fades exempt. "Don't submit your app until it's consistently performant." **Note:** O58's summary text says "must display graphics at 72 frames per second"; O59 (the requirement page itself) gives the 60 fps floor — treat O59 as authoritative and O58 as older/summary wording.

**O60** — Set Display Refresh Rate (Unity) — Meta
https://developers.meta.com/horizon/documentation/unity/unity-set-disp-freq/ — **[FACT-DOC]**
Default 72 Hz. Quest 3: 72/80/90/96/100/120 Hz; Quest 3S: 72/80/90/120 (96/100 display-dependent). Budgets: 13.9 ms @72, 11.1 ms @90, 8.3 ms @120. "Apps that can't consistently render at the desired display refresh rate will fail Meta Horizon Store review." Above 72 Hz, thermal events can drop the rate to 72 Hz — test under throttling. 120 Hz suits light scenes; dense heavy scenes are poor candidates. Page does not address comfort or power differences.

#### Production prioritization / postmortems

**O61** — "How a focus on realism hamstrung the Until Dawn dev's VR shooter" (Bravo Team) — Game Developer (citing Eurogamer sources)
https://gamedeveloper.com/design/how-a-focus-on-realism-hamstrung-the-i-until-dawn-i-dev-s-vr-shooter — **[DEV (anonymous) via PRESS]**
Team peaked at 25; rushed; "'Hollywood realism' just got in the way of everything"; the delay went mostly to frame-rate work that hurt the game: "we stripped visual effects, reduced enemy numbers, lost behavior and inserted loading screens."

**O62** — CM Games guest post: porting Into the Radius to Quest — UploadVR
https://uploadvr.com/guest-post-how-cm-games-ported-into-the-radius-to-quest/ — **[DEV]**
Main port challenges were large open spaces and detailed manual item handling; assess feasibility early by making the cuts needed for target performance and seeing if the game holds up; beta waves 20 → 2,000 community players; certification focused on avoiding long FPS drops and never blocking progress; port paid off within a week (no figures).

**O63** — CM Games guest post: engagement for Into the Radius — UploadVR
https://uploadvr.com/guest-post-how-cm-games-built-engagement-for-into-the-radius — **[DEV]**
Streamers new to the game exposed rough spots in the **opening hour**; long sessions hard for some players due to motion sickness (streamer target ~2 h); word of mouth was most effective marketing.

**O64** — Into the Radius interview — MIXED
https://mixed-news.com/en/into-the-radius-interview/ — **[DEV via PRESS]**
Started as a one-person R&D passion project (2017, no VR experience); mixed early-access reviews; community responsiveness credited ("The community is the main engine of the game's success"); 100k+ Steam copies.

**O65** — Cloudhead: The Gallery adventure — Game Developer
https://gamedeveloper.com/design/the-adventure-behind-the-gallery-call-of-the-starseed — **[DEV]**
Blink teleport iterated over hardware generations; roomscale forced reverse-engineering; story trimmed to smaller spaces; many ideas cut to hit date; launch reviews polarized: 2–3 h at $29.99 felt too short/expensive.

**O66** — Q&A: lessons building a room-scale VR adventure (The Gallery, Joel Green) — Game Developer
https://gamedeveloper.com/design/q-a-challenges-lessons-in-building-a-room-scale-vr-adventure-game — **[DEV]**
Head-in-wall blur, then reset to safe spot after lingering; players who trigger it once or twice stop; new VR players feel overwhelmed — introduce features gradually.

**O67** — "For a veteran studio… VR has become a lucrative business" (Cloudhead / Pistol Whip, Denny Unger) — Road to VR
https://roadtovr.com/vr-lucrative-business-cloudhead-interview/2 — **[DEV via PRESS]**
Pistol Whip "easily surpassed" its investment (no figures); a simple VR project is at least a year to product, ambitious ~two years.

**O68** — Blade & Sorcery interview (KospY) — GamesBeat
https://gamesbeat.com/blade-sorcery-interview-one-developer-redefines-physics-for-vr-melee-combat/ — **[DEV via PRESS]**
Solo dev, no industry experience; pivoted from teleport spell-waves to physics melee after finding weapons felt good; dropped multiplayer (latency hurt parrying; MP-only VR "too risky"); ~6-month rewrite; built around available assets: "I'm trying to find what I can do with the assets I've found."

**O69** — Moss postmortem preview (Corinne Scrivens, GDC 2019) — Game Developer
https://www.gamedeveloper.com/design/catch-corinne-scrivens-postmortem-of-i-moss-i-at-gdc-2019 — **[DEV]**
"Moss is a VR game created by a small team of 15 employees in just 18 months"; unexpected strength of player bond with Quill; VR enables stronger character relationship than flat screen.

**O70** — Walkabout Mini Golf studio 36 → 17 people — MIXED
https://mixed-news.com/en/walkabout-mini-golf-mighty-coconut-36-people-to-17/ — **[DEV via PRESS, 2026]**
Lucas Martell: revenue down while costs up; fewer new VR players; price rises cut buyer count (net small or negative); future courses more focused so the smaller team can polish them.

**O71** — "What Went Wrong? Learning From Past Postmortems" (Brandon Sheffield, 2009) — Game Developer
https://www.gamedeveloper.com/business/what-went-wrong-learning-from-past-postmortems — **[PRESS meta-analysis]**
Ten recurring "what went wrong" themes from ~3 years of Game Developer postmortems (unranked; each appeared "usually over five times"): content added too late, communication, scope and scale, hiring, juggling projects, lack of technical docs, outsourcing, polish, poor tools, crunch. No percentages.

#### Studies

**O72** — Wang et al., "Effect of Frame Rate on User Experience, Performance, and Simulator Sickness in Virtual Reality," IEEE TVCG 29(5), 2023 — PubMed
https://pubmed.ncbi.nlm.nih.gov/37027727/ — **[STUDY]**
60/90/120/180 fps compared in two scenarios; fewer sickness symptoms at ≥120 fps; better performance at 120/180; at 60 fps users compensated by predicting fast-object motion; 120 fps proposed as an important threshold.

**O73** — UploadVR on the same study
https://www.uploadvr.com/study-120fps-important-to-avoid-sickness/ — **[PRESS]**
32 participants (16/16, ages 18–51), Pimax 5K Super; significantly less nausea at 120 than 60 or 90; 180 adds little. **Caveat:** single wide-FOV headset with edge distortion; generalization to Quest uncertain.

**O74** — Display lag × head-movement axis and cybersickness — Virtual Reality (Springer), 2023/24
https://link.springer.com/article/10.1007/s10055-023-00909-6 — **[STUDY]**
30 analyzed (32 recruited, 2 dropped from sickness); added lag 0/89/222 ms over ~4 ms baseline; mean sickness rating (0–20) rose 2.2 → 3.5 → 4.4 with lag; faster head motion (1.0 Hz) sicker than 0.5 Hz; mismatch between virtual and physical head pose explained ~54% of sickness variance. Note: 89–222 ms lag is far above anything a shipping Quest app should see; relevance is directional.

**O75** — Differences in virtual vs physical head orientation predict sickness (2022) — PubMed
https://www.pubmed.gov/36567954/ — **[STUDY]**
Oculus Rift CV1, seated oscillating head rotations, 0–222 ms added lag; sickness grew with mean/peak/SD of virtual-vs-physical head-pose difference regardless of axis or speed.

**O76** — Li et al., "Towards Modeling Software Quality of Virtual Reality Applications from Users' Perspectives" (arXiv 2308.06783)
https://arxiv.org/pdf/2308.06783 — **[STUDY]**
1,656,968 reviews of 28,745 apps across 7 stores (Meta Horizon Store: 445,720 reviews / 9,848 apps). In labeled sentences: multisensory perception 16.6%, user-friendly interaction 14.1%, immersivity 12.7%, comfort & safety 8.2%; VR-specific attributes in 51.5% of labeled reviews. Users link dropped frames/stutter to motion sickness; teleports that move users fast are a cited nausea cause; black-screen bugs under reliability.

**O77** — "XRDC Q&A: Owlchemy Labs' Andrew Eiche and Devin Reimer explore VR interactions" — Game Developer
https://www.gamedeveloper.com/design/xrdc-q-a-owlchemy-labs-andrew-eiche-and-devin-reimer-explore-vr-interactions — **[DEV via PRESS]**
Job Simulator first tried hand-built sandwiches; difficulty pushed them to a counter spike; Vacation Simulator later made hand-built burgers work. Eiche: "character interaction is an affordance nightmare" (a character that reacts to one thing must react to nearly everything). Reimer: "we consider failure to be a win state."

#### Not verified / not found (do not cite)
- **Star Wars: Squadrons**, **Vertigo**, **Contractors**, **Ghosts of Tabor**, **GORN postmortem**, **Pistol Whip design talk**: no developer source on openings or production lessons was fetched in this session (GORN appears only via O39). Treat claims about these as unsupported.
- Exact BotW shrine-exit vista design intent, and Half-Life: Alyx's balcony design rationale in Valve's own words (developer commentary page returned empty). The sequence of events is documented (O4, O5); the *intent* is [INFERENCE].
