using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;
using Ziptide.Core;

namespace Ziptide.Tests.EditMode
{
    /// <summary>
    /// Pins the Arc Caster's chain rules: who the lightning visits, in what order, how far it
    /// reaches, and that every bolt touches both ends. The showcase depends on the chain being
    /// predictable: same room, same shot, same jumps.
    /// </summary>
    public class ArcChainCoreTests
    {
        private static List<Vector3> Row(params float[] xs)
        {
            var list = new List<Vector3>();
            foreach (float x in xs) list.Add(new Vector3(x, 0f, 0f));
            return list;
        }

        [Test]
        public void Chain_StartsAtFirstHit_ThenNearestFirst()
        {
            // 0 at origin; 2 is nearest to 0, then 1 is nearest to 2.
            var c = Row(0f, 5f, 2f, 9f);
            var chain = ArcChainCore.BuildChain(0, c, 3, 6f);
            CollectionAssert.AreEqual(new[] { 0, 2, 1, 3 }, chain);
        }

        [Test]
        public void Chain_RespectsJumpRadius()
        {
            var c = Row(0f, 7f);
            var chain = ArcChainCore.BuildChain(0, c, 3, 6f);
            CollectionAssert.AreEqual(new[] { 0 }, chain, "7 m is beyond a 6 m jump");
        }

        [Test]
        public void Chain_RespectsMaxJumps()
        {
            var c = Row(0f, 1f, 2f, 3f, 4f, 5f);
            var chain = ArcChainCore.BuildChain(0, c, 3, 6f);
            Assert.AreEqual(4, chain.Count, "first hit + 3 jumps");
        }

        [Test]
        public void Chain_NeverVisitsTheSameTargetTwice()
        {
            var c = Row(0f, 1f, 1.5f);
            var chain = ArcChainCore.BuildChain(1, c, 5, 6f);
            Assert.AreEqual(3, chain.Count);
            CollectionAssert.AllItemsAreUnique(chain);
        }

        [Test]
        public void Chain_TieGoesToLowerIndex()
        {
            // 1 and 2 are both exactly 3 m from 0.
            var c = new List<Vector3> { Vector3.zero, new Vector3(3f, 0f, 0f), new Vector3(-3f, 0f, 0f) };
            var chain = ArcChainCore.BuildChain(0, c, 1, 6f);
            CollectionAssert.AreEqual(new[] { 0, 1 }, chain);
        }

        [Test]
        public void Chain_MissDoesNotChain()
        {
            var c = Row(0f, 1f);
            Assert.AreEqual(0, ArcChainCore.BuildChain(-1, c, 3, 6f).Count);
            Assert.AreEqual(0, ArcChainCore.BuildChain(5, c, 3, 6f).Count);
            Assert.AreEqual(0, ArcChainCore.BuildChain(0, null, 3, 6f).Count);
        }

        [Test]
        public void Chain_ReusesCallerBuffer()
        {
            var buffer = new List<int> { 42, 43 };
            var chain = ArcChainCore.BuildChain(0, Row(0f, 1f), 3, 6f, buffer);
            Assert.AreSame(buffer, chain);
            CollectionAssert.AreEqual(new[] { 0, 1 }, chain);
        }

        [Test]
        public void Bolt_EndpointsAreExact()
        {
            var a = new Vector3(1f, 2f, 3f);
            var b = new Vector3(-4f, 5f, 10f);
            var pts = new Vector3[16];
            int n = ArcChainCore.BuildBolt(a, b, 7, 0.3f, 10, pts);
            Assert.AreEqual(11, n);
            Assert.AreEqual(a, pts[0]);
            Assert.AreEqual(b, pts[10]);
        }

        [Test]
        public void Bolt_IsDeterministicPerSeed()
        {
            var p1 = new Vector3[9];
            var p2 = new Vector3[9];
            var p3 = new Vector3[9];
            ArcChainCore.BuildBolt(Vector3.zero, Vector3.forward * 4f, 123, 0.3f, 8, p1);
            ArcChainCore.BuildBolt(Vector3.zero, Vector3.forward * 4f, 123, 0.3f, 8, p2);
            ArcChainCore.BuildBolt(Vector3.zero, Vector3.forward * 4f, 124, 0.3f, 8, p3);
            CollectionAssert.AreEqual(p1, p2);
            CollectionAssert.AreNotEqual(p1, p3, "a new seed is a new flicker frame");
        }

        [Test]
        public void Bolt_StaysWithinJitterOfTheLine()
        {
            const float jitter = 0.25f;
            var pts = new Vector3[25];
            for (int seed = 0; seed < 50; seed++)
            {
                ArcChainCore.BuildBolt(Vector3.zero, Vector3.forward * 6f, seed, jitter, 24, pts);
                for (int i = 0; i <= 24; i++)
                {
                    float sideways = new Vector2(pts[i].x, pts[i].y).magnitude;
                    Assert.LessOrEqual(sideways, jitter + 1e-4f, "seed " + seed + " point " + i);
                    Assert.AreEqual(6f * i / 24f, pts[i].z, 1e-4f, "progress along the bolt is even");
                }
            }
        }

        [Test]
        public void Bolt_RefusesTooSmallBuffer()
        {
            Assert.AreEqual(0, ArcChainCore.BuildBolt(Vector3.zero, Vector3.one, 1, 0.2f, 8, new Vector3[4]));
        }

        [Test]
        public void Bolt_HandlesZeroLengthAndVertical()
        {
            var pts = new Vector3[5];
            Assert.AreEqual(5, ArcChainCore.BuildBolt(Vector3.one, Vector3.one, 3, 0.2f, 4, pts));
            Assert.AreEqual(5, ArcChainCore.BuildBolt(Vector3.zero, Vector3.up * 3f, 3, 0.2f, 4, pts));
            foreach (var p in pts) Assert.IsFalse(float.IsNaN(p.x) || float.IsNaN(p.y) || float.IsNaN(p.z));
        }

        [Test]
        public void Segments_AreClamped()
        {
            Assert.AreEqual(ArcChainCore.MinSegments, ArcChainCore.SegmentsFor(0.1f));
            Assert.AreEqual(ArcChainCore.MaxSegments, ArcChainCore.SegmentsFor(500f));
            Assert.AreEqual(10, ArcChainCore.SegmentsFor(4.4f, 0.45f));
        }

        [Test]
        public void LinkWidth_ThinsWithEachHop()
        {
            float w0 = ArcChainCore.LinkWidth(0.04f, 0);
            float w1 = ArcChainCore.LinkWidth(0.04f, 1);
            float w2 = ArcChainCore.LinkWidth(0.04f, 2);
            Assert.AreEqual(0.04f, w0, 1e-6f);
            Assert.Less(w1, w0);
            Assert.Less(w2, w1);
        }

        [Test]
        public void Rng_StaysInRange()
        {
            var rng = new ArcRng(99);
            for (int i = 0; i < 1000; i++)
            {
                float v = rng.Next01();
                Assert.GreaterOrEqual(v, 0f);
                Assert.Less(v, 1f);
            }
        }
    }
}
