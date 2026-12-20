"""Tests for the Game Forge lesson validation and reconciliation tools.

Most of these try to get something past the checker that was not earned: confidence above its
evidence, a lesson that contradicts another, a check that does not exist, evidence from another
branch or an older build passing as current, a gap closed by static analysis, history quietly
deleted. Each must be caught. lessons.json is GPT's and not in the repository, so every lessons
file here is synthetic.
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import forge_lessons_gate as gate  # noqa: E402
from forge_lessons import core  # noqa: E402

REPO = TOOLS_DIR.parent
CONTRACT = core.load_contract()
class FlatLessons(unittest.TestCase):
    def test_list_is_not_also_attempt_history(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "index.json"
            p.write_text(json.dumps([{"id":"legacy", "attemptId":"original"}]))
            lessons, attempts = core.load_lessons(p, CONTRACT)
            self.assertEqual([x.id for x in lessons], ["legacy"])
            self.assertEqual(attempts, [])
    def test_category_ids_follow_baseline(self):
        baseline = core.load_json(REPO / "docs/production/game_forge/baseline.json")
        self.assertEqual(set(CONTRACT["categoryIds"]), set(baseline["checks"]))

HEAD = "a" * 40
OLD = "b" * 40
SIDE = "c" * 40
GONE = "d" * 40


class FakeOracle:
    """HEAD descends from OLD; SIDE is on another branch; GONE is unknown."""

    def __init__(self, changed: list[str] | None = None):
        self._changed = changed or []

    def head(self) -> str:
        return HEAD

    def branch(self) -> str:
        return "main"

    def dirty(self) -> bool:
        return False

    def known(self, commit: str) -> bool:
        return commit in (HEAD, OLD, SIDE)

    def is_ancestor(self, commit: str, head: str) -> bool:
        return commit in (OLD, HEAD)

    def changed(self, commit: str, head: str, paths: list[str]) -> list[str]:
        return [p for p in self._changed if any(p.startswith(x.rstrip("*")) for x in paths)]


def lesson(lid: str, attempt: str = "A1", **over) -> dict:
    data = {
        "id": lid, "attemptId": attempt, "recordedAt": "2026-12-01", "recordedBy": "gpt",
        "statement": f"lesson {lid}", "status": "active", "confidence": "high",
        "evidence": [{"kind": "measured_editmode", "ref": "Ziptide.Tests.EditMode.X.Y",
                      "provenance": {"commit": HEAD, "branch": "main"}}],
        "applicability": {"worlds": ["W001"], "categories": ["F07"]},
        "exceptions": [],
    }
    data.update(over)
    return data


def attempt(aid: str, consulted=None, defects=None, started="2026-12-10", scope=None) -> dict:
    return {"id": aid, "startedAt": started, "scope": scope or {"worlds": ["W001"]},
            "consulted": consulted if consulted is not None else [], "defects": defects or []}


def load(lessons: list[dict], attempts: list[dict] | None = None):
    return ([core.normalise_lesson(x, CONTRACT) for x in lessons],
            [core.normalise_attempt(x, CONTRACT) for x in attempts or []])


def codes(found) -> list[str]:
    return [f.code for f in found]


class CaptureAndEvidence(unittest.TestCase):
    def test_sound_lesson_passes(self):
        les, att = load([lesson("L1")], [attempt("A1")])
        self.assertEqual([f for f in core.check_lessons(les, att, CONTRACT) if f.level == core.ERROR], [])

    def test_attempt_without_lessons_is_refused(self):
        les, att = load([lesson("L1", attempt="A1")], [attempt("A1"), attempt("A2")])
        self.assertIn("NO_LESSON_CAPTURED", codes(core.check_lessons(les, att, CONTRACT)))

    def test_more_than_five_lessons_per_attempt_is_refused(self):
        les, att = load([lesson(f"L{i}") for i in range(6)], [attempt("A1")])
        self.assertIn("TOO_MANY_LESSONS", codes(core.check_lessons(les, att, CONTRACT)))

    def test_missing_fields_are_named(self):
        raw = lesson("L1")
        del raw["exceptions"], raw["applicability"]
        found = core.check_lessons(*load([raw]), CONTRACT)
        self.assertEqual(sorted(f.message for f in found if f.code == "FIELD_MISSING"),
                         ["lesson has no applicability", "lesson has no exceptions"])

    def test_design_intent_cannot_carry_high_confidence(self):
        raw = lesson("L1", evidence=[{"kind": "design_intent", "ref": "plan"}])
        self.assertIn("CONFIDENCE_ABOVE_EVIDENCE", codes(core.check_lessons(*load([raw]), CONTRACT)))

    def test_numeric_confidence_is_capped_too(self):
        raw = lesson("L1", confidence=0.95, evidence=[{"kind": "static_analysis", "ref": "read"}])
        self.assertIn("CONFIDENCE_ABOVE_EVIDENCE", codes(core.check_lessons(*load([raw]), CONTRACT)))

    def test_human_review_alone_is_not_high(self):
        raw = lesson("L1", evidence=[{"kind": "human_review", "ref": "Terry"}])
        self.assertIn("CONFIDENCE_ABOVE_EVIDENCE", codes(core.check_lessons(*load([raw]), CONTRACT)))

    def test_report_of_a_local_fix_is_low(self):
        raw = lesson("L1", confidence="medium", evidence=[{"kind": "reported", "ref": "Terry relayed GPT"}])
        self.assertIn("CONFIDENCE_ABOVE_EVIDENCE", codes(core.check_lessons(*load([raw]), CONTRACT)))

    def test_measured_evidence_needs_provenance(self):
        raw = lesson("L1", evidence=[{"kind": "measured_playmode", "ref": "run"}])
        self.assertIn("EVIDENCE_UNPINNED", codes(core.check_lessons(*load([raw]), CONTRACT)))

    def test_unmeasured_evidence_cannot_grade_itself(self):
        raw = lesson("L1", confidence="medium", evidence=[{"kind": "static_analysis", "ref": "read", "pass": True}])
        self.assertIn("UNMEASURED_VERDICT", codes(core.check_lessons(*load([raw]), CONTRACT)))

    def test_unknown_evidence_kind_and_status(self):
        raw = lesson("L1", status="done", evidence=[{"kind": "vibes", "ref": "x"}])
        found = codes(core.check_lessons(*load([raw]), CONTRACT))
        self.assertIn("EVIDENCE_KIND", found)
        self.assertIn("STATUS_UNKNOWN", found)

    def test_duplicate_ids_and_dangling_successor(self):
        found = codes(core.check_lessons(*load([lesson("L1"), lesson("L1", supersededBy="L9")]), CONTRACT))
        self.assertIn("DUPLICATE_ID", found)
        self.assertIn("SUCCESSOR_MISSING", found)

    def test_unrecorded_search_is_a_warning(self):
        att = attempt("A1")
        del att["consulted"]
        found = core.check_lessons(*load([lesson("L1")], [att]), CONTRACT)
        self.assertIn(("WARN", "SEARCH_NOT_RECORDED"), [(f.level, f.code) for f in found])


class GptShapedFile(unittest.TestCase):
    def test_aliases_and_keyed_container(self):
        data = {"entries": {"G-1": {"attempt": "run-3", "createdAt": "2026-12-15", "lesson": "Rig before animating",
                                     "state": "active", "confidence": 0.6,
                                     "evidence": [{"kind": "static_analysis", "ref": "pilot 13 notes"}],
                                     "appliesTo": {"assetClasses": ["creature"]}, "notWhen": [], "owner": "gpt"}},
                "runs": [{"attempt_id": "run-3", "date": "2026-12-15", "lessonsConsulted": []}]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "lessons.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            lessons, attempts = core.load_lessons(path, CONTRACT)
        les = lessons[0]
        self.assertEqual((les.id, les.attempt_id, les.status, les.confidence), ("G-1", "run-3", "active", "medium"))
        self.assertEqual(les.applicability["assetClasses"], ["creature"])
        self.assertEqual(les.unknown_fields, ["owner"])
        self.assertEqual(attempts[0].id, "run-3")
        self.assertEqual(core.check_lessons(lessons, attempts, CONTRACT), [])


class Search(unittest.TestCase):
    def test_scope_matching(self):
        les, _ = load([lesson("L1"), lesson("L2", applicability={"worlds": ["W002"]}),
                       lesson("L3", applicability={}), lesson("L4", status="retired")])
        got = [x.id for x in core.applicable(les, {"worlds": ["W001"]})]
        self.assertEqual(sorted(got), ["L1", "L3"])

    def test_path_globs(self):
        les, _ = load([lesson("L1", applicability={"paths": ["tools/hero_evidence/**"]})])
        self.assertEqual(len(core.applicable(les, {"paths": ["tools/hero_evidence/core.py"]})), 1)
        self.assertEqual(len(core.applicable(les, {"paths": ["Ziptide/Assets/x.cs"]})), 0)

    def test_skipped_lesson_is_flagged(self):
        les, att = load([lesson("L1", attempt="A0"), lesson("L2", attempt="A1")], [attempt("A1", consulted=[])])
        self.assertEqual([(f.subject, f.message.split()[1]) for f in core.search_gaps(les, att)], [("A1", "L1")])

    def test_lesson_newer_than_attempt_is_not_required(self):
        les, att = load([lesson("L1", attempt="A0", recordedAt="2026-12-20")], [attempt("A1", started="2026-12-10")])
        self.assertEqual(core.search_gaps(les, att), [])

    def test_matching_exception_excuses_the_lesson(self):
        raw = lesson("L1", attempt="A0", exceptions=[{"when": {"worlds": ["W001"]}, "why": "W001 has no water"}])
        les, att = load([raw], [attempt("A1")])
        self.assertEqual(core.search_gaps(les, att), [])
        self.assertEqual(core.exception_hits(les[0], {"worlds": ["W001"]}), ["W001 has no water"])
        self.assertEqual(core.exception_hits(les[0], {}), [])


class Contradictions(unittest.TestCase):
    def pair(self, ra, rb, **over_b):
        a = lesson("L1", recommendation=ra)
        b = lesson("L2", recommendation=rb, **over_b)
        return codes(core.contradictions(load([a, b])[0]))

    def test_do_versus_avoid(self):
        self.assertEqual(self.pair({"action": "bake_lod", "polarity": "do"}, {"action": "bake_lod", "polarity": "avoid"}),
                         ["CONTRADICTION"])

    def test_disjoint_scope_is_not_a_contradiction(self):
        self.assertEqual(self.pair({"action": "bake_lod", "polarity": "do"}, {"action": "bake_lod", "polarity": "avoid"},
                                   applicability={"worlds": ["W002"]}), [])

    def test_named_exception_resolves_it(self):
        self.assertEqual(self.pair({"action": "bake_lod", "polarity": "do"}, {"action": "bake_lod", "polarity": "avoid"},
                                   exceptions=["L1"]), [])

    def test_numeric_ranges(self):
        lo = {"action": "tris", "polarity": "do", "op": "<=", "value": 10000, "unit": "tris"}
        self.assertEqual(self.pair(lo, dict(lo, op=">=", value=20000)), ["CONTRADICTION"])
        self.assertEqual(self.pair(lo, dict(lo, op=">=", value=10000)), [])
        self.assertEqual(self.pair(dict(lo, op="<"), dict(lo, op=">=", value=10000)), ["CONTRADICTION"])
        self.assertEqual(self.pair(lo, dict(lo, op=">=", value=20000, unit="verts")), [])

    def test_superseded_lessons_do_not_contradict(self):
        self.assertEqual(self.pair({"action": "x", "polarity": "do"}, {"action": "x", "polarity": "avoid"},
                                   status="superseded", supersededBy="L1"), [])


class Obsolete(unittest.TestCase):
    def run_obsolete(self, lessons, **kw):
        return codes(core.obsolete(load(lessons)[0], date(2026, 12, 18), **kw))

    def test_superseded_but_still_active(self):
        self.assertIn("OBSOLETE_SUPERSEDED", self.run_obsolete([lesson("L1", supersededBy="L2"), lesson("L2")]))

    def test_predecessor_still_active(self):
        self.assertIn("OBSOLETE_PREDECESSOR_ACTIVE", self.run_obsolete([lesson("L1"), lesson("L2", supersedes=["L1"])]))

    def test_review_overdue(self):
        self.assertEqual(self.run_obsolete([lesson("L1", reviewBy="2026-12-01")]), ["REVIEW_OVERDUE"])

    def test_paths_that_no_longer_exist(self):
        found = self.run_obsolete([lesson("L1", applicability={"paths": ["tools/no_such_tool_*.py"]})], repo_root=REPO)
        self.assertEqual(found, ["OBSOLETE_PATHS"])

    def test_unknown_category(self):
        self.assertEqual(self.run_obsolete([lesson("L1")], categories={"F01"}), ["OBSOLETE_CATEGORY"])

    def test_all_measured_evidence_from_another_branch(self):
        raw = lesson("L1", evidence=[{"kind": "measured_editmode", "ref": "x", "provenance": {"commit": SIDE}}])
        state = lambda ev: core.provenance_state(ev.get("provenance"), {"commit": HEAD}, FakeOracle())[0]  # noqa: E731
        self.assertEqual(self.run_obsolete([raw], evidence_state=state, contract=CONTRACT), ["EVIDENCE_NOT_CURRENT"])


class Promotion(unittest.TestCase):
    def test_recurring_defect_without_check(self):
        les, att = load([lesson("L1", defectSignature="zip-teleport")],
                        [attempt("A1", defects=["zip-teleport"]), attempt("A2", defects=["zip-teleport"])])
        found, cands = core.promotion(les, att, CONTRACT, REPO)
        self.assertEqual(codes(found), ["PROMOTE"])
        self.assertEqual(cands[0]["attempts"], ["A1", "A2"])

    def test_single_attempt_is_not_enough(self):
        les, att = load([lesson("L1", defectSignature="sig")], [attempt("A1", defects=["sig"])])
        self.assertEqual(core.promotion(les, att, CONTRACT, REPO)[1], [])

    def test_design_intent_does_not_count_toward_recurrence(self):
        raws = [lesson(f"L{i}", attempt=f"A{i}", confidence="low", defectSignature="sig",
                       evidence=[{"kind": "design_intent", "ref": "plan"}]) for i in range(3)]
        self.assertEqual(core.promotion(*load(raws), CONTRACT, REPO)[1], [])

    def test_named_check_must_exist(self):
        raw = lesson("L1", defectSignature="sig", automatedCheck={"type": "gate", "ref": "tools/not_a_gate.py"})
        self.assertIn("CHECK_MISSING", codes(core.promotion(*load([raw]), CONTRACT, REPO)[0]))
        raw = lesson("L1", defectSignature="sig",
                     automatedCheck={"type": "python_test", "ref": "tools/tests/test_forge_lessons_gate.py::Nope.test_nope"})
        self.assertIn("CHECK_MISSING", codes(core.promotion(*load([raw]), CONTRACT, REPO)[0]))

    def test_existing_check_covers_the_defect(self):
        raw = lesson("L1", defectSignature="sig", automatedCheck={
            "type": "python_test", "ref": "tools/tests/test_forge_lessons_gate.py::Promotion.test_existing_check_covers_the_defect"})
        les, att = load([raw], [attempt("A1", defects=["sig"]), attempt("A2", defects=["sig"])])
        found, cands = core.promotion(les, att, CONTRACT, REPO)
        self.assertEqual((found, cands), ([], []))


class Effectiveness(unittest.TestCase):
    def build(self, used_hits, used_n, skip_hits, skip_n):
        atts = []
        for i in range(used_n):
            atts.append(attempt(f"U{i}", consulted=["L1"], defects=["sig"] if i < used_hits else []))
        for i in range(skip_n):
            atts.append(attempt(f"S{i}", consulted=[], defects=["sig"] if i < skip_hits else []))
        return core.effectiveness(*load([lesson("L1", attempt="A0", defectSignature="sig")], atts), CONTRACT)[0]

    def test_small_samples_stay_incomplete(self):
        self.assertEqual(self.build(0, 2, 2, 2)["verdict"], core.INCOMPLETE)

    def test_prevents(self):
        row = self.build(0, 4, 3, 4)
        self.assertEqual((row["verdict"], row["rateWhenConsulted"], row["rateWhenNotConsulted"]), (core.PREVENTS, 0.0, 0.75))

    def test_no_effect(self):
        self.assertEqual(self.build(2, 4, 2, 4)["verdict"], core.NO_EFFECT)

    def test_attempts_outside_scope_or_before_lesson_are_ignored(self):
        atts = [attempt(f"X{i}", consulted=[], defects=["sig"], scope={"worlds": ["W002"]}) for i in range(5)]
        atts += [attempt(f"E{i}", consulted=[], defects=["sig"], started="2026-11-01") for i in range(5)]
        row = core.effectiveness(*load([lesson("L1", defectSignature="sig")], atts), CONTRACT)[0]
        self.assertEqual((row["notConsulted"], row["verdict"]), (0, core.INCOMPLETE))


class Provenance(unittest.TestCase):
    def state(self, prov, build_sensitive=False, changed=None, **cur):
        current = {"commit": HEAD, **cur}
        return core.provenance_state(prov, current, FakeOracle(changed), build_sensitive)[0]

    def test_same_commit(self):
        self.assertEqual(self.state({"commit": HEAD}), core.CURRENT)
        self.assertEqual(self.state({"commit": HEAD[:12]}), core.CURRENT)

    def test_no_commit(self):
        self.assertEqual(self.state(None), core.UNVERIFIABLE)
        self.assertEqual(self.state({"branch": "main"}), core.UNVERIFIABLE)

    def test_dirty_checkout_never_counts(self):
        self.assertEqual(self.state({"commit": HEAD, "dirty": True}), core.UNVERIFIABLE)

    def test_other_branch(self):
        self.assertEqual(self.state({"commit": SIDE, "branch": "gpt/pilot"}), core.OTHER_BRANCH)

    def test_unpushed_commit(self):
        self.assertEqual(self.state({"commit": GONE}), core.UNVERIFIABLE)

    def test_older_commit_with_changed_paths(self):
        prov = {"commit": OLD, "paths": ["Ziptide/Assets/Ziptide/Gameplay/"]}
        self.assertEqual(self.state(prov, changed=["Ziptide/Assets/Ziptide/Gameplay/Zipline.cs"]), core.STALE)
        self.assertEqual(self.state(prov, changed=["docs/x.md"]), core.CURRENT)

    def test_older_commit_without_paths_is_not_assumed_current(self):
        self.assertEqual(self.state({"commit": OLD}), core.STALE)

    def test_asset_changed(self):
        prov = {"commit": HEAD, "assets": {"art/spike.fbx": "1" * 64}}
        self.assertEqual(self.state(prov, assets={"art/spike.fbx": "2" * 64}), core.STALE)

    def test_build_only_matters_for_build_sensitive_kinds(self):
        prov = {"commit": HEAD, "build": "apk-1"}
        self.assertEqual(self.state(prov, build_sensitive=True, build="apk-2"), core.STALE)
        self.assertEqual(self.state(prov, build_sensitive=False, build="apk-2"), core.CURRENT)
        self.assertEqual(self.state({"commit": HEAD}, build_sensitive=True, build="apk-2"), core.STALE)

    def test_stamp_detects_an_edited_result_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = Path(tmp) / "editmode-results.xml"
            res.write_text("<test-run/>", encoding="utf-8")
            side = core.stamp(res, FakeOracle(), build="apk-1")
            self.assertEqual(core.verify_stamp(res, side, {"commit": HEAD, "build": "apk-1"}, FakeOracle())[0], core.CURRENT)
            res.write_text("<test-run result='Passed'/>", encoding="utf-8")
            self.assertEqual(core.verify_stamp(res, side, {"commit": HEAD, "build": "apk-1"}, FakeOracle())[0], core.STALE)


class Gaps(unittest.TestCase):
    def setUp(self):
        self.data = core.load_json(REPO / "docs/production/game_forge/campaign_verification_gaps.json")

    def verdicts(self, kind="measured_playmode", state=core.CURRENT, scenario="GV-VEH-01", world="W001"):
        return {"verdicts": [{"scenario": scenario, "world": world, "status": "PASS", "measured": [{"kind": kind}]}],
                "_provenance": (state, "test")}

    def test_repo_file_is_sound_and_all_open(self):
        found, rows = core.check_gaps(self.data, [], REPO)
        self.assertEqual([f for f in found if f.level == core.ERROR], [])
        self.assertTrue(rows and all(r["status"] == "open" for r in rows))
        ids = {g["id"] for g in self.data["gaps"]}
        self.assertTrue({"CVG-VEH-RECOVERY", "CVG-BRANCH-RETURN", "CVG-MP-RECONNECT"} <= ids)

    def test_closing_without_backing_is_refused(self):
        data = copy.deepcopy(self.data)
        data["gaps"][0]["status"]["W001"] = "closed"
        self.assertIn("GAP_CLOSED_UNBACKED", codes(core.check_gaps(data, [], REPO)[0]))

    def test_closed_gap_needs_a_current_measured_pass_when_verdicts_are_given(self):
        data = copy.deepcopy(self.data)
        gap = data["gaps"][0]
        gap["status"]["W001"] = "closed"
        gap["closedBy"]["W001"] = {"verdictFile": "v.json", "commit": HEAD}
        self.assertIn("GAP_CLOSED_NOT_CURRENT",
                      codes(core.check_gaps(data, [self.verdicts(state=core.OTHER_BRANCH)], REPO)[0]))
        self.assertNotIn("GAP_CLOSED_NOT_CURRENT", codes(core.check_gaps(data, [self.verdicts()], REPO)[0]))

    def test_editmode_pass_cannot_close_a_scene_gap(self):
        found = core.check_gaps(self.data, [self.verdicts(kind="measured_editmode")], REPO)[0]
        self.assertIn("GAP_PASS_NOT_USABLE", codes(found))
        self.assertNotIn("GAP_CAN_CLOSE", codes(found))

    def test_stale_pass_cannot_close(self):
        found = core.check_gaps(self.data, [self.verdicts(state=core.STALE)], REPO)[0]
        self.assertIn("GAP_PASS_NOT_USABLE", codes(found))

    def test_current_measured_pass_is_offered(self):
        self.assertIn("GAP_CAN_CLOSE", codes(core.check_gaps(self.data, [self.verdicts()], REPO)[0]))

    def test_measured_context_and_static_required_kinds_are_refused(self):
        data = copy.deepcopy(self.data)
        data["gaps"][0]["context"].append({"kind": "measured_playmode", "note": "trust me"})
        data["gaps"][1]["requiredKinds"] = ["static_analysis"]
        found = codes(core.check_gaps(data, [], REPO)[0])
        self.assertIn("GAP_CONTEXT_KIND", found)
        self.assertIn("GAP_KINDS", found)


class History(unittest.TestCase):
    def test_deletion_rewrite_and_evidence_removal(self):
        before = load([lesson("L1"), lesson("L2"), lesson("L3")])[0]
        after = load([lesson("L1", statement="changed"), lesson("L3", evidence=[])])[0]
        found = codes(core.history(before, after))
        self.assertIn("HISTORY_DELETED", found)
        self.assertIn("HISTORY_REWRITTEN", found)
        self.assertIn("HISTORY_EVIDENCE_REMOVED", found)

    def test_superseding_and_adding_evidence_are_fine(self):
        before = load([lesson("L1")])[0]
        extra = lesson("L1")["evidence"] + [{"kind": "human_review", "ref": "Terry"}]
        after = load([lesson("L1", status="superseded", supersededBy="L2", evidence=extra), lesson("L2")])[0]
        self.assertEqual(core.history(before, after), [])

    def test_batch_cannot_reuse_an_id(self):
        self.assertEqual(codes(core.merge_preview(load([lesson("L1")])[0], load([lesson("L1")])[0])), ["BATCH_ID_TAKEN"])


class RepoFilesAndCli(unittest.TestCase):
    def quiet(self, argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = gate.main(argv)
        return code, buf.getvalue()

    def test_contract_gaps_and_inbox_are_sound(self):
        self.assertEqual(gate.contract_errors(REPO), [])

    def test_unmeasured_kinds_never_reach_high(self):
        for kind, spec in CONTRACT["evidenceKinds"].items():
            if not spec["measured"]:
                self.assertNotEqual(spec["confidenceCeiling"], "high", kind)

    def test_inbox_batch_has_one_to_five_lessons(self):
        for batch in (REPO / CONTRACT["inboxPath"]).glob("*.json"):
            lessons, attempts = core.load_lessons(batch, CONTRACT)
            self.assertTrue(1 <= len(lessons) <= 5, batch.name)
            self.assertTrue(attempts, batch.name)

    def test_check_without_lessons_file_is_not_an_error(self):
        code, out = self.quiet(["--lessons", "/nonexistent/lessons.json", "check"])
        self.assertEqual(code, 0)
        self.assertIn("LESSONS_NOT_FOUND", out)

    def test_check_fails_on_contradiction(self):
        data = {"lessons": [lesson("L1", recommendation={"action": "x", "polarity": "do"}),
                            lesson("L2", attempt="A2", recommendation={"action": "x", "polarity": "avoid"})]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "lessons.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            code, out = self.quiet(["--lessons", str(path), "check", "--today", "2026-12-18"])
        self.assertEqual(code, 1)
        self.assertIn("CONTRADICTION", out)

    def test_stamp_refuses_to_overwrite_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = Path(tmp) / "r.xml"
            res.write_text("<x/>", encoding="utf-8")
            res.with_name("r.xml.provenance.json").write_text("{}", encoding="utf-8")
            code, out = self.quiet(["stamp", str(res)])
        self.assertEqual(code, 1)
        self.assertIn("refusing to overwrite", out)


if __name__ == "__main__":
    unittest.main()
