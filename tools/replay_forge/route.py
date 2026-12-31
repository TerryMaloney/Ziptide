"""The 60-90 second salvage route: a small state machine plus runs composed from pull trials.

Rules it keeps: no grants, no saves, no ability needed beyond the pull, the clock is optional and
can be switched off mid-run, restart is one action from any state, and the player never moves.
"""
import random

from . import pull

WAVES = (("standing", 9), ("shutter", 8), ("crossing", 7))   # calm shelf, timing, moving clutter
PIECES = sum(n for _, n in WAVES)
CLOCK = 90.0
TELL = 2.0          # each wave announces itself before anything moves
RETURN_AFTER = 3.0  # a route prop that leaves the bay comes back; ONLY route props ever do this
STOW = {"small": 1.9, "teen": 1.3, "adult": 1.3}    # ASSUMED seconds from caught to in the bin


class Route:
    """States: ready -> running -> done. The first pull starts the clock, so there is no start button."""

    def __init__(self, broken=()):
        self.broken = set(broken)
        self.timed, self.best = True, {}        # best lives in this object and dies with it
        self.own_item, self.wallet, self.saves = "holster", 0, 0
        self.restart()

    def restart(self):
        if "restart_clock" not in self.broken or not hasattr(self, "clock"):
            self.clock = 0.0
        self.state, self.hand = "ready", None
        self.where, self.away = {i: "rack" for i in range(PIECES)}, {}

    def binned(self):
        return sum(v == "bin" for v in self.where.values())

    def wave(self):
        n, done = 0, self.binned()
        for i, (_, k) in enumerate(WAVES):
            n += k
            if done < n:
                return i
        return len(WAVES) - 1

    def set_timed(self, on):
        self.timed = on

    def tick(self, dt):
        for p in [p for p, t in self.away.items() if t <= dt]:
            del self.away[p]
            if "lose_away" not in self.broken:
                self.where[p] = "rack"
        for p in self.away:
            self.away[p] -= dt
        if self.state == "running":
            self.clock += dt
            if self.timed and self.clock >= CLOCK:
                self.clock = CLOCK
                self._finish()

    def pull(self, p):
        if self.state == "done" or self.hand is not None or self.where[p] not in ("rack", "floor"):
            return False
        self.state, self.where[p], self.hand = "running", "hand", p
        return True

    def drop(self, out_of_bay=False):
        if self.hand is None:
            return
        self.where[self.hand] = "away" if out_of_bay else "floor"
        if out_of_bay:
            self.away[self.hand] = RETURN_AFTER
        self.hand = None

    def stow(self):
        if self.hand is None or self.state != "running":
            return
        self.where[self.hand], self.hand = "bin", None
        if self.binned() == PIECES:
            self._finish()

    def _finish(self):
        self.state = "done"
        if self.hand is not None:
            self.where[self.hand], self.hand = "floor", None
        key = "timed" if self.timed else "untimed"
        score = (self.binned(), -round(self.clock, 1))
        self.best[key] = max(score, self.best.get(key, score))
        if "save_score" in self.broken:
            self.saves += 1

    def problems(self):
        bad = []
        if len(self.where) != PIECES or sum(v == "hand" for v in self.where.values()) != (self.hand is not None):
            bad.append("pieces_not_conserved")
        if self.own_item != "holster" or self.wallet or self.saves:
            bad.append("touched_player_property")
        if any(v == "away" and p not in self.away for p, v in self.where.items()):
            bad.append("piece_stuck")
        return bad


def fuzz_one(seed, broken=(), steps=250):
    r, x = random.Random(seed), Route(broken)
    for i in range(steps):
        a = r.choice(("pull", "pull", "pull", "stow", "stow", "drop", "throw", "tick", "tick", "long", "mode", "restart"))
        if a == "pull": x.pull(r.randrange(PIECES))
        elif a == "stow": x.stow()
        elif a == "drop": x.drop()
        elif a == "throw": x.drop(True)
        elif a == "tick": x.tick(r.uniform(.1, 2))
        elif a == "long": x.tick(r.uniform(2, 12))
        elif a == "mode": x.set_timed(r.random() < .5)
        else:
            x.restart()
            if x.state != "ready" or x.clock or x.hand is not None or set(x.where.values()) != {"rack"}:
                return dict(seed=seed, at=i, problem=["restart_not_clean"])
        if x.problems():
            return dict(seed=seed, at=i, problem=x.problems())
    # From wherever this ended, an untimed player can always finish without restarting (unless done).
    if x.state != "done":
        x.set_timed(False)
        x.stow()
        x.tick(RETURN_AFTER + 1)
        for p in range(PIECES):
            if x.state != "done" and x.pull(p):
                x.stow()
        if x.state != "done":
            return dict(seed=seed, at=steps, problem=["softlock"])
    return None


def play(seed, who_index, method="cone", timed=True, tuning=None):
    """One full run. Each piece's time comes from a real pull trial in that wave's scenario."""
    who = pull.ORDER[who_index]
    x, r = Route(), random.Random("route/%d/%d" % (seed, who_index))
    x.set_timed(timed)
    piece, skipped = 0, 0
    for wi, (scen, n) in enumerate(WAVES):
        if wi:
            x.tick(TELL)
        for _ in range(n):
            if x.state == "done":
                break
            for _try in range(4):
                # pull.build picks the player from seed % 3, so keep that residue.
                t = pull.trial(method, scen, 3 * r.randrange(100000) + who_index, tuning)
                if not t["possible"]:
                    continue            # authored route: every piece must have a clear path
                spent = t["time"] if t["held"] else 12.0
                x.pull(piece)
                x.tick(spent)
                if t["held"]:
                    x.tick(max(0.4, r.gauss(STOW[who], 0.25)))
                    x.stow()
                    break
                x.drop()
            else:
                skipped += 1
            piece += 1
    return dict(who=who, seed=seed, method=method, timed=timed, binned=x.binned(), seconds=round(x.clock, 1),
                finished=x.binned() == PIECES, state=x.state, problems=x.problems())


def _play(a):
    return play(*a)


def report(n=30, fuzz_n=1000):
    from multiprocessing import Pool
    jobs = [(s, w, m, t, {"hold_to_catch": True}) for m in ("ray", "cone") for t in (True, False)
            for w in range(3) for s in range(n if m == "cone" else n // 2) if not (m == "ray" and not t)]
    with Pool() as p:
        rows = p.map(_play, jobs, chunksize=4)
    out = {"runs": [], "rows": rows}
    for m in ("ray", "cone"):
        for t in (True, False):
            for who in pull.ORDER:
                x = [r for r in rows if (r["method"], r["timed"], r["who"]) == (m, t, who)]
                if x:
                    secs = sorted(r["seconds"] for r in x)
                    out["runs"].append(dict(method=m, timed=t, who=who, n=len(x),
                                            finishedPct=round(100 * sum(r["finished"] for r in x) / len(x)),
                                            medianBinned=sorted(r["binned"] for r in x)[len(x) // 2], of=PIECES,
                                            medianSeconds=secs[len(x) // 2], minSeconds=secs[0], maxSeconds=secs[-1]))
    bad = [f for f in map(fuzz_one, range(fuzz_n)) if f]
    out["fuzz"] = dict(seeds=fuzz_n, failures=len(bad), examples=bad[:3])
    out["mutants"] = {b: sum(fuzz_one(s, (b,)) is not None for s in range(200))
                      for b in ("lose_away", "restart_clock", "save_score")}
    return out
