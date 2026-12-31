import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from replay_forge import comfort, first_hour, flats, hints, layout, pull, route, saves, scene, vault, vectors, walk  # noqa: E402


class Saves(unittest.TestCase):
    def test_todays_design_loses_a_player_in_each_named_case(self):
        for name in ("overwrite", "wrong_player", "corrupt_primary", "transient_unreadable",
                     "interruption", "first_hour_leak"):
            self.assertTrue(saves.SCENARIOS[name]("current")["lost"], name)

    def test_the_proposal_survives_every_named_case(self):
        for name, fn in saves.SCENARIOS.items():
            self.assertFalse(fn("proposed")["lost"], name)

    def test_new_game_alone_keeps_the_old_save_but_the_next_autosave_removes_it(self):
        self.assertIn("after New Game: 5, after the next autosave: None", saves.overwrite("current")["detail"])

    def test_healthy_main_survives_any_single_crash_today(self):
        self.assertFalse([c for c in saves.interruption("current")["lostCases"] if "/healthy/" in c])

    def test_rollback_does_not_pay_twice_with_a_receipt_but_does_without(self):
        self.assertFalse(saves.rollback_rewards("current")["lost"])
        self.assertTrue(saves.rollback_rewards("current", receipt=False)["lost"])

    def test_scene_reload_cache_leak(self):
        self.assertTrue(saves.cache_reload(False)["lost"])
        self.assertFalse(saves.cache_reload(True)["lost"])

    def test_fuzz(self):
        self.assertEqual(0, saves.fuzz("proposed", range(400))["gone"])
        self.assertGreater(saves.fuzz("current", range(100))["losses"], 50)

    def test_known_limit_two_corruptions_one_save_apart_step_back_further(self):
        got = saves.fuzz_one("proposed", 1979)
        self.assertEqual(("behind", 0, 1), (got["kind"], got["have"], got["acked"]))

    def test_each_rule_matters(self):
        for rule, seeds in (("demote", 300), ("unreadable", 100), ("owner+anyslot", 200)):
            self.assertTrue(saves.fuzz("proposed", range(seeds), rule.split("+"))["losses"], rule)

    def test_owner_check_blocks_a_stray_write(self):
        fs = saves.MemFS()
        store = saves.ProposedStore(fs)
        store.write(saves.new_profile("A"))
        with self.assertRaises(saves.Refused):
            store.write(saves.new_profile("B"))

    def test_guest_is_never_written(self):
        fs = saves.MemFS()
        g = saves.ProposedGame(fs)
        g.play_guest()
        g.play()
        self.assertFalse(g.save())
        self.assertEqual({}, fs.files)

    def test_a_fifth_player_becomes_a_guest_and_nobody_is_overwritten(self):
        fs = saves.MemFS()
        g = saves.ProposedGame(fs)
        for who in "ABCD":
            self.assertTrue(g.new_game(who))
        before = dict(fs.files)
        self.assertFalse(g.new_game("E"))
        self.assertEqual(before, fs.files)


class Pull(unittest.TestCase):
    def test_same_seed_same_result(self):
        for m in pull.CHOOSERS:
            self.assertEqual(pull.trial(m, "crossing", 5), pull.trial(m, "crossing", 5))

    def test_no_rule_is_ever_broken(self):
        rows = pull.run_many([(m, s, i) for m in pull.CHOOSERS for s in pull.SCENARIOS for i in range(12)])
        self.assertEqual([], [(r["method"], r["scenario"], r["seed"], r["violations"]) for r in rows if r["violations"]])

    def test_someone_elses_prop_is_never_caught(self):
        self.assertFalse(any(pull.trial(m, "owned_target", i)["held"] for m in pull.CHOOSERS for i in range(12)))

    def test_every_removed_rule_is_noticed(self):
        for rule, scens in pull.MUTANTS.items():
            rows = [pull.trial("cone", s, i, None, (rule,)) for s in scens for i in range(16 if rule == "sweep" else 4)]
            self.assertTrue(any(r["violations"] for r in rows), rule)

    def world(self):
        w = pull.World(dict(pull.TUNING))
        w.solids["floor"] = pull.FLOOR
        w.items.append(pull.Item("a", (0, 1.0, 3.0), 0.06))
        return w

    def test_cancel_drops_it_where_it_is_and_it_can_be_pulled_again(self):
        w = self.world()
        self.assertEqual("pulling", w.start_pull("R", w.by_id("a")))
        for _ in range(15):
            w.step()
        w.let_go(w.by_id("a"), "cancelled")
        for _ in range(80):
            w.step()
        self.assertEqual("rest", w.by_id("a").state)
        self.assertEqual("pulling", w.start_pull("R", w.by_id("a")))
        self.assertEqual([], w.violations)

    def test_full_hand_refuses_and_changes_nothing(self):
        w = self.world()
        extra = pull.Item("b", w.hand_pos["R"], 0.05)
        w.items.append(extra)
        w.catch("R", extra)
        self.assertEqual("full_hands", w.start_pull("R", w.by_id("a")))
        self.assertEqual("rest", w.by_id("a").state)

    def test_two_hands_cannot_share_one_prop(self):
        w = self.world()
        self.assertEqual(["pulling", "taken"], [w.start_pull(h, w.by_id("a")) for h in "RL"])

    def test_wall_refuses_the_pull(self):
        w = self.world()
        w.solids["wall"] = ((-3, 0, 1.4), (3, 4, 1.6))
        self.assertEqual("blocked", w.start_pull("R", w.by_id("a")))

    def test_wall_arriving_mid_flight_drops_the_prop_on_its_own_side(self):
        w = self.world()
        w.start_pull("R", w.by_id("a"))
        for _ in range(8):
            w.step()
        w.solids["wall"] = ((-3, 0, 1.0), (3, 4, 1.2))
        for _ in range(120):
            w.step()
        self.assertEqual("rest", w.by_id("a").state)
        self.assertGreater(w.by_id("a").pos[2], 1.2)
        self.assertEqual([], w.violations)


class Route(unittest.TestCase):
    def test_fuzz_and_mutants(self):
        self.assertEqual([], [f for f in map(route.fuzz_one, range(200)) if f])
        for rule in ("lose_away", "restart_clock"):
            self.assertTrue(any(route.fuzz_one(s, (rule,)) for s in range(20)), rule)

    def test_untimed_never_ends_by_itself(self):
        r = route.Route()
        r.set_timed(False)
        r.pull(0)
        r.tick(10000)
        self.assertEqual("running", r.state)

    def test_restart_is_one_call_and_best_dies_with_the_session(self):
        r = route.Route()
        for p in range(route.PIECES):
            r.pull(p)
            r.tick(1)
            r.stow()
        self.assertEqual("done", r.state)
        r.restart()
        self.assertEqual(("ready", 0.0), (r.state, r.clock))
        self.assertTrue(r.best)
        self.assertEqual({}, route.Route().best)


class Vault(unittest.TestCase):
    def test_every_reachable_state_keeps_every_promise(self):
        self.assertEqual([], vault.explore()["problems"])

    def test_removed_rules_are_noticed(self):
        want = {"sleep_in_relay": "awake_during_relay_climax", "receipt": "paid_more_than_once",
                "retry": "softlock_cannot_open", "bare_hands": "softlock_cannot_open"}
        for rule, problem in want.items():
            self.assertIn(problem, vault.explore((rule,))["problems"])

    def test_timed_runs(self):
        for w in range(3):
            for s in range(8):
                r = vault.run(s, w)
                self.assertTrue(r["opened"])
                self.assertFalse(r["lootThroughDoor"])
                self.assertGreaterEqual(r["closest"], 1.9)


class Layout(unittest.TestCase):
    def test_sixteen_stable_ids(self):
        doc = layout.export()
        ids = [c["id"] for c in doc["candidates"]]
        self.assertEqual((16, 16), (len(ids), len(set(ids))))
        self.assertEqual(14, sum(i.startswith("W001-CONN-") for i in ids))
        self.assertTrue(all(c["status"] == "advisory" and c["expectedFalsePositive"] for c in doc["candidates"]))

    def test_exact_length_is_never_more_than_pr_140(self):
        for c in layout.export()["candidates"]:
            e = c["evidence"]
            if "pr140InsideM" in e:
                self.assertLessEqual(e["centrelineInsideM"], e["pr140InsideM"] + 0.02)


class Walk(unittest.TestCase):
    def test_grid_cannot_step_through_a_railing(self):
        self.assertLess(walk.GRID * 2 ** .5, 2 * (0.04 + min(walk.RADII)))

    def test_bridge_railings_cut_the_direct_walk_and_the_fix_restores_it(self):
        short = walk.City(rails="stop_at_pads").walk(walk.DISPATCH, walk.RELAY, True)
        self.assertLess(short, 60)
        self.assertGreater(walk.City(radius=0.10).walk(walk.DISPATCH, walk.RELAY, False), short + 8)

    def test_zipline_sums(self):
        ride = walk.zipline()
        self.assertEqual((-2.35, -1.2), (min(r["feetY"] for r in ride), ride[-1]["feetY"]))
        self.assertEqual({0.0}, {r["feetY"] for r in walk.zipline(0.0, 2.2, 2.2)})

    def test_older_bake_shows_the_walkway_solid_inside_the_relay_room(self):
        got = {b["name"]: b for b in scene.boxes(r"RelayVault_Floor|ElevatedWalkway_.*")}
        deck, floor = got["ElevatedWalkway_Plaza_CanalRow"], got["RelayVault_Floor"]
        self.assertTrue(deck["solid"])
        self.assertEqual((2.0, 3.0), (deck["minXYZ"][1], deck["maxXYZ"][1]))
        self.assertLess(deck["minXYZ"][0], floor["maxXYZ"][0])
        self.assertGreater(deck["maxXYZ"][2], floor["minXYZ"][2])


class Acid(unittest.TestCase):
    root = Path(__file__).resolve().parents[3]

    def test_only_the_last_lit_leg_crosses_acid_and_a_dry_way_exists(self):
        doc = walk.acid()
        self.assertEqual(["CanalRow to Dispatch"], list(doc["litLegsThroughHazards"]))
        self.assertTrue(all(doc["dryWalkRelayToDispatchM"].values()))

    def test_flash_sums(self):
        self.assertEqual(0, walk.flood(0)["fullViewFlashes"])
        self.assertAlmostEqual(3 * 0.35 * 10, 10.5)
        self.assertAlmostEqual(10, walk.flood(10.5)["seconds"], delta=.1)

    def test_source_still_flashes_on_every_tick(self):
        base = self.root / "Ziptide/Assets/Ziptide/Gameplay/Runtime"
        self.assertIn("Tick(0.4f, () => _stun?.ApplyStun(0.6f, 0.35f))", (base / "World/HazardZoneRuntime.cs").read_text(encoding="utf-8"))
        self.assertIn("_flashTimer = FlashDuration;", (base / "Player/PlayerStunReceiver.cs").read_text(encoding="utf-8"))


class Comfort(unittest.TestCase):
    root = Path(__file__).resolve().parents[3]

    def test_snap_is_promised_and_never_happens(self):
        doc = comfort.report(self.root)
        self.assertEqual({"Cozy": "snap 45", "Standard": "snap 30", "Bold": "smooth 120"}, doc["promised"])
        self.assertFalse([1 for rig in doc["happens"].values() for v in rig.values() if v.startswith("snap")])

    def test_removing_the_spare_component_alone_would_stop_turning(self):
        one = comfort.report(self.root)["happens"]["one_smooth_as_the_build_contract_asks"]
        self.assertEqual("no turning at all", one["Standard"])

    def test_other_dials_that_do_not_arrive(self):
        self.assertEqual(["flightRollEnabled", "flightYawRepeatSeconds", "useShippedFlightBoost", "flightBoostCeiling"],
                         comfort.unread_dials(self.root))
        self.assertFalse(comfort.reapplied_on_arrival(self.root))

    def test_smooth_norm_with_opt_in_snap_works_on_every_rig(self):
        for rig in comfort.report(self.root)["smoothNormCandidate"].values():
            self.assertEqual({"Cozy": "snap 45", "Standard": "smooth 75", "Bold": "smooth 120"}, rig)

    def test_saved_rig_and_source_are_as_modelled(self):
        self.assertEqual(dict(smooth=2, snap=1), comfort.saved_rig(self.root))
        text = next((self.root / comfort.BASE).rglob("PlayerSafetyRuntime.cs")).read_text(encoding="utf-8")
        self.assertIn("if (snap[i] != null) snap[i].enabled = false;", text)
        self.assertIn("provider.turnSpeed = DefaultSmoothTurnSpeed;", text)


class Vectors(unittest.TestCase):
    def test_both_outcomes_are_covered(self):
        doc = vectors.export()
        self.assertEqual({True, False}, {s["hitT"] is None for s in doc["sweepSphereBox"]})
        self.assertEqual({True, False}, {c["coneFresh"] is None for c in doc["choose"]})
        self.assertTrue(any(c["ray"] != c["coneFresh"] for c in doc["choose"]))


class FirstHour(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[3]
        cls.report = first_hour.report(cls.root)
        cls.beats = first_hour.beats(cls.root)

    def test_intended_order_finishes_everywhere(self):
        acts = first_hour.FOLLOWER[:9] + (
            "scan the machine", "open the panel", "seat the part", "press power", "shoot a target", "watch the creature",
            "disable the creature", "ride the zipline", "finish the job", "fly home", "see the changed ship")
        for name, cfg in first_hour.VARIANTS.items():
            self.assertEqual("complete", first_hour.follower(self.beats, cfg, acts), name)

    def test_early_holster_can_never_finish_on_main_or_pr119(self):
        for name in ("main", "pr119"):
            v = self.report["variants"][name]
            self.assertEqual(["holster a tool"], v["cannotEverFinish"]["FH_LOOK_AT_RILL"])
            self.assertIn("FH_SCAN_FAULT", v["mustLeaveAndRedo"])
            self.assertIn("FH_FIRST_JOB_REWARD", v["mustLeaveAndRedo"])
        self.assertNotIn("FH_OBSERVE_SIGNATURE_CREATURE", self.report["variants"]["pr119"]["mustLeaveAndRedo"])

    def test_two_candidates_are_clean_and_one_needs_no_save_record(self):
        clean = [n for n, v in self.report["variants"].items()
                 if not (v["cannotEverFinish"] or v["mustLeaveAndRedo"] or v["creditedWrongly"])]
        self.assertEqual(["pr119_remember_own_world_and_repaired_counts_as_scanned", "pr119_read_existing_state"], clean)

    def test_reading_existing_state_frees_every_stuck_save(self):
        r = self.report["rescue"]
        self.assertGreater(r["differentSaves"], 0)
        self.assertEqual(r["differentSaves"], r["canFinishAfterUpdate"])

    def test_source_still_says_what_the_model_assumes(self):
        base = self.root / "Ziptide/Assets/Ziptide"
        for rel, needle in (
            ("Gameplay/Runtime/Inventory/FirstHourHolsterSignal.cs", "profile.HasFlag(ZiptideFlags.FIRST_HOLSTER)"),
            ("Gameplay/Runtime/Tutorial/FirstDestinationHelmRuntime.cs", "if (_published) return;"),
            ("Core/Runtime/Tutorial/FirstHourProgressCore.cs", "FirstHourSignalResultCode.Early"),
            ("Gameplay/Runtime/Tutorial/FirstHourDirector.cs", "machine != null && !machine.IsRepaired"),
            ("Gameplay/Runtime/Story/RepairableMachine.cs", "if (_stage != RepairStage.Panel) return;"),
        ):
            hits = list(base.rglob(Path(rel).name))
            self.assertTrue(hits and needle in hits[0].read_text(encoding="utf-8"), rel)


class Flats(unittest.TestCase):
    root = Path(__file__).resolve().parents[3]

    def test_generator_matches_known_dotnet_values(self):
        self.assertAlmostEqual(0.7262432699679598, flats.NetRandom(0).next_double(), 14)
        self.assertAlmostEqual(0.24866858415709278, flats.NetRandom(1).next_double(), 14)

    def test_expedition_is_open_and_nothing_is_buried(self):
        r = flats.report(self.root)
        self.assertEqual({"artifact_half_b": {}, "waker_log_flats": {}}, {p["item"]: p["insideByM"] for p in r["pickups"]})
        self.assertGreater(min(r["nearestWreckM"].values()), 40)

    def test_hover_is_still_in_the_source(self):
        text = (self.root / "Ziptide/Assets/Ziptide/Gameplay/Runtime/Jobs/JobDirector.cs").read_text(encoding="utf-8")
        self.assertIn("c.localPosition + Vector3.up * 0.9f", text)


class Hints(unittest.TestCase):
    root = Path(__file__).resolve().parents[3]

    def test_every_hint_in_the_contract_has_a_line(self):
        wanted = {b["rillLine"]["id"] for b in first_hour.json.loads(
            (self.root / "docs/first_hour/first_hour_beats.json").read_text(encoding="utf-8"))["beats"] if b.get("rillLine")}
        self.assertEqual(15, len(wanted))
        self.assertEqual(set(), wanted - set(hints.lines(self.root)))

    def test_keepsake_misses_the_bunk_and_the_name_alone_is_not_a_fix(self):
        b = hints.bunk(self.root)
        self.assertFalse(b["found"])
        self.assertGreater(b["keepsakeToBunkM"], 5)
        self.assertGreater(b["keepsakeHeightIfNameFixedM"], 2.2)

    def test_scan_hint_plays_where_a_scan_cannot_reach(self):
        c = hints.city(self.root)
        self.assertGreater(c["kioskToRelayM"], c["scanRangeM"])
        self.assertGreater(c["relayToTargetM"], c["scanRangeM"])


if __name__ == "__main__":
    unittest.main()
