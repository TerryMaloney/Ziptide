"""Tiny 3-vector helpers (tuples of floats). Y is up, metres."""

from __future__ import annotations

import math

Vec = tuple


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    return math.sqrt(dot(a, a))


def dist(a, b):
    return norm(sub(a, b))


def dist_xz(a, b):
    return math.hypot(a[0] - b[0], a[2] - b[2])


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def angle_deg(a, b, c):
    """Angle at b between segments b->a and b->c, in degrees (180 = straight)."""
    u, v = sub(a, b), sub(c, b)
    nu, nv = norm(u), norm(v)
    if nu < 1e-9 or nv < 1e-9:
        return 180.0
    cosv = max(-1.0, min(1.0, dot(u, v) / (nu * nv)))
    return math.degrees(math.acos(cosv))


def rot_y(p, yaw_deg):
    """Rotate p about +Y by yaw degrees (Unity convention: positive yaw turns +Z toward +X)."""
    r = math.radians(yaw_deg)
    c, s = math.cos(r), math.sin(r)
    return (p[0] * c + p[2] * s, p[1], -p[0] * s + p[2] * c)


def to_world(local, origin, yaw_deg):
    return add(origin, rot_y(local, yaw_deg))


def point_in_box(p, lo, hi, margin=0.0):
    return all(lo[i] + margin < p[i] < hi[i] - margin for i in range(3))


def median(values):
    vals = sorted(values)
    n = len(vals)
    if n == 0:
        return 0.0
    mid = n // 2
    return vals[mid] if n % 2 else 0.5 * (vals[mid - 1] + vals[mid])
