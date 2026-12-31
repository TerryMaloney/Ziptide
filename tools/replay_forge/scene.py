"""Read box bounds out of a committed .unity file, read-only. Evidence for the layout candidates.

The committed ToxicCity.unity is an OLDER bake than today's worldspec, so it shows how the builder
behaves, not where today's objects stand.
"""
import re

from .layout import ROOT

SCENE = "Ziptide/Assets/Ziptide/Scenes/ToxicCity.unity"


def _rot(q, p):
    x, y, z, w = q
    a = (2 * (y * p[2] - z * p[1]), 2 * (z * p[0] - x * p[2]), 2 * (x * p[1] - y * p[0]))
    return (p[0] + w * a[0] + y * a[2] - z * a[1], p[1] + w * a[1] + z * a[0] - x * a[2],
            p[2] + w * a[2] + x * a[1] - y * a[0])


def boxes(pattern, path=ROOT / SCENE):
    """World bounds of every cube whose name matches, with its parent's name and whether it is solid."""
    text = path.read_text(encoding="utf-8")
    names, moves, solid = {}, {}, set()
    owner = lambda b: re.search(r"m_GameObject: \{fileID: (-?\d+)", b)[1]
    vec = lambda b, f: tuple(float(v.split(":")[1]) for v in re.search(f + r": \{([^}]*)\}", b)[1].split(","))
    for kind, oid, body in re.findall(r"--- !u!(\d+) &(-?\d+)[^\n]*\n(.*?)(?=--- !u!|\Z)", text, re.S):
        if kind == "1":
            names[oid] = re.search(r"m_Name: (.*)", body)[1]
        elif kind == "4" and "m_LocalPosition" in body:
            moves[oid] = (owner(body), re.search(r"m_Father: \{fileID: (-?\d+)", body)[1],
                          vec(body, "m_LocalPosition"), vec(body, "m_LocalRotation"), vec(body, "m_LocalScale"))
        elif kind == "65" and "m_IsTrigger: 0" in body and "m_Enabled: 1" in body:
            solid.add(owner(body))
    out = []
    for oid, (go, father, *_rest) in moves.items():
        if not re.fullmatch(pattern, names.get(go, "")):
            continue
        pts = []
        for corner in [(a, b, c) for a in (-.5, .5) for b in (-.5, .5) for c in (-.5, .5)]:
            p, at = corner, oid
            while at in moves:
                _, up, pos, q, s = moves[at]
                p = _rot(q, tuple(i * j for i, j in zip(p, s)))
                p, at = tuple(i + j for i, j in zip(p, pos)), up
            pts.append(p)
        out.append(dict(name=names[go], parent=names.get(moves[father][0], "") if father in moves else "", solid=go in solid,
                        minXYZ=[round(min(p[k] for p in pts), 2) for k in range(3)],
                        maxXYZ=[round(max(p[k] for p in pts), 2) for k in range(3)]))
    return sorted(out, key=lambda r: (r["parent"], r["name"]))
