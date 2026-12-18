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
  input_kind              what the input says it is (INPUT_KIND_CEILING); caps the method
  geometry_input_kind     for telemetry replayed against geometry: what that geometry was
  acceptance              human_acceptance only: who accepted which complaints, when, on which build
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
# The input kind a report is assumed to have when it is built without a document.
KIND_FOR_METHOD = {m: k for k, m in INPUT_KIND_CEILING.items()}
# Methods that read a real scene must name the scene data they read.
SCENE_METHODS = {"exported_scene_analysis"}
# Methods from exported_scene_analysis up must hash at least one input or scene.
HASHED_METHODS = {"exported_scene_analysis", "unity_execution", "packaged_apk", "headset_telemetry",
                  "human_acceptance"}
ACCEPTANCE_FIELDS = ("accepted_by", "accepted_at", "complaints", "build_id")
REQUIRED_FIELDS = (
    "schema", "validator", "verification_method", "evidence_tier", "input_kind", "source_commit",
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
             fingerprint: Optional[Dict[str, Any]] = None, input_kind: Optional[str] = None,
             acceptance: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if method not in METHOD_RANK:
        raise ValueError("unknown verification_method %r" % method)
    prov = (doc or {}).get("provenance") or {}
    if input_kind is None:
        input_kind = prov.get("input_kind", "fixture") if doc is not None else KIND_FOR_METHOD[method]
    accept = dict(acceptance or prov.get("acceptance") or {}) if method == "human_acceptance" else {}
    fp = fingerprint or {}
    build = prov.get("build") or {}
    if method not in BUILD_METHODS:
        build = {}
    return {
        "schema": ENVELOPE_SCHEMA,
        "validator": validator,
        "verification_method": method,
        "evidence_tier": METHOD_TIER[method],
        "input_kind": input_kind,
        "geometry_input_kind": prov.get("geometry_input_kind"),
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
        "acceptance": accept,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def validate_envelope(env: Dict[str, Any]) -> List[str]:
    """Problems that make an envelope unreviewable or overstate it. Empty list means reviewable."""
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
    kind = env.get("input_kind")
    if kind is not None:
        if kind not in INPUT_KIND_CEILING:
            errs.append("unknown input_kind %r" % kind)
        else:
            ceiling = INPUT_KIND_CEILING[kind]
            geo = env.get("geometry_input_kind")
            if geo == "fixture":
                ceiling = "synthetic_fixture"
            if METHOD_RANK[m] > METHOD_RANK[ceiling]:
                errs.append("method %s overstates its input: %s input%s supports at most %s" % (
                    m, kind, " on fixture geometry" if geo == "fixture" else "", ceiling))
    stronger = [x for x in METHODS if METHOD_RANK[x] > METHOD_RANK[m]]
    if sorted(env.get("claims_not_covered") or []) != sorted(stronger):
        errs.append("claims_not_covered must list every method stronger than " + m)
    if m in BUILD_METHODS and not (env.get("build_fingerprint") or {}).get("apk_sha256"):
        errs.append(m + " evidence without an APK sha256 cannot be tied to a build")
    if m not in ("synthetic_fixture",) and not (env.get("source_commit") or env.get("worktree_fingerprint")):
        errs.append(m + " evidence without a source commit or worktree fingerprint")
    if m != "synthetic_fixture" and env.get("worktree_dirty") is True and not env.get("worktree_fingerprint"):
        errs.append("dirty worktree without a worktree fingerprint: the commit alone does not identify the code")
    if m in SCENE_METHODS and not env.get("scene_hashes"):
        errs.append(m + " evidence without scene_hashes cannot be tied to the scenes it read")
    if m in HASHED_METHODS and not (env.get("input_hashes") or env.get("scene_hashes")):
        errs.append(m + " evidence hashes no input: it cannot be tied to the data it read")
    if m == "human_acceptance":
        acc = env.get("acceptance") or {}
        for k in ACCEPTANCE_FIELDS:
            if not acc.get(k):
                errs.append("human_acceptance without acceptance." + k)
        build_id = (env.get("build_fingerprint") or {}).get("build_id")
        if acc.get("build_id") and build_id and acc["build_id"] != build_id:
            errs.append("acceptance names build %s but the envelope is for build %s" % (acc["build_id"], build_id))
    if not env.get("remaining_uncertainty"):
        errs.append("remaining_uncertainty is empty: every report states what a pass does not prove")
    return errs


def can_close_headset_complaint(env: Dict[str, Any], complaint: Optional[str] = None) -> bool:
    """Only a complete human-acceptance record closes a headset complaint, and only the complaints it
    names; never a simulation, an editor run or telemetry alone."""
    if env.get("verification_method") != "human_acceptance" or validate_envelope(env):
        return False
    return complaint is None or complaint in ((env.get("acceptance") or {}).get("complaints") or [])
