"""Small, dependency-free geometry used by the Forge V2 spatial checks.

Everything is in Unity world metres with Y up. Boxes are upright oriented boxes (yaw only), which
is what the Unity measurement exporter writes for BoxColliders and renderer bounds. That keeps the
maths exact for the cases the checks care about (roofs, walls, decks, ramps, cables, rider capsules)
without pulling numpy into CI.

Ray semantics deliberately copy Unity's Physics.Raycast for convex colliders: a ray that STARTS
inside a box does not report that box. That single rule is why a vehicle can drive through a tall
building but pops on top of a short one, so the simulator must model it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Iterable, List, Optional, Sequence, Tuple

Vec3 = Tuple[float, float, float]


def v_add(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_scale(a: Vec3, s: float) -> Vec3:
    return (a[0] * s, a[1] * s, a[2] * s)


def v_len(a: Vec3) -> float:
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def v_lerp(a: Vec3, b: Vec3, t: float) -> Vec3:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def v_dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_norm(a: Vec3) -> Vec3:
    n = v_len(a)
    return (0.0, 0.0, 0.0) if n < 1e-9 else (a[0] / n, a[1] / n, a[2] / n)


def yaw_forward(yaw_deg: float) -> Vec3:
    """Unity forward (+Z) rotated by yaw about +Y (clockwise seen from above, like Unity)."""
    r = math.radians(yaw_deg)
    return (math.sin(r), 0.0, math.cos(r))


@dataclass(frozen=True)
class Box:
    """Upright oriented box. ``size`` is full extents; ``yaw`` in degrees about +Y."""

    name: str
    center: Vec3
    size: Vec3
    yaw: float = 0.0
    kind: str = "solid"          # solid | walkable | water | trigger | ui | visual
    tags: Tuple[str, ...] = field(default_factory=tuple)
    basis: Tuple[Vec3, ...] = ()

    def vertical_range(self, p: Vec3) -> Optional[Tuple[float, float]]:
        if not self.basis:
            return (self.bottom, self.top) if self.contains_xz(p) else None
        lo, hi = -math.inf, math.inf
        for axis, width in zip(self.basis, self.size):
            offset = (p[0]-self.center[0])*axis[0] + (p[2]-self.center[2])*axis[2]
            if abs(axis[1]) < 1e-7:
                if abs(offset) > width/2:
                    return None
                continue
            a, b = sorted(self.center[1]+(edge-offset)/axis[1] for edge in (-width/2,width/2))
            lo, hi = max(a,lo),min(b,hi)
            if lo > hi:
                return None
        return (lo,hi)

    @property
    def top(self) -> float:
        return self.center[1] + self.size[1] * 0.5

    @property
    def bottom(self) -> float:
        return self.center[1] - self.size[1] * 0.5

    def to_local(self, p: Vec3) -> Vec3:
        d = v_sub(p, self.center)
        if self.basis:
            return tuple(axis[0]*d[0]+axis[1]*d[1]+axis[2]*d[2] for axis in self.basis)
        r = math.radians(-self.yaw)
        c, s = math.cos(r), math.sin(r)
        # inverse yaw rotation (Unity yaw is clockwise from above: x' = x cos + z sin)
        return (d[0] * c + d[2] * s, d[1], -d[0] * s + d[2] * c)

    def contains_xz(self, p: Vec3, margin: float = 0.0) -> bool:
        if self.basis and not margin:
            return self.vertical_range(p) is not None
        lx, _, lz = self.to_local(p)
        return abs(lx) <= self.size[0] * 0.5 + margin and abs(lz) <= self.size[2] * 0.5 + margin

    def contains(self, p: Vec3, margin: float = 0.0) -> bool:
        lx, ly, lz = self.to_local(p)
        return (abs(lx) <= self.size[0] * 0.5 + margin and abs(ly) <= self.size[1] * 0.5 + margin
                and abs(lz) <= self.size[2] * 0.5 + margin)

    def distance(self, p: Vec3) -> float:
        """Euclidean distance from a point to the box (0 inside)."""
        lx, ly, lz = self.to_local(p)
        dx = max(abs(lx) - self.size[0] * 0.5, 0.0)
        dy = max(abs(ly) - self.size[1] * 0.5, 0.0)
        dz = max(abs(lz) - self.size[2] * 0.5, 0.0)
        return math.sqrt(dx * dx + dy * dy + dz * dz)

    def footprint_area(self) -> float:
        return self.size[0] * self.size[2]


@dataclass(frozen=True)
class RayHit:
    box: Box
    point_y: float
    distance: float


def raycast_down(boxes: Iterable[Box], origin: Vec3, max_distance: float,
                 ignore: Optional[Sequence[str]] = None, include_triggers: bool = False) -> List[RayHit]:
    """All hits of a vertical downward ray, nearest first, with Unity's start-inside rule."""
    ignore = set(ignore or ())
    hits: List[RayHit] = []
    for b in boxes:
        if b.name in ignore or b.kind in ("visual", "ui"):
            continue
        if b.kind == "trigger" and not include_triggers:
            continue
        interval = b.vertical_range(origin)
        if interval is None:
            continue
        bottom, top = interval
        if bottom < origin[1] < top:
            continue  # ray starts inside a convex collider: Unity reports no hit for it
        if top > origin[1]:
            continue  # entirely above the origin
        dist = origin[1] - top
        if dist <= max_distance:
            hits.append(RayHit(b, top, dist))
    hits.sort(key=lambda h: h.distance)
    return hits


@dataclass(frozen=True)
class Capsule:
    """Vertical-ish capsule from ``a`` to ``b`` with ``radius`` (rider body, head, arm reach)."""

    a: Vec3
    b: Vec3
    radius: float

    def samples(self, step: float = 0.1) -> List[Vec3]:
        n = max(1, int(math.ceil(v_len(v_sub(self.b, self.a)) / step)))
        return [v_lerp(self.a, self.b, i / n) for i in range(n + 1)]


def capsule_box_clearance(c: Capsule, box: Box, step: float = 0.1) -> float:
    """Signed clearance: distance from capsule surface to box (negative = penetration)."""
    best = math.inf
    for p in c.samples(step):
        d = box.distance(p)
        if d <= 0.0:
            # penetration depth estimate: how far inside along the shallowest local axis
            lx, ly, lz = box.to_local(p)
            depth = min(box.size[0] * 0.5 - abs(lx), box.size[1] * 0.5 - abs(ly), box.size[2] * 0.5 - abs(lz))
            best = min(best, -depth - c.radius)
        else:
            best = min(best, d - c.radius)
    return best


def polyline_points(points: Sequence[Vec3], step: float) -> List[Tuple[float, Vec3, Vec3]]:
    """Resample a polyline: (distance_along, point, unit_tangent)."""
    out: List[Tuple[float, Vec3, Vec3]] = []
    travelled = 0.0
    for i in range(len(points) - 1):
        a, b = points[i], points[i + 1]
        seg = v_sub(b, a)
        length = v_len(seg)
        if length < 1e-9:
            continue
        tangent = v_scale(seg, 1.0 / length)
        n = max(1, int(math.ceil(length / step)))
        for k in range(n):
            t = k / n
            out.append((travelled + length * t, v_lerp(a, b, t), tangent))
        travelled += length
    if points:
        last_t = out[-1][2] if out else (0.0, 0.0, 1.0)
        out.append((travelled, points[-1], last_t))
    return out


def box_from_json(d: dict) -> Box:
    return Box(
        name=str(d["name"]),
        center=tuple(float(x) for x in d["center"]),  # type: ignore[arg-type]
        size=tuple(float(x) for x in d["size"]),  # type: ignore[arg-type]
        yaw=float(d.get("yaw", 0.0)),
        kind=str(d.get("kind", "solid")),
        tags=tuple(d.get("tags", ())),
        basis=tuple(tuple(float(x) for x in axis) for axis in (d.get("basis") or [])),
    )
