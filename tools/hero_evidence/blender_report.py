"""Blender export report, schema ziptide.blender_export_report/1: the pure-Python half.

tools/art_pipeline/blender_export_report.py runs inside Blender, reimports the
exported file and measures it. It hands every number to this module, which
assembles the report, checks it against the contract below and writes it.
Nothing here needs Blender, so CI tests it.

The contract (what makes a report honest):

- Every property in PROPERTIES appears exactly once: in ``measurements`` when it
  was measured on the reimported file, or in ``incomplete`` with the reason it
  was not. A part of a property may be incomplete on its own (``tris.lod1``
  while ``tris.lod0`` was measured). No property is ever filled with a default
  or a guess; the hero evidence checker reads a missing number as INSUFFICIENT.
- A value computed from measured values by a fixed rule, rather than read
  straight off the file, is listed in ``derived`` with that rule.
- Thresholds used only to summarise (ground tolerance, loop seam, in-place
  drift) are provisional and are written into ``thresholds``. The report does
  not pass or fail anything; the requirements in the hero manifests do.
- The exported file is named by its path under the asset root and pinned by
  sha256, as are the other source files the measurement rests on.
"""

from __future__ import annotations

import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Iterable, Sequence

SCHEMA = "ziptide.blender_export_report/1"
PRODUCER_NAME = "blender_export_report.py"
PRODUCER_VERSION = 1
FRAME = "blender_world_z_up_metres"

# Every property the producer attempts, by dotted name in ``measurements``.
PROPERTIES: dict[str, str] = {
    # geometry
    "triangles": "Triangles in all mesh objects of the reimported file.",
    "vertices": "Vertices in all mesh objects.",
    "meshObjects": "Mesh objects (each becomes a renderer in Unity).",
    "tris": "Triangles per LOD group: objects named *_LOD<n>, or all meshes as lod0 when there are no LOD names.",
    "lodGroups": "Object names in each LOD group.",
    "materials": "Distinct materials used by the meshes.",
    "materialNames": "Names of those materials.",
    "emptyMaterialSlots": "Material slots with no material.",
    "textureMaxPx": "Largest side, in pixels, of the readable textures.",
    "textures": "Readable textures with their pixel sizes.",
    "boundsMeters": "World bounds of the rest pose.",
    "heightMeters": "Rest-pose height.",
    "originAtFeet": "Lowest rest-pose point is on the ground plane and the origin is inside the footprint.",
    "forwardAxisBlender": "Horizontal direction from the footprint centre to the forward socket, Blender axes.",
    "forwardAxis": "The same direction in Unity axes (derived: FBX only).",
    "movingPartsSeparate": "Every named moving part is its own object or bone.",
    # rig
    "armatures": "Armature objects.",
    "bones": "Bones in all armatures.",
    "boneNames": "Bone names.",
    "skinnedMeshRenderers": "Mesh objects deformed by an armature (one SkinnedMeshRenderer each in Unity).",
    "maxInfluences": "Most bones weighting one vertex.",
    "verticesOverFourInfluences": "Vertices weighted by more than four bones.",
    "unweightedVertices": "Skinned vertices with no bone weight.",
    "skeleton": "Per armature: object rotation and scale, root bone, its direction.",
    "fileAxes": "Axis system and unit scale the FBX file declares.",
    "sockets": "Socket names (empties, prefix stripped).",
    "socketParents": "What each socket hangs from.",
    # animation
    "clips": "Animation takes with frame counts, tracks, loop seam and root motion.",
    "rootMotion": "Summary of root bone travel across clips.",
    "clipping": "Frame-by-frame ground penetration and new self-intersections, all clips.",
}

# Values that mean "nobody measured this". They never count as a measurement.
PLACEHOLDER_VALUES = {"", "unknown", "n/a", "na", "tbd", "todo", "?", "none", "null", "-"}

DEFAULT_THRESHOLDS: dict[str, Any] = {
    "groundToleranceMeters": 0.01,
    "loopSeamPositionMeters": 0.005,
    "loopSeamRotationDegrees": 2.0,
    "loopSeamStepFactor": 1.5,
    "inPlaceDriftMeters": 0.02,
    "forwardAxisDominance": 2.0,
    "provisional": True,
    "note": "Summary thresholds only. They are provisional starting points, not budgets Terry has ratified.",
}

BLENDER_TO_UNITY_AXIS = {"+X": "-X", "-X": "+X", "+Y": "-Z", "-Y": "+Z", "+Z": "+Y", "-Z": "-Y"}
UNITY_AXIS_RULE = (
    "Both Blender's FBX importer and Unity's FBX importer apply the axis system the file declares, so a "
    "direction in the reimported Blender scene (x, y, z) arrives in Unity as (-x, z, -y): Blender -Y is "
    "Unity +Z (forward). The Unity import audit (SpikeStalker.Import or the asset's own category) is "
    "what confirms it on the Unity side."
)
LOOP_RULE = (
    "loop is true when the jump from the last frame back to the first is no larger than "
    "loopSeamStepFactor times the largest frame-to-frame step inside the clip (or under the absolute "
    "loopSeamPositionMeters / loopSeamRotationDegrees), for every bone, in world space, with the root "
    "bone's horizontal travel removed. It describes the animation data; Unity's Loop Time import flag "
    "is a separate setting the Unity import audit checks."
)


class ReportError(ValueError):
    """The report breaks the contract; it is not written."""


# ---------------------------------------------------------------------------
# small helpers


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def utc_from_timestamp(stamp: float) -> str:
    return datetime.fromtimestamp(stamp, tz=timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def is_sha256(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def relative_posix(path: Path, root: Path) -> str:
    """Path under root as forward-slash text; raises when it is not under root."""
    try:
        rel = path.resolve().relative_to(root.resolve())
    except ValueError as exc:
        raise ReportError(f"{path} is not under the asset root {root}") from exc
    return rel.as_posix()


def is_relative_path(text: Any) -> bool:
    if not isinstance(text, str) or not text.strip():
        return False
    if "\\" in text or re.match(r"^[A-Za-z]:", text) or text.startswith("/"):
        return False
    return ".." not in PurePosixPath(text).parts


def _lookup(tree: Any, dotted: str) -> tuple[bool, Any]:
    if isinstance(tree, dict) and dotted in tree:
        return True, tree[dotted]
    node = tree
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return False, None
        node = node[part]
    return True, node


def _put(tree: dict[str, Any], dotted: str, value: Any) -> None:
    parts = dotted.split(".")
    node = tree
    for part in parts[:-1]:
        nxt = node.get(part)
        if not isinstance(nxt, dict):
            nxt = {}
            node[part] = nxt
        node = nxt
    node[parts[-1]] = value


def _drop(tree: dict[str, Any], dotted: str) -> bool:
    parts = dotted.split(".")
    node: Any = tree
    for part in parts[:-1]:
        if not isinstance(node, dict) or part not in node:
            return False
        node = node[part]
    if isinstance(node, dict) and parts[-1] in node:
        del node[parts[-1]]
        return True
    return False


def is_placeholder_value(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return True
    return isinstance(value, str) and value.strip().lower() in PLACEHOLDER_VALUES


def _placeholder_paths(tree: Any, prefix: str = "") -> list[str]:
    found: list[str] = []
    if isinstance(tree, dict):
        for key, value in tree.items():
            found += _placeholder_paths(value, f"{prefix}.{key}" if prefix else str(key))
    elif isinstance(tree, list):
        for i, value in enumerate(tree):
            found += _placeholder_paths(value, f"{prefix}[{i}]")
    elif is_placeholder_value(tree):
        found.append(prefix)
    return found


# ---------------------------------------------------------------------------
# geometry and motion maths (plain tuples, no Blender types)


def dominant_axis(vector: Sequence[float], dominance: float = 2.0, horizontal_only: bool = False) -> str | None:
    """'+X', '-Y', ... when one component clearly dominates, else None."""
    comps = list(vector[:2]) if horizontal_only else list(vector[:3])
    mags = [abs(c) for c in comps]
    if not mags or max(mags) < 1e-6:
        return None
    order = sorted(range(len(mags)), key=lambda i: mags[i], reverse=True)
    major = order[0]
    minor = mags[order[1]] if len(order) > 1 else 0.0
    if mags[major] < dominance * minor:
        return None
    return ("+" if comps[major] > 0 else "-") + "XYZ"[major]


def unity_axis(blender_axis: str | None) -> str | None:
    return BLENDER_TO_UNITY_AXIS.get(blender_axis or "")


def fbx_axis_name(axis: Any, sign: Any) -> str | None:
    if axis not in (0, 1, 2) or sign not in (1, -1):
        return None
    return ("+" if sign == 1 else "-") + "XYZ"[axis]


def _quat_angle_degrees(a: Sequence[float], b: Sequence[float]) -> float:
    dot = abs(sum(x * y for x, y in zip(a, b)))
    return math.degrees(2.0 * math.acos(min(1.0, dot)))


def _dist(a: Sequence[float], b: Sequence[float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


Pose = dict[str, tuple[tuple[float, float, float], tuple[float, float, float, float]]]


def _without_root_travel(pose: Pose, root: str | None) -> Pose:
    if root is None or root not in pose:
        return pose
    rx, ry = pose[root][0][0], pose[root][0][1]
    return {name: ((p[0] - rx, p[1] - ry, p[2]), q) for name, (p, q) in pose.items()}


def _step(a: Pose, b: Pose) -> tuple[float, float]:
    pos = rot = 0.0
    for name, (pa, qa) in a.items():
        if name not in b:
            continue
        pb, qb = b[name]
        pos = max(pos, _dist(pa, pb))
        rot = max(rot, _quat_angle_degrees(qa, qb))
    return pos, rot


def loop_seam(poses: Sequence[Pose], root: str | None, thresholds: dict[str, Any] | None = None) -> dict[str, Any]:
    """How cleanly a clip wraps from its last frame to its first.

    ``poses`` is one dict per sampled frame: bone -> (world head position,
    world rotation quaternion w, x, y, z)."""
    t = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
    if len(poses) < 2:
        raise ReportError("a loop seam needs at least two frames")
    frames = [_without_root_travel(p, root) for p in poses]
    steps = [_step(frames[i], frames[i + 1]) for i in range(len(frames) - 1)]
    max_pos = max(s[0] for s in steps)
    max_rot = max(s[1] for s in steps)
    wrap_pos, wrap_rot = _step(frames[-1], frames[0])
    pos_limit = max(float(t["loopSeamPositionMeters"]), float(t["loopSeamStepFactor"]) * max_pos)
    rot_limit = max(float(t["loopSeamRotationDegrees"]), float(t["loopSeamStepFactor"]) * max_rot)
    return {
        "wrapPositionMeters": round(wrap_pos, 5),
        "wrapRotationDegrees": round(wrap_rot, 3),
        "maxStepPositionMeters": round(max_pos, 5),
        "maxStepRotationDegrees": round(max_rot, 3),
        "seamless": wrap_pos <= pos_limit and wrap_rot <= rot_limit,
    }


def root_motion(positions: Sequence[Sequence[float]], fps: float, thresholds: dict[str, Any] | None = None) -> dict[str, Any]:
    """Root bone travel over one clip, from its world head position per frame."""
    t = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
    if len(positions) < 2:
        raise ReportError("root motion needs at least two frames")
    first, last = positions[0], positions[-1]
    delta = [last[i] - first[i] for i in range(3)]
    horizontal = math.hypot(delta[0], delta[1])
    path = sum(math.hypot(positions[i + 1][0] - positions[i][0], positions[i + 1][1] - positions[i][1])
               for i in range(len(positions) - 1))
    farthest = max(math.hypot(p[0] - first[0], p[1] - first[1]) for p in positions)
    zs = [p[2] for p in positions]
    duration = (len(positions) - 1) / fps if fps > 0 else 0.0
    out = {
        "deltaMeters": [round(v, 5) for v in delta],
        "netHorizontalMeters": round(horizontal, 5),
        "pathHorizontalMeters": round(path, 5),
        "maxHorizontalFromStartMeters": round(farthest, 5),
        "verticalRangeMeters": round(max(zs) - min(zs), 5),
        "inPlace": horizontal <= float(t["inPlaceDriftMeters"]),
    }
    if duration > 0:
        out["speedMetersPerSecond"] = round(horizontal / duration, 5)
    return out


def clipping_summary(frames: Sequence[dict[str, Any]], rest_pairs: int | None, thresholds: dict[str, Any] | None = None) -> dict[str, Any]:
    """Summary of one clip's per-frame clipping samples.

    Each frame: {"frame", "minZ", "groundPenetrationMeters", "selfIntersectingPairs"
    (None when self-intersection was not measured)}."""
    t = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
    tol = float(t["groundToleranceMeters"])
    if not frames:
        raise ReportError("clipping needs at least one sampled frame")
    out: dict[str, Any] = {
        "framesSampled": len(frames),
        "maxGroundPenetrationMeters": round(max((f["groundPenetrationMeters"] for f in frames), default=0.0), 5),
        "framesBelowGround": sum(1 for f in frames if f["groundPenetrationMeters"] > tol),
        "minZRangeMeters": [round(min(f["minZ"] for f in frames), 5), round(max(f["minZ"] for f in frames), 5)],
    }
    pairs = [f.get("selfIntersectingPairs") for f in frames]
    if rest_pairs is not None and all(isinstance(p, int) for p in pairs):
        new = [max(0, p - rest_pairs) for p in pairs]  # type: ignore[operator]
        out["maxSelfIntersectingPairs"] = max(pairs)  # type: ignore[type-var]
        out["maxNewSelfIntersectingPairs"] = max(new)
        out["framesWithNewSelfIntersections"] = sum(1 for n in new if n > 0)
    return out


def merge_clipping(per_clip: dict[str, dict[str, Any]], rest_pairs: int | None) -> dict[str, Any]:
    """All clips together, for the manifest's metrics checks."""
    summaries = list(per_clip.values())
    merged: dict[str, Any] = {
        "framesSampled": sum(s["framesSampled"] for s in summaries),
        "maxGroundPenetrationMeters": max((s["maxGroundPenetrationMeters"] for s in summaries), default=0.0),
        "framesBelowGround": sum(s["framesBelowGround"] for s in summaries),
        "perClip": per_clip,
    }
    if rest_pairs is not None and summaries and all("maxNewSelfIntersectingPairs" in s for s in summaries):
        merged["restSelfIntersectingPairs"] = rest_pairs
        merged["maxNewSelfIntersectingPairs"] = max(s["maxNewSelfIntersectingPairs"] for s in summaries)
        merged["framesWithNewSelfIntersections"] = sum(s["framesWithNewSelfIntersections"] for s in summaries)
    return merged


def merge_root_motion(per_clip: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if not per_clip:
        raise ReportError("no clips to summarise")
    return {
        "maxNetHorizontalMeters": max(c["netHorizontalMeters"] for c in per_clip.values()),
        "clipsWithRootMotion": sorted(n for n, c in per_clip.items() if not c["inPlace"]),
        "clipsInPlace": sorted(n for n, c in per_clip.items() if c["inPlace"]),
    }


# ---------------------------------------------------------------------------
# the report


class ReportBuilder:
    """Collects measurements and explicit gaps, then builds a checked report."""

    def __init__(self, thresholds: dict[str, Any] | None = None) -> None:
        self.measurements: dict[str, Any] = {}
        self.incomplete: dict[str, str] = {}
        self.derived: dict[str, str] = {}
        self.detail: dict[str, Any] = {}
        self.warnings: list[str] = []
        self.thresholds = {**DEFAULT_THRESHOLDS, **(thresholds or {})}

    def measured(self, key: str, value: Any) -> None:
        if is_placeholder_value(value):
            raise ReportError(f"{key}: {value!r} is not a measurement; record it with missing() and a reason")
        if key in self.incomplete:
            raise ReportError(f"{key} is already recorded as incomplete")
        _put(self.measurements, key, value)

    def missing(self, key: str, reason: str) -> None:
        if not isinstance(reason, str) or not reason.strip():
            raise ReportError(f"{key}: an incomplete property needs a reason")
        found, _ = _lookup(self.measurements, key)
        if found:
            raise ReportError(f"{key} was measured; it cannot also be incomplete")
        self.incomplete[key] = reason.strip()

    def derive(self, key: str, value: Any, rule: str) -> None:
        self.measured(key, value)
        self.derived[key] = rule

    def warn(self, text: str) -> None:
        self.warnings.append(text)

    def build(
        self,
        *,
        tool: str,
        exported_at: str,
        file: dict[str, Any],
        sources: list[dict[str, Any]],
        producer: dict[str, Any],
        reimport: dict[str, Any],
        measured_at: str | None = None,
    ) -> dict[str, Any]:
        report = {
            "schema": SCHEMA,
            "tool": tool,
            "exportedAt": exported_at,
            "measuredAt": measured_at or utc_now(),
            "file": file,
            "sources": sources,
            "producer": producer,
            "reimport": reimport,
            "frame": FRAME,
            "measurements": self.measurements,
            "incomplete": dict(sorted(self.incomplete.items())),
            "derived": dict(sorted(self.derived.items())),
            "thresholds": self.thresholds,
            "warnings": self.warnings,
            "detail": self.detail,
        }
        problems = validate_report(report)
        if problems:
            raise ReportError("report breaks the contract: " + "; ".join(problems))
        return report


def coverage(report: dict[str, Any]) -> tuple[list[str], list[str]]:
    """(properties measured, properties incomplete) at the top level of PROPERTIES."""
    measured, incomplete = [], []
    meas = report.get("measurements") or {}
    gaps = report.get("incomplete") or {}
    for key in PROPERTIES:
        if _lookup(meas, key)[0]:
            measured.append(key)
        if key in gaps:
            incomplete.append(key)
    return measured, incomplete


def validate_report(report: Any) -> list[str]:
    """Problems that make a report unusable as evidence. Empty list: usable.

    Basic rules apply to every report (hand-written ones too); the full
    coverage rule applies to reports this producer wrote (producer.name)."""
    if not isinstance(report, dict):
        return ["report is not a JSON object"]
    problems: list[str] = []
    if report.get("schema") != SCHEMA:
        problems.append(f"schema is not {SCHEMA}")
    if not isinstance(report.get("tool"), str) or not report["tool"].strip():
        problems.append("tool is missing")
    exported = report.get("exportedAt")
    if not isinstance(exported, str) or len(exported.strip()) <= 10:
        problems.append("exportedAt must be a full UTC time")
    else:
        try:
            datetime.fromisoformat(exported.replace("Z", "+00:00"))
        except ValueError:
            problems.append(f"exportedAt {exported!r} is not an ISO time")
    file = report.get("file")
    if not isinstance(file, dict):
        problems.append("file is missing")
    else:
        if not is_relative_path(file.get("path")):
            problems.append("file.path must be a forward-slash path under the asset root")
        if not is_sha256(file.get("sha256")):
            problems.append("file.sha256 is not a sha256")
    measurements = report.get("measurements")
    if not isinstance(measurements, dict):
        problems.append("measurements is not an object")
        measurements = {}
    for path in _placeholder_paths(measurements):
        problems.append(f"measurements.{path} holds a placeholder, not a measurement")
    incomplete = report.get("incomplete", {})
    if not isinstance(incomplete, dict):
        problems.append("incomplete is not an object")
        incomplete = {}
    for key, reason in incomplete.items():
        if not isinstance(reason, str) or not reason.strip():
            problems.append(f"incomplete.{key} gives no reason")
        if _lookup(measurements, key)[0]:
            problems.append(f"{key} is both measured and incomplete")
    for entry in report.get("sources") or []:
        if not isinstance(entry, dict) or not is_relative_path(entry.get("path")) or not is_sha256(entry.get("sha256")):
            problems.append(f"source {entry!r} needs a relative path and a sha256")
    derived = report.get("derived") or {}
    if not isinstance(derived, dict):
        problems.append("derived is not an object")
    else:
        for key in derived:
            # "clips[].loop" names a field of every entry of a list.
            target = key.split("[]")[0] if "[]" in key else key
            if not _lookup(measurements, target)[0]:
                problems.append(f"derived {key} is not in measurements")
    producer = report.get("producer")
    if isinstance(producer, dict) and producer.get("name") == PRODUCER_NAME:
        for key in PROPERTIES:
            have = _lookup(measurements, key)[0]
            gap = key in incomplete
            if not have and not gap:
                problems.append(f"{key} is neither measured nor marked incomplete")
            if have and gap:
                problems.append(f"{key} is both measured and incomplete")
        for key in incomplete:
            top = key.split(".")[0].split("[")[0]
            if top not in PROPERTIES:
                problems.append(f"incomplete.{key} is not a known property")
        if not is_sha256(producer.get("sha256")):
            problems.append("producer.sha256 is missing")
    return problems


def strip_incomplete(measurements: dict[str, Any], incomplete: dict[str, Any]) -> list[str]:
    """Remove any measurement a report also lists as incomplete. Returns what was removed."""
    removed = []
    for key in incomplete:
        if _drop(measurements, key):
            removed.append(key)
    return removed


def write_report(path: Path, report: dict[str, Any]) -> None:
    problems = validate_report(report)
    if problems:
        raise ReportError("refusing to write: " + "; ".join(problems))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def summary_lines(report: dict[str, Any]) -> Iterable[str]:
    measured, incomplete = coverage(report)
    yield f"file        {report['file']['path']}  sha256 {report['file']['sha256'][:12]}"
    yield f"measured    {len(measured)}/{len(PROPERTIES)}: {', '.join(measured)}"
    for key, reason in (report.get("incomplete") or {}).items():
        yield f"INCOMPLETE  {key}: {reason}"
    for key, rule in (report.get("derived") or {}).items():
        yield f"derived     {key}"
    for text in report.get("warnings") or []:
        yield f"WARNING     {text}"
