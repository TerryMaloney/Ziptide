"""Hero asset evidence model: policy, manifests, fingerprints and evaluation.

Everything here is pure Python (standard library only) so it runs in Fast
Preflight, in CI and on Terry's Windows checkout. It never opens Unity, never
calls a paid service and never edits runtime content.

Vocabulary
- *Source*: an input the asset is built from (concept PNG, GLB, .blend, FBX,
  animation pack). Each source is pinned by a sha256 in the manifest.
- *Requirement*: one thing the asset must prove, in one stage.
- *Evidence*: a record that something was measured, captured, tested or
  judged, taken against a specific source fingerprint and requirement hash.
- An evidence record is *stale* when the sources or the requirement it was
  taken against have changed since, when one of its artifacts changed, or when
  it is older than its kind allows. A human or device rejection goes stale only
  when the sources change: rewording a requirement never clears a rejection.
- A *placeholder* source (flagged, or a hash that is obviously not a real
  file's) can never let a requirement count as satisfied.
- Every requirement is on a *track*: ``engineering`` (measurements and tests
  that run on the exported files) or ``visual`` (concept, captures and human
  verdicts). The asset verdict needs both; each track also gets a verdict of
  its own so established engineering evidence is visible while visual
  acceptance is still open.
- *dependencyModel 2* (opt-in per manifest): an engineering requirement no
  longer depends on concept-stage sources, because concept art never feeds a
  measurement or a test. Manifests without it keep the original rule, so
  historical records keep their fingerprints.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable, Iterable

MANIFEST_SCHEMA_VERSION = 1
POLICY_SCHEMA_VERSION = 1
EVIDENCE_STATUSES = ("pass", "fail", "rejected", "pending")
SOURCE_LOCATIONS = ("repo", "external")
ARTIFACT_LOCATIONS = ("repo", "external")
ASSET_TIERS = ("A", "B", "B+", "C")
MOTIONS = ("static", "animated", "vehicle")
DEPENDENCY_MODELS = (1, 2)
TRACKS = ("engineering", "visual")
TRACK_ESTABLISHED = "established"
EMPTY_FILE_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

# Requirement outcomes, best to worst for reporting order.
SATISFIED = "SATISFIED"
MISSING = "MISSING"
PENDING = "PENDING"
STALE = "STALE"
INSUFFICIENT = "INSUFFICIENT"
FAILED = "FAILED"
REJECTED = "REJECTED"

VERDICT_ACCEPTED = "accepted"
VERDICT_INCOMPLETE = "incomplete"
VERDICT_REJECTED = "rejected"


class Insufficient(str):
    """A validator problem meaning "this record cannot prove it" rather than
    "the asset fails it" (for example, a number that was never measured). A
    record whose only problems are Insufficient makes the requirement
    INSUFFICIENT instead of FAILED, so missing proof never reads as a failed asset."""


class HeroEvidenceError(RuntimeError):
    """Raised when a manifest or policy cannot be read at all."""


@dataclass(frozen=True)
class Finding:
    severity: str  # "error" (structure, blocks the gate) or "warning"
    code: str
    message: str
    asset: str = ""
    ref: str = ""


@dataclass
class RequirementResult:
    id: str
    stage: str
    title: str
    owner: str
    required: bool
    outcome: str
    detail: list[str] = field(default_factory=list)
    evidence_id: str = ""
    provisional: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "stage": self.stage,
            "title": self.title,
            "owner": self.owner,
            "required": self.required,
            "outcome": self.outcome,
            "evidenceId": self.evidence_id,
            "detail": list(self.detail),
            "provisional": list(self.provisional),
        }


@dataclass
class AssetResult:
    asset_id: str
    display_name: str
    manifest_path: str
    version: int
    tier: str
    verdict: str
    expected_verdict: str | None
    requirements: list[RequirementResult]
    findings: list[Finding]
    tracks: dict[str, str] = field(default_factory=dict)

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "error"]

    def to_dict(self) -> dict[str, Any]:
        return {
            "assetId": self.asset_id,
            "displayName": self.display_name,
            "manifestPath": self.manifest_path,
            "manifestVersion": self.version,
            "tier": self.tier,
            "verdict": self.verdict,
            "tracks": dict(self.tracks),
            "expectedVerdict": self.expected_verdict,
            "requirements": [r.to_dict() for r in self.requirements],
            "findings": [asdict(f) for f in self.findings],
        }


# ---------------------------------------------------------------------------
# Small helpers


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def load_json(path: Path) -> Any:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise HeroEvidenceError(f"Could not read {path}: {exc}") from exc
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise HeroEvidenceError(
            f"{path} is invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc


def is_sha256(value: Any) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(ch in "0123456789abcdef" for ch in value)
    )


def looks_like_placeholder_hash(value: Any) -> bool:
    """Hashes no real asset file has: the empty file, one repeated digit, or a
    short repeating pattern such as 0123...ef0123...ef or abab...ab."""
    if not is_sha256(value):
        return False
    if value == EMPTY_FILE_SHA256 or len(set(value)) <= 2:
        return True
    return any(value == value[:size] * (64 // size) for size in (1, 2, 4, 8, 16, 32))


def is_placeholder_source(source: dict[str, Any]) -> bool:
    return bool(source.get("placeholder")) or looks_like_placeholder_hash(source.get("sha256"))


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def safe_join(base: Path, raw: str) -> Path | None:
    """Join a relative path under base; None when absolute or escaping."""
    normalized = raw.replace("\\", "/").strip()
    candidate = Path(normalized)
    if candidate.is_absolute() or normalized.startswith("/"):
        return None
    resolved_base = base.resolve()
    resolved = (resolved_base / candidate).resolve()
    try:
        resolved.relative_to(resolved_base)
    except ValueError:
        return None
    return resolved


def parse_day(raw: Any) -> date | None:
    if not nonempty(raw):
        return None
    text = str(raw).strip()
    try:
        if len(text) == 10:
            return date.fromisoformat(text)
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def short(fingerprint: str) -> str:
    return fingerprint[:12] if fingerprint else "-"


# ---------------------------------------------------------------------------
# Policy


@dataclass(frozen=True)
class Policy:
    stages: tuple[str, ...]
    lanes: dict[str, tuple[str, ...]]
    human_reviewers: frozenset[str]
    devices: frozenset[str]
    evidence_kinds: dict[str, dict[str, Any]]
    requirement_kinds: dict[str, dict[str, Any]]
    tier_rules: dict[str, dict[str, Any]]
    motion_rules: dict[str, dict[str, Any]] = field(default_factory=dict)
    morphology: dict[str, Any] = field(default_factory=dict)
    engineering_excludes_stages: tuple[str, ...] = ()

    def stage_index(self, stage: str) -> int:
        return self.stages.index(stage)

    def authority(self, evidence_kind: str) -> str:
        return str(self.evidence_kinds.get(evidence_kind, {}).get("authority", ""))

    def track(self, req: dict[str, Any]) -> str:
        """engineering or visual: the requirement's own track, else its kind's."""
        explicit = req.get("track")
        if explicit in TRACKS:
            return str(explicit)
        kind_track = self.requirement_kinds.get(str(req.get("kind")), {}).get("track")
        return str(kind_track) if kind_track in TRACKS else "visual"


def load_policy(path: Path) -> Policy:
    data = load_json(path)
    if not isinstance(data, dict) or data.get("schemaVersion") != POLICY_SCHEMA_VERSION:
        raise HeroEvidenceError(f"{path}: policy schemaVersion must be {POLICY_SCHEMA_VERSION}.")
    stages = data.get("stages")
    if not isinstance(stages, list) or not stages or not all(nonempty(s) for s in stages):
        raise HeroEvidenceError(f"{path}: stages must be a non-empty list of names.")
    evidence_kinds = data.get("evidenceKinds")
    requirement_kinds = data.get("requirementKinds")
    if not isinstance(evidence_kinds, dict) or not isinstance(requirement_kinds, dict):
        raise HeroEvidenceError(f"{path}: evidenceKinds and requirementKinds must be objects.")
    lanes = {
        str(name): tuple(str(a) for a in agents)
        for name, agents in (data.get("lanes") or {}).items()
    }
    morphology: dict[str, Any] = {}
    morphology_ref = data.get("morphology")
    if nonempty(morphology_ref):
        morphology_path = path.parent / str(morphology_ref)
        if morphology_path.is_file():
            morphology = load_json(morphology_path)
            if not isinstance(morphology, dict):
                raise HeroEvidenceError(f"{morphology_path}: root must be an object.")
        else:
            # Only manifests that use morphology need the file; they report it missing.
            morphology = {"_missing": str(morphology_ref)}
    return Policy(
        stages=tuple(stages),
        lanes=lanes,
        human_reviewers=frozenset(str(r).lower() for r in data.get("humanReviewers", [])),
        devices=frozenset(str(d).lower() for d in data.get("devices", [])),
        evidence_kinds=evidence_kinds,
        requirement_kinds=requirement_kinds,
        tier_rules=dict(data.get("tierRules") or {}),
        motion_rules=dict(data.get("motionRules") or {}),
        morphology=morphology,
        engineering_excludes_stages=tuple(str(s) for s in data.get("engineeringExcludesStages") or []),
    )


# ---------------------------------------------------------------------------
# Evaluation context


@dataclass
class Context:
    root: Path
    policy: Policy
    asset_root: Path | None = None
    today: date | None = None

    def locate(self, raw: str, location: str) -> Path | None:
        """Resolve a repo- or asset-root-relative path; None if unreachable."""
        if location == "repo":
            return safe_join(self.root, raw)
        if location == "external" and self.asset_root is not None:
            return safe_join(self.asset_root, raw)
        return None


# Validators: kind -> fn(requirement, evidence, context, manifest) -> problems.
Validator = Callable[[dict[str, Any], dict[str, Any], Context, "Manifest"], list[str]]
VALIDATORS: dict[str, Validator] = {}
# Extra content folded into a requirement's hash, by requirement kind: lets a
# kind whose meaning depends on manifest-level data (morphology, approved
# aliases) go stale when that data changes. Kinds without a hook hash as before.
HashExtra = Callable[[dict[str, Any], "Manifest", Policy], Any]
HASH_EXTRAS: dict[str, HashExtra] = {}
# Structure checks on a whole manifest, run after the built-in ones.
ManifestCheck = Callable[["Manifest", Context], list[Finding]]
MANIFEST_CHECKS: list[ManifestCheck] = []


def register_validator(kind: str) -> Callable[[Validator], Validator]:
    """Register a requirement kind. Add the kind to the policy too."""

    def decorator(fn: Validator) -> Validator:
        VALIDATORS[kind] = fn
        return fn

    return decorator


# ---------------------------------------------------------------------------
# References: let a requirement pull values from another repo JSON file, so
# the checker reuses existing contracts (e.g. mk2_room_socket_manifest.json)
# instead of copying them.


def resolve_ref(ref: Any, ctx: Context) -> tuple[Any, str]:
    """Resolve {"from": {...}} to (value, file sha256). Raises ValueError."""
    if not isinstance(ref, dict):
        raise ValueError("reference must be an object")
    raw_path = ref.get("path")
    if not nonempty(raw_path):
        raise ValueError("reference.path is required")
    path = safe_join(ctx.root, str(raw_path))
    if path is None or not path.is_file():
        raise ValueError(f"reference file {raw_path} does not exist in the repository")
    data = load_json(path)
    value: Any = data
    pointer = str(ref.get("pointer", ""))
    for part in [p for p in pointer.split("/") if p]:
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(value, list):
            try:
                value = value[int(part)]
            except (ValueError, IndexError) as exc:
                raise ValueError(f"pointer {pointer} not found in {raw_path}") from exc
        elif isinstance(value, dict) and part in value:
            value = value[part]
        else:
            raise ValueError(f"pointer {pointer} not found in {raw_path}")
    where = ref.get("where")
    if where is not None:
        if not isinstance(value, list) or not isinstance(where, dict):
            raise ValueError("where needs a list target and an object filter")
        value = [
            item
            for item in value
            if isinstance(item, dict)
            and all(
                (item.get(k) in v) if isinstance(v, list) else item.get(k) == v
                for k, v in where.items()
            )
        ]
        if not value:
            raise ValueError(f"where {where} matched nothing in {raw_path}{pointer}")
    pluck = ref.get("pluck")
    if pluck is not None:
        if not isinstance(value, list):
            raise ValueError("pluck needs a list target")
        plucked: list[Any] = []
        for item in value:
            if not isinstance(item, dict) or pluck not in item:
                raise ValueError(f"pluck {pluck} missing in {raw_path}{pointer}")
            entry = item[pluck]
            plucked.extend(entry if isinstance(entry, list) else [entry])
        value = plucked
    return value, sha256_file(path)


def resolve_params(params: Any, ctx: Context, refs: list[str]) -> Any:
    """Replace every {"from": {...}} inside params with its value."""
    if isinstance(params, dict):
        if set(params.keys()) == {"from"}:
            value, digest = resolve_ref(params["from"], ctx)
            refs.append(f"{params['from'].get('path')}@{digest}")
            return value
        return {k: resolve_params(v, ctx, refs) for k, v in params.items()}
    if isinstance(params, list):
        return [resolve_params(v, ctx, refs) for v in params]
    return params


# ---------------------------------------------------------------------------
# Manifest


@dataclass
class Manifest:
    path: Path
    data: dict[str, Any]
    asset_id: str
    sources: dict[str, dict[str, Any]]
    requirements: list[dict[str, Any]]
    evidence: list[dict[str, Any]]
    resolved_params: dict[str, Any] = field(default_factory=dict)
    requirement_refs: dict[str, list[str]] = field(default_factory=dict)

    def requirement(self, requirement_id: str) -> dict[str, Any] | None:
        for req in self.requirements:
            if req.get("id") == requirement_id:
                return req
        return None


def load_manifest(
    path: Path,
    ctx: Context,
    extra_evidence: Iterable[dict[str, Any]] = (),
) -> tuple[Manifest | None, list[Finding]]:
    """Load a manifest plus its optional evidence ledger, with structure checks.

    extra_evidence: records from a local ledger (hero_evidence_gate.py local),
    checked exactly like evidence in the repository."""
    findings: list[Finding] = []
    data = load_json(path)
    if not isinstance(data, dict):
        raise HeroEvidenceError(f"{path}: manifest root must be an object.")
    asset_id = str(data.get("assetId") or "").strip()

    def err(code: str, message: str, ref: str = "") -> None:
        findings.append(Finding("error", code, message, asset_id or path.name, ref))

    if data.get("schemaVersion") != MANIFEST_SCHEMA_VERSION:
        err("SCHEMA_VERSION", f"schemaVersion must be {MANIFEST_SCHEMA_VERSION}.")
    if not asset_id:
        err("ASSET_ID_REQUIRED", "assetId is required.")
    if not nonempty(data.get("displayName")):
        err("DISPLAY_NAME_REQUIRED", "displayName is required.")
    if data.get("tier") not in ASSET_TIERS:
        err("TIER_INVALID", f"tier must be one of {list(ASSET_TIERS)}.")
    motion = data.get("motion")
    if motion is not None and motion not in MOTIONS:
        err("MOTION_INVALID", f"motion must be one of {list(MOTIONS)}.")
    if not isinstance(data.get("version"), int) or data.get("version", 0) < 1:
        err("VERSION_INVALID", "version must be an integer >= 1; bump it when sources change.")
    expected = data.get("expectVerdict")
    if expected is not None and expected not in (
        VERDICT_ACCEPTED,
        VERDICT_INCOMPLETE,
        VERDICT_REJECTED,
    ):
        err("EXPECT_VERDICT_INVALID", "expectVerdict must be accepted, incomplete or rejected.")
    if data.get("dependencyModel", 1) not in DEPENDENCY_MODELS:
        err("DEPENDENCY_MODEL_INVALID", f"dependencyModel must be one of {list(DEPENDENCY_MODELS)}.")

    # Sources -------------------------------------------------------------
    sources: dict[str, dict[str, Any]] = {}
    raw_sources = data.get("sources")
    if not isinstance(raw_sources, list) or not raw_sources:
        err("SOURCES_REQUIRED", "sources must be a non-empty list.")
        raw_sources = []
    for index, src in enumerate(raw_sources):
        ref = f"sources[{index}]"
        if not isinstance(src, dict):
            err("SOURCE_INVALID", f"{ref} must be an object.", ref)
            continue
        sid = str(src.get("id") or "").strip()
        if not sid:
            err("SOURCE_ID_REQUIRED", f"{ref}.id is required.", ref)
            continue
        if sid in sources:
            err("SOURCE_ID_DUPLICATE", f"source id {sid} is used twice.", sid)
        if src.get("stage") not in ctx.policy.stages:
            err("SOURCE_STAGE_INVALID", f"source {sid} stage must be one of the policy stages.", sid)
        location = src.get("location", "repo")
        if location not in SOURCE_LOCATIONS:
            err("SOURCE_LOCATION_INVALID", f"source {sid} location must be repo or external.", sid)
        if not nonempty(src.get("path")):
            err("SOURCE_PATH_REQUIRED", f"source {sid} needs a path.", sid)
        declared = src.get("sha256")
        if is_sha256(declared) and is_placeholder_source(src):
            findings.append(
                Finding(
                    "warning",
                    "SOURCE_PLACEHOLDER",
                    f"source {sid} has a placeholder hash, so nothing resting on it can pass. "
                    "Pin the real file (hero_evidence_gate.py local --pin).",
                    asset_id,
                    sid,
                )
            )
        if not is_sha256(declared):
            err(
                "SOURCE_UNPINNED",
                f"source {sid} needs a lowercase sha256 so evidence can be tied to this exact file.",
                sid,
            )
        elif nonempty(src.get("path")) and not src.get("placeholder"):
            located = ctx.locate(str(src["path"]), str(location))
            if location == "repo" and located is None:
                err("SOURCE_PATH_INVALID", f"source {sid} path must stay inside the repository.", sid)
            elif located is not None:
                if not located.is_file():
                    if location == "repo":
                        err("SOURCE_MISSING", f"source {sid} file {src['path']} does not exist.", sid)
                    else:
                        findings.append(
                            Finding(
                                "warning",
                                "SOURCE_NOT_UNDER_ASSET_ROOT",
                                f"source {sid} not found under the asset root; using the pinned hash.",
                                asset_id,
                                sid,
                            )
                        )
                elif sha256_file(located) != declared:
                    err(
                        "SOURCE_CHANGED",
                        f"source {sid} no longer matches its pinned sha256. Pin the new hash and "
                        "bump version; evidence taken against the old file then shows as stale.",
                        sid,
                    )
        sources[sid] = src

    # Requirements --------------------------------------------------------
    requirements: list[dict[str, Any]] = []
    raw_requirements = data.get("requirements")
    if not isinstance(raw_requirements, list) or not raw_requirements:
        err("REQUIREMENTS_REQUIRED", "requirements must be a non-empty list.")
        raw_requirements = []
    seen: set[str] = set()
    lanes = set(ctx.policy.lanes)
    for index, req in enumerate(raw_requirements):
        ref = f"requirements[{index}]"
        if not isinstance(req, dict):
            err("REQUIREMENT_INVALID", f"{ref} must be an object.", ref)
            continue
        rid = str(req.get("id") or "").strip()
        if not rid:
            err("REQUIREMENT_ID_REQUIRED", f"{ref}.id is required.", ref)
            continue
        if rid in seen:
            err("REQUIREMENT_ID_DUPLICATE", f"requirement id {rid} is used twice.", rid)
        seen.add(rid)
        if req.get("stage") not in ctx.policy.stages:
            err("REQUIREMENT_STAGE_INVALID", f"requirement {rid} has an unknown stage.", rid)
        kind = req.get("kind")
        if kind not in ctx.policy.requirement_kinds or kind not in VALIDATORS:
            err("REQUIREMENT_KIND_UNKNOWN", f"requirement {rid} kind {kind!r} is not registered.", rid)
        if "track" in req:
            # A requirement may move itself to the stricter visual track, never
            # the other way: a likeness or keeper check relabelled engineering
            # would let engineering read as established without Terry's eyes.
            kind_track = ctx.policy.requirement_kinds.get(str(kind), {}).get("track", "visual")
            if req.get("track") not in TRACKS:
                err("TRACK_INVALID", f"requirement {rid} track must be one of {list(TRACKS)}.", rid)
            elif req.get("track") == "engineering" and kind_track != "engineering":
                err("TRACK_OVERRIDE_INVALID",
                    f"requirement {rid} is a {kind} check, which belongs to the visual track; it cannot be moved to engineering.", rid)
        if not nonempty(req.get("title")):
            err("REQUIREMENT_TITLE_REQUIRED", f"requirement {rid} needs a title.", rid)
        owner = req.get("owner")
        if lanes and owner not in lanes:
            err("REQUIREMENT_OWNER_INVALID", f"requirement {rid} owner must be one of {sorted(lanes)}.", rid)
        accepts = req.get("accepts")
        if accepts is not None:
            if not isinstance(accepts, list) or not accepts:
                err("ACCEPTS_INVALID", f"requirement {rid} accepts must be a non-empty list.", rid)
            else:
                for kind_name in accepts:
                    if kind_name not in ctx.policy.evidence_kinds:
                        err("ACCEPTS_UNKNOWN_KIND", f"requirement {rid} accepts unknown kind {kind_name}.", rid)
        for sid in req.get("dependsOn") or []:
            if sid not in sources:
                err("DEPENDS_ON_UNKNOWN_SOURCE", f"requirement {rid} depends on unknown source {sid}.", rid)
        requirements.append(req)

    # Evidence (inline + optional ledger) ----------------------------------
    evidence: list[dict[str, Any]] = []
    inline = data.get("evidence", [])
    if not isinstance(inline, list):
        err("EVIDENCE_INVALID", "evidence must be a list.")
        inline = []
    evidence.extend(inline)
    ledger = data.get("evidenceLedger")
    if ledger is not None:
        ledger_path = safe_join(ctx.root, str(ledger)) if nonempty(ledger) else None
        if ledger_path is None or not ledger_path.is_file():
            err("LEDGER_MISSING", f"evidenceLedger {ledger} does not exist.")
        else:
            ledger_data = load_json(ledger_path)
            entries = ledger_data.get("evidence") if isinstance(ledger_data, dict) else None
            if not isinstance(entries, list):
                err("LEDGER_INVALID", f"evidenceLedger {ledger} must hold an evidence list.")
            else:
                if ledger_data.get("assetId") != asset_id:
                    err("LEDGER_ASSET_MISMATCH", f"evidenceLedger {ledger} belongs to another asset.")
                evidence.extend(entries)
    evidence.extend(extra_evidence)

    evidence_ids: set[str] = set()
    for index, ev in enumerate(evidence):
        ref = f"evidence[{index}]"
        if not isinstance(ev, dict):
            err("EVIDENCE_ENTRY_INVALID", f"{ref} must be an object.", ref)
            continue
        eid = str(ev.get("id") or "").strip()
        if not eid:
            err("EVIDENCE_ID_REQUIRED", f"{ref}.id is required.", ref)
            continue
        if eid in evidence_ids:
            err("EVIDENCE_ID_DUPLICATE", f"evidence id {eid} is used twice.", eid)
        evidence_ids.add(eid)
        if ev.get("requirement") not in seen:
            err("EVIDENCE_REQUIREMENT_UNKNOWN", f"evidence {eid} points at unknown requirement.", eid)
        if ev.get("kind") not in ctx.policy.evidence_kinds:
            err("EVIDENCE_KIND_UNKNOWN", f"evidence {eid} kind {ev.get('kind')!r} is unknown.", eid)
        if ev.get("status") not in EVIDENCE_STATUSES:
            err("EVIDENCE_STATUS_INVALID", f"evidence {eid} status must be one of {list(EVIDENCE_STATUSES)}.", eid)
        if parse_day(ev.get("recordedAt")) is None:
            err("EVIDENCE_DATE_INVALID", f"evidence {eid} recordedAt must be an ISO date or time.", eid)
        if not nonempty(ev.get("recordedBy")):
            err("EVIDENCE_RECORDER_REQUIRED", f"evidence {eid} needs recordedBy.", eid)
        if not is_sha256(ev.get("sourceFingerprint")):
            err("EVIDENCE_UNFINGERPRINTED", f"evidence {eid} needs the sourceFingerprint it was taken against.", eid)
        if not is_sha256(ev.get("requirementHash")):
            err("EVIDENCE_REQUIREMENT_HASH_MISSING", f"evidence {eid} needs the requirementHash it was taken against.", eid)
        for a_index, artifact in enumerate(ev.get("artifacts") or []):
            if not isinstance(artifact, dict) or not nonempty(artifact.get("path")):
                err("ARTIFACT_INVALID", f"evidence {eid} artifacts[{a_index}] needs a path.", eid)
            elif artifact.get("location", "repo") not in ARTIFACT_LOCATIONS:
                err("ARTIFACT_LOCATION_INVALID", f"evidence {eid} artifact location must be repo or external.", eid)
            elif artifact.get("sha256") is not None and not is_sha256(artifact.get("sha256")):
                err("ARTIFACT_HASH_INVALID", f"evidence {eid} artifact sha256 must be lowercase hex.", eid)

    manifest = Manifest(
        path=path,
        data=data,
        asset_id=asset_id or path.name,
        sources=sources,
        requirements=requirements,
        evidence=[e for e in evidence if isinstance(e, dict)],
    )

    # Resolve requirement params now so reference problems surface early.
    for req in requirements:
        rid = str(req.get("id"))
        refs: list[str] = []
        try:
            manifest.resolved_params[rid] = resolve_params(req.get("params", {}), ctx, refs)
        except (ValueError, HeroEvidenceError) as exc:
            err("PARAMS_REFERENCE_INVALID", f"requirement {rid}: {exc}", rid)
            manifest.resolved_params[rid] = {}
        manifest.requirement_refs[rid] = refs

    findings.extend(_tier_findings(manifest, ctx))
    for check in MANIFEST_CHECKS:
        findings.extend(check(manifest, ctx))
    return manifest, findings


def _tier_findings(manifest: Manifest, ctx: Context) -> list[Finding]:
    rules = ctx.policy.tier_rules.get(str(manifest.data.get("tier")))
    if not rules:
        return []
    findings: list[Finding] = []
    stages = {req.get("stage") for req in manifest.requirements if req.get("required", True)}
    for stage in rules.get("requiredStages", []):
        if stage not in stages:
            findings.append(
                Finding(
                    "error",
                    "TIER_STAGE_UNCOVERED",
                    f"tier {manifest.data.get('tier')} needs at least one required {stage} requirement.",
                    manifest.asset_id,
                    stage,
                )
            )
    if rules.get("requireHumanDeviceAcceptance"):
        has_device_acceptance = any(
            req.get("kind") == "human_acceptance"
            and req.get("required", True)
            and (req.get("params") or {}).get("device")
            for req in manifest.requirements
        )
        if not has_device_acceptance:
            findings.append(
                Finding(
                    "error",
                    "HUMAN_DEVICE_ACCEPTANCE_REQUIRED",
                    "this tier needs a required human_acceptance requirement judged on a headset "
                    "(params.device). Automated tests never stand in for it.",
                    manifest.asset_id,
                )
            )
    required_reqs = [req for req in manifest.requirements if req.get("required", True)]
    if rules.get("requireFrameTiming") and not any(
        req.get("kind") == "frame_timing" for req in required_reqs
    ):
        findings.append(
            Finding(
                "error",
                "FRAME_TIMING_REQUIRED",
                "this tier needs a required frame_timing requirement: per-frame times and dropped "
                "frames from a headset capture, not an FPS average.",
                manifest.asset_id,
            )
        )
    motion = manifest.data.get("motion")
    if rules.get("requireMotion") and motion is None:
        findings.append(
            Finding(
                "error",
                "MOTION_REQUIRED",
                f"tier {manifest.data.get('tier')} must say whether the asset moves: "
                f"motion is one of {list(MOTIONS)}.",
                manifest.asset_id,
            )
        )
    findings.extend(_motion_findings(manifest, ctx, required_reqs))
    return findings


def _motion_findings(
    manifest: Manifest, ctx: Context, required_reqs: list[dict[str, Any]]
) -> list[Finding]:
    """A moving hero asset must prove its motion: animation evidence and a
    person's verdict on the movement in the headset (the SpikeStalker lesson)."""
    rules = ctx.policy.motion_rules.get(str(manifest.data.get("motion")))
    if not rules:
        return []
    findings: list[Finding] = []
    kinds = rules.get("animationKinds") or []
    animation = [
        req for req in required_reqs
        if req.get("stage") == "animation" and (not kinds or req.get("kind") in kinds)
    ]
    if rules.get("requireAnimation") and not animation:
        findings.append(
            Finding(
                "error",
                "MOTION_ANIMATION_REQUIRED",
                f"a {manifest.data.get('motion')} hero asset needs a required animation-stage "
                f"requirement of kind {' or '.join(kinds) or 'any'}.",
                manifest.asset_id,
            )
        )
    aspects = rules.get("movementAspects") or []
    if aspects and not any(
        req.get("kind") == "human_acceptance"
        and (req.get("params") or {}).get("device")
        and (req.get("params") or {}).get("aspect") in aspects
        for req in required_reqs
    ):
        findings.append(
            Finding(
                "error",
                "MOTION_ACCEPTANCE_REQUIRED",
                f"a {manifest.data.get('motion')} hero asset needs a person's headset verdict on how "
                f"it moves (human_acceptance aspect {' or '.join(aspects)}, params.device).",
                manifest.asset_id,
            )
        )
    return findings


# ---------------------------------------------------------------------------
# Fingerprints


def dependency_model(manifest: Manifest) -> int:
    model = manifest.data.get("dependencyModel", 1)
    return model if model in DEPENDENCY_MODELS else 1


def requirement_sources(manifest: Manifest, req: dict[str, Any], policy: Policy) -> list[str]:
    """Sources a requirement depends on: explicit dependsOn, else every source
    from the same or an earlier stage (a concept change stales everything after
    it; an animation change does not stale geometry). Under dependencyModel 2
    an engineering requirement skips the stages in engineeringExcludesStages
    (concept): a measurement or test of the exported files never reads them."""
    explicit = req.get("dependsOn")
    if explicit:
        return sorted(str(s) for s in explicit)
    stage = req.get("stage")
    if stage not in policy.stages:
        return sorted(manifest.sources)
    limit = policy.stage_index(stage)
    skip: tuple[str, ...] = ()
    if dependency_model(manifest) == 2 and policy.track(req) == "engineering":
        skip = policy.engineering_excludes_stages
    return sorted(
        sid
        for sid, src in manifest.sources.items()
        if src.get("stage") in policy.stages
        and policy.stage_index(src["stage"]) <= limit
        and src.get("stage") not in skip
    )


def source_fingerprint(manifest: Manifest, req: dict[str, Any], policy: Policy) -> str:
    lines = [
        f"{sid}={manifest.sources.get(sid, {}).get('sha256', '')}"
        for sid in requirement_sources(manifest, req, policy)
    ]
    return sha256_text("hero-evidence-sources-v1\n" + "\n".join(lines))


def requirement_hash(manifest: Manifest, req: dict[str, Any], policy: Policy) -> str:
    rid = str(req.get("id"))
    payload = {
        "id": rid,
        "stage": req.get("stage"),
        "kind": req.get("kind"),
        "params": manifest.resolved_params.get(rid, req.get("params", {})),
        "accepts": accepted_kinds(req, policy),
        "refs": manifest.requirement_refs.get(rid, []),
    }
    extra = HASH_EXTRAS.get(str(req.get("kind")))
    if extra is not None:
        payload["semantic"] = extra(req, manifest, policy)
    return sha256_text("hero-evidence-requirement-v1\n" + canonical_json(payload))


def accepted_kinds(req: dict[str, Any], policy: Policy) -> list[str]:
    accepts = req.get("accepts")
    if isinstance(accepts, list) and accepts:
        return sorted(str(a) for a in accepts)
    kind_rules = policy.requirement_kinds.get(str(req.get("kind")), {})
    return sorted(str(a) for a in kind_rules.get("defaultAccepts", []))


# ---------------------------------------------------------------------------
# Evaluation


def _staleness(
    ev: dict[str, Any],
    req: dict[str, Any],
    manifest: Manifest,
    ctx: Context,
) -> list[str]:
    reasons: list[str] = []
    current_sources = source_fingerprint(manifest, req, ctx.policy)
    if ev.get("sourceFingerprint") != current_sources:
        reasons.append(
            f"taken against sources {short(str(ev.get('sourceFingerprint')))}, "
            f"now {short(current_sources)} (an input file changed)"
        )
    sticky_rejection = ev.get("status") in ("rejected", "fail") and ctx.policy.authority(
        str(ev.get("kind"))
    ) in ("human", "device")
    current_req = requirement_hash(manifest, req, ctx.policy)
    if ev.get("requirementHash") != current_req and not sticky_rejection:
        reasons.append("the requirement changed after this evidence was taken")
    for artifact in ev.get("artifacts") or []:
        if not isinstance(artifact, dict) or not nonempty(artifact.get("path")):
            continue
        located = ctx.locate(str(artifact["path"]), str(artifact.get("location", "repo")))
        if located is None:
            continue
        if not located.is_file():
            if artifact.get("location", "repo") == "repo":
                reasons.append(f"artifact {artifact['path']} is missing")
            continue
        if is_sha256(artifact.get("sha256")) and sha256_file(located) != artifact["sha256"]:
            reasons.append(f"artifact {artifact['path']} changed after it was recorded")
    max_age = ctx.policy.evidence_kinds.get(str(ev.get("kind")), {}).get("maxAgeDays")
    recorded = parse_day(ev.get("recordedAt"))
    if isinstance(max_age, int) and recorded and ctx.today and not sticky_rejection:
        age = (ctx.today - recorded).days
        if age > max_age:
            reasons.append(f"{age} days old; {ev.get('kind')} expires after {max_age}")
    return reasons


def _admissibility(ev: dict[str, Any], req: dict[str, Any], ctx: Context) -> list[str]:
    """Problems that make a record unable to count for this requirement."""
    problems: list[str] = []
    kind = str(ev.get("kind"))
    accepts = accepted_kinds(req, ctx.policy)
    if kind not in accepts:
        authority = ctx.policy.authority(kind) or "unknown"
        problems.append(
            f"{kind} ({authority}) cannot prove this; it accepts only {', '.join(accepts)}"
        )
        return problems
    rules = ctx.policy.evidence_kinds.get(kind, {})
    for field_name in rules.get("requiredFields", []):
        if not nonempty(ev.get(field_name)):
            problems.append(f"{kind} needs {field_name}")
    if rules.get("authority") == "device" and nonempty(ev.get("device")):
        if str(ev["device"]).lower() not in ctx.policy.devices:
            problems.append(f"device {ev['device']} is not one of {sorted(ctx.policy.devices)}")
    if rules.get("authority") == "human" and nonempty(ev.get("reviewer")):
        if str(ev["reviewer"]).lower() not in ctx.policy.human_reviewers:
            problems.append(
                f"reviewer {ev['reviewer']} is not a named human reviewer "
                f"({', '.join(sorted(ctx.policy.human_reviewers))})"
            )
    return problems


def evaluate_requirement(
    req: dict[str, Any], manifest: Manifest, ctx: Context
) -> RequirementResult:
    rid = str(req.get("id"))
    result = RequirementResult(
        id=rid,
        stage=str(req.get("stage")),
        title=str(req.get("title", "")),
        owner=str(req.get("owner", "")),
        required=bool(req.get("required", True)),
        outcome=MISSING,
        provisional=provisional_items(req, manifest),
    )
    records = [ev for ev in manifest.evidence if ev.get("requirement") == rid]
    if not records:
        result.detail.append("no evidence recorded")
        return result

    admissible: list[dict[str, Any]] = []
    for ev in records:
        problems = _admissibility(ev, req, ctx)
        if problems:
            result.detail.append(f"{ev.get('id')} does not count: {'; '.join(problems)}")
        else:
            admissible.append(ev)
    if not admissible:
        result.outcome = INSUFFICIENT
        return result

    admissible.sort(key=lambda ev: (str(ev.get("recordedAt")), str(ev.get("id"))))
    latest = admissible[-1]
    result.evidence_id = str(latest.get("id"))
    stale = _staleness(latest, req, manifest, ctx)
    if stale:
        result.outcome = STALE
        result.detail.append(f"{latest.get('id')} is stale: {'; '.join(stale)}")
        return result

    status = latest.get("status")
    note = f" ({latest['notes']})" if nonempty(latest.get("notes")) else ""
    if status == "pending":
        result.outcome = PENDING
        result.detail.append(f"{latest.get('id')} is pending{note}")
        return result
    if status == "rejected":
        result.outcome = REJECTED
        quote = latest.get("statement") or latest.get("notes") or ""
        who = latest.get("reviewer") or latest.get("recordedBy")
        result.detail.append(f"{latest.get('id')} rejected by {who}: {quote}".rstrip(": "))
        return result
    if status == "fail":
        result.outcome = FAILED
        result.detail.append(f"{latest.get('id')} recorded a failure{note}")
        return result

    # status == pass: an unchanged asset cannot be re-passed over a rejection.
    for earlier in admissible[:-1]:
        if (
            earlier.get("status") in ("rejected", "fail")
            and earlier.get("sourceFingerprint") == latest.get("sourceFingerprint")
            and ctx.policy.authority(str(earlier.get("kind"))) in ("human", "device")
        ):
            result.outcome = REJECTED
            result.detail.append(
                f"{latest.get('id')} passes the same sources that {earlier.get('id')} "
                "rejected; change the asset before asking again"
            )
            return result

    validator = VALIDATORS.get(str(req.get("kind")))
    problems = validator(req, latest, ctx, manifest) if validator else ["no validator"]
    if problems and all(isinstance(p, Insufficient) for p in problems):
        result.outcome = INSUFFICIENT
        result.detail.append(f"{latest.get('id')} cannot prove this yet: {'; '.join(problems)}")
        return result
    if problems:
        result.outcome = FAILED
        result.detail.append(f"{latest.get('id')} claims pass but: {'; '.join(problems)}")
        return result
    placeholders = [
        sid
        for sid in requirement_sources(manifest, req, ctx.policy)
        if is_placeholder_source(manifest.sources.get(sid, {}))
    ]
    if placeholders:
        result.outcome = INSUFFICIENT
        result.detail.append(
            f"{latest.get('id')} passes, but rests on placeholder sources "
            f"{', '.join(placeholders)}; pin the real files before it can count"
        )
        return result
    result.outcome = SATISFIED
    return result


def provisional_items(req: dict[str, Any], manifest: Manifest) -> list[str]:
    """Names of numbers in this requirement that are not ratified yet."""
    if req.get("provisional") is True:
        return ["all numbers"]
    params = manifest.resolved_params.get(str(req.get("id")), req.get("params") or {})
    items: list[str] = []
    if isinstance(params, dict):
        for check in params.get("checks") or []:
            if isinstance(check, dict) and check.get("provisional"):
                items.append(str(check.get("metric")))
        for key in params.get("provisional") or []:
            items.append(str(key))
    return items


def evaluate_manifest(manifest: Manifest, findings: list[Finding], ctx: Context) -> AssetResult:
    results = [evaluate_requirement(req, manifest, ctx) for req in manifest.requirements]
    required = [r for r in results if r.required]
    if any(r.outcome in (REJECTED, FAILED) for r in required):
        verdict = VERDICT_REJECTED
    elif required and all(r.outcome == SATISFIED for r in required):
        verdict = VERDICT_ACCEPTED
    else:
        verdict = VERDICT_INCOMPLETE

    placeholder_sources = sorted(
        sid for sid, src in manifest.sources.items() if is_placeholder_source(src)
    )
    tracks = track_verdicts(manifest, results, ctx.policy)
    extra: list[Finding] = []
    if verdict == VERDICT_ACCEPTED and placeholder_sources:
        verdict = VERDICT_INCOMPLETE
        extra.append(
            Finding(
                "warning",
                "PLACEHOLDER_BLOCKS_ACCEPTANCE",
                f"every requirement passes, but sources {', '.join(placeholder_sources)} are "
                "placeholders; an asset with placeholder sources is never accepted.",
                manifest.asset_id,
            )
        )

    # Order law: a green later stage over an open earlier stage is the exact
    # pattern that let SpikeStalker reach the headset. Warn loudly.
    # Under dependencyModel 2 an engineering pass is judged against open
    # engineering work only; open visual work is reported once, below, as
    # ENGINEERING_ESTABLISHED_VISUAL_OPEN, so it is never hidden.
    stage_order = {s: i for i, s in enumerate(ctx.policy.stages)}
    req_by_id = {str(req.get("id")): req for req in manifest.requirements}
    split = dependency_model(manifest) == 2

    def track_of(rid: str) -> str:
        return ctx.policy.track(req_by_id.get(rid, {}))

    open_upstream: dict[int, list[str]] = {}
    for r in required:
        if r.outcome != SATISFIED and r.stage in stage_order:
            open_upstream.setdefault(stage_order[r.stage], []).append(r.id)
    for r in results:
        if r.outcome != SATISFIED or r.stage not in stage_order:
            continue
        blockers = [
            rid
            for idx, ids in open_upstream.items()
            if idx < stage_order[r.stage]
            for rid in ids
            if not (split and track_of(r.id) == "engineering" and track_of(rid) == "visual")
        ]
        if blockers:
            extra.append(
                Finding(
                    "warning",
                    "DOWNSTREAM_PASS_OVER_OPEN_UPSTREAM",
                    f"{r.id} ({r.stage}) is green while earlier stages are open: "
                    f"{', '.join(sorted(blockers))}. A green result here does not mean the asset is done.",
                    manifest.asset_id,
                    r.id,
                )
            )

    if split and tracks.get("engineering") == TRACK_ESTABLISHED and tracks.get("visual") != TRACK_ESTABLISHED:
        open_visual = sorted(r.id for r in required if track_of(r.id) == "visual" and r.outcome != SATISFIED)
        extra.append(
            Finding(
                "warning",
                "ENGINEERING_ESTABLISHED_VISUAL_OPEN",
                "engineering evidence is established on its own, but visual acceptance is "
                f"{tracks.get('visual')}: {', '.join(open_visual) or 'none open'}. "
                "The asset is not accepted until both are.",
                manifest.asset_id,
            )
        )

    expected = manifest.data.get("expectVerdict")
    if expected is not None and expected != verdict:
        extra.append(
            Finding(
                "error",
                "EXPECTED_VERDICT_MISMATCH",
                f"example expects verdict {expected} but the checker gives {verdict}.",
                manifest.asset_id,
            )
        )

    return AssetResult(
        asset_id=manifest.asset_id,
        display_name=str(manifest.data.get("displayName", manifest.asset_id)),
        manifest_path=manifest.path.as_posix(),
        version=int(manifest.data.get("version") or 0),
        tier=str(manifest.data.get("tier", "")),
        verdict=verdict,
        expected_verdict=expected,
        requirements=results,
        findings=list(findings) + extra,
        tracks=tracks,
    )


def track_verdicts(
    manifest: Manifest, results: list[RequirementResult], policy: Policy
) -> dict[str, str]:
    """Per-track verdict over required requirements: rejected when any failed or
    was rejected, established when all are satisfied, else incomplete. A track
    with no required requirements is reported as none."""
    req_by_id = {str(req.get("id")): req for req in manifest.requirements}
    verdicts: dict[str, str] = {}
    for track in TRACKS:
        mine = [r for r in results if r.required and policy.track(req_by_id.get(r.id, {})) == track]
        if not mine:
            verdicts[track] = "none"
        elif any(r.outcome in (REJECTED, FAILED) for r in mine):
            verdicts[track] = VERDICT_REJECTED
        elif all(r.outcome == SATISFIED for r in mine):
            verdicts[track] = TRACK_ESTABLISHED
        else:
            verdicts[track] = VERDICT_INCOMPLETE
    return verdicts


def check_manifests(
    paths: Iterable[Path],
    ctx: Context,
    extra_evidence: dict[str, list[dict[str, Any]]] | None = None,
) -> list[AssetResult]:
    """extra_evidence maps assetId to records from local ledgers."""
    results: list[AssetResult] = []
    for path in paths:
        asset_id = ""
        try:
            raw = load_json(path)
            asset_id = str(raw.get("assetId", "")) if isinstance(raw, dict) else ""
        except HeroEvidenceError:
            pass
        manifest, findings = load_manifest(path, ctx, (extra_evidence or {}).get(asset_id, []))
        assert manifest is not None
        results.append(evaluate_manifest(manifest, findings, ctx))
    return results


def evidence_stub(
    manifest: Manifest,
    requirement_id: str,
    ctx: Context,
    *,
    kind: str | None = None,
    recorded_by: str = "",
    recorded_at: str = "",
) -> dict[str, Any]:
    """A ready-to-fill evidence record with the current fingerprints."""
    req = manifest.requirement(requirement_id)
    if req is None:
        raise HeroEvidenceError(f"{manifest.asset_id} has no requirement {requirement_id}.")
    accepts = accepted_kinds(req, ctx.policy)
    chosen = kind or (accepts[0] if accepts else "")
    stub: dict[str, Any] = {
        "id": f"{requirement_id}.{(recorded_at or 'YYYY-MM-DD')[:10]}",
        "requirement": requirement_id,
        "kind": chosen,
        "status": "pending",
        "recordedAt": recorded_at or "YYYY-MM-DD",
        "recordedBy": recorded_by or "<agent or person>",
        "sourceFingerprint": source_fingerprint(manifest, req, ctx.policy),
        "requirementHash": requirement_hash(manifest, req, ctx.policy),
        "artifacts": [],
        "measurements": {},
    }
    for field_name in ctx.policy.evidence_kinds.get(chosen, {}).get("requiredFields", []):
        stub.setdefault(field_name, "")
    return stub
