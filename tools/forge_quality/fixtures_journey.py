"""Journey and room fixtures for Pilot 27 priority 3.

journey_passing   the first-hour route as the design describes it, with the fixes this pilot proposes
                  (story items kept in the save, a lost-and-found return for each critical item, the gate to
                  W002 behind the seated key, W002's exit to the home ship, development warps on their own save).
journey_failing   eleven copies of that route, each broken in one place, plus a broken room layout.
journey_github_model
                  what the GitHub copy of the code does (static source analysis, every element cites a file).
                  GPT's local checkout may already differ: every finding in it needs local confirmation.

Every node cites where it came from. Nothing here invents audio, flags, jobs or rewards for a real world:
flag names are the ones in Ziptide/Assets/Ziptide/Core/Runtime/ZiptideFlags.cs or the design doc, and the
synthetic ones in the broken copies are marked as such.
"""

from __future__ import annotations

import copy
from typing import Any, Dict, List

DESIGN = "docs/design/FIRST_HOUR_DIRECTORS_CUT.md"
FLAGS = "Ziptide/Assets/Ziptide/Core/Runtime/ZiptideFlags.cs"


def _prov(name: str, kind: str = "fixture") -> Dict[str, Any]:
    note = ("synthetic journey, not exported from Unity" if kind == "fixture"
            else "model written from the GitHub copy of the code; GPT's local checkout may differ")
    return {"input_kind": kind, "fixture": name, "note": note}


_ITEMS = {
    "artifact_half_a": {"form": "holdable", "critical": True, "witness_flag": "ARTIFACT_HALF_A",
                        "spent_flag": "ARTIFACT_JOINED"},
    "artifact_half_b": {"form": "holdable", "critical": True, "witness_flag": "ARTIFACT_HALF_B",
                        "spent_flag": "ARTIFACT_JOINED"},
    "artifact_key": {"form": "holdable", "critical": True, "witness_flag": "ARTIFACT_JOINED",
                     "spent_flag": "KEY_SEATED"},
}

_MILESTONES = [
    {"id": "home", "flag": "FIRST_HOUR_STARTED"},
    {"id": "orbital_salvage", "flag": "ARTIFACT_HALF_A"},
    {"id": "toxic_city_job", "flag": "FIRST_JOB_COMPLETE"},
    {"id": "second_half", "flag": "ARTIFACT_HALF_B"},
    {"id": "joined_key", "flag": "ARTIFACT_JOINED"},
    {"id": "departure", "flag": "KEY_SEATED"},
    {"id": "w002_cistern", "flag": "W002_COMPLETE"},
    {"id": "return_home", "flag": "FIRST_HOUR_COMPLETE"},
]


def _first_hour() -> Dict[str, Any]:
    """The design's first hour, with the proposed fixes. Each step says where it comes from."""
    steps: List[Dict[str, Any]] = [
        {"id": "new_game", "at": "W000_ship", "kind": "objective", "forbid_flags": ["FIRST_HOUR_STARTED"],
         "grants_flags": ["FIRST_HOUR_STARTED"], "critical": True, "guidance": "title menu", "saves": True,
         "source": DESIGN + " §5 min 0-2"},
        {"id": "coupler_repair", "at": "W000_ship", "kind": "interaction", "requires_flags": ["FIRST_HOUR_STARTED"],
         "forbid_flags": ["COUPLER_REPAIRED"], "grants_flags": ["COUPLER_REPAIRED"], "critical": True,
         "guidance": "RILL line + panel sheen", "source": DESIGN + " §5 min 2-10 (flag name is this model's)"},
        {"id": "salvage_find", "at": "SpaceLane", "kind": "pickup", "forbid_flags": ["ARTIFACT_HALF_A"],
         "grants_flags": ["ARTIFACT_HALF_A"], "grants_items": ["artifact_half_a"], "critical": True,
         "guidance": "FindGlow beacon on the wreck", "source": DESIGN + " §2.1; SpaceSalvageItemRuntime.cs"},
        {"id": "accept_contract", "at": "W001", "kind": "objective", "forbid_flags": ["FIRST_JOB_ACCEPTED"],
         "grants_flags": ["FIRST_JOB_ACCEPTED"], "critical": True, "guidance": "Dispatch board",
         "source": DESIGN + " §3"},
        {"id": "finish_contract", "at": "W001", "kind": "reward", "requires_flags": ["FIRST_JOB_ACCEPTED"],
         "forbid_flags": ["FIRST_JOB_COMPLETE"], "grants_flags": ["FIRST_JOB_COMPLETE", "ARTIFACT_HALF_B"],
         "grants_items": ["artifact_half_b"], "reward": {"credits": "per job asset"}, "critical": True,
         "guidance": "job markers", "saves": True,
         "source": DESIGN + " §2.2 (the paperweight is payment in kind)"},
        {"id": "join_halves", "kind": "join", "requires_held": ["artifact_half_a", "artifact_half_b"],
         "forbid_flags": ["ARTIFACT_JOINED"], "consumes_items": ["artifact_half_a", "artifact_half_b"],
         "grants_flags": ["ARTIFACT_JOINED"], "grants_items": ["artifact_key"], "critical": True,
         "guidance": "RILL ARTIFACT_JOIN_HINT after 25 s", "saves": True,
         "source": DESIGN + " §2.3; ArtifactJoinRuntime.cs"},
        {"id": "seat_key", "at": "W001_berth", "kind": "seat", "requires_held": ["artifact_key"],
         "forbid_flags": ["KEY_SEATED"], "consumes_items": ["artifact_key"], "grants_flags": ["KEY_SEATED"],
         "critical": True, "guidance": "beacon thread to the coupler socket", "saves": True,
         "source": DESIGN + " §2.4-2.5; KeySocketRuntime.cs"},
        {"id": "restart_pumps", "at": "W002", "kind": "reward", "requires_flags": ["KEY_SEATED"],
         "forbid_flags": ["W002_COMPLETE"], "grants_flags": ["W002_COMPLETE"],
         "reward": {"credits": 60, "mineral": 5}, "critical": True, "guidance": "job markers", "saves": True,
         "source": "Editor/Patching/WorldJobLibrary.cs W002_DryCistern"},
        {"id": "changed_ship_payoff", "at": "W000_ship", "kind": "objective",
         "requires_flags": ["KEY_SEATED", "W002_COMPLETE"], "forbid_flags": ["FIRST_HOUR_COMPLETE"],
         "grants_flags": ["FIRST_HOUR_COMPLETE"], "critical": True, "guidance": "RILL + holo-map", "saves": True,
         "source": DESIGN + " §2.7; docs/first_hour/first_hour_beats.json FH_CHANGED_SHIP_PAYOFF"},
        # proposed fix: a lost critical story item returns to a known place (AFFORDANCE_SHEEN_AND_LOST_ITEMS.md)
        {"id": "return_half_a", "kind": "recovery", "requires_flags": ["ARTIFACT_HALF_A"],
         "forbid_flags": ["ARTIFACT_JOINED"], "forbid_items": ["artifact_half_a"], "grants_items": ["artifact_half_a"],
         "guidance": "ship lost-and-found shelf", "source": "proposed: docs/design/AFFORDANCE_SHEEN_AND_LOST_ITEMS.md"},
        {"id": "return_half_b", "kind": "recovery", "requires_flags": ["ARTIFACT_HALF_B"],
         "forbid_flags": ["ARTIFACT_JOINED"], "forbid_items": ["artifact_half_b"], "grants_items": ["artifact_half_b"],
         "guidance": "ship lost-and-found shelf", "source": "proposed"},
        {"id": "return_key", "kind": "recovery", "requires_flags": ["ARTIFACT_JOINED"], "forbid_flags": ["KEY_SEATED"],
         "forbid_items": ["artifact_key"], "grants_items": ["artifact_key"], "guidance": "beacon thread points at it",
         "source": "proposed"},
        # accidents the player can make
        {"id": "drop_key_in_canal", "at": "W001", "kind": "hazard", "hazard": True, "requires_items": ["artifact_key"],
         "removes_items": ["artifact_key"], "source": "canal water in W001"},
        {"id": "dev_warp", "kind": "dev", "dev_only": True, "available_in": ["editor", "development"],
         "separate_profile": True, "source": "Gameplay/Runtime/DevTools/DevWarp.cs"},
    ]
    travel = [
        {"id": "cast_off", "from": "W000_ship", "to": "SpaceLane", "requires_flags": ["COUPLER_REPAIRED"],
         "forbid_flags": ["KEY_SEATED"], "source": "ShipCastOffRuntime.cs (gate suppressed until the key)"},
        {"id": "lane_to_toxic_city", "from": "SpaceLane", "to": "W001", "requires_flags": ["ARTIFACT_HALF_A"],
         "source": "ArtifactThreadTests.TheSalvageLegHasAnOnwardExit"},
        {"id": "hangar_walk", "from": "W001", "to": "W001_berth", "source": DESIGN + " §2.4"},
        {"id": "berth_to_city", "from": "W001_berth", "to": "W001", "source": DESIGN + " §2.4"},
        {"id": "first_ziptide", "from": "W001_berth", "to": "W002", "requires_flags": ["KEY_SEATED"],
         "source": DESIGN + " §2.5"},
        {"id": "boarding_to_w002", "from": "W001_berth", "to": "W002", "requires_flags": ["KEY_SEATED"],
         "source": "proposed: W002 pack flagsRequired gains KEY_SEATED"},
        {"id": "w002_leave", "from": "W002", "to": "W000_ship", "source": "proposed: W002 exit pack to W000_DriftIn"},
        {"id": "toxic_city_to_home", "from": "W001", "to": "W000_ship", "source": "ToxicCityExit_WorldPack.asset"},
        {"id": "home_to_toxic_city", "from": "W000_ship", "to": "W001", "requires_flags": ["ARTIFACT_HALF_A"],
         "source": "W000_DriftInExit_WorldPack.asset"},
    ]
    return {
        "id": "first_hour",
        "source": DESIGN,
        "start": {"location": "W000_ship"},
        "items": copy.deepcopy(_ITEMS),
        "persistence": {"flags": "at_save_points",
                        "items_on_reload": ["artifact_half_a", "artifact_half_b", "artifact_key"],
                        "items_on_travel": "holster_only", "reload_location": "saved"},
        "steps": steps,
        "travel": travel,
        "objectives": [
            {"id": "find_the_hum", "shown_when_flags": ["ARTIFACT_HALF_A"], "completed_by_flag": "ARTIFACT_HALF_B",
             "guidance": "contract on the Dispatch board"},
            {"id": "join_the_halves", "shown_when_flags": ["ARTIFACT_HALF_A", "ARTIFACT_HALF_B"],
             "completed_by_flag": "ARTIFACT_JOINED", "guidance": "RILL hint"},
            {"id": "follow_the_beacon", "shown_when_flags": ["ARTIFACT_JOINED"], "completed_by_flag": "KEY_SEATED",
             "guidance": "beacon thread"},
            {"id": "restart_the_pumps", "shown_when_flags": ["KEY_SEATED"], "completed_by_flag": "W002_COMPLETE",
             "guidance": "job markers"},
            {"id": "go_home", "shown_when_flags": ["W002_COMPLETE"], "completed_by_flag": "FIRST_HOUR_COMPLETE",
             "guidance": "exit gate"},
        ],
        "milestones": copy.deepcopy(_MILESTONES),
        "allowed_out_of_order": [["toxic_city_job", "second_half"]],
    }


def _step(j: Dict[str, Any], sid: str) -> Dict[str, Any]:
    return next(s for s in j["steps"] if s["id"] == sid)


def _drop_recovery(j: Dict[str, Any]) -> None:
    j["steps"] = [s for s in j["steps"] if s.get("kind") != "recovery"]


def _broken_journeys() -> List[Dict[str, Any]]:
    out = []

    def variant(name, why):
        j = _first_hour()
        j["id"] = "first_hour:" + name
        j["broken"] = why
        out.append(j)
        return j

    j = variant("missing_prereq", "seat_key also needs BEACON_FOLLOWED (synthetic), which nothing grants")
    _step(j, "seat_key").setdefault("requires_flags", []).append("BEACON_FOLLOWED")

    j = variant("circular", "join needs BERTH_UNLOCKED (synthetic), which only unlocks after the join")
    _step(j, "join_halves").setdefault("requires_flags", []).append("BERTH_UNLOCKED")
    j["steps"].append({"id": "unlock_berth", "requires_flags": ["ARTIFACT_JOINED"], "grants_flags": ["BERTH_UNLOCKED"],
                       "guidance": "door", "source": "synthetic"})

    j = variant("not_holdable", "the second half is absorbed into the inventory on pickup and never held")
    j["items"]["artifact_half_b"]["form"] = "abstract"
    j["items"]["artifact_half_b"]["note"] = "a collectible pickup that destroys itself on grab"

    j = variant("reload_loses_items", "carried items are not in the save and nothing returns them")
    j["persistence"]["items_on_reload"] = "none"
    _drop_recovery(j)
    j["steps"] = [s for s in j["steps"] if not s.get("hazard")]
    j["persistence"]["items_on_travel"] = "all"

    j = variant("lost_in_canal", "the key can fall in the canal and nothing returns it")
    _drop_recovery(j)
    j["persistence"]["items_on_travel"] = "all"

    j = variant("duplicate_reward", "the W002 job has no latch; the contract reward is kept before its latch is saved")
    _step(j, "restart_pumps")["forbid_flags"] = []
    fc = _step(j, "finish_contract")
    fc["reward_persists"] = "immediate"
    fc["saves"] = False

    j = variant("dead_objective", "an objective waits for PUMP_LOG_READ (synthetic), which nothing grants")
    j["objectives"].append({"id": "read_the_pump_log", "shown_when_flags": ["KEY_SEATED"],
                            "completed_by_flag": "PUMP_LOG_READ", "guidance": "log slate"})

    j = variant("missing_guidance", "nothing points the player at the key socket")
    _step(j, "seat_key")["guidance"] = ""

    j = variant("out_of_order", "the berth's boarding station reaches W002 once the Toxic City job is done")
    next(t for t in j["travel"] if t["id"] == "boarding_to_w002")["requires_flags"] = ["FIRST_JOB_COMPLETE"]
    _step(j, "restart_pumps")["requires_flags"] = []

    j = variant("dev_shortcut", "a warp that gives the first half's flag without the item, in release, on the real save")
    d = _step(j, "dev_warp")
    d.update({"available_in": ["editor", "development", "release"], "separate_profile": False,
              "writes_profile": True, "grants_flags": ["ARTIFACT_HALF_A"]})

    j = variant("soft_lock", "the second half can be sold to the Dockmaster's shop and never comes back")
    _drop_recovery(j)
    j["persistence"]["items_on_travel"] = "all"
    j["steps"] = [s for s in j["steps"] if not s.get("hazard")]
    j["steps"].append({"id": "sell_paperweight", "at": "W001", "requires_items": ["artifact_half_b"],
                       "consumes_items": ["artifact_half_b"], "grants_flags": ["PAPERWEIGHT_SOLD"],
                       "forbid_flags": ["PAPERWEIGHT_SOLD"], "source": "synthetic"})
    return out


def _rooms(broken: bool) -> Dict[str, Any]:
    rooms = [
        {"id": "Dock", "purpose": "arrival and ship berth"},
        {"id": "Hall", "purpose": "hub to the job rooms"},
        {"id": "Storage", "optional": True, "purpose": "loot", "payoff": "" if broken else "scrap cache + log slate"},
        {"id": "Office", "purpose": "" if broken else "contract board"},
        {"id": "Pit", "optional": True, "purpose": "drop shortcut", "payoff": "ore node"},
        {"id": "Control", "purpose": "pump controls", "interactions": [
            {"id": "pump_valve", "critical": True,
             "approach": {"reachable": not broken, "stand_points": 0 if broken else 3,
                          "reason": "console flush against the wall" if broken else None},
             "exit": {"reachable": not broken, "reason": "door closes behind the player" if broken else None}}]},
        {"id": "Sealed", "purpose": "future content", "accessible": broken},
    ]
    connections = [
        {"from": "Dock", "to": "Hall"},
        {"from": "Hall", "to": "Storage"},
        {"from": "Hall", "to": "Office"},
        {"from": "Hall", "to": "Control"},
        {"from": "Hall", "to": "Pit", "two_way": not broken},
    ]
    if not broken:
        connections += [{"from": "Office", "to": "Pit"}, {"from": "Pit", "to": "Control"}]
    return {"id": "pump_works" + ("_broken" if broken else ""), "entry": "Dock", "rooms": rooms,
            "connections": connections}


def journey_passing() -> Dict[str, Any]:
    return {"schema": "ziptide.quality_export.v1", "provenance": _prov("journey_passing"),
            "journey": [_first_hour()], "rooms": [_rooms(False)]}


def journey_failing() -> Dict[str, Any]:
    return {"schema": "ziptide.quality_export.v1", "provenance": _prov("journey_failing"),
            "journey": _broken_journeys(), "rooms": [_rooms(True)]}


# ---- the GitHub copy, as static source analysis -------------------------------------------------------------
GH = "TerryMaloney/Ziptide@main "


def _github_model(fixed: bool) -> Dict[str, Any]:
    """fixed=False: the GitHub copy as it stands. fixed=True: the same with the two route fixes applied (the
    second half made a holdable item, W002's exit pointed home), to show what is still wrong after them."""
    items = copy.deepcopy(_ITEMS)
    if not fixed:
        items["artifact_half_b"]["form"] = "abstract"
        items["artifact_half_b"]["note"] = ("ToxicCity_WorldPack collectibles -> JobDirector.CreateCollectibles -> "
                                            "CollectibleRuntime.OnGrabbed sets the flag and destroys the object; "
                                            "nothing creates an artifact_half_b item")
    steps = [
        {"id": "salvage_find", "at": "SpaceLane", "forbid_flags": ["ARTIFACT_HALF_A"],
         "grants_flags": ["ARTIFACT_HALF_A"], "grants_items": ["artifact_half_a"], "critical": True,
         "guidance": "FindGlow", "source": GH + "Gameplay/Runtime/Story/SpaceSalvageItemRuntime.cs"},
        {"id": "toxic_city_contract", "at": "ToxicCity", "forbid_flags": ["toxiccity_complete"],
         "grants_flags": ["toxiccity_complete", "FIRST_JOB_COMPLETE"], "reward": {"credits": "job asset"},
         "critical": True, "guidance": "job markers", "saves": True,
         "source": GH + "Content/Jobs/ToxicCity_Contract.asset (completionFlag toxiccity_complete)"},
        {"id": "humming_half_pickup", "at": "ToxicCity", "grants_flags": ["ARTIFACT_HALF_B"],
         "grants_items": ["artifact_half_b"], "forbid_flags": ["ARTIFACT_JOINED"], "critical": True,
         "guidance": "floating label 'the humming half'",
         "source": GH + "Content/Worlds/Packs/ToxicCity_WorldPack.asset collectibles[0]"},
        {"id": "join_halves", "requires_held": ["artifact_half_a", "artifact_half_b"],
         "forbid_flags": ["ARTIFACT_JOINED"], "consumes_items": ["artifact_half_a", "artifact_half_b"],
         "grants_flags": ["ARTIFACT_JOINED"], "grants_items": ["artifact_key"], "critical": True,
         "guidance": "RILL ARTIFACT_JOIN_HINT", "source": GH + "Gameplay/Runtime/Story/ArtifactJoinRuntime.cs"},
        {"id": "seat_key", "at": "ToxicCity_berth", "requires_held": ["artifact_key"], "forbid_flags": ["KEY_SEATED"],
         "consumes_items": ["artifact_key"], "grants_flags": ["KEY_SEATED"], "critical": True,
         "guidance": "BeaconThreadRuntime", "source": GH + "Gameplay/Runtime/Story/KeySocketRuntime.cs; "
                                                          "Editor/Patching/CityBuilder.cs AddKeySocketAndBeacon"},
        {"id": "w002_pumps", "at": "W002_DryCistern", "requires_flags": ["toxiccity_complete"],
         "forbid_flags": ["W002_COMPLETE"], "grants_flags": ["W002_COMPLETE"], "reward": {"credits": 60, "mineral": 5},
         "critical": True, "guidance": "job markers", "saves": True,
         "source": GH + "Editor/Patching/WorldJobLibrary.cs W002_DryCistern"},
        {"id": "changed_ship_payoff", "at": "W000_DriftIn", "requires_flags": ["KEY_SEATED", "W002_COMPLETE"],
         "forbid_flags": ["FIRST_HOUR_COMPLETE"], "grants_flags": ["FIRST_HOUR_COMPLETE"], "critical": True,
         "guidance": "holo-map", "saves": True,
         "source": GH + "docs/first_hour/first_hour_beats.json FH_CHANGED_SHIP_PAYOFF"},
        {"id": "dev_warp", "dev_only": True, "available_in": ["editor", "development"], "writes_profile": True,
         "source": GH + "Gameplay/Runtime/DevTools/DevWarp.cs -> TravelCoordinator.cs:201 AutosaveNow(\"travel\")"},
    ]
    travel = [
        {"id": "cast_off", "from": "W000_DriftIn", "to": "SpaceLane", "forbid_flags": ["KEY_SEATED"],
         "source": GH + "ArtifactThreadTests.TheFirstLaunchIsACastOff_NotAZiptide"},
        {"id": "lane_onward", "from": "SpaceLane", "to": "ToxicCity",
         "source": GH + "ArtifactThreadTests.TheSalvageLegHasAnOnwardExit"},
        {"id": "toxic_city_exit", "from": "ToxicCity", "to": "W000_DriftIn",
         "source": GH + "ToxicCityExit_WorldPack.asset sceneName W000_DriftIn"},
        {"id": "w000_exit", "from": "W000_DriftIn", "to": "ToxicCity",
         "source": GH + "W000_DriftInExit_WorldPack.asset sceneName ToxicCity"},
        {"id": "to_berth", "from": "ToxicCity", "to": "ToxicCity_berth", "source": "same scene"},
        {"id": "from_berth", "from": "ToxicCity_berth", "to": "ToxicCity", "source": "same scene"},
        {"id": "boarding_station", "from": "ToxicCity_berth", "to": "W002_DryCistern",
         "requires_flags": ["toxiccity_complete"],
         "source": GH + "CityBuilder.AddBoardingStation + W002_DryCistern_WorldPack flagsRequired [toxiccity_complete]"},
        {"id": "first_ziptide", "from": "ToxicCity_berth", "to": "W002_DryCistern", "requires_flags": ["KEY_SEATED"],
         "source": GH + "KeySocketRuntime.ArmTheTide"},
        {"id": "w002_leave", "from": "W002_DryCistern", "to": "W000_DriftIn" if fixed else "MilestoneA_GrabCube",
         "source": GH + "W002_DryCisternExit_WorldPack.asset sceneName MilestoneA_GrabCube (SceneTestRoom); "
                        "the test room scene references no world pack"},
    ]
    return {
        "id": "github_first_hour" + ("_after_two_route_fixes" if fixed else ""),
        "source": "static source analysis of the GitHub copy; confirm every finding against GPT's local checkout",
        "start": {"location": "W000_DriftIn", "flags": ["FIRST_HOUR_STARTED"],
                  "source": GH + "docs/first_hour/first_hour_beats.json FH_BOOT_READY sets FIRST_HOUR_STARTED"},
        "items": items,
        "persistence": {"flags": "at_save_points", "items_on_reload": "none", "items_on_travel": "holster_only",
                        "reload_location": "saved",
                        "source": GH + "Gameplay/Runtime/Inventory/InventoryState.cs (static list, holstered only); "
                                       "Core/Runtime/Persistence/PlayerProfile.cs has no carried-item field"},
        "steps": steps,
        "travel": travel + [{"id": "dev_warp_travel", "from": "*", "to": "*", "dev_only": True,
                             "available_in": ["editor", "development"], "autosave": True,
                             "source": GH + "DevWarp.cs routes through TravelCoordinator"}],
        "milestones": [
            {"id": "home", "flag": "FIRST_HOUR_STARTED"},
            {"id": "orbital_salvage", "flag": "ARTIFACT_HALF_A"},
            {"id": "toxic_city_job", "flag": "toxiccity_complete"},
            {"id": "second_half", "flag": "ARTIFACT_HALF_B"},
            {"id": "joined_key", "flag": "ARTIFACT_JOINED"},
            {"id": "departure", "flag": "KEY_SEATED"},
            {"id": "w002_cistern", "flag": "W002_COMPLETE"},
            {"id": "return_home", "flag": "FIRST_HOUR_COMPLETE"},
        ],
        "allowed_out_of_order": [["toxic_city_job", "second_half"]],
    }


def journey_github_model() -> Dict[str, Any]:
    return {"schema": "ziptide.quality_export.v1", "provenance": _prov("journey_github_model", "source"),
            "journey": [_github_model(False), _github_model(True)]}


# what each broken copy must raise (tests check each copy on its own)
VARIANT_EXPECTED: Dict[str, List[str]] = {
    "missing_prereq": ["JR_MISSING_PREREQ", "JR_GOAL_UNREACHABLE"],
    "circular": ["JR_CIRCULAR", "JR_GOAL_UNREACHABLE"],
    "not_holdable": ["JR_ITEM_NOT_HOLDABLE", "JR_GOAL_UNREACHABLE"],
    "reload_loses_items": ["JR_RELOAD_SOFT_LOCK", "JR_SAVE_INCONSISTENT"],
    "lost_in_canal": ["JR_LOST_CRITICAL_ITEM"],
    "duplicate_reward": ["JR_DUPLICATE_REWARD"],
    "dead_objective": ["JR_DEAD_OBJECTIVE"],
    "missing_guidance": ["JR_MISSING_GUIDANCE"],
    "out_of_order": ["JR_OUT_OF_ORDER"],
    "dev_shortcut": ["JR_DEV_SHORTCUT_IN_RELEASE", "JR_DEV_SHORTCUT_WRITES_SAVE", "JR_DEV_SHORTCUT_INCONSISTENT"],
    "soft_lock": ["JR_SOFT_LOCK"],
}

EXPECTED: Dict[str, List[str]] = {
    "journey_failing": sorted({s for v in VARIANT_EXPECTED.values() for s in v} | {
        "JR_UNREACHABLE_STEP", "RM_CRITICAL_NO_APPROACH", "RM_CRITICAL_NO_EXIT", "RM_DEAD_END_NO_PAYOFF",
        "RM_NO_PURPOSE", "RM_NO_RETURN", "RM_UNREACHABLE"}),
    "journey_passing": [],
    # a record of what the GitHub copy does today; update it when GPT confirms or changes the local code
    "journey_github_model": ["JR_DEV_SHORTCUT_WRITES_SAVE", "JR_GOAL_UNREACHABLE", "JR_ITEM_NOT_HOLDABLE",
                             "JR_LOST_CRITICAL_ITEM", "JR_OUT_OF_ORDER", "JR_RELOAD_SOFT_LOCK", "JR_SAVE_INCONSISTENT",
                             "JR_UNREACHABLE_STEP"],
}
ALL = {
    "journey_failing": journey_failing,
    "journey_passing": journey_passing,
    "journey_github_model": journey_github_model,
}
