using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;
using Ziptide.Core;

namespace Ziptide.Tests.EditMode
{
    /// <summary>
    /// THE CANALS AS A ROUTE (⚖ Terry: the stalker interacts with the player's BOAT in the canals).
    /// Two rules make that real and both fail invisibly on a headset: the skiff has to stay in
    /// water it can actually travel, and the stalker has to escalate over trips instead of
    /// ambushing on trip one. These pin both — including the promises that the boat is never
    /// teleported or trapped and the creature is never lethal.
    /// </summary>
    public sealed class CanalWaterwayTests
    {
        [Test,Category("Canal.Ride")]
        public void ParkedHullCannotStartRideAndContactCannotSpinPilot()
        {
            var boat=new GameObject("boat");
            CanalRide.Reset();
            try
            {
                CanalRide.Report(boat.transform,false);
                Assert.IsNull(CanalRide.Hull);
                float yaw=0;
                for(int i=0;i<720;i++)
                {
                    CanalRide.Report(boat.transform,true);
                    yaw+=CanalRide.ConsumeYaw(1f/72);
                }
                Assert.AreEqual(yaw,CanalRide.TakeYaw(boat.transform),.01f);
                Assert.Zero(CanalRide.TakeYaw(boat.transform));
                Assert.AreEqual(1,CanalRide.Trip);
                Assert.AreEqual(CanalStalkerCore.BumpYawDegrees,yaw,.01f);
                CanalRide.Report(boat.transform,false);
                CanalRide.Report(boat.transform,true);
                Assert.AreEqual(2,CanalRide.Trip);
                Assert.Greater(CanalRide.RemainingYaw,0);
            }
            finally { CanalRide.Reset(); Object.DestroyImmediate(boat); }
        }

        [Test,Category("Skiff.Import")]
        public void HullHasRaisedNarrowBowAndOutwardFaces()
        {
            var mesh=Ziptide.Ship.VehicleRuntime.SalvageHull();
            var vertices=mesh.vertices;
            var t=mesh.triangles;
            Assert.Greater(mesh.bounds.max.z,.55f);
            for(int i=0;i<t.Length;i+=3)
            {
                var a=vertices[t[i]];
                var normal=Vector3.Cross(vertices[t[i+1]]-a,vertices[t[i+2]]-a);
                Assert.Greater(Vector3.Dot(normal,a),0,"inward or degenerate face "+i/3);
                if(a.z>.55f) Assert.Less(Mathf.Abs(a.x),.2f);
            }
        }

        [TestCase(1)]
        [TestCase(-1)]
        [Category("Canal.Ride")]
        public void QuayRunSupportsEitherDirectionAndRecovery(int direction)
        {
            var run=new QuayRun();
            var dock=Vector3.forward*74;
            Assert.False(run.Begin(Vector3.zero,74,9,1));
            Assert.True(run.Begin(dock,74,9,1));
            Assert.False(run.Visit(dock));
            Assert.False(run.Started);
            run.Visit(dock+Vector3.right*direction*2);
            Assert.Greater(run.Target.x*direction,0);
            for(int i=0;i<QuayRun.Count;i++)
            {
                var gate=run.Target;
                Assert.True(CanalWaterCore.InRingCanal(gate,74,9));
                Assert.False(run.Visit(gate+gate.normalized*3));
                Assert.AreEqual(i,run.Cleared);
                Assert.True(run.Visit(gate));
                Assert.False(run.Visit(gate));
            }
            Assert.True(run.Finished);
            Assert.True(run.Begin(dock,74,9,2));
            Assert.False(run.Finished);
            Assert.False(run.Started);
        }

        [TestCase(1)]
        [TestCase(-1)]
        [Category("Canal.Ride")]
        public void PatrolWarnsThenScoresOnlyAtCrossing(int direction)
        {
            var run=new QuayRun();
            var dock=Vector3.forward*74;
            run.Begin(dock,74,9,1);
            run.Visit(dock+Vector3.right*direction*3);
            Assert.True(run.Visit(run.Target));
            Assert.True(run.Recon);
            Assert.True(run.Visit(run.Target));
            Assert.True(run.Guarded);
            run.Advance(5,true);
            Assert.Zero(run.Flight,"a hitch must not skip the warning");
            for(int i=0;i<20;i++) run.Advance(.1f,true);
            Assert.AreEqual(1,run.Flight);
            Assert.False(run.Visit(dock));
            Assert.Zero(run.Tags);
            var forward=direction*Vector3.Cross(Vector3.up,run.Target.normalized);
            Assert.False(run.Visit(run.Strike-forward*1.9f),"approach is not a crossing");
            Assert.True(run.Visit(run.Strike+forward*1.9f),"sweep must catch a skipped frame");
            Assert.AreEqual(1,run.Tags);
            run.Visit(run.Target);
            for(int i=0;i<20;i++) run.Advance(.1f,true);
            var safe=run.Target+(run.Target-run.Strike).normalized*1.7f;
            Assert.True(CanalWaterCore.InRingCanal(safe,74,9));
            Assert.True(run.Visit(safe));
            Assert.AreEqual(1,run.Dodges);
            Assert.True(run.Visit(run.Target));
            Assert.True(run.Finished);
            run.Begin(dock,74,9,2);
            Assert.Zero(run.Dodges+run.Tags);
            Assert.False(run.Guarded);
        }

        private const float RingRadius = 74f;
        private const float RingWidth = 9f;

        private static List<CanalRect> Rects() => new List<CanalRect>
        {
            new CanalRect(new Vector3(-14f, 0f, 16f), new Vector2(14f, 30f)),
            new CanalRect(new Vector3(24f, 0f, -41f), new Vector2(24f, 6f)),
        };

        // ── the water lock ────────────────────────────────────────────────────────

        [Test]
        public void RingCanal_IsNavigableAllTheWayAround()
        {
            for (float deg = 0f; deg < 360f; deg += 15f)
            {
                float a = deg * Mathf.Deg2Rad;
                var p = new Vector3(Mathf.Cos(a) * RingRadius, 0f, Mathf.Sin(a) * RingRadius);
                Assert.IsTrue(CanalWaterCore.InRingCanal(p, RingRadius, RingWidth),
                    "the ring canal is the through-route; it must be navigable at " + deg + "°");
            }
        }

        [Test]
        public void DryLand_IsNotNavigable()
        {
            Assert.IsFalse(CanalWaterCore.IsNavigable(Vector3.zero, Rects(), RingRadius, RingWidth),
                "the city centre is not water");
            Assert.IsFalse(CanalWaterCore.IsNavigable(new Vector3(0f, 0f, 40f), Rects(), RingRadius, RingWidth));
        }

        [Test]
        public void AuthoredCanalRectangles_AreNavigable()
        {
            Assert.IsTrue(CanalWaterCore.IsNavigable(new Vector3(-14f, 0f, 16f), Rects(), RingRadius, RingWidth));
            Assert.IsTrue(CanalWaterCore.IsNavigable(new Vector3(24f, 0f, -41f), Rects(), RingRadius, RingWidth));
        }

        [Test]
        public void CorrectionIsZeroWhileAfloat_AndPointsBackWhenAground()
        {
            var afloat = new Vector3(RingRadius, 0f, 0f);
            Assert.AreEqual(Vector3.zero, CanalWaterCore.CorrectionDirection(afloat, Rects(), RingRadius, RingWidth));

            // Outside the ring: the push must point INWARD, back toward the channel.
            var outside = new Vector3(RingRadius + 20f, 0f, 0f);
            var push = CanalWaterCore.CorrectionDirection(outside, Rects(), RingRadius, RingWidth);
            Assert.Less(push.x, 0f, "a hull beached outside the ring is nudged back in");
            Assert.AreEqual(0f, push.y, "the correction is horizontal — never a lift");

            // Inside the ring: outward.
            var inside = new Vector3(RingRadius - 30f, 0f, 0f);
            Assert.Greater(CanalWaterCore.CorrectionDirection(inside, Rects(), RingRadius, RingWidth).x, 0f);
        }

        [Test]
        public void CorrectionIsAlwaysAUnitNudge_NeverATeleport()
        {
            for (float x = -200f; x <= 200f; x += 17f)
                for (float z = -200f; z <= 200f; z += 23f)
                {
                    var push = CanalWaterCore.CorrectionDirection(new Vector3(x, 0f, z), Rects(), RingRadius, RingWidth);
                    if (push == Vector3.zero) continue;
                    Assert.AreEqual(1f, push.magnitude, 0.001f,
                        "the lock pushes at a fixed speed; a variable-length vector would be a yank");
                }
        }

        [Test]
        public void NoWaterAuthored_MeansNoLock()
        {
            Assert.IsFalse(CanalWaterCore.IsNavigable(Vector3.zero, null, 0f, 0f));
            Assert.AreEqual(Vector3.zero, CanalWaterCore.CorrectionDirection(Vector3.zero, null, 0f, 0f),
                "a world with no canals must not push the boat anywhere");
        }

        // ── the stalker ───────────────────────────────────────────────────────────

        [Test]
        public void RideOne_IsOnlyEverTheShadow()
        {
            Assert.AreEqual(StalkerStage.Shadow,
                CanalStalkerCore.Stage(1, 5f, boatPresent: true, stunned: false),
                "the first trip must never touch the player — that is the whole 'escort, not ambush' rule");
            Assert.IsFalse(CanalStalkerCore.Contacts(StalkerStage.Shadow));
        }

        [Test]
        public void RepeatRides_EscalateToTheBump()
        {
            Assert.AreEqual(StalkerStage.Bump,
                CanalStalkerCore.Stage(CanalStalkerCore.RidesBeforeBump, 5f, true, false));
        }

        [Test]
        public void LingeringEscalatesWithinASingleRide()
        {
            Assert.AreEqual(StalkerStage.Bump,
                CanalStalkerCore.Stage(1, CanalStalkerCore.LingerSecondsToEscalate + 1f, true, false));
        }

        [Test]
        public void BlockingNeedsBothHistoryAndLingering()
        {
            Assert.AreEqual(StalkerStage.Block, CanalStalkerCore.Stage(
                CanalStalkerCore.RidesBeforeBlock, CanalStalkerCore.LingerSecondsToEscalate + 1f, true, false));
            Assert.AreNotEqual(StalkerStage.Block,
                CanalStalkerCore.Stage(CanalStalkerCore.RidesBeforeBlock, 1f, true, false),
                "just being a repeat visitor must not get the channel blocked");
        }

        [Test]
        public void NoBoat_MeansNoStalker()
        {
            Assert.AreEqual(StalkerStage.Absent, CanalStalkerCore.Stage(9, 999f, boatPresent: false, stunned: false),
                "on foot it is not there at all — this animal plays against the hull");
        }

        [Test]
        public void StunningItAlwaysWorks()
        {
            Assert.AreEqual(StalkerStage.Shadow, CanalStalkerCore.Stage(9, 999f, true, stunned: true),
                "the player's counter has to work at every escalation, or the block becomes a trap");
        }

        [Test]
        public void TheBlockAlwaysYields_AndTheBumpStaysComfortable()
        {
            Assert.Greater(CanalStalkerCore.BlockYieldSeconds, 0f);
            Assert.Less(CanalStalkerCore.BlockYieldSeconds, 15f, "a long block is a trap wearing a story's clothes");
            Assert.LessOrEqual(CanalStalkerCore.BumpYawDegrees, 15f,
                "a bigger shove than this is a comfort event, not a warning");
        }
    }
}
