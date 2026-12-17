using System.Collections.Generic;
using System.IO;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using Ziptide.Content;
using Ziptide.Core;
using Ziptide.Core.Verification;
using Ziptide.Gameplay;

namespace Ziptide.Tests.EditMode
{
    /// <summary>
    /// World-level gameplay verification fixtures for the first two worlds, run against the REAL
    /// world pack and mission assets (W001 Toxic City, W002 Dry Cistern). EditMode can only drive the
    /// mission logic and read data: anything about the player physically moving through the scene is
    /// a PlayMode scenario and stays incomplete until a PlayMode fixture measures it.
    ///
    /// Like the logic fixtures, these record what they measured and leave pass or fail to
    /// tools/gameplay_verification_gate.py, so a known defect in a world shows up as a failing
    /// scenario with numbers rather than a red build.
    /// </summary>
    public class GameplayVerificationWorldTests
    {
        private const ulong Seed = 20261217UL;
        private const string ToxicCityPack = "Assets/Ziptide/Content/Worlds/Packs/ToxicCity_WorldPack.asset";
        private const string DryCisternPack = "Assets/Ziptide/Content/Worlds/Packs/W002_DryCistern_WorldPack.asset";

        private static WorldPackDefinition LoadPack(string path)
        {
            var pack = AssetDatabase.LoadAssetAtPath<WorldPackDefinition>(path);
            Assert.IsNotNull(pack, "world pack not found at " + path);
            Assert.IsNotNull(pack.jobs, "world pack has no job list: " + path);
            Assert.AreEqual(1, pack.jobs.Count, "expected exactly one mission in " + path);
            Assert.IsNotNull(pack.jobs[0], "world pack mission is missing: " + path);
            return pack;
        }

        private static bool Supported(JobStepDefinition step) =>
            step is GoToMarkerStepDefinition || step is CollectItemIdCountStepDefinition ||
            step is RepairMachineCountStepDefinition || step is DisableDronesCountStepDefinition ||
            step is ShootTargetsCountStepDefinition || step is DeliverToSocketStepDefinition;

        /// <summary>Report one unit of whatever <paramref name="step"/> asks for.</summary>
        private static void ReportOne(JobRuntime rt, JobStepDefinition step)
        {
            if (step is GoToMarkerStepDefinition go) rt.ReportGoToArrived(go.markerId);
            else if (step is CollectItemIdCountStepDefinition collect) rt.ReportCollect(collect.itemId);
            else if (step is RepairMachineCountStepDefinition repair) rt.ReportRepair(repair.machineId);
            else if (step is DisableDronesCountStepDefinition) rt.ReportDroneDisabled();
            else if (step is ShootTargetsCountStepDefinition) rt.ReportTargetHit();
            else if (step is DeliverToSocketStepDefinition deliver) rt.ReportDeliver(deliver.socketId, deliver.itemId);
        }

        private static int CountOf(JobStepDefinition step)
        {
            if (step is CollectItemIdCountStepDefinition collect) return collect.count;
            if (step is RepairMachineCountStepDefinition repair) return repair.count;
            if (step is DisableDronesCountStepDefinition drones) return drones.count;
            if (step is ShootTargetsCountStepDefinition targets) return targets.count;
            if (step is DeliverToSocketStepDefinition deliver) return deliver.count;
            return 1;
        }

        private static bool IsOneTimeWorldAction(JobStepDefinition step) =>
            step is CollectItemIdCountStepDefinition || step is RepairMachineCountStepDefinition;

        [TestCase("W001", "ToxicCity", ToxicCityPack)]
        [TestCase("W002", "W002_DryCistern", DryCisternPack)]
        public void MissionLogic_CompletesInSeededOrders(string world, string scene, string packPath)
        {
            JobDefinition job = LoadPack(packPath).jobs[0];
            var rng = new DeterministicRandom(Seed);
            int unsupported = 0;
            foreach (JobStepDefinition step in job.steps) if (step == null || !Supported(step)) unsupported++;

            const int orders = 24;
            int completedOrders = 0, maxEvents = 0;
            for (int o = 0; o < orders; o++)
            {
                var rt = new JobRuntime();
                int completions = 0;
                rt.JobCompleted += () => completions++;
                // Random phase: one-time world actions (pickups, repairs) in a random order with the
                // job accepted at a random point among them, plus stray reports for other steps.
                var pool = new List<JobStepDefinition>();
                foreach (JobStepDefinition step in job.steps)
                    if (step != null && IsOneTimeWorldAction(step))
                        for (int k = 0; k < CountOf(step); k++) pool.Add(step);
                int startAt = rng.Range(0, pool.Count + 1);
                for (int i = 0; i <= pool.Count; i++)
                {
                    if (i == startAt) rt.StartJob(job);
                    if (i < pool.Count)
                    {
                        int pick = rng.Range(i, pool.Count);
                        JobStepDefinition t = pool[i]; pool[i] = pool[pick]; pool[pick] = t;
                        ReportOne(rt, pool[i]);
                    }
                    JobStepDefinition stray = job.steps[rng.Range(0, job.steps.Count)];
                    if (stray != null && !IsOneTimeWorldAction(stray) && rng.Chance(0.3)) ReportOne(rt, stray);
                }
                // Finish by doing whatever the current step still needs.
                for (int guard = 0; guard < 256 && !rt.IsComplete; guard++)
                {
                    JobStepDefinition step = job.steps[rt.CurrentStepIndex];
                    if (step == null || !Supported(step)) break;
                    ReportOne(rt, step);
                }
                // Reports after completion must not complete it again.
                foreach (JobStepDefinition step in job.steps) if (step != null && Supported(step)) ReportOne(rt, step);
                if (rt.IsComplete) completedOrders++;
                if (completions > maxEvents) maxEvents = completions;
            }
            GameplayVerificationOutput.Emit(new GameplayEvidence("GV-ROUTE-02", world, GameplayEvidenceKind.MeasuredEditMode)
                .WithSeed(Seed).About(job.jobId + " (" + scene + "), JobRuntime with the real mission asset")
                .Metric("seededOrders", orders).Metric("ordersCompleted", completedOrders)
                .Metric("completionEventsPerOrderMax", maxEvents).Metric("unsupportedStepKinds", unsupported)
                .Note("mission logic only; physical reachability is GV-ROUTE-03 (PlayMode)"));
        }

        [TestCase("W001", "ToxicCity", ToxicCityPack)]
        [TestCase("W002", "W002_DryCistern", DryCisternPack)]
        public void MissionLogic_EarlyPickupsCredited(string world, string scene, string packPath)
        {
            JobDefinition job = LoadPack(packPath).jobs[0];
            var rt = new JobRuntime();
            int earlyUnits = 0;
            // Everything that is a one-time world action happens before the job is accepted.
            foreach (JobStepDefinition step in job.steps)
                if (step != null && IsOneTimeWorldAction(step))
                    for (int k = 0; k < CountOf(step); k++) { ReportOne(rt, step); earlyUnits++; }
            rt.StartJob(job);
            int lost = 0;
            for (int guard = 0; guard < 256 && !rt.IsComplete; guard++)
            {
                JobStepDefinition step = job.steps[rt.CurrentStepIndex];
                if (step == null || !Supported(step)) break;
                if (IsOneTimeWorldAction(step)) lost++;
                ReportOne(rt, step);
            }
            GameplayVerificationOutput.Emit(new GameplayEvidence("GV-PICKUP-02", world, GameplayEvidenceKind.MeasuredEditMode)
                .About(job.jobId + " (" + scene + "), every pickup and repair done before accepting")
                .Metric("earlyUnits", earlyUnits).Metric("earlyProgressLost", lost).Metric("missionCompleted", rt.IsComplete));
        }

        [TestCase("W001", "ToxicCity", ToxicCityPack)]
        [TestCase("W002", "W002_DryCistern", DryCisternPack)]
        public void SaveHalfway_RealPackOpensCheckpointSession(string world, string scene, string packPath)
        {
            WorldPackDefinition pack = LoadPack(packPath);
            JobDefinition job = pack.jobs[0];
            bool opens = MissionCheckpointSession.TryOpen(ProfileSerializer.NewProfile(), scene, pack, out _, out string openError);
            var rt = new JobRuntime();
            rt.StartJob(job);
            bool captures = rt.TryCaptureCheckpoint(scene, "gv_probe", out _, out string captureError);
            int blankStepIds = 0;
            foreach (JobStepDefinition step in job.steps) if (step != null && string.IsNullOrEmpty(step.stepId)) blankStepIds++;
            int blankPlacements = 0;
            if (pack.collectibles != null)
                foreach (var c in pack.collectibles) if (c != null && string.IsNullOrWhiteSpace(c.placementId)) blankPlacements++;
            GameplayVerificationOutput.Emit(new GameplayEvidence("GV-SAVE-02", world, GameplayEvidenceKind.MeasuredEditMode)
                .About(job.jobId + " (" + scene + "), MissionCheckpointSession.TryOpen on the real pack")
                .Metric("checkpointSessionOpens", opens).Metric("midMissionCheckpointCaptures", captures)
                .Metric("checkpointRevision", job.checkpointRevision).Metric("replayPolicySet", job.replayPolicy != MissionReplayPolicy.Unspecified)
                .Metric("stepsWithoutStepId", blankStepIds).Metric("pickupsWithoutPlacementId", blankPlacements)
                .Note("open: " + (opens ? "ok" : openError)).Note("capture: " + (captures ? "ok" : captureError)));
        }

        [TestCase("W001", "ToxicCity", ToxicCityPack)]
        [TestCase("W002", "W002_DryCistern", DryCisternPack)]
        public void RepeatCompletion_RealMissionPayoutPath(string world, string scene, string packPath)
        {
            WorldPackDefinition pack = LoadPack(packPath);
            JobDefinition job = pack.jobs[0];
            var profile = ProfileSerializer.NewProfile();
            profile.GetWorld(scene, true);
            // Mirror of JobDirector: mission receipts only when the job carries a checkpoint revision;
            // otherwise the legacy JobRewards.Grant runs on every completion.
            bool receiptPath = job.checkpointRevision > 0;
            double Total()
            {
                ResourceSnapshot s = ResourceSnapshot.Of(profile);
                double sum = 0;
                foreach (string id in s.Ids) sum += s.Get(id);
                return sum;
            }
            void Complete()
            {
                if (receiptPath) MissionRewards.TryGrant(profile, job, scene, job.jobId + ":campaign", pack.flagsGranted, out _, out _);
                else JobRewards.Grant(job, profile);
            }
            Complete();
            double afterFirst = Total();
            Complete();
            double afterSecond = Total();
            GameplayVerificationOutput.Emit(new GameplayEvidence("GV-REPEAT-02", world, GameplayEvidenceKind.MeasuredEditMode)
                .About(job.jobId + " (" + scene + "), completed twice through the path JobDirector picks")
                .Metric("receiptPath", receiptPath).Metric("firstCompletionPaid", afterFirst)
                .Metric("repeatCompletionSurplus", afterSecond - afterFirst)
                .Note("payout path mirrored from JobDirector.UsesMissionCheckpoints (checkpointRevision > 0); a static read found no completion-flag guard before a job is started again"));
        }

        /// <summary>STATIC ANALYSIS, recorded as such: reads the world pack and the scene file text for
        /// the objects each mandatory step needs. It never plays the level, so it cannot pass GV-ROUTE-03.</summary>
        [TestCase("W001", "ToxicCity", ToxicCityPack)]
        [TestCase("W002", "W002_DryCistern", DryCisternPack)]
        public void PackSatisfiers_StaticRead(string world, string scene, string packPath)
        {
            WorldPackDefinition pack = LoadPack(packPath);
            JobDefinition job = pack.jobs[0];
            string scenePath = Path.GetFullPath(Path.Combine(Application.dataPath, "..", "Assets/Ziptide/Scenes/" + scene + ".unity"));
            bool sceneOnDisk = File.Exists(scenePath);
            string sceneText = sceneOnDisk ? File.ReadAllText(scenePath) : "";
            int markersMissing = 0, collectShortfall = 0, machinesMissing = 0, combatSteps = 0;
            var notes = new List<string>();
            foreach (JobStepDefinition step in job.steps)
            {
                if (step is GoToMarkerStepDefinition go)
                {
                    bool inPack = false;
                    if (pack.spawnMarkers != null)
                        foreach (var m in pack.spawnMarkers) if (m != null && m.markerId == go.markerId) inPack = true;
                    bool inScene = sceneText.Contains("Marker_" + go.markerId);
                    if (!inPack && !inScene) { markersMissing++; notes.Add("marker not found in pack or scene file: " + go.markerId); }
                }
                else if (step is CollectItemIdCountStepDefinition collect)
                {
                    int available = 0;
                    if (pack.collectibles != null)
                        foreach (var c in pack.collectibles) if (c != null && c.itemId == collect.itemId) available++;
                    if (available < collect.count) { collectShortfall += collect.count - available; notes.Add("short of " + collect.itemId); }
                }
                else if (step is RepairMachineCountStepDefinition repair)
                {
                    bool found = false;
                    if (pack.machines != null)
                        foreach (var m in pack.machines) if (m != null && m.machineId == repair.machineId) found = true;
                    if (!found) { machinesMissing++; notes.Add("machine not in pack: " + repair.machineId); }
                }
                else if (step is DisableDronesCountStepDefinition || step is ShootTargetsCountStepDefinition) combatSteps++;
            }
            var evidence = new GameplayEvidence("GV-ROUTE-03", world, GameplayEvidenceKind.StaticAnalysis)
                .About(job.jobId + " (" + scene + "), pack and scene file read, not played")
                .Metric("sceneFileOnDisk", sceneOnDisk).Metric("markersMissing", markersMissing)
                .Metric("collectShortfall", collectShortfall).Metric("machinesMissing", machinesMissing)
                .Metric("combatSteps", combatSteps)
                .Incomplete("softlockStates", "needs a PlayMode route probe")
                .Incomplete("goalReachable", "needs a PlayMode route probe");
            if (combatSteps > 0) evidence.Incomplete("combatSources", "drone and target spawns are not declared in the pack; needs the scene");
            foreach (string n in notes) evidence.Note(n);
            GameplayVerificationOutput.Emit(evidence);
        }
    }
}
