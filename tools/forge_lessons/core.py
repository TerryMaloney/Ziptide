"""Validation and reconciliation around GPT's Game Forge lessons.

This module never stores lessons and never writes lessons.json. It reads GPT's file
(docs/production/game_forge/lessons.json) through the field aliases in
docs/production/game_forge/lesson_contract.json, and answers eight questions:

1. capture:       does every attempt carry 1 to 5 lessons, each with evidence, confidence,
                  applicability and exceptions?
2. search:        which lessons apply to a piece of work, and did an attempt consult them?
3. evidence:      is each lesson's confidence within what its evidence can support?
4. reconcile:     which active lessons contradict each other, and which are obsolete?
5. promotion:     which defects recur often enough to need an automated check, and do the
                  checks lessons name actually exist?
6. effectiveness: did consulting a lesson make its defect less likely? INCOMPLETE until the
                  sample is big enough.
7. provenance:    is a piece of evidence from the current commit, branch, assets and build?
8. gaps:          which campaign verification gaps are still open, and is every closure
                  backed by a measured PASS with current provenance?

Measured evidence stays apart from static analysis, human review and design intent; anything
unmeasured is never reported as proven. Standard library only.
"""

from __future__ import annotations

import fnmatch
import json
import re
import subprocess
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable, Iterable

REPO_ROOT = Path(__file__).resolve().parents[2]
CONTRACT_PATH = REPO_ROOT / "docs/production/game_forge/lesson_contract.json"
CONTRACT_SCHEMA = "ziptide.forge_lesson_contract/1"
GAPS_SCHEMA = "ziptide.campaign_verification_gaps/1"
PROVENANCE_SCHEMA = "ziptide.evidence_provenance/1"
BATCH_SCHEMA = "ziptide.forge_lesson_batch/1"

ERROR, WARN = "ERROR", "WARN"
CURRENT, STALE, OTHER_BRANCH, UNVERIFIABLE = "CURRENT", "STALE", "OTHER_BRANCH", "UNVERIFIABLE"
PREVENTS, NO_EFFECT, INCOMPLETE = "PREVENTS", "NO_EFFECT", "INCOMPLETE"
SHA1 = re.compile(r"^[0-9a-f]{7,40}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
RANK = {"low": 0, "medium": 1, "high": 2}


class LessonError(Exception):
    """An input could not be read at all."""


@dataclass
class Finding:
    level: str
    code: str
    message: str
    subject: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {"level": self.level, "code": self.code, "subject": self.subject, "message": self.message}

    def __str__(self) -> str:
        where = f" [{self.subject}]" if self.subject else ""
        return f"{self.level} {self.code}{where}: {self.message}"


# ---------------------------------------------------------------------------
# Loading and normalising


def load_json(path: Path) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise LessonError(f"cannot read {path}: {exc}") from exc


def load_contract(path: Path = CONTRACT_PATH) -> dict[str, Any]:
    data = load_json(path)
    if not isinstance(data, dict) or data.get("schema") != CONTRACT_SCHEMA:
        raise LessonError(f"{path}: schema must be {CONTRACT_SCHEMA}")
    return data


def _pick(raw: dict[str, Any], names: Iterable[str]) -> tuple[Any, str | None]:
    for name in names:
        if name in raw:
            return raw[name], name
    return None, None


def _container(data: Any, names: Iterable[str]) -> list[Any]:
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        value, _ = _pick(data, names)
        if isinstance(value, list):
            return value
        if isinstance(value, dict):
            return [dict(v, id=v.get("id", k)) if isinstance(v, dict) else v for k, v in value.items()]
    return []


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def parse_day(value: Any) -> date | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            return None


@dataclass
class Lesson:
    raw: dict[str, Any]
    id: str
    attempt_id: str
    recorded_at: date | None
    recorded_by: str
    statement: str
    status: str
    confidence: str | None
    confidence_raw: Any
    evidence: list[dict[str, Any]]
    applicability: dict[str, list[str]]
    exceptions: list[Any]
    recommendation: dict[str, Any] | None
    defect_signature: str
    automated_check: dict[str, Any] | None
    supersedes: list[str]
    superseded_by: str
    review_by: date | None
    missing: list[str] = field(default_factory=list)
    unknown_fields: list[str] = field(default_factory=list)

    @property
    def searchable(self) -> bool:
        return self.status in ("active", "proposed")


@dataclass
class Attempt:
    raw: dict[str, Any]
    id: str
    started_at: date | None
    scope: dict[str, list[str]]
    consulted: list[str] | None
    defects: list[str]
    rework: float | None


def _confidence(value: Any, contract: dict[str, Any]) -> str | None:
    if isinstance(value, str) and value.lower() in RANK:
        return value.lower()
    if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 1:
        for level, (lo, hi) in contract["numericConfidence"].items():
            if lo <= value < hi or (level == "high" and value == hi):
                return level
    return None


def _applicability(value: Any) -> dict[str, list[str]]:
    keys = ("categories", "worlds", "assetClasses", "paths", "tags", "areas")
    out = {k: [] for k in keys}
    if isinstance(value, dict):
        for k in keys:
            out[k] = [str(v) for v in _as_list(value.get(k))]
    return out


def normalise_lesson(raw: dict[str, Any], contract: dict[str, Any]) -> Lesson:
    aliases = contract["fieldAliases"]
    got: dict[str, Any] = {}
    used: set[str] = set()
    for key, names in aliases.items():
        value, name = _pick(raw, names)
        got[key] = value
        if name:
            used.add(name)
    missing = [k for k in ("id", "attemptId", "recordedAt", "statement", "status", "confidence", "evidence",
                           "applicability", "exceptions") if got.get(k) in (None, "")]
    rec = got.get("recommendation")
    check = got.get("automatedCheck")
    return Lesson(
        raw=raw,
        id=str(got.get("id") or ""),
        attempt_id=str(got.get("attemptId") or ""),
        recorded_at=parse_day(got.get("recordedAt")),
        recorded_by=str(got.get("recordedBy") or ""),
        statement=str(got.get("statement") or ""),
        status=str(got.get("status") or "").lower(),
        confidence=_confidence(got.get("confidence"), contract),
        confidence_raw=got.get("confidence"),
        evidence=[e if isinstance(e, dict) else {"ref": e} for e in _as_list(got.get("evidence"))],
        applicability=_applicability(got.get("applicability")),
        exceptions=_as_list(got.get("exceptions")),
        recommendation=rec if isinstance(rec, dict) else None,
        defect_signature=str(got.get("defectSignature") or ""),
        automated_check=check if isinstance(check, dict) else ({"type": "gate", "ref": check} if isinstance(check, str) and check else None),
        supersedes=[str(s) for s in _as_list(got.get("supersedes"))],
        superseded_by=str(got.get("supersededBy") or ""),
        review_by=parse_day(got.get("reviewBy")),
        missing=missing,
        unknown_fields=sorted(set(raw) - used),
    )


def normalise_attempt(raw: dict[str, Any], contract: dict[str, Any]) -> Attempt:
    aliases = contract["attemptFieldAliases"]
    got = {k: _pick(raw, names)[0] for k, names in aliases.items()}
    consulted = got.get("consulted")
    rework = got.get("rework")
    return Attempt(
        raw=raw,
        id=str(got.get("id") or ""),
        started_at=parse_day(got.get("startedAt")),
        scope=_applicability(got.get("scope")),
        consulted=[str(c) for c in _as_list(consulted)] if consulted is not None else None,
        defects=[str(d) for d in _as_list(got.get("defects"))],
        rework=float(rework) if isinstance(rework, (int, float)) and not isinstance(rework, bool) else None,
    )


def load_lessons(path: Path, contract: dict[str, Any]) -> tuple[list[Lesson], list[Attempt]]:
    data = load_json(path)
    # Legacy flat lists contain lessons only. Never invent an attempt from each lesson.
    if isinstance(data, list):
        data = {"lessons": data, "attempts": []}
    if isinstance(data, dict) and data.get("schema") == BATCH_SCHEMA:
        data = {"lessons": data.get("lessons", []), "attempts": data.get("attempts", [])}
    lessons = [normalise_lesson(r, contract) for r in _container(data, contract["containers"]["lessons"])
               if isinstance(r, dict)]
    attempts = [normalise_attempt(r, contract) for r in _container(data, contract["containers"]["attempts"])
                if isinstance(r, dict)]
    return lessons, attempts


# ---------------------------------------------------------------------------
# 1 + 3: capture and evidence


def _strongest(lesson: Lesson, contract: dict[str, Any]) -> str | None:
    kinds = contract["evidenceKinds"]
    best = None
    for ev in lesson.evidence:
        spec = kinds.get(str(ev.get("kind")))
        if spec and (best is None or RANK[spec["confidenceCeiling"]] > RANK[best]):
            best = spec["confidenceCeiling"]
    return best


def is_measured(lesson: Lesson, contract: dict[str, Any]) -> bool:
    kinds = contract["evidenceKinds"]
    return any(kinds.get(str(ev.get("kind")), {}).get("measured") for ev in lesson.evidence)


def check_lessons(lessons: list[Lesson], attempts: list[Attempt], contract: dict[str, Any]) -> list[Finding]:
    out: list[Finding] = []
    kinds = contract["evidenceKinds"]
    seen: dict[str, int] = {}
    for les in lessons:
        sid = les.id or "?"
        seen[les.id] = seen.get(les.id, 0) + 1
        for name in les.missing:
            out.append(Finding(ERROR, "FIELD_MISSING", f"lesson has no {name}", sid))
        if les.status and les.status not in contract["statuses"]:
            out.append(Finding(ERROR, "STATUS_UNKNOWN", f"status {les.status!r} is not one of {sorted(contract['statuses'])}", sid))
        if les.confidence_raw is not None and les.confidence is None:
            out.append(Finding(ERROR, "CONFIDENCE_UNREADABLE", f"confidence {les.confidence_raw!r} is not low/medium/high or 0..1", sid))
        for i, ev in enumerate(les.evidence):
            kind = str(ev.get("kind") or "")
            if kind not in kinds:
                out.append(Finding(ERROR, "EVIDENCE_KIND", f"evidence {i} kind {kind or '(none)'} is not one of {sorted(kinds)}", sid))
            if not ev.get("ref"):
                out.append(Finding(ERROR, "EVIDENCE_REF", f"evidence {i} names nothing a reader can open (ref)", sid))
            if kinds.get(kind, {}).get("measured") and not isinstance(ev.get("provenance"), dict):
                out.append(Finding(ERROR, "EVIDENCE_UNPINNED",
                                   f"evidence {i} is {kind} but has no provenance (commit at least); it cannot be told apart from another branch or build", sid))
            for key in ("pass", "passed", "verdict", "ok"):
                if key in ev and kind not in ("measured_headset", "measured_playmode", "measured_editmode", "measured_tool"):
                    out.append(Finding(ERROR, "UNMEASURED_VERDICT", f"evidence {i} is {kind or 'unknown'} but carries {key!r}; only measured evidence can pass", sid))
        ceiling = _strongest(les, contract)
        if les.confidence and ceiling and RANK[les.confidence] > RANK[ceiling]:
            out.append(Finding(ERROR, "CONFIDENCE_ABOVE_EVIDENCE",
                               f"confidence {les.confidence} but its strongest evidence supports at most {ceiling}", sid))
        if les.confidence and not ceiling and les.evidence:
            out.append(Finding(ERROR, "CONFIDENCE_WITHOUT_EVIDENCE", "no evidence of a known kind supports any confidence", sid))
        if les.status == "superseded" and not les.superseded_by:
            out.append(Finding(ERROR, "SUPERSEDED_WITHOUT_SUCCESSOR", "superseded lessons must name supersededBy", sid))
        if les.status == "retired" and not (les.raw.get("retiredReason") or les.raw.get("reason")):
            out.append(Finding(WARN, "RETIRED_WITHOUT_REASON", "retired lessons should say why (retiredReason)", sid))
        rec = les.recommendation
        if rec is not None:
            if rec.get("polarity") not in contract["polarities"]:
                out.append(Finding(ERROR, "RECOMMENDATION_POLARITY", f"recommendation.polarity must be one of {contract['polarities']}", sid))
            if not rec.get("action"):
                out.append(Finding(ERROR, "RECOMMENDATION_ACTION", "recommendation needs an action key so contradictions can be found", sid))
            if "value" in rec and rec.get("op") not in contract["ops"]:
                out.append(Finding(ERROR, "RECOMMENDATION_OP", f"a numeric recommendation needs op in {contract['ops']}", sid))
    for lid, n in seen.items():
        if n > 1:
            out.append(Finding(ERROR, "DUPLICATE_ID", f"{n} lessons share this id", lid or "?"))
    ids = {les.id for les in lessons}
    for les in lessons:
        if les.superseded_by and les.superseded_by not in ids:
            out.append(Finding(ERROR, "SUCCESSOR_MISSING", f"supersededBy {les.superseded_by} is not a lesson", les.id))
        for old in les.supersedes:
            if old not in ids:
                out.append(Finding(ERROR, "SUPERSEDES_MISSING", f"supersedes {old}, which is not a lesson", les.id))
    per_attempt: dict[str, int] = {}
    for les in lessons:
        if les.attempt_id:
            per_attempt[les.attempt_id] = per_attempt.get(les.attempt_id, 0) + 1
    lo, hi = contract["lessonsPerAttempt"]["min"], contract["lessonsPerAttempt"]["max"]
    for aid, n in per_attempt.items():
        if n > hi:
            out.append(Finding(ERROR, "TOO_MANY_LESSONS", f"{n} lessons in one attempt; capture {lo} to {hi} of the most useful", aid))
    for att in attempts:
        if att.id and per_attempt.get(att.id, 0) < lo:
            out.append(Finding(ERROR, "NO_LESSON_CAPTURED", f"attempt captured {per_attempt.get(att.id, 0)} lessons; at least {lo}", att.id))
        if att.consulted is None:
            out.append(Finding(WARN, "SEARCH_NOT_RECORDED", "attempt does not record which lessons it consulted; effectiveness cannot be measured", att.id))
        else:
            for c in att.consulted:
                if c not in ids:
                    out.append(Finding(ERROR, "CONSULTED_UNKNOWN", f"consulted {c}, which is not a lesson", att.id))
    return out


# ---------------------------------------------------------------------------
# 2: applicability (the matching rule; project_context.py stays the search entry point)


def _matches(values: list[str], wanted: list[str], glob: bool = False) -> bool:
    if not values or not wanted:
        return True
    if glob:
        return any(fnmatch.fnmatch(w, v) or fnmatch.fnmatch(v, w) for v in values for w in wanted)
    lowered = {v.lower() for v in values}
    return any(w.lower() in lowered for w in wanted)


def applies(lesson: Lesson, scope: dict[str, list[str]]) -> bool:
    """True when every dimension the work names overlaps the lesson's (empty = everywhere)."""
    a = lesson.applicability
    return (_matches(a["categories"], scope.get("categories", []))
            and _matches(a["worlds"], scope.get("worlds", []))
            and _matches(a["assetClasses"], scope.get("assetClasses", []))
            and _matches(a["areas"], scope.get("areas", []))
            and _matches(a["paths"], scope.get("paths", []), glob=True))


def exception_hits(lesson: Lesson, scope: dict[str, list[str]]) -> list[str]:
    """Exceptions whose `when` scope matches the work: the lesson is shown but marked as not applying."""
    hits = []
    for exc in lesson.exceptions:
        if isinstance(exc, dict) and isinstance(exc.get("when"), dict):
            when = _applicability(exc["when"])
            named = [k for k in when if when[k]]
            if named and all(scope.get(k) and _matches(scope[k], when[k], glob=(k == "paths")) for k in named):
                hits.append(str(exc.get("why") or exc.get("note") or json.dumps(exc["when"], sort_keys=True)))
    return hits


def applicable(lessons: list[Lesson], scope: dict[str, list[str]], before: date | None = None) -> list[Lesson]:
    rows = [les for les in lessons if les.searchable and applies(les, scope)
            and (before is None or les.recorded_at is None or les.recorded_at <= before)]
    return sorted(rows, key=lambda les: (-RANK.get(les.confidence or "low", 0), les.status != "active", les.id))


def search_gaps(lessons: list[Lesson], attempts: list[Attempt]) -> list[Finding]:
    """Attempts that skipped a lesson that applied to their scope when they started."""
    out = []
    for att in attempts:
        if att.consulted is None or not any(att.scope.values()):
            continue
        for les in applicable(lessons, att.scope, before=att.started_at):
            if les.id not in att.consulted and les.attempt_id != att.id and not exception_hits(les, att.scope):
                out.append(Finding(WARN, "SEARCH_SKIPPED", f"lesson {les.id} applied to this attempt's scope but was not consulted", att.id))
    return out


# ---------------------------------------------------------------------------
# 4: contradictions and obsolete lessons


def _overlap(a: Lesson, b: Lesson) -> bool:
    for k in ("categories", "worlds", "assetClasses", "areas"):
        if a.applicability[k] and b.applicability[k] and not {x.lower() for x in a.applicability[k]} & {x.lower() for x in b.applicability[k]}:
            return False
    pa, pb = a.applicability["paths"], b.applicability["paths"]
    return _matches(pa, pb, glob=True)


def _excepts(a: Lesson, b: Lesson) -> bool:
    for exc in a.exceptions:
        if isinstance(exc, str) and exc == b.id:
            return True
        if isinstance(exc, dict) and (exc.get("lesson") == b.id or b.id in _as_list(exc.get("lessons"))):
            return True
    return False


def _range(op: str, value: float) -> tuple[float, float, bool, bool]:
    inf = float("inf")
    return {"==": (value, value, True, True), "<=": (-inf, value, False, True), "<": (-inf, value, False, False),
            ">=": (value, inf, True, False), ">": (value, inf, False, False)}[op]


def _disjoint(op1: str, v1: float, op2: str, v2: float) -> bool:
    lo1, hi1, ilo1, ihi1 = _range(op1, v1)
    lo2, hi2, ilo2, ihi2 = _range(op2, v2)
    lo, ilo = (lo1, ilo1) if lo1 > lo2 else (lo2, ilo2) if lo2 > lo1 else (lo1, ilo1 and ilo2)
    hi, ihi = (hi1, ihi1) if hi1 < hi2 else (hi2, ihi2) if hi2 < hi1 else (hi1, ihi1 and ihi2)
    return lo > hi or (lo == hi and not (ilo and ihi))


def contradictions(lessons: list[Lesson]) -> list[Finding]:
    live = [les for les in lessons if les.status == "active" and les.recommendation and les.recommendation.get("action")]
    out = []
    for i, a in enumerate(live):
        for b in live[i + 1:]:
            ra, rb = a.recommendation or {}, b.recommendation or {}
            if str(ra.get("action")).lower() != str(rb.get("action")).lower() or not _overlap(a, b):
                continue
            if _excepts(a, b) or _excepts(b, a):
                continue
            pair = f"{a.id} vs {b.id}"
            if ra.get("polarity") != rb.get("polarity"):
                out.append(Finding(ERROR, "CONTRADICTION", f"{a.id} says {ra.get('polarity')} and {b.id} says {rb.get('polarity')} "
                                   f"for {ra.get('action')} in an overlapping scope; supersede one or add an exception", pair))
                continue
            va, vb = ra.get("value"), rb.get("value")
            if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (va, vb)) \
                    and ra.get("op") in ("==", "<=", ">=", "<", ">") and rb.get("op") in ("==", "<=", ">=", "<", ">") \
                    and ra.get("unit") == rb.get("unit") and _disjoint(ra["op"], float(va), rb["op"], float(vb)):
                out.append(Finding(ERROR, "CONTRADICTION", f"{ra.get('action')}: {a.id} wants {ra['op']} {va} and {b.id} wants "
                                   f"{rb['op']} {vb}{(' ' + str(ra.get('unit'))) if ra.get('unit') else ''}; no value meets both", pair))
    return out


def obsolete(lessons: list[Lesson], today: date, repo_root: Path | None = None,
             categories: set[str] | None = None, evidence_state: Callable[[dict[str, Any]], str] | None = None,
             contract: dict[str, Any] | None = None) -> list[Finding]:
    by_id = {les.id: les for les in lessons}
    out = []
    for les in lessons:
        if les.status != "active":
            continue
        if les.superseded_by:
            out.append(Finding(ERROR, "OBSOLETE_SUPERSEDED", f"still active although superseded by {les.superseded_by}", les.id))
        for old in les.supersedes:
            if by_id.get(old) and by_id[old].status == "active":
                out.append(Finding(ERROR, "OBSOLETE_PREDECESSOR_ACTIVE", f"supersedes {old}, which is still active", les.id))
        if les.review_by and les.review_by < today:
            out.append(Finding(WARN, "REVIEW_OVERDUE", f"review date {les.review_by.isoformat()} has passed", les.id))
        if repo_root is not None and les.applicability["paths"]:
            if not any(any(repo_root.glob(p)) for p in les.applicability["paths"]):
                out.append(Finding(WARN, "OBSOLETE_PATHS", f"none of its paths exist any more: {', '.join(les.applicability['paths'])}", les.id))
        if categories is not None:
            unknown = [c for c in les.applicability["categories"] if c not in categories]
            if unknown:
                out.append(Finding(WARN, "OBSOLETE_CATEGORY", f"Game Forge has no category {', '.join(unknown)}", les.id))
        if evidence_state is not None and les.evidence and contract is not None:
            measured = [ev for ev in les.evidence if contract["evidenceKinds"].get(str(ev.get("kind")), {}).get("measured")]
            states = [evidence_state(ev) for ev in measured]
            if measured and all(s != CURRENT for s in states):
                out.append(Finding(WARN, "EVIDENCE_NOT_CURRENT",
                                   f"none of its measured evidence is current ({', '.join(sorted(set(states)))}); re-measure before relying on it", les.id))
    return out


# ---------------------------------------------------------------------------
# 5: promotion of recurring defects


def resolve_check(check: dict[str, Any], repo_root: Path) -> str | None:
    """None when the named automated check exists; otherwise why not."""
    ctype, ref = str(check.get("type") or ""), str(check.get("ref") or "")
    if not ref:
        return "names no ref"
    if ctype == "gate":
        return None if (repo_root / ref).is_file() and ref.startswith("tools/") else f"no gate file {ref}"
    if ctype == "python_test":
        path, _, name = ref.partition("::")
        target = repo_root / path
        if not target.is_file():
            return f"no test file {path}"
        leaf = name.split(".")[-1]
        return None if leaf and re.search(rf"\bdef {re.escape(leaf)}\s*\(", target.read_text(encoding="utf-8")) else f"no test {name} in {path}"
    if ctype == "nunit":
        parts = ref.split(".")
        if len(parts) < 3:
            return "nunit ref must be Namespace.Class.Method"
        cls, method = parts[-2], parts[-1]
        root = repo_root / "Ziptide/Assets/Ziptide/Tests"
        for path in root.rglob("*.cs") if root.is_dir() else []:
            text = path.read_text(encoding="utf-8", errors="replace")
            if re.search(rf"\bclass {re.escape(cls)}\b", text) and re.search(rf"\bvoid {re.escape(method)}\s*\(", text):
                return None
        return f"no Unity test {ref}"
    if ctype == "gameplay_scenario":
        lib = repo_root / "docs/production/gameplay_verification/gameplay_verification_contracts.json"
        if not lib.is_file():
            return "gameplay verification contracts are not on this branch"
        ids = {s.get("id") for s in load_json(lib).get("scenarios", [])}
        return None if ref in ids else f"no gameplay scenario {ref}"
    return f"unknown check type {ctype!r}"


def promotion(lessons: list[Lesson], attempts: list[Attempt], contract: dict[str, Any], repo_root: Path) -> tuple[list[Finding], list[dict[str, Any]]]:
    out: list[Finding] = []
    counting = {k for k, v in contract["evidenceKinds"].items() if v["measured"] or k == "human_review"}
    seen: dict[str, set[str]] = {}
    for les in lessons:
        if les.defect_signature and any(str(ev.get("kind")) in counting for ev in les.evidence):
            seen.setdefault(les.defect_signature, set()).add(les.attempt_id or les.id)
    for att in attempts:
        for sig in att.defects:
            seen.setdefault(sig, set()).add(att.id)
    covered: set[str] = set()
    for les in lessons:
        if les.automated_check is None:
            continue
        why = resolve_check(les.automated_check, repo_root)
        if why:
            out.append(Finding(ERROR, "CHECK_MISSING", f"automatedCheck {les.automated_check.get('type')}:{les.automated_check.get('ref')} {why}", les.id))
        elif les.defect_signature:
            covered.add(les.defect_signature)
    need = contract["promotion"]["minDistinctAttempts"]
    candidates = []
    for sig, where in sorted(seen.items()):
        if len(where) >= need and sig not in covered:
            candidates.append({"defectSignature": sig, "attempts": sorted(where),
                               "lessons": sorted(les.id for les in lessons if les.defect_signature == sig)})
            out.append(Finding(WARN, "PROMOTE", f"seen in {len(where)} attempts ({', '.join(sorted(where))}) with no automated check that exists", sig))
    return out, candidates


# ---------------------------------------------------------------------------
# 6: effectiveness


def effectiveness(lessons: list[Lesson], attempts: list[Attempt], contract: dict[str, Any]) -> list[dict[str, Any]]:
    need = contract["effectiveness"]["minAttemptsPerSide"]
    rows = []
    for les in lessons:
        if not les.defect_signature:
            continue
        later = [a for a in attempts if a.consulted is not None and a.id != les.attempt_id
                 and (les.recorded_at is None or a.started_at is None or a.started_at >= les.recorded_at)
                 and applies(les, a.scope)]
        used = [a for a in later if les.id in (a.consulted or [])]
        skipped = [a for a in later if les.id not in (a.consulted or [])]
        hit_used = sum(1 for a in used if les.defect_signature in a.defects)
        hit_skipped = sum(1 for a in skipped if les.defect_signature in a.defects)
        row: dict[str, Any] = {"lesson": les.id, "defectSignature": les.defect_signature,
                               "consulted": len(used), "recurredWhenConsulted": hit_used,
                               "notConsulted": len(skipped), "recurredWhenNotConsulted": hit_skipped}
        if len(used) < need or len(skipped) < need:
            row["verdict"] = INCOMPLETE
            row["why"] = f"needs {need} later attempts each side; has {len(used)} consulted and {len(skipped)} not"
        else:
            r_used, r_skip = hit_used / len(used), hit_skipped / len(skipped)
            row["rateWhenConsulted"], row["rateWhenNotConsulted"] = round(r_used, 3), round(r_skip, 3)
            row["verdict"] = PREVENTS if r_used < r_skip else NO_EFFECT
            if row["verdict"] == NO_EFFECT:
                row["why"] = "the defect came back as often when the lesson was consulted; rewrite it or promote it to a check"
        rows.append(row)
    return rows


# ---------------------------------------------------------------------------
# 7: provenance


class GitOracle:
    """Answers commit questions from a local repository. Tests pass a fake with the same methods."""

    def __init__(self, repo: Path):
        self.repo = Path(repo)

    def _git(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, text=True, check=False)

    def head(self) -> str:
        return self._git("rev-parse", "HEAD").stdout.strip()

    def branch(self) -> str:
        return self._git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()

    def dirty(self) -> bool:
        return bool(self._git("status", "--porcelain", "--untracked-files=no").stdout.strip())

    def known(self, commit: str) -> bool:
        return self._git("cat-file", "-e", f"{commit}^{{commit}}").returncode == 0

    def is_ancestor(self, commit: str, head: str) -> bool:
        return self._git("merge-base", "--is-ancestor", commit, head).returncode == 0

    def changed(self, commit: str, head: str, paths: list[str]) -> list[str]:
        res = self._git("diff", "--name-only", commit, head, "--", *paths)
        return [p for p in res.stdout.splitlines() if p.strip()]


def provenance_state(prov: Any, current: dict[str, Any], oracle: Any, build_sensitive: bool = False) -> tuple[str, str]:
    """(state, why) for one piece of evidence against the current context."""
    if not isinstance(prov, dict) or not isinstance(prov.get("commit"), str) or not SHA1.match(prov["commit"]):
        return UNVERIFIABLE, "no commit recorded"
    commit, head = prov["commit"], str(current.get("commit") or "")
    if prov.get("dirty"):
        return UNVERIFIABLE, f"measured on a dirty checkout of {commit[:12]}; the code it ran is not in any commit"
    cur_assets = current.get("assets") or {}
    for path, sha in (prov.get("assets") or {}).items():
        if path in cur_assets and cur_assets[path] != sha:
            return STALE, f"asset {path} changed since ({str(sha)[:12]} -> {str(cur_assets[path])[:12]})"
    if build_sensitive and current.get("build") and prov.get("build") != current.get("build"):
        return STALE, f"taken on build {prov.get('build') or 'unknown'}, current build is {current['build']}"
    if not head:
        return UNVERIFIABLE, "no current commit to compare with"
    if commit == head or (len(commit) < 40 and head.startswith(commit)):
        return CURRENT, "same commit"
    if not oracle.known(commit):
        return UNVERIFIABLE, f"commit {commit[:12]} is not in this repository (unpushed or from another checkout)"
    if not oracle.is_ancestor(commit, head):
        return OTHER_BRANCH, f"commit {commit[:12]} is not in the current history ({prov.get('branch') or 'another branch'})"
    paths = [str(p) for p in _as_list(prov.get("paths"))]
    if not paths:
        return STALE, f"older commit {commit[:12]} and it names no paths, so changes since cannot be ruled out"
    moved = oracle.changed(commit, head, paths)
    if moved:
        return STALE, f"{len(moved)} covered file(s) changed since {commit[:12]}: {', '.join(moved[:3])}"
    return CURRENT, f"older commit {commit[:12]}, none of its covered paths changed"


def stamp(result_file: Path, oracle: Any, build: str | None = None, unity: str | None = None,
          paths: list[str] | None = None) -> dict[str, Any]:
    import hashlib
    digest = hashlib.sha256(Path(result_file).read_bytes()).hexdigest()
    return {"schema": PROVENANCE_SCHEMA, "resultFile": Path(result_file).name, "resultSha256": digest,
            "commit": oracle.head(), "branch": oracle.branch(), "dirty": oracle.dirty(),
            "build": build or "", "unity": unity or "", "paths": paths or [],
            "stampedAt": datetime.now().astimezone().isoformat(timespec="seconds")}


def verify_stamp(result_file: Path, sidecar: dict[str, Any], current: dict[str, Any], oracle: Any,
                 build_sensitive: bool = True) -> tuple[str, str]:
    import hashlib
    if sidecar.get("schema") != PROVENANCE_SCHEMA:
        return UNVERIFIABLE, f"sidecar schema must be {PROVENANCE_SCHEMA}"
    if hashlib.sha256(Path(result_file).read_bytes()).hexdigest() != sidecar.get("resultSha256"):
        return STALE, "the result file changed after it was stamped"
    return provenance_state(sidecar, current, oracle, build_sensitive=build_sensitive)


# ---------------------------------------------------------------------------
# 8: campaign verification gaps


def check_gaps(data: dict[str, Any], verdict_files: list[dict[str, Any]], repo_root: Path) -> tuple[list[Finding], list[dict[str, Any]]]:
    out: list[Finding] = []
    if data.get("schema") != GAPS_SCHEMA:
        return [Finding(ERROR, "GAPS_SCHEMA", f"schema must be {GAPS_SCHEMA}")], []
    worlds = set((data.get("worlds") or {}).keys())
    lib = repo_root / "docs/production/gameplay_verification/gameplay_verification_contracts.json"
    scenarios = {s.get("id"): s for s in load_json(lib).get("scenarios", [])} if lib.is_file() else None
    passes: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for vf in verdict_files:
        state = vf.get("_provenance", (UNVERIFIABLE, "no provenance sidecar"))
        for v in vf.get("verdicts", []):
            if v.get("status") == "PASS":
                passes.setdefault((v.get("scenario"), v.get("world")), []).append({"verdict": v, "provenance": state})
    rows = []
    seen = set()
    for gap in data.get("gaps", []):
        gid = gap.get("id", "?")
        if gid in seen:
            out.append(Finding(ERROR, "GAP_DUPLICATE", "duplicate gap id", gid))
        seen.add(gid)
        kinds = gap.get("requiredKinds") or []
        if not kinds or any(not str(k).startswith("measured_") for k in kinds):
            out.append(Finding(ERROR, "GAP_KINDS", "requiredKinds must list measured kinds only", gid))
        if scenarios is not None and gap.get("scenario") not in scenarios:
            out.append(Finding(WARN, "GAP_SCENARIO", f"scenario {gap.get('scenario')} is not in the gameplay contracts on this branch", gid))
        for ctx in gap.get("context", []):
            if ctx.get("kind") not in ("static_analysis", "design_intent", "reported"):
                out.append(Finding(ERROR, "GAP_CONTEXT_KIND", f"context kind {ctx.get('kind')} must be static_analysis, design_intent or reported; measured evidence goes in closedBy", gid))
        for world in gap.get("worlds", []):
            if world not in worlds:
                out.append(Finding(ERROR, "GAP_WORLD", f"unknown world {world}", gid))
            status = (gap.get("status") or {}).get(world, "open")
            closed = (gap.get("closedBy") or {}).get(world)
            found = passes.get((gap.get("scenario"), world), [])
            good = [p for p in found if p["provenance"][0] == CURRENT
                    and any(m.get("kind") in kinds for m in p["verdict"].get("measured", []))]
            if status == "closed":
                if not isinstance(closed, dict) or not closed.get("verdictFile") or not closed.get("commit"):
                    out.append(Finding(ERROR, "GAP_CLOSED_UNBACKED", f"{world} closed without closedBy verdictFile and commit", gid))
                elif verdict_files and not good:
                    out.append(Finding(ERROR, "GAP_CLOSED_NOT_CURRENT", f"{world} is closed but no current measured PASS was supplied for {gap.get('scenario')}", gid))
            elif good:
                out.append(Finding(WARN, "GAP_CAN_CLOSE", f"{world}: a current measured PASS for {gap.get('scenario')} exists; record it in closedBy", gid))
            elif found:
                why = "; ".join(sorted({p["provenance"][1] for p in found if p["provenance"][0] != CURRENT})) or "kind not accepted"
                out.append(Finding(WARN, "GAP_PASS_NOT_USABLE", f"{world}: PASS exists but cannot close the gap ({why})", gid))
            rows.append({"gap": gid, "title": gap.get("title"), "world": world, "scenario": gap.get("scenario"),
                         "status": status, "currentPass": bool(good)})
    return out, rows


# ---------------------------------------------------------------------------
# History preservation


def history(before: list[Lesson], after: list[Lesson]) -> list[Finding]:
    out = []
    now = {les.id: les for les in after}
    frozen = ("statement", "attempt_id", "recorded_at")
    for old in before:
        new = now.get(old.id)
        if new is None:
            out.append(Finding(ERROR, "HISTORY_DELETED", "lesson was removed; retire or supersede it instead", old.id))
            continue
        for name in frozen:
            if getattr(old, name) != getattr(new, name):
                out.append(Finding(ERROR, "HISTORY_REWRITTEN", f"{name} changed; write a new lesson that supersedes this one", old.id))
        old_ev = {json.dumps(e, sort_keys=True) for e in old.evidence}
        new_ev = {json.dumps(e, sort_keys=True) for e in new.evidence}
        if old_ev - new_ev:
            out.append(Finding(ERROR, "HISTORY_EVIDENCE_REMOVED", f"{len(old_ev - new_ev)} evidence item(s) removed; evidence is only added", old.id))
        if old.status in ("superseded", "retired") and new.status == "active":
            out.append(Finding(WARN, "HISTORY_REVIVED", f"was {old.status}, now active again; say why in the lesson", old.id))
    return out


def merge_preview(base: list[Lesson], batch: list[Lesson]) -> list[Finding]:
    """What adding a batch would do, without writing anything."""
    out = []
    ids = {les.id for les in base}
    for les in batch:
        if les.id in ids:
            out.append(Finding(ERROR, "BATCH_ID_TAKEN", "a lesson with this id already exists; pick a new id", les.id))
    return out
