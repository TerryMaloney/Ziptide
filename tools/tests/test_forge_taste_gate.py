"""Tests for the taste ledger (tools/forge_taste, tools/forge_taste_gate.py)."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

import forge_taste_gate as gate  # noqa: E402
from forge_taste import core  # noqa: E402

TODAY = date(2026, 12, 29)


def rec(**over):
    base = {
        "schema": core.SCHEMA, "id": "taste-20261201-001", "decidedOn": "2026-12-01", "decidedBy": "terry",
        "kind": "keep", "domain": "creature", "basis": "terry_supplied",
        "summary": "kept the mechanical biped silhouette", "words": None,
        "subjects": ["hero:spike_stalker"], "options": [], "chosen": [], "rejected": [], "tags": ["silhouette"],
        "source": {"kind": "doc", "ref": "docs/x.md"},
    }
    base.update(over)
    return base


def records(*objs):
    return [core.Record(o, i + 1) for i, o in enumerate(objs)]


def codes(findings, level=core.ERROR):
    return sorted({f.code for f in findings if f.level == level})


class ValidateTests(unittest.TestCase):
    def test_good_record_passes(self):
        self.assertEqual(codes(core.validate(records(rec()), TODAY)), [])

    def test_only_terry_decides(self):
        self.assertIn("DECIDER", codes(core.validate(records(rec(decidedBy="gpt")), TODAY)))

    def test_quoted_basis_needs_words(self):
        self.assertIn("WORDS", codes(core.validate(records(rec(basis="terry_words")), TODAY)))

    def test_words_only_for_quotes(self):
        # An agent can't put paraphrase in the words field and have it read as Terry's.
        f = core.validate(records(rec(basis="agent_record", words="looks cheap")), TODAY)
        self.assertIn("WORDS", codes(f))

    def test_source_required(self):
        self.assertIn("SOURCE", codes(core.validate(records(rec(source={})), TODAY)))

    def test_future_date_refused(self):
        self.assertIn("DATE", codes(core.validate(records(rec(decidedOn="2027-01-02", id="taste-20270102-001")), TODAY)))

    def test_duplicate_ids(self):
        self.assertIn("DUPLICATE_ID", codes(core.validate(records(rec(), rec()), TODAY)))

    def test_pick_needs_two_options_and_valid_chosen(self):
        bad = rec(kind="pick", options=[{"id": "a", "label": "A"}], chosen=["b"])
        self.assertIn("OPTIONS", codes(core.validate(records(bad), TODAY)))
        good = rec(kind="pick", options=[{"id": "a", "label": "A"}, {"id": "b", "label": "B"}], chosen=["b"])
        self.assertEqual(codes(core.validate(records(good), TODAY)), [])

    def test_no_links(self):
        self.assertIn("LINK", codes(core.validate(records(rec(summary="see https://x.y")), TODAY)))

    def test_supersede_unknown(self):
        self.assertIn("SUPERSEDES", codes(core.validate(records(rec(supersedes="taste-20200101-001")), TODAY)))


class LookupTests(unittest.TestCase):
    def setUp(self):
        self.recs = records(
            rec(id="taste-20261201-001", summary="creature walks like a machine, heavy steps", tags=["walk"]),
            rec(id="taste-20261201-002", domain="music", subjects=["W001"], summary="no vocals over the canal bed",
                tags=["music"]),
            rec(id="taste-20261202-001", basis="terry_words", words="Roblox-like, doesn't walk",
                source={"kind": "chat", "ref": "cmsg_x"}, kind="reject", summary="droid rejected",
                subjects=["hero:droid"]),
        )

    def test_similar_ranks_matching_text_first(self):
        hits = core.similar(self.recs, text="heavy creature walk", k=3)
        self.assertEqual(hits[0].record.id, "taste-20261201-001")

    def test_subject_boost(self):
        hits = core.similar(self.recs, subjects=["W001"], k=1)
        self.assertEqual(hits[0].record.id, "taste-20261201-002")

    def test_superseded_left_out(self):
        recs = self.recs + records(rec(id="taste-20261203-001", supersedes="taste-20261201-001",
                                       summary="creature walks light and quick"))
        ids = [h.record.id for h in core.similar(recs, text="creature walks", k=5)]
        self.assertNotIn("taste-20261201-001", ids)
        self.assertIn("taste-20261203-001", ids)

    def test_basis_weight_orders_equal_text(self):
        a = rec(id="taste-20261201-001", basis="agent_record", summary="teal glow")
        b = rec(id="taste-20261201-002", basis="terry_words", words="teal glow", summary="teal glow",
                source={"kind": "chat", "ref": "m"})
        hits = core.similar(records(a, b), text="teal glow", k=2)
        self.assertEqual(hits[0].record.id, "taste-20261201-002")

    def test_elo_winner_ranks_first(self):
        p = lambda i, c: rec(id=i, kind="pick", domain="concept_art",  # noqa: E731
                             options=[{"id": "rust_teal", "label": "rust teal"}, {"id": "bone_gold", "label": "bone gold"}],
                             chosen=[c])
        rows = core.elo(records(p("taste-20261201-001", "rust_teal"), p("taste-20261202-001", "rust_teal")))
        self.assertEqual(rows[0][0], "rust_teal")

    def test_prompt_block_names_basis(self):
        text = gate.prompt_block(core.similar(self.recs, text="droid walk", k=3))
        self.assertIn("his words", text)
        self.assertIn('"Roblox-like', text)


class CliTests(unittest.TestCase):
    def run_gate(self, *argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = gate.main(list(argv))
        return code, buf.getvalue()

    def test_repo_ledger_is_valid(self):
        code, out = self.run_gate("check")
        self.assertEqual(code, 0, out)

    def test_add_appends_and_refuses_bad(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "taste.jsonl"
            path.write_text(json.dumps(rec()) + "\n", encoding="utf-8")
            good = json.dumps({"kind": "reject", "domain": "creature", "basis": "agent_record",
                               "summary": "sliding enemy rejected", "subjects": ["hero:droid"],
                               "source": {"kind": "chat", "ref": "cmsg_1"}, "decidedOn": "2026-12-16"})
            code, out = self.run_gate("--ledger", str(path), "--today", "2026-12-29", "add", "--json", good)
            self.assertEqual(code, 0, out)
            self.assertIn("taste-20261216-001", out)
            bad = json.dumps({"kind": "keep", "domain": "creature", "basis": "terry_words", "summary": "x",
                              "subjects": ["a"], "source": {"kind": "chat", "ref": "m"}})
            code, out = self.run_gate("--ledger", str(path), "--today", "2026-12-29", "add", "--json", bad)
            self.assertEqual(code, 2, out)
            lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
            self.assertEqual(len(lines), 2)


if __name__ == "__main__":
    unittest.main()
