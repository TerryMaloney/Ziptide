"""Load and validate a sampled motion clip (`ziptide.motion_clip/1`).

A clip is baked world-space joint positions per frame (what Blender or a Unity editor bake can
export), plus optional prop tracks, an environment, and the authored intent the checks need:
contact windows, tool attachments, hand-offs and allowed slides. Positions only, no rotations,
so any exporter can produce it. See docs/production/performance_forge/contracts/motion_qa_contract.json.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

CLIP_SCHEMA = "ziptide.motion_clip/1"
SOURCE_KINDS = ("synthetic", "blender_export", "unity_editor_bake", "quest_capture")
CONTACT_KINDS = ("plant", "grip", "touch")


class ClipError(ValueError):
    pass


def _vec(v, where):
    if not (isinstance(v, (list, tuple)) and len(v) == 3 and all(isinstance(x, (int, float)) for x in v)):
        raise ClipError(f"{where}: expected [x, y, z], got {v!r}")
    return (float(v[0]), float(v[1]), float(v[2]))


def _frames(span, n, where):
    if not (isinstance(span, (list, tuple)) and len(span) == 2):
        raise ClipError(f"{where}: frames must be [start, end]")
    s, e = int(span[0]), int(span[1])
    if not (0 <= s <= e < n):
        raise ClipError(f"{where}: frames {span} outside 0..{n - 1}")
    return (s, e)


class Clip:
    """Validated, read-only view of a clip."""

    def __init__(self, data: dict, path: Path | None = None):
        self.raw = data
        self.path = path
        if data.get("schema") != CLIP_SCHEMA:
            raise ClipError(f"schema must be {CLIP_SCHEMA!r}")
        self.clip_id = str(data.get("clipId") or "")
        if not self.clip_id:
            raise ClipError("clipId is required")
        self.subject = str(data.get("subject") or self.clip_id)
        src = data.get("source") or {}
        self.source_kind = src.get("kind", "synthetic")
        if self.source_kind not in SOURCE_KINDS:
            raise ClipError(f"source.kind must be one of {SOURCE_KINDS}")
        self.fps = float(data.get("fps") or 0)
        if self.fps <= 0:
            raise ClipError("fps must be > 0")
        self.loop = bool(data.get("loop", False))
        self.in_place = bool(data.get("inPlace", False))
        self.performer = data.get("performer")

        skel = data.get("skeleton") or {}
        joints = skel.get("joints") or []
        if not joints:
            raise ClipError("skeleton.joints is empty")
        self.joints = {}
        for j in joints:
            name = j.get("name")
            if not name or name in self.joints:
                raise ClipError(f"joint name missing or duplicated: {name!r}")
            self.joints[name] = {"parent": j.get("parent"), "role": j.get("role"),
                                 "contactOffsetM": float(j.get("contactOffsetM", 0.0))}
        for name, j in self.joints.items():
            if j["parent"] is not None and j["parent"] not in self.joints:
                raise ClipError(f"joint {name}: parent {j['parent']!r} not in skeleton")
        self.hinges = skel.get("hinges") or []
        for h in self.hinges:
            for jn in list(h.get("joints", [])) + list(h.get("axisFrom", [])):
                if jn not in self.joints:
                    raise ClipError(f"hinge {h.get('id')}: joint {jn!r} not in skeleton")

        tracks = data.get("tracks") or {}
        self.n = None
        self.tracks = {}
        for name in self.joints:
            if name not in tracks:
                raise ClipError(f"tracks: no track for joint {name!r}")
            seq = [_vec(p, f"tracks.{name}[{i}]") for i, p in enumerate(tracks[name])]
            if self.n is None:
                self.n = len(seq)
            elif len(seq) != self.n:
                raise ClipError(f"tracks.{name}: {len(seq)} frames, expected {self.n}")
            self.tracks[name] = seq
        if not self.n or self.n < 3:
            raise ClipError("a clip needs at least 3 frames")
        declared = data.get("frameCount")
        if declared is not None and int(declared) != self.n:
            raise ClipError(f"frameCount {declared} does not match the tracks ({self.n})")

        self.props = {}
        for pid, seq in (data.get("props") or {}).items():
            pts = [_vec(p, f"props.{pid}[{i}]") for i, p in enumerate(seq)]
            if len(pts) != self.n:
                raise ClipError(f"props.{pid}: {len(pts)} frames, expected {self.n}")
            self.props[pid] = pts

        env = data.get("environment") or {}
        self.floor_y = env.get("floorY")
        self.floor_y = None if self.floor_y is None else float(self.floor_y)
        self.colliders = []
        for c in env.get("colliders") or []:
            self.colliders.append({"id": c["id"], "min": _vec(c["min"], f"collider {c['id']}.min"),
                                   "max": _vec(c["max"], f"collider {c['id']}.max"),
                                   "allowJoints": set(c.get("allowJoints") or [])})
        self.surfaces = {s["id"]: s for s in env.get("surfaces") or []}

        self.contacts = []
        for i, c in enumerate(data.get("contacts") or []):
            self.contacts.append(self._contact(c, f"contacts[{i}]"))
        self.attachments = []
        for i, a in enumerate(data.get("attachments") or []):
            self._need_joint(a.get("joint"), f"attachments[{i}]")
            self._need_prop(a.get("prop"), f"attachments[{i}]")
            self.attachments.append({"prop": a["prop"], "joint": a["joint"],
                                     "frames": _frames(a.get("frames"), self.n, f"attachments[{i}]"),
                                     "tolM": float(a.get("tolM", 0.015))})
        self.free_props = []
        for i, fp in enumerate(data.get("freeProps") or []):
            self._need_prop(fp.get("prop"), f"freeProps[{i}]")
            self.free_props.append({"prop": fp["prop"], "frames": _frames(fp.get("frames"), self.n, f"freeProps[{i}]"),
                                    "reason": fp.get("reason", "")})
        self.handoffs = []
        for i, h in enumerate(data.get("handoffs") or []):
            for k in ("from", "to"):
                self._need_joint(h.get(k), f"handoffs[{i}].{k}")
            self._need_prop(h.get("prop"), f"handoffs[{i}]")
            fr = int(h.get("frame", -1))
            if not 1 <= fr < self.n - 1:
                raise ClipError(f"handoffs[{i}]: frame {fr} must be inside the clip")
            self.handoffs.append({"id": h.get("id", f"handoff{i}"), "prop": h["prop"], "from": h["from"],
                                  "to": h["to"], "frame": fr, "maxGapM": float(h.get("maxGapM", 0.08))})
        self.allow_slide = [{"joint": a["joint"], "frames": _frames(a.get("frames"), self.n, "allowSlide")}
                            for a in data.get("allowSlide") or []]
        self.intent_windows = [{"intent": w.get("intent", ""), "frames": _frames(w.get("frames"), self.n, "intentWindows")}
                               for w in data.get("intentWindows") or []]
        self.interaction = data.get("interaction")

    def _need_joint(self, name, where):
        if name not in self.joints:
            raise ClipError(f"{where}: joint {name!r} not in skeleton")

    def _need_prop(self, pid, where):
        if pid not in self.props:
            raise ClipError(f"{where}: prop {pid!r} has no track")

    def _contact(self, c, where):
        self._need_joint(c.get("joint"), where)
        kind = c.get("kind")
        if kind not in CONTACT_KINDS:
            raise ClipError(f"{where}: kind must be one of {CONTACT_KINDS}")
        target = c.get("target") or {}
        tgt = {}
        if "point" in target:
            tgt["point"] = _vec(target["point"], f"{where}.target.point")
        elif "prop" in target:
            self._need_prop(target["prop"], where)
            tgt["prop"] = target["prop"]
            if "offset" in target:
                tgt["offset"] = _vec(target["offset"], f"{where}.target.offset")
        elif target.get("floor") or kind == "plant":
            tgt["floor"] = True
        else:
            raise ClipError(f"{where}: target needs point, prop or floor")
        reach = c.get("reachFrom")
        if reach is not None:
            self._need_joint(reach, where)
        return {"id": c.get("id", where), "joint": c["joint"], "kind": kind, "target": tgt,
                "frames": _frames(c.get("frames"), self.n, where), "tolM": float(c.get("tolM", 0.03)),
                "reachFrom": reach, "socket": c.get("socket")}

    # helpers -------------------------------------------------------------
    def role_joints(self, *roles):
        return [n for n, j in self.joints.items() if j["role"] in roles]

    def height(self, joint, t):
        """Height of a joint above the floor, minus its resting contact offset."""
        if self.floor_y is None:
            return None
        return self.tracks[joint][t][1] - self.floor_y - self.joints[joint]["contactOffsetM"]

    def bones(self):
        return [(j["parent"], n) for n, j in self.joints.items() if j["parent"] is not None]

    def in_windows(self, joint, t, windows):
        return any(w["joint"] == joint and w["frames"][0] <= t <= w["frames"][1] for w in windows)

    def intent_at(self, t):
        return {w["intent"] for w in self.intent_windows if w["frames"][0] <= t <= w["frames"][1]}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_clip(path: Path) -> Clip:
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ClipError(f"{path}: {exc}") from exc
    return Clip(data, path)
