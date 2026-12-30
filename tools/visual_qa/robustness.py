"""Measure how the check behaves when captures are noisy or shifted (synthetic only).

Perturbs the 'after' images of chosen fixture cases with seeded per-channel noise (a stand-in for
dithering, compression or temporal AA jitter) and with whole-image pixel shifts (a stand-in for a
camera that is not exactly re-posed), then reruns the check. It reports which codes appear, so false
positives and lost detections can be read off. Results describe this prototype on flat synthetic
images, not ZIPTIDE captures.
"""

from __future__ import annotations

import json
import random
import shutil
import tempfile
from pathlib import Path

from .png import Image, read_png, write_png
from .report import run_pair

NOISE = (0, 5, 10, 15, 20, 25, 30)
SHIFTS = (0, 1, 2)
CASES = ("01_good_retexture_stereo", "02_target_unchanged", "04_hidden_under_slab", "06_visible_one_eye_only")


def _noisy(img: Image, amp: int, seed: int) -> Image:
    rng = random.Random(seed)
    px = [tuple(max(0, min(255, c + rng.randint(-amp, amp))) for c in p) for p in img.px]
    return Image(img.width, img.height, px)


def _shifted(img: Image, dx: int) -> Image:
    w = img.width
    px = [img.px[y * w + min(w - 1, max(0, x - dx))] for y in range(img.height) for x in range(w)]
    return Image(w, img.height, px)


def run(fixtures: Path) -> list:
    rows = []
    for case in CASES:
        src = Path(fixtures) / case
        for kind, values in (("noise", NOISE), ("shift_px", SHIFTS)):
            for v in values:
                if v == 0 and kind == "shift_px":
                    continue
                with tempfile.TemporaryDirectory() as tmp:
                    dst = Path(tmp) / case
                    shutil.copytree(src, dst)
                    after = json.loads((dst / "after.json").read_text(encoding="utf-8"))
                    for i, (eye, files) in enumerate(sorted(after["eyes"].items())):
                        img = read_png(dst / files["color"])
                        img = _noisy(img, v, 1000 + i) if kind == "noise" else _shifted(img, v)
                        write_png(dst / files["color"], img)
                    rep = run_pair(dst / "before.json", dst / "after.json")
                codes = sorted({f["code"] for f in rep["findings"] if f["severity"] in ("fail", "warn")})
                rows.append({"case": case, "perturbation": kind, "amount": v, "verdict": rep["verdict"], "codes": codes})
    return rows


def to_markdown(rows: list) -> str:
    out = ["| Case | Perturbation | Amount | Verdict | Fail/warn codes |", "|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['case']} | {r['perturbation']} | {r['amount']} | {r['verdict']} | {', '.join(r['codes']) or 'none'} |")
    return "\n".join(out) + "\n"
