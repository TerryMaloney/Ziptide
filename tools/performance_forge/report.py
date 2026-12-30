"""Run every motion check on one clip and build the report (`ziptide.motion_qa_report/1`).

The report mirrors PR #138's visual report (verdict, evidenceTier, findings with measured and
threshold, subjects, hashed inputs, provisional thresholds, limits) so PR #136's trace graph and
PR #135's taste ledger can join on `subject`, and adds `visualQaBookmarks`: the worst frame of each
failure, which is the frame a matched before/after capture for tools/visual_qa_check.py should freeze.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import TOOL_VERSION
from .checks import ALL_CHECKS, DEFAULT_THRESHOLDS
from .clip import load_clip, sha256_file
from .interaction import ContractError, derive_contacts, safe_rel

REPORT_SCHEMA = "ziptide.motion_qa_report/1"
ACCEPTANCE_SCHEMA = "ziptide.motion_acceptance/1"
TIERS = {"synthetic": "synthetic", "blender_export": "rendered", "unity_editor_bake": "rendered",
         "quest_capture": "real_headset_capture"}

LIMITS = [
    "Report only: it never blocks a merge, writes no baseline and changes no shared gate.",
    "No quality score. It answers narrow physical questions (does the planted foot stay put, does the hand "
    "reach the handle, does the tool stay in the hand) and says what it measured.",
    "All thresholds are provisional. Two come from a published foot-skate metric; the rest are inference "
    "until calibrated against Terry's calls on real exports.",
    "Positions only: it cannot see twist, finger poses, mesh-level clipping or skin stretching.",
    "Timing, weight, appeal, readability of intent and comfort at real distance need eyes in the headset.",
    "A clean report on a synthetic fixture proves the checker, not any real asset.",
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


def run_clip(path: Path, thresholds: dict | None = None) -> dict:
    th = dict(DEFAULT_THRESHOLDS if thresholds is None else thresholds)
    path = Path(path)
    clip = load_clip(path)
    inputs = [{"path": path.name, "sha256": sha256_file(path), "role": "clip"}]
    derived = 0
    if clip.interaction:
        extra = derive_contacts(clip, path)
        for c in extra:
            if c["reachFrom"] is not None and c["reachFrom"] not in clip.joints:
                raise ContractError(f"reachFrom joint {c['reachFrom']!r} not in skeleton")
        clip.contacts.extend(extra)
        derived = len(extra)
        for key, role in (("object", "interaction_object"), ("library", "action_library")):
            p = safe_rel(path, clip.interaction[key])
            inputs.append({"path": clip.interaction[key], "sha256": sha256_file(p), "role": role})
    findings = []
    for check in ALL_CHECKS:
        findings += check(clip, th)
    findings.sort(key=lambda f: ({"fail": 0, "warn": 1, "info": 2}[f["severity"]], f["code"], f.get("frames", [0])[0]))
    fails = [f for f in findings if f["severity"] == "fail"]
    warns = [f for f in findings if f["severity"] == "warn"]
    verdict = "fail" if fails else ("warn" if warns else "pass")
    bookmarks = []
    for f in fails:
        if "worstFrame" in f:
            bookmarks.append({"viewId": f"{clip.subject}.{f['code']}.{f['worstFrame']}", "frame": f["worstFrame"],
                              "timeS": round(f["worstFrame"] / clip.fps, 3), "subject": clip.subject,
                              "focus": f.get("joint") or f.get("target"), "reason": f["code"]})
    return {
        "schema": REPORT_SCHEMA,
        "tool": "tools/motion_qa_check.py",
        "toolVersion": TOOL_VERSION,
        "clipId": clip.clip_id,
        "verdict": verdict,
        "evidenceTier": TIERS[clip.source_kind],
        "frames": clip.n,
        "fps": clip.fps,
        "derivedContacts": derived,
        "counts": {"fail": len(fails), "warn": len(warns), "info": len(findings) - len(fails) - len(warns)},
        "findings": findings,
        "subjects": sorted({clip.subject}),
        "visualQaBookmarks": bookmarks,
        "inputs": inputs,
        "thresholds": {**th, "provisional": True},
        "limits": LIMITS,
    }


def to_markdown(report: dict) -> str:
    lines = [f"# Motion QA: {report['clipId']}", "",
             f"Verdict **{report['verdict']}** · evidence tier `{report['evidenceTier']}` · "
             f"{report['frames']} frames at {report['fps']:g} fps · fails {report['counts']['fail']}, "
             f"warnings {report['counts']['warn']}", ""]
    rows = [f for f in report["findings"] if f["severity"] != "info"]
    if rows:
        lines += ["| Severity | Code | Joint or target | Frames | Measured | Threshold |", "|---|---|---|---|---|---|"]
        for f in rows:
            where = f.get("joint") or f.get("target") or ""
            if f.get("joint") and f.get("target"):
                where = f"{f['joint']} / {f['target']}"
            frames = "-".join(str(x) for x in f.get("frames", [])) or "-"
            meas = ", ".join(f"{k} {v}" for k, v in f["measured"].items())
            thr = ", ".join(f"{k} {v}" for k, v in f["threshold"].items())
            lines.append(f"| {f['severity']} | `{f['code']}` | {where} | {frames} | {meas} | {thr} |")
    else:
        lines.append("No failures or warnings.")
    info = [f for f in report["findings"] if f["severity"] == "info"]
    if info:
        lines += ["", "Calibration only: " + "; ".join(f"{f['code']} {f['measured']}" for f in info)]
    if report["visualQaBookmarks"]:
        lines += ["", "Frames to capture for the visual check (PR #138):"]
        lines += [f"- frame {b['frame']} ({b['timeS']} s): {b['reason']} at {b['focus']}" for b in report["visualQaBookmarks"]]
    lines += ["", "Limits: " + " ".join(report["limits"]), ""]
    return "\n".join(lines)
