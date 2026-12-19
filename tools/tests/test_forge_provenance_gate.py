"""Tests for the provenance gate: fingerprints, tiers and the acceptance matrix."""
from __future__ import annotations

import contextlib
import copy
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import forge_provenance_gate as gate  # noqa: E402
from forge_provenance import fingerprint as fpmod  # noqa: E402
from forge_provenance import matrix as mx  # noqa: E402
from forge_provenance.tiers import Evidence, Target, judge_claim  # noqa: E402

SCOPE = ["Ziptide/Assets"]


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                   check=True, capture_output=True)


class Repo:
    def __init__(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)
        git(self.path, "init", "-q")
        git(self.path, "config", "core.autocrlf", "false")
        self.write("Ziptide/Assets/a.cs", "class A {}\n")
        self.write("Ziptide/Assets/b.asset", "x: 1\n")
        self.write("docs/readme.md", "out of scope\n")
        git(self.path, "add", "-A")
        git(self.path, "commit", "-q", "-m", "init")

    def write(self, rel: str, text: str) -> None:
        p = self.path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def fp(self) -> dict:
        return fpmod.fingerprint(self.path, SCOPE)

    def close(self) -> None:
        self.tmp.cleanup()


def run(*argv: str) -> tuple[int, str]:
    buf, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
        code = gate.main(list(argv))
    return code, buf.getvalue() + err.getvalue()


class FingerprintTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = Repo()

    def tearDown(self) -> None:
        self.repo.close()

    def test_staged_version_never_substitutes_for_actual_working_file(self):
        expected = self.repo.fp()["content_fingerprint"]
        path = "Ziptide/Assets/a.cs"
        self.repo.write(path, "class Staged {}\n")
        git(self.repo.path, "add", path)
        self.assertTrue(self.repo.fp()["worktree_dirty"])
        self.repo.write(path, "class A {}\n")
        result = self.repo.fp()
        self.assertEqual(expected, result["content_fingerprint"])
        self.assertTrue(result["worktree_dirty"])

    def test_clean_tree_is_stable_and_not_dirty(self):
        a, b = self.repo.fp(), self.repo.fp()
        self.assertEqual(a["content_fingerprint"], b["content_fingerprint"])
        self.assertFalse(a["worktree_dirty"])

    def test_out_of_scope_change_does_not_move_fingerprint(self):
        before = self.repo.fp()["content_fingerprint"]
        self.repo.write("docs/readme.md", "changed\n")
        self.assertEqual(before, self.repo.fp()["content_fingerprint"])

    def test_edit_marks_dirty_and_changes_fingerprint(self):
        before = self.repo.fp()["content_fingerprint"]
        self.repo.write("Ziptide/Assets/a.cs", "class A { int x; }\n")
        after = self.repo.fp()
        self.assertTrue(after["worktree_dirty"])
        self.assertIn("Ziptide/Assets/a.cs", after["modified_files"])
        self.assertNotEqual(before, after["content_fingerprint"])

    def test_untracked_create_only_asset_counts(self):
        before = self.repo.fp()["content_fingerprint"]
        self.repo.write("Ziptide/Assets/Resources/Vehicles/tide_skiff.asset", "hover: 0.25\n")
        after = self.repo.fp()
        self.assertTrue(after["worktree_dirty"])
        self.assertIn("Ziptide/Assets/Resources/Vehicles/tide_skiff.asset", after["untracked_files"])
        self.assertNotEqual(before, after["content_fingerprint"])

    def test_committing_a_dirty_tree_keeps_the_fingerprint(self):
        """A local build can be identified before push, and the same id holds after commit."""
        self.repo.write("Ziptide/Assets/a.cs", "class A { int y; }\n")
        self.repo.write("Ziptide/Assets/new.asset", "n: 2\n")
        dirty = self.repo.fp()
        git(self.repo.path, "add", "-A")
        git(self.repo.path, "commit", "-q", "-m", "local work")
        clean = self.repo.fp()
        self.assertEqual(dirty["content_fingerprint"], clean["content_fingerprint"])
        self.assertTrue(dirty["worktree_dirty"])
        self.assertFalse(clean["worktree_dirty"])

    def test_reverting_an_edit_restores_the_fingerprint(self):
        before = self.repo.fp()["content_fingerprint"]
        self.repo.write("Ziptide/Assets/a.cs", "edited\n")
        self.repo.write("Ziptide/Assets/a.cs", "class A {}\n")
        after = self.repo.fp()
        self.assertEqual(before, after["content_fingerprint"])
        self.assertFalse(after["worktree_dirty"])

    def test_deleted_tracked_file_counts(self):
        before = self.repo.fp()["content_fingerprint"]
        (self.repo.path / "Ziptide/Assets/b.asset").unlink()
        after = self.repo.fp()
        self.assertEqual(after["modified_files"].get("Ziptide/Assets/b.asset"), "deleted")
        self.assertNotEqual(before, after["content_fingerprint"])

    def test_same_content_in_two_clones_matches(self):
        other = Repo()
        try:
            self.assertEqual(self.repo.fp()["content_fingerprint"], other.fp()["content_fingerprint"])
        finally:
            other.close()


class TierTests(unittest.TestCase):
    FP = "f" * 64
    APK = "a" * 64

    def ev(self, tier, passed=True, fp=None, dirty=False, build=""):
        return Evidence(tier=tier, claims=["sword.orientation"], passed=passed,
                        content_fingerprint=self.FP if fp is None else fp, worktree_dirty=dirty, build_sha256=build)

    def test_editor_pass_does_not_verify_a_headset_claim(self):
        v = judge_claim("sword.orientation", "real_headset", [self.ev("editor_execution")], Target(self.FP, self.APK))
        self.assertEqual(v.state, "insufficient_tier")
        self.assertEqual(v.best_tier, "editor_execution")

    def test_evidence_for_another_claim_does_not_count(self):
        e = self.ev("real_headset", build=self.APK)
        e.claims = ["sword.sound"]
        v = judge_claim("sword.orientation", "real_headset", [e], Target(self.FP, self.APK))
        self.assertEqual(v.state, "unverified")

    def test_headset_pass_on_matching_build_verifies(self):
        v = judge_claim("sword.orientation", "real_headset", [self.ev("real_headset", build=self.APK)], Target(self.FP, self.APK))
        self.assertEqual(v.state, "verified")

    def test_old_apk_capture_does_not_count(self):
        """The #123 lesson: a capture from an earlier APK must not pass the current build."""
        v = judge_claim("sword.orientation", "real_headset", [self.ev("real_headset", build="b" * 64)], Target(self.FP, self.APK))
        self.assertEqual(v.state, "stale")

    def test_headset_evidence_without_build_hash_is_unverifiable(self):
        v = judge_claim("sword.orientation", "real_headset", [self.ev("real_headset")], Target(self.FP, self.APK))
        self.assertEqual(v.state, "unverified")

    def test_stale_source_does_not_count(self):
        v = judge_claim("sword.orientation", "editor_execution", [self.ev("editor_execution", fp="0" * 64)], Target(self.FP))
        self.assertEqual(v.state, "stale")

    def test_dirty_source_is_local_not_verified(self):
        v = judge_claim("sword.orientation", "editor_execution", [self.ev("editor_execution", dirty=True)], Target(self.FP))
        self.assertEqual(v.state, "verified_local")

    def test_unrecorded_dirty_flag_is_not_assumed_clean(self):
        e = self.ev("editor_execution")
        e.worktree_dirty = None
        v = judge_claim("sword.orientation", "editor_execution", [e], Target(self.FP))
        self.assertEqual(v.state, "unverified")

    def test_missing_target_apk_is_unverified(self):
        ev = self.ev("real_headset", build=self.APK)
        verdict = judge_claim("sword.orientation", "real_headset", [ev], Target(self.FP))
        self.assertEqual(verdict.state, "unverified")

    def test_text_false_is_never_a_pass(self):
        with self.assertRaises(ValueError):
            Evidence.from_json({"tier": "real_headset", "passed": "false"})

    def test_failure_wins(self):
        v = judge_claim("sword.orientation", "editor_execution",
                        [self.ev("editor_execution"), self.ev("editor_execution", passed=False)], Target(self.FP))
        self.assertEqual(v.state, "failed")
        v = judge_claim("sword.orientation", "editor_execution",
                        [self.ev("editor_execution", passed=False), self.ev("rendered")], Target(self.FP))
        self.assertEqual(v.state, "failed")


class MatrixTests(unittest.TestCase):
    def setUp(self) -> None:
        self.data = json.loads((ROOT / "docs/pilot26/acceptance_matrix.json").read_text(encoding="utf-8"))

    def errors(self, data, current=None):
        return [i for i in mx.check_matrix(data, current) if i.level == "error"]

    def test_committed_matrix_is_valid_and_covers_all_15(self):
        self.assertEqual(self.errors(self.data), [])
        ids = [r["defect_id"] for r in self.data["rows"]]
        self.assertEqual(ids, [f"P25-{i:02d}" for i in range(1, 16)])
        for r in self.data["rows"]:
            for f in mx.REQUIRED:
                self.assertIn(f, r)

    def passed_row(self):
        d = copy.deepcopy(self.data)
        r = d["rows"][4]
        r.update(status="passed", evidence_type="real_headset", evidence_location="captures/p26/sword.mp4",
                 required_tier="real_headset", build_hash="c" * 64,
                 source_revision={"base_commit": "1" * 40, "content_fingerprint": "f" * 64, "worktree_dirty": False})
        r["regression_history"] = []
        return d, r

    def test_valid_pass(self):
        d, _ = self.passed_row()
        self.assertEqual(self.errors(d), [])

    def test_pass_on_editor_evidence_is_refused(self):
        d, r = self.passed_row()
        r["evidence_type"] = "editor_execution"
        self.assertTrue(any("needs real_headset" in i.message for i in self.errors(d)))

    def test_pass_on_dirty_tree_must_be_passed_local(self):
        d, r = self.passed_row()
        r["source_revision"]["worktree_dirty"] = True
        self.assertTrue(any("passed_local" in i.message for i in self.errors(d)))
        r["status"] = "passed_local"
        self.assertEqual(self.errors(d), [])

    def test_accepted_needs_terrys_visual(self):
        d, r = self.passed_row()
        r["status"] = "accepted"
        self.assertTrue(any("human_visual" in i.message for i in self.errors(d)))

    def test_pass_without_build_hash_is_refused(self):
        d, r = self.passed_row()
        r["build_hash"] = ""
        self.assertTrue(any("build_hash" in i.message for i in self.errors(d)))

    def test_fail_after_pass_must_be_regressed(self):
        d, r = self.passed_row()
        r["regression_history"] = [{"date": "2026-12-20", "status": "passed"}]
        r["status"] = "failed"
        self.assertTrue(any("regressed" in i.message for i in self.errors(d)))

    def test_pass_on_other_build_warns(self):
        d, _ = self.passed_row()
        issues = mx.check_matrix(d, {"content_fingerprint": "", "build_sha256": "d" * 64})
        self.assertTrue(any(i.level == "warn" and "different build" in i.message for i in issues))

    def test_cli_matrix_check(self):
        code, out = run("matrix-check", str(ROOT / "docs/pilot26/acceptance_matrix.json"))
        self.assertEqual(code, 0, out)
        self.assertIn("15 rows", out)


class StampCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = Repo()
        self.result = self.repo.path / "results" / "spatial.json"
        self.result.parent.mkdir()
        self.result.write_text('{"ok": true}\n', encoding="utf-8")

    def tearDown(self) -> None:
        self.repo.close()

    def args(self, *extra):
        return ("--repo", str(self.repo.path), "--scope", SCOPE[0], *extra)

    def test_stamp_then_verify_current(self):
        code, out = run("stamp", str(self.result), "--tier", "editor_execution", "--claim", "x", *self.args())
        self.assertEqual(code, 0, out)
        code, out = run("verify", str(self.result), *self.args())
        self.assertEqual(code, 0, out)
        self.assertIn("CURRENT", out)

    def test_source_change_makes_result_stale(self):
        run("stamp", str(self.result), "--tier", "editor_execution", *self.args())
        self.repo.write("Ziptide/Assets/a.cs", "class A { changed }\n")
        code, out = run("verify", str(self.result), *self.args())
        self.assertEqual(code, 1)
        self.assertIn("STALE", out)

    def test_edited_result_is_unverifiable(self):
        run("stamp", str(self.result), "--tier", "editor_execution", *self.args())
        self.result.write_text('{"ok": "edited"}\n', encoding="utf-8")
        code, out = run("verify", str(self.result), *self.args())
        self.assertEqual(code, 1)
        self.assertIn("changed after it was stamped", out)

    def test_dirty_stamp_is_local_and_fails_strict(self):
        self.repo.write("Ziptide/Assets/local.asset", "l: 1\n")
        run("stamp", str(self.result), "--tier", "editor_execution", *self.args())
        code, out = run("verify", str(self.result), *self.args())
        self.assertEqual(code, 0, out)
        self.assertIn("CURRENT-LOCAL", out)
        code, _ = run("verify", str(self.result), "--strict", *self.args())
        self.assertEqual(code, 1)

    def test_headset_tier_requires_build(self):
        code, out = run("stamp", str(self.result), "--tier", "real_headset", *self.args())
        self.assertEqual(code, 2)
        self.assertIn("--apk", out)

    def test_apk_hash_mismatch(self):
        apk = self.repo.path / "build.apk"
        apk.write_bytes(b"apk-one")
        run("stamp", str(self.result), "--tier", "packaged_apk", "--apk", str(apk), *self.args())
        apk.write_bytes(b"apk-two")
        code, out = run("verify", str(self.result), "--apk", str(apk), *self.args())
        self.assertEqual(code, 1)
        self.assertIn("BUILD_MISMATCH", out)

    def test_stamp_refuses_overwrite(self):
        run("stamp", str(self.result), "--tier", "simulated", *self.args())
        code, out = run("stamp", str(self.result), "--tier", "simulated", *self.args())
        self.assertEqual(code, 2)
        self.assertIn("refusing", out)


if __name__ == "__main__":
    unittest.main()
