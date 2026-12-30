# First-ten-minute field test: can a new player read the world?

**What it is:** a short, repeatable observation for one location (Dispatch first). It checks five
things a capture can't: finding the way without help, noticing a working resident, seeing a hazard
in time, noticing a consequence of the relay, and remembering the way home. It complements the
visual check (`docs/production/visual_qa/VISUAL_QA_CHECK.md`); it never replaces Terry's own
headset verdict.

**Status:** recommendation. Not run yet. Times and counts are recorded, not scored against targets,
because no ZIPTIDE baseline exists. Pass bars come only after a few sessions and Terry's call.

## Rules for the observer

1. **Watch first, ask later.** For the whole ten minutes, write down what the player *does*, with a
   clock time. No questions, no hints, no pointing. Talking competes with presence, so first-time
   rounds are silent observation; think-aloud is for later usability rounds (PR #133 doc 04, as
   recommended there).
2. **Only two reasons to speak:** comfort or safety ("Do you want a break?"), and a hard stop if they
   are stuck for 2 minutes with no progress (write the time, then give the smallest nudge, and mark
   every later item for that player as "after a nudge").
3. **No spoilers.** Don't name the relay, the resident, the hazard or home before the player does.
   Don't describe what will happen.
4. **Free movement stays free.** Don't steer them back to a route, don't add waypoints for the test,
   and don't restart a section to "get it right".
5. **Neutral questions after.** Leading questions produce biased answers; don't restate what you saw,
   suggest an answer, name something they haven't named, or assume how they felt [VQ7].
6. **Young testers:** a parent's consent, comfort first, stop at the first sign of discomfort, keep it short.
   Questionnaires such as SSQ are for consenting adults only (PR #133 proposal D9). No video or photos
   of players leave the PC; notes only, no names in the repo (use T1, T2 …).

## Seated and standing variants

Run each player in one variant per session and record which. Meta's store definitions [VQ8]:

| | Seated | Standing |
|---|---|---|
| Space | Swivel chair, about 1 m clear each side | About 1 m clear all round |
| Before starting | Recenter while seated; note the rig's eye height shown in the dev panel if there is one (don't guess) | Recenter while standing; note eye height the same way |
| Watch for | Reaching for things set at standing height; turning the chair vs snap turning; leaning to see over counters | Stepping around near-field geometry; ducking; crouching to look under things |
| Visual check link | Capture the same view bookmarks at seated height (`posture: seated`) so occlusion is measured from there too | `posture: standing` |

## Before the session

- Same build for every player in a round; write the build id or commit on the sheet.
- Start position and time of day fixed. Note it.
- If a beat below isn't in the build yet, mark it **not testable** rather than improvising it.

## The five observations

Record each with the clock time from the start of the location. "Unaided" means before any nudge.

| # | Item | What to watch for (observable only) | Record |
|---|---|---|---|
| O1 | **Unaided navigation** | Picks a direction within the first minute; reaches the location's main work area; dead ends entered; long pauses (≥ 10 s still, looking around); backtracks | time to first deliberate move; time to reach the work area; count of dead ends and long pauses; nudge yes/no |
| O2 | **Recognising a working resident** | Stops or slows to look at a resident who is working; follows their hands or the object they work on; walks closer; mimics or comments on what they do. The Pilot 63 bar: puts controllers down or stands still to watch | first look time; longest single watch in seconds; walked closer yes/no; spoken comment (write the words) |
| O3 | **Hazard perception** | Notices the hazard before contact: slows, changes path, looks at it, says something | first look time; distance when they first react (rough, in steps); contact with the hazard yes/no |
| O4 | **Relay consequence** | After using the relay (or the location's main interaction), looks at the thing that changed; returns to check it; reacts out loud | time of the action; looked at the consequence within 10 s yes/no; went to it yes/no |
| O5 | **Return-home memory** | At the end (or at the next session), asked to go back to where they started or to the ship: turns the right way; route taken; hesitation | direction of the first turn (right/wrong); time to arrive; wrong turns |

## After the ten minutes: questions, in this order

Ask open questions first, specific ones last. Write answers in their words.

1. "Tell me about that place."
2. "Who did you see there?" (then, only if they mention someone) "What were they doing?"
3. "Was anything there dangerous?"
4. "Did anything change while you were there?"
5. "How would you get back to where you started?" (or ask them to point)
6. Comfort: "How do you feel?" Adults only, if Terry approves: SSQ.

Never ask "Did you notice the dockmaster sorting messages?"; that names the answer.

## Record sheet (one per player)

```
Build/commit:          Date:        Location:        Variant: seated / standing
Tester: T_    Age band: child / teen / adult    VR experience: none / some / lots
O1 first move __:__  work area __:__  dead ends __  long pauses __  nudge Y/N at __:__
O2 first look __:__  longest watch __ s  walked closer Y/N  words: "____"
O3 first look __:__  reacted at ~__ steps  contact Y/N
O4 action __:__  looked within 10 s Y/N  went to it Y/N
O5 first turn R/W  arrived __:__  wrong turns __
Comfort notes:
Answers (verbatim):
Observer notes (behaviour only, no interpretation):
```

## How results feed back

- O1 or O2 failing for two or more players points to the visual check's views: run the check on the
  arrival and station bookmarks for occlusion, one-eye and contrast findings before changing anything.
- O2's longest-watch time is the closest observable to GPT's "watch for thirty seconds" bar. Record
  it; don't turn it into a target until Terry has seen a few sessions.
- Put each round's summary (not raw notes about young testers) in a dated file next to this one, and add any
  taste calls Terry makes to the taste ledger (PR #135) when that merges.
