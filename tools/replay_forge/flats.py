"""Is the expedition outside the wall blocked? Checks the pickups against the crashed skiff's solid boxes,
and recomputes where the seeded beached wrecks land.

Numbers are read from FlatsSiteAuthor.cs and the ToxicCity worldspec. Unity's Quaternion.Euler(x, y, z)
turns about Z, then X, then Y. Read-only; later patchers, physics and art swaps are not modelled."""
import json
import math
import re

SOURCE = "Ziptide/Assets/Ziptide/Editor/Patching/FlatsSiteAuthor.cs"
LAYOUT = "Ziptide/Assets/Ziptide/Content/City/ToxicCityLayout.asset"
HOVER = 0.9                    # JobDirector.CreateCollectibles lifts every pickup to grab height
MUD_TOP = -0.3                 # RingCityBuilder.BuildTidalFlat: centre -0.55, 0.5 m thick
NUM = r"(-?[\d.]+)f?"
VEC = r"new Vector3\(%s, %s, %s\)" % (NUM, NUM, NUM)


def unrotate(euler, v):
    x, y, z = (math.radians(a) for a in euler)
    a, b, c = v
    a, c = a * math.cos(y) - c * math.sin(y), a * math.sin(y) + c * math.cos(y)      # undo Y
    b, c = b * math.cos(x) + c * math.sin(x), -b * math.sin(x) + c * math.cos(x)     # undo X
    a, b = a * math.cos(z) + b * math.sin(z), -a * math.sin(z) + b * math.cos(z)     # undo Z
    return a, b, c


def rotate(euler, v):
    x, y, z = (math.radians(a) for a in euler)
    a, b, c = v
    a, b = a * math.cos(z) - b * math.sin(z), a * math.sin(z) + b * math.cos(z)
    b, c = b * math.cos(x) - c * math.sin(x), b * math.sin(x) + c * math.cos(x)
    a, c = a * math.cos(y) + c * math.sin(y), -a * math.sin(y) + c * math.cos(y)
    return a, b, c


def skiff(root):
    text = (root / SOURCE).read_text(encoding="utf-8")
    az = float(re.search(r"SiteAzimuthDegrees = " + NUM, text).group(1))
    radius = float(re.search(r"SiteRadius = " + NUM, text).group(1))
    site = (math.cos(math.radians(az)) * radius, 0.0, math.sin(math.radians(az)) * radius)
    euler = tuple(map(float, re.search(r"wreck\.localRotation = Quaternion\.Euler\(%s, %s, %s\)" % (NUM, NUM, NUM), text).groups()))
    boxes = {m.group(1): (tuple(map(float, m.groups()[1:4])), tuple(map(float, m.groups()[4:7])))
             for m in re.finditer(r'Cube\(wreck, "(\w+)", ' + VEC + ", " + VEC, text)}
    cage = tuple(map(float, re.search(r'"CargoCage", ' + VEC, text).groups()))
    return site, euler, boxes, cage


def pickups(root):
    found = []

    def walk(o):
        if isinstance(o, dict):
            if o.get("itemId") and isinstance(o.get("localPosition"), dict):
                p = o["localPosition"]
                found.append((o["itemId"], (p["x"], p["y"], p["z"])))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(json.loads((root / "docs/worldspecs/ToxicCity.spec.json").read_text(encoding="utf-8")))
    return found


def depth(local, box):
    """How far inside the box the point is, to the nearest face. Negative means outside."""
    c, s = box
    return min(s[i] / 2 - abs(local[i] - c[i]) for i in range(3))


class NetRandom:
    """.NET System.Random(seed): the legacy generator that seeded instances still use."""
    BIG = 2147483647

    def __init__(self, seed):
        a, ii, mk = [0] * 56, 0, 1
        mj = (161803398 - abs(seed)) % self.BIG
        a[55] = mj
        for _ in range(1, 55):
            ii = (ii + 21) % 55
            a[ii], mk = mk, (mj - mk) % self.BIG
            mj = a[ii]
        for _ in range(4):
            for i in range(1, 56):
                a[i] = (a[i] - a[1 + (i + 30) % 55]) % self.BIG
        self.a, self.i, self.j = a, 0, 21

    def next_double(self):
        self.i, self.j = self.i % 55 + 1, self.j % 55 + 1
        self.a[self.i] = (self.a[self.i] - self.a[self.j]) % self.BIG
        return self.a[self.i] / self.BIG


def wrecks(root):
    """RingCityBuilder.BuildOutskirts: centre, yaw and length of each beached wreck hull (7 m wide)."""
    text = (root / LAYOUT).read_text(encoding="utf-8")
    get = lambda k: float(re.search(r"\b%s: ([-\d.]+)" % k, text).group(1))
    r = NetRandom(int(get("seed")) ^ 0x21C17E)
    for _ in range(int(get("wedgeCount")) * 22 * 5):
        r.next_double()
    inner, outer = get("seaWallRadius") + 14, get("outskirtsRadius")
    out = []
    for _ in range(int(get("beachedWreckCount"))):
        a = r.next_double() * 2 * math.pi
        rad = inner + (outer - inner) * r.next_double()
        out.append((math.cos(a) * rad, math.sin(a) * rad, r.next_double() * 360, 22 + r.next_double() * 26))
    return out


def gap(p, wreck):
    x, z, yaw, length = wreck
    a, dx, dz = math.radians(yaw), p[0] - x, p[1] - z
    lx, lz = dx * math.cos(a) - dz * math.sin(a), dx * math.sin(a) + dz * math.cos(a)
    return math.hypot(max(0, abs(lx) - 3.5), max(0, abs(lz) - length / 2))


def report(root):
    site, euler, boxes, cage = skiff(root)
    rows = []
    for item, p in pickups(root):
        if math.dist(p, site) > 12:
            continue
        local = unrotate(euler, tuple(p[i] - site[i] + (HOVER if i == 1 else 0) for i in range(3)))
        rows.append(dict(item=item, heightAboveMudM=round(p[1] + HOVER - MUD_TOP, 2),
                         aboveHullTopM=round(local[1] - (boxes["Hull"][0][1] + boxes["Hull"][1][1] / 2), 2),
                         fromCageCentreM=round(math.dist(local, cage), 2), inWreckSpace=[round(v, 2) for v in local],
                         insideByM={n: round(depth(local, b), 2) for n, b in boxes.items() if depth(local, b) > 0}))
    mouth = math.radians(322.5)                # the breach nearest the site (FlatsSiteAuthor.BreachAzimuthDegrees)
    breach = (math.cos(mouth) * 126, math.sin(mouth) * 126)
    tail, nose = (rotate(euler, (0, 2.0, z))[1] - MUD_TOP for z in (-4.5, 4.5))
    return dict(about="Expedition site on paper. Art swaps, physics and later patchers are not modelled.", pickups=rows,
                nearestWreckM=dict(site=round(min(gap((site[0], site[2]), w) for w in wrecks(root)), 1),
                                   breach=round(min(gap(breach, w) for w in wrecks(root)), 1)),
                hullTopAboveMudM=dict(tail=round(tail, 2), noseEnd=round(nose, 2)))
