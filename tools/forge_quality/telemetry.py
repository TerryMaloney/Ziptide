"""Turn ``ZIPTIDE: QTICK`` log lines into skiff_runs / ship_runs documents.

GPT's runtime emits one line per frame while a capture is on (see docs/pilot27/VEHICLE_SIMULATION.md):

    ZIPTIDE: QTICK v=1 kind=skiff run=bridge_01 t=3.214 dt=13.9 pos=0.00,0.50,11.20 yaw=0.0
        state=0.00,0.50,11.20 eye=0.00,1.80,11.00 auth=water spd=4.20 thr=1.00 ctl=1 mounted=1

    ZIPTIDE: QTICK v=1 kind=ship run=takeoff_02 t=1.014 dt=13.9 mode=flying ship=0.00,1.10,0.05 yaw=0.0
        c.Helm_Throttle=0.30,2.10,3.35 helm=Helm_Throttle:1:1 seat=pilot eye=0.00,2.32,2.95 ev=release

Each line is one tick. Geometry never travels in the log: it comes from the scene export
(``--geometry``), and the result is only as good as the match between the two, which is why the
geometry file's provenance is carried over and both inputs are hashed.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Optional

LINE = re.compile(r"ZIPTIDE: QTICK (?P<body>.*)$")
KNOWN_VERSION = "1"


def _vec(s: str) -> List[float]:
    return [float(x) for x in s.split(",")]


def parse_line(line: str) -> Optional[Dict[str, str]]:
    m = LINE.search(line.strip())
    if not m:
        return None
    out: Dict[str, str] = {}
    for tok in m.group("body").split():
        if "=" in tok:
            k, v = tok.split("=", 1)
            out[k] = v
    return out


def _skiff_tick(f: Dict[str, str]) -> Dict[str, Any]:
    tk: Dict[str, Any] = {"t": float(f["t"]), "dt": float(f.get("dt", "0")) / 1000.0, "pos": _vec(f["pos"]),
                          "yaw": float(f.get("yaw", "0")), "authority": f.get("auth", "none"),
                          "speed": float(f.get("spd", "0")), "throttle": float(f.get("thr", "0")),
                          "controller": f.get("ctl", "1") == "1", "mounted": f.get("mounted", "1") == "1"}
    if "state" in f:
        tk["state_pos"] = _vec(f["state"])
    if "eye" in f:
        tk["rider_eye"] = _vec(f["eye"])
    if "ev" in f:
        tk["event"] = f["ev"]
    if "exit" in f:
        tk["exit_point"] = _vec(f["exit"])
    if "dock" in f:
        tk["recover_to"] = f["dock"]
    return tk


def _ship_tick(f: Dict[str, str]) -> Dict[str, Any]:
    tk: Dict[str, Any] = {"t": float(f["t"]), "dt": float(f.get("dt", "0")) / 1000.0, "mode": f.get("mode", "landed"),
                          "ship_pos": _vec(f["ship"]), "ship_yaw": float(f.get("yaw", "0"))}
    controls = {k[2:]: _vec(v) for k, v in f.items() if k.startswith("c.")}
    if controls:
        tk["controls"] = controls
    if "helm" in f:
        control, grip, held = f["helm"].split(":")
        tk["helm"] = {"control": control, "grip": grip == "1", "held": held == "1"}
    if "seat" in f or "eye" in f:
        tk["rider"] = {"seat": f.get("seat"), "eye": _vec(f["eye"]) if "eye" in f else None}
    if "ev" in f:
        tk["events"] = f["ev"].split("+")
    passengers = []
    for k, v in f.items():
        if k.startswith("p."):
            pid, _, rest = k[2:].partition(".")
            if rest == "pos":
                passengers.append({"id": pid, "pos": _vec(v), "profile": f.get("p.%s.profile" % pid, "average_adult"),
                                   "moving": f.get("p.%s.moving" % pid, "0") == "1"})
    if passengers:
        tk["passengers"] = passengers
    return tk


def build(lines: Iterable[str], geometry: Dict[str, Any], input_kind: str) -> Dict[str, Any]:
    """Return a quality export with the log's runs merged into the geometry export's sections."""
    if input_kind not in ("headset_log", "editor_run"):
        raise ValueError("telemetry is headset_log or editor_run, not %r" % input_kind)
    runs: Dict[str, Dict[str, List[Dict[str, Any]]]] = {"skiff": {}, "ship": {}}
    skipped = 0
    for line in lines:
        f = parse_line(line)
        if f is None:
            continue
        if f.get("v") != KNOWN_VERSION or f.get("kind") not in runs:
            skipped += 1
            continue
        tick = _skiff_tick(f) if f["kind"] == "skiff" else _ship_tick(f)
        runs[f["kind"]].setdefault(f.get("run", "run"), []).append(tick)
    doc: Dict[str, Any] = {"schema": "ziptide.quality_export.v1"}
    prov = dict(geometry.get("provenance", {}))
    prov["geometry_input_kind"] = prov.get("input_kind", "fixture")
    prov["input_kind"] = input_kind
    prov["telemetry_lines_skipped"] = skipped
    doc["provenance"] = prov
    if runs["skiff"]:
        sec = dict(geometry.get("skiff_runs", {}))
        sec.setdefault("colliders", geometry.get("colliders", []))
        sec["runs"] = [{"name": n, "ticks": t} for n, t in runs["skiff"].items()]
        doc["skiff_runs"] = sec
    if runs["ship"]:
        sec = dict(geometry.get("ship_runs", {}))
        if "ship" not in sec:
            raise ValueError("ship telemetry needs ship_runs.ship (hull, seats, controls) in the geometry export")
        sec["runs"] = [{"name": n, "ticks": t} for n, t in runs["ship"].items()]
        doc["ship_runs"] = sec
    return doc


def skiff_line(run: str, tk: Dict[str, Any]) -> str:
    """Format a tick the way the runtime should (used by tests and as a reference for GPT)."""
    def v(x):
        return ",".join("%.3f" % c for c in x)
    parts = ["v=1", "kind=skiff", "run=" + run, "t=%.4f" % tk["t"], "dt=%.1f" % (tk.get("dt", 0) * 1000),
             "pos=" + v(tk["pos"]), "yaw=%.2f" % tk.get("yaw", 0), "auth=" + tk.get("authority", "none"),
             "spd=%.3f" % tk.get("speed", 0), "thr=%.2f" % tk.get("throttle", 0),
             "ctl=%d" % (1 if tk.get("controller", True) else 0), "mounted=%d" % (1 if tk.get("mounted", True) else 0)]
    if "state_pos" in tk:
        parts.append("state=" + v(tk["state_pos"]))
    if "rider_eye" in tk:
        parts.append("eye=" + v(tk["rider_eye"]))
    if tk.get("event"):
        parts.append("ev=" + tk["event"])
    if "exit_point" in tk:
        parts.append("exit=" + v(tk["exit_point"]))
    if "recover_to" in tk:
        parts.append("dock=" + tk["recover_to"])
    return "ZIPTIDE: QTICK " + " ".join(parts)
