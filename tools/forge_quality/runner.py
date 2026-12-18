"""Runs every Pilot 27 validator whose section is present in a document, inside an evidence envelope."""

from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from . import evidence
from .common import QReport

QUALITY_SCHEMA = "ziptide.quality_export.v1"

# section key -> (module, what a pass covers, what it never covers)
VALIDATORS: Dict[str, Tuple[str, List[str], List[str]]] = {
    "human_scale": ("humanscale",
                    ["door and gate clear size", "corridor width and headroom", "stair width at hand height and head clearance",
                     "ramp slope, transitions and landings", "control reach per hand, lean and line of sight",
                     "turning space", "door leaf swept volume", "climb crest headroom, hold gaps and top-out depth"],
                    ["comfort and readability on the headset", "animation-driven body motion", "real player bodies"]),
    "skiff_runs": ("skiff",
                   ["waterline ownership per tick", "vertical displacement", "overhead capture by the legacy probe",
                    "boundary and shore contact", "mount, dismount, exits and dock recovery", "controller loss", "frame-time variation"],
                   ["how the ride feels", "water visuals", "physics the export does not record"]),
    "ship_runs": ("ship",
                  ["landed/flying continuity", "helm control persistence and world drift", "release and regrab",
                   "rider follow on a moving parent", "seat transitions", "ramp, dock and crane swept clearance",
                   "interior and passenger clearance"],
                  ["flight feel", "motion comfort", "visual polish"]),
    "journey": ("journey",
                ["prerequisites", "reachability", "cycles", "dead objectives", "guidance", "save/reload", "duplicate rewards",
                 "critical item loss", "order of completion", "development shortcuts"],
                ["whether the story lands", "pacing", "anything the journey file does not declare"]),
    "rooms": ("journey",
              ["room purpose", "dead-end payoff", "critical interaction approach and exit"],
              ["whether a room is interesting to explore"]),
    "interface": ("interface",
                  ["text facing", "mirrored canvases", "inverted symbols", "overlapping volumes", "reach", "activation sensitivity",
                   "HUD gesture flicker", "interaction feedback", "controls disabled after release", "occluded controls",
                   "duplicate ownership"],
                  ["readability", "attractiveness", "how a control feels to press"]),
    "performance_inventory": ("performance",
                              ["scene totals against targets", "ranked optimisation opportunities with estimated savings"],
                              ["measured frame time", "GPU cost on the headset", "any saving actually achieved"]),
}


def _module(name: str):
    return importlib.import_module("forge_quality." + name)


def run_document(doc: Dict[str, Any], source: Optional[Path] = None, repo: Optional[Path] = None,
                 only: Sequence[str] = ()) -> List[Dict[str, Any]]:
    if doc.get("schema") != QUALITY_SCHEMA:
        raise ValueError("expected schema %s, got %r" % (QUALITY_SCHEMA, doc.get("schema")))
    method = evidence.method_for_document(doc)
    out: List[Dict[str, Any]] = []
    done_modules = set()
    for section, (mod_name, coverage, never) in VALIDATORS.items():
        if section not in doc or (only and section not in only):
            continue
        if mod_name in done_modules and mod_name == "journey":
            continue  # journey.run handles both "journey" and "rooms"
        done_modules.add(mod_name)
        mod = _module(mod_name)
        reports: List[QReport] = mod.run(doc)
        profiles: List[str] = []
        if section == "human_scale":
            from .humanscale import resolve_profiles
            profiles = [p.id for p in resolve_profiles(doc)]
        env = evidence.envelope(
            "forge_quality." + mod_name, method, inputs=[source] if source else [], doc=doc, repo=repo,
            coverage=coverage, exclusions=list(doc.get("exclusions", [])) + never,
            player_configurations=profiles,
            remaining_uncertainty=list(getattr(mod, "UNCERTAINTY", [])) + (
                ["synthetic geometry: proves the check detects the defect, says nothing about a real scene"]
                if method == "synthetic_fixture" else []),
        )
        out.append({"envelope": env, "status": "fail" if any(r.blocking for r in reports) else "pass",
                    "reports": [r.to_json() for r in reports],
                    "blocking_signatures": sorted({s for r in reports for s in r.signatures()})})
    return out
