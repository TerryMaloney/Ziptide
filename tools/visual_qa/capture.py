"""Load a capture manifest (`ziptide.visual_capture/1`) and the local images it names.

Only local files exported next to the manifest are accepted: image paths must be relative, stay
inside the manifest's folder, and must not be URLs. Nothing is uploaded or fetched.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from .png import Image, read_png

CAPTURE_SCHEMA = "ziptide.visual_capture/1"
EYES = ("mono", "left", "right")
ROLES = ("resident", "interactive", "decorative", "hazard", "wayfinding", "structure")
EXPECT = ("change", "same", "any")


class CaptureError(ValueError):
    pass


@dataclass
class Target:
    id: str
    role: str
    required: bool
    expect: str
    id_color: tuple | None
    full_pixels: dict
    bounds: dict
    asset_key: str | None
    subject: str | None
    raw: dict


@dataclass
class Capture:
    path: Path
    data: dict
    view_id: str
    side: str
    eyes: dict  # eye -> {"color": Image, "ids": Image | None}
    targets: list
    controls: list
    ignore: list
    blockers: list
    inputs: list = field(default_factory=list)  # [{path, sha256, role}]

    @property
    def camera(self) -> dict:
        return self.data.get("camera", {})

    @property
    def freeze(self) -> dict:
        return self.data.get("freeze", {})


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _local(base: Path, rel: str, what: str) -> Path:
    if not isinstance(rel, str) or not rel:
        raise CaptureError(f"{what}: missing file name")
    if "://" in rel or rel.startswith(("\\\\", "//")):
        raise CaptureError(f"{what}: '{rel}' is not a local file; export the file next to the manifest")
    pure = PurePosixPath(rel.replace("\\", "/"))
    if pure.is_absolute() or ":" in pure.parts[0] or ".." in pure.parts:
        raise CaptureError(f"{what}: '{rel}' must be a relative path inside the manifest's folder")
    path = base / Path(*pure.parts)
    if not path.is_file():
        raise CaptureError(f"{what}: file not found: {rel}")
    return path


def _rect(value, what: str) -> tuple:
    if not (isinstance(value, list) and len(value) == 4 and all(isinstance(v, int) for v in value)):
        raise CaptureError(f"{what}: a rect is [x0, y0, x1, y1] in whole pixels (x1, y1 exclusive)")
    x0, y0, x1, y1 = value
    if x1 <= x0 or y1 <= y0:
        raise CaptureError(f"{what}: empty rect {value}")
    return (x0, y0, x1, y1)


def load_capture(manifest: Path) -> Capture:
    manifest = Path(manifest)
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CaptureError(f"{manifest}: cannot read JSON: {exc}") from exc
    if data.get("schema") != CAPTURE_SCHEMA:
        raise CaptureError(f"{manifest}: schema must be {CAPTURE_SCHEMA!r}")
    base = manifest.parent
    inputs = [{"path": manifest.name, "sha256": sha256_file(manifest), "role": "manifest"}]

    eyes_raw = data.get("eyes")
    if not isinstance(eyes_raw, dict) or not eyes_raw:
        raise CaptureError(f"{manifest}: 'eyes' must map mono|left|right to image files")
    if "mono" in eyes_raw and len(eyes_raw) > 1:
        raise CaptureError(f"{manifest}: use either 'mono' or 'left'+'right', not both")
    eyes = {}
    size = None
    for eye, files in eyes_raw.items():
        if eye not in EYES:
            raise CaptureError(f"{manifest}: unknown eye {eye!r}")
        color_path = _local(base, files.get("color"), f"{manifest.name} eyes.{eye}.color")
        color = read_png(color_path)
        inputs.append({"path": files["color"], "sha256": sha256_file(color_path), "role": f"{eye}.color"})
        ids = None
        if files.get("ids"):
            ids_path = _local(base, files["ids"], f"{manifest.name} eyes.{eye}.ids")
            ids = read_png(ids_path)
            inputs.append({"path": files["ids"], "sha256": sha256_file(ids_path), "role": f"{eye}.ids"})
            if (ids.width, ids.height) != (color.width, color.height):
                raise CaptureError(f"{manifest}: {eye} id buffer size differs from its colour image")
        if size and size != (color.width, color.height):
            raise CaptureError(f"{manifest}: the two eyes have different image sizes")
        size = (color.width, color.height)
        eyes[eye] = {"color": color, "ids": ids}

    targets = []
    for i, t in enumerate(data.get("targets", [])):
        what = f"{manifest.name} targets[{i}]"
        if not isinstance(t.get("id"), str):
            raise CaptureError(f"{what}: needs a string 'id'")
        role = t.get("role", "decorative")
        if role not in ROLES:
            raise CaptureError(f"{what}: role must be one of {', '.join(ROLES)}")
        expect = t.get("expect", "any")
        if expect not in EXPECT:
            raise CaptureError(f"{what}: expect must be one of {', '.join(EXPECT)}")
        colour = t.get("idColor")
        if colour is not None:
            if not (isinstance(colour, list) and len(colour) == 3):
                raise CaptureError(f"{what}: idColor is [r, g, b] 0-255")
            colour = tuple(colour)
        bounds = {}
        for eye, rect in (t.get("bounds") or {}).items():
            bounds[eye] = _rect(rect, f"{what}.bounds.{eye}")
        full = {eye: int(n) for eye, n in (t.get("fullPixels") or {}).items()}
        targets.append(Target(t["id"], role, bool(t.get("required", True)), expect, colour, full, bounds,
                              t.get("assetKey"), t.get("subject"), t))

    def regions(key: str) -> list:
        out = []
        for i, r in enumerate(data.get(key, [])):
            out.append({"id": r.get("id", f"{key}{i}"), "rect": _rect(r.get("rect"), f"{manifest.name} {key}[{i}]"),
                        "eye": r.get("eye"), "reason": r.get("reason", "")})
        return out

    blockers = []
    for i, b in enumerate((data.get("geometry") or {}).get("blockers", [])):
        lo, hi = b.get("min"), b.get("max")
        if not (isinstance(lo, list) and isinstance(hi, list) and len(lo) == 3 and len(hi) == 3):
            raise CaptureError(f"{manifest.name} geometry.blockers[{i}]: needs min and max [x, y, z]")
        blockers.append({"id": b.get("id", f"blocker{i}"), "min": lo, "max": hi})

    return Capture(manifest, data, data.get("viewId", manifest.stem), data.get("side", ""), eyes, targets,
                   regions("controls"), regions("ignore"), blockers, inputs)
