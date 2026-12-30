"""Universal interaction contracts: validate them, and turn them into motion-QA expectations.

Three record types (docs/production/performance_forge/contracts/interaction_contract.json):
  ziptide.action_library/1     semantic verbs (catch, extract, stamp, weld_seam...) as phases with
                               contacts, gaze, interruptibility, checkpoints and ownership changes
  ziptide.performer_profiles/1 body capabilities (height, reach, hands, dominant side, tempo)
  ziptide.interaction_object/1 a smart object: sockets, props, tools, slots, a routine of bound
                               actions, and what happens on player interrupt, power failure, leave

The validator answers static questions before anyone animates anything: does every binding
resolve, can every listed body reach every contact from the slot, can the worker answer the player
within the response budget, does every held tool have a dock to go back to, is ownership consistent.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import vec as V

LIBRARY_SCHEMA = "ziptide.action_library/1"
PROFILES_SCHEMA = "ziptide.performer_profiles/1"
OBJECT_SCHEMA = "ziptide.interaction_object/1"
SET_SCHEMA = "ziptide.interaction_set/1"
PARAM_KINDS = ("socket", "prop", "tool")
EFFECTORS = ("hand_dominant", "hand_support", "hands_both", "head", "body", "mouth", "manipulator")
REACH_SLACK = 0.95


class ContractError(ValueError):
    pass


def load_json(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractError(f"{path}: {exc}") from exc


def safe_rel(base: Path, rel: str) -> Path:
    if not isinstance(rel, str) or "://" in rel or rel.startswith(("/", "\\")) or (len(rel) > 1 and rel[1] == ":"):
        raise ContractError(f"refusing non-relative path {rel!r} (local relative paths only)")
    return (Path(base).parent / rel).resolve()


def load_library(path: Path) -> dict:
    data = load_json(path)
    if data.get("schema") != LIBRARY_SCHEMA:
        raise ContractError(f"{path}: schema must be {LIBRARY_SCHEMA!r}")
    return data["actions"]


def load_profiles(path: Path) -> dict:
    data = load_json(path)
    if data.get("schema") != PROFILES_SCHEMA:
        raise ContractError(f"{path}: schema must be {PROFILES_SCHEMA!r}")
    return {p["id"]: p for p in data["profiles"]}


def load_objects(path: Path) -> list:
    data = load_json(path)
    if data.get("schema") == OBJECT_SCHEMA:
        return [data]
    if data.get("schema") == SET_SCHEMA:
        return data["objects"]
    raise ContractError(f"{path}: schema must be {OBJECT_SCHEMA!r} or {SET_SCHEMA!r}")


def _f(obj_id, code, severity, note, **extra):
    f = {"code": code, "severity": severity, "object": obj_id, "note": note}
    f.update(extra)
    return f


def _socket_world(obj, slot_id, sock_id):
    """Sockets are in object space; the object sits at the origin with yaw 0 for static checks."""
    return tuple(obj["sockets"][sock_id]["pos"])


def _target_point(obj, bind, target, phase):
    """World point of a contact target for the static reach check, or None if it cannot be placed."""
    param, _, grip = target.partition("@")
    ref = bind.get(param)
    if ref in obj.get("sockets", {}):
        return tuple(obj["sockets"][ref]["pos"]), ref
    at = phase.get("at")   # props and tools are reached where the phase says the work happens
    if at and bind.get(at) in obj.get("sockets", {}):
        return tuple(obj["sockets"][bind[at]]["pos"]), bind[at]
    return None, ref


def _shoulder(stand, profile, effector, posture="standing"):
    side = -1.0 if (effector == "hand_support") == (profile.get("dominant", "hand_r") == "hand_r") else 1.0
    if effector in ("head", "body", "mouth"):
        side = 0.0
    drop = float((profile.get("postureDropM") or {}).get(posture, 0.0))
    local = (side * profile.get("shoulderHalfWidthM", 0.19), profile["shoulderHeightM"] - drop, 0.0)
    return V.to_world(local, tuple(stand["pos"]), float(stand.get("yawDeg", 0.0)))


def _has_effector(profile, eff):
    hands = int(profile.get("hands", 0))
    if eff in ("hand_dominant", "manipulator"):
        return hands >= 1
    if eff in ("hand_support", "hands_both"):
        return hands >= 2
    return eff in profile.get("effectors", []) or eff == "body"


def validate_object(obj, library, profiles):
    """Return findings for one interaction object. Empty list = contract is consistent."""
    oid = obj.get("id", "?")
    out = []
    if obj.get("schema", OBJECT_SCHEMA) != OBJECT_SCHEMA:
        out.append(_f(oid, "bad_schema", "fail", f"schema must be {OBJECT_SCHEMA}"))
        return out
    sockets = obj.get("sockets", {})
    props = obj.get("props", {})
    tools = obj.get("tools", {})
    kinds = {**{k: "socket" for k in sockets}, **{k: "prop" for k in props}, **{k: "tool" for k in tools}}
    events = obj.get("events", {})
    budget = float(events.get("player_interrupt", {}).get("maxResponseS", 1.5))
    for tid, tool in tools.items():
        if tool.get("dock") not in sockets:
            out.append(_f(oid, "tool_without_dock", "fail", f"tool {tid} has no dock socket to stow it on leave"))
    for pid, prop in props.items():
        if prop.get("dock") and prop["dock"] not in sockets:
            out.append(_f(oid, "unknown_socket", "fail", f"prop {pid} docks at unknown socket {prop['dock']}"))
    routine = obj.get("routine") or {}
    slot_id = routine.get("slot")
    slot = obj.get("slots", {}).get(slot_id)
    if not slot:
        out.append(_f(oid, "unknown_slot", "fail", f"routine slot {slot_id!r} not defined"))
        return out
    if slot.get("exit") not in sockets:
        out.append(_f(oid, "no_exit", "fail", f"slot {slot_id} has no exit socket; the worker cannot leave"))
    powered = {k for k, s in sockets.items() if s.get("powered")}
    owned = {}   # bound item id -> effector holding it
    for step in routine.get("steps", []):
        sid, aid, bind = step.get("id"), step.get("action"), step.get("bind", {})
        action = library.get(aid)
        if action is None:
            out.append(_f(oid, "unknown_action", "fail", f"step {sid}: action {aid!r} not in the library", step=sid))
            continue
        for param, kind in action.get("params", {}).items():
            ref = bind.get(param)
            if ref is None:
                out.append(_f(oid, "unbound_param", "fail", f"step {sid}: {aid}.{param} is not bound", step=sid))
            elif kinds.get(ref) != kind:
                out.append(_f(oid, "bad_binding", "fail", f"step {sid}: {param} must be a {kind}, {ref!r} is "
                              f"{kinds.get(ref, 'undefined')}", step=sid))
        if any(bind.get(p) in powered for p in action.get("params", {})) and "power_fail" not in events:
            out.append(_f(oid, "missing_power_fail_branch", "fail",
                          f"step {sid} uses a powered socket but the object has no power_fail response", step=sid))
        phases = action.get("phases", [])
        for param in action.get("requiresHeld", []):
            ref = bind.get(param)
            if ref is not None and ref not in owned:
                out.append(_f(oid, "tool_not_held", "fail", f"step {sid}: {aid} needs {ref} in hand, nobody holds it", step=sid))
        if not any(p.get("checkpoint") for p in phases):
            out.append(_f(oid, "no_resume_checkpoint", "fail", f"action {aid} has no checkpoint phase to resume from", step=sid))
        resume = (action.get("onInterrupt") or {}).get("resumeFrom")
        if resume and resume not in {p["id"] for p in phases}:
            out.append(_f(oid, "no_resume_checkpoint", "fail", f"action {aid}: resumeFrom {resume!r} is not a phase", step=sid))
        locked = 0.0
        for ph in phases:
            if ph.get("interruptible", True):
                locked = 0.0
                continue
            locked += float((ph.get("durationS") or [0, 0])[1])
            if locked > budget:
                out.append(_f(oid, "slow_interrupt_response", "fail",
                              f"step {sid}: {locked:.2f} s of uninterruptible phases ending at {ph['id']}; "
                              f"budget is {budget} s", step=sid, phase=ph["id"]))
        for ph in phases:
            for c in ph.get("contacts", []):
                eff = c.get("effector")
                param = c.get("target", "").partition("@")[0]
                grip = c.get("target", "").partition("@")[2]
                if eff not in EFFECTORS:
                    out.append(_f(oid, "unknown_effector", "fail", f"{aid}.{ph['id']}: effector {eff!r}", step=sid))
                ref = bind.get(param)
                if ref is None and param not in action.get("params", {}):
                    out.append(_f(oid, "unknown_target", "fail", f"{aid}.{ph['id']}: target {param!r} is not a param", step=sid))
                elif grip:
                    grips = (props.get(ref) or tools.get(ref) or {}).get("grips", {})
                    if grip not in grips:
                        out.append(_f(oid, "unknown_grip", "fail", f"{aid}.{ph['id']}: {ref} has no grip frame {grip!r}", step=sid))
            for item in ph.get("takes", []):
                ref = bind.get(item, item)
                if ref in owned:
                    out.append(_f(oid, "ownership_conflict", "fail",
                                  f"step {sid}.{ph['id']}: takes {ref} already held by {owned[ref]} with no release or transfer",
                                  step=sid))
                owned[ref] = ph.get("holder", "hand_dominant")
            for tr in ph.get("transfers", []):
                ref = bind.get(tr["item"], tr["item"])
                if ref not in owned:
                    out.append(_f(oid, "ownership_conflict", "fail", f"step {sid}.{ph['id']}: transfers {ref} nobody holds", step=sid))
                owned[ref] = tr["to"]
            for item in ph.get("releases", []):
                ref = bind.get(item, item)
                if ref not in owned:
                    out.append(_f(oid, "ownership_conflict", "fail", f"step {sid}.{ph['id']}: releases {ref} nobody holds", step=sid))
                owned.pop(ref, None)
        # reach and body capability, per listed profile
        for pid in slot.get("profiles", []):
            prof = profiles.get(pid)
            if prof is None:
                out.append(_f(oid, "unknown_profile", "fail", f"slot {slot_id} lists unknown profile {pid!r}"))
                continue
            for eff in action.get("effectors", []):
                if not _has_effector(prof, eff):
                    out.append(_f(oid, "missing_effector", "fail", f"step {sid}: {pid} lacks {eff}", step=sid, profile=pid))
            for ph in phases:
                for c in ph.get("contacts", []):
                    pt, ref = _target_point(obj, bind, c.get("target", ""), ph)
                    if pt is None:
                        continue
                    effs = ["hand_dominant", "hand_support"] if c["effector"] == "hands_both" else [c["effector"]]
                    for eff in effs:
                        if eff in ("head", "body"):
                            continue
                        posture = slot.get("posture", "standing")
                        if posture not in ("standing", "seated") and posture not in (prof.get("postureDropM") or {}):
                            out.append(_f(oid, "posture_unsupported", "fail", f"{pid} cannot take posture {posture!r}",
                                          step=sid, profile=pid))
                            break
                        sh = _shoulder(slot["stand"], prof, eff, posture)
                        need = V.dist(sh, pt)
                        lean = prof.get("leanReachM", 0.0) if pt[1] < sh[1] else 0.0   # bending at the hips
                        limit = (prof["armReachM"] + lean) * REACH_SLACK
                        low = pt[1] < prof.get("minReachYM", 0.0)
                        if need > limit or low:
                            out.append(_f(oid, "unreachable_socket", "fail",
                                          f"step {sid}.{ph['id']}: {pid} {eff} needs {need:.2f} m to reach {ref} "
                                          f"(limit {limit:.2f} m{', below lowest reach' if low else ''})",
                                          step=sid, phase=ph["id"], profile=pid,
                                          measured={"requiredReachM": round(need, 3), "limitM": round(limit, 3)}))
    if owned and routine.get("loop"):
        out.append(_f(oid, "item_still_held", "warn", f"routine loops while still holding {sorted(owned)}"))
    for ev, need in (("player_interrupt", "response"), ("leave", "response")):
        if need not in events.get(ev, {}):
            out.append(_f(oid, "missing_event_response", "fail", f"events.{ev}.{need} is required"))
    seen, unique = set(), []
    for f in out:
        key = (f["code"], f["note"])
        if key not in seen:
            seen.add(key)
            unique.append(f)
    return unique


# ------------------------------------------------- clip expectations ----
def derive_contacts(clip, clip_path: Path):
    """Read clip.interaction and return contact dicts (clip.py's normalised form) from the contract.

    Each phaseMarker 'step.phase': [start, end] becomes one contact per phase contact: a socket target
    becomes a fixed world point (object transform applied), a prop target follows the prop track.
    """
    spec = clip.interaction or {}
    if not spec:
        return []
    obj_path = safe_rel(clip_path, spec["object"])
    lib_path = safe_rel(clip_path, spec["library"])
    objects = {o["id"]: o for o in load_objects(obj_path)}
    obj = objects.get(spec.get("objectId")) if spec.get("objectId") else next(iter(objects.values()))
    if obj is None:
        raise ContractError(f"interaction object {spec.get('objectId')!r} not in {spec['object']}")
    library = load_library(lib_path)
    xf = spec.get("objectTransform", {})
    origin, yaw = tuple(xf.get("pos", (0.0, 0.0, 0.0))), float(xf.get("yawDeg", 0.0))
    steps = {s["id"]: s for s in obj["routine"]["steps"]}
    eff_joints = spec.get("effectorJoints", {})
    reach_joints = spec.get("reachFrom", {})
    prop_tracks = spec.get("propTracks", {})
    out = []
    for marker, span in spec.get("phaseMarkers", {}).items():
        step_id, _, phase_id = marker.partition(".")
        step = steps.get(step_id)
        if step is None:
            raise ContractError(f"phaseMarker {marker}: no step {step_id!r}")
        action = library[step["action"]]
        phase = next((p for p in action["phases"] if p["id"] == phase_id), None)
        if phase is None:
            raise ContractError(f"phaseMarker {marker}: action {step['action']} has no phase {phase_id!r}")
        for c in phase.get("contacts", []):
            effs = ["hand_dominant", "hand_support"] if c["effector"] == "hands_both" else [c["effector"]]
            param, _, grip = c["target"].partition("@")
            ref = step["bind"].get(param)
            for eff in effs:
                joint = eff_joints.get(eff)
                if joint is None:
                    continue
                if ref in obj["sockets"]:
                    target = {"point": V.to_world(tuple(obj["sockets"][ref]["pos"]), origin, yaw)}
                else:
                    track = prop_tracks.get(ref, ref)
                    if track not in clip.props:
                        raise ContractError(f"phaseMarker {marker}: no prop track for {ref!r}")
                    holder = obj.get("props", {}).get(ref) or obj.get("tools", {}).get(ref) or {}
                    off = tuple(holder.get("grips", {}).get(grip, (0.0, 0.0, 0.0)))
                    target = {"prop": track, "offset": V.rot_y(off, yaw)}
                out.append({"id": f"{marker}:{eff}", "joint": joint, "kind": c.get("kind", "grip"), "target": target,
                            "frames": (int(span[0]), int(span[1])), "tolM": float(c.get("tolM", 0.03)),
                            "reachFrom": reach_joints.get(eff), "socket": f"{marker}:{c['target']}"})
    return out
