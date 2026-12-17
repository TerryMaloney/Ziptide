"""Game Forge V2 route reports: the contract between GPT's local level framework
and the hero evidence checker.

GPT's Game Forge V2 (on Terry's PC, not in this repository) has its own
categories and route cards (W001, W002, ...). It does not change to fit this
checker. Instead it writes one report per route card per run:

    Builds/HeroEvidence/<assetId>/forge/<anything>.json
    {"schema": "ziptide.forge_route_report/1", ...}

and `hero_evidence_gate.py local` turns each covered area into evidence for the
level manifest. The reusable areas and their checks live in
docs/project_art_plan/forge_level_evidence.json; the full contract is
docs/project_art_plan/FORGE_V2_EVIDENCE_CONTRACT.md.

The rules mirror the Blender export report:

- a metric is either measured or listed as incomplete with a reason; a metric
  that is both counts as not measured;
- an area counts only when a framework category that the report's own
  category map points at that area measured it, by a method the library allows
  for that area (never design intent);
- pass, verdict, score or status fields the framework writes are ignored: the
  checker decides;
- the report names the route card and scene it measured by path and sha256;
  if those are not the pinned sources the evidence is stale.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any

SCHEMA = "ziptide.forge_route_report/1"
LIBRARY_SCHEMA = "ziptide.forge_level_evidence/1"
LIBRARY_PATH = Path("docs/project_art_plan/forge_level_evidence.json")
VERDICT_FIELDS = ("pass", "passed", "verdict", "score", "status", "ok", "result", "grade")
_SHA = re.compile(r"^[0-9a-f]{64}$")


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _sha(value: Any) -> bool:
    return isinstance(value, str) and bool(_SHA.match(value))


def parse_time(value: Any) -> datetime | None:
    if not _nonempty(value):
        return None
    try:
        stamp = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return stamp if stamp.tzinfo else None


def library_areas(library: dict[str, Any]) -> dict[str, dict[str, Any]]:
    areas = library.get("areas") if isinstance(library, dict) else None
    return areas if isinstance(areas, dict) else {}


def validate_report(data: Any, library: dict[str, Any]) -> list[str]:
    """Problems that make the whole report unusable. Empty means usable;
    individual areas may still be ignored (see read_area)."""
    if not isinstance(data, dict):
        return ["report root must be an object"]
    problems: list[str] = []
    if data.get("schema") != SCHEMA:
        problems.append(f"schema must be {SCHEMA}")
    if not _nonempty(data.get("assetId")):
        problems.append("assetId is required")
    producer = data.get("producer")
    if not isinstance(producer, dict) or not _nonempty(producer.get("name")) or not _nonempty(producer.get("version")):
        problems.append("producer needs name and version")
    elif not _sha(producer.get("sha256")):
        problems.append("producer.sha256 must be the sha256 of the framework build that measured (64 hex)")
    for key in ("routeCard", "scene"):
        block = data.get(key)
        if not isinstance(block, dict) or not _nonempty(block.get("path")) or not _sha(block.get("sha256")):
            problems.append(f"{key} needs path and sha256")
    if not _nonempty((data.get("routeCard") or {}).get("id") if isinstance(data.get("routeCard"), dict) else None):
        problems.append("routeCard.id is required (for example W001)")
    run = data.get("run")
    if not isinstance(run, dict):
        problems.append("run is required")
    else:
        if parse_time(run.get("endedAt")) is None:
            problems.append("run.endedAt must be an ISO time with a time zone")
        if not _nonempty(run.get("device")):
            problems.append("run.device is required (editor, quest3s, ...)")
    problems += validate_category_map(data.get("categoryMap"), library)
    if not isinstance(data.get("areas"), dict):
        problems.append("areas must be an object")
    return problems


def validate_category_map(cmap: Any, library: dict[str, Any]) -> list[str]:
    """Every framework category says which areas it measures, or why it measures none."""
    if not isinstance(cmap, dict):
        return ["categoryMap is required: every Game Forge category, mapped to areas or marked notCovered"]
    problems: list[str] = []
    cats = cmap.get("categories")
    if not isinstance(cats, list) or not cats:
        return ["categoryMap.categories must be a non-empty list"]
    count = cmap.get("count")
    if not isinstance(count, int) or isinstance(count, bool) or count != len(cats):
        problems.append(f"categoryMap.count must equal the number of categories listed ({len(cats)})")
    known = library_areas(library)
    seen: set[str] = set()
    for index, cat in enumerate(cats):
        ref = f"categoryMap.categories[{index}]"
        if not isinstance(cat, dict) or not _nonempty(cat.get("id")):
            problems.append(f"{ref} needs an id")
            continue
        cid = str(cat["id"])
        if cid in seen:
            problems.append(f"{ref}: category {cid} is listed twice")
        seen.add(cid)
        areas = cat.get("areas")
        uncovered = cat.get("notCovered")
        if areas is not None and uncovered is not None:
            problems.append(f"{ref} ({cid}) has both areas and notCovered")
        elif areas is not None:
            if not isinstance(areas, list) or not areas:
                problems.append(f"{ref} ({cid}) areas must be a non-empty list")
            else:
                unknown = [str(a) for a in areas if str(a) not in known]
                if unknown:
                    problems.append(f"{ref} ({cid}) names unknown areas: {', '.join(unknown)}")
        elif not _nonempty(uncovered):
            problems.append(f"{ref} ({cid}) needs areas or a notCovered reason")
    return problems


def coverage(cmap: Any, library: dict[str, Any]) -> dict[str, list[str]]:
    """area -> framework category ids that measure it (empty list: a gap)."""
    out: dict[str, list[str]] = {area: [] for area in library_areas(library)}
    cats = cmap.get("categories") if isinstance(cmap, dict) else None
    for cat in cats if isinstance(cats, list) else []:
        if isinstance(cat, dict) and isinstance(cat.get("areas"), list):
            for area in cat["areas"]:
                if str(area) in out:
                    out[str(area)].append(str(cat.get("id")))
    return out


def read_area(data: dict[str, Any], area: str, library: dict[str, Any]) -> tuple[dict[str, Any] | None, dict[str, str], list[str]]:
    """(measurements or None when the area cannot count, incomplete, notes)."""
    notes: list[str] = []
    spec = library_areas(library).get(area)
    if spec is None:
        return None, {}, [f"{area} is not an area in {LIBRARY_PATH.as_posix()}"]
    block = (data.get("areas") or {}).get(area)
    if block is None:
        return None, {}, [f"the report does not cover {area}"]
    if not isinstance(block, dict):
        return None, {}, [f"areas.{area} must be an object"]
    for key in VERDICT_FIELDS:
        if key in block:
            notes.append(f"areas.{area}.{key} ignored: the checker decides, not the framework")
    method = block.get("method")
    allowed = [str(m) for m in spec.get("methods") or []]
    if method not in allowed:
        return None, {}, notes + [f"areas.{area}.method {method!r} cannot count; allowed: {', '.join(allowed)}"]
    covering = set(coverage(data.get("categoryMap"), library).get(area, []))
    claimed = block.get("categories")
    if not isinstance(claimed, list) or not claimed:
        return None, {}, notes + [f"areas.{area} names no Game Forge category that measured it"]
    stray = [str(c) for c in claimed if str(c) not in covering]
    if stray:
        return None, {}, notes + [f"areas.{area}: categories {', '.join(stray)} are not mapped to {area} in the report's categoryMap"]
    measured = block.get("measurements")
    measured = dict(measured) if isinstance(measured, dict) else {}
    gaps_raw = block.get("incomplete")
    gaps: dict[str, str] = {}
    if isinstance(gaps_raw, dict):
        for key, reason in gaps_raw.items():
            if _nonempty(reason):
                gaps[str(key)] = str(reason)
            else:
                notes.append(f"areas.{area}.incomplete.{key} has no reason; treated as not measured")
                measured.pop(str(key), None)
    for key in sorted(set(measured) & set(gaps)):
        notes.append(f"areas.{area}: {key} is both measured and incomplete; treated as not measured")
        measured.pop(key)
    known_metrics = {str(c.get("metric")) for c in spec.get("checks") or [] if isinstance(c, dict)}
    for key in sorted(set(measured) - known_metrics):
        notes.append(f"areas.{area}: {key} is not a metric of this area; ignored")
        measured.pop(key)
    for key in sorted(set(measured)):
        if measured[key] is None or isinstance(measured[key], (dict, list)):
            notes.append(f"areas.{area}: {key} must be a number or true/false; ignored")
            measured.pop(key)
    return measured, gaps, notes
