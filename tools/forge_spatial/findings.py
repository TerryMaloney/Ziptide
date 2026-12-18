"""Shared finding record for every Forge V2 spatial check.

A finding never claims more than its input can prove. Each one carries the evidence tier of the
measurement it came from (see tools/forge_provenance/tiers.py): a check run on the hand-built
fixtures here is ``simulated``; the same check run on a Unity editor export is ``editor_execution``.
Neither is ever promoted to rendered, APK, headset or human-visual evidence by passing.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Sequence

SEVERITIES = ("critical", "major", "minor", "info")


@dataclass
class Finding:
    check: str
    severity: str
    subject: str
    message: str
    at: Optional[Sequence[float]] = None
    metric: Optional[float] = None
    limit: Optional[float] = None
    signature: str = ""
    details: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.severity not in SEVERITIES:
            raise ValueError("unknown severity " + self.severity)
        if not self.signature:
            self.signature = self.check

    def to_json(self) -> Dict[str, Any]:
        d = asdict(self)
        if d["at"] is not None:
            d["at"] = [round(float(x), 3) for x in d["at"]]
        for k in ("metric", "limit"):
            if d[k] is not None:
                d[k] = round(float(d[k]), 4)
        return d


@dataclass
class Report:
    suite: str
    subject: str
    evidence_tier: str
    provenance: Dict[str, Any]
    findings: List[Finding] = field(default_factory=list)
    measurements: Dict[str, Any] = field(default_factory=dict)

    @property
    def blocking(self) -> List[Finding]:
        return [f for f in self.findings if f.severity in ("critical", "major")]

    @property
    def status(self) -> str:
        return "fail" if self.blocking else "pass"

    def to_json(self) -> Dict[str, Any]:
        return {
            "suite": self.suite,
            "subject": self.subject,
            "status": self.status,
            "evidence_tier": self.evidence_tier,
            # A spatial pass is a statement about measured geometry only. It never stands in for
            # rendered, packaged, headset or human visual acceptance.
            "claims_not_covered": [
                "rendered_evidence", "packaged_apk_evidence", "real_headset_evidence",
                "human_visual_acceptance",
            ],
            "provenance": self.provenance,
            "measurements": self.measurements,
            "findings": [f.to_json() for f in self.findings],
        }
