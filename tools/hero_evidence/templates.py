"""Acceptance templates: start a hero asset manifest from a class template.

Templates live in docs/project_art_plan/hero_templates/<class>.template.json.
They are ordinary manifests with {{assetId}} and {{displayName}} to fill and a
"template" block describing them. Creature-like templates also carry a
morphology (body plan); a template whose block says needsMorphology refuses to
start without one, so nobody gets a body plan by default. A new manifest gets placeholder source
hashes, so it can never pass until the real files are pinned on the PC
(hero_evidence_gate.py local --pin).
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from .core import HeroEvidenceError, load_json

TEMPLATE_DIR = Path("docs/project_art_plan/hero_templates")
ASSET_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]{1,63}$")


def template_path(root: Path, name: str) -> Path:
    return root / TEMPLATE_DIR / f"{name}.template.json"


def list_templates(root: Path) -> list[str]:
    folder = root / TEMPLATE_DIR
    if not folder.is_dir():
        return []
    return sorted(p.name[: -len(".template.json")] for p in folder.glob("*.template.json"))


def placeholder_hash(asset_id: str, source_id: str) -> str:
    return hashlib.sha256(f"placeholder:{asset_id}:{source_id}".encode()).hexdigest()


def _fill(value: Any, values: dict[str, str]) -> Any:
    if isinstance(value, str):
        for key, replacement in values.items():
            value = value.replace("{{" + key + "}}", replacement)
        return value
    if isinstance(value, list):
        return [_fill(v, values) for v in value]
    if isinstance(value, dict):
        return {k: _fill(v, values) for k, v in value.items()}
    return value


def instantiate(template: dict[str, Any], asset_id: str, display_name: str,
                morphology: list[str] | None = None) -> dict[str, Any]:
    if not ASSET_ID_PATTERN.match(asset_id):
        raise HeroEvidenceError("asset id must be lower_snake_case, starting with a letter.")
    if not isinstance(template.get("template"), dict):
        raise HeroEvidenceError("not a template: it has no template block.")
    data = _fill(copy.deepcopy(template), {"assetId": asset_id, "displayName": display_name})
    info = data.pop("template")
    if morphology:
        if "morphology" not in data:
            raise HeroEvidenceError(f"template {info.get('class')!r} has no body plan; --morphology does not apply.")
        data["morphology"] = list(morphology)
    elif data.get("morphology") == "{{morphology}}" or info.get("needsMorphology") and not isinstance(data.get("morphology"), list):
        raise HeroEvidenceError(
            f"template {info.get('class')!r} needs --morphology. {info.get('morphologyNote', '')}".strip())
    data = {
        "schemaVersion": data.get("schemaVersion", 1),
        "assetId": asset_id,
        "displayName": display_name,
        "templateClass": info.get("class"),
        "templateVersion": info.get("templateVersion"),
        **{k: v for k, v in data.items() if k not in ("schemaVersion", "assetId", "displayName")},
    }
    for source in data.get("sources", []):
        source["sha256"] = placeholder_hash(asset_id, str(source.get("id")))
        source["placeholder"] = True
    data["evidence"] = []
    leftover = re.findall(r"\{\{\w+\}\}", json.dumps(data))
    if leftover:
        raise HeroEvidenceError(f"template has unfilled fields: {', '.join(sorted(set(leftover)))}")
    return data


def load_template(root: Path, name: str) -> dict[str, Any]:
    path = template_path(root, name)
    if not path.is_file():
        known = ", ".join(list_templates(root)) or "none"
        raise HeroEvidenceError(f"no template {name!r} (templates: {known}).")
    data = load_json(path)
    if not isinstance(data, dict):
        raise HeroEvidenceError(f"{path}: template root must be an object.")
    return data
