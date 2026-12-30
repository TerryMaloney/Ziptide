"""Spatial intelligence: footprints, corridors, swept volumes, clearance and moving obstacles.

Section 4 of Pilot 65. Plan view (x, z) in metres, axis-aligned rectangles for footprints, because
CityBuilder places hero buildings and landmarks axis-aligned and builds every connection as one
straight slab between two district anchors (Editor/Patching/CityBuilder.cs BuildConnection). The same
checks run on generated worlds and on a real docs/worldspecs/*.spec.json (read-only import).

This module works at the layout level. PR #139's motion checker works at the joint level; the bridge
between them is export_motion_environment(), which writes PR #139's `environment` block
(floorY + axis-aligned colliders with allowJoints) for any region, so a character clip can be checked
against the real set dressing around it.
"""

from __future__ import annotations

import math

from .tables import AGENT_CLASSES, ROUTE_MIN_CLEAR_M


def rect(cx: float, cz: float, sx: float, sz: float) -> dict:
    return {"cx": float(cx), "cz": float(cz), "sx": float(sx), "sz": float(sz)}


def rect_bounds(r: dict) -> tuple[float, float, float, float]:
    return (r["cx"] - r["sx"] / 2, r["cz"] - r["sz"] / 2, r["cx"] + r["sx"] / 2, r["cz"] + r["sz"] / 2)


def inflate(r: dict, m: float) -> dict:
    return rect(r["cx"], r["cz"], r["sx"] + 2 * m, r["sz"] + 2 * m)


def point_in_rect(p, r: dict) -> bool:
    x0, z0, x1, z1 = rect_bounds(r)
    return x0 <= p[0] <= x1 and z0 <= p[1] <= z1


def rect_overlap(a: dict, b: dict) -> tuple[float, float]:
    """Return (overlap_x, overlap_z); both > 0 means the rectangles overlap."""
    ax0, az0, ax1, az1 = rect_bounds(a)
    bx0, bz0, bx1, bz1 = rect_bounds(b)
    return (min(ax1, bx1) - max(ax0, bx0), min(az1, bz1) - max(az0, bz0))


def segment_rect_clip(a, b, r: dict):
    """Liang-Barsky: the part of segment a->b inside rect r, as (t0, t1) or None."""
    x0, z0, x1, z1 = rect_bounds(r)
    dx, dz = b[0] - a[0], b[1] - a[1]
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dz, a[1] - z0), (dz, z1 - a[1])):
        if abs(p) < 1e-12:
            if q < 0:
                return None
            continue
        t = q / p
        if p < 0:
            if t > t1:
                return None
            t0 = max(t0, t)
        else:
            if t < t0:
                return None
            t1 = min(t1, t)
    return (t0, t1) if t1 > t0 else None


def seg_len(a, b) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def point_seg_dist(p, a, b) -> float:
    dx, dz = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dz * dz
    if L2 < 1e-12:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / L2))
    return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dz))


def path_point(path, s: float):
    """Point at arc length s along a polyline (clamped)."""
    if s <= 0:
        return tuple(path[0])
    acc = 0.0
    for i in range(len(path) - 1):
        L = seg_len(path[i], path[i + 1])
        if acc + L >= s and L > 0:
            t = (s - acc) / L
            return (path[i][0] + t * (path[i + 1][0] - path[i][0]), path[i][1] + t * (path[i + 1][1] - path[i][1]))
        acc += L
    return tuple(path[-1])


def path_length(path) -> float:
    return sum(seg_len(path[i], path[i + 1]) for i in range(len(path) - 1))


# --- Checks ---------------------------------------------------------------------------------
# Each check returns findings: {code, severity, subjects, measured, threshold, note}.

def _f(code, severity, subjects, measured=None, threshold=None, note="", **extra):
    out = {"code": code, "severity": severity, "subjects": list(subjects), "measured": measured or {},
           "threshold": threshold or {}, "note": note}
    out.update(extra)
    return out


def _exception(exceptions, a, b) -> bool:
    return any({a, b} == {x, y} for x, y in exceptions)


def check_footprints(footprints: list[dict], exceptions=(), tol_m: float = 0.05) -> list[dict]:
    """footprint_overlap: two solid footprints share floor area (contact exceptions excluded)."""
    out = []
    fp = sorted(footprints, key=lambda f: f["id"])
    for i in range(len(fp)):
        for j in range(i + 1, len(fp)):
            a, b = fp[i], fp[j]
            if _exception(exceptions, a["id"], b["id"]):
                continue
            ox, oz = rect_overlap(a["rect"], b["rect"])
            if ox > tol_m and oz > tol_m:
                out.append(_f("footprint_overlap", "fail", [a["id"], b["id"]],
                              {"overlapXM": round(ox, 3), "overlapZM": round(oz, 3)}, {"tolM": tol_m},
                              anchored=bool(a.get("pinned") and b.get("pinned"))))
    return out


def check_corridors(corridors: list[dict], footprints: list[dict], hazards: list[dict],
                    exceptions=()) -> list[dict]:
    """route_through_footprint, route_crosses_hazard_unrailed, route_clearance."""
    out = []
    for c in sorted(corridors, key=lambda c: c["id"]):
        a, b = c["a"], c["b"]
        L = seg_len(a, b)
        half = c["widthM"] / 2.0
        # Swept volume: the walkable slab is the segment swept by half its width.
        for f in footprints:
            if f["id"] in c.get("endpointsOwn", ()) or _exception(exceptions, c["id"], f["id"]):
                continue
            clip = segment_rect_clip(a, b, inflate(f["rect"], half - 0.01))
            if clip:
                inside = (clip[1] - clip[0]) * L
                if inside > 0.25:
                    out.append(_f("route_through_footprint", "fail", [c["id"], f["id"]],
                                  {"insideM": round(inside, 2)}, {"maxInsideM": 0.25},
                                  "the corridor slab, swept by its half-width, enters a solid footprint",
                                  anchored=bool(f.get("pinned") and c.get("pinned"))))
        if not c.get("railed"):
            for h in hazards:
                clip = segment_rect_clip(a, b, h["rect"])
                if clip and (clip[1] - clip[0]) * L > 0.5:
                    out.append(_f("route_crosses_hazard_unrailed", "warn", [c["id"], h["id"]],
                                  {"overHazardM": round((clip[1] - clip[0]) * L, 2)}, {"railedKinds": "bridge, elevated, tier>0"},
                                  "a ground-level slab crosses a hazard volume with no railings",
                                  anchored=bool(c.get("pinned"))))
        users = c.get("users") or ["player", "npc"]
        widest = max(AGENT_CLASSES.get(u, 0.3) for u in users)
        need = 2 * (widest + ROUTE_MIN_CLEAR_M)
        if c["widthM"] < need:
            out.append(_f("route_clearance", "fail", [c["id"]], {"widthM": c["widthM"]},
                          {"minWidthM": round(need, 2), "widestAgent": widest},
                          anchored=bool(c.get("pinned"))))
    return out


def check_zones(zones: list[dict], spawn, safe_radius_m: float, hazards: list[dict], decks=()) -> list[dict]:
    out = []
    for z in sorted(zones, key=lambda z: z["id"]):
        d = math.hypot(z["pos"][0] - spawn[0], z["pos"][1] - spawn[1]) - z["radiusM"]
        if z.get("hostile") is True and d < safe_radius_m:
            out.append(_f("hostile_near_spawn", "fail", [z["id"]], {"distanceM": round(d, 2)},
                          {"safeRadiusM": safe_radius_m}, anchored=bool(z.get("pinned"))))
        on_deck = any(point_in_rect(z["pos"], d["rect"]) for d in decks)
        for h in ([] if on_deck else hazards):
            if point_in_rect(z["pos"], h["rect"]):
                out.append(_f("zone_center_in_hazard", "warn", [z["id"], h["id"]], {}, {},
                              "creatures spawn inside a hazard volume", anchored=bool(z.get("pinned"))))
    return out


def check_items(items: list[dict], walkable: list[dict], corridors: list[dict]) -> list[dict]:
    """item_off_walkable: an item is outside every walkable area this layout knows about."""
    out = []
    for it in sorted(items, key=lambda i: i["id"]):
        p = it["pos"]
        ok = any(point_in_rect(p, w["rect"]) for w in walkable)
        if not ok:
            ok = any(point_seg_dist(p, c["a"], c["b"]) <= c["widthM"] / 2 + 0.5 for c in corridors)
        if not ok:
            out.append(_f("item_off_walkable", "info", [it["id"]], {"pos": [round(p[0], 1), round(p[1], 1)]}, {},
                          "not inside any district, region or corridor this layout knows; walkable only if other "
                          "terrain covers it", anchored=bool(it.get("pinned"))))
    return out


def agent_pos(agent: dict, t: float):
    s = (t - agent.get("startS", 0.0)) * agent["speedMps"]
    if s < 0:
        return None
    L = agent.get("_len") or path_length(agent["path"])
    if agent.get("loop") and L > 0:
        s = s % L
    elif s > L:
        return None
    return path_point(agent["path"], s)


def check_moving(agents: list[dict], footprints: list[dict], exceptions=(), horizon_s: float = 120.0,
                 dt: float = 0.5) -> list[dict]:
    """swept_collision (static) and moving_conflict (two agents in the same place at the same time)."""
    out = []
    for ag in agents:
        ag["_len"] = path_length(ag["path"])
    for ag in sorted(agents, key=lambda a: a["id"]):
        r = AGENT_CLASSES.get(ag["class"], 0.3)
        for i in range(len(ag["path"]) - 1):
            a, b = ag["path"][i], ag["path"][i + 1]
            for f in footprints:
                if f["id"] in ag.get("allowInside", ()) or _exception(exceptions, ag["id"], f["id"]):
                    continue
                clip = segment_rect_clip(a, b, inflate(f["rect"], r))
                if clip and (clip[1] - clip[0]) * seg_len(a, b) > 0.1:
                    out.append(_f("swept_collision", "fail", [ag["id"], f["id"]],
                                  {"segment": i, "insideM": round((clip[1] - clip[0]) * seg_len(a, b), 2)},
                                  {"agentRadiusM": r}))
                    break
    ids = sorted(agents, key=lambda a: a["id"])
    steps = int(horizon_s / dt)
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            A, B = ids[i], ids[j]
            if _exception(exceptions, A["id"], B["id"]):
                continue
            rr = AGENT_CLASSES.get(A["class"], 0.3) + AGENT_CLASSES.get(B["class"], 0.3)
            worst, worst_t = None, None
            for k in range(steps + 1):
                t = k * dt
                pa, pb = agent_pos(A, t), agent_pos(B, t)
                if pa is None or pb is None:
                    continue
                d = math.hypot(pa[0] - pb[0], pa[1] - pb[1])
                if worst is None or d < worst:
                    worst, worst_t = d, t
            if worst is not None and worst < rr:
                out.append(_f("moving_conflict", "fail", [A["id"], B["id"]],
                              {"minDistanceM": round(worst, 3), "atS": worst_t}, {"sumRadiiM": rr},
                              "two moving agents occupy the same space at the same time"))
    for ag in agents:
        ag.pop("_len", None)
    return out


def export_motion_environment(footprints: list[dict], floor_y: float = 0.0, region_rect: dict | None = None,
                              height_m: float = 3.0, allow: dict | None = None) -> dict:
    """PR #139 ziptide.motion_clip/1 `environment` block (floorY + AABB colliders with allowJoints)."""
    cols = []
    for f in sorted(footprints, key=lambda f: f["id"]):
        if region_rect is not None:
            ox, oz = rect_overlap(f["rect"], region_rect)
            if ox <= 0 or oz <= 0:
                continue
        x0, z0, x1, z1 = rect_bounds(f["rect"])
        h = f.get("heightM", height_m)
        cols.append({"id": f["id"], "min": [round(x0, 3), round(floor_y, 3), round(z0, 3)],
                     "max": [round(x1, 3), round(floor_y + h, 3), round(z1, 3)],
                     "allowJoints": list((allow or {}).get(f["id"], []))})
    return {"floorY": floor_y, "colliders": cols}


def nudge_out(f: dict, others: list[dict], blockers_rects: list[dict], step: float = 0.5, max_steps: int = 80):
    """Deterministic repair: walk the footprint outward on a fixed spiral until it is clear."""
    base = (f["rect"]["cx"], f["rect"]["cz"])
    for k in range(1, max_steps + 1):
        ang = k * 2.399963  # golden angle, deterministic
        rad = step * math.sqrt(k) * 2
        cand = rect(base[0] + rad * math.cos(ang), base[1] + rad * math.sin(ang), f["rect"]["sx"], f["rect"]["sz"])
        clear = True
        for o in others:
            ox, oz = rect_overlap(cand, o["rect"])
            if ox > 0.05 and oz > 0.05:
                clear = False
                break
        if clear:
            for br in blockers_rects:
                ox, oz = rect_overlap(cand, br)
                if ox > 0 and oz > 0:
                    clear = False
                    break
        if clear:
            return cand
    return None


def replan_path(start, goal, footprints: list[dict], radius: float, allow=(), cell: float = 1.0, margin: float = 25.0,
                max_nodes: int = 40000):
    """Grid A* around inflated footprints, then string-pulled. Deterministic. Returns a polyline or None.
    The layout-level stand-in for a navmesh query (Recast erodes walkable area by the agent radius [LU20])."""
    import heapq
    x0 = min(start[0], goal[0]) - margin
    z0 = min(start[1], goal[1]) - margin
    x1 = max(start[0], goal[0]) + margin
    z1 = max(start[1], goal[1]) + margin
    nx, nz = int((x1 - x0) / cell) + 1, int((z1 - z0) / cell) + 1
    pad = radius + cell * 0.75  # conservative: a straight hop between free cell centres stays clear
    blocked_rects = [inflate(f["rect"], pad) for f in footprints if f["id"] not in allow]
    grid = set()
    for r in blocked_rects:
        bx0, bz0, bx1, bz1 = rect_bounds(r)
        for i in range(max(0, int((bx0 - x0) / cell)), min(nx, int((bx1 - x0) / cell) + 2)):
            for j in range(max(0, int((bz0 - z0) / cell)), min(nz, int((bz1 - z0) / cell) + 2)):
                if point_in_rect((x0 + i * cell, z0 + j * cell), r):
                    grid.add((i, j))

    def to_ij(p):
        return (int(round((p[0] - x0) / cell)), int(round((p[1] - z0) / cell)))

    s, g = to_ij(start), to_ij(goal)

    def free(n):
        return n in (s, g) or n not in grid

    openh = [(0.0, 0.0, s)]
    came, gs = {}, {s: 0.0}
    seen = 0
    while openh:
        _, gc, cur = heapq.heappop(openh)
        if cur == g:
            break
        seen += 1
        if seen > max_nodes:
            return None
        for di, dj, c in ((1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)):
            n = (cur[0] + di, cur[1] + dj)
            if not (0 <= n[0] < nx and 0 <= n[1] < nz) or not free(n):
                continue
            ng = gc + c
            if ng < gs.get(n, 1e18):
                gs[n] = ng
                came[n] = cur
                h = math.hypot(g[0] - n[0], g[1] - n[1])
                heapq.heappush(openh, (ng + h, ng, n))
    if g not in came and g != s:
        return None
    cells = [g]
    while cells[-1] != s:
        cells.append(came[cells[-1]])
    cells.reverse()
    pts = [tuple(start)] + [(x0 + i * cell, z0 + j * cell) for i, j in cells[1:-1]] + [tuple(goal)]

    def clear(a, b):
        L = seg_len(a, b)
        for r in blocked_rects:
            clip = segment_rect_clip(a, b, r)
            if clip and (clip[1] - clip[0]) * L > 0.05:
                # endpoints may sit inside their own allowed building; those rects are already excluded
                return False
        return True

    out = [pts[0]]
    k = 0
    while k < len(pts) - 1:
        j = len(pts) - 1
        while j > k + 1 and not clear(pts[k], pts[j]):
            j -= 1
        out.append(pts[j])
        k = j
    return [[round(p[0], 3), round(p[1], 3)] for p in out]
