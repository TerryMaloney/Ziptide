"""Local evidence ingestion: turn files on a work PC into evidence records.

The proprietary asset files (models, textures, captures) never leave the PC.
This module reads the reports those files produced, hashes every file it
cites, and writes evidence records into a local ledger. Only hashes, numbers
and relative paths go into the ledger; nothing is copied.

Inbox layout (default <asset-root>/Builds/HeroEvidence/<assetId>/):

  unity/*.xml          Unity Test Runner results (NUnit 3 XML), EditMode and
                       PlayMode. The test-run testmode / file name tells them
                       apart (editmode*.xml, playmode*.xml).
  blender/*.json       Blender export reports, schema ziptide.blender_export_report/1.
  visual/*.json        tools/reference_plate.py metadata (the SVG beside it).
  visual/captures/*.png Unity captures; the file stem is the role (front.png).
  quest/*.csv          Per-frame timing from the headset, with <same name>.json
                       beside it: device, build, refreshHz, capture name.
  decisions/*.json     Human acceptance decisions, schema ziptide.hero_decision/1.
  asset_hashes.json    Optional {"files": {"<path under asset root>": "<sha256>"}}
                       for sources that are not readable from this PC.

Which input feeds which requirement is declared on the requirement itself:

  "ingest": {"from": "unity_playmode", "categories": ["SpikeStalker.Movement"]}

Adapters: unity_editmode, unity_playmode, blender_export, reference_plate,
unity_captures, quest_perf, decision. A human_acceptance requirement needs no
hint: decisions match it by requirement id or by aspect.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from .core import (
    Context,
    HeroEvidenceError,
    Manifest,
    is_placeholder_source,
    is_sha256,
    load_json,
    load_manifest,
    nonempty,
    parse_day,
    requirement_hash,
    sha256_file,
    source_fingerprint,
)
from . import blender_report
from . import forge_report
from .frametiming import FrameTimingError, frame_stats, read_frame_times

LEDGER_SCHEMA = "ziptide.hero_evidence_ledger/1"
BLENDER_SCHEMA = blender_report.SCHEMA  # ziptide.blender_export_report/1
DECISION_SCHEMA = "ziptide.hero_decision/1"
DEFAULT_INBOX = Path("Builds/HeroEvidence")
LEDGER_NAME = "ledger.hero-evidence.json"
# Recorded in place of a fingerprint when the input is older than a source it
# depends on: the checker then shows the record as STALE, never as current.
TAKEN_BEFORE_CHANGE = hashlib.sha256(b"hero-evidence:input-older-than-sources").hexdigest()

ADAPTERS = (
    "unity_editmode",
    "unity_playmode",
    "unity_tests",
    "blender_export",
    "reference_plate",
    "unity_captures",
    "quest_perf",
    "decision",
    "forge_route",
)


@dataclass
class IngestResult:
    asset_id: str
    inbox: Path
    evidence: list[dict[str, Any]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    pinned: dict[str, str] = field(default_factory=dict)
    inputs: list[str] = field(default_factory=list)

    def ledger(self, manifest_path: Path) -> dict[str, Any]:
        return {
            "schema": LEDGER_SCHEMA,
            "assetId": self.asset_id,
            "manifest": manifest_path.name,
            "generatedAtUtc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "inputs": self.inputs,
            "notes": self.notes,
            "evidence": self.evidence,
        }


class _Run:
    """One ingestion pass over one inbox for one manifest."""

    def __init__(
        self,
        manifest: Manifest,
        ctx: Context,
        inbox: Path,
        recorded_by: str,
    ) -> None:
        if ctx.asset_root is None:
            raise HeroEvidenceError("local ingestion needs --asset-root.")
        self.manifest = manifest
        self.ctx = ctx
        self.asset_root = ctx.asset_root.resolve()
        self.inbox = inbox.resolve()
        self.recorded_by = recorded_by
        self.result = IngestResult(asset_id=manifest.asset_id, inbox=self.inbox)
        self._hash_cache: dict[Path, str] = {}

    # -- helpers ------------------------------------------------------------
    def rel(self, path: Path) -> str:
        return path.resolve().relative_to(self.asset_root).as_posix()

    def sha(self, path: Path) -> str:
        path = path.resolve()
        if path not in self._hash_cache:
            self._hash_cache[path] = sha256_file(path)
        return self._hash_cache[path]

    def artifact(self, role: str, path: Path) -> dict[str, Any]:
        return {"role": role, "path": self.rel(path), "location": "external", "sha256": self.sha(path)}

    def note(self, text: str) -> None:
        self.result.notes.append(text)

    def files(self, folder: str, pattern: str) -> list[Path]:
        base = self.inbox / folder
        found = sorted(p for p in base.glob(pattern) if p.is_file()) if base.is_dir() else []
        for path in found:
            entry = self.rel(path)
            if entry not in self.result.inputs:
                self.result.inputs.append(entry)
        return found

    def newest_source_change(self, req: dict[str, Any]) -> datetime | None:
        """Last modification time of the sources a requirement rests on, where
        the files are on this PC. Used to spot reports made before a change."""
        from .core import requirement_sources

        newest: datetime | None = None
        for sid in requirement_sources(self.manifest, req, self.ctx.policy):
            src = self.manifest.sources.get(sid, {})
            located = self.ctx.locate(str(src.get("path", "")), str(src.get("location", "repo")))
            if located is None or not located.is_file():
                continue
            stamp = datetime.fromtimestamp(located.stat().st_mtime, tz=timezone.utc)
            newest = stamp if newest is None or stamp > newest else newest
        return newest

    def record(
        self,
        req: dict[str, Any],
        *,
        adapter: str,
        kind: str,
        status: str,
        taken_at: datetime | date | None,
        inputs: list[Path],
        measurements: dict[str, Any] | None = None,
        artifacts: list[dict[str, Any]] | None = None,
        extra: dict[str, Any] | None = None,
        source_hashes: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        rid = str(req.get("id"))
        digest = hashlib.sha256()
        for path in inputs:
            digest.update(self.sha(path).encode())
        fingerprint = source_fingerprint(self.manifest, req, self.ctx.policy)
        stale_reason = self._stale_reason(req, taken_at, source_hashes)
        if stale_reason:
            fingerprint = TAKEN_BEFORE_CHANGE
            self.note(f"{rid}: {stale_reason}; recorded as stale")
        # A full timestamp when the input has one, so a run on the same day as
        # a hand-written record (date only) still counts as the newer record.
        if isinstance(taken_at, datetime):
            recorded_at = taken_at.astimezone(timezone.utc).isoformat(timespec="seconds")
        else:
            recorded_at = (taken_at or self.ctx.today or datetime.now(timezone.utc).date()).isoformat()
        ev: dict[str, Any] = {
            "id": f"{rid}.local.{adapter}.{digest.hexdigest()[:12]}",
            "requirement": rid,
            "kind": kind,
            "status": status,
            "recordedAt": recorded_at,
            "recordedBy": self.recorded_by,
            "ingestedBy": "hero_evidence_gate.py local",
            "sourceFingerprint": fingerprint,
            "requirementHash": requirement_hash(self.manifest, req, self.ctx.policy),
            "artifacts": artifacts or [],
            "measurements": measurements or {},
        }
        ev.update(extra or {})
        self.result.evidence.append(ev)
        return ev

    def _stale_reason(
        self,
        req: dict[str, Any],
        taken_at: datetime | date | None,
        source_hashes: dict[str, str] | None,
    ) -> str:
        if source_hashes:
            for sid, digest in source_hashes.items():
                src = self.manifest.sources.get(sid)
                if src is not None and src.get("sha256") != digest:
                    return f"the input was made from a different {sid} than the one pinned now"
            return ""
        newest = self.newest_source_change(req)
        if newest is None or taken_at is None:
            return ""
        if isinstance(taken_at, datetime):
            stamp = taken_at if taken_at.tzinfo else taken_at.replace(tzinfo=timezone.utc)
            if stamp < newest:
                return f"the input ({stamp.isoformat(timespec='seconds')}) is older than its sources ({newest.isoformat(timespec='seconds')})"
        elif taken_at < newest.date():
            return f"the input ({taken_at.isoformat()}) is older than its sources ({newest.date().isoformat()})"
        return ""

    # -- sources ------------------------------------------------------------
    def hash_sources(self, pin: bool) -> bool:
        """Hash every external source found under the asset root (or listed in
        asset_hashes.json). Returns True when the manifest data changed."""
        listed: dict[str, str] = {}
        hashes_file = self.inbox / "asset_hashes.json"
        if hashes_file.is_file():
            self.result.inputs.append(self.rel(hashes_file))
            data = load_json(hashes_file)
            files = data.get("files") if isinstance(data, dict) else None
            if isinstance(files, dict):
                listed = {str(k).replace("\\", "/"): str(v).lower() for k, v in files.items()}
            else:
                self.note("asset_hashes.json has no files object; ignored")
        changed = False
        bump = False
        for sid, src in self.manifest.sources.items():
            if src.get("location", "repo") != "external":
                continue
            raw = str(src.get("path", "")).replace("\\", "/")
            located = self.ctx.locate(raw, "external")
            if located is not None and located.is_file():
                actual = self.sha(located)
            elif is_sha256(listed.get(raw)):
                actual = listed[raw]
            else:
                if is_placeholder_source(src):
                    self.note(f"source {sid} ({raw}) is not on this PC and has a placeholder hash")
                continue
            if actual == src.get("sha256") and not src.get("placeholder"):
                continue
            if not pin:
                if is_placeholder_source(src):
                    self.note(f"source {sid} found; rerun with --pin to record its real hash")
                else:
                    self.note(f"source {sid} differs from its pinned hash; rerun with --pin after bumping version")
                continue
            if not is_placeholder_source(src):
                bump = True
            src["sha256"] = actual
            src.pop("placeholder", None)
            self.result.pinned[sid] = actual
            changed = True
        if bump:
            self.manifest.data["version"] = int(self.manifest.data.get("version") or 0) + 1
            self.note(f"a pinned source changed: version is now {self.manifest.data['version']}")
        return changed

    # -- adapters -----------------------------------------------------------
    def run(self) -> None:
        for req in self.manifest.requirements:
            hints = req.get("ingest")
            if req.get("kind") == "human_acceptance" and not hints:
                hints = {"from": "decision"}
            # One hint, or a list when a requirement accepts more than one
            # producer (a Game Forge route report or a PlayMode run).
            for hint in hints if isinstance(hints, list) else [hints]:
                if not isinstance(hint, dict):
                    continue
                adapter = hint.get("from")
                handler = getattr(self, f"_ingest_{adapter}", None)
                if adapter not in ADAPTERS or handler is None:
                    self.note(f"{req.get('id')}: unknown ingest adapter {adapter!r}")
                    continue
                handler(req, hint)

    def _unity(self, req: dict[str, Any], hint: dict[str, Any], mode: str) -> None:
        """mode: editmode, playmode, or any (the newest run of either that holds
        matching tests; the record's kind says which mode it was)."""
        modes = ("editmode", "playmode") if mode == "any" else (mode,)
        candidates = [p for p in self.files("unity", "*.xml") if _test_mode(p) in modes]
        if not candidates:
            return
        # Newest run that holds matching tests: movement and combat may be
        # separate runs, and an older run never hides a newer one.
        earliest = datetime.min.replace(tzinfo=timezone.utc)
        candidates.sort(key=lambda p: (_run_time(p) or earliest, p.name), reverse=True)
        path, run, cases = None, None, []
        for candidate in candidates:
            try:
                parsed = parse_nunit(candidate)
            except (ET.ParseError, HeroEvidenceError) as exc:
                self.note(f"{req.get('id')}: {self.rel(candidate)} unreadable: {exc}")
                continue
            matching = [c for c in parsed["cases"] if _matches(c, hint)]
            if matching:
                path, run, cases = candidate, parsed, matching
                break
        if path is None or run is None:
            self.note(f"{req.get('id')}: no {'EditMode or PlayMode' if mode == 'any' else mode} tests match {_describe(hint)}")
            return
        found_mode = mode if mode != "any" else (_test_mode(path) or "editmode")
        kind = f"unity_{found_mode}_tests"
        failed = sum(1 for c in cases if c["result"] == "Failed")
        passed = sum(1 for c in cases if c["result"] == "Passed")
        measurements: dict[str, Any] = {
            "total": passed + failed,
            "passed": passed,
            "failed": failed,
            "skipped": len(cases) - passed - failed,
        }
        if nonempty(hint.get("suite")):
            measurements["suite"] = hint["suite"]
        for case in cases:
            for name, value in case["measurements"].items():
                _put(measurements, name, value)
        status = "pass" if failed == 0 and passed > 0 else "fail"
        self.record(
            req,
            adapter=f"unity_{mode}" if mode != "any" else "unity_tests",
            kind=kind,
            status=status,
            taken_at=run["started"],
            inputs=[path],
            measurements=measurements,
            artifacts=[self.artifact("results_xml", path)],
            extra={"tool": f"Unity Test Runner ({run['testmode'] or found_mode})", "unityVersion": run["unityVersion"]},
        )

    def _ingest_unity_editmode(self, req: dict[str, Any], hint: dict[str, Any]) -> None:
        self._unity(req, hint, "editmode")

    def _ingest_unity_playmode(self, req: dict[str, Any], hint: dict[str, Any]) -> None:
        self._unity(req, hint, "playmode")

    def _ingest_unity_tests(self, req: dict[str, Any], hint: dict[str, Any]) -> None:
        self._unity(req, hint, "any")

    def _ingest_blender_export(self, req: dict[str, Any], hint: dict[str, Any]) -> None:
        source_id = str(hint.get("source") or "")
        source = self.manifest.sources.get(source_id)
        if source is None:
            self.note(f"{req.get('id')}: ingest source {source_id!r} is not a declared source")
            return
        reports = []
        for path in self.files("blender", "*.json"):
            data = load_json(path)
            if not isinstance(data, dict) or data.get("schema") != BLENDER_SCHEMA:
                continue
            exported = (data.get("file") or {}).get("path", "")
            if str(exported).replace("\\", "/") != str(source.get("path", "")).replace("\\", "/"):
                continue
            problems = [p for p in blender_report.validate_report(data) if not p.startswith("file.sha256")]
            if problems:
                # A report that breaks the contract is not evidence; say why and move on.
                self.note(f"{req.get('id')}: {self.rel(path)} ignored: {'; '.join(problems)}")
                continue
            reports.append((path, data))
        if not reports:
            return
        path, data = max(reports, key=lambda item: (str(item[1].get("exportedAt", "")), item[0].name))
        file_sha = (data.get("file") or {}).get("sha256")
        if not is_sha256(file_sha):
            self.note(f"{req.get('id')}: {self.rel(path)} has no file.sha256; ignored")
            return
        measured = data.get("measurements") if isinstance(data.get("measurements"), dict) else {}
        measured = json.loads(json.dumps(measured))  # private copy
        gaps = data.get("incomplete") if isinstance(data.get("incomplete"), dict) else {}
        for key in blender_report.strip_incomplete(measured, gaps):
            self.note(f"{req.get('id')}: {key} is both measured and incomplete in {self.rel(path)}; treated as not measured")
        needed = _needed_measurements(req)
        relevant = {k: str(v) for k, v in gaps.items() if not needed or any(k == n or k.startswith(n + ".") or n.startswith(k + ".") for n in needed)}
        for key, reason in sorted(relevant.items()):
            self.note(f"{req.get('id')}: export report leaves {key} incomplete: {reason}")
        wanted = hint.get("measurements")
        if isinstance(wanted, list):
            picked: dict[str, Any] = {}
            for name in wanted:
                found, value = _lookup(measured, str(name))
                if found:
                    _put(picked, str(name), value)
            measured = picked
        self.record(
            req,
            adapter="blender_export",
            kind="blender_export_report",
            status="pass",
            taken_at=_parse_time(data.get("exportedAt")),
            inputs=[path],
            measurements=measured,
            artifacts=[self.artifact("export_report", path)],
            extra={"tool": str(data.get("tool") or "blender"), **({"incomplete": relevant} if relevant else {})},
            source_hashes={source_id: str(file_sha)},
        )

    def _ingest_forge_route(self, req: dict[str, Any], hint: dict[str, Any]) -> None:
        """A Game Forge V2 route report (forge/*.json): one area's numbers,
        tied to the route card and scene it measured."""
        rid = str(req.get("id"))
        area = str(hint.get("area") or "")
        card_sid = str(hint.get("routeCardSource") or "route_card")
        scene_sid = str(hint.get("sceneSource") or "scene")
        missing = [sid for sid in (card_sid, scene_sid) if sid not in self.manifest.sources]
        if missing:
            self.note(f"{rid}: forge_route needs declared sources {', '.join(missing)}")
            return
        library_path = self.ctx.root / forge_report.LIBRARY_PATH
        if not library_path.is_file():
            self.note(f"{rid}: {forge_report.LIBRARY_PATH.as_posix()} is missing; Game Forge reports cannot be read")
            return
        library = load_json(library_path)
        if area not in forge_report.library_areas(library):
            self.note(f"{rid}: ingest area {area!r} is not in {forge_report.LIBRARY_PATH.as_posix()}")
            return

        def same(path: Any, sid: str) -> bool:
            return str(path or "").replace("\\", "/") == str(self.manifest.sources[sid].get("path", "")).replace("\\", "/")

        usable = []
        for path in self.files("forge", "*.json"):
            data = load_json(path)
            if not isinstance(data, dict) or data.get("schema") != forge_report.SCHEMA:
                continue
            if data.get("assetId") != self.manifest.asset_id:
                continue
            problems = forge_report.validate_report(data, library)
            if problems:
                self.note(f"{rid}: {self.rel(path)} ignored: {'; '.join(problems)}")
                continue
            card, scene = data["routeCard"], data["scene"]
            if not same(card.get("path"), card_sid) or not same(scene.get("path"), scene_sid):
                self.note(f"{rid}: {self.rel(path)} measured {card.get('path')} in {scene.get('path')}, not this level's route card and scene; ignored")
                continue
            usable.append((path, data))
        if not usable:
            return
        # The newest run speaks for the area, even when it measured less: an
        # older run never covers for a newer one that could not measure.
        path, data = max(usable, key=lambda item: (forge_report.parse_time(item[1]["run"]["endedAt"]), item[0].name))
        measured, gaps, notes = forge_report.read_area(data, area, library)
        for text in notes:
            self.note(f"{rid}: {self.rel(path)}: {text}")
        if measured is None:
            return
        for key, reason in sorted(gaps.items()):
            self.note(f"{rid}: Game Forge left {key} incomplete: {reason}")
        block = data["areas"][area]
        producer, run = data["producer"], data["run"]
        extra: dict[str, Any] = {
            "tool": f"{producer['name']} {producer['version']}",
            "frameworkSha256": producer["sha256"],
            "routeCardId": str(data["routeCard"]["id"]),
            "method": str(block["method"]),
            "device": str(run["device"]),
            "forgeCategories": [str(c) for c in block["categories"]],
        }
        if gaps:
            extra["incomplete"] = gaps
        self.record(
            req,
            adapter="forge_route",
            kind="forge_route_report",
            status="pass",
            taken_at=forge_report.parse_time(run["endedAt"]),
            inputs=[path],
            measurements=measured,
            artifacts=[self.artifact("forge_route_report", path)],
            extra=extra,
            source_hashes={card_sid: str(data["routeCard"]["sha256"]), scene_sid: str(data["scene"]["sha256"])},
        )

    def _ingest_reference_plate(self, req: dict[str, Any], hint: dict[str, Any]) -> None:
        plates = []
        for path in self.files("visual", "*.json"):
            data = load_json(path)
            if isinstance(data, dict) and data.get("schemaVersion") == 1 and "reference" in data:
                plates.append((path, data))
        if not plates:
            return
        path, data = max(plates, key=lambda item: (item[0].stat().st_mtime, item[0].name))
        svg = _sibling(path, str(data.get("output", "")))
        if svg is None:
            self.note(f"{req.get('id')}: plate SVG for {self.rel(path)} not found")
            return
        stamp = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
        self.record(
            req,
            adapter="reference_plate",
            kind="reference_plate",
            status="pass",
            taken_at=stamp,
            inputs=[path, svg],
            artifacts=[self.artifact("plate", svg), self.artifact("plate_metadata", path)],
            extra={"notes": "Plate built by tools/reference_plate.py; a person still judges likeness."},
        )

    def _ingest_unity_captures(self, req: dict[str, Any], hint: dict[str, Any]) -> None:
        folder = str(hint.get("dir") or "visual/captures")
        pngs = self.files(folder, "*.png")
        if not pngs:
            return
        newest = max(datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc) for p in pngs)
        self.record(
            req,
            adapter="unity_captures",
            kind="unity_capture",
            status="pass",
            taken_at=newest,
            inputs=pngs,
            artifacts=[self.artifact(p.stem, p) for p in pngs],
        )

    def _ingest_quest_perf(self, req: dict[str, Any], hint: dict[str, Any]) -> None:
        capture = str(hint.get("capture") or "")
        chosen = None
        for path in self.files("quest", "*.csv"):
            meta_path = path.with_suffix(".json")
            meta = load_json(meta_path) if meta_path.is_file() else {}
            if not isinstance(meta, dict):
                meta = {}
            name = str(meta.get("capture") or path.stem)
            if capture and name != capture:
                continue
            if meta_path.is_file():
                self.files("quest", meta_path.name)
            chosen = (path, meta_path if meta_path.is_file() else None, meta)
        if chosen is None:
            return
        path, meta_path, meta = chosen
        refresh = meta.get("refreshHz")
        if not isinstance(refresh, (int, float)):
            self.note(f"{req.get('id')}: {self.rel(path)} needs refreshHz in its .json; ignored")
            return
        try:
            stats = frame_stats(read_frame_times(path), float(refresh))
        except FrameTimingError as exc:
            self.note(f"{req.get('id')}: {self.rel(path)} refused: {exc}")
            return
        measurements: dict[str, Any] = {"frameTiming": stats}
        for key, value in (meta.get("measurements") or {}).items():
            measurements.setdefault(str(key), value)
        artifacts = [self.artifact("frame_times", path)]
        inputs = [path]
        if meta_path is not None:
            artifacts.append(self.artifact("capture_metadata", meta_path))
            inputs.append(meta_path)
        hashes = meta.get("sourceSha256") if isinstance(meta.get("sourceSha256"), dict) else None
        self.record(
            req,
            adapter="quest_perf",
            kind="device_perf_capture",
            status="pass",
            taken_at=_parse_time(meta.get("capturedAt")) or parse_day(meta.get("capturedAt")),
            inputs=inputs,
            measurements=measurements,
            artifacts=artifacts,
            extra={"device": str(meta.get("device") or ""), "build": str(meta.get("build") or "")},
            source_hashes=hashes,
        )

    def _ingest_decision(self, req: dict[str, Any], hint: dict[str, Any]) -> None:
        aspect = (req.get("params") or {}).get("aspect")
        matches = []
        for path in self.files("decisions", "*.json"):
            data = load_json(path)
            if not isinstance(data, dict) or data.get("schema") != DECISION_SCHEMA:
                continue
            if data.get("requirement") == req.get("id") or (
                not data.get("requirement") and nonempty(aspect) and data.get("aspect") == aspect
            ):
                matches.append((path, data))
        for path, data in matches:
            verdict = str(data.get("verdict") or "").lower()
            status = {"accept": "pass", "accepted": "pass", "reject": "rejected", "rejected": "rejected",
                      "pending": "pending"}.get(verdict)
            if status is None:
                self.note(f"{req.get('id')}: {self.rel(path)} verdict must be accept, reject or pending")
                continue
            artifacts = [self.artifact("decision", path)]
            for looked in data.get("lookedAt") or []:
                located = self.ctx.locate(str(looked), "external")
                if located is not None and located.is_file():
                    artifacts.append(self.artifact("looked_at", located))
            hashes = data.get("sourceSha256") if isinstance(data.get("sourceSha256"), dict) else None
            self.record(
                req,
                adapter="decision",
                kind="human_verdict",
                status=status,
                taken_at=_parse_time(data.get("decidedAt")) or parse_day(data.get("decidedAt")),
                inputs=[path],
                artifacts=artifacts,
                extra={
                    "reviewer": str(data.get("reviewer") or ""),
                    "aspect": str(data.get("aspect") or aspect or ""),
                    "statement": str(data.get("statement") or ""),
                    "device": str(data.get("device") or ""),
                    "build": str(data.get("build") or ""),
                },
                source_hashes=hashes,
            )


def ingest(
    manifest_path: Path,
    ctx: Context,
    *,
    inbox: Path | None = None,
    pin: bool = False,
    recorded_by: str = "local-ingest",
    source_paths: dict[str, str] | None = None,
) -> tuple[Manifest, IngestResult, bool]:
    """Read the inbox for one manifest. Returns the manifest (with any pinned
    hashes applied in memory), the ingestion result, and whether pinning
    changed the manifest data (the caller writes it back)."""
    if ctx.asset_root is None:
        raise HeroEvidenceError("local ingestion needs --asset-root (the folder that holds the asset files).")
    manifest, _ = load_manifest(manifest_path, ctx)
    assert manifest is not None
    overridden = apply_source_paths(manifest, source_paths or {}, ctx.asset_root)
    folder = (inbox or (ctx.asset_root / DEFAULT_INBOX / manifest.asset_id)).resolve()
    try:
        folder.relative_to(ctx.asset_root.resolve())
    except ValueError as exc:
        raise HeroEvidenceError(f"inbox {folder} must be inside the asset root {ctx.asset_root}.") from exc
    if _inside(folder, ctx.root) and not _git_ignored(folder, ctx.root):
        raise HeroEvidenceError(
            f"inbox {folder} is inside the repository and git does not ignore it; keep evidence inputs "
            "outside the repository, or in an ignored folder such as Builds/, so proprietary files are "
            "never committed."
        )
    if not folder.is_dir():
        raise HeroEvidenceError(f"inbox {folder} does not exist.")
    run = _Run(manifest, ctx, folder, recorded_by)
    for sid in overridden:
        run.note(f"source {sid} path set for this run: {manifest.sources[sid].get('path')}")
    changed = run.hash_sources(pin)
    if changed:
        # Fingerprints must be computed against the pinned hashes.
        manifest.sources = {str(s.get("id")): s for s in manifest.data.get("sources", []) if isinstance(s, dict)}
    run.run()
    return manifest, run.result, changed


def apply_source_paths(manifest: Manifest, source_paths: dict[str, str], asset_root: Path | None = None) -> list[str]:
    """Point sources at the files on this PC for one run (--source-path ID=PATH).
    Paths are relative to the asset root, forward or back slashes; a full path
    is accepted only when it lies inside the asset root, and is stored relative.
    The new path is written to the manifest only together with --pin, as a
    pinned hash."""
    changed: list[str] = []
    for sid, raw in source_paths.items():
        src = manifest.sources.get(sid)
        if src is None:
            raise HeroEvidenceError(f"--source-path {sid}: the manifest has no source {sid} "
                                    f"(sources: {', '.join(sorted(manifest.sources))}).")
        text = str(raw).replace("\\", "/").strip()
        if text and (text.startswith("/") or re.match(r"^[A-Za-z]:", text)):
            inside = None
            if asset_root is not None:
                try:
                    inside = Path(str(raw)).resolve().relative_to(asset_root.resolve()).as_posix()
                except (ValueError, OSError):
                    inside = None
            if not inside:
                raise HeroEvidenceError(
                    f"--source-path {sid}: {raw!r} is outside the asset root {asset_root}; copy the file "
                    "under the asset root (for example art_intake/<asset>/) and give that path.")
            text = inside
        if not text or ".." in text.split("/"):
            raise HeroEvidenceError(f"--source-path {sid}: give a path relative to the asset root, not {raw!r}.")
        if src.get("path") != text:
            src["path"] = text
            changed.append(sid)
    return changed


def write_manifest(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# NUnit 3 XML (Unity Test Runner)


def parse_nunit(path: Path) -> dict[str, Any]:
    root = ET.parse(path).getroot()
    if root.tag != "test-run":
        raise HeroEvidenceError("not an NUnit 3 test-run file")
    cases: list[dict[str, Any]] = []

    def walk(node: ET.Element, inherited: list[str]) -> None:
        categories = inherited + _properties(node, "Category")
        for child in node:
            if child.tag == "test-suite":
                walk(child, categories)
            elif child.tag == "test-case":
                props = _all_properties(child)
                cases.append(
                    {
                        "fullname": child.get("fullname") or child.get("name") or "",
                        "result": child.get("result") or "",
                        "categories": categories + [v for k, v in props if k == "Category"],
                        "measurements": {
                            k[len("hero."):]: _number(v) for k, v in props if k.startswith("hero.")
                        },
                    }
                )

    walk(root, [])
    return {
        "testmode": (root.get("testmode") or "").lower(),
        "unityVersion": root.get("engine-version") or "",
        "started": _parse_time(root.get("start-time")),
        "cases": cases,
    }


def _properties(node: ET.Element, name: str) -> list[str]:
    return [v for k, v in _all_properties(node) if k == name]


def _all_properties(node: ET.Element) -> list[tuple[str, str]]:
    props = node.find("properties")
    if props is None:
        return []
    return [(p.get("name") or "", p.get("value") or "") for p in props.findall("property")]


def _test_mode(path: Path) -> str:
    try:
        for _, element in ET.iterparse(path, events=("start",)):
            mode = (element.get("testmode") or "").lower()
            if mode in ("editmode", "playmode"):
                return mode
            break
    except ET.ParseError:
        return ""
    name = path.name.lower()
    return "playmode" if name.startswith("playmode") else "editmode" if name.startswith("editmode") else ""


def _run_time(path: Path) -> datetime | None:
    try:
        for _, element in ET.iterparse(path, events=("start",)):
            return _parse_time(element.get("start-time"))
    except ET.ParseError:
        return None
    return None


def _matches(case: dict[str, Any], hint: dict[str, Any]) -> bool:
    categories = hint.get("categories")
    prefixes = hint.get("fullnamePrefix")
    if isinstance(prefixes, str):
        prefixes = [prefixes]
    if categories and not set(categories) & set(case["categories"]):
        return False
    if prefixes and not any(case["fullname"].startswith(p) for p in prefixes):
        return False
    return True


def _describe(hint: dict[str, Any]) -> str:
    parts = []
    if hint.get("categories"):
        parts.append(f"categories {', '.join(hint['categories'])}")
    if hint.get("fullnamePrefix"):
        parts.append(f"names starting {hint['fullnamePrefix']}")
    return " and ".join(parts) or "any test"


# ---------------------------------------------------------------------------
# Small helpers


def _number(text: str) -> Any:
    """A test property value: JSON list/object, bool, int, float, else text."""
    stripped = text.strip()
    if stripped[:1] in ("[", "{"):
        try:
            return json.loads(stripped)
        except ValueError:
            return text
    lowered = stripped.lower()
    if lowered in ("true", "false"):
        return lowered == "true"
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        return text


def _needed_measurements(req: dict[str, Any]) -> list[str]:
    """Measurement names a requirement reads, for reporting what an export left incomplete."""
    params = req.get("params") if isinstance(req.get("params"), dict) else {}
    kind = req.get("kind")
    if kind == "metrics":
        return [str(c.get("metric")) for c in params.get("checks") or [] if isinstance(c, dict) and c.get("metric")]
    if kind == "sockets":
        return ["sockets", "reachMeters", "rayReachMeters"]
    if kind in ("clip_set", "clip_roles"):
        return ["clips"]
    if kind == "socket_roles":
        return ["sockets", "boneNames"]
    return []


def _lookup(tree: Any, dotted: str) -> tuple[bool, Any]:
    if isinstance(tree, dict) and dotted in tree:
        return True, tree[dotted]
    node = tree
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return False, None
        node = node[part]
    return True, node


def _put(tree: dict[str, Any], dotted: str, value: Any) -> None:
    parts = dotted.split(".")
    node = tree
    for part in parts[:-1]:
        nxt = node.get(part)
        if not isinstance(nxt, dict):
            nxt = {}
            node[part] = nxt
        node = nxt
    node[parts[-1]] = value


def _parse_time(raw: Any) -> datetime | None:
    if not nonempty(raw) or len(str(raw).strip()) <= 10:
        return None
    try:
        stamp = datetime.fromisoformat(str(raw).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return stamp if stamp.tzinfo else stamp.replace(tzinfo=timezone.utc)


def _sibling(metadata: Path, output: str) -> Path | None:
    if not output:
        return None
    candidates = [Path(output), metadata.parent / Path(output.replace("\\", "/")).name]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def _git_ignored(path: Path, root: Path) -> bool:
    """True when git, run in the repository, says the path is ignored (Builds/ is)."""
    try:
        rel = path.resolve().relative_to(root.resolve()).as_posix()
        done = subprocess.run(["git", "-C", str(root), "check-ignore", "-q", "--", rel + "/"],
                              capture_output=True, timeout=30)
    except (ValueError, OSError, subprocess.SubprocessError):
        return False
    return done.returncode == 0


def _inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True
