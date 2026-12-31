"""The Mimic Vault as an optional, non-lethal encounter.

Two halves: a pure state machine explored exhaustively (every reachable state, not a sample), and
timed runs that reuse the pull targeting. The canon line it follows: each face has a latch, dealt
with in the right ORDER; pure disable-logic; no threat spikes. It cannot hurt or move the player.
"""
import random
from collections import deque, namedtuple

from . import pull

# phase: asleep | closed | tell | scoot | show | open     relay: before | active | done
S = namedtuple("S", "phase latch wrong relay receipt paid")
START = S("asleep", 0, 0, "before", False, 0)
ACTIONS = ("touch", "wait", "right", "wrong", "walk_away", "claim", "claim_twice", "reload",
           "relay_start", "relay_finish")
RULES = ("sleep_in_relay", "receipt", "retry", "bare_hands")


def step(s, a, broken=()):
    """Next state. An action that means nothing in this state returns the state unchanged."""
    awake = s.relay == "done" or "sleep_in_relay" in broken
    if a == "relay_start":
        n = s._replace(relay="active")
        return n if "sleep_in_relay" in broken else n._replace(phase="asleep", latch=0, wrong=0)
    if a == "relay_finish":
        return s._replace(relay="done", phase="closed" if s.phase == "asleep" else s.phase) if s.relay == "active" else s
    if a == "reload":       # leaving or reloading forgets the encounter, never the receipt
        return s._replace(phase="closed" if awake else "asleep", latch=0, wrong=0)
    if s.phase == "asleep" or not awake:
        return s
    if a == "touch" and s.phase == "closed":
        return s._replace(phase="tell")
    if a == "walk_away" and s.phase in ("tell", "scoot", "show"):
        return s._replace(phase="closed")       # keeps its latches: coming back resumes
    if a == "wait":
        return s._replace(phase={"tell": "scoot", "scoot": "show", "show": "tell"}.get(s.phase, s.phase))
    if s.phase == "show":
        if a == "right":
            if "bare_hands" in broken:          # mutant: needs an ability this player does not have
                return s
            return s._replace(latch=s.latch + 1, wrong=0, phase="open" if s.latch == 2 else "tell")
        if a == "wrong":
            if "retry" in broken and s.wrong == 2:
                return s._replace(phase="asleep")
            return s._replace(wrong=min(2, s.wrong + 1), phase="tell")
    if a in ("claim", "claim_twice") and s.phase == "open":
        paid = s.paid
        for _ in range(2 if a == "claim_twice" else 1):
            if not s.receipt or "receipt" in broken:
                paid += 1
                s = s._replace(receipt=True)    # receipt and payment are one save, so never one alone
        return s._replace(paid=min(3, paid), phase="closed", latch=0, wrong=0)
    return s


def explore(broken=()):
    """Every reachable state, and the list of promises it breaks."""
    seen, todo, back = {START}, deque([START]), {}
    while todo:
        s = todo.popleft()
        for a in ACTIONS:
            n = step(s, a, broken)
            back.setdefault(n, set()).add(s)
            if n not in seen:
                seen.add(n)
                todo.append(n)

    def can_reach(goal, using):
        good = {s for s in seen if goal(s)}
        grew = True
        while grew:
            grew = False
            for s in seen - good:
                if any(step(s, a, broken) in good for a in using):
                    good.add(s)
                    grew = True
        return good

    bad = []
    if any(step(s, "relay_start", broken).relay != "active" for s in seen):
        bad.append("relay_blocked")
    if any(s.relay == "active" and s.phase != "asleep" for s in seen):
        bad.append("awake_during_relay_climax")
    if any(s.paid > 1 for s in seen):
        bad.append("paid_more_than_once")
    if any(s.receipt != (s.paid > 0) for s in seen):
        bad.append("receipt_and_payment_disagree")
    play = ("touch", "wait", "right", "wrong", "claim")         # no reload, no relay, no ability
    awake = {s for s in seen if s.relay == "done"}
    if awake - can_reach(lambda s: s.phase == "open", play):
        bad.append("softlock_cannot_open")
    if awake - can_reach(lambda s: s.phase == "closed", ("walk_away", "claim")):
        bad.append("cannot_leave")
    if any(step(s, a, broken).phase == "open" and s.phase != "open" and not (a == "right" and s.latch == 2)
           for s in seen for a in ACTIONS):
        bad.append("opened_without_the_latches")
    return dict(states=len(seen), problems=bad)


# -- timed runs ------------------------------------------------------------------------------------
TIMING = dict(tell=0.6, scoot=0.8, show=2.6)
SEE = {"small": 0.70, "teen": 0.90, "adult": 0.90}      # ASSUMED chance of reading the twitch at once
SHELL, LATCH_GAP = 0.45, 0.24


def run(seed, who_index, timing=None, limit=60.0):
    tm, who = dict(TIMING, **(timing or {})), pull.ORDER[who_index]
    r, pl = random.Random("vault/%d/%d" % (seed, who_index)), pull.PLAYERS[who]
    tune, t, latch, wrong, late, shows, tries = pull.TUNING, 0.0, 0, 0, 0, 0, 0
    x, z, near, hits, opened_early = 0.0, 2.4, 9.0, 0, False
    while latch < 3 and t < limit:
        t += tm["tell"] + tm["scoot"]
        # It only ever scoots sideways or away; the closest it may be is where it started.
        x = max(-1.1, min(1.1, x + r.choice((-1, 1)) * r.uniform(.4, .8)))
        z = min(3.2, max(2.4, z + r.uniform(-.2, .4)))
        near = min(near, z - SHELL)
        shows += 1
        w = pull.World(tune)
        w.solids["floor"] = pull.FLOOR
        w.solids["shell"] = ((x - SHELL, 0.5, z - SHELL + .1), (x + SHELL, 1.4, z + SHELL))
        w.hand_pos["R"] = (0.16, pl["shoulder"] - 0.12, 0.30)
        for i in range(3):
            w.items.append(pull.Item("L%d" % i, (x + (i - 1) * LATCH_GAP, 0.95, z - SHELL + .1 - .061), 0.06))
        loot = pull.Item("loot", (x, 0.95, z + .1), 0.05)
        w.items.append(loot)
        if w.start_pull("R", loot) != "blocked":        # reach through the closed door: must fail
            opened_early = True
        sees = r.random() < (0.98 if tries >= 2 else SEE[who])      # after two wrong it glows plainly
        want = "L%d" % (latch if sees else r.randrange(3))
        frames = int(tm["show"] * pull.HZ)
        aimer, sticky, hist, good, shot = pull.Aimer(pl, tune, r, frames), {}, [], 0.0, None
        for f in range(frames):
            w.step()
            d = aimer.look(w.hand_pos["R"], w.by_id(want).pos, w.t, False)
            hist.append(pull.choose_cone(w, w.hand_pos["R"], d, sticky))
            good = good + pull.DT if hist[-1] == want else 0.0
            if w.t > pl["react"] and good >= pl["react"] * .6:
                shot = hist[max(0, len(hist) - 1 - int(tune["lookback"] * pull.HZ))]
                break
        t += w.t
        if shot is None:
            late += 1
        elif shot == "L%d" % latch:
            latch, tries = latch + 1, 0
        else:
            wrong, tries = wrong + 1, tries + 1
    return dict(who=who, seed=seed, opened=latch == 3, seconds=round(t, 1), shows=shows, wrong=wrong,
                late=late, closest=round(near, 2), playerHits=hits, lootThroughDoor=opened_early)


def _run(a):
    return run(*a)


def report(n=150):
    from multiprocessing import Pool
    sweeps = [("as designed", {}), ("show 1.0 s", {"show": 1.0}), ("show 0.6 s", {"show": 0.6})]
    jobs = [(s, w, tm) for _, tm in sweeps for w in range(3) for s in range(n)]
    with Pool() as p:
        rows = p.map(_run, jobs, chunksize=8)
    out, at = {"machine": explore(), "mutants": {b: explore((b,)) for b in RULES}, "runs": [], "rows": rows[:3 * n]}, 0
    for label, _ in sweeps:
        for who in pull.ORDER:
            x, at = rows[at:at + n], at + n
            secs = sorted(r["seconds"] for r in x)
            out["runs"].append(dict(timing=label, who=who, n=n, openedPct=round(100 * sum(r["opened"] for r in x) / n),
                                    medianSeconds=secs[n // 2], p90Seconds=secs[int(.9 * n)],
                                    wrongPerRun=round(sum(r["wrong"] for r in x) / n, 2),
                                    tooLatePerRun=round(sum(r["late"] for r in x) / n, 2),
                                    closestMetres=min(r["closest"] for r in x),
                                    lootThroughDoor=sum(r["lootThroughDoor"] for r in x)))
    return out
