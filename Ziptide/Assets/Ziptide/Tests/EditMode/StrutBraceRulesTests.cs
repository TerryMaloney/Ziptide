using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;
using Ziptide.Content;
using Ziptide.Core;
using Ziptide.Gameplay;

namespace Ziptide.Tests.EditMode
{
    /// <summary>
    /// PORTAL SLICE steps 3–5 — the brace's pure rules, the authored W000 coupler mount, and the
    /// coupler repair waiting for the brace (driven by script, the same release path a hand takes).
    /// </summary>
    public class StrutBraceRulesTests
    {
        private static readonly StrutHub[] Hubs =
        {
            new StrutHub("A", 0f, 1f, 0f),
            new StrutHub("B", 1f, 1f, 0f),
        };

        [Test]
        public void RepairGate_FollowsTheForgivenessLaw()
        {
            Assert.IsTrue(StrutBraceRules.IsRepairOpen(braceDefined: false, braceFound: false, braced: false));
            Assert.IsTrue(StrutBraceRules.IsRepairOpen(true, braceFound: false, braced: false),
                "a brace missing from the scene must never strand the route");
            Assert.IsFalse(StrutBraceRules.IsRepairOpen(true, true, braced: false));
            Assert.IsTrue(StrutBraceRules.IsRepairOpen(true, true, braced: true));
        }

        [Test]
        public void NearestHub_RespectsTheSnapRadius()
        {
            Assert.AreEqual("A", StrutBraceRules.NearestHub(0.05f, 1f, 0f, Hubs, 0.08f));
            Assert.IsNull(StrutBraceRules.NearestHub(0.09f, 1f, 0f, Hubs, 0.08f));
            Assert.AreEqual("B", StrutBraceRules.NearestHub(0.97f, 1.02f, 0f, Hubs, 0.08f));
            Assert.IsNull(StrutBraceRules.NearestHub(0f, 1f, 0f, null, 0.08f));
        }

        [Test]
        public void HubPair_NeedsBothEndsOnDifferentHubs()
        {
            Assert.IsTrue(StrutBraceRules.TryFindHubPair(0f, 1f, 0f, 1f, 1f, 0f, Hubs, 0.08f, out var a, out var b));
            Assert.AreEqual("A", a);
            Assert.AreEqual("B", b);
            Assert.IsFalse(StrutBraceRules.TryFindHubPair(0f, 1f, 0f, 0.5f, 1f, 0f, Hubs, 0.08f, out a, out b));
            Assert.IsNull(a);
            Assert.IsFalse(StrutBraceRules.TryFindHubPair(0f, 1f, 0f, 0.01f, 1f, 0f, Hubs, 0.08f, out a, out b),
                "both ends on one hub is not a placement");
        }

        [Test]
        public void BracedFlag_AndWaitingLog_HaveStableShapes()
        {
            Assert.AreEqual("STRUT_BRACED_W000_COUPLER_MOUNT", StrutBraceRules.BracedFlag("w000_coupler_mount"));
            string log = StrutBraceRules.RepairWaitingLog("gate_coupler", "w000_coupler_mount");
            Assert.AreEqual("ZIPTIDE: REPAIR_WAITING id=gate_coupler reason=unbraced frame=w000_coupler_mount", log);
            StringAssert.DoesNotContain("BLOCKED", log, "early panel tries are normal play, not a problem tag");
            StringAssert.DoesNotContain("FAIL", log);
        }

        [Test]
        public void IntroHesitation_AccruesOnlyNearAnUnstartedMount()
        {
            float t = StrutBraceRules.AccrueHesitation(0f, 0.5f, 2f, 0);
            Assert.AreEqual(0.5f, t, 1e-5f);
            t = StrutBraceRules.AccrueHesitation(t, 0.5f, 2f, 0);
            Assert.AreEqual(1f, t, 1e-5f);
            Assert.AreEqual(0f, StrutBraceRules.AccrueHesitation(t, 0.5f, StrutBraceRules.IntroRadius + 0.1f, 0),
                "stepping away resets the clock");
            Assert.AreEqual(0f, StrutBraceRules.AccrueHesitation(t, 0.5f, 1f, 1), "a placed strut means no intro");
        }

        [Test]
        public void WrongGapHint_FiresOnceAtTheThreshold()
        {
            Assert.IsFalse(StrutBraceRules.ShouldHintAfterMiss(1));
            Assert.IsTrue(StrutBraceRules.ShouldHintAfterMiss(StrutBraceRules.WrongGapMisses));
            Assert.IsFalse(StrutBraceRules.ShouldHintAfterMiss(StrutBraceRules.WrongGapMisses + 1));
        }

        [Test]
        public void RillLines_ForTheBrace_AreAuthored()
        {
            string author = System.IO.File.ReadAllText(
                System.IO.Path.Combine(Application.dataPath, "Ziptide/Editor/Patching/RillLineAuthor.cs"));
            StringAssert.Contains("Cue(StrutBraceRules.MountIntroLineId", author);
            StringAssert.Contains("Cue(StrutBraceRules.WrongGapLineId", author);
            StringAssert.Contains("StrutBraceRules.BracedFlag(StrutFrameLibrary.W000CouplerFrameId)", author);
        }

        [Test]
        public void SliceCompletes_OnceBracedAndArrivedInToxicCity()
        {
            Assert.IsTrue(SliceCompletion.IsComplete(ZiptideConstants.SceneToxicCity, braced: true, alreadyLogged: false));
            Assert.IsFalse(SliceCompletion.IsComplete(ZiptideConstants.SceneToxicCity, braced: false, alreadyLogged: false),
                "a dev warp past the brace is not the slice");
            Assert.IsFalse(SliceCompletion.IsComplete(ZiptideConstants.SceneW000, true, false));
            Assert.IsFalse(SliceCompletion.IsComplete(ZiptideConstants.SceneToxicCity, true, alreadyLogged: true));
            Assert.AreEqual("ZIPTIDE: SLICE_COMPLETE dest=ToxicCity profile=GoldenSlice",
                SliceCompletion.Log("ToxicCity", "GoldenSlice"));
        }

        [Test]
        public void W000CouplerMount_IsAuthoredForTheGateCoupler()
        {
            var spec = StrutFrameLibrary.ForMachine("gate_coupler");
            Assert.IsNotNull(spec);
            Assert.AreEqual(StrutFrameLibrary.W000CouplerFrameId, spec.FrameId);
            Assert.AreEqual("gate_coupler", spec.GatesMachineId);
            Assert.IsNull(StrutFrameLibrary.ForMachine("cistern_pump"), "other repairs stay ungated");
            Assert.IsNull(StrutFrameLibrary.ForMachine(null));

            var graph = spec.BuildGraph();
            Assert.AreEqual(3, graph.HubCount);
            Assert.AreEqual(3, graph.RequiredCount);
            Assert.IsFalse(graph.IsBraced);
        }

        [Test]
        public void W000CouplerMount_HubsSitInChildReach()
        {
            // The machine's origin sits 0.1 m above the deck (WorldJobLibrary's gate_coupler entry).
            const float machineBaseHeight = 0.1f;
            foreach (var hub in StrutFrameLibrary.ForMachine("gate_coupler").Hubs)
            {
                float aboveDeck = hub.Value.y + machineBaseHeight;
                Assert.That(aboveDeck, Is.InRange(0.6f, 1.4f), hub.Key + " must be reachable standing or seated");
            }
        }

        [Test]
        public void W000CouplerMount_RackBracesIt_AndTheDecoyFitsNothing()
        {
            var spec = StrutFrameLibrary.ForMachine("gate_coupler");
            var graph = spec.BuildGraph();
            var fits = 0;
            foreach (float length in spec.RackLengths)
            {
                bool placed = false;
                foreach (var edge in graph.Edges)
                {
                    if (graph.TryPlace(length, edge.HubA, edge.HubB) == StrutPlaceResult.Placed)
                    {
                        placed = true;
                        break;
                    }
                }
                if (placed) fits++;
            }
            Assert.AreEqual(3, fits, "three rack struts fill the three gaps; the fourth is the decoy");
            Assert.IsTrue(graph.IsBraced);
        }

        [Test]
        public void CouplerRepair_WaitsForTheBrace_ThenOpens()
        {
            GameObject root = null;
            try
            {
                root = new GameObject("StrutBraceCoupler");
                var machine = root.AddComponent<RepairableMachine>();
                machine.Init(new MachineSpawnDefinition { machineId = "gate_coupler", partItemId = "coupler_cell" }, null);
                Assert.IsTrue(machine.RepairOpen, "an ungated machine is open");

                var brace = StrutBraceRuntime.AttachTo(machine);
                Assert.IsNotNull(brace);
                Assert.AreEqual(4, brace.Struts.Count);
                Assert.IsFalse(machine.RepairOpen, "the coupler waits for its brace");
                var panelGrab = root.transform.Find("Panel")
                    .GetComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();
                Assert.IsFalse(panelGrab.enabled, "the access panel can't be grabbed yet");

                StrutItem decoy = null;
                var placed = new List<StrutItem>();
                foreach (var strut in brace.Struts)
                {
                    if (Mathf.Approximately(strut.Length, 1.2f)) { decoy = strut; continue; }
                    Assert.IsTrue(OfferToMatchingGap(brace, strut), strut.Length + " m strut should snap into its gap");
                    placed.Add(strut);
                }

                Assert.IsTrue(brace.IsBraced);
                Assert.IsTrue(machine.RepairOpen);
                Assert.IsTrue(panelGrab.enabled, "the panel opens once braced");

                Assert.IsNotNull(decoy);
                Vector3 home = decoy.transform.position;
                Assert.IsFalse(decoy.ReleaseAt(Midpoint(brace, "hub_low_out", "hub_top"), Quaternion.identity));
                Assert.AreEqual(home, decoy.transform.position, "a strut that doesn't snap goes back to its rack slot");

                brace.OnStrutLifted(placed[0]);
                Assert.IsFalse(brace.IsBraced, "pulling a strut out unbraces the mount");
                Assert.IsFalse(machine.RepairOpen);
                Assert.IsFalse(panelGrab.enabled);
            }
            finally
            {
                if (root != null) Object.DestroyImmediate(root);
                var part = GameObject.Find("Part_coupler_cell");
                if (part != null) Object.DestroyImmediate(part);
            }
        }

        [Test]
        public void WrongLength_IsRejected_AndReturnsHome()
        {
            GameObject root = null;
            try
            {
                root = new GameObject("StrutBraceWrongLength");
                var machine = root.AddComponent<RepairableMachine>();
                machine.Init(new MachineSpawnDefinition { machineId = "gate_coupler", partItemId = "coupler_cell" }, null);
                var brace = StrutBraceRuntime.AttachTo(machine);

                StrutItem shortest = null;
                foreach (var s in brace.Struts)
                    if (shortest == null || s.Length < shortest.Length) shortest = s;
                Vector3 home = shortest.transform.position;

                // The 0.6 m strut offered across the 1.0 m diagonal: both ends can't reach, so no snap.
                Vector3 a = brace.HubWorldPosition("hub_low_out"), b = brace.HubWorldPosition("hub_top");
                Assert.IsFalse(shortest.ReleaseAt((a + b) * 0.5f, Quaternion.FromToRotation(Vector3.up, (a - b).normalized)));
                Assert.AreEqual(home, shortest.transform.position);
                Assert.AreEqual(0, brace.PlacedCount);
                Assert.IsFalse(machine.RepairOpen);
            }
            finally
            {
                if (root != null) Object.DestroyImmediate(root);
                var part = GameObject.Find("Part_coupler_cell");
                if (part != null) Object.DestroyImmediate(part);
            }
        }

        private static readonly string[][] Gaps =
        {
            new[] { "hub_low_in", "hub_low_out" },
            new[] { "hub_low_in", "hub_top" },
            new[] { "hub_low_out", "hub_top" },
        };

        // Hold the strut centred on each gap in turn, aligned hub to hub, and let go.
        private static bool OfferToMatchingGap(StrutBraceRuntime brace, StrutItem strut)
        {
            foreach (var gap in Gaps)
            {
                Vector3 a = brace.HubWorldPosition(gap[0]), b = brace.HubWorldPosition(gap[1]);
                if (Mathf.Abs(Vector3.Distance(a, b) - strut.Length) > 0.01f) continue;
                return strut.ReleaseAt((a + b) * 0.5f, Quaternion.FromToRotation(Vector3.up, (a - b).normalized));
            }
            return false;
        }

        private static Vector3 Midpoint(StrutBraceRuntime brace, string a, string b)
            => (brace.HubWorldPosition(a) + brace.HubWorldPosition(b)) * 0.5f;
    }
}
