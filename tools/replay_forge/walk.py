"""ADVISORY: can a player walk ToxicCity's two authored walks, on paper?

Walls, landmarks and bridge railings come from the worldspec and CityBuilder's rules (layout.py).
NOT modelled: facades (random), props, anything patchers add later, climbing, grappling, zipline.
So a long detour is a reason to look in the editor, never proof of a broken level.
"""
import heapq
import json
import math

from . import layout as L

GRID = 0.10     # diagonal steps must stay shorter than the thinnest barrier (2 x (0.04 + 0.10) m), or walks tunnel through railings
RADII = (0.10, 0.25)      # the rig's CharacterController radius, and a person's real half-width
DISPATCH, MARKET, PLAZA, COLONNADE = (0.0, -59.0), (46.0, -16.0), (0.0, -30.0), (-44.0, 3.0)
RELAY, QUAY, SHIPYARD = (-42.0, -28.0), (24.0, -142.0), (0.0, -124.0)
WALKS = {"dispatch_to_relay": (DISPATCH, RELAY), "relay_to_dispatch": ((-42.0, -30.5), DISPATCH),
         "colonnade_to_relay": (COLONNADE, RELAY), "plaza_to_colonnade": (PLAZA, COLONNADE),
         "dispatch_to_market": (DISPATCH, MARKET),
         "quay_to_shipyard": (QUAY, SHIPYARD), "shipyard_to_dispatch": (SHIPYARD, DISPATCH)}


def rect(h):
    """Ground footprint of a hazard. HazardZoneRuntime tests the rig root plus 0.5 m against a box this wide."""
    c, s = h["center"], h["size"]
    return c["x"] - s["x"] / 2, c["z"] - s["z"] / 2, c["x"] + s["x"] / 2, c["z"] + s["z"] / 2


class City:
    def __init__(self, root=L.ROOT, rails="as_built", radius=RADII[1], avoid_acid=False):
        self.r = radius
        spec = json.loads((root / L.SPEC).read_text(encoding="utf-8"))
        self.walls, self.rails, self.slabs = [], [], []
        self.canals = [(c["center"]["x"], c["center"]["z"], c["size"]["x"] / 2, c["size"]["y"] / 2) for c in spec["canals"]]
        self.acid = [rect(h) for h in spec["hazards"]] if avoid_acid else []
        at = {d["id"]: (d["anchor"]["x"], d["anchor"]["z"]) for d in spec["districts"]}
        self.pads = {d["id"]: (*at[d["id"]], d["bounds"]["x"] / 2, d["bounds"]["y"] / 2) for d in spec["districts"]}
        berth = spec["shipyard"]    # the berth deck is authored ground too
        self.pads["berth"] = (berth["berthCenter"]["x"], berth["berthCenter"]["z"],
                              berth["berthSize"]["x"] / 2, berth["berthSize"]["y"] / 2)
        for d in spec["districts"]:
            ax, az = at[d["id"]]
            for h in d.get("heroBuildings") or []:
                x, z, w, p = ax + h["localPos"]["x"], az + h["localPos"]["z"], h["footprint"]["x"], h["footprint"]["y"]
                dl = h["doorLocalPos"]
                side = ("Zn" if dl["z"] < 0 else "Zp") if abs(dl["z"]) >= abs(dl["x"]) else ("Xn" if dl["x"] < 0 else "Xp")
                self.walls += [r for _, r in L.walls_of((x - w / 2, z - p / 2, x + w / 2, z + p / 2), side)]
                if h["interior"]:
                    self.walls.append((x - .5, z + p * .25 - .5, x + .5, z + p * .25 + .5))
            for m in d.get("landmarks") or []:
                x, z, w = ax + m["localPos"]["x"], az + m["localPos"]["z"], m["width"] / 2
                self.walls.append((x - w, z - w, x + w, z + w))
        for c in spec["connections"]:
            if c["tier"]:
                continue
            a, b = at[c["fromDistrictId"]], at[c["toDistrictId"]]
            n, h = math.dist(a, b), c["width"] / 2
            ux, uz = (b[0] - a[0]) / n, (b[1] - a[1]) / n
            self.slabs.append((a, b, h))
            if c["kind"] not in (1, 2) or rails == "none":
                continue
            for s in (-1, 1):
                p, q = ((e[0] + s * h * uz, e[1] - s * h * ux) for e in (a, b))
                if rails == "stop_at_pads":     # the fix being tried: no railing on either district's ground
                    p, q = self._outside(p, q)
                if p != q:
                    self.rails.append((p, q))

    def on_pad(self, p):
        return any(abs(p[0] - x) <= hx and abs(p[1] - z) <= hz for x, z, hx, hz in self.pads.values())

    def _outside(self, p, q, n=400):
        pts = [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n + 1)]
        keep = [x for x in pts if not self.on_pad(x)]
        return (keep[0], keep[-1]) if keep else (p, p)

    @staticmethod
    def _gap(p, a, b):
        dx, dz = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz)))
        return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dz)

    def free(self, p, authored_only):
        for x0, z0, x1, z1 in self.walls:
            if math.hypot(max(x0 - p[0], 0, p[0] - x1), max(z0 - p[1], 0, p[1] - z1)) < self.r:
                return False
        if any(x0 <= p[0] <= x1 and z0 <= p[1] <= z1 for x0, z0, x1, z1 in self.acid):
            return False
        if any(self._gap(p, a, b) < self.r + .04 for a, b in self.rails):
            return False
        if self.on_pad(p) or any(self._gap(p, a, b) <= h for a, b, h in self.slabs):
            return True
        return not authored_only and not any(abs(p[0] - x) < hx + self.r and abs(p[1] - z) < hz + self.r
                                             for x, z, hx, hz in self.canals)

    def walk(self, start, goal, authored_only, reach=1.0):
        """Shortest walk in metres to within `reach` of the goal, or None."""
        s = (round(start[0] / GRID), round(start[1] / GRID))
        far = lambda c: math.hypot(c[0] * GRID - goal[0], c[1] * GRID - goal[1])
        todo, best, done, ok = [(far(s), s)], {s: 0.0}, set(), {}
        while todo:
            _, c = heapq.heappop(todo)
            if c in done:
                continue
            done.add(c)
            if far(c) < reach:
                return round(best[c], 1)
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    n = (c[0] + dx, c[1] + dz)
                    if n in done or not (-60 < n[0] * GRID < 65 and -155 < n[1] * GRID < 20):
                        continue
                    d = best[c] + math.hypot(dx, dz) * GRID
                    if d < best.get(n, 1e9):
                        if n not in ok:
                            ok[n] = self.free((n[0] * GRID, n[1] * GRID), authored_only)
                        if ok[n]:
                            best[n] = d
                            heapq.heappush(todo, (d + far(n), n))
        return None


def zipline(sag=0.04, start_y=2.2, end_y=1.0, n=20):
    """The first-hour job zipline (ScenePatcherToxicCity.EnsureFirstHourRoute, ZiplineRuntime).
    The rig moves by the handle's delta, and the handle follows the SAGGED cable, so the player's
    feet follow the sag too. Feet start on the plaza at 0. Collision push-back is not modelled."""
    a, b = (0.0, start_y, -30.0), (-42.0, end_y, -24.0)
    dip = math.dist(a, b) * sag
    out = []
    for i in range(n + 1):
        t = i / n
        y = a[1] + (b[1] - a[1]) * t - dip * 4 * t * (1 - t)
        out.append(dict(t=round(t, 2), x=round(b[0] * t, 2), z=round(a[2] + 6 * t, 2),
                        handleY=round(y - 0.28, 2), feetY=round(y - a[1], 2)))
    return out


JOB_ROUTE = ("Quay", "Shipyard", "Dispatch", "Market", "Plaza", "Colonnade", "CanalRow", "Dispatch")   # the lantern walk


def flood(metres, speed=3.0, hz=72):
    """Walk straight through a Flood hazard at the default speed. Every 0.4 s it stuns for 0.6 s at 0.35 speed, and
    each stun restarts a 0.4 s full-view flash that fades from 55% (HazardZoneRuntime, PlayerStunReceiver)."""
    x = t = tick = stun = 0.0
    flashes = []
    while x < metres:
        tick -= 1 / hz
        stun = max(0.0, stun - 1 / hz)
        if tick <= 0:
            tick, stun = 0.4, max(stun, 0.6)
            flashes.append(t)
        x += speed * (0.35 if stun > 0 else 1.0) / hz
        t += 1 / hz
    worst = max((sum(a <= b < a + 1 for b in flashes) for a in flashes), default=0)
    return dict(metres=round(metres, 1), seconds=round(t, 1), secondsWithoutAcid=round(metres / speed, 1),
                fullViewFlashes=len(flashes), mostInOneSecond=worst)


def acid():
    """Which lit legs run through a hazard, and is there a dry way round?"""
    spec = json.loads((L.ROOT / L.SPEC).read_text(encoding="utf-8"))
    at = {d["id"]: (d["anchor"]["x"], d["anchor"]["z"]) for d in spec["districts"]}
    legs = {}
    for a, b in zip(JOB_ROUTE, JOB_ROUTE[1:]):
        p, q, n = at[a], at[b], 5000
        for h in spec["hazards"]:
            x0, z0, x1, z1 = rect(h)
            pts = ((p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n))
            inside = sum(x0 <= x <= x1 and z0 <= z <= z1 for x, z in pts) / n * math.dist(p, q)
            if inside:
                legs["%s to %s" % (a, b)] = dict(hazard=h["id"], kind=h["kind"], **flood(inside))
    start, goal = WALKS["relay_to_dispatch"]
    dry = {("authored ground only" if g else "any solid ground"): City(avoid_acid=True).walk(start, goal, g) for g in (True, False)}
    return dict(litLegsThroughHazards=legs, dryWalkRelayToDispatchM=dry)


def _one(a):
    name, rails, authored, radius = a
    start, goal = WALKS[name]
    return City(rails=rails, radius=radius).walk(start, goal, authored)


RAILS = ("none", "as_built", "stop_at_pads")


def report():
    from multiprocessing import Pool
    jobs = [(w, r, a, b) for w in WALKS for r in RAILS for a in (True, False) for b in RADII]
    with Pool() as p:
        got = dict(zip(jobs, p.map(_one, jobs, chunksize=1)))
    return {"advisory": True, "unit": "metres walked; null = no way through on that ground",
            "walks": {w: {r: {"%s, body radius %.2f" % ("authored ground only" if a else "any solid ground", b): got[w, r, a, b]
                              for a in (True, False) for b in RADII} for r in RAILS} for w in WALKS}}
