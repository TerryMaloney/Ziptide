"""Morphology profiles and semantic roles: the socket_roles and clip_roles kinds.

A creature's contract names *roles* (head_look, foot_l, attack_windup), not
file names. The morphology profiles in docs/project_art_plan/hero_morphology.json
say which roles a body plan needs (a biped needs two feet, not four), and the
requirement adds the roles its gameplay needs (an enemy's attacks).

Each role is matched against the names measured on the export, in this order:

1. An *approved alias* in the manifest's ``semanticMap`` (approvedBy a named
   human reviewer). Its names must be on the export; if not, the role is absent.
2. The *canonical* name: equal after normalisation ("ANCHOR_HeadLook" is
   head_look; "Foot.L" is foot_l), or, for roles with matchPrefix, a name that
   starts with the role's stem ("WeakpointDorsal" is a weak_point).
3. A *naming mismatch*: a proposed (unapproved) alias, or a name made of one of
   the role's synonyms ("AimAnticipation" looks like attack_windup). It never
   counts by itself: the requirement is INSUFFICIENT until a person approves
   the alias or the export is renamed.
4. *Absent*: nothing matches. A required absent role FAILS the requirement.

So a naming mismatch reads as "cannot prove this yet" and a missing animation
reads as a failure, and the two are never confused.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .core import (
    HASH_EXTRAS,
    MANIFEST_CHECKS,
    Context,
    Finding,
    Insufficient,
    Manifest,
    Policy,
    nonempty,
    register_validator,
)

SEMANTIC_KINDS = {"socket_roles": "sockets", "clip_roles": "clips"}
ALIAS_STATUSES = ("approved", "proposed")

CANONICAL = "canonical"
ALIAS = "alias"
MISMATCH = "mismatch"
ABSENT = "absent"


# ---------------------------------------------------------------------------
# Names


@dataclass(frozen=True)
class Name:
    raw: str
    cls: str  # marker class (anchor, collider), "bone", or "" for clips
    tokens: tuple[str, ...]
    side: str

    @property
    def base(self) -> str:
        return "".join(self.tokens)


def _tokens(text: str) -> list[str]:
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    spaced = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", spaced)
    spaced = re.sub(r"([A-Za-z])([0-9])", r"\1 \2", spaced)
    return [t.lower() for t in re.split(r"[^A-Za-z0-9]+", spaced) if t]


def naming(policy: Policy) -> dict[str, Any]:
    return policy.morphology.get("naming") or {}


def parse_name(raw: str, policy: Policy, *, kind: str = "marker") -> Name:
    """kind: marker (empties; class from prefix, default anchor), bone, or clip."""
    text = re.split(r"[:|]", str(raw))[-1]
    cls = {"bone": "bone", "clip": ""}.get(kind, "anchor")
    if kind == "marker":
        found = False
        for name, info in (naming(policy).get("markerClasses") or {}).items():
            for prefix in sorted((str(p) for p in info.get("prefixes") or []), key=len, reverse=True):
                if prefix and text.lower().startswith(prefix.lower()):
                    text, cls, found = text[len(prefix):], str(name), True
                    break
            if found:
                break
    sides = naming(policy).get("sideTokens") or {"l": "l", "left": "l", "r": "r", "right": "r"}
    tokens, side = [], ""
    for token in _tokens(text):
        if token in sides:
            side = str(sides[token])
        else:
            tokens.append(token)
    return Name(str(raw), cls, tuple(tokens), side)


def _role_name(role: str) -> Name:
    tokens, side = [], ""
    for token in _tokens(role):
        if token in ("l", "r"):
            side = token
        else:
            tokens.append(token)
    return Name(role, "", tuple(tokens), side)


# ---------------------------------------------------------------------------
# Contract


def vocabulary(policy: Policy, what: str) -> dict[str, dict[str, Any]]:
    key = "socketRoles" if what == "sockets" else "clipRoles"
    table = policy.morphology.get(key)
    return table if isinstance(table, dict) else {}


def profiles(policy: Policy) -> dict[str, dict[str, Any]]:
    table = policy.morphology.get("profiles")
    return table if isinstance(table, dict) else {}


def morphology_of(manifest: Manifest) -> list[str]:
    raw = manifest.data.get("morphology")
    return [str(m) for m in raw] if isinstance(raw, list) else []


@dataclass
class RoleContract:
    what: str  # sockets or clips
    required: list[str] = field(default_factory=list)
    recommended: list[str] = field(default_factory=list)
    min_count: dict[str, int] = field(default_factory=dict)
    looping: list[str] = field(default_factory=list)
    not_applicable: list[str] = field(default_factory=list)
    waived: list[str] = field(default_factory=list)  # dropped by an approved semanticMap waiver
    unknown: list[str] = field(default_factory=list)


def _params(req: dict[str, Any], manifest: Manifest) -> dict[str, Any]:
    resolved = manifest.resolved_params.get(str(req.get("id")))
    if isinstance(resolved, dict):
        return resolved
    params = req.get("params")
    return params if isinstance(params, dict) else {}


def contract(req: dict[str, Any], manifest: Manifest, policy: Policy) -> RoleContract:
    what = SEMANTIC_KINDS.get(str(req.get("kind")), "sockets")
    params = _params(req, manifest)
    out = RoleContract(what)
    vocab = vocabulary(policy, what)
    required: list[str] = []
    recommended: list[str] = []
    if params.get("profileRoles", True):
        for name in morphology_of(manifest):
            profile = profiles(policy).get(name) or {}
            block = profile.get(what) or {}
            required += [str(r) for r in block.get("required") or []]
            recommended += [str(r) for r in block.get("recommended") or []]
            for role, count in (profile.get("minCount") or {}).items():
                if what == "sockets" and isinstance(count, int):
                    out.min_count[str(role)] = max(count, out.min_count.get(str(role), 0))
            out.not_applicable += [str(r) for r in profile.get("notApplicable") or []]
    required += [str(r) for r in params.get("required") or []]
    recommended += [str(r) for r in params.get("recommended") or []]
    # A manifest cannot quietly drop a role its body plan needs: only a
    # semanticMap waiver approved by a named reviewer removes one.
    for role, entry in alias_table(manifest, what).items():
        if isinstance(entry, dict) and entry.get("notApplicable") is True and alias_approved(entry, policy):
            out.waived.append(str(role))
            out.not_applicable.append(str(role))
    for role, count in (params.get("minCount") or {}).items():
        if isinstance(count, int):
            out.min_count[str(role)] = max(count, out.min_count.get(str(role), 0))

    def unique(items: list[str]) -> list[str]:
        seen: list[str] = []
        for item in items:
            if item not in seen:
                seen.append(item)
        return seen

    out.required = unique([r for r in required if r not in out.not_applicable])
    out.recommended = unique([r for r in recommended if r not in out.required and r not in out.not_applicable])
    out.unknown = unique([r for r in required + recommended if r not in vocab])
    if what == "clips":
        looping = [r for r in out.required + out.recommended if (vocab.get(r) or {}).get("loop")]
        out.looping = unique(looping + [str(r) for r in params.get("looping") or []])
    return out


def alias_table(manifest: Manifest, what: str) -> dict[str, dict[str, Any]]:
    table = (manifest.data.get("semanticMap") or {}).get(what)
    return table if isinstance(table, dict) else {}


def alias_names(entry: Any) -> list[str]:
    if not isinstance(entry, dict):
        return []
    names = entry.get("names")
    return [str(n) for n in names] if isinstance(names, list) else []


def alias_approved(entry: Any, policy: Policy) -> bool:
    return (
        isinstance(entry, dict)
        and entry.get("status") == "approved"
        and str(entry.get("approvedBy") or "").lower() in policy.human_reviewers
        and nonempty(entry.get("approvedAt"))
    )


# ---------------------------------------------------------------------------
# Matching


@dataclass
class RoleMatch:
    role: str
    required: bool
    status: str
    names: list[str] = field(default_factory=list)
    note: str = ""


def candidates(measurements: dict[str, Any], what: str, policy: Policy) -> tuple[list[Name], list[str]]:
    """Names on the export, and the measurements that were not there to read."""
    unread: list[str] = []
    if what == "clips":
        clips = measurements.get("clips")
        if clips is None:
            return [], ["clips"]
        rows = clips.items() if isinstance(clips, dict) else enumerate(clips if isinstance(clips, list) else [])
        names = []
        for key, item in rows:
            name = item.get("name", key) if isinstance(item, dict) else item
            if isinstance(name, str) and name:
                names.append(parse_name(name, policy, kind="clip"))
        return names, unread
    names = []
    sockets = measurements.get("sockets")
    if isinstance(sockets, list):
        names += [parse_name(str(s), policy, kind="marker") for s in sockets]
    else:
        unread.append("sockets")
    bones = measurements.get("boneNames")
    if isinstance(bones, list):
        names += [parse_name(str(b), policy, kind="bone") for b in bones]
    else:
        unread.append("boneNames")
    return names, unread


def _class_ok(name: Name, info: dict[str, Any], what: str) -> bool:
    if what == "clips":
        return True
    wanted = str(info.get("class") or "anchor")
    if name.cls == "bone":
        return bool(info.get("allowBone"))
    return name.cls == wanted


def _canonical(name: Name, role: str, info: dict[str, Any]) -> bool:
    target = _role_name(role)
    if target.side and name.side != target.side:
        return False
    if not target.side and name.side and not info.get("matchPrefix"):
        return False
    if info.get("matchPrefix"):
        stem = "".join(_tokens(str(info.get("stem") or role)))
        return name.base.startswith(stem)
    return name.base == target.base


def _synonym(name: Name, role: str, info: dict[str, Any]) -> bool:
    target = _role_name(role)
    if target.side and name.side and name.side != target.side:
        return False
    words = ["".join(_tokens(str(s))) for s in info.get("synonyms") or []] + [target.base]
    return any(w and (w in name.tokens or w == name.base) for w in words)


def match_roles(
    req: dict[str, Any], manifest: Manifest, measurements: dict[str, Any], policy: Policy
) -> tuple[list[RoleMatch], list[str], RoleContract]:
    terms = contract(req, manifest, policy)
    what = terms.what
    vocab = vocabulary(policy, what)
    names, unread = candidates(measurements, what, policy)
    by_raw: dict[str, list[Name]] = {}
    for name in names:
        by_raw.setdefault(name.raw, []).append(name)
    aliases = alias_table(manifest, what)
    rows: list[RoleMatch] = []
    for role in terms.required + terms.recommended:
        info = vocab.get(role) or {}
        required = role in terms.required
        entry = aliases.get(role)
        fitting = [n for n in names if _class_ok(n, info, what)]
        if entry is not None and alias_approved(entry, policy):
            wanted = alias_names(entry)
            present = [w for w in wanted if any(_class_ok(n, info, what) for n in by_raw.get(w, []))]
            missing = [w for w in wanted if w not in present]
            if present and not missing:
                rows.append(RoleMatch(role, required, ALIAS, present, f"approved by {entry.get('approvedBy')}"))
            else:
                rows.append(RoleMatch(role, required, ABSENT, [],
                                      f"approved alias {', '.join(missing)} is not on this export"))
            continue
        canonical = sorted({n.raw for n in fitting if _canonical(n, role, info)})
        if canonical:
            rows.append(RoleMatch(role, required, CANONICAL, canonical))
            continue
        if entry is not None:
            wanted = alias_names(entry)
            present = [w for w in wanted if w in by_raw]
            if present:
                rows.append(RoleMatch(role, required, MISMATCH, present,
                                      f"alias {', '.join(present)} is {entry.get('status') or 'unapproved'}, "
                                      "not approved by a named reviewer"))
                continue
        lookalikes = sorted({n.raw for n in fitting if _synonym(n, role, info)})
        if lookalikes:
            rows.append(RoleMatch(role, required, MISMATCH, lookalikes,
                                  f"{', '.join(lookalikes)} looks like {role} but is not its name"))
            continue
        note = "no name, synonym or alias matches"
        if what == "sockets" and info.get("allowBone") and "boneNames" in unread:
            note += " (bone names were not measured)"
        rows.append(RoleMatch(role, required, ABSENT, [], note))
    return rows, unread, terms


def role_problems(
    req: dict[str, Any], manifest: Manifest, measurements: dict[str, Any], policy: Policy
) -> list[str]:
    rows, unread, terms = match_roles(req, manifest, measurements, policy)
    what = terms.what
    problems: list[str] = []
    if what == "clips" and "clips" in unread:
        return [Insufficient("measurements.clips (the clips found on the asset) is missing")]
    if what == "sockets" and "sockets" in unread:
        return [Insufficient("measurements.sockets (the marker names found on the asset) is missing")]
    if not terms.required:
        problems.append("requirement has no required roles (check morphology and params.required)")
    for row in rows:
        if not row.required:
            continue
        if row.status == ABSENT:
            if "bone names were not measured" in row.note:
                problems.append(Insufficient(f"absent unless a bone carries it: {row.role} ({row.note})"))
            else:
                problems.append(f"absent: {row.role} ({row.note})")
        elif row.status == MISMATCH:
            problems.append(Insufficient(f"naming mismatch: {row.role} ({row.note}); approve an alias "
                                         "in semanticMap or rename it on the export"))
    by_role = {row.role: row for row in rows}
    for role, count in terms.min_count.items():
        row = by_role.get(role)
        if row is not None and row.status in (CANONICAL, ALIAS) and len(row.names) < count:
            problems.append(f"{role}: {len(row.names)} found, needs at least {count}")
    # One name proving two roles is a conflict unless both roles take many names.
    vocab = vocabulary(policy, what)
    owners: dict[str, list[str]] = {}
    for row in rows:
        if row.status in (CANONICAL, ALIAS):
            for name in row.names:
                owners.setdefault(name, []).append(row.role)
    for name, roles in sorted(owners.items()):
        single = [r for r in roles if not (vocab.get(r) or {}).get("multiple")]
        if len(roles) > 1 and len(single) > 1 and any(by_role[r].status == ALIAS for r in roles):
            problems.append(f"{name} is claimed by roles {', '.join(roles)}; one name proves one role")
    if what == "clips":
        params = _params(req, manifest)
        clips = measurements.get("clips")
        table: dict[str, dict[str, Any]] = {}
        rows_in = clips.items() if isinstance(clips, dict) else enumerate(clips if isinstance(clips, list) else [])
        for key, item in rows_in:
            if isinstance(item, dict):
                table[str(item.get("name", key))] = item
        min_frames = params.get("minFrames")
        for row in rows:
            if row.status not in (CANONICAL, ALIAS):
                continue
            for clip in row.names:
                info = table.get(clip, {})
                if row.role in terms.looping:
                    if "loop" not in info:
                        problems.append(Insufficient(f"whether {clip} ({row.role}) loops was not recorded"))
                    elif info.get("loop") is not True and row.required:
                        problems.append(f"{clip} ({row.role}) must loop")
                frames = info.get("frames")
                if isinstance(min_frames, int) and isinstance(frames, int) and frames < min_frames and row.required:
                    problems.append(f"{clip} ({row.role}) is {frames} frames, needs at least {min_frames}")
    return problems


def explain(
    req: dict[str, Any], manifest: Manifest, measurements: dict[str, Any], policy: Policy
) -> list[RoleMatch]:
    return match_roles(req, manifest, measurements, policy)[0]


@register_validator("socket_roles")
def validate_socket_roles(req: dict[str, Any], ev: dict[str, Any], ctx: Context, manifest: Manifest) -> list[str]:
    return role_problems(req, manifest, ev.get("measurements") or {}, ctx.policy)


@register_validator("clip_roles")
def validate_clip_roles(req: dict[str, Any], ev: dict[str, Any], ctx: Context, manifest: Manifest) -> list[str]:
    return role_problems(req, manifest, ev.get("measurements") or {}, ctx.policy)


# ---------------------------------------------------------------------------
# Hash and structure


def _hash_extra(req: dict[str, Any], manifest: Manifest, policy: Policy) -> Any:
    terms = contract(req, manifest, policy)
    vocab = vocabulary(policy, terms.what)
    roles = terms.required + terms.recommended
    aliases = alias_table(manifest, terms.what)
    return {
        "morphology": morphology_of(manifest),
        "required": terms.required,
        "recommended": terms.recommended,
        "minCount": terms.min_count,
        "looping": terms.looping,
        "roles": {r: vocab.get(r) for r in roles},
        "naming": naming(policy),
        "aliases": {r: aliases[r] for r in roles if r in aliases},
        "waived": {r: aliases.get(r) for r in terms.waived},
    }


for _kind in SEMANTIC_KINDS:
    HASH_EXTRAS[_kind] = _hash_extra


def _manifest_findings(manifest: Manifest, ctx: Context) -> list[Finding]:
    policy = ctx.policy
    asset = manifest.asset_id
    found: list[Finding] = []
    semantic = [r for r in manifest.requirements if r.get("kind") in SEMANTIC_KINDS]
    declared = manifest.data.get("morphology")
    if declared is None and not semantic and "semanticMap" not in manifest.data:
        return found
    if not policy.morphology or policy.morphology.get("_missing"):
        missing = policy.morphology.get("_missing") if policy.morphology else ""
        why = f"the policy's morphology file {missing} does not exist" if missing else "the policy names no morphology file"
        return [Finding("error", "MORPHOLOGY_POLICY_MISSING",
                        f"this manifest uses morphology or semantic roles, but {why}.", asset)]
    known = profiles(policy)
    if declared is not None:
        if not isinstance(declared, list) or not declared:
            found.append(Finding("error", "MORPHOLOGY_INVALID", "morphology must be a non-empty list of profile names.", asset))
        else:
            unknown = [str(m) for m in declared if str(m) not in known]
            if unknown:
                found.append(Finding("error", "MORPHOLOGY_UNKNOWN",
                                     f"unknown morphology profiles {', '.join(unknown)} (known: {', '.join(sorted(known))}).", asset))
            bodies = [str(m) for m in declared if (known.get(str(m)) or {}).get("kind") == "body"]
            if len(bodies) != 1:
                found.append(Finding("error", "MORPHOLOGY_BODY_PLAN",
                                     f"morphology needs exactly one body plan, found {len(bodies)} ({', '.join(bodies) or 'none'}).", asset))
            if len(set(map(str, declared))) != len(declared):
                found.append(Finding("error", "MORPHOLOGY_INVALID", "morphology lists a profile twice.", asset))
    for req in semantic:
        rid = str(req.get("id"))
        params = _params(req, manifest)
        if params.get("profileRoles", True) and declared is None:
            found.append(Finding("error", "MORPHOLOGY_REQUIRED",
                                 f"{rid} takes roles from the morphology, but the manifest declares none.", asset, rid))
        terms = contract(req, manifest, policy)
        if terms.unknown:
            found.append(Finding("error", "ROLE_UNKNOWN",
                                 f"{rid} names roles that are not in the vocabulary: {', '.join(terms.unknown)}.", asset, rid))
        listed = [str(r) for r in (params.get("required") or []) + (params.get("recommended") or [])]
        dropped = [r for r in listed if r in terms.not_applicable]
        if dropped:
            found.append(Finding("warning", "ROLE_NOT_APPLICABLE",
                                 f"{rid} asks for {', '.join(dropped)}, which its morphology marks not applicable; ignored.", asset, rid))
    smap = manifest.data.get("semanticMap")
    if smap is not None and not isinstance(smap, dict):
        found.append(Finding("error", "SEMANTIC_MAP_INVALID", "semanticMap must be an object with sockets and/or clips.", asset))
        return found
    for what in ("sockets", "clips"):
        table = (smap or {}).get(what)
        if table is None:
            continue
        if not isinstance(table, dict):
            found.append(Finding("error", "SEMANTIC_MAP_INVALID", f"semanticMap.{what} must be an object.", asset))
            continue
        vocab = vocabulary(policy, what)
        used: dict[str, list[str]] = {}
        for role, entry in table.items():
            ref = f"semanticMap.{what}.{role}"
            if role not in vocab:
                found.append(Finding("error", "ALIAS_ROLE_UNKNOWN", f"{ref}: {role} is not a {what} role.", asset, ref))
            if isinstance(entry, dict) and "notApplicable" in entry:
                if entry.get("notApplicable") is not True or alias_names(entry):
                    found.append(Finding("error", "WAIVER_INVALID",
                                         f"{ref}: a waiver is notApplicable: true with a reason and no names.", asset, ref))
                elif not nonempty(entry.get("reason")):
                    found.append(Finding("error", "WAIVER_INVALID", f"{ref}: a waiver needs a reason.", asset, ref))
                elif entry.get("status") == "approved" and not alias_approved(entry, policy):
                    found.append(Finding("error", "ALIAS_APPROVAL_INVALID",
                                         f"{ref} waiver is marked approved, but approvedBy must be a named human reviewer "
                                         f"({', '.join(sorted(policy.human_reviewers))}) with approvedAt.", asset, ref))
                elif entry.get("status") != "approved":
                    found.append(Finding("warning", "WAIVER_PROPOSED",
                                         f"{ref}: dropping {role} awaits approval; until then it is still required.", asset, ref))
                continue
            if not isinstance(entry, dict) or not alias_names(entry) or not all(nonempty(n) for n in alias_names(entry)):
                found.append(Finding("error", "ALIAS_INVALID", f"{ref} needs names: a non-empty list of names on the export.", asset, ref))
                continue
            status = entry.get("status")
            if status not in ALIAS_STATUSES:
                found.append(Finding("error", "ALIAS_INVALID", f"{ref}: status must be approved or proposed.", asset, ref))
            elif status == "approved" and not alias_approved(entry, policy):
                found.append(Finding("error", "ALIAS_APPROVAL_INVALID",
                                     f"{ref} is marked approved, but approvedBy must be a named human reviewer "
                                     f"({', '.join(sorted(policy.human_reviewers))}) with approvedAt.", asset, ref))
            elif status == "proposed":
                found.append(Finding("warning", "ALIAS_PROPOSED",
                                     f"{ref} ({', '.join(alias_names(entry))}) awaits approval; until then it is a naming mismatch.",
                                     asset, ref))
            if status == "approved" and len(alias_names(entry)) > 1 and not (vocab.get(role) or {}).get("multiple"):
                found.append(Finding("error", "ALIAS_INVALID", f"{ref}: {role} takes one name.", asset, ref))
            for name in alias_names(entry):
                used.setdefault(name, []).append(role)
        for name, roles in used.items():
            single = [r for r in roles if not (vocab.get(r) or {}).get("multiple")]
            if len(roles) > 1 and len(single) > 1:
                found.append(Finding("error", "ALIAS_CONFLICT",
                                     f"semanticMap.{what}: {name} is mapped to {', '.join(roles)}; one name proves one role.", asset))
    return found


MANIFEST_CHECKS.append(_manifest_findings)
