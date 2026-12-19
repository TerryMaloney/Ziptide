import copy
import json
import unittest
from tools import game_forge_gate as forge


class GameForgeTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b = [json.loads(forge.read(forge.DATA / (name + ".json")))
                          for name in ("W001", "W002")]

    def test_no_optional_lesson_needed_to_get_home(self):
        self.a["extras"].clear()
        self.b["extras"].clear()
        have = forge.check_route(self.a, set())
        self.assertIn("returned", forge.check_route(self.b, have))
        for key in ("seated", "toxiccity_complete"):
            with self.assertRaises(ValueError):
                forge.check_route(self.b, have - {key})

    def test_no_skip_of_either_half(self):
        for half in ("half_a", "half_b"):
            card = copy.deepcopy(self.a)
            for row in card["route"]:
                if half in row[3]:
                    row[3].remove(half)
            with self.assertRaisesRegex(ValueError, half):
                forge.check_route(card, set())

    def test_scale_review_required_even_with_art_and_comfort(self):
        checks = json.loads(forge.read(forge.DATA / "baseline.json"))["checks"]
        self.assertIn("scale", checks)
        for card in (self.a, self.b):
            forge.coverage(checks, card)
            card["plan"].pop("scale")
            with self.assertRaisesRegex(ValueError, "scale"):
                forge.coverage(checks, card)

    def test_new_rule_reopens_old_cards(self):
        rules = dict.fromkeys(self.a["plan"])
        rules["weather"] = "How does a storm affect access?"
        for card in (self.a, self.b):
            with self.assertRaisesRegex(ValueError, "weather"):
                forge.coverage(rules, card)

    def test_detour_needs_forward_return(self):
        self.b["extras"][0][2] = "descent"
        with self.assertRaises(ValueError):
            forge.check_route(self.b, {"seated", "toxiccity_complete"})

    def test_sample_shortage(self):
        with self.assertRaises(ValueError):
            forge.placements({"items": [{"id": "ore"}]*2}, {"items": [{"id":"ore","minimum":3}]})

    def test_duplicate_costs_cannot_hide_price_change(self):
        expected = {"costs": {"spore": 2}}
        ingredient = {"resourceId": "spore", "amount": 1}
        forge.recipe({"costs": [ingredient]*2}, expected)
        with self.assertRaises(ValueError):
            forge.recipe({"costs": [ingredient]*3}, expected)
