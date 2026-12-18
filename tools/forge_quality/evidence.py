"""Evidence envelope for every Pilot 27 validator report.

Every report a Pilot 27 validator writes is wrapped in one envelope that says, in fields a
reviewer can check, where the input came from and how far the result reaches:

  source_commit           git HEAD of the tree that produced the input (or "" when unknown)
  worktree_fingerprint    content fingerprint (tools/forge_provenance/fingerprint.py) or ""
  worktree_dirty          True / False / None (unknown)
  input_hashes            sha256 of every input file (scene exports, telemetry, inventories)
  scene_hashes            sha256 the exporter recorded for each scene / asset it read
  build_fingerprint       APK sha256 and build id, only for packaged or headset evidence
  verification_method     one of METHODS below
  coverage / exclusions   what the run looked at and what it deliberately did not
  player_configurations   the body profiles the run used (human-scale checks)
  remaining_uncertainty   what a pass still does not prove

The seven methods are kept apart on purpose. A synthetic fixture can never be reported as an
exported scene, an exported scene never as Unity execution, and nothing below headset telemetry
or human acceptance can close a headset complaint. ``claims_not_covered`` lists every stronger
method the run did not reach, so a pass never reads larger than it is.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

ENVELOPE_SCHEMA = "ziptide.quality_report.v1"

# Weakest to strongest. Each maps onto a tier in tools/forge_provenance/tiers.py.
METHODS = (
    "static_source_analysis",   # read committed source / YAML without running anything
    "synthetic_fixture",        # hand-built or generated test geometry, not from a real scene
    "exported_scene_analysis",  # geometry or inventory exported from a real Unity scene
    "unity_execution",          # EditMode / PlayMode run inside the Unity editor
    "packaged_apk",             # measured from a built APK (size, manifest, boot log on device)
    "headset_telemetry",        # runtime log or trace captured on a Quest while playing
    "human_acceptance",         # Terry (or a named person) accepted it on the headset
)
METHOD_RANK = {m: i for i, m in enumerate(METHODS)}
METHOD_TIER = {
    "static_source_analysis": "static",
    "synthetic_fixture": "simulated",
    "exported_scene_analysis": "editor_execution",
    "unity_execution": "editor_execution",
    "packaged_apk": "packaged_apk",
    "headset_telemetry": "real_headset",
    "human_acceptance": "human_visual",
}
# Methods that describe a built player: these need a build fingerprint to mean anything.
BUILD_METHODS = {"packaged_apk", "headset_telemetry", "human_acceptance"}
# The input kinds a document can declare, and the strongest method each can support.
INPUT_KIND_CEILING = {
    "source": "static_source_analysis",
    "fixture": "synthetic_fixture",
    "scene_export": "exported_scene_analysis",
    "editor_run": "unity_execution",
    "apk": "packaged_apk",
    "headset_log": "headset_telemetry",
    "acceptance_record": "human_acceptance",
}
REQUIRED_FIELDS = (
    "schema", "validator", "verification_method", "evidence_tier", "source_commit",
    "worktree_fingerprint", "worktree_dirty", "input_hashes", "scene_hashes", "build_fingerprint",
    "coverage", "exclusions", "player_configurations", "remaining_uncertainty",
    "claims_not_covered", "generated_at",
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_json(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def git_head(repo: Path) -> str:
    try:
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def method_for_document(doc: Dict[str, Any]) -> str:
    """The strongest method a document can support, from what it says it is.

    A document says what it is in ``provenance.input_kind``. Without that, it is treated as a
    synthetic fixture: the weakest reading that is still honest about geometry.
    """
    prov = doc.get("provenance") or {}
    kind = prov.get("input_kind", "fixture")
    if kind not in INPUT_KIND_CEILING:
        raise ValueError("unknown input_kind %r; expected one of %s" % (kind, ", ".join(INPUT_KIND_CEILING)))
    claimed = prov.get("verification_method")
    ceiling = INPUT_KIND_CEILING[kind]
    # Telemetry replayed against geometry: a trajectory is only as real as the walls it is checked
    # against. Synthetic or hand-typed geometry caps the whole document at synthetic_fixture.
    geo = prov.get("geometry_input_kind")
    if geo is not None:
        if geo not in INPUT_KIND_CEILING:
            raise ValueError("unknown geometry_input_kind %r" % geo)
        if geo == "fixture":
            ceiling = "synthetic_fixture"
    if claimed is None:
        return ceiling
    if claimed not in METHOD_RANK:
        raise ValueError("unknown verification_method %r" % claimed)
    # A document may claim less than its kind supports, never more.
    return claimed if METHOD_RANK[claimed] <= METHOD_RANK[ceiling] else ceiling


def envelope(validator: str, method: str, *, inputs: Sequence[Path] = (), doc: Optional[Dict[str, Any]] = None,
             repo: Optional[Path] = None, coverage: Iterable[str] = (), exclusions: Iterable[str] = (),
             player_configurations: Iterable[str] = (), remaining_uncertainty: Iterable[str] = (),
             fingerprint: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if method not in METHOD_RANK:
        raise ValueError("unknown verification_method %r" % method)
    prov = (doc or {}).get("provenance") or {}
    fp = fingerprint or {}
    build = prov.get("build") or {}
    if method not in BUILD_METHODS:
        build = {}
    return {
        "schema": ENVELOPE_SCHEMA,
        "validator": validator,
        "verification_method": method,
        "evidence_tier": METHOD_TIER[method],
        "source_commit": prov.get("source_commit") or fp.get("base_commit") or (git_head(repo) if repo else ""),
        "worktree_fingerprint": prov.get("content_fingerprint") or fp.get("content_fingerprint", ""),
        "worktree_dirty": prov.get("worktree_dirty", fp.get("worktree_dirty")),
        "input_hashes": {str(p): sha256_file(Path(p)) for p in inputs},
        "scene_hashes": dict(prov.get("scene_hashes") or {}),
        "build_fingerprint": {k: build.get(k, "") for k in ("apk_sha256", "build_id")} if build else {},
        "coverage": list(coverage),
        "exclusions": list(exclusions),
        "player_configurations": list(player_configurations),
        "remaining_uncertainty": list(remaining_uncertainty),
        "claims_not_covered": [m for m in METHODS if METHOD_RANK[m] > METHOD_RANK[method]],
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def validate_envelope(env: Dict[str, Any]) -> List[str]:
    """Problems that make an envelope unreviewable. Empty list means it can be reviewed."""
    errs: List[str] = []
    for k in REQUIRED_FIELDS:
        if k not in env:
            errs.append("missing field " + k)
    m = env.get("verification_method")
    if m not in METHOD_RANK:
        errs.append("unknown verification_method %r" % m)
        return errs
    if env.get("evidence_tier") != METHOD_TIER[m]:
        errs.append("evidence_tier %r does not match method %s" % (env.get("evidence_tier"), m))
    stronger = [x for x in METHODS if METHOD_RANK[x] > METHOD_RANK[m]]
    if sorted(env.get("claims_not_covered") or []) != sorted(stronger):
        errs.append("claims_not_covered must list every method stronger than " + m)
    if m in BUILD_METHODS and not (env.get("build_fingerprint") or {}).get("apk_sha256"):
        errs.append(m + " evidence without an APK sha256 cannot be tied to a build")
    if m not in ("synthetic_fixture",) and not (env.get("source_commit") or env.get("worktree_fingerprint")):
        errs.append(m + " evidence without a source commit or worktree fingerprint")
    if not env.get("remaining_uncertainty"):
        errs.append("remaining_uncertainty is empty: every report states what a pass does not prove")
    return errs


def can_close_headset_complaint(env: Dict[str, Any]) -> bool:
    """Only headset telemetry plus human acceptance closes a headset complaint; never this tool alone."""
    return env.get("verification_method") == "human_acceptance" and not validate_envelope(env)
