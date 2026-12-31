# Level 1: three things to look at on the road to the relay

Found on 2026-12-31 while checking the PR 140 candidates. **On paper only:** worldspec and builder code at `main` `cceb567`,
plus the committed `ToxicCity.unity`, which is an older bake with an older layout. Not run in Unity. Nothing was changed.
Numbers: `docs/production/replay_forge/results/walk.json`.

## 1. The required zipline may pull the player below ground

`FH_USE_JOB_ZIPLINE` is a required *tutorial* beat; the job itself can be finished without the ride (see [05](05_FIRST_HOUR_ORDER.md)). The line runs from the Plaza at 2.2 m to CanalRow at 1.0 m, 42 m long.

- The cable sags by 4% of its length: 1.7 m here. A comment calls the sag visual only, but `PlaceHandle` puts the
  *handle* on the sagged cable, and the rig moves by the handle's delta (`ZiplineRuntime.cs:139`, `:214-217`).
- So a player who starts with feet at 0 is carried to **2.35 m below** the plaza floor, and finishes **1.2 m below** it.
- **Unknown:** whether the character controller pushes the player back up. The global fall net only acts 60 m down.
- The handle also hangs at 1.9 m, where the raised walkway's solid slab starts at 2.0 m.

**Idea for the fix:** keep the handle on the straight line, sag only the drawn cable, and hang both ends at the same height.
In the model the feet then stay at 0. Moving the start clear of the walkway is still needed.

## 2. The direct bridge may miss the relay room's door

The Dispatch to CanalRow bridge has waist-high solid railings from one district's centre to the other's. The relay room sits on
CanalRow's centre, so the railings run through its walls. A player on the bridge ends in the building's corner, with the door
on the other side of a railing.

| Dispatch to the relay | On streets and pads | Across any solid ground |
|---|---|---|
| Railings as built | 186 to 187 m | about 69 m |
| Railings stop where district ground begins | 57 m | 57 m |

The relay is **not cut off**. The Colonnade approach works (49 m), and that is the lantern route's way in. The lantern route
goes *home* over this bridge, so the return walk is the one at risk (67 m across open ground instead of 55 m).
The Quay bridge has a milder version: a crane mast leaves a 0.35 m squeeze beside it.

Not modelled: building facades, props, climbing, grappling or the zipline. The first version of this check
let the walker step through railings; the grid is now finer than the thinnest railing, and a test keeps it so.

## 3. A raised walkway runs into the relay room

`ElevatedWalkway_Plaza_CanalRow` is 5 m wide, solid, and 2 to 3 m up. It ends at the middle of the relay room, over the relay's approach.

**The older bake shows the same thing.** Its walkway is solid, spans 2.0 to 3.0 m, and overlaps the room's floor area. The bridge
railings enter the room there too. The builder behaves this way; the current layout still needs a look. The connection builds no stairs of its own.

**Idea for both 2 and 3:** end railings and raised decks at the edge of a district's ground, not at its centre.

## 4. The expedition outside the wall: not blocked, one small thing to look at

Checked because the job needs it (`results/flats.json`):

- **Open.** The seeded beached wrecks land 225 m from the site and 53 m from the breach. The model reproduces .NET's seeded
  random numbers and matches known values.
- **Nothing is buried.** The first run said artifact half B was inside the hull. That was wrong: the game lifts every pickup by 0.9 m.
- **Look at it:** half B floats just above the skiff's deck, 2.6 m above the mud and 2.4 m from the cage it is meant to be in.
  A short or seated player on the ground cannot touch it. They would need the ray, or to walk up the hull from its low end.
- The code comment says the skiff went nose-down; the numbers put the nose up. Looks only.
