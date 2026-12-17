"""Requirement validators. Each one reads a passing evidence record and returns
the problems that stop it from counting. To add a requirement kind: write a
function here, decorate it with @register_validator("<kind>"), and add the kind
to requirementKinds in docs/project_art_plan/hero_evidence_policy.json.
"""

from __future__ import annotations

from typing import Any

from .core import Context, Manifest, is_sha256, load_json, nonempty, register_validator

try:  # Reuse the existing reference plate tooling (tools/reference_plate.py).
    import reference_plate  # type: ignore
except ImportError:  # pragma: no cover - only when tools/ is not on sys.path
    reference_plate = None  # type: ignore


def _params(req: dict[str, Any], manifest: Manifest) -> dict[str, Any]:
    resolved = manifest.resolved_params.get(str(req.get("id")))
    if isinstance(resolved, dict):
        return resolved
    params = req.get("params")
    return params if isinstance(params, dict) else {}


def _measurement(measurements: Any, dotted: str) -> tuple[bool, Any]:
    value = measurements
    for part in dotted.split("."):
        if isinstance(value, dict) and part in value:
            value = value[part]
        else:
            return False, None
    return True, value


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def check_metric(check: dict[str, Any], measurements: Any) -> str | None:
    """One metrics check. Ops: max, min, lt, gt, eq, range, includes, excludes."""
    metric = str(check.get("metric", ""))
    found, value = _measurement(measurements, metric)
    if not found:
        return f"{metric} was not measured"
    if "max" in check:
        if not _is_number(value) or value > check["max"]:
            return f"{metric} = {value}, limit {check['max']}"
    if "min" in check:
        if not _is_number(value) or value < check["min"]:
            return f"{metric} = {value}, needs at least {check['min']}"
    if "lt" in check:
        if not _is_number(value) or not value < check["lt"]:
            return f"{metric} = {value}, must be under {check['lt']}"
    if "gt" in check:
        if not _is_number(value) or not value > check["gt"]:
            return f"{metric} = {value}, must be over {check['gt']}"
    if "eq" in check and value != check["eq"]:
        return f"{metric} = {value!r}, expected {check['eq']!r}"
    if "range" in check:
        low, high = check["range"]
        if not _is_number(value) or not low <= value <= high:
            return f"{metric} = {value}, expected {low} to {high}"
    if "includes" in check:
        wanted = check["includes"] if isinstance(check["includes"], list) else [check["includes"]]
        have = set(value) if isinstance(value, list) else set()
        missing = [w for w in wanted if w not in have]
        if missing:
            return f"{metric} lacks {', '.join(map(str, missing))}"
    if "excludes" in check:
        banned = check["excludes"] if isinstance(check["excludes"], list) else [check["excludes"]]
        have = set(value) if isinstance(value, list) else {value}
        present = [b for b in banned if b in have]
        if present:
            return f"{metric} contains {', '.join(map(str, present))}"
    return None


@register_validator("metrics")
def validate_metrics(req: dict[str, Any], ev: dict[str, Any], ctx: Context, manifest: Manifest) -> list[str]:
    checks = _params(req, manifest).get("checks") or []
    measurements = ev.get("measurements") or {}
    problems = [p for p in (check_metric(c, measurements) for c in checks if isinstance(c, dict)) if p]
    if not checks:
        problems.append("requirement has no checks")
    return problems


@register_validator("artifact_set")
def validate_artifact_set(req: dict[str, Any], ev: dict[str, Any], ctx: Context, manifest: Manifest) -> list[str]:
    params = _params(req, manifest)
    roles = [str(r) for r in params.get("roles") or []]
    artifacts = [a for a in ev.get("artifacts") or [] if isinstance(a, dict)]
    present = {str(a.get("role")) for a in artifacts}
    problems = [f"no artifact for {role}" for role in roles if role not in present]
    for artifact in artifacts:
        if not is_sha256(artifact.get("sha256")):
            problems.append(f"artifact {artifact.get('path')} has no sha256")
    min_px = params.get("minShortSidePx")
    if isinstance(min_px, int) and reference_plate is not None:
        for artifact in artifacts:
            path = ctx.locate(str(artifact.get("path", "")), str(artifact.get("location", "repo")))
            if path is None or not path.is_file() or path.suffix.lower() != ".png":
                continue
            try:
                _, info = reference_plate.read_png(path)
            except reference_plate.PlateError as exc:
                problems.append(str(exc))
                continue
            if min(info.width, info.height) < min_px:
                problems.append(f"{artifact.get('path')} is {info.width}x{info.height}, needs {min_px}px short side")
    return problems


@register_validator("sockets")
def validate_sockets(req: dict[str, Any], ev: dict[str, Any], ctx: Context, manifest: Manifest) -> list[str]:
    params = _params(req, manifest)
    wanted = [str(s) for s in params.get("sockets") or []]
    measurements = ev.get("measurements") or {}
    have = measurements.get("sockets")
    problems: list[str] = []
    if not isinstance(have, list):
        return ["measurements.sockets (the socket names found on the asset) is missing"]
    missing = [s for s in wanted if s not in have]
    if missing:
        problems.append(f"missing sockets: {', '.join(missing)}")
    reach = params.get("reachMeters")
    if isinstance(reach, dict):
        measured = measurements.get("reachMeters")
        low, high = reach.get("min"), reach.get("max")
        for socket in [str(s) for s in params.get("reachSockets") or []]:
            value = measured.get(socket) if isinstance(measured, dict) else None
            if not isinstance(value, (int, float)):
                problems.append(f"reach to {socket} was not measured")
            elif (low is not None and value < low) or (high is not None and value > high):
                problems.append(f"{socket} reach {value} m, expected {low} to {high} m")
    if not wanted:
        problems.append("requirement lists no sockets")
    return problems


@register_validator("reference_plate")
def validate_reference_plate(req: dict[str, Any], ev: dict[str, Any], ctx: Context, manifest: Manifest) -> list[str]:
    params = _params(req, manifest)
    concept_id = str(params.get("conceptSource", ""))
    source = manifest.sources.get(concept_id)
    if source is None:
        return [f"conceptSource {concept_id!r} is not a declared source"]
    artifacts = [a for a in ev.get("artifacts") or [] if isinstance(a, dict)]
    roles = {str(a.get("role")): a for a in artifacts}
    problems: list[str] = []
    if "plate" not in roles:
        problems.append("no artifact with role plate (the SVG from tools/reference_plate.py)")
    reference_sha = (ev.get("measurements") or {}).get("referenceSha256")
    meta_artifact = roles.get("plate_metadata")
    if meta_artifact is not None:
        path = ctx.locate(str(meta_artifact.get("path", "")), str(meta_artifact.get("location", "repo")))
        if path is not None and path.is_file():
            try:
                meta = load_json(path)
            except Exception as exc:  # noqa: BLE001 - report, never crash the gate
                return problems + [f"plate metadata unreadable: {exc}"]
            if meta.get("schemaVersion") != 1:
                problems.append("plate metadata schemaVersion is not 1")
            reference_sha = (meta.get("reference") or {}).get("sha256")
    if not is_sha256(reference_sha):
        problems.append("cannot tell which concept the plate used (no plate_metadata or referenceSha256)")
    elif reference_sha != source.get("sha256"):
        problems.append(f"plate compares an older or different concept than {concept_id}")
    return problems


@register_validator("test_suite")
def validate_test_suite(req: dict[str, Any], ev: dict[str, Any], ctx: Context, manifest: Manifest) -> list[str]:
    params = _params(req, manifest)
    m = ev.get("measurements") or {}
    total, passed, failed = m.get("total"), m.get("passed"), m.get("failed")
    if not all(isinstance(v, int) for v in (total, passed, failed)):
        return ["measurements need integer total, passed and failed"]
    problems: list[str] = []
    if failed:
        problems.append(f"{failed} tests failed")
    if passed != total:
        problems.append(f"only {passed} of {total} tests passed")
    min_total = params.get("minTotal", 1)
    if isinstance(min_total, int) and total < min_total:
        problems.append(f"{total} tests ran, needs at least {min_total}")
    suite = params.get("suite")
    if nonempty(suite) and m.get("suite") != suite:
        problems.append(f"suite {m.get('suite')!r} is not {suite!r}")
    return problems


@register_validator("human_acceptance")
def validate_human_acceptance(req: dict[str, Any], ev: dict[str, Any], ctx: Context, manifest: Manifest) -> list[str]:
    params = _params(req, manifest)
    problems: list[str] = []
    aspect = params.get("aspect")
    if nonempty(aspect) and ev.get("aspect") != aspect:
        problems.append(f"verdict is about {ev.get('aspect')!r}, not {aspect!r}")
    if params.get("device"):
        device = str(ev.get("device") or "").lower()
        if device not in ctx.policy.devices:
            problems.append("verdict must be given on a headset (device quest3 or quest3s)")
    if params.get("requiresArtifacts") and not ev.get("artifacts"):
        problems.append("verdict must cite what was looked at (a capture or plate)")
    reviewer = str(ev.get("reviewer") or "").lower()
    if reviewer not in ctx.policy.human_reviewers:
        problems.append("reviewer is not a named human reviewer")
    return problems

