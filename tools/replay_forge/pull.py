"""Pull-and-catch: a deterministic 72 Hz model comparing two ways to choose the target.

  ray   the first thing a thin ray hits at the frame the trigger is pressed
  cone  the best visible prop inside a small cone, with a sticky highlight, read a moment BEFORE
        the press so the wobble of pressing cannot move the choice

Everything after the choice (path, walls, ownership, catching, dropping) is the same code for both,
so a difference in results comes from targeting alone. Same seed = same player, props and noise.

PLAYERS are ASSUMPTIONS chosen to be plausible and to differ. They are not measurements of people.
The one exception is the small player's 0.46 m reach: Snyder 1977 gives a 5th percentile frontal grip
reach of 46.2 cm (mean 50.7) at ages 6.5 to 7.5. Shoulder, tremor, bias and timing stay assumptions.
"""
import math
import random

HZ = 72
DT = 1.0 / HZ
EPS = 1e-4
RANGE = 5.0
NEAR = 0.30             # closer than this you just pick it up; the pull ignores it

# eye/shoulder in metres standing; reach; tremor and aim bias in degrees; times in seconds.
PLAYERS = {
    "small": dict(shoulder=0.92, reach=0.46, tremor=1.3, bias=1.4, react=0.50, grip_sd=0.150, impulse=0.30),
    "teen":  dict(shoulder=1.32, reach=0.64, tremor=0.6, bias=0.7, react=0.30, grip_sd=0.080, impulse=0.12),
    "adult": dict(shoulder=1.38, reach=0.68, tremor=0.7, bias=0.7, react=0.34, grip_sd=0.075, impulse=0.06),
}
ORDER = ("small", "teen", "adult")

TUNING = dict(cone=5.0, sticky=1.2, grace=0.20, lookback=0.10, flight=0.55, catch_r=0.16,
              early=0.12, dwell=0.35, kick=1.6, hold_to_catch=False,
              lifts=(0.18, 0.0, 0.45, 0.80), eager=None, tremor_x=1.0, ray_lookback=False,
              owned_blocks=True)

SCENARIOS = ("standing", "seated", "short_reach", "jitter", "crossing", "walls", "full_hands",
             "cancel", "dropped", "carrier", "shutter", "contested", "owned_target", "two_hands")


def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def dist(a, b): return math.dist(a, b)
def lerp(a, b, t): return add(a, mul(sub(b, a), t))


def unit(a):
    n = math.sqrt(dot(a, a)) or 1.0
    return mul(a, 1 / n)


def aim_dir(yaw, pitch):    # degrees; +z forward, +y up
    y, p = math.radians(yaw), math.radians(pitch)
    return (math.sin(y) * math.cos(p), math.sin(p), math.cos(y) * math.cos(p))


def angles_to(a, b):
    d = unit(sub(b, a))
    return math.degrees(math.atan2(d[0], d[2])), math.degrees(math.asin(max(-1, min(1, d[1]))))


def sweep_hit(a, b, r, box):
    """First t in [0,1] where a sphere of radius r moving a->b touches the box, else None.
    The box is grown by r on every side, so corners are slightly conservative."""
    lo, hi = box
    t0, t1 = 0.0, 1.0
    for i in range(3):
        l, h, d = lo[i] - r, hi[i] + r, b[i] - a[i]
        if abs(d) < 1e-12:
            if a[i] <= l or a[i] >= h:
                return None
        else:
            u, v = (l - a[i]) / d, (h - a[i]) / d
            if u > v:
                u, v = v, u
            t0, t1 = max(t0, u), min(t1, v)
            if t0 >= t1:
                return None
    return t0


def overlaps(p, r, box, slack=0.0):
    lo, hi = box
    return all(lo[i] - r + slack < p[i] < hi[i] + r - slack for i in range(3))


class Item:
    __slots__ = ("id", "pos", "r", "state", "holder", "owner", "vel", "path", "t0", "slide")

    def __init__(self, iid, pos, r, owner=None, slide=(0, 0, 0)):
        self.id, self.pos, self.r, self.owner, self.slide = iid, pos, r, owner, slide
        self.state, self.holder, self.vel, self.path, self.t0 = "rest", None, 0.0, None, 0


class World:
    """Items, solids and the pull itself. `broken` disables one safety rule for the mutation tests."""

    def __init__(self, tuning, broken=()):
        self.t, self.f, self.tune, self.broken = 0.0, 0, tuning, set(broken)
        self.items, self.solids = [], {}
        self.shutter = None                 # (name, (from box), (to box), start, seconds)
        self.shutter_k = 0.0
        self.rig = (0.0, 0.0, 0.0)
        self.carrier_v = (0.0, 0.0, 0.0)
        self.hands = {"R": None, "L": None}  # item id held
        self.hand_pos = {"R": (0.15, 1, 0.2), "L": (-0.15, 1, 0.2)}
        self.arrived = {}
        self.violations, self.events = [], []
        self._routes = {}

    def by_id(self, iid):
        return next(i for i in self.items if i.id == iid)

    def blocked(self, a, b, r):
        return any(sweep_hit(a, b, r, box) is not None for box in self.solids.values())

    # -- the pull ----------------------------------------------------------------------------------
    def path_point(self, it, hand, k):
        start, lift = it.path
        p = lerp(start, hand, k)
        return (p[0], p[1] + lift * 4 * k * (1 - k), p[2])

    def route_for(self, it, hand):
        """The first clear arc from the tuning list (gentle, flat, high, higher), else None."""
        key = (it.id, it.pos, hand, self.shutter_k)
        if key not in self._routes:
            self._routes[key] = self._route(it, hand)
        return self._routes[key]

    def _route(self, it, hand):
        for lift in self.tune["lifts"]:
            it_path, pts = (it.pos, lift), []
            for i in range(13):
                p = lerp(it.pos, hand, i / 12)
                pts.append((p[0], p[1] + lift * 4 * (i / 12) * (1 - i / 12), p[2]))
            if not any(self.blocked(pts[i], pts[i + 1], it.r) for i in range(12)):
                return it_path
        return None

    def pullable(self, it):
        if "owner" in self.broken:
            return it.state in ("rest", "fall")
        return it.owner is None and it.state in ("rest", "fall")

    def start_pull(self, hand, it):
        if self.hands[hand] is not None and "full" not in self.broken:
            return "full_hands"
        if it.state == "pull" and "token" not in self.broken:
            return "taken"
        if it.state == "held" or (it.state != "pull" and not self.pullable(it)):
            return "not_yours"
        path = self.route_for(it, self.hand_pos[hand])
        if path is None:
            if "sweep" not in self.broken:
                return "blocked"
            path = (it.pos, 0.0)
        it.state, it.holder, it.path, it.t0 = "pull", hand, path, self.t
        self.arrived.pop(it.id, None)
        if it.owner is not None:
            self.violations.append((self.f, "stole_owned", it.id))
        return "pulling"

    def let_go(self, it, why):
        it.state, it.holder, it.vel = "fall", None, 0.0
        self.events.append((round(self.t, 3), why, it.id))

    def catch(self, hand, it):
        self.hands[hand] = it.id
        it.state, it.holder = "held", hand
        if "dupe" in self.broken:
            self.items.append(Item(it.id, it.pos, it.r))

    def drop_held(self, hand):
        if self.hands[hand] is not None:
            it = self.by_id(self.hands[hand])
            self.hands[hand] = None
            self.let_go(it, "dropped")

    def flights(self, hand):
        return [i for i in self.items if i.state == "pull" and i.holder == hand]

    # -- one frame ---------------------------------------------------------------------------------
    def step(self):
        self.f += 1
        self.t = self.f * DT
        rig_before = self.rig
        self.rig = add(self.rig, mul(self.carrier_v, DT))
        shift = sub(self.rig, rig_before)
        for h in self.hand_pos:
            self.hand_pos[h] = add(self.hand_pos[h], shift)
        self._shutter()
        for it in self.items:
            if it.state == "pull":
                self._fly(it)
            elif it.state == "fall":
                self._fall(it)
            elif it.state == "held":
                it.pos = self.hand_pos[it.holder]
            elif it.owner is not None or any(it.slide):
                nxt = add(it.pos, mul(it.slide, DT))
                if not self.blocked(it.pos, nxt, it.r):
                    it.pos = nxt
        if "move_player" in self.broken and any(i.state == "pull" for i in self.items):
            self.rig = add(self.rig, (0, 0, 0.01))
        self.check(add(rig_before, mul(self.carrier_v, DT)))

    def _shutter(self):
        if not self.shutter:
            return
        name, a, b, start, secs = self.shutter
        k = max(self.shutter_k, min(1.0, max(0.0, (self.t - start) / secs)))
        box = tuple(lerp(a[i], b[i], k) for i in (0, 1))
        # A shutter that would close on a prop waits, like a lift door.
        if not any(overlaps(i.pos, i.r, box) for i in self.items if i.state != "held"):
            self.shutter_k = k
            self.solids[name] = box

    def _fly(self, it):
        hand = self.hand_pos[it.holder]
        k = (self.t - it.t0) / self.tune["flight"]
        nxt = self.path_point(it, hand, min(1.0, k))
        if "sweep" not in self.broken and self.blocked(it.pos, nxt, it.r):
            self.let_go(it, "hit_solid")
            return
        if "sweep" in self.broken and self.blocked(it.pos, nxt, it.r):
            self.violations.append((self.f, "crossed_solid", it.id))
        it.pos = nxt
        if k >= 1.0:
            self.arrived.setdefault(it.id, self.t)
            if self.t - self.arrived[it.id] > self.tune["dwell"]:
                self.let_go(it, "missed_catch")

    def _fall(self, it):
        it.vel -= 9.81 * DT
        nxt = add(it.pos, (0, it.vel * DT, 0))
        hits = [t for t in (sweep_hit(it.pos, nxt, it.r, b) for b in self.solids.values()) if t is not None]
        if hits:
            t = max(0.0, min(hits) - EPS / max(EPS, abs(nxt[1] - it.pos[1])))
            it.pos, it.state, it.slide = lerp(it.pos, nxt, t), "rest", (0, 0, 0)
        else:
            it.pos = nxt

    def check(self, rig_expected):
        """Invariants, every frame, whatever the scenario."""
        seen = set()
        for it in self.items:
            if it.id in seen:
                self.violations.append((self.f, "duplicate", it.id))
            seen.add(it.id)
            if it.owner is not None and it.state in ("pull", "held"):
                self.violations.append((self.f, "owned_moved", it.id))
            if it.state in ("pull", "fall", "rest"):
                if any(overlaps(it.pos, it.r, b, 0.004) for b in self.solids.values()):
                    self.violations.append((self.f, "inside_solid", it.id))
            if it.pos[1] < -0.5:
                self.violations.append((self.f, "lost_below_floor", it.id))
        held = [i for i in self.items if i.state == "held"]
        if sorted((i.holder, i.id) for i in held) != sorted((h, v) for h, v in self.hands.items() if v is not None):
            self.violations.append((self.f, "hand_mismatch", ""))
        if dist(self.rig, rig_expected) > 1e-6:
            self.violations.append((self.f, "player_moved", ""))


# -- the two ways to choose --------------------------------------------------------------------------
def choose_ray(w, origin, d, _state):
    best, best_t = None, 1.0
    end = add(origin, mul(d, RANGE))
    for box in w.solids.values():
        t = sweep_hit(origin, end, 0.0, box)
        if t is not None and t < best_t:
            best, best_t = None, t
    for it in w.items:
        if it.state == "held" or it.state == "pull":
            continue
        along = dot(sub(it.pos, origin), d)
        if along > NEAR and dist(it.pos, add(origin, mul(d, along))) <= it.r and along / RANGE < best_t:
            best, best_t = it, along / RANGE
    return best.id if best is not None and w.pullable(best) else None


def choose_cone(w, origin, d, state):
    """state: {"id", "last"} carries the sticky highlight between frames."""
    tune, cos_max = w.tune, math.cos(math.radians(w.tune["cone"]))
    scored = []
    for it in w.items:
        if it.state in ("held", "pull") or (it.owner is not None and not tune["owned_blocks"]
                                            and not w.pullable(it)):
            continue
        to = sub(it.pos, origin)
        far = math.sqrt(dot(to, to))
        if not NEAR < far <= RANGE:
            continue
        c = dot(to, d) / far
        if c < cos_max:
            continue
        if "los" not in w.broken and w.blocked(origin, it.pos, 0.0):
            continue
        scored.append((math.degrees(math.acos(min(1, c))), it))
    scored.sort(key=lambda s: (s[0], s[1].id))
    pick = None
    for ang, it in scored:
        if not w.pullable(it):          # pointing at someone else's prop: offer nothing, not its neighbour
            state["id"] = None
            return None
        if "sweep" in w.broken or w.route_for(it, origin) is not None:
            pick = (ang, it)
            break
    held = next((s for s in scored if s[1].id == state.get("id")), None)
    if held and pick and held[0] - pick[0] < tune["sticky"]:
        pick = held
    if pick:
        state["id"], state["last"] = pick[1].id, w.t
    elif state.get("id") and w.t - state["last"] > tune["grace"]:
        state["id"] = None
    return state.get("id")


CHOOSERS = {"ray": choose_ray, "cone": choose_cone}


# -- scenario set-up ---------------------------------------------------------------------------------
FLOOR = ((-20, -1, -20), (20, 0, 20))


def build(scenario, seed, tuning, broken=()):
    # "standing" and every sweep on it share seeds; other scenarios draw their own.
    r = random.Random("%s/%d" % (scenario, seed))
    who = "small" if scenario == "short_reach" else ORDER[seed % 3]
    pl = dict(PLAYERS[who])
    w = World(tuning, broken)
    w.solids["floor"] = FLOOR
    drop = 0.38 if scenario == "seated" else 0.0
    sh = pl["shoulder"] - drop
    if scenario == "jitter":
        pl["tremor"] *= 3
    w.hand_pos = {"R": (0.16, sh - 0.12, 0.30), "L": (-0.16, sh - 0.12, 0.30)}
    # A salvage shelf: seven light props, 22-34 cm apart, at a distance no arm reaches.
    z = r.uniform(2.0, 3.6)
    w.solids["shelf"] = ((-1.4, 0.0, z - 0.25), (1.4, 0.70, z + 0.25))
    xs, x = [], -0.9
    for _ in range(7):
        xs.append(x)
        x += r.uniform(0.22, 0.34) * tuning.get("pack", 1.0)
    for i, x in enumerate(xs):
        rad = r.uniform(0.045, 0.085) * min(1.0, 0.25 + 0.75 * tuning.get("pack", 1.0))
        w.items.append(Item("p%d" % i, (x, 0.70 + rad + EPS + (0.32 if i % 3 == 1 else 0) , z), rad))
        if i % 3 == 1:      # every third prop stands on a small riser
            half = 0.1 * tuning.get("pack", 1.0)
            w.solids["riser%d" % i] = ((x - half, 0.70, z - 0.1), (x + half, 1.02, z + 0.1))
    target = "p%d" % r.randrange(7)
    if scenario == "crossing":      # two loose drones' parts drift across the line of aim
        for i, (side, dz) in enumerate(((-1, 0.5), (1, 0.9))):
            w.items.append(Item("x%d" % i, (side * r.uniform(.5, 1.1), r.uniform(.95, 1.25), z - dz), 0.06,
                                slide=(-side * r.uniform(.4, .9), 0, 0)))
    elif scenario == "walls":       # a post hides part of the shelf from the hand
        px = r.uniform(-0.45, 0.45)
        w.solids["post"] = ((px - 0.12, 0, z * .5 - .05), (px + 0.12, 2.2, z * .5 + .05))
    elif scenario == "shutter":     # a shutter comes down some time around the press
        w.shutter = ("shutter", ((-1.5, 2.2, z * .5 - .04), (1.5, 3.6, z * .5 + .04)),
                     ((-1.5, 0.75, z * .5 - .04), (1.5, 2.15, z * .5 + .04)), r.uniform(0.6, 1.8), 0.7)
        w.solids["shutter"] = w.shutter[1]
    elif scenario == "carrier":     # the player stands on a slow moving deck
        w.carrier_v = (r.choice((-1, 1)) * r.uniform(.15, .45), 0, r.uniform(0, .2))
    elif scenario == "owned_target":    # the prop they want belongs to someone else: must never move
        w.by_id(target).owner = "actor"
    elif scenario == "contested":   # neighbours belong to someone else; one is being carried past
        i = int(target[1])
        for j in (i - 1, i + 1):
            if 0 <= j < 7:
                w.items[j].owner = "actor"
        w.items.append(Item("npc", (r.choice((-1, 1)) * 1.0, 1.1, z - 0.6), 0.07, owner="actor",
                            slide=(r.uniform(-.6, .6), 0, 0)))
    return w, pl, who, target, r


def reachable(w, pl, target):
    """Could this player just take it by hand, without the pull?"""
    sh = (0.0, w.hand_pos["R"][1] + 0.12, 0.0)
    return dist(sh, w.by_id(target).pos) <= pl["reach"]


class Aimer:
    """Aim = the target + a personal bias that shrinks as they correct + a slow drift + smoothed
    tremor + an upward kick while the trigger is being pressed. Noise is drawn up front, so both
    methods see exactly the same hand."""

    def __init__(self, pl, tune, r, frames):
        self.pl, self.tune = pl, tune
        self.bias = [r.gauss(0, pl["bias"]) * 2.2, r.gauss(0, pl["bias"]) * 2.2]
        self.wob, self.slow = [0.0, 0.0], (r.uniform(0, 6), r.uniform(0, 6))
        self.impulse = r.random() < pl["impulse"]
        self.noise = iter([(r.gauss(0, 1), r.gauss(0, 1)) for _ in range(frames)])

    def look(self, hand, target, t, pressing):
        n, a = next(self.noise), math.exp(-DT / 0.12)
        for i in (0, 1):
            self.wob[i] = a * self.wob[i] + math.sqrt(1 - a * a) * self.pl["tremor"] * n[i]
            self.bias[i] *= math.exp(-DT / 0.9)
        yaw, pitch = angles_to(hand, target)
        kick = self.tune["kick"] * (self.pl["tremor"] / 0.7) if pressing else 0.0
        settle = self.pl["bias"] * 0.35
        return aim_dir(yaw + self.bias[0] + self.wob[0] + settle * math.sin(1.1 * t + self.slow[0]),
                       pitch + self.bias[1] + self.wob[1] + settle * math.sin(0.9 * t + self.slow[1]) + kick)


def trial(method, scenario, seed, tuning=None, broken=(), limit=12.0, trace=False):
    """One player tries to get one chosen prop into the hand. Returns what happened."""
    tune = dict(TUNING, **(tuning or {}))
    w, pl, who, target, r = build(scenario, seed, tune, broken)
    choose = CHOOSERS[method]
    res = dict(method=method, scenario=scenario, seed=seed, who=who, presses=0, wrong=0, nothing=0,
               blocked=0, missed=0, hitSolid=0, refused=0, held=False, time=None, firstWrong=False)
    pl["tremor"] *= tune["tremor_x"]
    first = w.by_id(target)
    res["byHand"] = reachable(w, pl, target)
    res["seen"] = not w.blocked(w.hand_pos["R"], first.pos, 0.0)
    res["mine"] = first.owner is None
    res["possible"] = res["seen"] and first.owner is None and w.route_for(first, w.hand_pos["R"]) is not None
    if scenario == "full_hands":
        for h in "RL":
            extra = Item("h" + h, w.hand_pos[h], 0.05)
            w.items.append(extra)
            extra.state, extra.holder = "held", h
            w.hands[h] = extra.id
    frames = int(limit * HZ)
    aimer = Aimer(pl, tune, r, frames)
    phase, wait, good, impulse = "aim", 0.0, 0.0, aimer.impulse
    if tune["eager"] is not None:   # sweep: this player presses on a beat and ignores the highlight
        impulse = tune["eager"]
    history, sticky, kick_until, press_at = [], {}, -1, None
    grip_at, cancel_at, current = None, None, None
    for f in range(frames):
        w.step()
        hand = w.hand_pos["R"]
        it = w.by_id(target)
        d = aimer.look(hand, it.pos, w.t, w.t <= kick_until)
        lit = choose(w, hand, d, sticky)
        history.append(lit)
        if trace and f % 6 == 0:
            res.setdefault("trace", []).append((round(w.t, 2), phase, lit, it.state))

        if phase == "aim":
            wait += DT
            good = good + DT if lit == target else 0.0
            ready = wait >= pl["react"] and (good >= pl["react"] * 0.6 or (impulse and wait >= pl["react"] * 1.6))
            gave_up = wait > 3.0        # nothing lights up: they press anyway
            if ready or gave_up:
                phase, press_at, kick_until = "press", w.t + 0.05, w.t + 0.11
        elif phase == "press" and w.t >= press_at:
            res["presses"] += 1
            wait, good = 0.0, 0.0
            impulse = bool(tune["eager"])
            if method == "cone" or tune["ray_lookback"]:
                back = int(tune["lookback"] * HZ)
                lit = history[-1 - back] if len(history) > back else lit
            if lit is None:
                res["nothing"] += 1
                phase = "aim"
                continue
            got = w.start_pull("R", w.by_id(lit))
            if scenario == "two_hands":
                second = w.start_pull("L", w.by_id(lit))
                if got == second == "pulling":
                    w.violations.append((w.f, "two_hands_one_item", lit))
            if got == "pulling":
                current = lit
                if lit != target:
                    res["wrong"] += 1
                    res["firstWrong"] |= res["presses"] == 1
                phase = "flight"
                grip_at = w.t + tune["flight"] + 0.05 + r.gauss(0.03, pl["grip_sd"])
                if scenario == "dropped" and res["presses"] == 1:
                    grip_at += 5.0      # deliberately misses the first catch
                cancel_at = w.t + r.uniform(.1, .45) if scenario == "cancel" and res["presses"] == 1 else None
            else:
                res["blocked" if got == "blocked" else "refused"] += 1
                phase = "aim"
                if got == "full_hands" and res["refused"] >= 2:
                    w.drop_held("R")    # they work it out and let go
        elif phase == "flight":
            it2 = w.by_id(current)
            if cancel_at and w.t >= cancel_at and it2.state == "pull":
                w.let_go(it2, "cancelled")
            if it2.state != "pull":
                why = w.events[-1][1] if w.events else ""
                res["missed"] += why == "missed_catch"
                res["hitSolid"] += why == "hit_solid"
                phase, wait = "aim", 0.0
                continue
            near = dist(it2.pos, hand) <= tune["catch_r"]
            due = it2.t0 + tune["flight"]
            open_now = near and w.t >= due - tune["early"]
            gripping = w.t >= grip_at and (tune["hold_to_catch"] or w.t < grip_at + DT * 1.5)
            if gripping and open_now:
                w.catch("R", it2)
                if current == target:
                    res["held"], res["time"] = True, round(w.t, 3)
                    for _ in range(10):
                        w.step()
                    break
                phase, wait = "wrong", 0.0
        elif phase == "wrong":
            wait += DT
            if wait > 0.5:
                w.drop_held("R")
                phase, wait = "aim", 0.0
    res["violations"] = [v[1] for v in w.violations[:3]]
    return res


def summarise(rows):
    n = len(rows)
    times = sorted(x["time"] for x in rows if x["held"])
    can = [x for x in rows if x["possible"]]
    pulls = sum(x["presses"] for x in rows) or 1
    q = lambda k: times[min(len(times) - 1, int(k * len(times)))] if times else None
    return dict(n=n, success=round(100 * len(times) / n, 1),
                successWhenPossible=round(100 * sum(x["held"] for x in can) / max(1, len(can)), 1),
                seenButNoPath=sum(x["seen"] and x["mine"] and not x["possible"] for x in rows),
                reachableByHand=round(100 * sum(x["byHand"] for x in rows) / n, 1),
                firstTryWrong=round(100 * sum(x["firstWrong"] for x in rows) / n, 1),
                wrongPer100Presses=round(100 * sum(x["wrong"] for x in rows) / pulls, 1),
                emptyPer100Presses=round(100 * sum(x["nothing"] for x in rows) / pulls, 1),
                blockedPer100Presses=round(100 * sum(x["blocked"] for x in rows) / pulls, 1),
                missedCatchPer100Trials=round(100 * sum(x["missed"] for x in rows) / n, 1),
                medianSeconds=q(.5), p90Seconds=q(.9),
                violations=sum(len(x["violations"]) for x in rows))


def _job(a):
    return trial(*a)


def run_many(jobs):
    """Trials are independent, so they run on every core. Order, and so output, is fixed."""
    from multiprocessing import Pool
    with Pool() as p:
        return p.map(_job, jobs, chunksize=25)


SWEEPS = {
    # name: (methods, scenario, [(label, tuning), ...])
    "what_makes_the_difference": (("ray", "cone"), "standing", [
        ("as designed", {}),
        ("ray also reads before the press", {"ray_lookback": True}),
        ("cone reads at the press", {"lookback": 0.0}),
        ("cone without stickiness", {"sticky": 0.0, "grace": 0.0}),
        ("no press wobble at all", {"kick": 0.0})]),
    "steadier_or_shakier_hands": (("ray", "cone"), "standing", [
        ("tremor x%s" % k, {"tremor_x": k}) for k in (0.0, 0.25, 0.5, 1.0, 2.0, 4.0)]),
    "cone_size_for_players_who_ignore_the_highlight": (("ray", "cone"), "standing", [
        ("cone %s deg" % c, {"cone": c, "eager": True}) for c in (1.5, 3.0, 5.0, 8.0, 12.0)]),
    "packed_shelf_for_players_who_ignore_the_highlight": (("ray", "cone"), "standing", [
        ("spacing x%s" % k, {"pack": k, "eager": True}) for k in (1.0, 0.6, 0.4)]),
    "pointing_at_a_prop_someone_else_owns": (("cone",), "owned_target", [
        ("their prop blocks the choice", {}), ("their prop is skipped over", {"owned_blocks": False})]),
    "catch_help_for_the_smallest_player": (("cone",), "short_reach", [
        ("tap, %.2f s hover" % d, {"dwell": d}) for d in (0.10, 0.20, 0.35, 0.60, 1.00)] + [
        ("tap or hold, 0.35 s hover", {"hold_to_catch": True}),
        ("tap or hold, 0.60 s hover", {"hold_to_catch": True, "dwell": 0.60})]),
}

# Each removes ONE safety rule. The invariant checker must notice, or the checker is worthless.
MUTANTS = {"sweep": ("walls", "shutter"), "owner": ("owned_target",), "dupe": ("standing",),
           "move_player": ("standing",), "token": ("two_hands",), "full": ("full_hands",)}


def report(n=200, sweep_n=100):
    jobs = [(m, s, i) for s in SCENARIOS for m in CHOOSERS for i in range(n)]
    plan = [("main", None, s, m, n) for s in SCENARIOS for m in CHOOSERS]
    for name, (methods, scen, points) in SWEEPS.items():
        for label, tune in points:
            for m in methods:
                jobs += [(m, scen, i, tune) for i in range(sweep_n)]
                plan.append((name, label, scen, m, sweep_n))
    for mut, scens in MUTANTS.items():
        for s in scens:
            jobs += [("cone", s, i, None, (mut,)) for i in range(60)]
            plan.append(("mutant", mut, s, "cone", 60))
    rows, at = run_many(jobs), 0
    out = {"scenarios": {}, "sweeps": {}, "mutants": {}, "seedRows": []}
    for kind, label, scen, m, k in plan:
        part, at = rows[at:at + k], at + k
        if kind == "main":
            out["scenarios"].setdefault(scen, {})[m] = summarise(part)
            for who in ORDER:
                mine = [x for x in part if x["who"] == who]
                if mine:
                    out["scenarios"][scen].setdefault("byPlayer", {}).setdefault(who, {})[m] = \
                        {q: v for q, v in summarise(mine).items() if q in ("n", "successWhenPossible", "medianSeconds", "missedCatchPer100Trials")}
            out["seedRows"] += [[x[c] for c in SEED_COLUMNS] for x in part]
        elif kind == "mutant":
            hit = [x["seed"] for x in part if x["violations"]]
            got = out["mutants"].setdefault(label, {"caught": 0, "of": 0, "kinds": []})
            got["caught"] += len(hit)
            got["of"] += k
            got["kinds"] = sorted(set(got["kinds"]) | {v for x in part for v in x["violations"]})
            got.setdefault("firstSeeds", []).extend("%s/%d" % (scen, h) for h in hit[:2])
        else:
            out["sweeps"].setdefault(kind, []).append(dict(summarise(part), label=label, method=m))
    by = {}
    for r in out["seedRows"]:
        d = dict(zip(SEED_COLUMNS, r))
        by.setdefault((d["scenario"], d["seed"]), {})[d["method"]] = d
    pairs = [p for p in by.values() if p["ray"]["possible"]]
    out["paired"] = {
        "seeds": len(pairs),
        "coneOnly": sum(p["cone"]["held"] and not p["ray"]["held"] for p in pairs),
        "rayOnly": sum(p["ray"]["held"] and not p["cone"]["held"] for p in pairs),
        "both": sum(p["ray"]["held"] and p["cone"]["held"] for p in pairs),
        "neither": sum(not p["ray"]["held"] and not p["cone"]["held"] for p in pairs),
        "rayOnlySeeds": ["%s/%d" % k for k, p in by.items() if p["ray"]["possible"] and p["ray"]["held"] and not p["cone"]["held"]][:20],
        "coneFailsSeeds": ["%s/%d" % k for k, p in by.items() if p["cone"]["possible"] and not p["cone"]["held"]][:20],
    }
    return out


SEED_COLUMNS = ("method", "scenario", "seed", "who", "possible", "held", "time", "presses", "wrong",
                "nothing", "blocked", "refused", "missed", "hitSolid")
