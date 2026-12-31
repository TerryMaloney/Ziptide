"""Check the content the way a player meets it: can you get there, does the job do what it says, can you hold the thing?

Everything is read from tracked files. The rules copied from C# are small and named, so a changed rule is easy to re-copy:
  helm      CityBuilder.CollectDestinationPacks + ShipBoardingStation.RebuildHelmRows
  boot      TravelCoordinator sends any trip to _Boot to FirstWorldScene
  menu      PlayerMenuRuntime "return to ship" goes to W000 from anywhere
"""
import re
from collections import Counter, defaultdict
from pathlib import Path

from .trace import ASSETS, ROOT, git_files

A = ASSETS + "Ziptide/"
HOME = "W000_DriftIn"
ROWS = 12
LANE = "SpaceLane_Trial"      # made by the bake, never committed
TEST_ROOMS = {"MilestoneA_GrabCube", "D0_City", "SandboxTestLab", "StarterWorld", "PvP_Arena01", "_Boot", LANE, "W011_Undercroft"}
WORK = re.compile(r"\b(Raise|Restart|Repair|Align|Tune|Stabilize|Clear|Seat|Collect|Disable)\b")


def story(repo):
    return sorted(s for s in repo.enabled if s == "ToxicCity" or re.match(r"W0\d\d_", s) and s not in TEST_ROOMS)


def one(text, key):
    m = re.search(r"\n\s+%s: ?(.*)" % key, text)
    return m.group(1).strip() if m else ""


def many(text, key):
    m = re.search(r"\n  %s:((?:\n  - .*(?:\n    .*)*)+)" % key, text)
    return re.split(r"\n  - ", m.group(1))[1:] if m else []


class Repo:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.path = {}
        for f in git_files(root, A + "*.meta"):
            m = re.search(r"guid: (\w+)", (self.root / f).read_text(errors="replace"))
            if m:
                self.path[m.group(1)] = f[:-5]
        self.assets = {f: self.read(f) for f in git_files(root, A + "*.asset")}
        self.scenes = {Path(f).stem: self.read(f) for f in git_files(root, A + "*.unity")}
        self.code = {f: self.read(f) for f in git_files(root, A + "*.cs") if "/Tests/" not in f}
        build = self.read("Ziptide/ProjectSettings/EditorBuildSettings.asset")
        self.enabled = {Path(p).stem for on, p in re.findall(r"enabled: (\d)\n    path: (.*)", build) if on == "1"}

    def read(self, f):
        return (self.root / f).read_text(encoding="utf-8-sig", errors="replace")

    def script(self, name):
        return next(g for g, f in self.path.items() if f.endswith("/%s.cs" % name))

    def saved(self, scene, script):
        """Saved copies of one component in a scene."""
        g = "guid: " + self.script(script)
        return [d for d in self.scenes[scene].split("\n--- ") if g in d]

    def linked(self, text):
        return [self.path[g] for g in re.findall(r"guid: (\w+), type: 2", text) if g in self.path]


def packs(repo):
    """Every destination, by asset path."""
    out = {}
    for f, t in repo.assets.items():
        if one(t, "packId"):
            job = [x for x in repo.linked("\n".join(many(t, "jobs")))]
            grants = many(t, "flagsGranted") + [one(repo.assets[j], "completionFlag") for j in job]
            out[f] = {"id": one(t, "packId"), "scene": one(t, "sceneName"), "needs": many(t, "flagsRequired"), "grants": [g for g in grants if g]}
    return out


def helm(all_packs, enabled, here, rows=ROWS, story_only=False):
    """The rows a ship's helm shows, and the rows it drops, in the game's own order."""
    ok = [p for f, p in all_packs.items() if f.startswith(A + "Content/Worlds/Packs/") and "Exit" not in Path(f).name
          and p["scene"] in enabled and p["scene"] != here and not (story_only and p["scene"] in TEST_ROOMS)]
    ok.sort(key=lambda p: p["id"])
    return ok[:rows], ok[rows:]


def travel(repo, rows=ROWS, story_only=False, table=False, arena_door=False):
    """Everywhere a player can get, finishing each world's job on arrival. `table` adds strategy-table missions."""
    ps = packs(repo)
    ps[A + "Content/Worlds/Packs/%s_WorldPack.asset" % LANE] = {"id": "spacelane_trial", "scene": LANE, "needs": [], "grants": []}
    enabled = repo.enabled | {LANE}
    first = re.search(r"FirstWorldScene\s*=\s*(\w+)", repo.code[A + "Core/Runtime/ZiptideConstants.cs"]).group(1)
    assert first == "SceneW000", first
    ways = defaultdict(list)
    for s in enabled:
        if s in repo.scenes:
            for d in repo.saved(s, "WorldTravelStation"):
                ways[s] += [("door", ps[f]) for f in repo.linked(d) if f in ps]
            if repo.saved(s, "ShipBoardingStation"):
                ways[s] += [("helm", p) for p in helm(ps, enabled, s, rows, story_only)[0]]
            for d in repo.saved(s, "ProximityTravelTrigger"):
                ways[s].append(("walk-through", {"scene": one(d, "destinationSceneName"), "needs": [one(d, "requiredFlag")] if one(d, "requiredFlag") else []}))
        ways[s].append(("menu", {"scene": HOME, "needs": []}))
    ways[HOME].append(("cast-off", {"scene": LANE, "needs": []}))
    ways[LANE].append(("door", {"scene": "ToxicCity", "needs": []}))
    if table:
        seeds = re.findall(r'SceneName = "(\w+)"', repo.code[A + "Multiplayer/Runtime/Conquest/ConquestGalaxy.cs"])
        ways["SandboxTestLab"] += [("strategy table", {"scene": s, "needs": []}) for s in seeds]
    if arena_door:
        ways["PvP_Arena01"].append(("door", {"scene": "Arena_Cistern", "needs": []}))
    grants = defaultdict(set)
    for f, p in ps.items():
        if "Exit" not in Path(f).name:
            grants[p["scene"]] |= set(p["grants"])
    seen, flags, how = {HOME}, set(grants[HOME]), {HOME: "start"}
    while True:
        new = [(s, k, p["scene"]) for s in sorted(seen) for k, p in ways[s] if set(p["needs"]) <= flags]
        new = [(s, k, HOME if d == "_Boot" else d) for s, k, d in new]
        new = [x for x in new if x[2] not in seen and x[2] in enabled]
        if not new:
            break
        s, k, d = new[0]
        seen.add(d)
        flags |= grants[d]
        how[d] = "%s from %s" % (k, s)
    return {"reached": how, "missed": sorted(enabled - seen - {"_Boot"}), "flags": flags}


def way_out(repo):
    """Where each world's own exits lead, without the menu."""
    ps, out = packs(repo), {}
    for s in sorted(repo.enabled - {"_Boot"}):
        doors = [ps[f]["scene"] for d in repo.saved(s, "WorldTravelStation") for f in repo.linked(d) if f in ps]
        out[s] = {"ship": bool(repo.saved(s, "ShipBoardingStation")), "doors": doors}
    return out


def jobs(repo):
    """Each job step: what the text tells the player to do, and what the game waits for."""
    out = []
    for f, t in sorted(repo.assets.items()):
        if not one(t, "sceneName") or not many(t, "jobs") or not re.search(r"/(W0\d\d_\w+|ToxicCity)_WorldPack", f):
            continue
        for j in repo.linked("\n".join(many(t, "jobs"))):
            for n, s in enumerate(repo.linked("\n".join(many(repo.assets[j], "steps"))), 1):
                body = repo.assets[s]
                kind = Path(repo.path[re.search(r"m_Script: .*guid: (\w+)", body).group(1)]).stem.replace("StepDefinition", "")
                label = one(body, "stepLabel")
                out.append({"world": one(t, "sceneName"), "step": n, "text": label, "waitsFor": kind,
                            "walkOnly": kind == "GoToMarker" and bool(WORK.search(label))})
    return out


def items(repo):
    """Where each item can be picked up: placed in a scene or pack, on an arena pad, or made by game code."""
    code = {f: t for f, t in repo.code.items() if "/Runtime/" in f}
    out = {}
    for f, t in repo.assets.items():
        if "/Resources/Items/" not in f:
            continue
        i = one(t, "itemId") or one(t, "id")
        word = re.compile(r"\b%s\b" % re.escape(i))
        # WeaponSpec-style tables name items without making them; a maker calls ItemFactory.Create in the same file.
        out[i] = {"scenes": sorted(s for s, x in repo.scenes.items() if word.search(x)),
                  "packs": sorted(Path(g).stem for g, x in repo.assets.items() if "/Packs/" in g and word.search(x)),
                  "code": sorted(Path(g).name for g, x in code.items() if '"%s"' % i in x and "ItemFactory.Create(" in x)}
    return out


def money(repo):
    """What pays out and what costs something."""
    earn, cost = set(), Counter()
    for f, t in repo.assets.items():
        earn |= set(re.findall(r"\n\s+(?:- )?resourceId: (\w+)", t))
        for d in many(t, "sockets"):
            m = re.search(r"buildCost: (\d+)", d)
            if m:
                cost["%s credits" % m.group(1)] += 1
    spend = {Path(f).name: re.findall(r"RewardRouter\.TrySpend\([^,]+, [^,]+, ([^,]+),", t) for f, t in repo.code.items() if "/Runtime/" in f}
    return {"earned": sorted(earn), "spendCalls": {k: v for k, v in sorted(spend.items()) if v}, "sockets": dict(cost)}


def lines(repo):
    """RILL and Cal lines that nothing in the game can set off."""
    # The bake rebuilds the whole library from this file; the committed asset is an older, shorter copy.
    text = repo.code[A + "Editor/Patching/RillLineAuthor.cs"].split("List<RillLine> BuildLines()")[1]
    text = re.sub(r'(?m)(?<![:"])//.*$', "", text)
    names = dict(re.findall(r'const string (\w+)\s*=\s*"([^"]+)"', "\n".join(t for f, t in repo.code.items() if "/Core/Runtime/" in f)))
    calls = re.findall(r'(?m)^\s*(?:Cal)?(Enter|Flag|Gate|FollowUp|Cue)\("(\w+)",\s*(?:"([^"]*)"|(?:\w+\.)*(\w+))', text)
    rows = [(kind, i, key or names.get(const, const)) for kind, i, key, const in calls]
    spoken = sum(len(re.findall(r'"(?:[^"\\]|\\.)*"', b)) for b in re.findall(r"Bounds\((.*?)\);", text, re.S))
    given = {g for p in packs(repo).values() for g in p["grants"]}
    for t in repo.assets.values():
        given |= set(re.findall(r"\n\s+(?:- )?(?:flagOnCollect|completionFlag): (\w+)", t))
    # generous: any flag that running code names outside the flag list and the reading side counts as settable
    code = "\n".join(t for f, t in repo.code.items() if "/Runtime/" in f)
    given |= {names.get(a, a) or b for a, b in re.findall(r'SetFlag\(\s*(?:(?:\w+\.)*([A-Z]\w+)|"(\w+)")', code)}
    given |= {names.get(a, a) or b for a, b in re.findall(r'(?:grantsFlag|flagOnCollect) = (?:(?:\w+\.)*([A-Z]\w+)|"(\w+)")', "\n".join(repo.code.values()))}
    given |= set(re.findall(r'"([A-Z_]+)"', "".join(re.findall(r'"setsFlags": \[([^\]]*)\]', repo.read("docs/first_hour/first_hour_beats.json")))))
    scenes = repo.enabled | {LANE, "W011_Undercroft", "Cavern_TestLab"}
    silent = [{"id": i, "needs": key} for kind, i, key in rows
              if (kind in ("Flag", "FollowUp") and key not in given) or (kind in ("Enter", "Gate") and key != "*" and key not in scenes)]
    return {"count": len(rows) + spoken, "voiced": len(re.findall(r"voClip\s*=", text)), "neverSetOff": silent}


def report(repo=None):
    repo = repo or Repo()
    ps = packs(repo)
    routes = {"asBuilt": travel(repo), "withStrategyTable": travel(repo, table=True), "helmStoryWorldsOnly": travel(repo, story_only=True),
              "helmMoreRows": travel(repo, rows=99), "bothFixes": travel(repo, story_only=True, arena_door=True)}
    doc = {"travel": {k: {"reached": v["reached"], "missed": v["missed"]} for k, v in routes.items()},
           "helm": {s: {"shown": [p["id"] for p in a], "dropped": [p["id"] for p in b]}
                    for s in sorted(repo.enabled) if repo.saved(s, "ShipBoardingStation") for a, b in [helm(ps, repo.enabled, s)]},
           "wayOut": way_out(repo), "jobs": jobs(repo), "items": items(repo), "money": money(repo), "lines": lines(repo),
           "soundFiles": [Path(f).name for f in git_files(repo.root, A + "*") if re.search(r"\.(wav|ogg|mp3|aiff?)$", f)]}
    return doc
