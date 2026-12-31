# RILL's teaching lines: do they point at the right thing?

2026-12-31. Read from the authoring code on `main` `cceb567`. **Not run in Unity or on a headset.** Nothing was changed.
Numbers: `docs/production/replay_forge/results/hints.json`. Rerun: `python3 tools/replay_forge_check.py run hints`.

A line plays once, 8 to 15 seconds after its step begins, and never again on that save. So a misleading line has no second chance.

| Line | What it says | What the step needs | Problem |
|---|---|---|---|
| Grab | "Your **papers** are on the **bunk**" | The orange box labelled BUNK KEEPSAKE | Taking the papers (the guild manifest) does not finish the step. The papers are 5.0 m from the bunk. The keepsake hangs in the air 6.2 m from it |
| Holster | "Put **it** on your hip" | A tool from the ship's rack | "It" sounds like the thing just grabbed. The keepsake can't be holstered |
| Punch it | "Coupler is **green**" | Launch from the ship | Plays 12 s after picking a destination, without checking the coupler. If it isn't repaired, the button says COUPLER OFFLINE |
| Scan | "Scan **it**" | A scan that reaches the broken relay | Plays 10 s after taking the job at the kiosk. The relay is 50.9 m away and a scan reaches 30 m. A scan that finds nothing still costs a 60 s wait |
| Shoot | "**That** target" | The practice target | The step starts at the relay. The target is 45.9 m back, by the arrival point |

The other ten lines were read and no mismatch was found in their wording. Whether players understand them needs people.

## Why the keepsake is not on the bunk

`FirstHourSurfaceAuthor.cs` looks for an object called `Bunk`. `CityBuilder.cs` names it `Landmark_Bunk`. The search fails and the keepsake
goes to its fallback spot.

**Don't fix only the name.** The bunk is a solid block 2.5 m tall, so the keepsake would move to 2.59 m, out of reach for most players.

## Suggested fixes, smallest first

A patch for points 1 and 3 is in `docs/handoffs/for_gpt/patches/`. It rewords the scan and coupler lines, so point 2 can wait.

1. Reword four lines in `RillLineAuthor.cs`. Suggested wording is in the GPT handoff; Terry decides RILL's voice.
2. Hold the scan line until the relay is in scan range, and the coupler line until the coupler is repaired.
3. Set the keepsake on a low surface by the bunk, at about 0.9 m.

## Check on the headset

- After the grab line, does the player reach for the box or go looking for papers?
- After the holster line, does the player try to holster the box?
- How many players scan straight after the line, at the kiosk, and then wait out the 60 s?
