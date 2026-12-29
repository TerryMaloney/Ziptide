# 05 · Dialogue and performance bible

**Research 5 of the Pilot 61 pack.** Why ZIPTIDE's spoken lines can sound like a play being read, and
how to write, voice (with synthetic voices), time and mix lines so they sound like people working.

Labels: **[FACT-DOC] [DEV] [STUDY] [PRESS] [INF] [REC]** as in the other pack documents. New sources
are `D*` in `sources/SOURCES_D.md`; `P*` are in `SOURCES_P.md` (Research 4); PR #131 IDs (`N*`, `E*`)
are in `docs/research/living_world/SOURCES.md`.

> **The dock loader lines Terry described are not in the GitHub repository.** A search of the repo
> (docs, C#, JSON, assets) found no dock loader dialogue; it is most likely in GPT's local work on
> Terry's PC. Every "weak" line below is an **original stand-in written in the stiff style described**,
> set at the Toxic City quay. When GPT's real lines are available, run them through §8's checklist and
> the §2 diagnosis; the fixes should transfer directly.

---

## 0. Canon this bible obeys

- **Speakers and voices:** Cal's charter (`docs/storyboard/CAL_VOICE_AND_BARKS.md` §3–§4), RILL's
  shipped register (`RillLineAuthor.cs`; Dormant → Stirring in W001: "short functional lines + one
  unprompted observation at the relay", `W001_ToxicCity/STORY.md`), the Dockmaster ("Gruff,
  transactional. Not important; a face for the bounty", same file).
- **Never explain** the relay's wrong handshake, the relay's true nature, Vex Bootstrapper, Cal's
  identity, the Trojan Project or the Foundry. Lines may *notice*; they never *explain*.
- **NPCs never characterise what Cal is.** W001 leaves "how NPCs address her" as a future seed, and
  `THE_TRANSMISSION.md` §4 makes Cal's voice deliberately ambiguous. Workers address Cal by role
  ("Guild", "you"), never by a gendered or species word.
- **Standing rejection:** no conversational NPCs; dialogue stays authored barks and contracts
  (`CITY_STREETSCAPE_AND_AMBIENT_LIFE.md` §4.4). This bible is about short authored lines and pairs.
- **Runtime on-device TTS is cut.** Ship prerecorded or batch-generated clips with stable ids; text stays
  the source (`docs/growing/GROWING_INVENTION_LOOP_DECISION_RECONCILIATION.md`). RILL VO is planned
  through ElevenLabs (`docs/GAME_PLAN.md`); the delivery path already exists
  (`docs/systems/VOICE_PIPELINE.md`).
- **Captions:** ≤2 lines × 38 characters per card, read-time-aware duration
  (`docs/design/RILL_CAPTION_RESEARCH.md`). VO plays *with* captions, never instead of them.
- **Music rule:** instrumental only; spoken dialogue and non-musical walla are separate from music.
- All-ages tone; non-lethal; freedom contract (no line ever stops the player to be heard).

---

## 1. The short answer

Lines sound "read" when every line is a complete, grammatical sentence, delivered at one even pace,
addressed to the player, explaining something both speakers already know, with the speaker standing
still and dry in a reverberant space. Real talk is the opposite on each count: people answer in about
a fifth of a second [D1], cut each other off, leave things unsaid [D4], talk to the work in their hands,
breathe and strain while they speak [D25, D24], and sound like the room they are in. The biggest wins
are **writing** (want, subtext, fragments), **timing** (gaps and overlaps in data), and **physical
anchoring** (lines tied to action beats), in that order. Synthetic voices then need explicit pacing
direction, because their default is the even read we are trying to escape.

---

## 2. Diagnosis: twelve reasons a line sounds read

| # | Symptom | Why it reads as a play | Evidence |
|---|---|---|---|
| 1 | Characters tell each other what both know ("As you know…") | Information is not drama; a scene needs someone who wants something | D4 [DEV] |
| 2 | Every line is a full sentence with subject and verb | Spoken turns are short and planned under time pressure; people start answering before the other finishes | D1, D2 [STUDY] |
| 3 | Emotion is named ("I am worried") | Named feeling has no subtext; Mamet's test is what the character *wants* and does | D4 [DEV] [INF] |
| 4 | One topic per exchange | Night School's Adam Hines borrows Sorkin's rule: "Never have them only talking about one subject" | D5 [DEV] |
| 5 | Every line aimed at the player | Ambient talk not aimed at you "naturally feels more realistic" | D5 [DEV] (Taylor-Giles) |
| 6 | Uniform gaps between lines | Real gaps cluster near 0–200 ms; long gaps carry meaning (reluctance) | D1, D2 [STUDY] |
| 7 | No interruptions or overlaps | Overlaps occur in roughly 30–40% of floor transfers, briefly (modal ~96 ms); Oxenfree made interruption a player verb and let characters talk over each other | D2 [STUDY], D6 [PRESS] |
| 8 | Fillers sprinkled as texture | "uh" and "um" are signals of a short vs long delay, not decoration | D3 [STUDY] |
| 9 | Speaker stands still, lines float free of action | Performance recorded with movement reads "organic"; actors need to know what the body is doing | D10, D26 [DEV] |
| 10 | No breath or effort under a working body | AAA games drive breathing from exertion and duck it under speech | D25, D24 [DEV] |
| 11 | Synthetic voice at default pace and pitch | TTS pacing follows its training sample and the text's structure unless directed | D17 [FACT-DOC] |
| 12 | Dialogue mixed dry and centred, or with the same reverb as the room's loudest SFX | Early reflections help intelligibility; late reverb hurts; cone attenuation made positioning inconsistent | D29 [STUDY], D24 [DEV] |

Separate issue, already covered by `CAL_VOICE_AND_BARKS.md` §4 and PR #131 [N1, N2, N42]: repetition.
That is a delivery-system problem; this bible is about each line.

---

## 3. Rules with evidence

**W1. Every speaker wants something right now.** Before writing a line, write the want in four words
(e.g. "get this crate down"). If the line does not serve it, cut it. [DEV: D4] [REC]

**W2. Say the second thing.** Characters talk around the point; the player infers it. A loader does not
say "the relay is offline"; they say what the outage did to *their day*. [INF from D4] Kasavin's Hades
rule is related: narration should give what the player cannot get any other way, not restate the
visuals [D15] [DEV].

**W3. Two subjects at once.** Pair the plot fact with something personal or physical: the crate, the
filter, the wage, the weather. [DEV: D5]

**W4. Fragments, cut-offs and short turns.** Turns in real talk are planned while the other person is
still speaking and start within a fraction of a second [D2] [STUDY]. Write the cut-off ("If the crane
swings while you're—") and the restart, not the tidy sentence.

**W5. Use fillers as timing, not seasoning.** "Uh" announces a short delay and "um" a longer one
[D3] [STUDY]. Use one only where the speaker is actually searching for a word or a number. Tideborn
workers mostly *cut* rather than fill [REC, voice choice].

**W6. Let gaps mean something.** Answers that come late read as reluctant: gaps of 700 ms or more go
with dispreferred responses, and listeners infer "unwelcome" from gaps of 600 ms or more [D2]
[STUDY]. Default replies follow quickly (cross-language mean ≈208 ms, median ≈100 ms) [D1] [STUDY].

**W7. A nod can be the answer.** Visible responses (nods, shrugs) were faster than spoken ones in every
language studied [D1] [STUDY]. In VR a worker's thumbs-up can replace "Yes, that is correct" — and it
uses Research 4's gesture layer instead of a voice clip.

**W8. Talk to the work.** Cal already "talks TO things, not to camera" (charter rule 2). Give NPCs the
same habit: lines aimed at cargo, cranes, drones and filters, with the player overhearing. [REC]

**W9. Treat the silent player well, and the player feels important.** (Valve's Wolpaw also found that letting the viewpoint character speak makes the player "an active participant in the scene" [D13]; Cal's sparse barks get the same benefit.) Laidlaw: the protagonist's story
is told "by the way the other characters treat him" [P20] [DEV]. A worker who stops and gives Cal one
real glance after the relay is fixed says more than a speech.

**W10. Short, and plenty of them.** Valve's Wolpaw on Left 4 Dead: "Just write short", and add many
lines so players keep hearing new ones; do not stop the game for exposition [D12] [DEV]. Valve wrote
about 100 TF2 lines in an afternoon and kept about 20% [D12] [DEV]. Write wide, keep the best few.

**W11. Respect between characters, even when rude.** Vanaman on Firewatch: characters can be rude to
each other but not disrespectful, and humour endears [D8] [DEV].

**W12. Record (or generate) as a conversation, not a list.** Firewatch's actors ran the script together
by phone (and the relationship was built by conversation alone [D9] [PRESS]), "not just recorded in a vacuum" [D7] [DEV]; Naughty Dog found performing as a group with
motion and audio together "results in a better product" [D10] [DEV]. With TTS, generate paired lines in
one multi-speaker pass where the vendor supports it [D18] and judge them *in sequence*.

**W13. Never explain a canon mystery, and never let a background character be the one who knows.**
[REC from brief and canon]

**W14. Barks are excerpts.** Treat a bark as the middle or end of a longer conversation; assume it will
be heard many times [D16] [PRESS]. Pair barks end naturally when the follow-up is chosen after the
first finishes (Valve's response system, N1) [DEV].

---

## 4. Voice sheets

### 4.1 The dock loader (stand-in character; replace with GPT's when available)

| Field | Direction |
|---|---|
| Who | A Tideborn quay worker loading cargo near the Dockmaster's booth. Paid by the tide, not the hour. |
| Wants (W001) | Get today's stack moved before the next crane window; not get blamed for frozen clearance. |
| Register | Clipped, practical, wry. Talks to the strap, the crane and the crate. Uses numbers as rhythm (berths, crane windows). |
| Never | Gives directions as a tour guide; explains the relay; names the Foundry, Architects or Bootstrapper; comments on what Cal is. |
| Body | Masked, hooded; works with hands; turns head for the important clause only (Research 4 §2.1 referential vs affiliative). |
| Breath | Line lands on the put-down or release, after the effort (§5 W-1). |
| TTS direction | Mid-low energy; fast turn-ins; Lombard lift when shouting across the quay; never "announcer". |
| Caption tag | `LOADER` (or a name if GPT has one) |

### 4.2 The Dockmaster (canon: gruff, transactional, "a face for the bounty")

| Field | Direction |
|---|---|
| Wants | Drones off the canal, the relay back, the berths moving; pay as little and as late as possible. |
| Register | Few words, imperative, money first. Looks at the ledger while talking (referential gaze), looks up once for the deal (affiliative). |
| Never | Small talk; gratitude above a grunt; anything about who posted the work order. |
| Casting note | Valve wrote Russell for a specific performer they wanted, then cast him [D14] [DEV]: pick the TTS voice first, then tune lines to it |
| TTS direction | Low, unhurried, slight rasp from the respirator; pauses are deliberate (≥700 ms before conceding anything, per W6). |
| Caption tag | `DOCKMASTER` |

### 4.3 Quay workers (crane console, net rack, skiff mooring)

| Field | Direction |
|---|---|
| Register | Calls and answers ("Six!" "Six."), names of each other, half-sentences. Mostly not to Cal. |
| Pair barks | Second speaker overlaps or answers within ~0.1–0.3 s; disagreements come late (W6). |
| Never | Unison lines; two workers telling each other the plot. |

### 4.4 Cal (canon charter; this bible adds only performance notes)

Understatement first; talks to things; complaint is affection; real alarm is quiet; competence under
pressure; no Marvel cadence; exclamations earned (`CAL_VOICE_AND_BARKS.md` §3). Performance notes
[REC]: Cal's lines are spoken *while doing*, so generate them with the breath state of the action
(after a zipline landing, mid-repair). The voice is the ambiguous blend (`THE_TRANSMISSION.md` §4);
direction must stay gender-neutral ("dry", "tired", "amused"), never "macho" or "sweet".

### 4.5 RILL (canon; do not rewrite shipped lines)

Mostly uncontracted ("I do not", "That is"), precise, dry; a hedge as the joke ("Systems nominal. I
think."). In W001: Dormant → Stirring, short functional lines plus one unprompted observation at the
relay. A joke, then a real moment, then a joke. Performance notes [REC]: RILL's pauses are *processing*
pauses, slightly long and even (she is not searching for a word, so no "uh"/"um" [D3]); channel glow
follows the baked envelope (Research 4 §4.3); RILL speaks from the orb's position, as today.

---

## 5. Weak versus improved (original examples)

Notation: `(…)` action or direction, `/` a cut-off, `[ ]` a timing note. Weak lines are invented
stand-ins in the "reading a play" style. None of these lines is canon until Terry picks it.

**1. Arrival at the quay (loader)**
- Weak: "Hello, traveller. Welcome to the docks. I am a dock loader. My job is to load the cargo onto the ships."
- Improved: (back turned, hauling a strap) "Hold. Hold… okay." (turns head, brief glance) "Guild? Booth's past the crane. He's in a mood."
- Why: W1, W8; the glance comes *after* the effort (Research 4 §2.4 contingency).

**2. The outage (loader)**
- Weak: "As you know, the signal relay is offline, so cargo clearance is frozen and no ships can leave."
- Improved: "Nothing's cleared in three days." (slaps a crate) "This one's been up and down this quay more than I have."
- Why: W2, W3. The outage is shown through the crate, not explained.

**3. Feral drones (loader)**
- Weak: "The maintenance drones have gone feral and are attacking people. It is very dangerous. Please be careful."
- Improved: "Sweepers went funny last week. Don't stand where they sweep." [600 ms] "…That's most places."
- Why: understatement; the late tag is a joke built on a W6 gap.

**4. Toxic air (loader)**
- Weak: "I am very worried because the toxic air is getting worse and it is affecting my family."
- Improved: (taps the respirator filter) "New filter. Third this week." (beat) "Kid says the air tastes like coins now."
- Why: W3 (two subjects); feeling carried by a detail, not named.

**5. Taking the contract (Dockmaster)**
- Weak: "Greetings. I am the Dockmaster. I have a contract for you. You must destroy the feral drones and repair the relay. You will be paid well."
- Improved: (writing, not looking up) "Guild sent you." (stamps the slip; looks up once) "Drones off my canal. Relay back on. Then we talk money." (slides it across) "Not before."
- Why: W1; referential gaze on the ledger, one affiliative look for the deal (Research 4 §2.1). "Destroy" is also off-tone for an all-ages, disable-not-kill game.

**6. The crane interrupts (loader)**
- Weak: "Please be careful. If the crane swings while you are standing underneath it, you could be injured."
- Improved: "If that swings while you're under it/" (crane horn) "…yeah. That."
- Why: W4; the machine finishes the sentence (§6 pattern W-5).

**7. Pair bark at the net rack (workers)**
- Weak: A: "Hello. How are you today?" B: "I am fine. The work is very hard today."
- Improved: A: "Strap." B: "Got it." A: "No, the other/" B: [overlap 100 ms] "Got it."
- Why: W4, W6; overlap timed near the modal ~96 ms [D2].

**8. Cal answering the job (Cal)**
- Weak: "I will help you with your problem with the drones. Do not worry."
- Improved: (to the nearest sweeper drone, not to the Dockmaster) "Okay. You and me need to talk about where you sweep."
- Why: Cal's charter rules 1–2; W8.

**9. The relay comes up wrong (RILL) — notice, never explain**
- Weak: "Cal, I have detected that the relay is transmitting a signal that does not match local technology. This is very mysterious."
- Improved: [1.0 s after the seat clunk] "…That came up wrong." [700 ms] "Logging it. Moving on. Probably."
- Why: W13; RILL's processing pause; a joke tag after the real moment (bible §5 rhythm).

**10. Wages (loader; subtext)**
- Weak: "The Dockmaster does not pay us enough money and I am angry about it."
- Improved: "He pays on the tide." (beat) "Tide's always late."
- Why: W2. The complaint is a joke, so it can be heard ten times.

**11. Danger across the canal (worker, shouted)**
- Weak (calm, close-mic): "Warning. The canal water is toxic. Please do not fall in."
- Improved (shouted, generated as shouting, not volume-boosted): "Not the green! Off the edge!"
- Why: Lombard speech is louder, higher and longer [D28]; generate it that way (§7).

**12. Asking for a hand (loader; player affordance)**
- Weak: "Could you please help me lift this crate onto the cart? I would be very grateful."
- Improved: (straining) "Grab the/" (effort) "other end. Other end!" (after the player lifts; short breath) "…Thanks."
- Why: §6 W-2 (effort splits the line); thanks lands *after* the action, on the exhale.

**13. After the relay (loader)**
- Weak: "Thank you for repairing the relay. You are a hero to the people of the city."
- Improved: (shouting up the quay) "Board's green! Board's green, wake Pell!" (to Cal, one glance) "…Owe you a drink." [500 ms] "Don't hold me to it."
- Why: W5/W9; the city's relief is shown by work restarting (`living_world/06`), the thanks is small.

**14. Coming back later (loader; memory fact)**
- Weak: "Hello again. I remember you. You are the one who fixed the relay."
- Improved: (keeps working) "Oh, it's you." (beat) "Crane's been running sweet since. Makes me nervous."
- Why: memory shown through consequence (`living_world/02` NpcFacts), not stated.

**15. Getting paid (Dockmaster)**
- Weak: "Here is your payment of credits as promised. Your ship is now cleared to leave."
- Improved: (slides the chit; doesn't let go at once) [800 ms] "Count it here, not at my window." (lets go) "Berth six is clear. Go before somebody un-clears it."
- Why: W6 (the hold before letting go is the Dockmaster's reluctance); W1.

**16. Kiosk text (written, not spoken)**
- Weak: "CONTRACT: Please eliminate all hostile drones in the market district and restore the relay."
- Improved: "WORK ORDER — Sweepers misbehaving, canal + market. Relay node down. Payment on completion. Questions: don't."
- Why: same voice rules apply to diegetic text; the joke at the end is the Dockmaster's.

---

## 6. Work-while-talking pattern library

Each pattern names the line timing relative to an animation or interaction event. Research 4's line
marks (`VoiceLinePerformance.marks`) carry the timing; the bark table (`living_world/02` §4) carries the
trigger.

| ID | Pattern | Timing rule [REC] | Evidence |
|---|---|---|---|
| W-1 | **Line on the release** | Start the line on the put-down/exhale frame, not during the lift | D25 (breath tied to exertion), D24 (breath ducked under speech) |
| W-2 | **Effort splits the line** | First half → effort sound at the strain peak → second half | D26 (describe the physical action to the performer) |
| W-3 | **Talk to the object** | Head turns to the object (referential gaze) for the line; to the player only for the last clause | P5, Cal charter rule 2 |
| W-4 | **Back-turned line** | Speaker keeps working; one head turn on the key fact, then back | P5, P7 |
| W-5 | **Machine interrupts** | Horn/steam event cuts the line; resume with a shorter form within ~300 ms of the noise ending | D2 (overlap and repair are normal) |
| W-6 | **Call and response** | Second voice answers at 0–200 ms; a late answer (≥700 ms) means trouble | D1, D2 |
| W-7 | **Signal instead of word** | In noise, a gesture replaces the line; caption shows the gesture's meaning only if it matters | D1 (visible responses faster) |
| W-8 | **The abandoned sentence** | Speaker stops mid-line when something more urgent appears (a drone, the player near the edge) | D5 (interrupting and not listening are natural) |
| W-9 | **Breath-paced lines** | While working hard, max 3–5 words per breath group; breaths audible between | D25 [INF on word count] |
| W-10 | **The late acknowledgement** | Reply comes after the task finishes, deliberately past 700 ms, to read as grudging | D2 |
| W-11 | **Two subjects** | Every work bark pairs the task with something personal | D5 |
| W-12 | **Overheard, not addressed** | Most worker lines go to other workers; the player is never required to listen | D5, D12 (no stopping for exposition) |

**Interrupt and resume data [REC]:** Naughty Dog chains NPC banter as id-linked segments, one logical line per actor [D11] [DEV]; extend that shape. Each bark gets `interruptible` (bool), `resumeLineId` (a short
restart, not a replay), and `minOverlapMs/maxOverlapMs` for pairs. If a higher-priority line or event
cuts a line, play the resume form only if the cut happened before the line's last stressed word;
otherwise drop it (Cal's §4 rule: a late bark is worse than none).

---

## 7. Synthetic-voice direction recipe

### 7.1 Pipeline (offline only)

1. **Write** the line with its direction fields (below). Text remains the source of truth.
2. **Generate** offline, several takes per line, in conversation order for pairs.
3. **Choose** in sequence, listening to the pair or scene, not the line alone [W12].
4. **Add efforts and breaths** where the action needs them (generated with audio tags, or recorded by
   a human in short sessions; exertion sessions are physically demanding and need breaks [D26]).
5. **Post**: top and tail, clean clicks, level-match across speakers [D27].
6. **Bake** the amplitude envelope and line marks (Research 4 §4.4).
7. **Label provenance** on the line: `voSource = tts:<vendor>:<voice>` or `human:<who>`, matching the
   habit Terry asked for with music (label agent-made vs Terry-made).
8. **Wire** by id through `RillLineAuthor`/`VOICE_PIPELINE.md` §4 (asset assignment, no code).

### 7.2 Direction fields per line [REC]

```
VoiceLineDirection
  speaker: LOADER | DOCKMASTER | WORKER_A | CAL | RILL
  want: "get the crate down before the crane window"     // W1
  subtext: "blames the outage on everyone"               // W2
  action_at_line: "strap release, exhale"                // W-1
  energy: 1..5          distance_to_listener_m: 0.8..15  // drives shouting / Lombard
  noise_level: quiet | yard | machine                    // drives effort and pace
  gap_before_ms: 150    overlap_ms: 0                    // W6, W-6
  stress_words: ["Other end"]                            // gesture marks, Research 4
```

### 7.3 What each vendor documents (do not mix syntaxes)

| Need | ElevenLabs (v3/v4) | Azure Speech SSML | Google Cloud TTS SSML |
|---|---|---|---|
| Pause | **No SSML break tags in v3/v4**; use ellipses, dashes and text structure. Older models: `<break time="x.xs"/>` up to 3 s; too many breaks "can cause instability" [D17, D18] | `<break time="0–20000ms"/>` or strength x-weak 250 / weak 500 / medium 750 / strong 1000 / x-strong 1250 ms; `mstts:silence` for sentence boundaries and commas [D20] | `<break time="250ms"/>` or strength x-weak…x-strong [D21] |
| Pace | Speed setting 0.7–1.2 (default 1.0); "extreme values may affect the quality" [D17] | `<prosody rate>` [D19] | `<prosody rate>`; wrap whole sentences only [D21] |
| Emotion | Audio tags in square brackets, e.g. `[whispers]`, `[sighs]`, `[exhales]`; experimental tags vary by voice; narrative context or explicit tags (tags more predictable, may be spoken aloud) [D17, D18] | `mstts:express-as style="…" styledegree="0.01–2"` (e.g. whispering, shouting, terrified); `role` for age/gender imitation [D19] | `<emphasis level>`; pitch in semitones or % [D21] |
| Multi-speaker | One voice per speaker; overlap example uses dashes and an `[overlapping]` tag [D18] | One `<voice>` per speaker | `<par>`/`<seq>` media timing (non-standard) [D21] |

### 7.4 Generic markup examples

Loader, example 12 (SSML-style, for vendors that accept SSML; illustrative, check each vendor's
supported subset first):

```xml
<speak>
  <prosody rate="110%">Grab the</prosody><break time="250ms"/>
  <!-- effort clip spliced here in post, not synthesised -->
  <prosody rate="115%" pitch="+2st">other end. Other end!</prosody>
  <break time="600ms"/>
  <prosody rate="90%" volume="-4dB">Thanks.</prosody>
</speak>
```

Same line in audio-tag style (for models that take tags, not breaks):

```
[strained] Grab the — other end. Other end! … [exhales] Thanks.
```

RILL, example 9 (processing pause, no fillers):

```xml
<speak>
  <break time="1000ms"/>That came up wrong.<break time="700ms"/>
  <prosody rate="95%">Logging it. Moving on.</prosody><break time="400ms"/>Probably.
</speak>
```

Rules [REC]: one or two breaks per line at most (instability warning [D17]); put long pauses *between*
clips in the delivery system rather than inside a generated clip where possible, so timing can be tuned
without regenerating; never let a delivery cue be spoken aloud (strip it in post if it is [D17]).

### 7.5 Things TTS does badly, and the workaround [INF]

| Weakness | Workaround |
|---|---|
| Efforts, grunts, breaths sound fake | Record a small human effort library (short sessions [D26]) or use separate generated effort clips; splice in post |
| Real overlap inside one clip | Keep each speaker's turn a separate clip; overlap in the delivery system by `overlap_ms` |
| Shouting = loud talking | Use a shouting style where offered [D19], or write the shout (short words, vowels), then judge it against Lombard traits: louder, higher pitch, longer segments [D28] |
| Same take every time | Generate 3–6 takes per bark; the bark table rotates them (N2 anti-repeat) |

**Not researched here:** commercial licence terms for synthetic voices. That is Terry's call per vendor.

---

## 8. Spatial mix rules for dialogue on Quest

These extend the audio law (`AUDIO_PRODUCTION_MASTER_PLAN.md`, summarised in `living_world/05` §1:
Voice bus ducks Music −8 dB and Ambience −4 dB; built-in panning first, Meta XR Audio as a measured
upgrade; no occlusion in v1; caption twin for important cues).

| # | Rule [REC] | Evidence |
|---|---|---|
| M1 | Spatialise every NPC line at the character's `SOCK_voice` (mouth or valve), not the root | Research 4 §5; E38 [FACT-DOC] |
| M2 | **No cone attenuation and very little spread** on dialogue; Remedy found cones made intelligibility and positioning "feel inconsistent" as heads turned | D24 [DEV] |
| M3 | Dialogue gets **less late reverb** than SFX in the same room; keep early reflections. Early reflections (<50 ms) help intelligibility; strong late reverb limits it | D29 [STUDY], E39 [FACT-DOC]. Meta XR Audio exposes a per-source `ReverbSendDb` (−60…+20 dB) separate from early reflections [D23] [FACT-DOC]. Set values by ear on device |
| M4 | **Kill the speaker's breathing loop while they talk**, restart it after a short delay | D24 [DEV] (Remedy) |
| M5 | Shouted lines are generated as shouted (Lombard traits), not gain-boosted calm reads | D28 [STUDY] |
| M6 | Radio, PA and RILL's channel: diegetic source (speaker horn, orb) and band-limited at authoring; RILL keeps playing at the orb position (`VOICE_PIPELINE.md` §2) | [INF] |
| M7 | Behind-door lines (`living_world/04` side alley) use the authored low-pass, not runtime occlusion | E43 [FACT-DOC]; master plan "no occlusion in v1" |
| M8 | NPCs talk from outside personal space (~1.2 m, `living_world/02`), so near-field effects never need special handling for them | N10, N11 [STUDY] |
| M9 | At most **two** simultaneous voiced lines near the player; crowd voices stay aggregated walla | E33 [DEV]; budget docs differ (≤8/12 voices in `QUEST_ART_AUDIO_PERFORMANCE_BUDGET.md` vs ≤24 in the master plan) — needs Terry's ruling |
| M10 | Every voiced line has its caption, ≤2 × 38 chars per card | `RILL_CAPTION_RESEARCH.md` |
| M11 | Diagnostics: `ZIPTIDE: VO_PLAY id=<line> speaker=<s> dist=<m> overlapMs=<n> interrupted=<bool>` | House log style |

Verification [REC]: stand at three distances (1.2 m, 4 m, 12 m) from the loader in the quay, with the
crane loop running, and score each test line for intelligibility with captions *off*; then turn your
head through 180° while a line plays and note any level jump (M2). Record with the headset's own
capture so the mix can be reviewed later.

---

## 9. Review checklist (run on every line or pair)

- [ ] I can write the speaker's want in four words.
- [ ] The line does not tell the listener something both already know.
- [ ] Feeling is shown by a detail or an action, not named.
- [ ] The line carries two subjects, or is short enough not to need one.
- [ ] It is addressed to someone or something specific (often not the player).
- [ ] Gaps and overlaps are set in data (default 100–250 ms; reluctance ≥700 ms; overlap ~100 ms).
- [ ] Fillers ("uh"/"um") appear only where the speaker is searching, and never for RILL.
- [ ] The line is timed to an action beat (release, strain, put-down) if the speaker is working.
- [ ] A gesture or gaze mark sits on the stressed word if the speaker is visible.
- [ ] It fits the caption limit (≤2 × 38 chars per card) or chunks cleanly.
- [ ] No canon mystery is explained; nothing characterises what Cal is; no Foundry, Architects or
      Bootstrapper talk from background characters.
- [ ] All-ages, non-lethal wording ("disable", "knock out", not "kill", "destroy" people or creatures).
- [ ] Generated in conversation order; chosen by listening to the pair in sequence.
- [ ] No more than two breaks in a generated clip; no spoken stage directions left in.
- [ ] Shouted lines sound shouted, not loud.
- [ ] Provenance labelled (`voSource`), envelope and marks baked.
- [ ] Heard in the headset at 1.2 m, 4 m and 12 m with captions off, and with a head turn.

---

## 10. Open decisions for Terry

| ID | Decision | Recommendation |
|---|---|---|
| D-D1 | Send GPT's real dock loader lines into the repo (or paste them) so they can be revised against §2 and §9 | Yes; this bible's stand-ins are only examples |
| D-D2 | TTS vendor for NPCs (ElevenLabs already planned for RILL) and licence terms | Terry's call; generate NPCs with the same vendor for a consistent pipeline |
| D-D3 | Record a small human effort library (strain, lift, exhale, cough through a respirator) rather than synthesise efforts | Yes, short sessions |
| D-D4 | Voice-cap ruling: ≤8/12 (budget doc) vs ≤24 (master plan) | Use the master plan's cap with M9's two-line dialogue limit |
| D-D5 | Allow overlapping pair barks (two clips playing at once for ~100 ms) | Yes; it is the cheapest "real talk" signal |

---

## 11. Not verified in this pass

- The actual dock loader lines (not in the repo).
- W3C SSML 1.1's break and prosody sections were not read past the status line [D22]; the vendor pages
  above are what was checked.
- No VR-specific study of dialogue reverb or HRTF intelligibility was found; M3 rests on room-acoustics
  research [D29] and Remedy's practice [D24].
- No source measured TTS "readiness" against human actors for games.
