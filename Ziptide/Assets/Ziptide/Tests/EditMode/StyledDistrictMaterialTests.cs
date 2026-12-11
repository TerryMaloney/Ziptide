using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;
using Ziptide.Content;
using Ziptide.Editor.Art;
using Ziptide.Editor.Patching;

namespace Ziptide.Tests.EditMode
{
    /// <summary>
    /// A styled district shares a handful of materials: one per colour, one interior-mapped pane per
    /// tint. The kit used to create a fresh material for every wall piece and every window (hundreds
    /// per district, against the Quest cap of 60 for a whole scene). The cache is per scene: after
    /// <see cref="PatchMaterials.Reset"/> nothing from the previous bake may be reused.
    /// </summary>
    public class StyledDistrictMaterialTests
    {
        private GameObject _city;

        [SetUp]
        public void SetUp()
        {
            BuildingKitLibrary.EnsureRegistered();
            PatchMaterials.Reset();
            _city = new GameObject("__TEST_CITY");
        }

        [TearDown]
        public void TearDown()
        {
            if (_city != null) Object.DestroyImmediate(_city);
            PatchMaterials.Reset();
        }

        private HashSet<Material> BuildDistrictMaterials(string styleId, out int renderers)
        {
            var district = new DistrictDef
            {
                id = "MatTest_" + styleId, anchor = Vector3.zero, bounds = new Vector2(24f, 22f),
                buildingStyleId = styleId,
            };
            BuildingBuilder.Build(_city.transform, district, 0f, 4242);
            Transform root = _city.transform.Find("__BUILDINGS_" + district.id);
            Assert.IsNotNull(root, "the styled district built nothing");

            var materials = new HashSet<Material>();
            renderers = 0;
            foreach (var r in root.GetComponentsInChildren<Renderer>(true))
            {
                renderers++;
                foreach (var m in r.sharedMaterials) if (m != null) materials.Add(m);
            }
            return materials;
        }

        [TestCase("toxic_tenement")]
        [TestCase("salvage_row")]
        public void ADistrict_SharesAHandfulOfMaterials(string styleId)
        {
            var materials = BuildDistrictMaterials(styleId, out int renderers);
            Assert.Greater(renderers, 50, "sanity: the district has real kit-walled buildings");
            Assert.LessOrEqual(materials.Count, 14,
                styleId + ": " + materials.Count + " materials for " + renderers + " renderers; one per colour, not one per piece");
        }

        [Test]
        public void Reset_StartsAFreshSetForTheNextScene()
        {
            var first = BuildDistrictMaterials("toxic_tenement", out _);
            Object.DestroyImmediate(_city);
            PatchMaterials.Reset();
            _city = new GameObject("__TEST_CITY_2");
            var second = BuildDistrictMaterials("toxic_tenement", out _);
            first.IntersectWith(second);
            Assert.IsEmpty(first, "scene-embedded materials must never be carried into the next scene's bake");
        }
    }
}
