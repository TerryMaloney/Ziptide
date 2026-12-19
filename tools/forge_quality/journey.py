"""Journey route graph and room-purpose validator (Pilot 27, priority 3).

The journey section describes the critical path as data: locations, travel links, steps that need and grant
flags and items, objectives, ordered milestones, how saves work, and development shortcuts. The checker
explores every state the player can reach (location, flags, carried items, last save) and reports:

  JR_MISSING_PREREQ       a step needs a flag or item that nothing in normal play grants
  JR_CIRCULAR             flags that can only be earned by steps that already need them
  JR_UNREACHABLE_STEP     a step that is never possible in any reachable state
  JR_ITEM_NOT_HOLDABLE    a step needs an item in the hand, but that item only exists as an inventory entry
  JR_GOAL_UNREACHABLE     the journey cannot be finished from a new game
  JR_SOFT_LOCK            ordinary play reaches a state the journey can no longer be finished from
  JR_RELOAD_SOFT_LOCK     saving and loading reaches such a state (items or flags not kept together)
  JR_LOST_CRITICAL_ITEM   an accident the player can make (dropping, carrying in hand through travel) does
  JR_SAVE_INCONSISTENT    a flag says an item was found, but the item is gone and was not spent
  JR_DEAD_OBJECTIVE       an objective can be shown but its completion flag can never be earned
  JR_MISSING_GUIDANCE     a critical step or an objective has no marker, line or sign pointing to it
  JR_DUPLICATE_REWARD     a reward step has no latch, or a reload replays it after the reward was kept
  JR_OUT_OF_ORDER         a milestone can be completed before an earlier one
  JR_DEV_SHORTCUT_*       development shortcuts that reach release builds or write the normal save

The rooms section (RM_*) checks that every accessible room has a purpose, that optional dead ends pay off,
that every room can be left, and that critical interactions have an approach and an exit.

Everything here is a model. A journey file written from GitHub source is static source analysis; only GPT's
local exporter or a run log can say what the local build does.
"""

from __future__ import annotations

from collections import deque
from typing import Any, Dict, FrozenSet, Iterable, List, Optional, Sequence, Set, Tuple

from .common import Finding, QReport

UNCERTAINTY = [
    "the journey file is a model: it can only be as complete as what the exporter or author declared",
    "a path the model finds possible may still be blocked by geometry, physics or UI the model does not describe",
]

MAX_STATES_DEFAULT = 200_000

State = Tuple[str, FrozenSet[str], FrozenSet[str], Tuple[str, FrozenSet[str], FrozenSet[str]]]


def _f(check, sev, subject, msg, sig=None, **details) -> Finding:
    return Finding(check, sev, subject, msg, signature=sig or check, details=details)


def _list(d: Dict[str, Any], key: str) -> List[str]:
    v = d.get(key) or []
    return [v] if isinstance(v, str) else list(v)


class Journey:
    def __init__(self, sec: Dict[str, Any]):
        self.id = sec.get("id", "journey")
        start = sec.get("start", {})
        self.start_loc = start.get("location", "")
        self.start_flags = frozenset(_list(start, "flags"))
        self.start_items = frozenset(_list(start, "items"))
        self.items: Dict[str, Dict[str, Any]] = sec.get("items", {})
        pers = sec.get("persistence", {})
        self.flag_policy = pers.get("flags", "at_save_points")
        kept = pers.get("items_on_reload", "none")
        self.kept_on_reload: Optional[Set[str]] = None if kept == "all" else (set() if kept == "none" else set(kept))
        self.items_on_travel = pers.get("items_on_travel", "all")
        self.reload_location = pers.get("reload_location", "saved")
        self.steps = [dict(s) for s in sec.get("steps", [])]
        self.travel = [dict(t) for t in sec.get("travel", [])]
        self.objectives = sec.get("objectives", [])
        self.milestones = sec.get("milestones", [])
        self.allowed_out_of_order = {tuple(p) for p in sec.get("allowed_out_of_order", [])}
        self.goal_flag = sec.get("goal_flag") or (self.milestones[-1]["flag"] if self.milestones else None)
        self.max_states = int(sec.get("max_states", MAX_STATES_DEFAULT))
        for s in self.steps:
            s.setdefault("kind", "interaction")
        self.play_steps = [s for s in self.steps if not s.get("dev_only")]
        self.play_travel = [t for t in self.travel if not t.get("dev_only")]

    # ---- predicates -------------------------------------------------------------------------------------
    def holdable(self, item: str) -> bool:
        return self.items.get(item, {}).get("form", "holdable") == "holdable"

    def critical_item(self, item: str) -> bool:
        return bool(self.items.get(item, {}).get("critical"))

    def step_enabled(self, s: Dict[str, Any], loc: str, flags: FrozenSet[str], items: FrozenSet[str]) -> bool:
        at = s.get("at")
        if at and at != loc:
            return False
        if not set(_list(s, "requires_flags")) <= flags:
            return False
        if set(_list(s, "forbid_flags")) & flags:
            return False
        if not set(_list(s, "requires_items")) <= items:
            return False
        if set(_list(s, "forbid_items")) & items:
            return False
        for it in _list(s, "requires_held"):
            if it not in items or not self.holdable(it):
                return False
        return True

    def travel_enabled(self, t: Dict[str, Any], loc: str, flags: FrozenSet[str], items: FrozenSet[str]) -> bool:
        return (t.get("from") == loc and set(_list(t, "requires_flags")) <= flags
                and not (set(_list(t, "forbid_flags")) & flags) and set(_list(t, "requires_items")) <= items)

    # ---- transitions ------------------------------------------------------------------------------------
    def start_state(self) -> State:
        snap = (self.start_loc, self.start_flags, self.start_items)
        return (self.start_loc, self.start_flags, self.start_items, snap)

    def apply_step(self, s: Dict[str, Any], st: State) -> State:
        loc, flags, items, snap = st
        flags = frozenset((flags | set(_list(s, "grants_flags"))) - set(_list(s, "clears_flags")))
        items = frozenset((items - set(_list(s, "consumes_items")) - set(_list(s, "removes_items")))
                          | set(_list(s, "grants_items")))
        if s.get("saves"):
            snap = (loc, flags, items)
        return (loc, flags, items, snap)

    def reload(self, st: State) -> State:
        loc, flags, items, snap = st
        s_loc, s_flags, s_items = snap
        if self.flag_policy == "immediate":
            s_flags, s_items = flags, items
        kept = s_items if self.kept_on_reload is None else frozenset(i for i in s_items if i in self.kept_on_reload)
        r_loc = s_loc if self.reload_location == "saved" else self.reload_location
        return (r_loc, s_flags, kept, (r_loc, s_flags, kept))

    def edges(self, st: State) -> Iterable[Tuple[str, str, State, Optional[Dict[str, Any]]]]:
        loc, flags, items, snap = st
        for s in self.play_steps:
            if self.step_enabled(s, loc, flags, items):
                nxt = self.apply_step(s, st)
                if nxt != st or s.get("reward"):
                    yield ("hazard" if s.get("hazard") else "step", s["id"], nxt, s)
        for t in self.play_travel:
            if not self.travel_enabled(t, loc, flags, items):
                continue
            dest = t["to"]
            arrive = (dest, flags, items, snap)
            if t.get("autosave", True):
                arrive = (dest, flags, items, (dest, flags, items))
            yield ("travel", t["id"], arrive, t)
            if self.items_on_travel == "holster_only":
                for it in sorted(items):
                    if not self.holdable(it):
                        continue
                    left = frozenset(items - {it})
                    lost = (dest, flags, left, (dest, flags, left) if t.get("autosave", True) else snap)
                    yield ("travel_loss", "%s while holding %s in a hand" % (t["id"], it), lost, t)
        r = self.reload(st)
        if r != st:
            yield ("reload", "save and reload", r, None)


def _path(parent: Dict[State, Tuple[Optional[State], str, str]], st: State) -> List[str]:
    out = []
    while True:
        p = parent.get(st)
        if p is None or p[0] is None:
            break
        out.append(p[2] if p[1] in ("step", "travel") else "[%s] %s" % (p[1], p[2]))
        st = p[0]
    return list(reversed(out))


def _who_removed(parent, st: State, item: str, kind: str, label: str, nxt: State) -> Tuple[str, str]:
    """Walk back along the witness path to the edge that took the item away."""
    if item in st[2] and item not in nxt[2]:
        return kind, label
    cur = st
    while True:
        p = parent.get(cur)
        if p is None or p[0] is None:
            return kind, label
        prev = p[0]
        if item in prev[2] and item not in cur[2] and p[1] != "reload":
            return p[1], p[2]
        cur = prev


def _static_checks(j: Journey, rep: QReport) -> Tuple[Set[str], Set[str]]:
    """Missing prerequisites and requirement cycles; returns (flags, items) that normal play cannot obtain."""
    produced_f: Dict[str, List[Dict[str, Any]]] = {}
    produced_i: Dict[str, List[Dict[str, Any]]] = {}
    dev_f: Set[str] = set()
    for s in j.steps:
        for f in _list(s, "grants_flags"):
            (dev_f.add(f) if s.get("dev_only") else produced_f.setdefault(f, []).append(s))
        for it in _list(s, "grants_items"):
            if not s.get("dev_only"):
                produced_i.setdefault(it, []).append(s)
    missing_f, missing_i = set(), set()
    users = [("step", s) for s in j.play_steps] + [("travel", t) for t in j.play_travel]
    for kind, s in users:
        for f in _list(s, "requires_flags"):
            if f not in produced_f and f not in j.start_flags:
                missing_f.add(f)
                rep.findings.append(_f("journey.missing_prereq", "critical", "%s %s" % (kind, s["id"]),
                                       "needs flag %s but nothing in normal play grants it%s" % (
                                           f, " (only a development shortcut does)" if f in dev_f else ""),
                                       "JR_MISSING_PREREQ", flag=f, source=s.get("source")))
        for it in _list(s, "requires_items") + _list(s, "requires_held"):
            if it not in produced_i and it not in j.start_items:
                missing_i.add(it)
                rep.findings.append(_f("journey.missing_prereq", "critical", "%s %s" % (kind, s["id"]),
                                       "needs item %s but nothing in normal play grants it" % it,
                                       "JR_MISSING_PREREQ", item=it, source=s.get("source")))
    # cycles: least fixpoint of what can be obtained, ignoring places and forbids
    have_f, have_i = set(j.start_flags), set(j.start_items)
    changed = True
    while changed:
        changed = False
        for s in j.play_steps:
            if set(_list(s, "requires_flags")) <= have_f and set(_list(s, "requires_items") + _list(s, "requires_held")) <= have_i:
                nf = set(_list(s, "grants_flags")) - have_f
                ni = set(_list(s, "grants_items")) - have_i
                if nf or ni:
                    have_f |= nf
                    have_i |= ni
                    changed = True
    stuck = {f for f in produced_f if f not in have_f}
    needs: Dict[str, Set[str]] = {}
    for f in stuck:
        needs[f] = set()
        for s in produced_f[f]:
            needs[f] |= {g for g in _list(s, "requires_flags") if g in stuck}
    reported: Set[Tuple[str, ...]] = set()
    for f in sorted(stuck):
        # depth-first search for a path back to f
        stack = [(f, [f])]
        seen = set()
        while stack:
            cur, path = stack.pop()
            for g in sorted(needs.get(cur, ())):
                if g == f:
                    cyc = path[:]
                    k = cyc.index(min(cyc))
                    canon = tuple(cyc[k:] + cyc[:k])
                    if canon not in reported:
                        reported.add(canon)
                        rep.findings.append(_f("journey.circular", "critical", "flags " + " -> ".join(canon),
                                               "each of these can only be earned by a step that already needs the next: "
                                               + " -> ".join(canon + (canon[0],)), "JR_CIRCULAR", cycle=list(canon)))
                elif g not in seen:
                    seen.add(g)
                    stack.append((g, path + [g]))
    return missing_f | stuck, missing_i | {i for i in produced_i if i not in have_i}


def _first_blocker(j: Journey, s: Dict[str, Any], all_f: Set[str], all_i: Set[str]) -> Tuple[str, str]:
    for it in _list(s, "requires_held"):
        if it in all_i and not j.holdable(it):
            how = j.items.get(it, {}).get("note", "")
            return ("JR_ITEM_NOT_HOLDABLE", "needs %s in a hand, but %s only ever exists as an inventory entry%s"
                    % (it, it, (" (" + how + ")") if how else ""))
    for f in _list(s, "requires_flags"):
        if f not in all_f:
            return ("JR_UNREACHABLE_STEP", "needs flag %s, which is never set in any reachable state" % f)
    for it in _list(s, "requires_items") + _list(s, "requires_held"):
        if it not in all_i:
            return ("JR_UNREACHABLE_STEP", "needs item %s, which is never carried in any reachable state" % it)
    if s.get("at"):
        return ("JR_UNREACHABLE_STEP", "its requirements and its place %s never hold at the same time" % s["at"])
    return ("JR_UNREACHABLE_STEP", "its requirements never hold at the same time")


def check_journey(sec: Dict[str, Any]) -> QReport:
    j = Journey(sec)
    rep = QReport("forge_quality.journey", j.id)
    blocked_f, blocked_i = _static_checks(j, rep)

    # ---- static: guidance, reward latches, development shortcuts ----------------------------------------
    for s in j.play_steps:
        if s.get("critical") and not s.get("guidance"):
            rep.findings.append(_f("journey.guidance", "major", "step " + s["id"],
                                   "critical step has no marker, line or sign pointing the player to it",
                                   "JR_MISSING_GUIDANCE", source=s.get("source")))
        if s.get("reward") and not s.get("repeatable"):
            latch = set(_list(s, "grants_flags")) & set(_list(s, "forbid_flags"))
            if not latch:
                rep.findings.append(_f("journey.duplicate_reward", "major", "step " + s["id"],
                                       "pays %s but nothing stops it paying again (no flag it both sets and forbids)"
                                       % s["reward"], "JR_DUPLICATE_REWARD", how="no_latch"))
    for o in j.objectives:
        if not o.get("guidance"):
            rep.findings.append(_f("journey.guidance", "major", "objective " + o["id"],
                                   "objective has no marker or line telling the player where to go",
                                   "JR_MISSING_GUIDANCE"))
    for d in [s for s in j.steps if s.get("dev_only")] + [t for t in j.travel if t.get("dev_only")]:
        avail = set(d.get("available_in", ["editor", "development"]))
        if "release" in avail:
            rep.findings.append(_f("journey.dev_shortcut", "critical", "shortcut " + d["id"],
                                   "development shortcut is available in release builds", "JR_DEV_SHORTCUT_IN_RELEASE",
                                   available_in=sorted(avail)))
        writes = d.get("writes_profile", d.get("autosave", False) if "to" in d else False)
        if writes and not d.get("separate_profile"):
            rep.findings.append(_f("journey.dev_shortcut", "major", "shortcut " + d["id"],
                                   "development shortcut writes the player's normal save; a test warp can leave a "
                                   "profile in a state ordinary play never makes", "JR_DEV_SHORTCUT_WRITES_SAVE",
                                   source=d.get("source")))
        for f in _list(d, "grants_flags"):
            for it, meta in j.items.items():
                if meta.get("witness_flag") == f and it not in _list(d, "grants_items"):
                    rep.findings.append(_f("journey.dev_shortcut", "major", "shortcut " + d["id"],
                                           "sets %s without giving %s, so the save claims an item it does not hold" % (f, it),
                                           "JR_DEV_SHORTCUT_INCONSISTENT", flag=f, item=it))

    # ---- exploration -------------------------------------------------------------------------------------
    start = j.start_state()
    parent: Dict[State, Tuple[Optional[State], str, str]] = {start: (None, "", "")}
    order: List[State] = [start]
    fwd: Dict[State, List[Tuple[str, str, State]]] = {}
    q = deque([start])
    truncated = False
    enabled_steps: Set[str] = set()
    ooo_done: Set[int] = set()
    dup_done: Set[str] = set()
    ms_index = {m["flag"]: i for i, m in enumerate(j.milestones)}
    while q:
        st = q.popleft()
        out = []
        for kind, label, nxt, obj in j.edges(st):
            out.append((kind, label, nxt))
            if kind in ("step", "hazard"):
                enabled_steps.add(label)
                # reload replay after a reward that is kept immediately
                if obj and obj.get("reward") and obj.get("reward_persists") == "immediate" and label not in dup_done:
                    back = j.reload(nxt)
                    if j.step_enabled(obj, back[0], back[1], back[2]):
                        dup_done.add(label)
                        rep.findings.append(_f("journey.duplicate_reward", "major", "step " + label,
                                               "the reward is kept at once but the latch only at the next save; "
                                               "a reload before that save offers the reward again",
                                               "JR_DUPLICATE_REWARD", how="reload_replay",
                                               path=_path(parent, st) + [label, "[reload] save and reload"]))
            # order of completion
            new_flags = nxt[1] - st[1]
            for fl in new_flags:
                k = ms_index.get(fl)
                if k is None or k in ooo_done:
                    continue
                missing = [j.milestones[i]["id"] for i in range(k) if j.milestones[i]["flag"] not in nxt[1]
                           and (j.milestones[i]["id"], j.milestones[k]["id"]) not in j.allowed_out_of_order]
                if missing:
                    ooo_done.add(k)
                    rep.findings.append(_f("journey.order", "major", "milestone " + j.milestones[k]["id"],
                                           "can be completed before %s" % ", ".join(missing), "JR_OUT_OF_ORDER",
                                           missing=missing, path=_path(parent, st) + [label]))
            if nxt not in parent:
                if len(parent) >= j.max_states:
                    truncated = True
                    continue
                parent[nxt] = (st, kind, label)
                order.append(nxt)
                q.append(nxt)
        fwd[st] = out
    rep.measurements.update({"states": len(parent), "truncated": truncated})
    if truncated:
        rep.findings.append(_f("journey.limit", "info", j.id, "state limit %d reached; results are partial" % j.max_states,
                               "JR_STATE_LIMIT"))

    all_f: Set[str] = set()
    all_i: Set[str] = set()
    for st in order:
        all_f |= st[1]
        all_i |= st[2]

    # ---- unreachable steps ------------------------------------------------------------------------------
    for s in j.play_steps:
        if s["id"] in enabled_steps:
            continue
        sig, why = _first_blocker(j, s, all_f, all_i)
        reqs_f = set(_list(s, "requires_flags"))
        reqs_i = set(_list(s, "requires_items") + _list(s, "requires_held"))
        if sig == "JR_UNREACHABLE_STEP" and ((reqs_f & blocked_f) or (reqs_i & blocked_i)):
            sev = "info"  # the cause is already reported as a missing prerequisite or a cycle
        else:
            sev = "critical" if s.get("critical") else "minor"
        rep.findings.append(_f("journey.unreachable", sev, "step " + s["id"], "never possible: " + why, sig,
                               source=s.get("source")))

    # ---- goal reachability and soft locks ---------------------------------------------------------------
    viable_set: Set[State] = set(order)
    if j.goal_flag:
        viable: Set[State] = {st for st in order if j.goal_flag in st[1]}
        rev: Dict[State, List[State]] = {}
        for st, outs in fwd.items():
            for _, _, nxt in outs:
                rev.setdefault(nxt, []).append(st)
        dq = deque(viable)
        while dq:
            cur = dq.popleft()
            for p in rev.get(cur, ()):
                if p not in viable:
                    viable.add(p)
                    dq.append(p)
        rep.measurements["viable_states"] = len(viable)
        viable_set = viable
        if start not in viable:
            reached = [m["id"] for m in j.milestones if m["flag"] in all_f]
            blockers = [s["id"] for s in j.play_steps if s.get("critical") and s["id"] not in enabled_steps]
            rep.findings.append(_f("journey.goal", "critical", j.id,
                                   "the journey cannot be finished from a new game; furthest milestone: %s; critical steps "
                                   "never possible: %s" % (reached[-1] if reached else "none", ", ".join(blockers) or "none"),
                                   "JR_GOAL_UNREACHABLE", milestones_reached=reached, blockers=blockers))
        else:
            groups: Dict[Tuple[str, str], Tuple[State, str, str, State, str]] = {}
            for st in order:
                if st not in viable:
                    continue
                for kind, label, nxt in fwd.get(st, ()):
                    if nxt in viable:
                        continue
                    if kind == "reload":
                        lost = sorted(i for i in st[2] - nxt[2] if j.critical_item(i))
                        key = ("JR_RELOAD_SOFT_LOCK", ",".join(lost) or ",".join(sorted(st[1] - nxt[1])) or "state")
                        cause = ""
                    else:
                        missing = [it for it, m in sorted(j.items.items()) if m.get("critical") and m.get("witness_flag")
                                   in nxt[1] and it not in nxt[2] and not (m.get("spent_flag") and m["spent_flag"] in nxt[1])]
                        if kind in ("hazard", "travel_loss"):
                            key, cause = ("JR_LOST_CRITICAL_ITEM", ",".join(missing) or label), label
                        elif missing:
                            rk, rl = _who_removed(parent, st, missing[0], kind, label, nxt)
                            sig = "JR_LOST_CRITICAL_ITEM" if rk in ("hazard", "travel_loss") else "JR_SOFT_LOCK"
                            key, cause = (sig, "%s:%s" % (missing[0], rl)), rl
                        else:
                            key, cause = ("JR_SOFT_LOCK", label), label
                    old = groups.get(key)
                    if old is None or len(_path(parent, st)) < len(_path(parent, old[0])):
                        groups[key] = (st, kind, label, nxt, cause)
            for (sig, what), (st, kind, label, nxt, cause) in sorted(groups.items()):
                path = _path(parent, st) + ([label] if kind in ("step", "travel") else ["[%s] %s" % (kind, label)])
                if sig == "JR_RELOAD_SOFT_LOCK":
                    still = sorted(f for f in nxt[1] for it, m in j.items.items()
                                   if m.get("witness_flag") == f and it not in nxt[2])
                    rep.findings.append(_f("journey.reload", "critical", "reload after " + (path[-2] if len(path) > 1 else "start"),
                                           "loading this save loses %s; the journey can no longer be finished%s" % (
                                               what, ("; the save still says " + ", ".join(still)) if still else ""),
                                           sig, lost=what, path=path))
                elif sig == "JR_LOST_CRITICAL_ITEM":
                    item = what.split(":")[0]
                    tail = "" if cause == label else "; %s then saves over the last good save" % label
                    rep.findings.append(_f("journey.item_loss", "critical", cause,
                                           "an accident the player can make loses %s for good%s" % (item, tail),
                                           sig, lost=item, path=path))
                else:
                    tail = "" if cause == label else " (%s then saves over the last good save)" % label
                    rep.findings.append(_f("journey.soft_lock", "critical", cause,
                                           "taking this leaves a state the journey can no longer be finished from" + tail,
                                           sig, path=path))

    # ---- save consistency -------------------------------------------------------------------------------
    for it, meta in sorted(j.items.items()):
        wf, spent = meta.get("witness_flag"), meta.get("spent_flag")
        if not meta.get("critical") or not wf:
            continue
        for st in order:
            if wf in st[1] and it not in st[2] and not (spent and spent in st[1]):
                stuck = j.goal_flag is not None and st not in viable_set
                rep.findings.append(_f("journey.save_consistency", "major" if stuck else "minor", "item " + it,
                                       "a reachable state has %s set but no %s, and it was not spent%s" % (
                                           wf, it, "" if stuck else "; a recovery step can still return it"),
                                       "JR_SAVE_INCONSISTENT", item=it, flag=wf, path=_path(parent, st)))
                break

    # ---- dead objectives --------------------------------------------------------------------------------
    producers = {f for s in j.play_steps for f in _list(s, "grants_flags")}
    for o in j.objectives:
        done = o.get("completed_by_flag")
        shown = [st for st in order if set(_list(o, "shown_when_flags")) <= st[1]
                 and not (set(_list(o, "hidden_when_flags")) & st[1]) and done not in st[1]]
        if not shown:
            continue
        if done not in producers or done not in all_f:
            rep.findings.append(_f("journey.dead_objective", "major", "objective " + o["id"],
                                   "is shown to the player but %s is never earned" % done, "JR_DEAD_OBJECTIVE",
                                   path=_path(parent, shown[0])))
    return rep


# ---- rooms -------------------------------------------------------------------------------------------------
def check_rooms(sec: Dict[str, Any]) -> QReport:
    rep = QReport("forge_quality.rooms", sec.get("id", "rooms"))
    rooms = {r["id"]: r for r in sec.get("rooms", [])}
    entry = sec.get("entry") or (next(iter(rooms)) if rooms else "")
    adj: Dict[str, Set[str]] = {r: set() for r in rooms}
    undirected: Dict[str, Set[str]] = {r: set() for r in rooms}
    for c in sec.get("connections", []):
        a, b = c["from"], c["to"]
        adj.setdefault(a, set()).add(b)
        undirected.setdefault(a, set()).add(b)
        undirected.setdefault(b, set()).add(a)
        if c.get("two_way", True):
            adj.setdefault(b, set()).add(a)

    def reach(src: str, g: Dict[str, Set[str]]) -> Set[str]:
        seen, dq = {src}, deque([src])
        while dq:
            cur = dq.popleft()
            for n in g.get(cur, ()):
                if n not in seen:
                    seen.add(n)
                    dq.append(n)
        return seen

    from_entry = reach(entry, adj) if entry else set()
    rev: Dict[str, Set[str]] = {}
    for a, outs in adj.items():
        for b in outs:
            rev.setdefault(b, set()).add(a)
    back_to_entry = reach(entry, rev) if entry else set()
    for rid, r in rooms.items():
        if not r.get("accessible", True):
            continue
        crit = [i for i in r.get("interactions", []) if i.get("critical")]
        if rid not in from_entry:
            rep.findings.append(_f("rooms.unreachable", "critical" if crit else "major", "room " + rid,
                                   "accessible room cannot be reached from %s" % entry, "RM_UNREACHABLE"))
            continue
        if rid not in back_to_entry:
            rep.findings.append(_f("rooms.no_return", "critical", "room " + rid,
                                   "the player can get into this room but has no way back to %s" % entry, "RM_NO_RETURN"))
        if not (r.get("purpose") or "").strip():
            rep.findings.append(_f("rooms.purpose", "major", "room " + rid,
                                   "accessible room has no stated purpose (job, story, resource, shortcut, rest, view)",
                                   "RM_NO_PURPOSE"))
        dead_end = rid != entry and len(undirected.get(rid, ())) <= 1
        if dead_end and r.get("optional", True) and not crit and not (r.get("payoff") or "").strip():
            rep.findings.append(_f("rooms.payoff", "major", "room " + rid,
                                   "optional dead end with nothing at the end of it", "RM_DEAD_END_NO_PAYOFF"))
        for i in crit:
            ap, ex = i.get("approach", {}), i.get("exit", {})
            if not ap.get("reachable", True) or int(ap.get("stand_points", 1)) <= 0:
                rep.findings.append(_f("rooms.approach", "critical", "%s/%s" % (rid, i["id"]),
                                       "critical interaction has no place to stand and use it", "RM_CRITICAL_NO_APPROACH",
                                       reason=ap.get("reason")))
            if not ex.get("reachable", True):
                rep.findings.append(_f("rooms.exit", "critical", "%s/%s" % (rid, i["id"]),
                                       "after using this critical interaction the player cannot walk away",
                                       "RM_CRITICAL_NO_EXIT", reason=ex.get("reason")))
    rep.measurements.update({"rooms": len(rooms), "reachable": len(from_entry)})
    return rep


def _sections(doc: Dict[str, Any], key: str) -> List[Dict[str, Any]]:
    v = doc.get(key)
    if v is None:
        return []
    return list(v) if isinstance(v, list) else [v]


def run(doc: Dict[str, Any]) -> List[QReport]:
    return [check_journey(s) for s in _sections(doc, "journey")] + [check_rooms(s) for s in _sections(doc, "rooms")]
