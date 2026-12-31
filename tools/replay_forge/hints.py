"""Does each RILL teaching line point at the thing that finishes its beat? Read from the authoring code; nothing is run."""
import json
import math
import re
from pathlib import Path

A = "Ziptide/Assets/Ziptide/"
NUM = r"(-?[\d.]+)f?"


def text(root, path):
    return (Path(root) / A / path).read_text(encoding="utf-8-sig")


def nums(pattern, s):
    m = re.search(pattern, s)
    assert m, pattern
    return tuple(float(x) for x in m.groups())


def vec(name):
    return name + r" new Vector3\(%s, %s, %s\)" % (NUM, NUM, NUM)


def lines(root):
    return dict(re.findall(r'Cue\("(TUT_\w+)",\s*"([^"]*)"\)', text(root, "Editor/Patching/RillLineAuthor.cs")))


def flat(a, b):
    return round(math.dist((a[0], a[2]), (b[0], b[2])), 1)


def bunk(root):
    """Where the keepsake goes, where the papers go, and why the keepsake misses the bunk."""
    author, layout, job = (text(root, "Editor/Patching/" + f) for f in ("FirstHourSurfaceAuthor.cs", "WorldLayoutLibrary.cs", "WorldJobLibrary.cs"))
    wanted = re.search(r'FindNamedTransform\(scene, "(\w+)"\)', author).group(1)
    prefix = re.search(r'Cube\(districtRoot, "(\w+)" \+ lm\.name', text(root, "Editor/Patching/CityBuilder.cs")).group(1)
    x, y, z, height, width = nums(r'landmark: \("Bunk", new Vector3\(%s, %s, %s\), %s, %s\)' % ((NUM,) * 5), layout)
    right, forward, up = nums(r"keepsakeAt = origin \+ right \* %s \+ forward \* %s \+ Vector3\.up \* %s;" % ((NUM,) * 3), author)
    papers = nums(r'Pickup\("guild_manifest", ' + vec("").strip(), job)
    keepsake = (right, up, forward)               # the W000 spawn sits at the origin, unrotated
    return {"looksFor": wanted, "actualName": prefix + "Bunk", "found": wanted == prefix + "Bunk",
            "keepsakeAt": keepsake, "keepsakeToBunkM": flat(keepsake, (x, y, z)), "papersToBunkM": flat(papers, (x, y, z)),
            "bunkTopM": height, "keepsakeHeightIfNameFixedM": round(height + 0.09, 2)}


def city(root):
    """How far the scan and shooting hints are from the things they mean."""
    patcher = text(root, "Editor/Patching/ScenePatcherToxicCity.cs")
    pack = text(root, "Content/Worlds/Packs/ToxicCity_WorldPack.asset")
    spawn = nums(r"markerId: player\n\s+localPosition: \{x: %s, y: %s, z: %s\}" % ((NUM,) * 3), pack)
    relay = nums(r"machineId: signal_relay\n(?:.*\n)*?\s+localPosition: \{x: %s, y: %s, z: %s\}" % ((NUM,) * 3), pack)
    add = lambda o: tuple(a + b for a, b in zip(spawn, o))
    kiosk = add(nums(r'"DispatchKiosk", spawnPos \+ ' + vec("").strip(), patcher))
    target = add(nums(r"target\.transform\.position = spawnPos \+ " + vec("").strip(), patcher))
    rules = text(root, "Multiplayer/Runtime/PvpRules.cs")
    scanner = next(p for p in (Path(root) / A / "Gameplay/Runtime").rglob("WristScanner.cs")).read_text(encoding="utf-8-sig")
    beats = {b["id"]: b for b in json.loads((Path(root) / "docs/first_hour/first_hour_beats.json").read_text())["beats"]}
    return {"kioskToRelayM": flat(kiosk, relay), "relayToTargetM": flat(relay, target), "scanRangeM": nums(r"scanRange = " + NUM, scanner)[0],
            "scanHoldS": nums(r"LocatorHoldSeconds = " + NUM, rules)[0], "scanCooldownS": nums(r"LocatorCooldownSeconds = " + NUM, rules)[0],
            "scanHintAfterS": beats["FH_SCAN_FAULT"]["hesitationSeconds"]}


def report(root):
    return {"lines": lines(root), "bunk": bunk(root), "city": city(root)}
