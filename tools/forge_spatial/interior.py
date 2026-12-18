"""Interior and scale validation for ship and building interiors (issues 7, 8, 9, 10).

Floors, ceilings and furnishings are axis-aligned rectangles in the interior's local space
(metres, Y up). Walkable space is a 5 cm grid: a cell is free when a 0.25 m player capsule
centred there touches no furnishing and stays inside the floor. Corridor width between two
points is twice the widest-path clearance (the largest radius that can still get through).
"""

from __future__ import annotations

import math
from collections import deque
from typing import Any, Dict, List, Optional, Tuple

from .findings import Finding, Report

CELL = 0.05
PLAYER_RADIUS = 0.25
MIN_CORRIDOR = 0.80
MIN_STANDING_HEADROOM = 2.00   # 1.95 m player plus margin
MIN_SEATED_HEADROOM = 0.10     # above a seated head
MIN_DOOR = (0.80, 2.00)
MAX_RAMP_DEG = 35.0
SEATED_REACH = 0.70
SCALE_MAJOR = 0.10
SCALE_CRITICAL = 0.25
COLLISION_VISUAL_TOL = 0.10


def _overlap(a, b) -> bool:
    return a["x0"] < b["x1"] and b["x0"] < a["x1"] and a["z0"] < b["z1"] and b["z0"] < a["z1"]


def _ceiling_over(interior, floor) -> Optional[Dict[str, Any]]:
    best = None
    for c in interior.get("ceilings", []):
        if _overlap(c, floor) and c["y"] > floor["y"] and (best is None or c["y"] < best["y"]):
            best = c
    return best


class _Grid:
    def __init__(self, floor, furnishings):
        self.f = floor
        self.nx = max(1, int(round((floor["x1"] - floor["x0"]) / CELL)))
        self.nz = max(1, int(round((floor["z1"] - floor["z0"]) / CELL)))
        self.clear = [[0.0] * self.nz for _ in range(self.nx)]
        for i in range(self.nx):
            for k in range(self.nz):
                x, z = self.center(i, k)
                d = min(x - floor["x0"], floor["x1"] - x, z - floor["z0"], floor["z1"] - z)
                for fu in furnishings:
                    dx = max(fu["x0"] - x, 0.0, x - fu["x1"])
                    dz = max(fu["z0"] - z, 0.0, z - fu["z1"])
                    d = min(d, math.hypot(dx, dz))
                self.clear[i][k] = d

    def center(self, i, k):
        return self.f["x0"] + (i + 0.5) * CELL, self.f["z0"] + (k + 0.5) * CELL

    def cell(self, x, z):
        i = min(self.nx - 1, max(0, int((x - self.f["x0"]) / CELL)))
        k = min(self.nz - 1, max(0, int((z - self.f["z0"]) / CELL)))
        return i, k

    def free_area(self, r=PLAYER_RADIUS) -> float:
        return sum(1 for col in self.clear for c in col if c >= r) * CELL * CELL

    def nearest_free(self, x, z, r, search=0.6):
        i0, k0 = self.cell(x, z)
        best, bd = None, 1e9
        s = int(search / CELL)
        for i in range(max(0, i0 - s), min(self.nx, i0 + s + 1)):
            for k in range(max(0, k0 - s), min(self.nz, k0 + s + 1)):
                if self.clear[i][k] >= r:
                    d = (i - i0) ** 2 + (k - k0) ** 2
                    if d < bd:
                        best, bd = (i, k), d
        return best

    def connected(self, a, b, r) -> bool:
        if a is None or b is None:
            return False
        seen = {a}
        q = deque([a])
        while q:
            i, k = q.popleft()
            if (i, k) == b:
                return True
            for di, dk in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (i + di, k + dk)
                if 0 <= n[0] < self.nx and 0 <= n[1] < self.nz and n not in seen and self.clear[n[0]][n[1]] >= r:
                    seen.add(n)
                    q.append(n)
        return False

    def corridor_width(self, pa, pb) -> float:
        """Widest passage between two points (0 if they are not connected at any width)."""
        lo, hi = 0.0, 2.0
        if not self.connected(self.nearest_free(*pa, CELL), self.nearest_free(*pb, CELL), CELL):
            return 0.0
        for _ in range(14):
            mid = (lo + hi) / 2
            if self.connected(self.nearest_free(*pa, mid), self.nearest_free(*pb, mid), mid):
                lo = mid
            else:
                hi = mid
        return 2 * lo


def check_interior(it: Dict[str, Any]) -> Tuple[List[Finding], Dict[str, Any]]:
    out: List[Finding] = []
    meas: Dict[str, Any] = {}
    iid = it["id"]
    floors = {f["name"]: f for f in it.get("floors", [])}

    # Scale: imported geometry vs design dimensions (issue 10).
    dd, imp = it.get("design_dimensions"), it.get("imported_dimensions")
    if dd and imp:
        ratios = {k: round(imp[k] / dd[k], 3) for k in dd if dd.get(k)}
        meas["scale_ratio"] = ratios
        worst_k = max(ratios, key=lambda k: abs(1 - ratios[k]))
        dev = abs(1 - ratios[worst_k])
        if dev > SCALE_MAJOR:
            out.append(Finding("interior.scale_vs_design", "critical" if dev > SCALE_CRITICAL else "major", iid,
                               "imported %s is %.0f%% of the design (%.2f m vs %.2f m)"
                               % (worst_k, ratios[worst_k] * 100, imp[worst_k], dd[worst_k]),
                               metric=ratios[worst_k], limit=1.0, signature="SCALE_MISMATCH_DESIGN",
                               details={"ratios": ratios}))

    # Headroom per floor, and floors that sit inside the room below (issue 8, 9).
    for f in floors.values():
        c = _ceiling_over(it, f)
        if c is None:
            continue
        head = c["y"] - f["y"]
        meas.setdefault("headroom", {})[f["name"]] = round(head, 3)
        seated_only = f.get("seated_only", False)
        if head < MIN_STANDING_HEADROOM and not seated_only:
            out.append(Finding("interior.headroom", "critical" if head < 1.7 else "major", iid,
                               "%s has %.2f m of standing headroom under %s" % (f["name"], head, c["name"]),
                               metric=head, limit=MIN_STANDING_HEADROOM, signature="INTERIOR_LOW_HEADROOM"))
    for a in floors.values():
        for b in floors.values():
            if a is b or b["y"] <= a["y"] or not _overlap(a, b):
                continue
            c = _ceiling_over(it, a)
            if c is not None and b["y"] < c["y"] - 0.05:
                out.append(Finding("interior.self_overlap", "critical", iid,
                                   "%s (y %.2f) sits inside %s's room, below its ceiling %s (y %.2f)"
                                   % (b["name"], b["y"], a["name"], c["name"], c["y"]),
                                   signature="INTERIOR_SELF_OVERLAP", details={"pair": [b["name"], c["name"]]}))
    for pair in it.get("self_overlaps", []):
        if not any(f.check == "interior.self_overlap" and set(pair) == set(f.details.get("pair", []))
                   for f in out):
            out.append(Finding("interior.self_overlap", "critical", iid,
                               "exporter reported overlapping geometry: %s / %s" % tuple(pair),
                               signature="INTERIOR_SELF_OVERLAP", details={"pair": list(pair)}))

    # Walkable area after furnishings, connectivity and corridor width between stations.
    grids = {}
    for f in floors.values():
        furn = [fu for fu in it.get("furnishings", []) if fu.get("floor") == f["name"]]
        g = grids[f["name"]] = _Grid(f, furn)
        area = g.free_area()
        gross = (f["x1"] - f["x0"]) * (f["z1"] - f["z0"])
        meas.setdefault("walkable_m2", {})[f["name"]] = round(area, 2)
        if area < 0.35 * gross:
            out.append(Finding("interior.walkable_area", "major", iid,
                               "%s keeps %.1f of %.1f m² walkable after furnishings" % (f["name"], area, gross),
                               metric=area, limit=0.35 * gross, signature="INTERIOR_CRAMPED"))
    points: Dict[str, List[Tuple[str, Tuple[float, float]]]] = {}
    for s in it.get("stations", []):
        points.setdefault(s["floor"], []).append((s["name"], (s["at"][0], s["at"][2])))
    for r in it.get("ramps", []):
        points.setdefault(r["from_floor"], []).append((r["name"] + ".bottom", (r["bottom"][0], r["bottom"][2])))
        points.setdefault(r["to_floor"], []).append((r["name"] + ".top", (r["top"][0], r["top"][2])))
    for fname, pts in points.items():
        g = grids.get(fname)
        if g is None:
            continue
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                (na, pa), (nb, pb) = pts[i], pts[j]
                w = g.corridor_width(pa, pb)
                meas.setdefault("corridor_width", {})["%s→%s" % (na, nb)] = round(w, 2)
                if w < MIN_CORRIDOR:
                    out.append(Finding("interior.corridor_width", "critical" if w < 2 * PLAYER_RADIUS else "major",
                                       iid, "path %s → %s on %s is %.2f m wide at its narrowest"
                                       % (na, nb, fname, w), metric=w, limit=MIN_CORRIDOR,
                                       signature="INTERIOR_PINCH"))

    # Ramps and stairs: ends meet their floors, slope is walkable (issue 7).
    for r in it.get("ramps", []):
        lo, hi = floors.get(r["from_floor"]), floors.get(r["to_floor"])
        bottom, top = r["bottom"], r["top"]
        if lo is not None and bottom[1] < lo["y"] - 0.02:
            out.append(Finding("interior.ramp_floor_intersection", "critical", iid,
                               "%s bottom is %.2f m below %s: the ramp cuts into the floor"
                               % (r["name"], lo["y"] - bottom[1], lo["name"]), bottom, bottom[1] - lo["y"], 0.0,
                               "RAMP_INTERSECTS_FLOOR"))
        for end, fl, label in ((bottom, lo, "bottom"), (top, hi, "top")):
            if fl is None:
                continue
            inside = fl["x0"] - 0.05 <= end[0] <= fl["x1"] + 0.05 and fl["z0"] - 0.05 <= end[2] <= fl["z1"] + 0.05
            if not inside or abs(end[1] - fl["y"]) > 0.05:
                out.append(Finding("interior.ramp_connectivity", "critical", iid,
                                   "%s %s at %s does not meet %s (y %.2f)" % (r["name"], label,
                                                                             [round(x, 2) for x in end], fl["name"], fl["y"]),
                                   end, signature="RAMP_DISCONNECTED"))
        run = math.hypot(top[0] - bottom[0], top[2] - bottom[2])
        slope = math.degrees(math.atan2(top[1] - bottom[1], run)) if run > 1e-6 else 90.0
        meas.setdefault("ramp_slope_deg", {})[r["name"]] = round(slope, 1)
        if slope > MAX_RAMP_DEG:
            out.append(Finding("interior.ramp_slope", "major", iid,
                               "%s climbs at %.0f° (walkable limit %.0f°); it plays as a ladder or a wall"
                               % (r["name"], slope, MAX_RAMP_DEG), metric=slope, limit=MAX_RAMP_DEG,
                               signature="RAMP_TOO_STEEP"))
        if r.get("width", 1.0) < MIN_CORRIDOR:
            out.append(Finding("interior.ramp_width", "major", iid, "%s is %.2f m wide" % (r["name"], r["width"]),
                               metric=r["width"], limit=MIN_CORRIDOR, signature="INTERIOR_PINCH"))

    for d in it.get("doors", []):
        if d["width"] < MIN_DOOR[0] or d["height"] < MIN_DOOR[1]:
            out.append(Finding("interior.door_clearance", "major", iid,
                               "%s is %.2f × %.2f m (needs %.2f × %.2f m)" % (d["name"], d["width"], d["height"],
                                                                         MIN_DOOR[0], MIN_DOOR[1]),
                               metric=min(d["width"] / MIN_DOOR[0], d["height"] / MIN_DOOR[1]), limit=1.0,
                               signature="DOOR_TOO_SMALL"))

    # Seated reach and seated headroom at the controls (issue 9).
    for c in it.get("controls", []):
        sh = c["seated_shoulder"]
        d = math.dist(c["at"], sh)
        if d > SEATED_REACH:
            out.append(Finding("interior.control_reach", "major", iid,
                               "%s is %.2f m from the seated shoulder (reach %.2f m)" % (c["name"], d, SEATED_REACH),
                               c["at"], d, SEATED_REACH, "SEAT_CONTROL_MISALIGNED"))
    seen_heads = set()
    for c in it.get("controls", []):
        sh = tuple(c["seated_shoulder"])
        if sh in seen_heads:
            continue
        seen_heads.add(sh)
        head_top = sh[1] + 0.35
        over = [ce for ce in it.get("ceilings", [])
                if ce["x0"] <= sh[0] <= ce["x1"] and ce["z0"] <= sh[2] <= ce["z1"] and ce["y"] > sh[1]]
        if over:
            ce = min(over, key=lambda x: x["y"])
            gap = ce["y"] - head_top
            if gap < MIN_SEATED_HEADROOM:
                out.append(Finding("interior.seated_headroom", "major", iid,
                                   "seated head top is %.2f m from %s" % (gap, ce["name"]), sh, gap,
                                   MIN_SEATED_HEADROOM, "COCKPIT_TOO_SMALL"))

    # Visible geometry vs collision geometry (invisible walls, walk-through walls).
    for cv in it.get("collision_vs_visual", []):
        v, c = cv["visual"], cv["collision"]
        diff = max(abs(a - b) for a, b in zip(v, c))
        if diff > COLLISION_VISUAL_TOL:
            out.append(Finding("interior.collision_vs_visual", "major", iid,
                               "%s collision differs from what is drawn by up to %.2f m" % (cv["name"], diff),
                               metric=diff, limit=COLLISION_VISUAL_TOL, signature="COLLISION_VISUAL_MISMATCH"))
    return out, meas


def run_interior_suite(doc: Dict[str, Any]) -> List[Report]:
    from .suites import _tier

    reports = []
    for it in doc.get("interiors", []):
        r = Report("interior", it["id"], _tier(doc), doc.get("provenance", {}))
        r.findings, r.measurements = check_interior(it)
        reports.append(r)
    return reports
