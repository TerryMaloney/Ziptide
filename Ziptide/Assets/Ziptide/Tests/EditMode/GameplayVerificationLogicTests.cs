using System;
using System.Collections.Generic;
using System.Reflection;
using NUnit.Framework;
using UnityEngine;
using Ziptide.Content;
using Ziptide.Content.Traversal;
using Ziptide.Core;
using Ziptide.Core.Verification;
using Ziptide.Gameplay;
using Ziptide.Multiplayer.Augments;

namespace Ziptide.Tests.EditMode
{
    /// <summary>
    /// Writes a gameplay verification record into the NUnit output, where
    /// tools/gameplay_verification_gate.py reads it back. A record only counts when the test case
    /// that printed it passed and the contract lists that test as a fixture for its scenario.
    /// </summary>
    internal static class GameplayVerificationOutput
    {
        public static void Emit(GameplayEvidence evidence)
        {
            string line = evidence.ToLine();
            TestContext.Out.WriteLine(line);
            Debug.Log(line);
        }
    }

    /// <summary>
    /// Seeded EditMode fixtures for the logic-level gameplay verification scenarios
    /// (docs/production/gameplay_verification/gameplay_verification_contracts.json).
    ///
    /// These tests MEASURE. They print what they saw and assert only that the measurement itself ran;
    /// the checker decides pass or fail against the contract. That way a known defect shows up as a
    /// failing scenario with real numbers instead of a red build that hides every other result.
    /// Every input comes from a fixed seed: no wall-clock time, no Unity frame time.
    /// </summary>
    public class GameplayVerificationLogicTests
    {
        private const ulong Seed = 20261217UL;
        private readonly List<UnityEngine.Object> _owned = new List<UnityEngine.Object>();

        private T Asset<T>() where T : ScriptableObject
        {
            var asset = ScriptableObject.CreateInstance<T>();
            _owned.Add(asset);
            return asset;
        }

        private GameObject Go(string name)
        {
            var go = new GameObject(name);
            _owned.Add(go);
            return go;
        }

        [TearDown]
        public void Cleanup()
        {
            for (int i = _owned.Count - 1; i >= 0; i--)
                if (_owned[i] != null) UnityEngine.Object.DestroyImmediate(_owned[i]);
            _owned.Clear();
            AugmentEffects.ResetAll();
        }

        // ── The tools themselves ─────────────────────────────────────────────

        [Test]
        public void DeterministicRandom_MatchesSplitMix64Reference()
        {
            var a = new DeterministicRandom(0UL);
            Assert.AreEqual(0xE220A8397B1DCDAFUL, a.NextULong());
            Assert.AreEqual(0x6E789E6AA1B965F4UL, a.NextULong());
            var b = new DeterministicRandom(Seed);
            var c = new DeterministicRandom(Seed);
            for (int i = 0; i < 100; i++) Assert.AreEqual(b.NextULong(), c.NextULong());
        }

        [Test]
        public void Evidence_LineIsDeterministicAndRefusesBadInput()
        {
            GameplayEvidence Make() => new GameplayEvidence("GV-TEST-00", "logic", GameplayEvidenceKind.MeasuredEditMode)
                .WithSeed(7).About("unit").Metric("count", 3).Metric("ok", true).Metric("ratio", 0.5)
                .Incomplete("later", "not measured").Note("quote \" and slash \\");
            Assert.AreEqual(Make().ToLine(), Make().ToLine());
            StringAssert.StartsWith(GameplayEvidence.LinePrefix + "{\"schema\":\"ziptide.gameplay_evidence/1\"", Make().ToLine());
            StringAssert.Contains("\"metrics\":{\"count\":3,\"ok\":true,\"ratio\":0.5}", Make().ToLine());
            Assert.Throws<InvalidOperationException>(() => Make().Metric("count", 4));
            Assert.Throws<ArgumentException>(() => Make().Metric("bad name", 1));
            var nan = new GameplayEvidence("GV-TEST-00", "logic", GameplayEvidenceKind.MeasuredEditMode).Metric("x", double.NaN);
            Assert.IsFalse(nan.TryGetMetric("x", out _), "a non-finite number must be recorded as incomplete, never as a value");
        }

        [Test]
        public void RouteSearch_FindsEveryPlantedTrap()
        {
            int planted = 0, missed = 0, falseAlarms = 0;
            bool truncated = false;
            var evidence = new GameplayEvidence("GV-ROUTE-01", "logic", GameplayEvidenceKind.MeasuredEditMode)
                .About("RouteSoftlockAnalyzer on planted graphs");

            // Clean routes: must report nothing.
            var clean = new List<RouteGraph>
            {
                new RouteGraph().StartAt("s").Node("goal", goal: true).Edge("s", "a").Edge("a", "b").Edge("b", "goal"),
                new RouteGraph().StartAt("s").Node("goal", goal: true).Pickup("a", "key").Edge("s", "a")
                    .Edge("a", "b", requiresKey: "key", consumes: true).Edge("b", "goal"),
                new RouteGraph().StartAt("h").Node("goal", goal: true).Edge("h", "goal").Edge("h", "x")
                    .Edge("x", "y", oneWay: true).Edge("y", "h", oneWay: true).Branch("loop", "h", "x", "y"),
            };
            foreach (RouteGraph g in clean)
            {
                RouteAnalysis r = RouteSoftlockAnalyzer.Analyze(g);
                truncated |= r.Truncated;
                if (!r.Valid || !r.GoalReachable || r.SoftlockStates > 0 || r.BranchStatesWithoutReturn > 0) falseAlarms++;
            }

            // Planted traps: each must be caught.
            void Expect(RouteGraph g, Func<RouteAnalysis, bool> caught, string name)
            {
                planted++;
                RouteAnalysis r = RouteSoftlockAnalyzer.Analyze(g);
                truncated |= r.Truncated;
                if (!r.Valid || !caught(r)) { missed++; evidence.Note("missed trap: " + name); }
            }
            Expect(new RouteGraph().StartAt("s").Node("goal", goal: true).Edge("s", "goal").Edge("s", "pit", oneWay: true),
                r => r.SoftlockStates > 0, "one-way drop into a pit");
            Expect(new RouteGraph().StartAt("s").Node("goal", goal: true).Pickup("s", "key")
                    .Edge("s", "room", requiresKey: "key", consumes: true).Edge("s", "goal", requiresKey: "key", consumes: true),
                r => r.SoftlockStates > 0, "one key, two doors that eat it");
            Expect(new RouteGraph().StartAt("s").Node("goal", goal: true).Edge("s", "a"),
                r => !r.GoalReachable, "goal with no way in");
            Expect(new RouteGraph().StartAt("h").Node("goal", goal: true).Edge("h", "goal").Edge("h", "x", oneWay: true)
                    .Edge("x", "y", oneWay: true).Branch("cave", "h", "x", "y"),
                r => r.BranchStatesWithoutReturn > 0, "optional branch with no way back");
            Expect(new RouteGraph().StartAt("s").Node("goal", goal: true).Pickup("s", "cell")
                    .Edge("s", "goal", requiresKey: "cell", keyCount: 2),
                r => !r.GoalReachable, "door needs two cells, only one exists");

            evidence.Metric("plantedTraps", planted).Metric("plantedTrapsMissed", missed)
                .Metric("falseAlarmsOnCleanRoutes", falseAlarms).Metric("searchTruncated", truncated);
            GameplayVerificationOutput.Emit(evidence);
            Assert.AreEqual(5, planted);
        }

        // ── Save and load halfway ───────────────────────────────────────────

        private WorldPackDefinition MissionPack()
        {
            var pack = Asset<WorldPackDefinition>(); pack.packId = "gv_pack"; pack.sceneName = "FirstWorld";
            var job = Asset<JobDefinition>(); job.jobId = "first"; job.checkpointRevision = 1;
            job.replayPolicy = MissionReplayPolicy.OneTime; job.completionFlag = "first_done"; job.grantsWorldCompletion = true;
            job.reward.Add(new ResourceCost { resourceId = "credits", amount = 100 });
            var go = Asset<GoToMarkerStepDefinition>(); go.stepId = "helm"; go.markerId = "helm";
            var collect = Asset<CollectItemIdCountStepDefinition>(); collect.stepId = "manifest"; collect.itemId = "manifest"; collect.count = 1;
            var repair = Asset<RepairMachineCountStepDefinition>(); repair.stepId = "coupler"; repair.machineId = "coupler";
            job.steps.AddRange(new JobStepDefinition[] { go, collect, repair }); pack.jobs.Add(job);
            pack.collectibles.Add(new CollectibleSpawnDefinition { placementId = "manifest_primary", itemId = "manifest" });
            pack.machines.Add(new MachineSpawnDefinition { machineId = "coupler" }); pack.flagsGranted.Add("world_done");
            return pack;
        }

        private struct SessionView
        {
            public bool Started, Complete, Consumed; public int Step, Repair;
            public static SessionView Of(MissionCheckpointSession s) => new SessionView
            {
                Started = s.Runtime.Definition != null, Complete = s.Runtime.IsComplete, Consumed = s.IsConsumed("manifest_primary"),
                Step = s.Runtime.CurrentStepIndex, Repair = s.RepairStageFor("coupler"),
            };
            public bool SameAs(SessionView o) => Started == o.Started && Complete == o.Complete && Consumed == o.Consumed
                && Repair == o.Repair && (!Started || Step == o.Step);
        }

        /// <summary>Random merge of three ordered action lists (collect / repair stages / accept then arrive).</summary>
        private static List<int> SeededActionOrder(DeterministicRandom rng)
        {
            var lists = new List<Queue<int>>
            {
                new Queue<int>(new[] { 0 }),           // collect the manifest
                new Queue<int>(new[] { 1, 2, 3 }),     // repair stages 1, 2, 3
                new Queue<int>(new[] { 4, 5 }),        // accept the job, then arrive at the helm
            };
            var order = new List<int>();
            while (true)
            {
                var open = new List<Queue<int>>();
                foreach (var q in lists) if (q.Count > 0) open.Add(q);
                if (open.Count == 0) return order;
                order.Add(open[rng.Range(0, open.Count)].Dequeue());
            }
        }

        private static bool Apply(MissionCheckpointSession s, int action)
        {
            switch (action)
            {
                case 0: return s.Collect("manifest_primary");
                case 1: case 2: case 3: return s.SetRepairStage("coupler", action);
                case 4: s.StartOrResume(); return true;
                default: s.Runtime.ReportGoToArrived("helm"); return true;
            }
        }

        [Test]
        public void SaveHalfway_SeededCutPoints_ResumeAndPayOnce()
        {
            var rng = new DeterministicRandom(Seed);
            var pack = MissionPack();
            const int runs = 48;
            int reopenFailures = 0, progressLost = 0, unfinished = 0, payoutMismatches = 0, reloads = 0;
            for (int run = 0; run < runs; run++)
            {
                var profile = ProfileSerializer.NewProfile();
                if (!MissionCheckpointSession.TryOpen(profile, "FirstWorld", pack, out var session, out string error))
                { reopenFailures++; continue; }
                List<int> order = SeededActionOrder(rng);
                // One or two cut points anywhere in the run, including before the first action.
                var cuts = new HashSet<int> { rng.Range(0, order.Count + 1) };
                if (rng.Chance(0.5)) cuts.Add(rng.Range(0, order.Count + 1));
                bool failed = false;
                for (int i = 0; i <= order.Count && !failed; i++)
                {
                    if (cuts.Contains(i))
                    {
                        SessionView before = SessionView.Of(session);
                        if (!session.TryCommit(out _, out error)) { reopenFailures++; failed = true; break; }
                        profile = ProfileSerializer.Deserialize(ProfileSerializer.Serialize(profile));
                        reloads++;
                        if (!MissionCheckpointSession.TryOpen(profile, "FirstWorld", pack, out session, out error))
                        { reopenFailures++; failed = true; break; }
                        if (!SessionView.Of(session).SameAs(before)) progressLost++;
                    }
                    if (i < order.Count) Apply(session, order[i]);
                }
                if (failed) continue;
                if (!session.TryCommit(out _, out error)) { reopenFailures++; continue; }
                if (!session.Runtime.IsComplete) unfinished++;
                // Load once more and commit again: a finished mission must not pay twice.
                profile = ProfileSerializer.Deserialize(ProfileSerializer.Serialize(profile));
                if (!MissionCheckpointSession.TryOpen(profile, "FirstWorld", pack, out var again, out error)) { reopenFailures++; continue; }
                again.StartOrResume();
                if (!again.TryCommit(out _, out error)) { reopenFailures++; continue; }
                var world = profile.GetWorld("FirstWorld");
                int receipts = world != null && world.missionReceipts != null ? world.missionReceipts.Count : 0;
                if (Math.Abs(profile.GetResource("credits") - 100.0) > 1e-9 || receipts != 1) payoutMismatches++;
            }
            GameplayVerificationOutput.Emit(new GameplayEvidence("GV-SAVE-01", "logic", GameplayEvidenceKind.MeasuredEditMode)
                .WithSeed(Seed).About("MissionCheckpointSession + ProfileSerializer, synthetic one-time mission")
                .Metric("runs", runs).Metric("reloads", reloads).Metric("reopenFailures", reopenFailures)
                .Metric("progressLostOnReload", progressLost).Metric("unfinishedRuns", unfinished)
                .Metric("payoutMismatches", payoutMismatches));
            Assert.Greater(reloads, 0);
        }

        // ── Early pickup and repeat completion ─────────────────────────────

        private JobDefinition EarlyJob()
        {
            var job = Asset<JobDefinition>(); job.jobId = "gv_early"; job.checkpointRevision = 1;
            var gate = Asset<GoToMarkerStepDefinition>(); gate.stepId = "gate"; gate.markerId = "gate";
            var collect = Asset<CollectItemIdCountStepDefinition>(); collect.stepId = "samples"; collect.itemId = "sample"; collect.count = 2;
            var drones = Asset<DisableDronesCountStepDefinition>(); drones.stepId = "drones"; drones.count = 2;
            var repair = Asset<RepairMachineCountStepDefinition>(); repair.stepId = "pump"; repair.machineId = "pump"; repair.count = 1;
            var exit = Asset<GoToMarkerStepDefinition>(); exit.stepId = "exit"; exit.markerId = "exit";
            job.steps.AddRange(new JobStepDefinition[] { gate, collect, drones, repair, exit });
            return job;
        }

        [Test]
        public void EarlyPickup_SeededOrders_StillCredited()
        {
            var rng = new DeterministicRandom(Seed + 1);
            JobDefinition job = EarlyJob();
            const int orders = 48;
            int collectsLost = 0, repairsLost = 0, unfinished = 0, dronesRedone = 0;
            for (int o = 0; o < orders; o++)
            {
                var rt = new JobRuntime();
                // One-time world actions (two sample pickups, one repair) plus two drone kills, with
                // the job accepted at a random point among them.
                var actions = new List<string> { "collect", "collect", "repair", "drone", "drone", "start" };
                for (int i = actions.Count - 1; i > 0; i--)
                {
                    int j = rng.Range(0, i + 1);
                    string t = actions[i]; actions[i] = actions[j]; actions[j] = t;
                }
                foreach (string a in actions)
                {
                    if (a == "collect") rt.ReportCollect("sample");
                    else if (a == "repair") rt.ReportRepair("pump");
                    else if (a == "drone") rt.ReportDroneDisabled();
                    else rt.StartJob(job);
                    if (a != "start" && rt.Definition != null && rng.Chance(0.5))
                        rt.ReportGoToArrived(((GoToMarkerStepDefinition)job.steps[0]).markerId);
                }
                // Finish with only what the player can still redo: walking to markers and new drones.
                // Needing another pickup or repair here means an early one was lost.
                for (int guard = 0; guard < 32 && !rt.IsComplete; guard++)
                {
                    JobStepDefinition step = job.steps[rt.CurrentStepIndex];
                    if (step is GoToMarkerStepDefinition goTo) rt.ReportGoToArrived(goTo.markerId);
                    else if (step is DisableDronesCountStepDefinition) { dronesRedone++; rt.ReportDroneDisabled(); }
                    else if (step is CollectItemIdCountStepDefinition) { collectsLost++; rt.ReportCollect("sample"); }
                    else if (step is RepairMachineCountStepDefinition) { repairsLost++; rt.ReportRepair("pump"); }
                }
                if (!rt.IsComplete) unfinished++;
            }
            GameplayVerificationOutput.Emit(new GameplayEvidence("GV-PICKUP-01", "logic", GameplayEvidenceKind.MeasuredEditMode)
                .WithSeed(Seed + 1).About("JobRuntime, synthetic go/collect/drones/repair/go job")
                .Metric("orders", orders).Metric("earlyCollectsLost", collectsLost).Metric("earlyRepairsLost", repairsLost)
                .Metric("unfinishedOrders", unfinished).Metric("earlyDroneKillsCredited", orders * 2 - dronesRedone)
                .Note("earlyDroneKillsCredited counts drone kills made before the drone step that still counted; it is a design question, not a requirement"));
        }

        [Test]
        public void RepeatCompletion_OneTimeMission_PaysOnce()
        {
            var pack = MissionPack();
            var profile = ProfileSerializer.NewProfile();
            Assert.IsTrue(MissionCheckpointSession.TryOpen(profile, "FirstWorld", pack, out var session, out string error), error);
            session.StartOrResume(); session.Runtime.ReportGoToArrived("helm");
            session.Collect("manifest_primary"); session.SetRepairStage("coupler", 3);
            Assert.IsTrue(session.TryCommit(out _, out error), error);
            double paid = profile.GetResource("credits");

            // Repeat 1: the same run reports completion again.
            MissionRewards.TryGrant(profile, pack.jobs[0], "FirstWorld", session.RunId, pack.flagsGranted, out var sameRun, out _);
            // Repeat 2: a new run id for a one-time mission.
            MissionRewards.TryGrant(profile, pack.jobs[0], "FirstWorld", "gv_replay_2", pack.flagsGranted, out var newRun, out _);
            // Repeat 3: reload and reopen the finished mission.
            profile = ProfileSerializer.Deserialize(ProfileSerializer.Serialize(profile));
            Assert.IsTrue(MissionCheckpointSession.TryOpen(profile, "FirstWorld", pack, out var again, out error), error);
            again.StartOrResume();
            Assert.IsTrue(again.TryCommit(out _, out error), error);

            var world = profile.GetWorld("FirstWorld");
            GameplayVerificationOutput.Emit(new GameplayEvidence("GV-REPEAT-01", "logic", GameplayEvidenceKind.MeasuredEditMode)
                .About("MissionRewards + MissionCheckpointSession, one-time mission")
                .Metric("firstCompletionPaid", paid).Metric("repeatCompletionSurplus", profile.GetResource("credits") - paid)
                .Metric("receipts", world != null && world.missionReceipts != null ? world.missionReceipts.Count : 0)
                .Note("same run: " + sameRun + "; new run id: " + newRun));
        }

        // ── Abilities ───────────────────────────────────────────────────────

        [Test]
        public void AbilityExpiry_SeededClock()
        {
            var rng = new DeterministicRandom(Seed + 2);
            int attempts = 0, beyond = 0, early = 0, whileActive = 0, fired = 0;
            for (int c = 0; c < 4; c++)
            {
                double cooldown = rng.Range(1.0, 12.0), duration = c == 0 ? 0.0 : rng.Range(0.5, 6.0);
                var clock = new AugmentClock(cooldown, duration);
                double now = 0, last = double.NegativeInfinity;
                for (int i = 0; i < 160; i++)
                {
                    now += rng.Range(0.0, 2.0);
                    attempts++;
                    bool wasActive = clock.IsActive(now);
                    if (clock.TryActivate(now))
                    {
                        fired++;
                        if (wasActive) whileActive++;
                        if (now < last + duration + cooldown - 1e-9) early++;
                        last = now;
                    }
                    if (clock.IsActive(now) && now >= last + duration) beyond++;
                    if (clock.IsActive(last + duration + 1e-6)) beyond++;
                }
            }
            GameplayVerificationOutput.Emit(new GameplayEvidence("GV-ABIL-01", "logic", GameplayEvidenceKind.MeasuredEditMode)
                .WithSeed(Seed + 2).About("AugmentClock")
                .Metric("attempts", attempts).Metric("activations", fired).Metric("activeBeyondDuration", beyond)
                .Metric("readyBeforeCooldown", early).Metric("activationsWhileActive", whileActive));
            Assert.Greater(fired, 0);
        }

        private AugmentDefinition Augment(AugmentKind kind, string effectId, float cooldown, float duration, float magnitude)
        {
            var def = Asset<AugmentDefinition>();
            def.augmentKind = kind; def.effectId = effectId;
            def.cooldownSeconds = cooldown; def.durationSeconds = duration; def.magnitude = magnitude;
            return def;
        }

        private static AugmentClock ClockOf(AugmentController controller)
        {
            FieldInfo field = typeof(AugmentController).GetField("_clock", BindingFlags.Instance | BindingFlags.NonPublic);
            Assert.IsNotNull(field, "AugmentController no longer keeps its clock in _clock; update this fixture");
            return (AugmentClock)field.GetValue(controller);
        }

        [Test]
        public void AbilitySwitching_SwapBackKeepsCooldown()
        {
            var controller = Go("gv_augments").AddComponent<AugmentController>();
            var dash = Augment(AugmentKind.Active, "surge_dash", 20f, 0f, 1f);
            var other = Augment(AugmentKind.Active, "overclock", 20f, 4f, 1f);
            controller.Equip(dash);
            Assert.IsTrue(ClockOf(controller).TryActivate(100.0));
            string displaced = controller.Equip(other);
            controller.Equip(dash);
            bool reset = ClockOf(controller).IsReady(101.0);
            GameplayVerificationOutput.Emit(new GameplayEvidence("GV-ABIL-02", "logic", GameplayEvidenceKind.MeasuredEditMode)
                .About("AugmentController.Equip swap A, B, A one second after firing A (20 s cooldown)")
                .Metric("displacedReported", displaced == "surge_dash").Metric("cooldownResetBySwap", reset));
        }

        [Test]
        public void AbilityStacking_OnlyEquippedPassiveIsLive()
        {
            var rng = new DeterministicRandom(Seed + 3);
            var controller = Go("gv_augments").AddComponent<AugmentController>();
            string[] passives = { "sure_step", "sixth_sense", "magnet_palm" };
            int swaps = 0, stale = 0;
            for (int i = 0; i < 48; i++)
            {
                if (rng.Chance(0.25)) controller.Equip(Augment(AugmentKind.Active, "surge_dash", 10f, 0f, 1f));
                string id = passives[rng.Range(0, passives.Length)];
                float magnitude = (float)rng.Range(0.2, 3.0);
                controller.Equip(Augment(AugmentKind.Passive, id, 0f, 0f, magnitude));
                swaps++;
                float slow = id == "sure_step" ? Mathf.Clamp01(magnitude) : 0f;
                float locator = id == "sixth_sense" ? Mathf.Clamp(magnitude, 0.1f, 1f) : 1f;
                float magnet = id == "magnet_palm" ? Mathf.Max(0f, magnitude) : 0f;
                if (!Mathf.Approximately(AugmentEffects.SlowResistance, slow) ||
                    !Mathf.Approximately(AugmentEffects.LocatorCooldownScale, locator) ||
                    !Mathf.Approximately(AugmentEffects.MagnetReachMeters, magnet) ||
                    !Mathf.Approximately(AugmentEffects.WeaponCooldownScale, 1f)) stale++;
            }
            GameplayVerificationOutput.Emit(new GameplayEvidence("GV-ABIL-03", "logic", GameplayEvidenceKind.MeasuredEditMode)
                .WithSeed(Seed + 3).About("AugmentController.Equip passives, AugmentEffects")
                .Metric("swaps", swaps).Metric("staleEffects", stale));
        }

        // ── Traversal interruption ───────────────────────────────────────

        [Test]
        public void ZiplineInterruption_SeededFrames()
        {
            var rng = new DeterministicRandom(Seed + 4);
            const int rides = 48;
            int zeroTeleports = 0, nonFinite = 0, reversals = 0, pausedFrames = 0, hitches = 0;
            for (int r = 0; r < rides; r++)
            {
                var a = new TVec3(0f, 12f, 0f);
                var b = new TVec3((float)rng.Range(10.0, 60.0), (float)rng.Range(0.0, 8.0), (float)rng.Range(-10.0, 10.0));
                var ride = new ZiplineRide(a, b);
                for (int f = 0; f < 4000 && !ride.Arrived; f++)
                {
                    float dt;
                    double roll = rng.NextDouble();
                    if (roll < 0.08) { dt = 0f; pausedFrames++; }
                    else if (roll < 0.12) { dt = (float)rng.Range(0.25, 0.6); hitches++; }
                    else dt = (float)rng.Range(0.011, 0.034);
                    float before = ride.Progress;
                    TVec3 p = ride.Step(dt);
                    float after = ride.Progress;
                    if (float.IsNaN(p.X) || float.IsNaN(p.Y) || float.IsNaN(p.Z) || float.IsInfinity(p.X) || float.IsNaN(after)) nonFinite++;
                    if (dt == 0f && after > before + 1e-6f) zeroTeleports++;
                    if (after < before - 1e-6f) reversals++;
                }
            }
            GameplayVerificationOutput.Emit(new GameplayEvidence("GV-ZIP-01", "logic", GameplayEvidenceKind.MeasuredEditMode)
                .WithSeed(Seed + 4).About("ZiplineRide.Step with paused (0 s) and hitched frames")
                .Metric("rides", rides).Metric("pausedFrames", pausedFrames).Metric("hitchFrames", hitches)
                .Metric("zeroStepTeleports", zeroTeleports).Metric("nonFinitePositions", nonFinite)
                .Metric("progressReversals", reversals)
                .Note("Unity reports a 0 s frame while paused (timeScale 0); ZiplineRuntime passes Time.deltaTime straight to Step"));
        }

        [Test]
        public void ClimbInterruption_SeededGrips()
        {
            var rng = new DeterministicRandom(Seed + 5);
            const float maxFling = 4f;
            var grip = new ClimbGrip();
            var pos = new[] { new TVec3(-0.2f, 1.2f, 0.3f), new TVec3(0.2f, 1.2f, 0.3f) };
            var held = new bool[2];
            int events = 0, beyond = 0, handoffJumps = 0, overCap = 0;
            bool afterHandoff = false;
            for (int i = 0; i < 1500; i++)
            {
                events++;
                int h = rng.Range(0, 2);
                Hand hand = h == 0 ? Hand.Left : Hand.Right;
                double roll = rng.NextDouble();
                if (roll < 0.2)
                {
                    pos[h] = pos[h] + new TVec3((float)rng.Range(-0.3, 0.3), (float)rng.Range(-0.3, 0.3), (float)rng.Range(-0.3, 0.3));
                    grip.Grip(hand, pos[h]); held[h] = true;
                }
                else if (roll < 0.35)
                {
                    if (!held[h]) continue;
                    bool wasDriver = grip.IsClimbing && grip.Driver == hand;
                    var v = new TVec3((float)rng.Range(-12.0, 12.0), (float)rng.Range(-12.0, 12.0), (float)rng.Range(-12.0, 12.0));
                    TVec3 fling = grip.Release(hand, v, maxFling); held[h] = false;
                    if (fling.Length > maxFling + 1e-3f) overCap++;
                    if (wasDriver && grip.IsClimbing) afterHandoff = true;
                }
                else
                {
                    // Every gripped hand is tracked each frame; only the driver moves the rig.
                    for (int k = 0; k < 2; k++)
                    {
                        if (!held[k]) continue;
                        var delta = new TVec3((float)rng.Range(-0.08, 0.08), (float)rng.Range(-0.08, 0.08), (float)rng.Range(-0.08, 0.08));
                        pos[k] = pos[k] + delta;
                        Hand moving = k == 0 ? Hand.Left : Hand.Right;
                        TVec3 rigDelta = grip.MoveGrip(moving, pos[k]);
                        bool tooFar = rigDelta.Length > delta.Length + 1e-4f;
                        if (tooFar) beyond++;
                        if (tooFar && afterHandoff && grip.Driver == moving) handoffJumps++;
                        if (grip.IsClimbing && grip.Driver == moving) afterHandoff = false;
                    }
                }
            }
            GameplayVerificationOutput.Emit(new GameplayEvidence("GV-CLIMB-01", "logic", GameplayEvidenceKind.MeasuredEditMode)
                .WithSeed(Seed + 5).About("ClimbGrip grip, regrip, hand-off and release")
                .Metric("events", events).Metric("rigJumpsBeyondHandMove", beyond).Metric("handoffJumps", handoffJumps)
                .Metric("flingsOverCap", overCap));
        }

        // ── Crafting ───────────────────────────────────────────────────────

        [Test]
        public void CraftingConservation_SeededRecipes()
        {
            var rng = new DeterministicRandom(Seed + 6);
            string[] ids = { "scrap", "mineral", "biomass" };
            const int crafts = 96;
            int violations = 0, unledgered = 0, acceptedUnaffordable = 0, withDuplicateRows = 0;
            for (int n = 0; n < crafts; n++)
            {
                var profile = ProfileSerializer.NewProfile();
                foreach (string id in ids)
                {
                    int start = rng.Range(0, 11);
                    if (start > 0) RewardRouter.Grant(profile, LedgerSource.Campaign, id, start, reason: "gv_seed");
                }
                var recipe = Asset<RecipeDefinition>(); recipe.id = "gv_recipe_" + n;
                int rows = rng.Range(1, 4);
                for (int r = 0; r < rows; r++)
                    recipe.costs.Add(new ResourceCost { resourceId = ids[rng.Range(0, ids.Length)], amount = rng.Range(1, 6) });
                var perResource = new Dictionary<string, double>();
                foreach (ResourceCost c in recipe.costs)
                {
                    perResource.TryGetValue(c.resourceId, out double sum);
                    perResource[c.resourceId] = sum + c.amount;
                }
                if (perResource.Count < recipe.costs.Count) withDuplicateRows++;
                bool affordable = true;
                foreach (var kv in perResource) if (profile.GetResource(kv.Key) < kv.Value) affordable = false;

                ResourceSnapshot before = ResourceSnapshot.Of(profile);
                bool spent = RecipeService.TrySpend(profile, recipe);
                if (spent && !affordable) acceptedUnaffordable++;
                var expected = new Dictionary<string, double>();
                if (spent) foreach (var kv in perResource) expected[kv.Key] = -kv.Value;
                ConservationResult result = ResourceConservation.Check(before, profile, expected);
                if (result.Discrepancies > 0) violations++;
                unledgered += result.UnledgeredChanges;
            }
            GameplayVerificationOutput.Emit(new GameplayEvidence("GV-CRAFT-01", "logic", GameplayEvidenceKind.MeasuredEditMode)
                .WithSeed(Seed + 6).About("RecipeService.TrySpend, recipes with 1 to 3 cost rows")
                .Metric("crafts", crafts).Metric("recipesWithRepeatedIngredient", withDuplicateRows)
                .Metric("conservationViolations", violations).Metric("unledgeredChanges", unledgered)
                .Metric("unaffordableCraftsAccepted", acceptedUnaffordable));
        }

        [Test]
        public void ProductionPayout_OneBatchPerPaidInput()
        {
            var rng = new DeterministicRandom(Seed + 7);
            const int tickRuns = 32;
            int unpaidBatches = 0, violations = 0, totalBatches = 0;
            var recipe = Asset<RecipeDefinition>(); recipe.id = "gv_smelt";
            recipe.costs.Add(new ResourceCost { resourceId = "ore", amount = 2 });
            recipe.producesId = "ingot"; recipe.producesAmount = 1;
            for (int run = 0; run < tickRuns; run++)
            {
                recipe.durationTicks = rng.Range(1, 5);
                var profile = ProfileSerializer.NewProfile();
                int ore = rng.Range(0, 21);
                if (ore > 0) RewardRouter.Grant(profile, LedgerSource.Campaign, "ore", ore, reason: "gv_seed");
                var nodes = new List<MachineNodeState>
                {
                    new MachineNodeState { nodeId = "smelter", type = MachineType.Processor, recipeId = "gv_smelt", powered = true },
                };
                ResourceSnapshot before = ResourceSnapshot.Of(profile);
                int completed = ProductionGraph.Tick(nodes, profile, "gv_world", id => id == "gv_smelt" ? recipe : null, rng.Range(1, 31));
                totalBatches += completed;
                int started = 0;
                for (int i = before.LedgerCount; i < profile.ledger.Count; i++)
                    if (profile.ledger[i] != null && profile.ledger[i].source == LedgerSource.RecipeCost) started++;
                if (completed > started) unpaidBatches += completed - started;
                var expected = new Dictionary<string, double> { { "ore", -2.0 * started }, { "ingot", completed } };
                if (ResourceConservation.Check(before, profile, expected).Discrepancies > 0) violations++;
            }
            GameplayVerificationOutput.Emit(new GameplayEvidence("GV-CRAFT-02", "logic", GameplayEvidenceKind.MeasuredEditMode)
                .WithSeed(Seed + 7).About("ProductionGraph.Tick, one processor")
                .Metric("tickRuns", tickRuns).Metric("batches", totalBatches)
                .Metric("batchesWithoutPayment", unpaidBatches).Metric("conservationViolations", violations));
        }

        // ── Ownership ──────────────────────────────────────────────────────

        [Test]
        public void Ownership_RepeatedGrants_StayIdempotent()
        {
            var rng = new DeterministicRandom(Seed + 8);
            var profile = ProfileSerializer.NewProfile();
            var owned = new HashSet<string>();
            int duplicates = 0;
            for (int i = 0; i < 40; i++)
            {
                string id = WeaponCatalog.WeaponIds[rng.Range(0, WeaponCatalog.WeaponIds.Count)];
                bool granted = WeaponOwnership.Grant(profile, id);
                if (granted && owned.Contains(id)) duplicates++;
                owned.Add(id);
            }
            var loaded = ProfileSerializer.Deserialize(ProfileSerializer.Serialize(profile));
            List<string> after = WeaponOwnership.OwnedIds(loaded);
            int lost = 0;
            foreach (string id in owned) if (!after.Contains(id)) lost++;
            var catalogOrder = new List<string>();
            foreach (string id in WeaponCatalog.WeaponIds) if (owned.Contains(id)) catalogOrder.Add(id);
            int orderChanges = 0;
            for (int i = 0; i < Math.Min(after.Count, catalogOrder.Count); i++) if (after[i] != catalogOrder[i]) orderChanges++;
            foreach (string id in after) if (WeaponOwnership.Grant(loaded, id)) duplicates++;
            GameplayVerificationOutput.Emit(new GameplayEvidence("GV-MP-01", "logic", GameplayEvidenceKind.MeasuredEditMode)
                .WithSeed(Seed + 8).About("WeaponOwnership grants and profile round trip (local profile, not network)")
                .Metric("weaponsOwned", owned.Count).Metric("duplicateGrantsAccepted", duplicates)
                .Metric("ownershipLostOnRoundTrip", lost).Metric("rackOrderChanges", orderChanges)
                .Note("network ownership and reconnect are GV-MP-02, which needs a live session"));
        }

        // ── Repair changes ─────────────────────────────────────────────────

        private static Dictionary<string, string> Look(GameObject root)
        {
            var map = new Dictionary<string, string>();
            var block = new MaterialPropertyBlock();
            foreach (Transform t in root.GetComponentsInChildren<Transform>(true))
            {
                string path = t == root.transform ? "." : t.name + "#" + t.GetSiblingIndex();
                for (Transform p = t.parent; p != null && p != root.transform; p = p.parent) path = p.name + "#" + p.GetSiblingIndex() + "/" + path;
                string look = t.gameObject.activeSelf ? "on" : "off";
                var renderer = t.GetComponent<Renderer>();
                if (renderer != null)
                {
                    renderer.GetPropertyBlock(block);
                    Color c = block.GetColor("_BaseColor"), d = block.GetColor("_Color");
                    look += "|" + c.r.ToString("F2") + "," + c.g.ToString("F2") + "," + c.b.ToString("F2")
                        + "|" + d.r.ToString("F2") + "," + d.g.ToString("F2") + "," + d.b.ToString("F2");
                }
                map[path] = look;
            }
            return map;
        }

        [Test]
        public void RepairedMachine_LooksDifferentFromBroken()
        {
            var broken = Go("gv_broken").AddComponent<RepairableMachine>();
            broken.Init(new MachineSpawnDefinition { machineId = "gv_pump" }, null);
            Assert.IsTrue(broken.RestoreStage(RepairStage.Panel));
            var running = Go("gv_running").AddComponent<RepairableMachine>();
            running.Init(new MachineSpawnDefinition { machineId = "gv_pump" }, null);
            Assert.IsTrue(running.RestoreStage(RepairStage.Running));
            Dictionary<string, string> a = Look(broken.gameObject), b = Look(running.gameObject);
            int differences = 0;
            var paths = new HashSet<string>(a.Keys); paths.UnionWith(b.Keys);
            foreach (string path in paths)
            {
                a.TryGetValue(path, out string x); b.TryGetValue(path, out string y);
                if (x != y) differences++;
            }
            GameplayVerificationOutput.Emit(new GameplayEvidence("GV-REPAIR-01", "logic", GameplayEvidenceKind.MeasuredEditMode)
                .About("RepairableMachine built, restored to Panel vs Running")
                .Metric("visualDifferences", differences)
                .Note("machine only; whether the level around it changes is GV-REPAIR-02 (PlayMode)"));
        }
    }
}
