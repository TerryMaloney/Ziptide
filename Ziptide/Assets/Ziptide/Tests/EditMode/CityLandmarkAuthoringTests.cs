using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text.RegularExpressions;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using Ziptide.Content;
using Ziptide.Core;

namespace Ziptide.Tests.EditMode
{
    /// <summary>
    /// The core test next door proves the RULE. This one proves the SHIPPED DATA obeys it â€” which is
    /// the half that was actually broken: `LandmarkScaleCore.ReadsAsStick` would have flagged the
    /// hangar's crane at 16 m x 2 m from the day it was authored, and nothing was asking.
    ///
    /// It checks BOTH levels on purpose. `docs/worldspecs/ToxicCity.spec.json` is upstream of the
    /// layout asset â€” `WorldSpecCompiler` finds the asset by scene name and overwrites its districts
    /// wholesale â€” so fixing only the asset would have shipped a fix that silently reverts the next
    /// time anyone runs "Compile World Specs". That is the exact shape of MISS_LEDGER #24 and #25.
    ///
    /// Scope is deliberately narrow. Plenty of authored landmarks across the twelve worlds are thin on
    /// purpose (W002's LightShaft is a shaft of light; W003's prisms are prisms). A landmark that
    /// declares itself a CRANE is claiming to be a working machine with a person's ladder on it, and
    /// that claim is checkable.
    /// </summary>
    public class CityLandmarkAuthoringTests
    {
        [Test]
        public void Cinder_ReturnDoorTargetsEnabledHomeNotFirstLab()
        {
            var exit=AssetDatabase.LoadAssetAtPath<WorldPackDefinition>(
                "Assets/Ziptide/Content/Worlds/Packs/W002_DryCisternExit_WorldPack.asset");
            Assert.IsNotNull(exit);
            Assert.AreEqual(ZiptideConstants.SceneW000,exit.sceneName);
            Assert.IsTrue(System.Array.Exists(EditorBuildSettings.scenes,
                scene=>scene.enabled && Path.GetFileNameWithoutExtension(scene.path)==exit.sceneName));
        }

        [Test]
        public void Cinder_RouteHasReachablePartsAndEnoughSamples()
        {
            var pack=AssetDatabase.LoadAssetAtPath<WorldPackDefinition>(
                "Assets/Ziptide/Content/Worlds/Packs/W002_DryCistern_WorldPack.asset");
            var city=AssetDatabase.LoadAssetAtPath<JobDefinition>(
                "Assets/Ziptide/Content/Jobs/ToxicCity_Contract.asset");
            Assert.IsNotNull(pack);
            Assert.IsNotNull(city);
            CollectionAssert.Contains(pack.flagsRequired,city.completionFlag);
            var contract=pack.jobs.Find(job=>job && job.jobId=="w002_pumps");
            Assert.IsNotNull(contract);
            Assert.AreEqual(ZiptideFlags.W002_COMPLETE,contract.completionFlag);
            var repair=contract.steps.Find(x=>x is RepairMachineCountStepDefinition) as RepairMachineCountStepDefinition;
            var collect=contract.steps.Find(x=>x is CollectItemIdCountStepDefinition) as CollectItemIdCountStepDefinition;
            Assert.IsNotNull(repair);
            Assert.IsNotNull(collect);
            Assert.GreaterOrEqual(pack.collectibles.FindAll(x=>x.itemId==collect.itemId).Count,collect.count);
            var pump=pack.machines.Find(m=>m.machineId==repair.machineId);
            Assert.IsNotNull(pump);
            Assert.AreEqual("pump_valve",pump.partItemId);
            Assert.That(Vector3.Distance(pump.localPosition,pump.partLocalPosition),Is.InRange(.65f,1.35f));
            foreach (var step in contract.steps)
                if (step is GoToMarkerStepDefinition go)
                    Assert.IsTrue(pack.spawnMarkers.Exists(m=>m.markerId==go.markerId),go.markerId);
            Assert.IsTrue(pack.sockets.Exists(x=>x.id=="socket_works" && x.buildCost==40));
            Assert.IsTrue(pack.gardens.Exists(x=>x.id=="garden_grove_0"));
        }

        [Test]
        public void BridgeApproaches_KeepFootpathClearAndEdgesProtected()
        {
            var kit=ScriptableObject.CreateInstance<CityLayoutDefinition>();
            try
            {
                var a=new DistrictDef{id="a",anchor=Vector3.zero};
                kit.districts.Add(a);
                kit.districts.Add(new DistrictDef{id="b",anchor=new Vector3(-42,0,28)});
                kit.connections.Add(new ConnectionDef{fromDistrictId="a",toDistrictId="b",width=5});
                Assert.IsTrue(Ziptide.Editor.Patching.CityBuilder.CoversRoute(kit,a,new Vector3(-8,3,5),Vector3.one*3));
                Assert.IsFalse(Ziptide.Editor.Patching.CityBuilder.CoversRoute(kit,a,new Vector3(8,3,5),Vector3.one*3));
                foreach(int degrees in new[]{0,30,45,90,167,275}){
                    Vector3 dir=Quaternion.Euler(0,degrees,0)*Vector3.forward;
                    float inset=Ziptide.Editor.Patching.CityBuilder.RailInset(new Vector2(20,18),dir,5);
                    Assert.Greater(inset,4);
                    foreach(int side in new[]{-1,1}){
                        Vector3 end=dir*inset+Vector3.Cross(Vector3.up,dir)*2.5f*side;
                        Assert.Less(Mathf.Abs(end.x),10);
                        Assert.Less(Mathf.Abs(end.z),9);
                    }
                }
            }
            finally { Object.DestroyImmediate(kit); }
        }

        [Test]
        public void EveryCraneInTheLayoutAsset_HasEnoughSurfaceToCarryItsScaleCues()
        {
            var kit = AssetDatabase.LoadAssetAtPath<CityLayoutDefinition>(ZiptideConstants.PathToxicCityLayout);
            if (kit == null)
                Assert.Ignore("No ToxicCity layout on disk; the patcher's code default applies instead.");

            int cranes = 0;
            foreach (var d in kit.districts)
            {
                if (d == null || d.landmarks == null) continue;
                foreach (var lm in d.landmarks)
                {
                    if (lm == null || lm.kind != LandmarkKind.Crane) continue;
                    cranes++;
                    AssertNotAStick(d.id + "/" + lm.name, lm.height, lm.width);
                }
            }

            Assert.GreaterOrEqual(cranes, 1,
                "The shipyard's crane is the yard's only human-scale cue â€” if it stops being a Crane, "
                + "the district goes back to being boxes of unknowable size.");
        }

        [Test]
        public void EveryCraneInTheWorldSpec_HasEnoughSurfaceToCarryItsScaleCues()
        {
            int cranes = 0;
            foreach (var lm in SpecLandmarks())
            {
                if (lm.Kind != 1) continue;
                cranes++;
                AssertNotAStick("spec/" + lm.Name, lm.Height, lm.Width);
            }

            Assert.GreaterOrEqual(cranes, 1,
                "the spec is what the compiler writes into the layout asset â€” a spec with no crane in "
                + "it un-fixes the yard the next time anyone compiles");
        }

        private static void AssertNotAStick(string what, float height, float width)
        {
            Assert.IsFalse(LandmarkScaleCore.ReadsAsStick(height, width),
                what + " is " + height + " m tall and " + width + " m wide â€” too slender to hold a "
                + "ladder, a walkway or a cab, so it will read as a stick no matter how tall it is. "
                + "Minimum readable width at that height: "
                + LandmarkScaleCore.MinimumReadableWidth(height).ToString("F1") + " m.");
        }

        private readonly struct SpecLandmark
        {
            public readonly string Name;
            public readonly float Height, Width;
            public readonly int Kind;

            public SpecLandmark(string name, float height, float width, int kind)
            {
                Name = name; Height = height; Width = width; Kind = kind;
            }
        }

        /// <summary>Landmarks straight out of the spec file, read the same way CityWayfindingTests
        /// reads it â€” by regex, so the test does not need the editor's JSON plumbing.</summary>
        private static List<SpecLandmark> SpecLandmarks()
        {
            string path = Path.Combine(
                Path.GetFullPath(Path.Combine(Application.dataPath, "../..")),
                "docs", "worldspecs", "ToxicCity.spec.json");
            Assert.That(File.Exists(path), Is.True, "missing world spec: " + path);

            var list = new List<SpecLandmark>();
            foreach (Match m in Regex.Matches(File.ReadAllText(path),
                         "\"name\"\\s*:\\s*\"([A-Za-z0-9_]+)\".*?" +
                         "\"height\"\\s*:\\s*(-?[0-9.]+)\\s*,\\s*\"width\"\\s*:\\s*(-?[0-9.]+)" +
                         "\\s*,\\s*\"kind\"\\s*:\\s*([0-9]+)",
                         RegexOptions.Singleline))
            {
                var c = CultureInfo.InvariantCulture;
                list.Add(new SpecLandmark(m.Groups[1].Value,
                    float.Parse(m.Groups[2].Value, c), float.Parse(m.Groups[3].Value, c),
                    int.Parse(m.Groups[4].Value, c)));
            }

            Assert.Greater(list.Count, 0,
                "no landmark in the spec carries a 'kind' â€” the field the compiler needs to know a "
                + "crane from a tower has gone missing");
            return list;
        }
    }
}
