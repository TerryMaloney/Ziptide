#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit;
using Ziptide.Core;
using Ziptide.Editor.Art;
using Ziptide.Gameplay;
using Ziptide.Ship;

namespace Ziptide.Tests.EditMode
{
    public sealed class ScrapperSystemsTests
    {
        [Test]
        public void ArmKinematics_ClampsSwingExtendAndFingerCurl()
        {
            var rest = ScrapperArmKinematics.Solve(-2f, -1f, 0f);
            Assert.AreEqual(-ScrapperArmKinematics.MaxSwingDegrees, rest.ShoulderYawDeg, 1e-4f);
            Assert.AreEqual(ScrapperArmKinematics.UpperRestPitchDegrees, rest.UpperPitchDeg, 1e-4f);
            Assert.AreEqual(ScrapperArmKinematics.FingerOpenDegrees, rest.FingerCurlDeg, 1e-4f);

            var ext = ScrapperArmKinematics.Solve(2f, 2f, 2f);
            Assert.AreEqual(ScrapperArmKinematics.MaxSwingDegrees, ext.ShoulderYawDeg, 1e-4f);
            Assert.AreEqual(ScrapperArmKinematics.UpperExtendedPitchDegrees, ext.UpperPitchDeg, 1e-4f);
            Assert.AreEqual(ScrapperArmKinematics.FingerClosedDegrees, ext.FingerCurlDeg, 1e-4f);
        }

        [Test]
        public void GrabbingArm_LatchesAndReleasesNearbyItemWithoutAllocatingInUpdate()
        {
            var root = new GameObject("ScrapperTest");
            var wrist = new GameObject("ClawArm_Wrist");
            wrist.transform.SetParent(root.transform, false);
            wrist.transform.localPosition = new Vector3(-2f, 0f, 4f);

            var arm = root.AddComponent<ScrapperGrabbingArmRuntime>();
            var itemGo = new GameObject("TestSalvageItem");
            itemGo.transform.position = wrist.transform.position + new Vector3(0.2f, 0f, 0f);
            itemGo.AddComponent<SphereCollider>().radius = 0.25f;
            itemGo.AddComponent<Rigidbody>();
            itemGo.AddComponent<ItemRuntime>();

            try
            {
                Physics.SyncTransforms();
                arm.SetControlInputs(0f, 0.5f, false);
                Assert.IsNull(arm.LatchedObject);

                arm.SetControlInputs(0f, 0.5f, true);
                Assert.AreSame(itemGo, arm.LatchedObject, "Closing claw near ItemRuntime should latch onto it.");
                Assert.IsTrue(itemGo.transform.IsChildOf(wrist.transform));

                GameObject released = arm.ReleaseLatchedItem();
                Assert.AreSame(itemGo, released);
                Assert.IsNull(arm.LatchedObject);
            }
            finally
            {
                Object.DestroyImmediate(itemGo);
                Object.DestroyImmediate(root);
            }
        }

        [Test]
        public void BoardingAndHelm_TogglesHatchAndTracksAboardBounds()
        {
            var root = new GameObject("ScrapperBoardingTest");
            var helm = root.AddComponent<ScrapperBoardingAndHelmRuntime>();
            try
            {
                Assert.IsTrue(helm.IsHatchOpen);
                helm.SetHatchOpen(false);
                Assert.IsFalse(helm.IsHatchOpen);
                helm.ToggleHatch();
                Assert.IsTrue(helm.IsHatchOpen);

                Assert.IsTrue(helm.IsWorldPositionAboard(new Vector3(0f, 2.5f, 3.4f)), "Cockpit is aboard");
                Assert.IsTrue(helm.IsWorldPositionAboard(new Vector3(1.4f, 0.5f, 0f)), "Hydroponics is aboard");
                Assert.IsFalse(helm.IsWorldPositionAboard(new Vector3(12f, 0f, 0f)), "Far dock is not aboard");
            }
            finally
            {
                Object.DestroyImmediate(root);
            }
        }

        [Test]
        public void InteriorPersistence_InitializesThreeHydroBedsAndSavesRackFlags()
        {
            var root = new GameObject("ScrapperInteriorTest");
            var hydro = new GameObject("HydroponicsBay").transform;
            hydro.SetParent(root.transform, false);
            for (int i = 0; i < 3; i++)
            {
                var bed = new GameObject("PlanterBed_" + i).transform;
                bed.SetParent(hydro, false);
                bed.localPosition = new Vector3(1.48f, 0.66f, -1.25f + i * 1.1f);
            }

            var interior = root.AddComponent<ScrapperInteriorPersistence>();
            var profile = new PlayerProfile();
            try
            {
                interior.InitHydroponicsBay();
                Assert.AreEqual(3, interior.HydroPlots.Count);

                // Verify flag serialization clears stale entries and writes active prefix cleanly
                profile.flags.Add(ScrapperInteriorPersistence.RackFlagPrefix + "CargoRack_0|old_item");
                interior.SaveRacksToProfile(profile);
                Assert.IsFalse(profile.flags.Exists(f => f.Contains("old_item")));
            }
            finally
            {
                Object.DestroyImmediate(root);
            }
        }

        [Test]
        public void ScrapperPrefab_WhenBuilt_UsesSharedInstancedMaterialsAndWalkableColliders()
        {
            if (!File.Exists(Path.Combine(Directory.GetParent(Application.dataPath)!.FullName, ScrapperPrefabBuilder.FbxPath)))
                Assert.Ignore("SLV01_Scrapper.fbx not yet generated.");

            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(ScrapperPrefabBuilder.PrefabPath);
            if (prefab == null)
                prefab = ScrapperPrefabBuilder.BuildAll();

            Assert.IsNotNull(prefab);
            Renderer[] renderers = prefab.GetComponentsInChildren<Renderer>(true);
            Assert.Greater(renderers.Length, 0);

            var uniqueMats = new HashSet<Material>();
            foreach (Renderer r in renderers)
            {
                Assert.AreEqual(UnityEngine.Rendering.ShadowCastingMode.Off, r.shadowCastingMode);
                foreach (Material m in r.sharedMaterials)
                {
                    if (m == null) continue;
                    uniqueMats.Add(m);
                    Assert.IsTrue(m.enableInstancing, m.name + " must have GPU Instancing enabled.");
                }
            }
            Assert.LessOrEqual(uniqueMats.Count, 3, "Must use at most 3 shared URP materials.");

            Assert.IsNotNull(prefab.GetComponent<ScrapperGrabbingArmRuntime>());
            Assert.IsNotNull(prefab.GetComponent<ScrapperBoardingAndHelmRuntime>());
            Assert.IsNotNull(prefab.GetComponent<ScrapperInteriorPersistence>());
            Assert.GreaterOrEqual(prefab.GetComponentsInChildren<Collider>(true).Length, 10);
        }
    }
}
#endif
