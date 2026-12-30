"""Tests for the Pilot 63 visual QA prototype.

Run on their own (they are kept out of the shared tools/tests suite on purpose):
    python3 -m unittest discover -s tools/visual_qa/tests -v
"""

from __future__ import annotations

import json
import shutil
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2]
REPO = TOOLS.parent
sys.path.insert(0, str(TOOLS))

import visual_qa_check  # noqa: E402
from visual_qa.capture import CaptureError, load_capture  # noqa: E402
from visual_qa.checks import rotation_delta_deg  # noqa: E402
from visual_qa.png import SIGNATURE, Image, read_png, write_png  # noqa: E402
from visual_qa.report import load_thresholds, run_pair  # noqa: E402

FIXTURES = REPO / "docs" / "production" / "visual_qa" / "fixtures"


class FixtureTests(unittest.TestCase):
    def test_every_case_matches_expected(self):
        rows = visual_qa_check.run_selftest(FIXTURES)
        self.assertEqual(len(rows), 12)
        for r in rows:
            with self.subTest(case=r["case"]):
                self.assertTrue(r["ok"], r)

    def test_fixtures_reproduce(self):
        self.assertEqual(visual_qa_check.main(["verify-fixtures"]), 0)

    def test_naive_diff_is_fooled_where_expected(self):
        rep = run_pair(FIXTURES / "03_unrelated_animation" / "before.json",
                       FIXTURES / "03_unrelated_animation" / "after.json")
        self.assertEqual(rep["naiveWholeFrameDiff"]["mono"]["wouldSay"], "changed")
        self.assertEqual(rep["verdict"], "fail")

    def test_one_eye_case_passes_on_left_eye_alone(self):
        """A mono capture of the left eye cannot see the one-eye problem: the stereo pair is needed."""
        src = FIXTURES / "06_visible_one_eye_only"
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "c"
            shutil.copytree(src, dst)
            for side in ("before", "after"):
                m = json.loads((dst / f"{side}.json").read_text(encoding="utf-8"))
                m["eyes"] = {"mono": m["eyes"]["left"]}
                m.pop("stereo", None)
                for t in m["targets"]:
                    t["fullPixels"] = {"mono": t["fullPixels"]["left"]}
                (dst / f"{side}.json").write_text(json.dumps(m), encoding="utf-8")
            rep = run_pair(dst / "before.json", dst / "after.json")
        codes = {f["code"] for f in rep["findings"] if f["severity"] != "info"}
        self.assertNotIn("target_one_eye_only", codes)
        self.assertNotIn("target_occluded", codes)

    def test_report_lists_input_hashes_and_subjects(self):
        rep = run_pair(FIXTURES / "02_target_unchanged" / "before.json", FIXTURES / "02_target_unchanged" / "after.json")
        self.assertIn("story:people:dockmaster", rep["subjects"])
        self.assertTrue(all(len(i["sha256"]) == 64 for i in rep["inputs"]))
        self.assertTrue(rep["thresholds"]["provisional"])

    def test_check_is_report_only(self):
        case = FIXTURES / "02_target_unchanged"
        argv = ["check", str(case / "before.json"), str(case / "after.json")]
        self.assertEqual(visual_qa_check.main(argv), 0)
        self.assertEqual(visual_qa_check.main(argv + ["--exit-code"]), 1)


class InputTests(unittest.TestCase):
    def _manifest(self, tmp: Path, colour: str) -> Path:
        write_png(tmp / "a.png", Image(2, 2, [(1, 2, 3)] * 4))
        m = {"schema": "ziptide.visual_capture/1", "viewId": "v", "eyes": {"mono": {"color": colour}}}
        path = tmp / "m.json"
        path.write_text(json.dumps(m), encoding="utf-8")
        return path

    def test_refuses_urls_absolute_and_parent_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for bad in ("https://example.com/a.png", "/etc/a.png", "../a.png", "C:/x/a.png", "//server/a.png"):
                with self.subTest(path=bad):
                    with self.assertRaises(CaptureError):
                        load_capture(self._manifest(tmp, bad))
            self.assertEqual(load_capture(self._manifest(tmp, "a.png")).view_id, "v")

    def test_unknown_threshold_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "acc.json"
            p.write_text(json.dumps({"schema": "ziptide.visual_acceptance/1", "thresholds": {"beauty": 9}}))
            with self.assertRaises(ValueError):
                load_thresholds(p)


class PngTests(unittest.TestCase):
    def test_round_trip(self):
        img = Image(3, 2, [(0, 0, 0), (255, 1, 2), (9, 8, 7), (4, 5, 6), (100, 200, 50), (255, 255, 255)])
        with tempfile.TemporaryDirectory() as tmp:
            write_png(Path(tmp) / "x.png", img)
            self.assertEqual(read_png(Path(tmp) / "x.png").px, img.px)

    def test_reads_all_filter_types_and_rgba(self):
        rows = [(1, 2, 3, 255), (10, 20, 30, 255)]
        raw = bytearray()
        prev = bytes(8)
        for ftype in (0, 1, 2, 3, 4):
            line = bytes([c for p in rows for c in p])
            enc = bytearray()
            for x in range(8):
                a = line[x - 4] if x >= 4 else 0
                b = prev[x]
                c = prev[x - 4] if x >= 4 else 0
                pred = {0: 0, 1: a, 2: b, 3: (a + b) >> 1}.get(ftype)
                if ftype == 4:
                    p = a + b - c
                    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                    pred = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                enc.append((line[x] - pred) & 0xFF)
            raw += bytes([ftype]) + enc
            prev = line

        def chunk(t, body):
            return struct.pack(">I", len(body)) + t + body + struct.pack(">I", zlib.crc32(t + body) & 0xFFFFFFFF)

        data = SIGNATURE + chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 5, 8, 6, 0, 0, 0))
        data += chunk(b"IDAT", zlib.compress(bytes(raw))) + chunk(b"IEND", b"")
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "f.png").write_bytes(data)
            img = read_png(Path(tmp) / "f.png")
        self.assertEqual(img.px, [(1, 2, 3), (10, 20, 30)] * 5)


class GeometryTests(unittest.TestCase):
    def test_rotation_delta(self):
        self.assertAlmostEqual(rotation_delta_deg({"yawDeg": 10}, {"yawDeg": 10}), 0.0, places=6)
        self.assertAlmostEqual(rotation_delta_deg({"yawDeg": 0}, {"yawDeg": 30}), 30.0, places=6)
        self.assertAlmostEqual(rotation_delta_deg({"yawDeg": 359}, {"yawDeg": 1}), 2.0, places=6)
        self.assertAlmostEqual(rotation_delta_deg({"pitchDeg": 5}, {"pitchDeg": -5}), 10.0, places=6)


if __name__ == "__main__":
    unittest.main()
