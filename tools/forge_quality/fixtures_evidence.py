"""Deliberately broken (and two valid) evidence envelopes.

Each broken envelope overstates or under-identifies its evidence in one way the envelope check
must catch. EXPECTED maps each name to substrings of the errors it must produce; an empty list
means the envelope must validate. Every value here is synthetic: the hashes are placeholders, the
names are not real builds, and the acceptance record is not anyone's acceptance.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List

from . import evidence

_FP = {"content_fingerprint": "f" * 64, "base_commit": "a" * 40, "worktree_dirty": False}
_BUILD = {"apk_sha256": "b" * 64, "build_id": "FIXTURE-BUILD-1"}
_SCENES = {"Assets/Ziptide/Scenes/ToxicCity.unity": "c" * 64}
_UNCERTAIN = ["fixture envelope: proves the envelope check, says nothing about the game"]


def _env(method: str, kind: str, **prov: Any) -> Dict[str, Any]:
    env = evidence.envelope("forge_quality.fixture", method, doc={"provenance": dict(prov)},
                            input_kind=kind, fingerprint=_FP, remaining_uncertainty=_UNCERTAIN,
                            coverage=["fixture"], exclusions=[])
    env["generated_at"] = "2026-12-18T00:00:00+00:00"  # stable for committed fixtures
    return env


def valid_export() -> Dict[str, Any]:
    return _env("exported_scene_analysis", "scene_export", scene_hashes=_SCENES)


def valid_acceptance() -> Dict[str, Any]:
    return _env("human_acceptance", "acceptance_record", build=_BUILD, scene_hashes=_SCENES,
                acceptance={"accepted_by": "FIXTURE-PERSON", "accepted_at": "2026-12-18T00:00:00Z",
                            "complaints": ["FIXTURE-COMPLAINT"], "build_id": "FIXTURE-BUILD-1"})


def fixture_claims_headset() -> Dict[str, Any]:
    # A synthetic fixture relabelled as headset telemetry: the input kind still says fixture.
    env = _env("headset_telemetry", "headset_log", build=_BUILD, scene_hashes=_SCENES)
    env["input_kind"] = "fixture"
    return env


def telemetry_on_fixture_geometry() -> Dict[str, Any]:
    # A real headset log replayed against hand-typed walls is only as real as the walls.
    return _env("headset_telemetry", "headset_log", build=_BUILD, scene_hashes=_SCENES,
                geometry_input_kind="fixture")


def packaged_without_apk() -> Dict[str, Any]:
    return _env("packaged_apk", "apk", scene_hashes=_SCENES)


def export_without_scene_hashes() -> Dict[str, Any]:
    return _env("exported_scene_analysis", "scene_export")


def dirty_without_fingerprint() -> Dict[str, Any]:
    env = valid_export()
    env["worktree_dirty"] = True
    env["worktree_fingerprint"] = ""
    return env


def uncertainty_removed() -> Dict[str, Any]:
    env = valid_export()
    env["remaining_uncertainty"] = []
    return env


def claims_trimmed() -> Dict[str, Any]:
    # Someone deleted the "not covered" list so the pass reads larger than it is.
    env = valid_export()
    env["claims_not_covered"] = []
    return env


def tier_mislabelled() -> Dict[str, Any]:
    env = valid_export()
    env["evidence_tier"] = "real_headset"
    return env


def acceptance_without_person() -> Dict[str, Any]:
    env = valid_acceptance()
    env["acceptance"] = {"accepted_at": "2026-12-18T00:00:00Z", "complaints": ["FIXTURE-COMPLAINT"]}
    return env


def acceptance_wrong_build() -> Dict[str, Any]:
    env = valid_acceptance()
    env["acceptance"] = dict(env["acceptance"], build_id="FIXTURE-BUILD-0")
    return env


ALL: Dict[str, Callable[[], Dict[str, Any]]] = {
    "evidence_valid_export": valid_export,
    "evidence_valid_acceptance": valid_acceptance,
    "evidence_fixture_claims_headset": fixture_claims_headset,
    "evidence_telemetry_on_fixture_geometry": telemetry_on_fixture_geometry,
    "evidence_packaged_without_apk": packaged_without_apk,
    "evidence_export_without_scene_hashes": export_without_scene_hashes,
    "evidence_dirty_without_fingerprint": dirty_without_fingerprint,
    "evidence_uncertainty_removed": uncertainty_removed,
    "evidence_claims_trimmed": claims_trimmed,
    "evidence_tier_mislabelled": tier_mislabelled,
    "evidence_acceptance_without_person": acceptance_without_person,
    "evidence_acceptance_wrong_build": acceptance_wrong_build,
}

EXPECTED: Dict[str, List[str]] = {
    "evidence_valid_export": [],
    "evidence_valid_acceptance": [],
    "evidence_fixture_claims_headset": ["overstates its input: fixture input"],
    "evidence_telemetry_on_fixture_geometry": ["on fixture geometry"],
    "evidence_packaged_without_apk": ["without an APK sha256"],
    "evidence_export_without_scene_hashes": ["without scene_hashes", "hashes no input"],
    "evidence_dirty_without_fingerprint": ["dirty worktree"],
    "evidence_uncertainty_removed": ["remaining_uncertainty is empty"],
    "evidence_claims_trimmed": ["claims_not_covered must list"],
    "evidence_tier_mislabelled": ["evidence_tier 'real_headset' does not match"],
    "evidence_acceptance_without_person": ["acceptance.accepted_by"],
    "evidence_acceptance_wrong_build": ["acceptance names build FIXTURE-BUILD-0"],
}


def check(name: str) -> List[str]:
    """Problems with one fixture's detection: missed expected errors, or errors on a valid one."""
    errs = evidence.validate_envelope(ALL[name]())
    want = EXPECTED[name]
    if not want:
        return ["valid envelope rejected: " + e for e in errs]
    return ["missed: " + w for w in want if not any(w in e for e in errs)]
