"""Evidence tiers and the rule that no check speaks above its tier.

A piece of evidence names the claims it covers and the tier it was gathered at. A claim is
satisfied only by evidence that (1) names it, (2) is at or above the claim's required tier,
(3) passed, and (4) comes from the build or source under test. Nothing is inferred: a test that
passes at editor_execution says nothing about how a thing looks on the headset, however related.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

TIERS = ("static", "simulated", "editor_execution", "rendered", "packaged_apk", "real_headset", "human_visual")
RANK = {t: i for i, t in enumerate(TIERS)}
# From this tier up the evidence was taken from a built player, so the APK hash must match.
BUILD_TIERS = {"packaged_apk", "real_headset", "human_visual"}

MATCH = "match"
MATCH_LOCAL = "match_local_dirty"
STALE = "stale"
BUILD_MISMATCH = "build_mismatch"
UNVERIFIABLE = "unverifiable"


def tier_rank(tier: str) -> int:
    if tier not in RANK:
        raise ValueError(f"unknown tier {tier!r}; tiers are {', '.join(TIERS)}")
    return RANK[tier]


@dataclass
class Target:
    """The source and build a verdict is about."""
    content_fingerprint: str = ""
    build_sha256: str = ""


@dataclass
class Evidence:
    tier: str
    claims: list[str]
    passed: bool
    content_fingerprint: str = ""
    worktree_dirty: bool | None = None
    build_sha256: str = ""
    location: str = ""
    note: str = ""

    @classmethod
    def from_json(cls, d: dict[str, Any]) -> "Evidence":
        if type(d.get("passed")) is not bool:
            raise ValueError("passed must be a JSON boolean")
        if d.get("worktree_dirty") is not None and type(d["worktree_dirty"]) is not bool:
            raise ValueError("worktree_dirty must be a JSON boolean or null")
        return cls(tier=d["tier"], claims=list(d.get("claims", [])), passed=d["passed"],
                   content_fingerprint=d.get("content_fingerprint", ""), worktree_dirty=d.get("worktree_dirty"),
                   build_sha256=d.get("build_sha256", ""), location=d.get("location", ""), note=d.get("note", ""))


def provenance(ev: Evidence, target: Target) -> tuple[str, str]:
    if ev.tier in BUILD_TIERS:
        if not target.build_sha256:
            return UNVERIFIABLE, "no reference APK hash for this claim"
        if not ev.build_sha256:
            return UNVERIFIABLE, f"{ev.tier} evidence without a build hash"
        if target.build_sha256 and ev.build_sha256.lower() != target.build_sha256.lower():
            return BUILD_MISMATCH, f"evidence from build {ev.build_sha256[:12]}, target is {target.build_sha256[:12]}"
    elif not target.content_fingerprint:
        return UNVERIFIABLE, "no reference source fingerprint for this claim"
    if not ev.content_fingerprint:
        if ev.tier in BUILD_TIERS and target.build_sha256:
            # The APK hash pins the build; the source behind it is still unknown.
            return MATCH_LOCAL, "build hash matches but the source fingerprint was not recorded"
        return UNVERIFIABLE, "no content fingerprint"
    if target.content_fingerprint and ev.content_fingerprint != target.content_fingerprint:
        return STALE, f"evidence from source {ev.content_fingerprint[:12]}, target is {target.content_fingerprint[:12]}"
    if ev.worktree_dirty is None:
        return UNVERIFIABLE, "worktree_dirty not recorded"
    if ev.worktree_dirty:
        return MATCH_LOCAL, "source matches but was uncommitted; reproducible only from that machine"
    return MATCH, "same source" + (" and build" if ev.tier in BUILD_TIERS else "")


@dataclass
class ClaimVerdict:
    claim: str
    required_tier: str
    state: str                 # verified, verified_local, insufficient_tier, failed, stale, unverified
    best_tier: str = ""
    why: list[str] = field(default_factory=list)


def judge_claim(claim: str, required_tier: str, evidence: list[Evidence], target: Target) -> ClaimVerdict:
    """A failure from the same source and build outweighs any pass: flaky is failed."""
    need = tier_rank(required_tier)
    v = ClaimVerdict(claim, required_tier, "unverified")
    relevant = [e for e in evidence if claim in e.claims]
    if not relevant:
        v.why.append("no evidence names this claim")
        return v
    usable: list[tuple[Evidence, str, str]] = []
    rejected_for_provenance = False
    for e in relevant:
        state, why = provenance(e, target)
        if state in (STALE, BUILD_MISMATCH, UNVERIFIABLE):
            v.why.append(f"{e.tier}: {why}")
            rejected_for_provenance = rejected_for_provenance or state != UNVERIFIABLE
            continue
        usable.append((e, state, why))
    failed = [e for e, _, _ in usable if not e.passed]
    if failed:
        v.state, v.best_tier = "failed", failed[0].tier
        v.why.extend(f"{e.tier}: failed ({e.location or 'no location'})" for e in failed)
        return v
    high = [(e, s, w) for e, s, w in usable if tier_rank(e.tier) >= need]
    for e, s, w in sorted(high, key=lambda t: t[1] != MATCH):
        v.state = "verified" if s == MATCH else "verified_local"
        v.best_tier = e.tier
        v.why.append(f"{e.tier}: {w}")
        return v
    if usable:
        best = max(usable, key=lambda t: tier_rank(t[0].tier))[0]
        v.state, v.best_tier = "insufficient_tier", best.tier
        v.why.append(f"{best.tier} passed, but the claim needs {required_tier}")
    elif rejected_for_provenance:
        v.state = "stale"
    return v
