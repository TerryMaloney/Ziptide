"""ADVISORY export of PR 140's 16 ToxicCity candidates: 14 connections and 2 collectibles.

Reads docs/worldspecs/ToxicCity.spec.json and nothing else. It re-measures each candidate with exact
rotated-slab geometry built the way CityBuilder.BuildConnection builds it, and says why a candidate
may be a false alarm. It changes no spec, and an "expected false positive" is a prediction for an
editor look, not a clearance.
"""
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = "docs/worldspecs/ToxicCity.spec.json"
SLAB, TIER, RAIL_H, WALL, DOOR = 1.0, 3.0, 1.1, 0.3, 1.4      # CityBuilder.cs constants
WALK_W = 1.2            # advisory: room for one player to pass comfortably
MUD_RADIUS, MUD_TOP = 190.0, -0.05      # RingCityBuilder.BuildTidalFlat + ToxicCityLayout.asset
KINDS = ("GroundStreet", "ElevatedWalkway", "Bridge", "Ramp")
# insideM exactly as published in PR 140 (worldspec_scan.json at 88bcac3a), kept for comparison.
PR140 = {("CanalRow", "Dispatch", "DispatchHall"): 7.78, ("CanalRow", "Dispatch", "RelayVault"): 8.4,
         ("Colonnade", "CanalRow", "RelayVault"): 6.5, ("Colonnade", "CanalRow", "ColonnadeArch"): 3.5,
         ("Dispatch", "Market", "DispatchHall"): 9.47, ("Plaza", "CanalRow", "RelayVault"): 6.99,
         ("Plaza", "Colonnade", "GardenTower"): 12.17, ("Plaza", "Colonnade", "ColonnadeArch"): 4.51,
         ("Plaza", "Market", "OligarchTower"): 12.52, ("Quay", "Shipyard", "Crane"): 11.74,
         ("Quay", "Shipyard", "QuayCrane"): 4.87, ("Shipyard", "Dispatch", "ShipyardOffice"): 9.49,
         ("Shipyard", "Dispatch", "Crane"): 1.24, ("Shipyard", "Dispatch", "DispatchHall"): 1.49}


def clip_segment(a, b, rect):
    """Length of segment a-b inside an axis-aligned rect (x0, z0, x1, z1)."""
    t0, t1 = 0.0, 1.0
    for i in (0, 1):
        d, lo, hi = b[i] - a[i], rect[i], rect[i + 2]
        if abs(d) < 1e-12:
            if not lo < a[i] < hi:
                return 0.0
        else:
            u, v = sorted(((lo - a[i]) / d, (hi - a[i]) / d))
            t0, t1 = max(t0, u), min(t1, v)
    return max(0.0, t1 - t0) * math.dist(a, b)


def clip_polygon(poly, rect):
    for axis, limit, keep_less in ((0, rect[0], False), (0, rect[2], True), (1, rect[1], False), (1, rect[3], True)):
        out = []
        for i, p in enumerate(poly):
            q = poly[(i + 1) % len(poly)]
            pin = p[axis] <= limit if keep_less else p[axis] >= limit
            qin = q[axis] <= limit if keep_less else q[axis] >= limit
            if pin:
                out.append(p)
            if pin != qin:
                t = (limit - p[axis]) / (q[axis] - p[axis])
                out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        poly = out
        if not poly:
            break
    return poly


def area(poly):
    return abs(sum(p[0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * p[1]
                   for i, p in enumerate(poly))) / 2 if poly else 0.0


def walls_of(rect, door_side):
    """The four wall slabs of a hero building, with the 1.4 m door gap cut out."""
    x0, z0, x1, z1 = rect
    cx, cz, h = (x0 + x1) / 2, (z0 + z1) / 2, WALL / 2
    sides = {"Zn": (x0, z0 - h, x1, z0 + h), "Zp": (x0, z1 - h, x1, z1 + h),
             "Xn": (x0 - h, z0, x0 + h, z1), "Xp": (x1 - h, z0, x1 + h, z1)}
    out = []
    for name, r in sides.items():
        if name != door_side:
            out.append((name, r))
        elif name[0] == "Z":
            out += [(name + "_a", (r[0], r[1], cx - DOOR / 2, r[3])), (name + "_b", (cx + DOOR / 2, r[1], r[2], r[3]))]
        else:
            out += [(name + "_a", (r[0], r[1], r[2], cz - DOOR / 2)), (name + "_b", (r[0], cz + DOOR / 2, r[2], r[3]))]
    return out


def _line_of(text, needle, after=0):
    i = text.find(needle, after)
    return text.count("\n", 0, i) + 1 if i >= 0 else None


def export(root=ROOT):
    text = (root / SPEC).read_text(encoding="utf-8")
    spec = json.loads(text)
    ground = spec["walkwayHeight"]
    districts = {d["id"]: d for d in spec["districts"]}
    solids = {}
    for d in spec["districts"]:
        ax, az = d["anchor"]["x"], d["anchor"]["z"]
        for h in d.get("heroBuildings") or []:
            x, z, w, dp = ax + h["localPos"]["x"], az + h["localPos"]["z"], h["footprint"]["x"], h["footprint"]["y"]
            dl = h["doorLocalPos"]
            side = ("Zn" if dl["z"] < 0 else "Zp") if abs(dl["z"]) >= abs(dl["x"]) else ("Xn" if dl["x"] < 0 else "Xp")
            solids[h["id"]] = dict(type="hero", district=d["id"], rect=(x - w / 2, z - dp / 2, x + w / 2, z + dp / 2),
                                   height=h["height"], door=side, line=_line_of(text, '"id": "%s"' % h["id"]))
        for l in d.get("landmarks") or []:
            x, z, w = ax + l["localPos"]["x"], az + l["localPos"]["z"], l["width"]
            solids[l["name"]] = dict(type="landmark", district=d["id"], rect=(x - w / 2, z - w / 2, x + w / 2, z + w / 2),
                                     height=l["height"], door=None, line=_line_of(text, '"name": "%s"' % l["name"]))
    con_at = text.find('"connections"')
    rows = []
    for c in spec["connections"]:
        a, b = ((districts[c[k]]["anchor"]["x"], districts[c[k]]["anchor"]["z"]) for k in ("fromDistrictId", "toDistrictId"))
        length = math.dist(a, b)
        ux, uz = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        nx, nz, half = uz, -ux, c["width"] / 2
        slab = [(p[0] + s * nx * half, p[1] + s * nz * half) for p, s in ((a, -1), (b, -1), (b, 1), (a, 1))]
        top = ground + (TIER if c["tier"] > 0 else 0.0)
        railed = c["kind"] in (1, 2) or c["tier"] > 0
        m = re.search(r'"fromDistrictId": "%s",\s*"toDistrictId": "%s"' % (c["fromDistrictId"], c["toDistrictId"]), text[con_at:])
        for name, s in solids.items():
            key = (c["fromDistrictId"], c["toDistrictId"], name)
            if key not in PR140:
                continue
            r = s["rect"]
            poly = clip_polygon(slab, r)
            across = [(p[0] - a[0]) * nx + (p[1] - a[1]) * nz for p in poly]
            along = [(p[0] - a[0]) * ux + (p[1] - a[1]) * uz for p in poly]
            left, right = (min(across) + half, half - max(across)) if poly else (2 * half, 2 * half)
            pad = districts[s["district"]]
            px, pz, bx, bz = pad["anchor"]["x"], pad["anchor"]["z"], pad["bounds"]["x"] / 2, pad["bounds"]["y"] / 2
            around = max(r[0] - (px - bx), (px + bx) - r[2], r[1] - (pz - bz), (pz + bz) - r[3])
            rail_hits, rail_in = [], 0.0
            if railed:
                for sgn, side in ((-1, "L"), (1, "R")):
                    ra, rb = ((p[0] + sgn * nx * half, p[1] + sgn * nz * half) for p in (a, b))
                    rail_in += clip_segment(ra, rb, r)
                    if s["type"] == "hero":
                        rail_hits += ["Railing_%s x %s_Wall_%s" % (side, name, w) for w, wr in walls_of(r, s["door"])
                                      if clip_segment(ra, rb, wr) > 0.01]
            slab_in_volume = bool(poly) and top - SLAB < ground + s["height"] and top > ground + 0.1
            false_alarm, look = [], []
            if slab_in_volume:
                look.append("the raised slab (y %.1f to %.1f) passes through the building's volume (y 0 to %.1f)"
                            % (top - SLAB, top, s["height"]))
            if rail_in > 0.05:
                look.append("%.1f m of 1.1 m high railing lies inside the footprint" % rail_in)
            if not slab_in_volume:
                false_alarm.append("the slab's top is ground level (y %.1f), so it is the floor the %s stands on, not a solid cutting it"
                                   % (top, "building" if s["type"] == "hero" else "landmark"))
            if s["district"] in key[:2]:
                false_alarm.append("the slab runs anchor to anchor, and its last stretch lies on %s's own ground pad, where buildings are expected"
                                   % s["district"])
            if max(left, right) >= WALK_W:
                false_alarm.append("%.1f m of the slab's own width stays clear beside it" % max(left, right))
            elif around >= WALK_W:
                false_alarm.append("up to %.1f m of district ground is clear on one side of it" % around)
            if s["door"] and not slab_in_volume and not rail_in:
                false_alarm.append("it is an enterable building with a 1.4 m door on its %s wall" % s["door"])
            rows.append(dict(
                id="W001-CONN-%s-%s-X-%s" % key, status="advisory", sceneObject="%s_%s_%s" % (KINDS[c["kind"]], key[0], key[1]),
                obstacle=("Hero_" if s["type"] == "hero" else "Landmark_") + name, obstacleType=s["type"],
                slab=dict(fromXZ=list(a), toXZ=list(b), centreXYZ=[round((a[0] + b[0]) / 2, 3), top - SLAB / 2, round((a[1] + b[1]) / 2, 3)],
                          sizeXYZ=[c["width"], SLAB, round(length, 3)], yawDegrees=round(math.degrees(math.atan2(ux, uz)), 2),
                          cornersXZ=[[round(v, 2) for v in p] for p in slab], topY=top, railed=railed),
                obstacleBounds=dict(minXYZ=[r[0], ground, r[1]], maxXYZ=[r[2], ground + s["height"], r[3]]),
                evidence=dict(pr140InsideM=PR140[key], centrelineInsideM=round(clip_segment(a, b, r), 2),
                              overlapAlongSlabM=round(max(along) - min(along), 2) if poly else 0.0,
                              overlapAreaM2=round(area(poly), 2), clearLeftM=round(max(0, left), 2), clearRightM=round(max(0, right), 2),
                              railingInsideM=round(rail_in, 2), railingWallCrossings=rail_hits,
                              specLines=[_line_of(text[con_at:], m.group(0).split("\n")[0], m.start()) + text.count("\n", 0, con_at), s["line"]]),
                lookAt=look, expectedFalsePositive=false_alarm,
                prediction="look first" if look else ("likely false alarm" if max(left, right, around) >= WALK_W and
                                                      clip_segment(a, b, r) < 0.05 else "probably harmless, blocks the straight line"
                                                      if clip_segment(a, b, r) > 0.05 else "likely false alarm")))
    for it in spec["collectibles"]:
        if it["itemId"] not in ("artifact_half_b", "waker_log_flats"):
            continue
        p = it["localPosition"]
        rad = math.hypot(p["x"], p["z"])
        rows.append(dict(
            id="W001-ITEM-%s" % it["itemId"], status="advisory", sceneObject=it["itemId"], positionXYZ=[p["x"], p["y"], p["z"]],
            bounds="a point: the spec gives no size",
            evidence=dict(radiusFromCityCentreM=round(rad, 2), mudflatRadiusM=MUD_RADIUS, mudflatTopY=MUD_TOP,
                          heightAboveMudflatM=round(p["y"] - MUD_TOP, 2), specLines=[_line_of(text, '"itemId": "%s"' % it["itemId"])]),
            lookAt=[], expectedFalsePositive=[
                "RingCityBuilder builds a 190 m mudflat disc with a collider under this point; the spec scan cannot see it",
                "FlatsSiteAuthor puts the crashed skiff at radius 175 m, bearing 30 degrees, on purpose (docs/HANDOFF.md, B5)"],
            prediction="likely false alarm"))
    return dict(schema="ziptide.layout_candidates.v1", advisory=True, spec=SPEC, frame="world metres, city root at origin",
                source="PR 140 at 88bcac3a", count=len(rows), candidates=sorted(rows, key=lambda r: r["id"]))


def markdown(doc):
    out = ["# ToxicCity: the 16 advisory candidates from PR 140", "",
           "Advisory only. Predictions come from the worldspec and builder code, not from a baked scene. Coordinates, corners, "
           "bounds and spec lines are in `layout_candidates.json`.", "",
           "| id | PR 140 inside m | exact centreline inside m | clear left / right m | railing inside m | prediction |", "|---|---|---|---|---|---|"]
    for r in doc["candidates"]:
        e = r["evidence"]
        if "pr140InsideM" in e:
            out.append("| `%s` | %s | %s | %s / %s | %s | %s |" % (r["id"], e["pr140InsideM"], e["centrelineInsideM"], e["clearLeftM"],
                                                                 e["clearRightM"], e["railingInsideM"], r["prediction"]))
        else:
            out.append("| `%s` | - | - | - | - | %s |" % (r["id"], r["prediction"]))
    out += ["", "## Why each one", ""]
    for r in doc["candidates"]:
        out.append("- **`%s`** (%s)" % (r["id"], r["prediction"]))
        out += ["  - Look: " + x + "." for x in r["lookAt"]] + ["  - May be a false alarm: " + x + "." for x in r["expectedFalsePositive"]]
    return "\n".join(out) + "\n"
