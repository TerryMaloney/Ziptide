using System.Collections.Generic;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using Ziptide.Content;
using Ziptide.Core;

namespace Ziptide.Tests.EditMode
{
    /// <summary>
    /// The inner-ring infill fills the band between the tower island and the canal ring and leaves
    /// open every patch of ground the level needs: districts, streets, the spawn plaza's sightlines,
    /// creature cores, drones, hazards, POIs and causeways.
    /// </summary>
    public class CityInfillPlannerTests
    {
        [Test]
        public void KeepClearShapes_MeasureDistanceOutsideThemselves()
        {
            var rect = CityKeepClear.Rect(Vector2.zero, new Vector2(10f, 4f), 1f, "r");
            Assert.AreEqual(0f, rect.Distance(new Vector2(5.5f, 0f)), 1e-4f, "inside the grown rect");
            Assert.AreEqual(2f, rect.Distance(new Vector2(8f, 0f)), 1e-4f);
            var circle = CityKeepClear.Circle(new Vector2(3f, 0f), 2f, "c");
            Assert.AreEqual(1f, circle.Distance(new Vector2(6f, 0f)), 1e-4f);
            var strip = CityKeepClear.Corridor(Vector2.zero, new Vector2(10f, 0f), 1f, "s");
            Assert.AreEqual(0f, strip.Distance(new Vector2(5f, 0.5f)), 1e-4f);
            Assert.AreEqual(2f, strip.Distance(new Vector2(5f, 3f)), 1e-4f);
            Assert.AreEqual(1f, strip.Distance(new Vector2(12f, 0f)), 1e-4f, "past the end it is a capsule");
        }

        [Test]
        public void Filter_DropsPlotsOnProtectedGround_AndKeepsOrder()
        {
            var plots = ShantyWedgePlanner.Plan(32f, 68f, 6, 0f, 0, 0f, 0f, 77, CityInfillPlanner.InnerRingSettings);
            var zones = new List<CityKeepClear> { CityKeepClear.Rect(new Vector2(0f, -50f), new Vector2(30f, 30f), 5f, "district") };
            var kept = CityInfillPlanner.Filter(plots, zones, out int dropped);
            Assert.Greater(dropped, 0);
            Assert.AreEqual(plots.Count, kept.Count + dropped);
            foreach (var p in kept)
                Assert.IsFalse(CityInfillPlanner.Blocked(p, zones, out _));
            int last = -1;
            foreach (var p in kept)
            {
                int index = plots.IndexOf(p);
                Assert.Greater(index, last, "kept plots stay in plan order");
                last = index;
            }
        }

        [Test]
        public void ToxicCity_InnerRing_IsFilled_WithoutTouchingTheLevel()
        {
            var kit = AssetDatabase.LoadAssetAtPath<CityLayoutDefinition>(ZiptideConstants.PathToxicCityLayout);
            Assert.IsNotNull(kit);
            Assert.IsTrue(kit.rings.enabled && kit.rings.buildInnerInfill, "ToxicCity opts into the inner-ring infill");
            var r = kit.rings;
            var plots = ShantyWedgePlanner.Plan(r.islandRadius + 6f, r.canalRingRadius - r.canalWidth * 0.7f, 6, 0f, 0, 0f, 0f,
                kit.seed ^ 0x1AF111, CityInfillPlanner.InnerRingSettings);
            var zones = CityInfillPlanner.KeepClearFor(kit);
            var kept = CityInfillPlanner.Filter(plots, zones, out _);
            Assert.GreaterOrEqual(kept.Count, 60, "the inner ring reads as a dense core, not a scatter");

            foreach (var p in kept)
            {
                Vector2 c = CityInfillPlanner.Centre(p);
                float reach = CityInfillPlanner.Reach(p);
                foreach (var d in kit.districts)
                {
                    var a = new Vector2(d.anchor.x, d.anchor.z);
                    bool inside = Mathf.Abs(c.x - a.x) < d.bounds.x * 0.5f + reach && Mathf.Abs(c.y - a.y) < d.bounds.y * 0.5f + reach;
                    Assert.IsFalse(inside, "an infill stack lands in district " + d.id);
                }
                Assert.Less(c.magnitude - reach, r.canalRingRadius, "inside the canal ring");
                Assert.Greater(c.magnitude - reach, r.islandRadius, "outside the tower island");
            }
        }
    }
}
