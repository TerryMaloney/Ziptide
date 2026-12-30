"""Run every check on one before/after pair and build the report (`ziptide.visual_qa_report/1`)."""

from __future__ import annotations

import json
from pathlib import Path

from . import TOOL_VERSION
from .capture import load_capture
from .checks import (DEFAULT_THRESHOLDS, check_camera, check_registration, check_change, check_contrast, check_identities,
                     check_match, check_visibility)

REPORT_SCHEMA = "ziptide.visual_qa_report/1"
ACCEPTANCE_SCHEMA = "ziptide.visual_acceptance/1"

LIMITS = [
    "Report only: it never blocks a merge, writes no baseline and changes no shared gate.",
    "No aesthetic score. It answers narrow questions (is the target there, visible to both eyes, changed, "
    "separable from its surround) and says when it cannot answer.",
    "All thresholds are provisional starting values. None is calibrated against Terry's calls yet.",
    "Visibility needs an id buffer exported from Unity; without one, occlusion is not measured.",
    "Contrast uses the WCAG flat-screen formula on captured pixels. The Quest panel and lenses differ.",
    "Comfort, presence, readability at real distance and anything about motion need the headset.",
]


def load_thresholds(path: Path | None) -> dict:
    th = dict(DEFAULT_THRESHOLDS)
    if path:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data.get("schema") != ACCEPTANCE_SCHEMA:
            raise ValueError(f"{path}: schema must be {ACCEPTANCE_SCHEMA!r}")
        unknown = set(data.get("thresholds", {})) - set(th)
        if unknown:
            raise ValueError(f"{path}: unknown thresholds {sorted(unknown)}")
        th.update(data.get("thresholds", {}))
    return th


def run_pair(before_path: Path, after_path: Path, thresholds: dict | None = None) -> dict:
    th = dict(DEFAULT_THRESHOLDS if thresholds is None else thresholds)
    before = load_capture(before_path)
    after = load_capture(after_path)
    findings = []
    match = check_match(before, after, th)
    if not any(f["code"] == "views_not_matched" for f in match):
        match += check_registration(before, after, th)
    findings += match
    matched = not any(f["code"] in ("views_not_matched", "images_misregistered") for f in match)
    findings += check_identities(after)
    findings += check_camera(after, th)
    findings += check_visibility(after, th)
    findings += check_contrast(after, th)
    change, naive = check_change(before, after, th, matched)
    findings += change

    fails = [f for f in findings if f["severity"] == "fail"]
    if not matched:
        verdict = "inconclusive"
    elif fails:
        verdict = "fail"
    else:
        verdict = "pass"
    subjects = sorted({t.subject or t.id for t in after.targets} | {t.subject or t.id for t in before.targets})
    return {
        "schema": REPORT_SCHEMA,
        "tool": {"name": "tools/visual_qa_check.py", "version": TOOL_VERSION},
        "viewId": after.view_id,
        "location": after.data.get("location"),
        "source": {"before": before.data.get("source", {}), "after": after.data.get("source", {})},
        "evidenceTier": _tier(before, after),
        "verdict": verdict,
        "naiveWholeFrameDiff": naive,
        "counts": {s: sum(1 for f in findings if f["severity"] == s) for s in ("fail", "warn", "info")},
        "findings": findings,
        "subjects": subjects,
        "inputs": [dict(i, side="before") for i in before.inputs] + [dict(i, side="after") for i in after.inputs],
        "thresholds": dict(th, provisional=True),
        "limits": LIMITS,
    }


def _tier(before, after) -> str:
    kinds = {(c.data.get("source") or {}).get("kind", "unknown") for c in (before, after)}
    if kinds == {"quest_device"}:
        return "real_headset_capture"
    if kinds <= {"unity_editor", "quest_device"}:
        return "rendered"
    return "synthetic" if kinds == {"synthetic"} else "unknown"


def to_markdown(report: dict) -> str:
    lines = [f"# Visual QA: {report['viewId']}", "",
             f"**Verdict:** {report['verdict']} (report only, thresholds provisional). "
             f"Evidence tier: {report['evidenceTier']}.", ""]
    for eye, n in sorted(report["naiveWholeFrameDiff"].items()):
        lines.append(f"- A plain whole-frame diff ({eye}) would say **{n['wouldSay']}** "
                     f"({n['changedFraction'] * 100:.2f}% of pixels changed).")
    lines += ["", "| Severity | Code | Target | Eye | Measured | Needs |", "|---|---|---|---|---|---|"]
    for f in report["findings"]:
        measured = json.dumps(f["measured"], sort_keys=True)
        lines.append(f"| {f['severity']} | `{f['code']}` | {f['target'] or ''} | {f['eye'] or ''} | "
                     f"{measured} | {f['evidence']} |")
    if not report["findings"]:
        lines.append("| | none | | | | |")
    lines += ["", "**Notes**", ""]
    for f in report["findings"]:
        if f["severity"] != "info":
            lines.append(f"- `{f['code']}`{' on ' + f['target'] if f['target'] else ''}: {f['note']}")
    lines += ["", "**Limits**", ""] + [f"- {x}" for x in report["limits"]]
    return "\n".join(lines) + "\n"
