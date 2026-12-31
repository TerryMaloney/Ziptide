"""Can the first-hour tutorial stall if the player does things in a different order?

Explores every order of player actions against the shipped beat list. The tutorial core accepts
only the current beat's signal and drops the rest, so what matters is which signals can fire again:
some repeat freely, some fire once per scene visit, one fires once per save.

A stall here means the TUTORIAL stops advancing (RILL's later teaching lines and beat flags).
The job, travel and the rest of the game keep working. Timing, distance and hints are not modelled.
"""
import json
from collections import deque

SHIP, CITY = "W000", "W001"
SKIP = 2                      # boot and New Game are done before the player can act
VARIANTS = {
    "main": dict(pr119=False, bank=None, fixed_done=False),
    "pr119": dict(pr119=True, bank=None, fixed_done=False),
    "pr119_remember_everything": dict(pr119=True, bank="all", fixed_done=False),
    "pr119_remember_own_world": dict(pr119=True, bank="own_world", fixed_done=False),
    "pr119_remember_own_world_and_repaired_counts_as_scanned": dict(pr119=True, bank="own_world", fixed_done=True),
    "pr119_read_existing_state": dict(pr119=True, bank=None, fixed_done=True, read_state=True),
}
# Signals worth remembering: physical things the player did that cannot simply be done again.
ONE_SHOT = ("NAMED_BUNK_OBJECT_GRABBED", "ITEM_HOLSTERED", "FIRST_JOB_ACCEPTED", "FIRST_MACHINE_ACCESS_OPENED",
            "FIRST_REPAIR_PART_SEATED", "FIRST_MACHINE_POWERED", "FIRST_JOB_REWARD_ROUTED")
REPAIR = ONE_SHOT[3:6]


def beats(root):
    doc = json.loads((root / "docs/first_hour/first_hour_beats.json").read_text(encoding="utf-8"))
    out = [(b["id"], b["completionSignal"]["id"], b["world"]) for b in doc["beats"] if b["required"]]
    for i, b in enumerate(doc["beats"]):
        if not b["required"] or b["prerequisites"] != ([doc["beats"][i - 1]["id"]] if i else []):
            raise ValueError("the beat list is no longer one straight chain; this model assumes it is")
    return out


class Game:
    """State: (beat, world, bunk, accepted, repair 0-3, observed, paid | holstered, coupler, city done | bank)
    The first group after `world` resets on every scene load; the second lasts for the save."""

    def __init__(self, beat_list, pr119, bank, fixed_done, read_state=False):
        self.signals = [s for _, s, _ in beat_list]
        self.ids = [i for i, _, _ in beat_list]
        self.pr119, self.bank, self.fixed_done, self.read_state = pr119, bank, fixed_done, read_state
        self.start = (SKIP, SHIP, 0, 0, 0, 0, 0, 0, 0, 0, frozenset())
        self.end = len(self.signals)

    def _feed(self, s, *signals):
        beat, world, bunk, acc, rep, obs, paid, hol, coup, done, bank = s
        for sig in signals:
            if beat < self.end and self.signals[beat] == sig:
                beat += 1
            elif self.bank and sig in ONE_SHOT and self.signals.index(sig) > beat:
                own = sig in ONE_SHOT[:2] or world == CITY
                if self.bank == "all" or own:
                    bank = bank | {sig}
            while beat < self.end:
                now = self.signals[beat]
                # Facts the game already holds: two saved flags, and the machine and keepsake in this scene.
                known = {"ITEM_HOLSTERED": hol, "NAMED_BUNK_OBJECT_GRABBED": bunk, "FIRST_JOB_REWARD_ROUTED": done,
                         REPAIR[0]: world == CITY and rep >= 1, REPAIR[1]: world == CITY and rep >= 2,
                         REPAIR[2]: world == CITY and rep >= 3}
                if self.read_state and known.get(now):
                    pass
                elif now in bank:
                    bank = bank - {now}
                elif not (now == "FIRST_MACHINE_FAULT_SCANNED" and self.fixed_done and world == CITY and rep == 3):
                    break
                beat += 1
        return (beat, world, bunk, acc, rep, obs, paid, hol, coup, done, bank)

    def moves(self, s):
        beat, world, bunk, acc, rep, obs, paid, hol, coup, done, bank = s
        now = self.signals[beat] if beat < self.end else None
        put = lambda **k: tuple({**dict(zip(NAMES, s)), **k}[n] for n in NAMES)
        out = []
        if not hol:
            out.append(("holster a tool", self._feed(put(hol=1), "ITEM_HOLSTERED")))
        if now in ("PLAYER_LOOKED_AT_RILL", "PLAYER_MOVED_SAFE_DISTANCE", "W001_ARRIVAL_ORIENTATION_COMPLETE") \
                and (world == CITY) == now.startswith("W001"):
            out.append(("look around / move", self._feed(s, now)))           # only measured when asked
        fresh = dict(bunk=0, acc=0, rep=0, obs=0, paid=0)
        if world == SHIP:
            out.append(("choose a comfort preset", self._feed(s, "COMFORT_PRESET_CONFIRMED")))
            out.append(("choose the city at the helm", self._feed(s, "HELM_FIRST_DESTINATION_SELECTED")))
            if not bunk:
                out.append(("grab the bunk keepsake", self._feed(put(bunk=1), "NAMED_BUNK_OBJECT_GRABBED")))
            if not coup:
                out.append(("do the ship's own repair job", self._feed(
                    put(coup=1), "FIRST_JOB_ACCEPTED", *REPAIR, "FIRST_JOB_REWARD_ROUTED")))
            if done and now == "FIRST_HOUR_PAYOFF_OBSERVED":
                out.append(("see the changed ship", self._feed(s, now)))
            out.append(("fly to the city", self._feed(put(world=CITY, **fresh), "TRAVEL_W000_TO_W001_COMPLETE")))
            return out
        out.append(("shoot a target", self._feed(s, "FIRST_PRACTICE_TARGET_HIT")))
        out.append(("disable the creature", self._feed(s, "SIGNATURE_CREATURE_REDIRECTED_OR_DISABLED")))
        out.append(("ride the zipline", self._feed(s, "FIRST_JOB_ZIPLINE_USED")))
        if rep < 3:
            out.append(("scan the machine", self._feed(s, "FIRST_MACHINE_FAULT_SCANNED")))
            out.append((("open the panel", "seat the part", "press power")[rep], self._feed(put(rep=rep + 1), REPAIR[rep])))
        if self.pr119:
            if now == "SIGNATURE_CREATURE_OBSERVED":
                out.append(("watch the creature", self._feed(s, now)))
            if acc and now == "FIRST_JOB_ACCEPTED":
                out.append(("(job already accepted)", self._feed(s, now)))
        elif not obs:
            out.append(("watch the creature", self._feed(put(obs=1), "SIGNATURE_CREATURE_OBSERVED")))
        if not acc:
            out.append(("accept the job", self._feed(put(acc=1), "FIRST_JOB_ACCEPTED")))
        if acc and rep == 3 and not paid:
            out.append(("finish the job", self._feed(put(paid=1, done=1), "FIRST_JOB_REWARD_ROUTED")))
        out.append(("fly home", self._feed(put(world=SHIP, **fresh), "TRAVEL_W001_TO_W000_COMPLETE")))
        return out


NAMES = ("beat", "world", "bunk", "acc", "rep", "obs", "paid", "hol", "coup", "done", "bank")


def explore(game, starts=None):
    """All reachable states, the shortest way to each, and how each can still advance."""
    starts = starts or [game.start]
    how, queue, edges = {s: None for s in starts}, deque(starts), {}
    while queue:
        s = queue.popleft()
        edges[s] = game.moves(s)
        for name, t in edges[s]:
            if t not in how:
                how[t] = (s, name)
                queue.append(t)
    back, home = {}, {}
    for s, outs in edges.items():
        for name, t in outs:
            back.setdefault(t, []).append(s)
    can, queue = {s for s in edges if s[0] == game.end}, deque(s for s in edges if s[0] == game.end)
    while queue:
        for s in back.get(queue.popleft(), ()):
            if s not in can:
                can.add(s)
                queue.append(s)
    return how, edges, can


def path(how, s):
    out = []
    while how[s]:
        s, name = how[s]
        out.append(name)
    return out[::-1]


def needs_replay(game, edges, s):
    """The beat's own world, but nothing the player can do there finishes the beat without leaving."""
    seen, queue = {s}, deque([s])
    while queue:
        for name, t in edges[queue.popleft()]:
            if t[0] > s[0]:
                return False
            if t[1] == s[1] and not name.startswith("fly") and t not in seen:
                seen.add(t)
                queue.append(t)
    return True


def rescue(bl, old="main", new="pr119_read_existing_state"):
    """Take every tutorial that is stuck for good under `old`, load that save aboard the ship under `new`: can it finish?"""
    how, _, can = explore(Game(bl, **VARIANTS[old]))
    end = len(bl)
    # A load keeps the beat, the holster flag, the coupler and the city-done flag. The rest starts again.
    stuck = sorted({(s[0], SHIP, 0, 0, 0, 0, 0, *s[7:10], frozenset()) for s in how if s[0] < end and s not in can})
    _, _, ok = explore(Game(bl, **VARIANTS[new]), stuck)
    return dict(stuckStates=sum(s[0] < end and s not in can for s in how), differentSaves=len(stuck),
                canFinishAfterUpdate=sum(s in ok for s in stuck))


def report(root):
    bl = beats(root)
    out = {}
    for name, cfg in VARIANTS.items():
        g = Game(bl, **cfg)
        how, edges, can = explore(g)
        dead, replay, wrong = {}, {}, {}
        for s in how:                              # breadth-first, so the first hit is the shortest
            if s[0] >= g.end:
                continue
            beat, world = g.ids[s[0]], bl[s[0]][2]
            if s not in can:
                dead.setdefault(beat, path(how, s))
            elif s[1] == CITY and s[0] >= g.ids.index("FH_ACCEPT_FIRST_JOB") and s[0] <= g.ids.index("FH_FIRST_JOB_REWARD") \
                    or s[1] == SHIP and s[0] <= g.ids.index("FH_INTERACT_HELM"):
                if needs_replay(g, edges, s):
                    replay.setdefault(beat, path(how, s))
            for act, t in edges[s]:
                if act == "do the ship's own repair job" and t[10] - s[10]:
                    wrong["ship job remembered as city work"] = sorted(t[10] - s[10])
        out[name] = dict(states=len(how), cannotEverFinish=dead, mustLeaveAndRedo=replay, creditedWrongly=wrong,
                         finishable=any(s[0] == g.end for s in how))
    return dict(about="Every order of player actions against the first-hour beat list. A stall stops the tutorial, not the game.",
                variants=out, rescue=rescue(bl), boardFollower={n: follower(bl, c) for n, c in VARIANTS.items()})


FOLLOWER = ("look around / move", "choose a comfort preset", "look around / move", "grab the bunk keepsake", "holster a tool",
            "choose the city at the helm", "fly to the city", "look around / move", "accept the job", "shoot a target",
            "open the panel", "seat the part", "press power", "finish the job", "fly home")


def follower(bl, cfg, acts=FOLLOWER):
    """A player who does the opening properly, then only what the city job's objective board asks."""
    g = Game(bl, **cfg)
    s = g.start
    for a in acts:
        s = dict(g.moves(s))[a]
    return "complete" if s[0] == g.end else g.ids[s[0]]
