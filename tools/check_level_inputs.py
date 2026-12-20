"""Check both the proposed Git tree and local Unity output without modifying either."""
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ASSETS = "Ziptide/Assets/Ziptide/"
GATE = "tools/level_invariants_gate.py"


def check(root, label):
    print(f"Checking {label} level inputs", flush=True)
    report = ROOT / "Builds" / "Reports" / f"level_invariants_{label}.json"
    return subprocess.run([sys.executable, str(root / GATE), "--strict",
                           "--json-report", str(report)], cwd=root).returncode


def main():
    # Unity can rewrite tracked assets or add local packs. A working-tree-only
    # pass can therefore disagree with the exact files about to be committed.
    paths = subprocess.check_output(
        ["git", "ls-files", "-z", "--", GATE, ASSETS + "Content/City",
         ASSETS + "Content/Worlds/Packs", ASSETS + "Scenes", "Ziptide/Assets/Scenes",
         "Ziptide/ProjectSettings/EditorBuildSettings.asset"], cwd=ROOT)
    # Transfer routes depend on serialized components and destination GUIDs.
    # Check out actual index blobs so uncommitted local changes cannot supply proof.
    files = [p for p in paths.split(b"\0")
             if p.endswith((b".asset", b".asset.meta", b".unity")) or p == GATE.encode()]
    with tempfile.TemporaryDirectory(prefix="ziptide-levels-") as tmp:
        stage = Path(tmp)
        subprocess.run(["git", "checkout-index", "--prefix=" + stage.as_posix() + "/",
                        "-z", "--stdin"], input=b"\0".join(files) + b"\0", cwd=ROOT, check=True)
        staged = check(stage, "index")
    working = check(ROOT, "working")
    if staged or working:
        print(f"Level checks: index={staged}, working={working}. Inspect both reports in Builds/Reports.")
        print("Stage intended source corrections; inspect generated-only findings separately.")
    return staged or working


if __name__ == "__main__":
    sys.exit(main())
