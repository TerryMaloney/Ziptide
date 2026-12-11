using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;
using Ziptide.Content;

namespace Ziptide.Tests.EditMode
{
    /// <summary>
    /// The 2026-12-11 editor capture of ToxicCity showed the shanty wedges as a sparse scatter of single
    /// boxes covering about half the ground, against K1/K7's packed habitation blocks. These tests pin
    /// what the replacement planner promises: dense like the concept, but with lanes a player can walk,
    /// radial canals left open, the tall stacks facing the tower, and a hard budget - all from a seed.
    /// </summary>
    public sealed class ShantyWedgePlannerTests
    {
        // ToxicCityLayout's ring numbers, as RingCityBuilder.BuildWedges passes them.
        private const float Inner = 74f + 9f * 0.7f;
        private const float Outer = 108f;
        private const int Wedges = 5;
        private const int Canals = 4;
        private const float CanalWidth = 9f * 0.8f;
        private const float CanalPhase = 0.35f;
        private const int Seed = 1337 ^ 0x5A17E;

        private static List<ShantyPlot> Plan(int seed = Seed)
        {
            return ShantyWedgePlanner.Plan(Inner, Outer, Wedges, Canals, CanalWidth, CanalPhase, seed,
                ShantyWedgeSettings.Default);
        }

        [Test]
        public void TheSameSeed_PlansTheSameCity()
        {
            List<ShantyPlot> a = Plan(), b = Plan();
            Assert.AreEqual(a.Count, b.Count);
            for (int i = 0; i < a.Count; i++)
            {
                Assert.AreEqual(a[i].Angle, b[i].Angle);
                Assert.AreEqual(a[i].Radius, b[i].Radius);
                Assert.AreEqual(a[i].Storeys.Count, b[i].Storeys.Count);
                Assert.AreEqual(a[i].TopHeight, b[i].TopHeight);
            }
            Assert.AreNotEqual(Plan(Seed + 1)[0].Angle, a[0].Angle, "a different seed plans a different city");
        }

        [Test]
        public void EveryWedgeIsBuiltOn_AndEveryPlotStaysInsideTheBand()
        {
            List<ShantyPlot> plots = Plan();
            var perWedge = new int[Wedges];
            foreach (ShantyPlot p in plots)
            {
                perWedge[p.Wedge]++;
                Assert.GreaterOrEqual(p.Radius - p.Depth * 0.5f, Inner - 0.01f, "inside the canal ring");
                Assert.LessOrEqual(p.Radius + p.Depth * 0.5f, Outer + 0.01f, "past the wedge edge");
            }
            for (int w = 0; w < Wedges; w++)
                Assert.Greater(perWedge[w], 25, "wedge " + w + " is too thin to read as habitation");
        }

        [Test]
        public void RowsArePacked_LikeK1_NotScattered()
        {
            // Built share of each row's arc. The scatter this replaced covered about 0.5.
            foreach (var row in Rows(Plan()))
            {
                float built = 0f;
                foreach (ShantyPlot p in row.Value) built += p.Width;
                float rowArc = ShantyWedgeSettings.Default.WedgeFill * (Mathf.PI * 2f / Wedges) * row.Value[0].Radius;
                Assert.Greater(built / rowArc, 0.6f, "row " + row.Key + " is too sparse");
            }
        }

        [Test]
        public void EveryRowKeepsAWalkableLane()
        {
            foreach (var row in Rows(Plan()))
            {
                List<ShantyPlot> sorted = row.Value;
                sorted.Sort((x, y) => x.Angle.CompareTo(y.Angle));
                float widest = 0f;
                for (int i = 1; i < sorted.Count; i++)
                {
                    float gap = (sorted[i].Angle - sorted[i - 1].Angle) * sorted[i].Radius
                        - (sorted[i].Width + sorted[i - 1].Width) * 0.5f;
                    widest = Mathf.Max(widest, gap);
                }
                Assert.GreaterOrEqual(widest, 2.0f, "row " + row.Key + " has no lane a player can walk");
            }
        }

        [Test]
        public void RadialCanalsAreLeftOpen()
        {
            foreach (ShantyPlot p in Plan())
            {
                for (int c = 0; c < Canals; c++)
                {
                    float canal = ShantyWedgePlanner.RadialCanalAngle(c, Canals, CanalPhase);
                    float clearance = Mathf.Abs(ShantyWedgePlanner.AngleDelta(canal, p.Angle)) * p.Radius
                        - p.Width * 0.5f;
                    Assert.GreaterOrEqual(clearance, CanalWidth * 0.5f,
                        "a plot stands in radial canal " + c + " at angle " + p.Angle);
                }
            }
        }

        [Test]
        public void TheTallStacksFaceTheTower()
        {
            Dictionary<int, List<ShantyPlot>> byRow = new Dictionary<int, List<ShantyPlot>>();
            foreach (ShantyPlot p in Plan())
            {
                if (!byRow.TryGetValue(p.Row, out var list)) byRow[p.Row] = list = new List<ShantyPlot>();
                list.Add(p);
            }
            int innerRow = 0, outerRow = byRow.Count - 1;
            Assert.Greater(Average(byRow[innerRow]), Average(byRow[outerRow]),
                "the rows facing the tower should stack higher than the rows along the sea wall");
            foreach (ShantyPlot p in byRow[outerRow])
                Assert.LessOrEqual(p.Storeys.Count, ShantyWedgeSettings.Default.MaxStoreysOuter);
        }

        [Test]
        public void StoreysStack_OnEachOther()
        {
            foreach (ShantyPlot p in Plan())
            {
                Assert.GreaterOrEqual(p.Storeys.Count, 1);
                float expectedBottom = 0f;
                foreach (ShantyStorey s in p.Storeys)
                {
                    Assert.AreEqual(expectedBottom, s.Bottom, 1e-4f, "a floor is floating or buried");
                    Assert.Greater(s.Width, 2f);
                    Assert.Greater(s.Depth, 2f);
                    expectedBottom += s.Height;
                }
            }
        }

        [Test]
        public void ThePlanStaysInsideItsBudget()
        {
            List<ShantyPlot> plots = Plan();
            int storeys = 0;
            foreach (ShantyPlot p in plots) storeys += p.Storeys.Count;
            Assert.LessOrEqual(plots.Count, ShantyWedgeSettings.Default.MaxPlots);
            Assert.Less(storeys, 1500, "every storey is a box collider and 24 vertices");

            var tight = ShantyWedgeSettings.Default;
            tight.MaxPlots = 10;
            Assert.AreEqual(10, ShantyWedgePlanner.Plan(Inner, Outer, Wedges, Canals, CanalWidth, CanalPhase,
                Seed, tight).Count, "the guard stops planning at the budget");
        }

        [Test]
        public void ARotatedRing_LeavesTheHarbourSpineOpen()
        {
            // ToxicCity's 2026-12-11 re-lay: the harbour faces south (270°) and the wedges are rotated
            // 18° so a gap between two wedges lines up with the harbour mouth and the causeway. The
            // berth -> Shipyard -> Dispatch street (8 m wide) runs down that gap; no shack may stand in it.
            const float harbour = 270f * Mathf.Deg2Rad;
            List<ShantyPlot> plots = ShantyWedgePlanner.Plan(Inner, Outer, Wedges, 18f * Mathf.Deg2Rad,
                Canals, CanalWidth, CanalPhase, Seed, ShantyWedgeSettings.Default);
            Assert.IsNotEmpty(plots);
            foreach (ShantyPlot p in plots)
            {
                float clearance = Mathf.Abs(ShantyWedgePlanner.AngleDelta(harbour, p.Angle)) * p.Radius
                    - p.Width * 0.5f;
                Assert.GreaterOrEqual(clearance, 4f, "a shack stands in the harbour spine at angle " + p.Angle);
            }
        }

        [Test]
        public void ADegenerateBand_PlansNothing()
        {
            Assert.IsEmpty(ShantyWedgePlanner.Plan(100f, 90f, Wedges, Canals, CanalWidth, CanalPhase, Seed,
                ShantyWedgeSettings.Default));
            Assert.IsEmpty(ShantyWedgePlanner.Plan(Inner, Outer, 0, Canals, CanalWidth, CanalPhase, Seed,
                ShantyWedgeSettings.Default));
        }

        private static float Average(List<ShantyPlot> plots)
        {
            float sum = 0f;
            foreach (ShantyPlot p in plots) sum += p.TopHeight;
            return plots.Count == 0 ? 0f : sum / plots.Count;
        }

        private static Dictionary<string, List<ShantyPlot>> Rows(List<ShantyPlot> plots)
        {
            var rows = new Dictionary<string, List<ShantyPlot>>();
            foreach (ShantyPlot p in plots)
            {
                string key = p.Wedge + "/" + p.Row;
                if (!rows.TryGetValue(key, out var list)) rows[key] = list = new List<ShantyPlot>();
                list.Add(p);
            }
            return rows;
        }
    }
}
