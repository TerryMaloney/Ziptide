# FAMILY ARENA — 2 to 4 headsets playing together (and Spike bots)

**Branch:** `claude/arena-multiplayer` (2026-12-19), built on `claude/gpt-wip-snapshot-20261219`, which is GPT's
family-night working tree exactly as it went into Terry's 2026-12-18 APK. Supersedes the "what works"
section of `docs/TWO_QUEST_SETUP.md` (A6 v1 was presence only).

## For Terry: how to play together

1. **Same build on every headset.** Plug each Quest in (or one at a time on one cable) and run:
   `powershell -ExecutionPolicy Bypass -File tools\family_quest_install.ps1 -Launch`
   It installs the newest build of this checkout on every connected, authorized headset and keeps saves.
2. **Same arena.** Everyone walks into the *same* arena (any of the five arenas, or the PvP arena).
3. **Everyone presses GO ONLINE** on the match board. The board's NET line shows
   `In room 3/4 - you are P2`. Up to four headsets. Each arena is its own room, so a kid in another arena
   never shows up as a ghost.
4. **Play.** Online is free-for-all: everyone against everyone, no bots. Each player spawns at their
   own spot and wears a coloured nameplate (P1 teal, P2 amber, P3 green, P4 magenta). The HUD lists every
   seat's score. "YOU TAGGED P3!" / "TAGGED BY P1" pops up on the HUD. First to the kill target wins,
   then a rematch starts.
5. **Leave** by pressing GO ONLINE again, or by walking out of the arena (that leaves the room too).
   Bots come back when you're offline.

If a headset says `Room full (4 max)`, someone left a fifth headset in. Different Wi-Fi networks are fine
(Photon is internet-based); every headset is pinned to the US-West region so they always meet.

## What changed (all runtime, no scene edits)

| Piece | What it does |
|---|---|
| `PvpBotSpikeVisual` | Every arena bot wears SpikeStalker v04 (the red capsule is hidden, kept as the hitbox). Clips follow the bot: Idle / Walk / Run by real speed, AimAnticipation + glow ramp during the telegraph, Discharge + Settle on fire, Hit, Stun (static net), Defeat when downed, Alert on revive. Bolts leave Spike's barrel. If the prefab is missing the bot falls back to the capsule. |
| `NetSlots` (Multiplayer, pure) | Seats P1..P4: lowest free seat, deterministic re-pick when two join at once, and the seat ↔ local-index map. Locally every headset is still combatant 0, so every weapon's "don't hit myself" filter keeps working. |
| `PhotonPvpTransport` | Rooms of 4 (Slipstream races stay 2), seats in player properties, `usw` region pin on device, status line. |
| `PvpNetSession` | Seated online rules, own spawn per seat, target-authoritative hits, kill announcements, remote shot tracers, HUD banners. One room per arena scene. |
| `RemotePvpTarget` | Hitbox + nameplate on each remote player. All PvP weapons hit it through the existing `IPvpDamageable` path. |
| `PvpFireFeed` | One line in each weapon's fire method so other headsets see the shot. |
| `PvpOnlinePresence` | Seat-keyed avatars, the held weapon drawn in the remote right hand, no sending before a seat exists. |
| HUD / director | Per-seat scoreboard; `RegisterExternalKill`; online deaths with no known attacker give no point. |

**Hit model (why scoreboards agree):** my weapon hits P3's avatar, so my headset sends `Hit(me→P3)`.
P3's headset applies it to P3's own health. If that kills, P3's headset announces `Kill(me→P3)` to the room,
and every headset (mine included) credits the same kill once. Nobody applies damage to somebody else's
health.

## Music wired in the same build (test only, licences on HOLD)

Toxic City: Neon Horizon · Sandbox: Neon Horizon take 2 · W000 Drift In: Stable Audio ship bed ·
Arenas: taiko groove (Chitinwall, Mirror Flats, Void) and cyber groove (Cistern, Tidal, PvP Arena).
See `docs/audio/AUDIO_WORKFLOW.md` and the licence ledger entries `suno-neon-horizon`, `stable-audio-open-cues`.

## Proof so far (2026-12-19)

- Compiles in Unity 6000.2.9f1 (batch). EditMode `NetSlotsTests` + `PvpNetTests` pass.
- PlayMode `FamilyArenaTests`: a bot wears Spike with only its capsule collider, and the Spike AI is
  stripped. A three-seat room seen from P2: hit out, death announced once and credited to P1, a remote kill
  credited to P3 and not re-sent, my tag counted, banners shown, shots sent and drawn.
  `ArenaPanelTests` still passes.
- **Not yet proven:** APK on device, two or more real headsets in one room, Photon latency, comfort.
  First family session = the real test. Watch logcat for `ZIPTIDE: NET_SEAT`, `NET_SEATED`,
  `NET_HIT_SENT`, `NET_HIT_TAKEN`, `NET_KILL`, `PVP_BOT_SPIKE`.

## Next (not built)

- **Co-op vs Spike bots online** (everyone vs the bots; Horde together). This needs host-run bots
  replicated to the others: bot pose/state messages, bots targeting any player, and hits on bots sent to
  the host.
- Voice chat, a room-code picker (today: one room per arena), and held-weapon models instead of blocks.
