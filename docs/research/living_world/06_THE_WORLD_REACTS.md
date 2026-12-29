# 06 · The world reacts: Toxic City before, during and after the relay

**Research section 6.** How games make actions feel consequential, and a detailed design for Toxic
City across relay restoration, built to be remembered and shown to somebody else, inside VR comfort
rules.

Labels: **[FACT-DOC] [DEV] [STUDY] [PRESS]** cite `SOURCES.md` (E-numbers unless shown); **[REC]** is
this document's recommendation. Durations and timings are [REC] starting points for headset tests.

---

## 1. What the evidence says

| Principle | Evidence |
|---|---|
| **Familiarity before change.** A change only lands in a place the player already knows; Outer Wilds' crash-first opening failed for that reason. | E52 [DEV] |
| **Problem before solution.** Lead the player to the blockage first. | E24 [DEV] |
| **Interconnected systems, many solutions.** Prey's station was an ecosystem that was "until recently, fully functional"; Outer Wilds' world is "on its own clock". | E48, E52 [DEV] |
| **Characters notice.** Far Cry 4 wanted characters to react to outposts taken and call with new work; Dishonored 2 weighs which characters you harmed, not a flat count. | E53, E54 [DEV] |
| **Visible, lasting traces.** Death Stranding's roads and bridges appear where people travelled; Kojima: seeing others' traces makes "I'm not the only one", and liked structures "will remain". | E55 [PRESS], E56 [DEV] |
| **Landmark gravity.** Breath of the Wild moved its towers to pull players outward; structures of varied visibility pull in several directions. | E49, E50 [DEV] |
| **Awe needs vastness plus a reveal.** In a VR study (n=36), scenes with vastness and an unexpected reveal raised awe; mountains strongest; an Earth-from-space view lowered physical presence. | E57 [STUDY] |
| **Peak and end.** Remembered experience tracks the most intense moment and the ending. Pain-domain research; transfer to games is inference. | E58 [STUDY] |
| **Comfort.** Predictable camera motion, brief and rare accelerations, stable frame rate; no more than three flashes in any second; limit flashing area; avoid saturated red flashes; eliminate flashing rather than warn about it. | E59–E63 [FACT-DOC] |

No fetched source measures what makes a moment *shareable*. The shareability notes in §6 are
recommendation only.

---

## 2. Canon this design must respect

- **The relay comes up wrong** (`W001_ToxicCity/README.md` §3): a handshake that "isn't local tech".
  RILL notices; Cal shrugs. In-fiction it is a containment seal; the player must not learn that here.
- **The first Ziptide is the hour's peak** (`FIRST_HOUR_DIRECTORS_CUT.md` §5, min ~45–48). The relay
  restoration (min ~39) is the city's peak, not the hour's, and it hands straight to the half #2
  reward, THE JOIN and the hangar walk. It must not outshine the gate.
- **Phase H.49** of the first-level contract: *"The world visibly changes because of the completed
  work."* This document is that requirement in detail.
- **Forge V owns how change reads**: world states (LS-1), staged events (LS-2), ambient society (LS-4),
  tide acts (LS-5), marks (LS-6). The freedom contract holds: no camera control, no locomotion taken, no
  input gated (`FORGE_V_LIVING_STAGE.md` §0).
- **Work orders** (`STORY_BIBLE_V2.md` §4): every contract can close *to spec* or *to need*; both pay,
  neither is labelled good or bad.

---

## 3. System by system: before, during, after [REC]

World states: `relay_dark` (arrival) and `relay_restored` (after), as Forge V LS-1 variants of W001.

| System | Before (`relay_dark`) | During (the cascade) | After (`relay_restored`) |
|---|---|---|---|
| **Lighting** | Low city dark; lanterns in most windows unlit; the relay mast's red fault strobe is the only red light; up-tier towers lit on their own power | Lights wake outward from the relay along the canals, street by street, then window by window (interior-mapped lit ratio rises) | Low city warm-lit; lanterns in nearly every window; the strobe becomes steady amber like the route lanterns |
| **Machinery** | Quay crane frozen mid-lift; pumps silent; tower service lift stuck | The pump thump starts first, then the crane motor | Crane finishes the lift and starts loading cycles; lift cage runs; pumps cycle |
| **Freight** | Drifting cargo pods with expired tags; skiffs tied up; manifests stamped *pending clearance* | Contract board relays click over | A cargo skiff runs a Canal One loop; pods get towed in by a worker skiff; manifests read *cleared* |
| **Doors** | Stall shutters down; the canal lock gate to the ring canal closed; booth fan off | Shutters roll up in sequence along Market Row | Ring-canal lock open (the skiff route widens); the glyph-locked arch **stays dark and shut** |
| **NPC activity** | Few people outside; workers idle near shelters; ration-crate queue with names | One `relay_restored` broadcast: people step out of doors, look up, call to each other | Shift phase "work" opens all quay and market stations; workers move between stations; the crate queue becomes real people |
| **Communications** | PA loops half a sentence; dead beacons on tower tops; contract board frozen | The PA finishes its sentence; tower beacons light one by one | PA announces berth movements (including Berth Six); new contracts appear on the board |
| **Water systems** | Pumps silent; canal water flat and stagnant, scum lines | Pumps cough and start | Faint flow and foam lines on the water (shader parameter); Forge V tide act can run |
| **Shops** | Half shuttered; filter prices chalked high | Shutters roll | Stalls open; the price is wiped and rewritten lower; a vendor bark knows who did it |
| **Enemies** | Feral maintenance drones on Market Row and the bridge | Any drones still active freeze, then drift up | Surviving drones go back to sweeping (they become the sweeper machines); why they turned stays unexplained, and their blank sender field remains |
| **Optional routes** | Lift stuck; ring canal locked | — | Lift to a rooftop lookout over Dispatch; ring canal open to the skiff with two salvage floats |
| **Soundscape** | The relay's buzz with a missing beat; muffled, thin beds; walla low and far | The five-layer startup (`05_CINEMATIC_SOUND.md` §5) spreading outward | Fuller, warmer beds; walla closer; the missing beat filled; the relay motif completes |
| **New discoveries** | — | — | Lit alley A shows the family's door open a crack; the Choir listener's chair is empty, notebook gone; the off-route lantern now has company |
| **Return visits** | — | — | Forge V LS-6 marks: the zipline height mark you left, the repaired trinket at the shrine, your name on the dock manifest board |

---

## 4. The transformation sequence (about 40 seconds) [REC]

**Setup (the 15–20 minutes before):** the player has walked the dark low city, heard the PA stutter,
read *pending clearance*, seen the shuttered stalls and the strobe. Familiarity first (E52).

**At the relay (canon ceremony):** scan → panel → part → power. The last act is physical and done by
hand: seat the part, close the panel, throw the lever (E12: no button prompts).

**The cascade, in five beats:**
1. **Held breath (0–1 s).** The clunk of the seat; everything drops quiet.
2. **Charge (1–4 s).** Capacitor whine rises; the yard's own lamps fade up over a full second.
3. **The wrong note (4–6 s).** *The canon seed lands here.* As the hum locks in, every light that has
   come on so far dims together once, slowly, and recovers, like the city blinking. RILL: *"That's not
   a maintenance handshake. That signature's older than this district."* Cal shrugs it off. Nothing
   else marks it. (One slow dim is far below flash thresholds, E62.)
4. **The spread (6–30 s).** Light, sound and motion travel outward from the relay along the canals:
   street lamps, then window lanterns house by house, then tower beacons, then the crane and the lift,
   then the PA finishing its sentence. Relay clicks are panned ahead of the light so the player turns
   toward where the next change will happen.
5. **Settle (30–40 s).** People step out and call across the canal; the relay motif completes on the
   solo instrument; the bed settles warmer. Then the contract reward and half #2 arrive (canon).

**Vantage [REC, E57]:** the relay yard sits on a rise (y ≈ 3 m in the spatial script). Open the yard's
north wall to a short overlook rail so the player can see Canal One and the Leaning Tower while the
spread runs. Nothing forces them to look; the panned sound invites it.

**Missed it?** The spread keeps going in small ways for the next few minutes (stalls opening, a skiff
leaving, the lift arriving), so a player who was facing a wall still sees the city waking on the way
back.

### Optional: the first work order choice (needs story-lane sign-off)
The bible says every contract closes *to spec* or *to need* (`STORY_BIBLE_V2.md` §4). A proposal for
W001's relay, shown as two breaker positions on the panel:
- **To spec:** route power to dispatch clearance first. The docks, crane and contract board wake first;
  the low city follows a minute later. The Dockmaster is pleased.
- **To need:** route power to the canal pumps and homes first. The lanterns and pumps wake first; the
  docks follow a minute later. A Tideborn worker remembers who did it (an NPC fact).
Both pay the same, both end in the full `relay_restored` state, and the wrong handshake happens either
way. RILL has an opinion and the game tallies whether Cal listened. **This adds a choice to the first
contract; Terry and the story lane decide whether W001 carries it.**

---

## 5. Comfort and safety rules for the sequence [REC, from E59–E63]

- The camera is never moved and nothing turns the player's head. Attention is invited with panned
  sound and the direction of the light wave.
- No light changes faster than a 0.3 s ramp; nothing flashes more than three times in any second; the
  red strobe **fades** out rather than switching; no large saturated-red flashes.
- Large moving things (crane, skiffs, lift) start slowly and stay away from the player's personal
  space; the overlook rail gives a stable near-field frame.
- The cascade must hold frame rate: lights are emissive parameters and lightmap blends prepared in
  advance, not new real-time lights or new materials loaded mid-sequence.
- Every audible cue that matters has a caption twin (`AUDIO_PRODUCTION_MASTER_PLAN.md` §5).
- Run the sequence through a photosensitivity check before shipping; Microsoft's guidance names the
  Harding test and prefers removing flashing over warnings (E63).

---

## 6. Why players will want to show somebody [REC; no source measures this]

- **One image tells it:** the same view, dark then lit. A rooftop lookout and the relay overlook give
  that frame twice.
- **It has its own sound:** the missing beat filling in, and the city answering.
- **It is short:** about 40 seconds, so a clip holds the whole thing.
- **It has a crack in it:** the city blinked. People share things they want explained.
- **It leaves traces:** marks and changed people the player can point at later (E55, E56).

---

## 7. Data contract and runtime shape (proposed)

```yaml
# RestorationCascadeDefinition — a Forge V LS-2 staged event, data only
id: w001_relay_cascade
originMarkerId: relay_node
fromState: relay_dark
toState: relay_restored
orderBy: distance_from_origin_along_canals   # authored path, not straight-line
steps:
  - { at: 0.0,  action: audio,      cue: relay_seat_clunk }
  - { at: 1.0,  action: audio,      cue: relay_charge_whine }
  - { at: 1.0,  action: lightRamp,  tag: relay_yard_lamps, seconds: 1.0 }
  - { at: 4.0,  action: globalDim,  depth: 0.35, seconds: 1.2 }      # the wrong note, one slow dim
  - { at: 4.2,  action: rillLine,   lineId: w001_relay_wrong }
  - { at: 6.0,  action: spread,     tags: [street_lamps, window_lanterns, tower_beacons], seconds: 24 }
  - { at: 8.0,  action: machine,    tag: quay_crane, start: loading_cycle }
  - { at: 14.0, action: audio,      cue: pa_finish_sentence }
  - { at: 18.0, action: broadcast,  eventId: relay_restored, radius: 200 }
  - { at: 30.0, action: music,      cue: relay_motif_complete }
  - { at: 36.0, action: setFact,    fact: city.relay_restored = true }
degradeIfPlayerLeaves: finishInstantlyOnNextLoad   # freedom contract: no soft-lock
```

```text
on relay power step complete (canon job step):
    stage w001_relay_cascade                # Forge V LS-2 runner
    on finish: WorldState.Set(W001, relay_restored)   # LS-1 resolver (story-flag owner sets the flag)
on W001 load:
    resolve world state from flags; apply LS-6 marks; NPC director reads phase + world state
log: ZIPTIDE: CASCADE id=w001_relay_cascade step=… t=…
```

Ownership follows `FORGE_V_LIVING_STAGE.md` §8: the story lane owns the flag, Forge V owns how the
change reads, the NPC system (02) reads the state. None of this changes scenes or prefabs directly.

---

## 8. Open decision: return visits

`docs/storyboard/W001_ToxicCity/STORY.md` (the older beat sheet) says Cal *does not return* once she
ships out. Forge V LS-6 and the brief both plan for return visits. If W001 can be revisited, the
`relay_restored` state, the marks and the changed cast are already designed above; if not, the changes
still pay off within the same visit (the hangar walk back to Berth Six crosses the lit city).
**Terry decides whether Toxic City is revisitable.**
