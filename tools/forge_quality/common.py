"""Shared pieces for the Pilot 27 validators: report record, geometry helpers, document loading.

Geometry builds on tools/forge_spatial/geometry.py (upright yaw-only boxes, Unity metres, Y up).
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

_TOOLS = Path(__file__).resolve().parents[1]
if str(_TOOLS) not in sys.path:
    sys.path.insert(0, str(_TOOLS))

from forge_spatial.findings import Finding  # noqa: E402
from forge_spatial.geometry import Box, Vec3, box_from_json, v_add, v_len, v_scale, v_sub  # noqa: E402,F401

__all__ = ["Finding", "Box", "Vec3", "QReport", "box_from_json", "segment_hits_box", "ray_box_distance",
           "boxes_overlap", "lateral_clearance", "vertical_clearance", "solids"]


@dataclass
class QReport:
    validator: str
    subject: str
    findings: List[Finding] = field(default_factory=list)
    measurements: Dict[str, Any] = field(default_factory=dict)

    @property
    def blocking(self) -> List[Finding]:
        return [f for f in self.findings if f.severity in ("critical", "major")]

    @property
    def status(self) -> str:
        return "fail" if self.blocking else "pass"

    def signatures(self, blocking_only: bool = True) -> set:
        return {f.signature for f in (self.blocking if blocking_only else self.findings)}

    def to_json(self) -> Dict[str, Any]:
        return {"validator": self.validator, "subject": self.subject, "status": self.status,
                "measurements": self.measurements, "findings": [f.to_json() for f in self.findings]}


def solids(boxes: Iterable[Box], ignore: Sequence[str] = ()) -> List[Box]:
    ig = set(ignore)
    return [b for b in boxes if b.kind in ("solid", "walkable") and b.name not in ig]


def ray_box_distance(box: Box, origin: Vec3, direction: Vec3, max_dist: float) -> Optional[float]:
    """Distance along a ray to an upright yaw box (slab method in box space), or None.

    A ray starting inside the box returns 0 (the body is already in contact), unlike Unity's
    Physics.Raycast: these checks measure clearance, not what a probe reports.
    """
    o = box.to_local(origin)
    r = math.radians(-box.yaw)
    c, s = math.cos(r), math.sin(r)
    d = (direction[0] * c + direction[2] * s, direction[1], -direction[0] * s + direction[2] * c)
    tmin, tmax = 0.0, max_dist
    for i in range(3):
        half = box.size[i] * 0.5
        if abs(d[i]) < 1e-12:
            if abs(o[i]) > half:
                return None
            continue
        t1 = (-half - o[i]) / d[i]
        t2 = (half - o[i]) / d[i]
        if t1 > t2:
            t1, t2 = t2, t1
        tmin = max(tmin, t1)
        tmax = min(tmax, t2)
        if tmin > tmax:
            return None
    return tmin


def segment_hits_box(box: Box, a: Vec3, b: Vec3, shrink: float = 0.0) -> bool:
    seg = v_sub(b, a)
    length = v_len(seg)
    if length < 1e-9:
        return box.contains(a, -shrink)
    if shrink:
        box = Box(box.name, box.center, tuple(max(0.0, x - 2 * shrink) for x in box.size), box.yaw, box.kind)
    t = ray_box_distance(box, a, v_scale(seg, 1.0 / length), length)
    return t is not None and t < length - 1e-6


def _corners_xz(b: Box) -> List[Tuple[float, float]]:
    r = math.radians(b.yaw)
    c, s = math.cos(r), math.sin(r)
    hx, hz = b.size[0] * 0.5, b.size[2] * 0.5
    out = []
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        lx, lz = sx * hx, sz * hz
        out.append((b.center[0] + lx * c + lz * s, b.center[2] - lx * s + lz * c))
    return out


def boxes_overlap(a: Box, b: Box, margin: float = 0.0) -> float:
    """Overlap volume estimate (0 when apart). Exact on Y, separating-axis test on XZ.

    The XZ overlap area is estimated by sampling, which is accurate to a few percent and enough
    to rank overlaps; zero is exact.
    """
    y_over = min(a.top, b.top) - max(a.bottom, b.bottom) + margin
    if y_over <= 0:
        return 0.0
    ca, cb = _corners_xz(a), _corners_xz(b)
    for poly in (ca, cb):
        for i in range(4):
            x1, z1 = poly[i]
            x2, z2 = poly[(i + 1) % 4]
            ax, az = -(z2 - z1), x2 - x1
            n = math.hypot(ax, az) or 1.0
            ax, az = ax / n, az / n  # unit axis, so the margin is in metres
            pa = [ax * x + az * z for x, z in ca]
            pb = [ax * x + az * z for x, z in cb]
            if max(pa) + margin < min(pb) or max(pb) + margin < min(pa):
                return 0.0
    n = 8
    inside = 0
    for i in range(n):
        for k in range(n):
            lx = (-0.5 + (i + 0.5) / n) * a.size[0]
            lz = (-0.5 + (k + 0.5) / n) * a.size[2]
            r = math.radians(a.yaw)
            c, s = math.cos(r), math.sin(r)
            p = (a.center[0] + lx * c + lz * s, 0.0, a.center[2] - lx * s + lz * c)
            if b.contains_xz(p, margin):
                inside += 1
    area = a.size[0] * a.size[2] * inside / (n * n)
    if inside == 0:
        area = 1e-4  # separated axes not found yet the samples missed: a sliver overlap
    return area * y_over


def lateral_clearance(boxes: Sequence[Box], point: Vec3, forward: Vec3, max_dist: float = 10.0) -> Tuple[float, float]:
    """Free distance to the left and right of ``point``, perpendicular to ``forward`` on XZ."""
    fx, fz = forward[0], forward[2]
    n = math.hypot(fx, fz) or 1.0
    right = (fz / n, 0.0, -fx / n)
    left = (-right[0], 0.0, -right[2])
    out = []
    for d in (left, right):
        best = max_dist
        for b in boxes:
            t = ray_box_distance(b, point, d, max_dist)
            if t is not None:
                best = min(best, t)
        out.append(best)
    return out[0], out[1]


def vertical_clearance(boxes: Sequence[Box], point: Vec3, max_dist: float = 10.0) -> float:
    best = max_dist
    for b in boxes:
        t = ray_box_distance(b, point, (0.0, 1.0, 0.0), max_dist)
        if t is not None:
            best = min(best, t)
    return best
