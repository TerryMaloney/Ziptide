"""World spec loading, validation and hashing (ziptide.world_spec/1).

A world spec says what a world is FOR (archetype, climate, chapter, identity, anchors, locks). The seed
says how it rolls. Canon reference specs only point at canon docs; they never copy story text and the
generator never edits those docs. Hypothetical and synthetic specs are labelled as such.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .tables import ARCHETYPES

SCHEMA = "ziptide.world_spec/1"
CANON_STATUSES = ("canon_reference", "hypothetical", "synthetic_test")
ABILITIES = ("walk", "bridge", "climb", "zipline", "swim", "lowgrav_jump")

REQUIRED = ("schema", "worldId", "name", "canonStatus", "chapter", "archetype")


class SpecError(ValueError):
    pass


def canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def spec_hash(spec: dict) -> str:
    return hashlib.sha256(canonical_json(spec).encode("utf-8")).hexdigest()[:16]


def validate_spec(spec: dict) -> list[str]:
    errs = []
    for k in REQUIRED:
        if k not in spec:
            errs.append(f"missing {k}")
    if spec.get("schema") not in (None, SCHEMA):
        errs.append(f"schema must be {SCHEMA}")
    if spec.get("canonStatus") not in CANON_STATUSES:
        errs.append(f"canonStatus must be one of {CANON_STATUSES}")
    if spec.get("archetype") not in ARCHETYPES:
        errs.append(f"unknown archetype {spec.get('archetype')}")
    for a in spec.get("abilities", []):
        if a not in ABILITIES:
            errs.append(f"unknown ability {a}")
    wid = str(spec.get("worldId", ""))
    if spec.get("canonStatus") == "hypothetical" and wid.startswith("W"):
        errs.append("hypothetical worlds must not use a canon W### id (use HX##)")
    if spec.get("canonStatus") == "canon_reference" and not spec.get("canonSources"):
        errs.append("canon_reference specs must list canonSources (read-only)")
    imp = spec.get("worldspecImport")
    if imp and (imp.startswith("/") or "://" in imp or ".." in imp):
        errs.append("worldspecImport must be a relative repo path")
    return errs


def load_spec(path: str | Path) -> dict:
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    errs = validate_spec(spec)
    if errs:
        raise SpecError(f"{path}: " + "; ".join(errs))
    return spec


def with_defaults(spec: dict) -> dict:
    """Fill archetype defaults without mutating the input."""
    a = ARCHETYPES[spec["archetype"]]
    s = json.loads(json.dumps(spec))
    s.setdefault("climate", {})
    s["climate"].setdefault("temperature", a["temp"])
    s["climate"].setdefault("humidity", a["moist"])
    s.setdefault("water", a["water"])
    s.setdefault("geology", a["geology"])
    s.setdefault("hazard", a["hazard"])
    s.setdefault("sky", a["sky"])
    s.setdefault("techLevel", a["tech"])
    s.setdefault("historyDepth", 3)
    s.setdefault("size", 10)
    s.setdefault("gravity", 1.0)
    s.setdefault("abilities", ["walk", "bridge"])
    s.setdefault("identity", {})
    s.setdefault("anchors", {})
    s.setdefault("locks", [])
    s.setdefault("safeSpawnRadiusM", 15.0)
    s.setdefault("universeLinks", [])
    s.setdefault("optionalSubsystems", [])
    return s
