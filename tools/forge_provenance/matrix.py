"""Validator for the Pilot acceptance matrix (ziptide.acceptance_matrix.v1).

The matrix is the one place a Pilot complaint is tracked from report to human acceptance. The
validator refuses a row that claims more than its evidence shows.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .tiers import BUILD_TIERS, TIERS, tier_rank

SCHEMA = "ziptide.acceptance_matrix.v1"
REQUIRED = ("defect_id", "severity", "source_revision", "scene", "build_hash", "preconditions", "action",
            "expected_result", "actual_result", "evidence_type", "evidence_location", "status",
            "regression_history", "owner")
SEVERITIES = ("critical", "major", "minor")
STATUSES = ("open", "analysed", "fix_in_progress", "fixed_unverified", "passed_local", "passed",
            "accepted", "failed", "regressed", "wont_fix")
PASSING = ("passed_local", "passed", "accepted")
OWNERS = ("GPT", "Claude", "Terry", "GPT+Claude", "unassigned")


@dataclass
class Issue:
    level: str   # error | warn
    row: str
    message: str

    def __str__(self) -> str:
        return f"{self.level.upper():5} {self.row}: {self.message}"


def _rev(row: dict[str, Any]) -> dict[str, Any]:
    r = row.get("source_revision")
    return r if isinstance(r, dict) else {}


def check_matrix(data: dict[str, Any], current: dict[str, str] | None = None) -> list[Issue]:
    out: list[Issue] = []
    if data.get("schema") != SCHEMA:
        return [Issue("error", "-", f"schema must be {SCHEMA}")]
    seen: set[str] = set()
    for row in data.get("rows", []):
        rid = str(row.get("defect_id", "?"))
        if rid in seen:
            out.append(Issue("error", rid, "duplicate defect_id"))
        seen.add(rid)
        for f in REQUIRED:
            if f not in row:
                out.append(Issue("error", rid, f"missing field {f}"))
        if row.get("severity") not in SEVERITIES:
            out.append(Issue("error", rid, f"severity must be one of {SEVERITIES}"))
        status = row.get("status")
        if status not in STATUSES:
            out.append(Issue("error", rid, f"status must be one of {STATUSES}"))
            continue
        if row.get("owner") not in OWNERS:
            out.append(Issue("error", rid, f"owner must be one of {OWNERS}"))
        req = row.get("required_tier", "real_headset")
        ev_type = row.get("evidence_type") or ""
        try:
            tier_rank(req)
            if ev_type:
                tier_rank(ev_type)
        except ValueError as exc:
            out.append(Issue("error", rid, str(exc)))
            continue
        rev = _rev(row)
        if status in PASSING:
            if not ev_type or tier_rank(ev_type) < tier_rank(req):
                out.append(Issue("error", rid, f"status {status} needs {req} evidence; evidence_type is {ev_type or 'empty'}"))
            if not row.get("evidence_location"):
                out.append(Issue("error", rid, f"status {status} without an evidence_location"))
            if not rev.get("content_fingerprint"):
                out.append(Issue("error", rid, f"status {status} without a content fingerprint"))
            if ev_type in BUILD_TIERS and not row.get("build_hash"):
                out.append(Issue("error", rid, f"{ev_type} evidence without a build_hash"))
            if rev.get("worktree_dirty") is not False and status in ("passed", "accepted"):
                out.append(Issue("error", rid, f"status {status} on a dirty or unrecorded worktree; use passed_local until it is committed and re-checked"))
            if status == "accepted" and ev_type != "human_visual":
                out.append(Issue("error", rid, "accepted needs human_visual evidence (Terry's acceptance)"))
            if current:
                fp, build = current.get("content_fingerprint"), current.get("build_sha256")
                if fp and rev.get("content_fingerprint") and rev["content_fingerprint"] != fp:
                    out.append(Issue("warn", rid, "passed on a different source than the current one; re-run before relying on it"))
                if build and row.get("build_hash") and row["build_hash"].lower() != build.lower():
                    out.append(Issue("warn", rid, "passed on a different build than the current one; re-run before relying on it"))
        hist = row.get("regression_history") or []
        if not isinstance(hist, list):
            out.append(Issue("error", rid, "regression_history must be a list"))
            continue
        ever_passed = any(h.get("status") in PASSING for h in hist if isinstance(h, dict))
        if ever_passed and status in ("failed", "open"):
            out.append(Issue("error", rid, "this defect passed before and fails now: status must be regressed"))
        for chk in row.get("automated_checks", []):
            if not isinstance(chk, dict) or chk.get("tier") not in TIERS:
                out.append(Issue("error", rid, f"automated check {chk!r} needs a valid tier"))
            elif tier_rank(chk["tier"]) >= tier_rank(req) and chk["tier"] not in BUILD_TIERS:
                out.append(Issue("warn", rid, f"check {chk.get('id')} is listed at {chk['tier']}; confirm it really proves {req}"))
    return out
