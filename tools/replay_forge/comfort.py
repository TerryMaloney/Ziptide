"""Does the comfort console's turning choice reach the player? Model of three scripts that all drive the same components.

LocomotionDirector.ApplyComfortSettings  switches the turn OBJECTS on and off once, when a preset is picked or a scene loads.
TurnModeCore.ApplySmoothOnlyWhenReady    every 0.10 s: every snap component off, every smooth component on, 75 degrees a second.
LevelStateContract.ResumeLocomotion      on every arrival: every turn component on (undone at the next 0.10 s poll).
"""
import re
from pathlib import Path

BASE = "Ziptide/Assets/Ziptide/"
BOOT = BASE + "Scenes/_Boot.unity"
PREFAB = "Ziptide/Assets/Samples/XR Interaction Toolkit/2.5.4/Starter Assets/Prefabs/XR Origin (XR Rig).prefab"

# (object, component) in the order GetComponentInChildren meets them. The saved boot rig has two smooth components:
# one comes with the sample prefab, on the same object as snap; one was added by our own setup script.
RIGS = {
    "saved_boot_rig": [("SnapTurn", "snap"), ("SnapTurn", "smooth"), ("SmoothTurn", "smooth")],
    "saved_boot_rig_other_order": [("SmoothTurn", "smooth"), ("SnapTurn", "snap"), ("SnapTurn", "smooth")],
    "one_smooth_as_the_build_contract_asks": [("SnapTurn", "snap"), ("SmoothTurn", "smooth")],
}

# Terry, 2026-12-31: smooth turning is the norm; a player who gets motion sick changes the setting.
# Standard is the speed on the headset today. Bold and Cozy are the console's own numbers.
SMOOTH_NORM = {"Cozy": ("snap", 45.0), "Standard": ("smooth", 75.0), "Bold": ("smooth", 120.0)}


def presets(root):
    """Read the dial table from ComfortSettings.cs, so a changed table changes the result."""
    text = (root / BASE / "Core/Runtime/ComfortSettings.cs").read_text(encoding="utf-8").split("Resolve(ComfortPreset preset)")[1]
    out = {}
    for name, part in zip(("Cozy", "Bold", "Standard"), text.split("return new ComfortDialSet(")[1:]):
        get = lambda k: re.search(k + r": ([\w.]+?)f?,", part).group(1)
        out[name] = ("smooth", float(get("smoothTurnSpeed"))) if get("smoothTurn") == "true" else ("snap", float(get("snapTurnAngle")))
    return out


def authority_speed(root):
    f = next((root / BASE).rglob("PlayerSafetyRuntime.cs"))
    return float(re.search(r"DefaultSmoothTurnSpeed = ([\d.]+)f", f.read_text(encoding="utf-8")).group(1))


def stick(rig, dial, speed, obey_preset=False):
    """What the turn stick does after a preset is picked and the authority has polled once (turn input ready)."""
    kind, amount = dial
    active = {o: True for o, _ in rig}
    first = lambda k: next(o for o, c in rig if c == k)
    active[first("smooth")] = kind == "smooth"          # same order as ApplyComfortSettings: smooth, then snap
    active[first("snap")] = kind == "snap"
    if obey_preset:                                     # candidate: still guards input, but serves the preset's kind and speed
        return "%s %g" % (kind, amount) if any(active[o] for o, c in rig if c == kind) else "no turning at all"
    return "smooth %g" % speed if any(active[o] for o, c in rig if c == "smooth") else "no turning at all"


def saved_rig(root):
    """Count the turn components that really are in the saved boot scene."""
    pre, boot = ((root / p).read_text(encoding="utf-8") for p in (PREFAB, BOOT))
    return dict(smooth=pre.count("m_TurnSpeed:") + len(re.findall(r"^  m_TurnSpeed:", boot, re.M)),
                snap=pre.count("m_TurnAmount:") + len(re.findall(r"^  m_TurnAmount:", boot, re.M)))


def unread_dials(root):
    """Dials in the preset table that no other game script ever reads, so choosing a preset cannot change them."""
    base = root / BASE
    table = (base / "Core/Runtime/ComfortSettings.cs").read_text(encoding="utf-8")
    dials = re.findall(r"public readonly \w+ (\w+);", table)
    code = [f.read_text(encoding="utf-8", errors="ignore") for f in base.rglob("*.cs")
            if "/Tests/" not in f.as_posix() and f.name != "ComfortSettings.cs"]
    return [d for d in dials if not any(re.search(r"\.%s\b" % d, c) for c in code)]


def reapplied_on_arrival(root):
    """Does anything call ApplyCurrentToScene, the method that would give a new scene's ziplines the preset cap?"""
    return any(re.search(r"(?<!void )ApplyCurrentToScene\(\)", f.read_text(encoding="utf-8", errors="ignore"))
               for f in (root / BASE).rglob("*.cs") if "/Tests/" not in f.as_posix())


def report(root=Path(__file__).resolve().parents[2]):
    dials, speed = presets(root), authority_speed(root)
    return dict(about="What the console promises against what the stick does. Read from code, not run in Unity.",
                promised={n: "%s %g" % d for n, d in dials.items()},
                smoothNormCandidate={r: {n: stick(c, d, speed, True) for n, d in SMOOTH_NORM.items()} for r, c in RIGS.items()},
                dialsNothingReads=unread_dials(root), ziplineCapReappliedOnArrival=reapplied_on_arrival(root),
                savedBootRigTurnComponents=saved_rig(root),
                happens={r: {n: stick(c, d, speed) for n, d in dials.items()} for r, c in RIGS.items()})
