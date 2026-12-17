"""Contracts, evidence intake and judging for gameplay verification.

The one rule everything here enforces: a scenario passes only on MEASURED evidence of a kind
its contract accepts, printed by a test the contract lists as that scenario's fixture, in a
Unity NUnit result file where that test case passed and the run's test mode matches the kind.
Static analysis and design intent are kept and shown, but they never pass anything, however
good their numbers look. Anything that cannot be traced to a passing listed test is refused
with a reason, never silently dropped.
"""

from __future__ import annotations

import json
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

REPO_ROOT = Path(__file__).resolve().parents[2]
CONTRACTS_PATH = REPO_ROOT / "docs/production/gameplay_verification/gameplay_verification_contracts.json"
FORGE_LIBRARY_PATH = REPO_ROOT / "docs/project_art_plan/forge_level_evidence.json"
TESTS_ROOT = REPO_ROOT / "Ziptide/Assets/Ziptide/Tests"

SCHEMA = "ziptide.gameplay_verification/1"
EVIDENCE_SCHEMA = "ziptide.gameplay_evidence/1"
LINE_PREFIX = "ZIPTIDE_GV "
KINDS = ("design_intent", "static_analysis", "measured_editmode", "measured_playmode", "measured_headset")
MEASURED = ("measured_editmode", "measured_playmode", "measured_headset")
UNMEASURED = ("design_intent", "static_analysis")
# Kinds that can be read from a Unity result file, and the run mode each one must come from.
KIND_TESTMODE = {"measured_editmode": "editmode", "measured_playmode": "playmode"}
# measured_headset has no intake yet: refused until a headset/live-session reader exists.
NO_INTAKE = ("measured_headset",)
OPS = ("==", "<=", ">=", "<", ">")
RECORD_KEYS = {"schema", "scenario", "world", "kind", "subject", "seed", "metrics", "incomplete", "notes"}
# Top-level fields that would let a record grade itself. The checker decides; records only measure.
SELF_GRADING_KEYS = {"pass", "passed", "verdict", "status", "result", "ok", "accepted", "satisfied"}
LOGIC_WORLD = "logic"
SCENARIO_ID = re.compile(r"^GV-[A-Z]+-\d{2}$")
METRIC_NAME = re.compile(r"^[A-Za-z0-9_]+$")

PASS, FAIL, INCOMPLETE, CONFLICT = "PASS", "FAIL", "INCOMPLETE", "CONFLICT"


class GameplayVerificationError(Exception):
    """The input could not be read at all (bad file, bad contract library)."""


# ---------------------------------------------------------------------------
# Contracts


def load_contracts(path: Path = CONTRACTS_PATH) -> dict[str, Any]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise GameplayVerificationError(f"cannot read contract library {path}: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise GameplayVerificationError(f"{path}: schema must be {SCHEMA}")
    return data


def _forge_library(path: Path = FORGE_LIBRARY_PATH) -> dict[str, set[str]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {area: {c["metric"] for c in spec.get("checks", [])} for area, spec in data["areas"].items()}


def _fixture_exists(fixture: str, tests_root: Path) -> bool:
    parts = fixture.split(".")
    if len(parts) < 3:
        return False
    cls, method = parts[-2], parts[-1]
    namespace = ".".join(parts[:-2])
    for path in tests_root.rglob("*.cs"):
        text = path.read_text(encoding="utf-8", errors="replace")
        if f"namespace {namespace}" in text and re.search(rf"\bclass {re.escape(cls)}\b", text) \
                and re.search(rf"\bvoid {re.escape(method)}\s*\(", text):
            return True
    return False


def _fixture_mentions(fixture: str, scenario_id: str, tests_root: Path) -> bool:
    cls = fixture.split(".")[-2]
    for path in tests_root.rglob("*.cs"):
        text = path.read_text(encoding="utf-8", errors="replace")
        if re.search(rf"\bclass {re.escape(cls)}\b", text) and f'"{scenario_id}"' in text:
            return True
    return False


def check_contracts(data: dict[str, Any], tests_root: Path = TESTS_ROOT,
                    forge_library: Path = FORGE_LIBRARY_PATH) -> list[str]:
    """Structural errors in the contract library; empty when it is sound."""
    errors: list[str] = []
    if data.get("schema") != SCHEMA:
        errors.append(f"schema must be {SCHEMA}")
    if data.get("evidenceSchema") != EVIDENCE_SCHEMA:
        errors.append(f"evidenceSchema must be {EVIDENCE_SCHEMA}")
    if data.get("linePrefix") != LINE_PREFIX:
        errors.append(f"linePrefix must be {LINE_PREFIX!r}")
    kinds = data.get("kinds", {})
    for kind in KINDS:
        if kind not in kinds:
            errors.append(f"kind {kind} is not described")
        elif bool(kinds[kind].get("measured")) != (kind in MEASURED):
            errors.append(f"kind {kind}: measured flag is wrong")
    worlds = data.get("worlds", {})
    areas = [a.get("id") for a in data.get("areas", [])]
    try:
        forge = _forge_library(forge_library)
    except (OSError, ValueError, KeyError) as exc:
        forge = {}
        errors.append(f"cannot read Forge library: {exc}")
    seen: set[str] = set()
    used_areas: set[str] = set()
    for s in data.get("scenarios", []):
        sid = s.get("id", "?")
        where = f"scenario {sid}"
        if not SCENARIO_ID.match(str(sid)):
            errors.append(f"{where}: id must look like GV-AREA-01")
        if sid in seen:
            errors.append(f"{where}: duplicate id")
        seen.add(sid)
        if s.get("area") not in areas:
            errors.append(f"{where}: unknown area {s.get('area')}")
        used_areas.add(s.get("area"))
        scope = s.get("scope")
        if scope == "world":
            if not s.get("worlds") or any(w not in worlds for w in s["worlds"]):
                errors.append(f"{where}: world scope needs known worlds")
        elif scope == "logic":
            if s.get("worlds"):
                errors.append(f"{where}: a logic scenario names no worlds")
        else:
            errors.append(f"{where}: scope must be world or logic")
        accepted = s.get("acceptedKinds") or []
        if not accepted:
            errors.append(f"{where}: no accepted kinds")
        for kind in accepted:
            if kind not in MEASURED:
                errors.append(f"{where}: {kind} can never satisfy a gameplay check")
        if not s.get("requirements"):
            errors.append(f"{where}: no requirements")
        for req in s.get("requirements", []):
            metric = req.get("metric")
            if not isinstance(metric, str) or not METRIC_NAME.match(metric):
                errors.append(f"{where}: bad requirement metric {metric!r}")
            if req.get("op") not in OPS:
                errors.append(f"{where}: {metric}: op must be one of {', '.join(OPS)}")
            has_value, has_ref = "value" in req, "ref" in req
            if has_value == has_ref:
                errors.append(f"{where}: {metric}: give exactly one of value or ref")
            if has_value:
                value = req["value"]
                if isinstance(value, bool):
                    if req.get("op") != "==":
                        errors.append(f"{where}: {metric}: a true/false requirement uses ==")
                elif not isinstance(value, (int, float)) or not math.isfinite(value):
                    errors.append(f"{where}: {metric}: value must be a finite number or true/false")
        fixtures = s.get("fixtures") or []
        for fx in fixtures + (s.get("staticFixtures") or []):
            if not _fixture_exists(fx, tests_root):
                errors.append(f"{where}: fixture {fx} is not a test method in the repository")
        for fx in fixtures:
            if not _fixture_mentions(fx, sid, tests_root):
                errors.append(f"{where}: fixture class of {fx} never names {sid}")
        if not fixtures and not s.get("notCoveredBecause"):
            errors.append(f"{where}: no fixture, so notCoveredBecause must say why")
        for m in s.get("forge", []):
            if m.get("area") not in forge or m.get("metric") not in forge.get(m.get("area"), set()):
                errors.append(f"{where}: Forge metric {m.get('area')}.{m.get('metric')} is not in the Forge library")
            if not set(accepted) & {"measured_playmode", "measured_headset"}:
                errors.append(f"{where}: Forge areas take only scene-level evidence")
    for area in areas:
        if area not in used_areas:
            errors.append(f"area {area} has no scenario")
    return errors


# ---------------------------------------------------------------------------
# Evidence intake


@dataclass
class Record:
    data: dict[str, Any]
    source: str
    fixture: str = ""          # NUnit fullname of the test case that printed it ("" for JSONL)
    test_result: str = ""      # NUnit result of that test case
    testmode: str = ""         # editmode / playmode / "" (unknown)
    accepted: bool = False
    reason: str = ""           # why it was refused (when not accepted)

    @property
    def scenario(self) -> str:
        return str(self.data.get("scenario", ""))

    @property
    def world(self) -> str:
        return str(self.data.get("world", ""))

    @property
    def kind(self) -> str:
        return str(self.data.get("kind", ""))

    @property
    def metrics(self) -> dict[str, Any]:
        m = self.data.get("metrics")
        return m if isinstance(m, dict) else {}

    @property
    def incomplete(self) -> dict[str, Any]:
        m = self.data.get("incomplete")
        return m if isinstance(m, dict) else {}

    def key(self) -> str:
        return json.dumps(self.data, sort_keys=True) + "|" + self.fixture + "|" + self.source


def _testmode(root: ET.Element, path: Path) -> str:
    mode = (root.get("testmode") or "").lower()
    if mode in ("editmode", "playmode"):
        return mode
    name = path.name.lower()
    if name.startswith("playmode"):
        return "playmode"
    if name.startswith("editmode"):
        return "editmode"
    return ""


def _parse_line(line: str) -> dict[str, Any] | str:
    text = line.strip()
    if not text.startswith(LINE_PREFIX):
        return ""
    try:
        data = json.loads(text[len(LINE_PREFIX):], parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
    except ValueError as exc:
        return f"unreadable record: {exc}"
    if not isinstance(data, dict):
        return "record is not a JSON object"
    return data


def read_nunit(paths: Iterable[Path]) -> list[Record]:
    """Every ZIPTIDE_GV record printed inside a test case's output, with its provenance."""
    records: list[Record] = []
    for path in paths:
        path = Path(path)
        try:
            root = ET.parse(path).getroot()
        except (OSError, ET.ParseError) as exc:
            raise GameplayVerificationError(f"cannot read NUnit file {path}: {exc}") from exc
        if root.tag != "test-run":
            raise GameplayVerificationError(f"{path}: not an NUnit 3 test-run file")
        mode = _testmode(root, path)
        for case in root.iter("test-case"):
            out = case.find("output")
            if out is None or not out.text:
                continue
            seen: set[str] = set()
            for line in out.text.splitlines():
                parsed = _parse_line(line)
                if parsed == "":
                    continue
                rec = Record(data=parsed if isinstance(parsed, dict) else {}, source=str(path),
                             fixture=case.get("fullname") or case.get("name") or "",
                             test_result=case.get("result") or "", testmode=mode)
                if isinstance(parsed, str):
                    rec.reason = parsed
                # TestContext.Out and Debug.Log both land in the output: keep one copy.
                k = json.dumps(rec.data, sort_keys=True)
                if k in seen and not rec.reason:
                    continue
                seen.add(k)
                records.append(rec)
    return records


def read_jsonl(paths: Iterable[Path]) -> list[Record]:
    """Loose records (one per line, optional ZIPTIDE_GV prefix). Only unmeasured kinds can come
    this way: a measured kind needs the test case that measured it."""
    records: list[Record] = []
    for path in paths:
        try:
            lines = Path(path).read_text(encoding="utf-8").splitlines()
        except OSError as exc:
            raise GameplayVerificationError(f"cannot read {path}: {exc}") from exc
        for line in lines:
            if not line.strip():
                continue
            parsed = _parse_line(line if line.strip().startswith(LINE_PREFIX) else LINE_PREFIX + line.strip())
            rec = Record(data=parsed if isinstance(parsed, dict) else {}, source=str(path))
            if isinstance(parsed, str):
                rec.reason = parsed or "not a record"
            records.append(rec)
    return records


def _scalar_ok(value: Any) -> bool:
    if isinstance(value, bool):
        return True
    return isinstance(value, (int, float)) and math.isfinite(value)


def _matches(fullname: str, fixture: str) -> bool:
    return fullname == fixture or fullname.startswith(fixture + "(")


def admit(records: list[Record], contracts: dict[str, Any]) -> None:
    """Decide, record by record, whether it may be used, and say why not when it may not."""
    by_id = {s["id"]: s for s in contracts.get("scenarios", [])}
    worlds = set(contracts.get("worlds", {}))
    for rec in records:
        if rec.reason:
            continue
        d = rec.data
        extra = set(d) - RECORD_KEYS
        if extra & SELF_GRADING_KEYS:
            rec.reason = f"record tries to grade itself ({', '.join(sorted(extra & SELF_GRADING_KEYS))})"
            continue
        if extra:
            rec.reason = f"unknown record fields: {', '.join(sorted(extra))}"
            continue
        if d.get("schema") != EVIDENCE_SCHEMA:
            rec.reason = f"schema is not {EVIDENCE_SCHEMA}"
            continue
        scenario = by_id.get(rec.scenario)
        if scenario is None:
            rec.reason = f"unknown scenario {rec.scenario}"
            continue
        if rec.kind not in KINDS:
            rec.reason = f"unknown kind {rec.kind}"
            continue
        if not isinstance(d.get("metrics"), dict) or not isinstance(d.get("incomplete"), dict):
            rec.reason = "metrics and incomplete must be objects"
            continue
        bad = [k for k, v in rec.metrics.items() if not METRIC_NAME.match(k) or not _scalar_ok(v)]
        if bad:
            rec.reason = f"metrics must be finite numbers or true/false: {', '.join(sorted(bad))}"
            continue
        both = set(rec.metrics) & set(rec.incomplete)
        if both:
            rec.reason = f"metric both measured and incomplete: {', '.join(sorted(both))}"
            continue
        if scenario["scope"] == "logic":
            if rec.world != LOGIC_WORLD:
                rec.reason = f"{rec.scenario} is a logic scenario; world must be {LOGIC_WORLD}"
                continue
        elif rec.world not in scenario.get("worlds", []) or rec.world not in worlds:
            rec.reason = f"{rec.scenario} does not cover world {rec.world or '(none)'}"
            continue
        if rec.kind in UNMEASURED:
            if rec.fixture:
                allowed = (scenario.get("fixtures") or []) + (scenario.get("staticFixtures") or [])
                if not any(_matches(rec.fixture, fx) for fx in allowed):
                    rec.reason = f"printed by {rec.fixture}, which is not listed for {rec.scenario}"
                    continue
            rec.accepted = True
            continue
        # Measured kinds from here on.
        if rec.kind in NO_INTAKE:
            rec.reason = f"{rec.kind} has no intake yet; it cannot be read from a test file"
            continue
        if not rec.fixture:
            rec.reason = "a measured record must come from the Unity test result that measured it, not a loose file"
            continue
        if not any(_matches(rec.fixture, fx) for fx in scenario.get("fixtures") or []):
            rec.reason = f"printed by {rec.fixture}, which is not a fixture of {rec.scenario}"
            continue
        if rec.test_result != "Passed":
            rec.reason = f"the test that printed it did not pass ({rec.test_result or 'no result'})"
            continue
        needed = KIND_TESTMODE.get(rec.kind)
        if not rec.testmode:
            rec.reason = "the result file does not say whether it is EditMode or PlayMode"
            continue
        if needed != rec.testmode:
            rec.reason = f"kind {rec.kind} came from a {rec.testmode} run"
            continue
        rec.accepted = True


# ---------------------------------------------------------------------------
# Judging


@dataclass
class Verdict:
    scenario: str
    world: str
    area: str
    status: str
    reasons: list[str] = field(default_factory=list)
    measured: list[Record] = field(default_factory=list)
    unmeasured: list[Record] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        def brief(r: Record) -> dict[str, Any]:
            return {"kind": r.kind, "fixture": r.fixture, "source": r.source, "metrics": r.metrics,
                    "incomplete": r.incomplete, "notes": r.data.get("notes", [])}
        return {"scenario": self.scenario, "world": self.world, "area": self.area, "status": self.status,
                "reasons": self.reasons, "measured": [brief(r) for r in self.measured],
                "unmeasured": [brief(r) for r in self.unmeasured]}


def _compare(actual: Any, op: str, expected: Any) -> bool:
    if isinstance(expected, bool) or isinstance(actual, bool):
        return isinstance(expected, bool) and isinstance(actual, bool) and op == "==" and actual == expected
    if op == "==":
        return actual == expected
    if op == "<=":
        return actual <= expected
    if op == ">=":
        return actual >= expected
    if op == "<":
        return actual < expected
    return actual > expected


def _evaluate(rec: Record, scenario: dict[str, Any]) -> tuple[str, list[str]]:
    reasons: list[str] = []
    status = PASS
    for req in scenario["requirements"]:
        name = req["metric"]
        if name in rec.incomplete:
            return INCOMPLETE, [f"{name} not measured: {rec.incomplete[name]}"]
        if name not in rec.metrics:
            return INCOMPLETE, [f"{name} was not recorded"]
        if "ref" in req:
            if req["ref"] not in rec.metrics:
                return INCOMPLETE, [f"{req['ref']} was not recorded"]
            expected = rec.metrics[req["ref"]]
            label = f"{req['ref']} ({expected})"
        else:
            expected = req["value"]
            label = json.dumps(expected)
        actual = rec.metrics[name]
        if not _compare(actual, req["op"], expected):
            status = FAIL
            reasons.append(f"{name} is {json.dumps(actual)}, needs {req['op']} {label}")
    return status, reasons


def judge(records: list[Record], contracts: dict[str, Any]) -> tuple[list[Verdict], list[Record]]:
    """Verdict per scenario and world, plus every refused record with its reason."""
    admit(records, contracts)
    verdicts: list[Verdict] = []
    for s in contracts["scenarios"]:
        targets = s["worlds"] if s["scope"] == "world" else [LOGIC_WORLD]
        for world in targets:
            v = Verdict(scenario=s["id"], world=world, area=s["area"], status=INCOMPLETE)
            mine = [r for r in records if r.accepted and r.scenario == s["id"] and r.world == world]
            v.unmeasured = [r for r in mine if r.kind in UNMEASURED]
            v.measured = [r for r in mine if r.kind in MEASURED and r.kind in s["acceptedKinds"]]
            ignored = [r for r in mine if r.kind in MEASURED and r.kind not in s["acceptedKinds"]]
            if not v.measured:
                if not s.get("fixtures"):
                    v.reasons.append("no fixture yet: " + s.get("notCoveredBecause", ""))
                else:
                    v.reasons.append("no measured evidence from a passing fixture")
                for r in ignored:
                    v.reasons.append(f"{r.kind} is not enough for this scenario (needs {', '.join(s['acceptedKinds'])})")
                for r in v.unmeasured:
                    v.reasons.append(f"{r.kind} shown for reference only; it cannot pass")
                verdicts.append(v)
                continue
            results = [_evaluate(r, s) for r in v.measured]
            signatures = {json.dumps({q["metric"]: r.metrics.get(q["metric"]) for q in s["requirements"]}, sort_keys=True)
                          for r in v.measured}
            if len(signatures) > 1:
                v.status = CONFLICT
                v.reasons.append(f"{len(v.measured)} measured records disagree; re-run before trusting either")
            elif any(st == INCOMPLETE for st, _ in results):
                v.status = INCOMPLETE
                v.reasons.extend(r for st, rs in results if st == INCOMPLETE for r in rs)
            elif any(st == FAIL for st, _ in results):
                v.status = FAIL
                v.reasons.extend(dict.fromkeys(r for st, rs in results if st == FAIL for r in rs))
            else:
                v.status = PASS
            verdicts.append(v)
    refused = [r for r in records if not r.accepted]
    return verdicts, refused


def forge_metrics(verdicts: list[Verdict], contracts: dict[str, Any], world: str) -> dict[str, Any]:
    """Scene-level measured numbers for one world, named the way the Forge level library names them,
    for GPT's game_forge_report.py to import. EditMode logic evidence never appears here."""
    by_id = {s["id"]: s for s in contracts["scenarios"]}
    metrics: list[dict[str, Any]] = []
    for v in verdicts:
        s = by_id[v.scenario]
        if v.world != world or not s.get("forge") or v.status == CONFLICT:
            continue
        for rec in v.measured:
            if rec.kind not in ("measured_playmode", "measured_headset"):
                continue
            for m in s["forge"]:
                if m["from"] in rec.metrics:
                    metrics.append({"area": m["area"], "metric": m["metric"], "value": rec.metrics[m["from"]],
                                    "method": "scripted_playtest", "scenario": v.scenario, "kind": rec.kind,
                                    "fixture": rec.fixture, "source": rec.source})
    return {"schema": "ziptide.gameplay_forge_metrics/1", "world": world,
            "forgeLibrary": str(FORGE_LIBRARY_PATH.relative_to(REPO_ROOT)), "metrics": metrics}
