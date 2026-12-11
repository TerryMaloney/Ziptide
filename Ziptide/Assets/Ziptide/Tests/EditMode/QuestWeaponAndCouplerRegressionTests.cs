using System;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using Ziptide.Content;
using Ziptide.Gameplay;
using Ziptide.Visuals;

namespace Ziptide.Tests.EditMode
{
    /// <summary>
    /// Regression coverage for Terry's 2026-07-19 Quest checkpoint findings and retry:
    /// forged weapons must stay human-sized, dropped visuals must be fully supported by their colliders,
    /// ranged items keep the controller-forward grip, the device-proven Breaker Blade uses its reversed
    /// melee grip, melee tips never create gun lasers, and repair pieces cannot inherit XR throw drift.
    /// </summary>
    public sealed class QuestWeaponAndCouplerRegressionTests
    {
        [TestCase("pistol", 0.15f, 0.45f)]
        [TestCase("taser_dart_gun", 0.15f, 0.45f)]
        [TestCase("gravity_gun", 0.30f, 0.50f)]
        [TestCase("static_net", 0.15f, 0.70f)]
        [TestCase("sonic_thumper", 0.20f, 0.90f)]
        [TestCase("prism_beam", 0.20f, 0.90f)]
        [TestCase("breaker_blade", 0.75f, 1.00f)]
        [TestCase("tide_pike", 1.35f, 1.65f)]
        public void EveryWeaponFamily_HasHumanScaleDevicePoseAndSupportedVisibleBounds(
            string itemId,
            float minimumLargestDimension,
            float maximumLargestDimension)
        {
            GameObject item = null;
            try
            {
                item = ItemFactory.Create(itemId, Vector3.zero);
                Assert.That(item, Is.Not.Null, "ItemFactory must resolve " + itemId + ".");

                Transform grip = item.transform.Find("Grip");
                Assert.That(grip, Is.Not.Null, itemId + " must expose the canonical Grip attach.");

                bool reversedBlade = itemId == "breaker_blade";
                Quaternion expectedGrip = reversedBlade
                    ? Quaternion.Euler(0f, 180f, 0f)
                    : Quaternion.identity;
                Assert.That(Quaternion.Angle(grip.localRotation, expectedGrip), Is.LessThan(0.5f),
                    itemId + " must retain the device-proven held orientation.");
                float expectedForwardDot = reversedBlade ? -1f : 1f;
                Assert.That(Vector3.Dot(grip.forward.normalized, item.transform.forward.normalized),
                    Is.EqualTo(expectedForwardDot).Within(0.001f),
                    itemId + " grip forward relation regressed.");

                Bounds visibleBounds = ActiveRendererBounds(item);
                float largest = Mathf.Max(visibleBounds.size.x, visibleBounds.size.y, visibleBounds.size.z);
                Assert.That(largest, Is.GreaterThanOrEqualTo(minimumLargestDimension),
                    itemId + " is still too small for a VR hand: bounds=" + visibleBounds.size.ToString("F3"));
                Assert.That(largest, Is.LessThanOrEqualTo(maximumLargestDimension),
                    itemId + " exceeded its bounded handheld size: bounds=" + visibleBounds.size.ToString("F3"));

                Assert.That(item.GetComponent<ItemPhysicalStability>(), Is.Not.Null,
                    itemId + " must schedule final visible-collider fitting.");
                Assert.That(ItemPhysicalStability.FitNow(item), Is.True,
                    itemId + " must have a root BoxCollider and visible MeshRenderer hierarchy.");
                var box = item.GetComponent<BoxCollider>();
                Assert.That(box, Is.Not.Null);
                visibleBounds = ActiveRendererBounds(item);
                Assert.That(box.bounds.min.x, Is.LessThan(visibleBounds.min.x));
                Assert.That(box.bounds.min.y, Is.LessThan(visibleBounds.min.y),
                    itemId + " visible mesh may not extend beneath its floor-support collider.");
                Assert.That(box.bounds.min.z, Is.LessThan(visibleBounds.min.z));
                Assert.That(box.bounds.max.x, Is.GreaterThan(visibleBounds.max.x));
                Assert.That(box.bounds.max.y, Is.GreaterThan(visibleBounds.max.y));
                Assert.That(box.bounds.max.z, Is.GreaterThan(visibleBounds.max.z));

                if (itemId == "breaker_blade" || itemId == "tide_pike")
                {
                    var sight = item.GetComponent<GunLaserSight>();
                    Assert.That(sight == null || !sight.enabled, Is.True,
                        itemId + " uses Muzzle as a melee tip and must never display a gun laser.");
                }
            }
            finally
            {
                if (item != null) UnityEngine.Object.DestroyImmediate(item);
            }
        }

        /// <summary>
        /// Every build re-forges the melee pair (ForgeAuthor), and the forged look used to replace the
        /// device-tuned body (#66/#69) with the recipe's: a 0.95 m pike and an un-reversed blade grip.
        /// The committed definitions now carry their recipes, so the family test above exercises the
        /// forged path in CI; this one pins that the fit survives ItemRuntime.Awake's reapplication.
        /// </summary>
        [TestCase("breaker_blade")]
        [TestCase("tide_pike")]
        public void ForgedMelee_KeepsItsDeviceTunedBody_AndReapplyIsIdempotent(string itemId)
        {
            GameObject item = null;
            try
            {
                item = ItemFactory.Create(itemId, Vector3.zero);
                Assert.That(item, Is.Not.Null);
                ItemDefinition def = item.GetComponent<ItemRuntime>().Definition;
                Assert.That(def, Is.Not.Null);
                Assert.That(def.forgeRecipeId, Is.Not.Empty, itemId + " should ship forged, as every build makes it.");
                Assert.That(item.transform.Find(ForgeVisualApplier.VisualChildName), Is.Not.Null,
                    itemId + " did not receive its Forge look.");

                Transform grip = item.transform.Find("Grip");
                Vector3 gripPos = grip.localPosition;
                Quaternion gripRot = grip.localRotation;
                Bounds first = ActiveRendererBounds(item);
                Assert.That(first.size.z, Is.EqualTo(def.visualScale.z).Within(0.01f),
                    itemId + " forged length must match its device-tuned body.");

                Assert.That(ForgeVisualApplier.TryApply(item, def.forgeRecipeId, def.visualScale), Is.True);
                Bounds second = ActiveRendererBounds(item);
                AssertVector(second.size, first.size, 0.0001f, itemId + " grew or shrank on reapplication.");
                AssertVector(grip.localPosition, gripPos, 0.0001f, itemId + " grip moved on reapplication.");
                Assert.That(Quaternion.Angle(grip.localRotation, gripRot), Is.LessThan(0.01f),
                    itemId + " grip rotated on reapplication.");
            }
            finally
            {
                if (item != null) UnityEngine.Object.DestroyImmediate(item);
            }
        }

        [Test]
        public void ForgedPistol_UsesMetreAuthoredMeshWithoutDoubleScaling_AndIsIdempotent()
        {
            GameObject item = null;
            try
            {
                item = ItemFactory.Create("pistol", Vector3.zero);
                Assert.That(item, Is.Not.Null);
                AssertVector(item.transform.localScale, Vector3.one, 0.0001f,
                    "Forge item root must be unit scale after primitive-size transfer.");

                var box = item.GetComponent<BoxCollider>();
                Assert.That(box, Is.Not.Null);
                AssertVector(box.size, new Vector3(0.08f, 0.04f, 0.20f), 0.0001f,
                    "The old primitive dimensions must survive as the pre-Start physical shell.");

                Assert.That(ForgeVisualApplier.TryApply(item, "pistol_scrap_mk1"), Is.True);
                AssertVector(item.transform.localScale, Vector3.one, 0.0001f,
                    "Reapplying a Forge look must not re-scale the item.");
                AssertVector(box.size, new Vector3(0.08f, 0.04f, 0.20f), 0.0001f,
                    "Forge reapplication must not mutate physics before final stability fitting.");
            }
            finally
            {
                if (item != null) UnityEngine.Object.DestroyImmediate(item);
            }
        }

        [Test]
        public void Coupler_FinalControl_IsDistinctChildReachableForgivingAndReleaseStable()
        {
            GameObject machineRoot = null;
            GameObject loosePart = null;
            try
            {
                machineRoot = new GameObject("QuestCouplerRegression");
                var machine = machineRoot.AddComponent<RepairableMachine>();
                machine.Init(new MachineSpawnDefinition(), null);

                Transform indicator = machineRoot.transform.Find("StatusIndicator");
                Assert.That(indicator, Is.Not.Null, "Broken/running state must read as an indicator, not a button.");
                Assert.That(indicator.GetComponent<Collider>(), Is.Null,
                    "The status indicator must have no physical selection surface.");
                Assert.That(indicator.GetComponents<MonoBehaviour>().Any(c =>
                        c != null && c.GetType().Name.Contains("Interactable")), Is.False,
                    "The status indicator must never masquerade as an interactable target.");
                Assert.That(machineRoot.transform.Find("StatusLamp"), Is.Null,
                    "The old round button-looking status lamp must not return.");

                Transform power = machineRoot.transform.Find("PowerSwitch_PRESS");
                Assert.That(power, Is.Not.Null);
                Assert.That(power.gameObject.activeSelf, Is.False,
                    "The final control must appear only after the replacement part seats.");
                Assert.That(power.localPosition.y, Is.LessThanOrEqualTo(0.80f),
                    "The switch centre must be reachable by a young child.");
                Assert.That(power.localPosition.x, Is.EqualTo(0f).Within(0.001f),
                    "The switch must be centred on the usable front face, not hidden off to one side.");

                var powerCollider = power.GetComponent<BoxCollider>();
                Assert.That(powerCollider, Is.Not.Null);
                float switchTop = power.localPosition.y
                    + power.localScale.y * powerCollider.size.y * 0.5f;
                Assert.That(switchTop, Is.LessThanOrEqualTo(0.95f),
                    "The complete power target must remain within the child-reach envelope.");
                Assert.That(power.localScale.x * powerCollider.size.x, Is.GreaterThanOrEqualTo(0.40f),
                    "The selectable target must be deliberately forgiving in width.");
                Assert.That(power.GetComponents<MonoBehaviour>().Any(c =>
                        c != null && c.GetType().Name == "XRSimpleInteractable"), Is.True,
                    "The visibly labelled power target must be the actual selectable control.");

                Transform panel = machineRoot.transform.Find("Panel");
                Assert.That(panel, Is.Not.Null);
                var panelBody = panel.GetComponent<Rigidbody>();
                var panelGrab = FindBehaviour(panel.gameObject, "XRGrabInteractable");
                Assert.That(panelBody, Is.Not.Null);
                Assert.That(panelGrab, Is.Not.Null);
                Assert.That(panelBody.isKinematic, Is.False,
                    "The access panel must not enter XRI as a kinematic throw body.");
                Assert.That(panelBody.constraints, Is.EqualTo(RigidbodyConstraints.FreezeAll),
                    "The dynamic panel stays physically bolted until selected.");
                Assert.That(ReadBoolProperty(panelGrab, "throwOnDetach"), Is.False,
                    "The released panel must drop rather than inherit hand throw velocity.");

                loosePart = FindLoosePart();
                Assert.That(loosePart, Is.Not.Null);
                var partBody = loosePart.GetComponent<Rigidbody>();
                var partGrab = FindBehaviour(loosePart, "XRGrabInteractable");
                Assert.That(partBody, Is.Not.Null);
                Assert.That(partGrab, Is.Not.Null);
                Assert.That(partBody.isKinematic, Is.False,
                    "The replacement part must not enter XRI as a kinematic throw body.");
                Assert.That(partBody.constraints, Is.EqualTo(RigidbodyConstraints.FreezeAll),
                    "The replacement part remains parked until selected.");
                Assert.That(ReadBoolProperty(partGrab, "throwOnDetach"), Is.False,
                    "The released replacement part must drop locally rather than float away.");
            }
            finally
            {
                if (machineRoot != null) UnityEngine.Object.DestroyImmediate(machineRoot);
                if (loosePart != null) UnityEngine.Object.DestroyImmediate(loosePart);
            }
        }

        private static MonoBehaviour FindBehaviour(GameObject host, string typeName)
        {
            return host.GetComponents<MonoBehaviour>()
                .FirstOrDefault(component => component != null && component.GetType().Name == typeName);
        }

        private static bool ReadBoolProperty(object target, string propertyName)
        {
            Assert.That(target, Is.Not.Null);
            var property = target.GetType().GetProperty(
                propertyName,
                System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Public);
            Assert.That(property, Is.Not.Null,
                target.GetType().Name + " must expose public property " + propertyName + ".");
            Assert.That(property.PropertyType, Is.EqualTo(typeof(bool)));
            return (bool)property.GetValue(target);
        }

        private static GameObject FindLoosePart()
        {
            return Resources.FindObjectsOfTypeAll<Rigidbody>()
                .Where(rb => rb != null && rb.gameObject.scene.IsValid())
                .Select(rb => rb.gameObject)
                .FirstOrDefault(go => go.name.StartsWith("Part_", StringComparison.Ordinal));
        }

        private static Bounds ActiveRendererBounds(GameObject root)
        {
            var renderers = root.GetComponentsInChildren<MeshRenderer>(true)
                .Where(r => r != null && r.enabled && r.gameObject.activeInHierarchy)
                .ToArray();
            Assert.That(renderers.Length, Is.GreaterThan(0), root.name + " has no active visible renderer.");

            Bounds bounds = renderers[0].bounds;
            for (int i = 1; i < renderers.Length; i++) bounds.Encapsulate(renderers[i].bounds);
            return bounds;
        }

        private static void AssertVector(Vector3 actual, Vector3 expected, float tolerance, string message)
        {
            Assert.That(actual.x, Is.EqualTo(expected.x).Within(tolerance), message + " (x)");
            Assert.That(actual.y, Is.EqualTo(expected.y).Within(tolerance), message + " (y)");
            Assert.That(actual.z, Is.EqualTo(expected.z).Within(tolerance), message + " (z)");
        }
    }
}
