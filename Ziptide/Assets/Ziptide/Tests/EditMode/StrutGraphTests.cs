using System;
using NUnit.Framework;
using Ziptide.Core;

namespace Ziptide.Tests.EditMode
{
    /// <summary>PORTAL SLICE step 1 — the pure hub-and-strut graph's contract (fixed hubs, length rule, brace, save).</summary>
    public class StrutGraphTests
    {
        // A right triangle: A–B is 1.0 m, A–C is 0.6 m, B–C is ~1.166 m. All three edges brace it.
        private static StrutGraph MakeTriangle(bool bcRequired = true)
        {
            return new StrutGraph("w000_coupler",
                new[]
                {
                    new StrutHub("A", 0f, 0f, 0f),
                    new StrutHub("B", 1f, 0f, 0f),
                    new StrutHub("C", 0f, 0.6f, 0f),
                },
                new[]
                {
                    new StrutEdge("A", "B"),
                    new StrutEdge("A", "C"),
                    new StrutEdge("B", "C", bcRequired),
                });
        }

        private static float BC => (float)Math.Sqrt(1.0 + 0.36);

        [Test]
        public void NewFrame_IsEmpty_AndNotBraced()
        {
            var g = MakeTriangle();
            Assert.AreEqual(3, g.HubCount);
            Assert.AreEqual(3, g.EdgeCount);
            Assert.AreEqual(0, g.PlacedCount);
            Assert.AreEqual(3, g.RequiredCount);
            Assert.IsFalse(g.IsBraced);
        }

        [Test]
        public void RightLength_Places_AndIsOrderIndependent()
        {
            var g = MakeTriangle();
            Assert.AreEqual(StrutPlaceResult.Placed, g.TryPlace(1f, "B", "A"));
            Assert.IsTrue(g.IsPlaced("A", "B"));
            Assert.IsTrue(g.IsPlaced("B", "A"));
            Assert.AreEqual(1, g.PlacedCount);
        }

        [Test]
        public void LengthWithinTolerance_Places_OutsideIsRejected()
        {
            var g = MakeTriangle();
            Assert.AreEqual(StrutPlaceResult.WrongLength, g.TryPlace(1f + StrutGraph.DefaultLengthTolerance * 2f, "A", "B"));
            Assert.AreEqual(StrutPlaceResult.WrongLength, g.TryPlace(0.6f, "A", "B"), "the short strut must not fit the long gap");
            Assert.AreEqual(0, g.PlacedCount);
            Assert.AreEqual(StrutPlaceResult.Placed, g.TryPlace(1f + StrutGraph.DefaultLengthTolerance * 0.5f, "A", "B"));
        }

        [Test]
        public void SecondStrut_OnSameEdge_IsRejected()
        {
            var g = MakeTriangle();
            g.TryPlace(1f, "A", "B");
            Assert.AreEqual(StrutPlaceResult.AlreadyPlaced, g.TryPlace(1f, "B", "A"));
            Assert.AreEqual(1, g.PlacedCount);
        }

        [Test]
        public void UnknownHub_SameHub_AndUndeclaredEdge_AreRejected()
        {
            var g = new StrutGraph("f",
                new[] { new StrutHub("A", 0, 0, 0), new StrutHub("B", 1, 0, 0), new StrutHub("C", 2, 0, 0) },
                new[] { new StrutEdge("A", "B") });
            Assert.AreEqual(StrutPlaceResult.UnknownHub, g.TryPlace(1f, "A", "Z"));
            Assert.AreEqual(StrutPlaceResult.UnknownHub, g.TryPlace(1f, null, "A"));
            Assert.AreEqual(StrutPlaceResult.SameHub, g.TryPlace(0f, "A", "A"));
            Assert.AreEqual(StrutPlaceResult.NotAnEdge, g.TryPlace(1f, "B", "C"), "fixed hubs: only declared edges take a strut");
            Assert.AreEqual(0, g.PlacedCount);
        }

        [Test]
        public void Check_DoesNotChangeState()
        {
            var g = MakeTriangle();
            Assert.AreEqual(StrutPlaceResult.Placed, g.Check(1f, "A", "B"));
            Assert.AreEqual(0, g.PlacedCount);
        }

        [Test]
        public void AllRequiredEdges_BraceTheFrame()
        {
            var g = MakeTriangle();
            g.TryPlace(1f, "A", "B");
            g.TryPlace(0.6f, "A", "C");
            Assert.IsFalse(g.IsBraced);
            Assert.AreEqual(StrutPlaceResult.Placed, g.TryPlace(BC, "B", "C"));
            Assert.IsTrue(g.IsBraced);
        }

        [Test]
        public void OptionalEdge_IsNotNeededToBrace()
        {
            var g = MakeTriangle(bcRequired: false);
            Assert.AreEqual(2, g.RequiredCount);
            g.TryPlace(1f, "A", "B");
            g.TryPlace(0.6f, "A", "C");
            Assert.IsTrue(g.IsBraced);
        }

        [Test]
        public void Removing_AStrut_UnbracesTheFrame()
        {
            var g = MakeTriangle();
            g.TryPlace(1f, "A", "B");
            g.TryPlace(0.6f, "A", "C");
            g.TryPlace(BC, "B", "C");
            Assert.IsTrue(g.Remove("C", "A"));
            Assert.IsFalse(g.IsBraced);
            Assert.IsFalse(g.Remove("C", "A"), "removing an empty edge reports false");
            Assert.AreEqual(StrutPlaceResult.Placed, g.TryPlace(0.6f, "A", "C"), "the freed edge takes a strut again");
        }

        [Test]
        public void FrameWithNoRequiredEdges_NeverBraces()
        {
            var g = new StrutGraph("f",
                new[] { new StrutHub("A", 0, 0, 0), new StrutHub("B", 1, 0, 0) },
                new[] { new StrutEdge("A", "B", required: false) });
            g.TryPlace(1f, "A", "B");
            Assert.IsFalse(g.IsBraced);
        }

        [Test]
        public void RequiredLength_IsHubDistance_OrMinusOne()
        {
            var g = MakeTriangle();
            Assert.AreEqual(1f, g.RequiredLength("A", "B"), 1e-5f);
            Assert.AreEqual(BC, g.RequiredLength("C", "B"), 1e-5f);
            Assert.AreEqual(-1f, g.RequiredLength("A", "Z"));
        }

        [Test]
        public void Serialize_IsSortedAndStable()
        {
            var g = MakeTriangle();
            Assert.AreEqual(string.Empty, g.Serialize());
            g.TryPlace(BC, "C", "B");
            g.TryPlace(1f, "B", "A");
            Assert.AreEqual("A|B;B|C", g.Serialize());
        }

        [Test]
        public void Restore_RoundTrips_TheBrace()
        {
            var g = MakeTriangle();
            g.TryPlace(1f, "A", "B");
            g.TryPlace(0.6f, "A", "C");
            g.TryPlace(BC, "B", "C");
            string saved = g.Serialize();

            var fresh = MakeTriangle();
            Assert.AreEqual(3, fresh.Restore(saved));
            Assert.IsTrue(fresh.IsBraced);
            Assert.AreEqual(saved, fresh.Serialize());
        }

        [Test]
        public void Restore_SkipsStaleOrJunkTokens_AndReplacesOldState()
        {
            var g = MakeTriangle();
            g.TryPlace(0.6f, "A", "C");
            Assert.AreEqual(2, g.Restore("A|B;A|Z;junk;|B;A|;B|C;A|B"), "the repeated A|B is not counted twice");
            Assert.IsTrue(g.IsPlaced("A", "B"));
            Assert.IsTrue(g.IsPlaced("B", "C"));
            Assert.IsFalse(g.IsPlaced("A", "C"), "restore replaces what was placed before");
            Assert.AreEqual(0, g.Restore(null));
            Assert.AreEqual(0, g.PlacedCount);
        }

        [Test]
        public void BadFrameDefinitions_Throw()
        {
            var two = new[] { new StrutHub("A", 0, 0, 0), new StrutHub("B", 1, 0, 0) };
            Assert.Throws<ArgumentException>(() => new StrutGraph("", two, new StrutEdge[0]));
            Assert.Throws<ArgumentException>(() => new StrutGraph("f",
                new[] { new StrutHub("A", 0, 0, 0), new StrutHub("A", 1, 0, 0) }, new StrutEdge[0]));
            Assert.Throws<ArgumentException>(() => new StrutGraph("f",
                new[] { new StrutHub("A|1", 0, 0, 0) }, new StrutEdge[0]));
            Assert.Throws<ArgumentException>(() => new StrutGraph("f", two, new[] { new StrutEdge("A", "Z") }));
            Assert.Throws<ArgumentException>(() => new StrutGraph("f", two, new[] { new StrutEdge("A", "A") }));
            Assert.Throws<ArgumentException>(() => new StrutGraph("f", two,
                new[] { new StrutEdge("A", "B"), new StrutEdge("B", "A") }));
        }

        [Test]
        public void LogLines_UseTheZiptideTagShape()
        {
            Assert.AreEqual("ZIPTIDE: STRUT_PLACED frame=f hub_a=A hub_b=B", StrutLog.Placed("f", "A", "B"));
            Assert.AreEqual("ZIPTIDE: STRUT_REMOVED frame=f hub_a=A hub_b=B", StrutLog.Removed("f", "A", "B"));
            Assert.AreEqual("ZIPTIDE: STRUT_REJECTED frame=f hub_a=A hub_b=B reason=length",
                StrutLog.Rejected("f", "A", "B", StrutPlaceResult.WrongLength));
            Assert.AreEqual("ZIPTIDE: FRAME_BRACED frame=f", StrutLog.Braced("f"));
        }
    }
}
