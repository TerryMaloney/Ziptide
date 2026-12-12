using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using Ziptide.Gameplay;

namespace Ziptide.Tests.EditMode
{
    /// <summary>
    /// The salvage-suit player avatar. Solver: segment lengths are exact, the body follows the
    /// headset within the neck limit, hands rest when tracking drops and return when it comes back,
    /// out-of-reach hands stay where the controller is, feet stay on the floor. Prefabs: both looks
    /// ship with every anchor wired, inside the Quest budget, with no colliders, and read apart.
    /// </summary>
    public class SuitAvatarTests
    {
        private const float Dt = 1f / 72f;
        private static readonly SuitBodyDims D = SuitBodyDims.Default;

        private static SuitTrackedPose Head(float yaw = 0f, float pitch = 0f, Vector3? at = null) =>
            new SuitTrackedPose(at ?? new Vector3(0f, D.eyeHeight, 0f), Quaternion.Euler(pitch, yaw, 0f));

        private static SuitBodyPose Run(SuitBodySolver s, SuitTrackedPose head, SuitTrackedPose l, SuitTrackedPose r, int frames)
        {
            SuitBodyPose p = default;
            for (int i = 0; i < frames; i++) p = s.Solve(head, l, r, 0f, Dt);
            return p;
        }

        // ── solver ───────────────────────────────────────────────────────────────────────────────

        [Test]
        public void TwoBoneJoint_KeepsBothSegmentsExact_WhenReachable()
        {
            var root = new Vector3(0.2f, 1.4f, 0f);
            var end = root + new Vector3(0.1f, -0.3f, 0.3f);
            Vector3 joint = SuitBodySolver.TwoBoneJoint(root, end, 0.29f, 0.27f, Vector3.down);
            Assert.AreEqual(0.29f, Vector3.Distance(root, joint), 1e-3f);
            Assert.AreEqual(0.27f, Vector3.Distance(joint, end), 1e-3f);
        }

        [Test]
        public void TwoBoneJoint_GoesStraight_WhenOutOfReach()
        {
            var root = Vector3.zero;
            var end = new Vector3(0f, 0f, 2f);
            Vector3 joint = SuitBodySolver.TwoBoneJoint(root, end, 0.29f, 0.27f, Vector3.down);
            Assert.AreEqual(0.29f, joint.z, 2e-3f);
            Assert.Less(Mathf.Abs(joint.y), 0.02f, "an unreachable target straightens the chain toward it");
        }

        [Test]
        public void Standing_RestPose_IsAPerson()
        {
            var s = new SuitBodySolver();
            var p = Run(s, Head(), SuitTrackedPose.Lost, SuitTrackedPose.Lost, 2);
            Assert.Less(p.neck.y, p.head.y);
            Assert.Less(p.waist.y, p.neck.y);
            foreach (var arm in new[] { p.leftArm, p.rightArm })
            {
                Assert.Less(arm.end.y, arm.root.y - 0.4f, "resting arms hang");
                Assert.AreEqual(D.upperArm, Vector3.Distance(arm.root, arm.joint), 2e-3f);
                Assert.AreEqual(D.forearm, Vector3.Distance(arm.joint, arm.end), 2e-3f);
            }
            foreach (var leg in new[] { p.leftLeg, p.rightLeg })
            {
                Assert.AreEqual(D.ankleHeight, leg.end.y, 0.01f, "feet stand on the floor");
                Assert.Greater(leg.joint.z, Mathf.Min(leg.root.z, leg.end.z) - 1e-3f, "knees bend forward");
            }
            Assert.Less(p.leftArm.root.x, p.rightArm.root.x, "left is -X");
        }

        [Test]
        public void Body_FollowsTheHead_WithinTheNeckLimit()
        {
            var s = new SuitBodySolver();
            Run(s, Head(0f), SuitTrackedPose.Lost, SuitTrackedPose.Lost, 2);
            var p = s.Solve(Head(120f), SuitTrackedPose.Lost, SuitTrackedPose.Lost, 0f, Dt);
            float twist = Mathf.Abs(Mathf.DeltaAngle(SuitBodySolver.YawOf(p.chestRotation), 120f));
            Assert.LessOrEqual(twist, SuitBodySolver.MaxNeckTwist + 0.5f, "a fast head turn drags the body");

            p = Run(s, Head(120f), SuitTrackedPose.Lost, SuitTrackedPose.Lost, 200);
            Assert.AreEqual(120f, SuitBodySolver.YawOf(p.chestRotation), 2f, "and the body settles under the head");
        }

        [Test]
        public void Hands_RestWhenTrackingDrops_AndReturnWhenItComesBack()
        {
            var s = new SuitBodySolver();
            var held = new SuitTrackedPose(new Vector3(0.25f, 1.25f, 0.35f), Quaternion.identity);
            var p = Run(s, Head(), SuitTrackedPose.Lost, held, 3);
            Assert.AreEqual(1f, p.rightHandWeight, 1e-4f);
            Assert.Less(Vector3.Distance(p.rightArm.effector, held.position), 1e-4f, "a tracked hand sits on the controller");

            p = Run(s, Head(), SuitTrackedPose.Lost, SuitTrackedPose.Lost, Mathf.CeilToInt(SuitBodySolver.HandBlendSeconds / Dt) + 2);
            Assert.AreEqual(0f, p.rightHandWeight, 1e-4f);
            Assert.Less(p.rightArm.effector.y, p.waist.y, "a lost hand drops to the side");

            p = Run(s, Head(), SuitTrackedPose.Lost, held, Mathf.CeilToInt(SuitBodySolver.HandBlendSeconds / Dt) + 2);
            Assert.Less(Vector3.Distance(p.rightArm.effector, held.position), 1e-3f, "and comes back when tracking does");
        }

        [Test]
        public void OutOfReachHand_StaysOnTheController()
        {
            var s = new SuitBodySolver();
            var far = new SuitTrackedPose(new Vector3(1.4f, 1.4f, 0.2f), Quaternion.identity);
            var p = Run(s, Head(), far, far, 3);
            Assert.IsTrue(p.rightReachClamped);
            Assert.Less(Vector3.Distance(p.rightArm.effector, far.position), 1e-4f, "the hand is where the gun is");
            Assert.AreEqual(D.ArmReach, Vector3.Distance(p.rightArm.root, p.rightArm.end), 3e-3f, "the arm reaches fully");
        }

        [Test]
        public void Walking_MovesTheFeet_AndKeepsThemNearTheFloor()
        {
            var s = new SuitBodySolver();
            var feet = new List<float>();
            float maxLift = 0f;
            for (int i = 0; i < 144; i++)
            {
                var at = new Vector3(0f, D.eyeHeight, i * Dt * 1.4f);  // 1.4 m/s forward
                var p = s.Solve(Head(0f, 0f, at), SuitTrackedPose.Lost, SuitTrackedPose.Lost, 0f, Dt);
                feet.Add(p.leftLeg.end.z - p.waist.z);
                maxLift = Mathf.Max(maxLift, p.leftLeg.end.y - D.ankleHeight);
            }
            Assert.Greater(feet.Max() - feet.Min(), 0.15f, "the feet stride while the body moves");
            Assert.LessOrEqual(maxLift, SuitBodySolver.StepHeight + 0.01f);
        }

        // ── prefabs ──────────────────────────────────────────────────────────────────────────────

        private static IEnumerable<string> LookIds => SuitAvatar.Looks;

        [TestCaseSource(nameof(LookIds))]
        public void Prefab_ShipsWithEveryAnchorWired(string look)
        {
            var prefab = Resources.Load<GameObject>(SuitAvatar.ResourcePrefix + look);
            Assert.IsNotNull(prefab, "Resources/" + SuitAvatar.ResourcePrefix + look + " is missing");
            var a = prefab.GetComponent<SuitAvatar>();
            Assert.IsNotNull(a);
            Assert.AreEqual(look, a.lookId);
            var parts = new[] { a.helmet, a.torso, a.pelvis, a.upperArmL, a.upperArmR, a.forearmL, a.forearmR,
                a.handL, a.handR, a.thighL, a.thighR, a.shinL, a.shinR, a.footL, a.footR };
            Assert.IsTrue(parts.All(t => t != null && t.GetComponent<MeshFilter>()?.sharedMesh != null), "every part has a mesh");
            Assert.IsTrue(a.headRenderers.Length > 0 && a.headRenderers.All(r => r != null && r.transform == a.helmet),
                "the helmet is what first person hides");
        }

        [TestCaseSource(nameof(LookIds))]
        public void Prefab_FitsTheQuestBudget_AndIsAPureLook(string look)
        {
            var prefab = Resources.Load<GameObject>(SuitAvatar.ResourcePrefix + look);
            int tris = 0;
            var materials = new HashSet<Material>();
            foreach (var r in prefab.GetComponentsInChildren<MeshRenderer>(true))
            {
                var mesh = r.GetComponent<MeshFilter>().sharedMesh;
                for (int i = 0; i < mesh.subMeshCount; i++) tris += (int)mesh.GetIndexCount(i) / 3;
                foreach (var m in r.sharedMaterials) Assert.IsNotNull(m, r.name + " has an empty material slot");
                materials.UnionWith(r.sharedMaterials);
                Assert.AreEqual(UnityEngine.Rendering.ShadowCastingMode.Off, r.shadowCastingMode);
            }
            Assert.LessOrEqual(tris, 11000, look + " triangles");
            Assert.LessOrEqual(materials.Count, 10, look + " materials");
            Assert.IsEmpty(prefab.GetComponentsInChildren<Collider>(true), "the avatar is a look: no colliders");
        }

        [Test]
        public void TheTwoLooks_ReadApart()
        {
            var a = Resources.Load<GameObject>(SuitAvatar.ResourcePrefix + SuitAvatar.LookGoliath).GetComponent<SuitAvatar>();
            var b = Resources.Load<GameObject>(SuitAvatar.ResourcePrefix + SuitAvatar.LookApex).GetComponent<SuitAvatar>();
            Assert.AreNotSame(a.helmet.GetComponent<MeshFilter>().sharedMesh, b.helmet.GetComponent<MeshFilter>().sharedMesh, "different helmets");
            Assert.AreNotSame(a.torso.GetComponent<MeshFilter>().sharedMesh, b.torso.GetComponent<MeshFilter>().sharedMesh, "different torsos");
            var accentA = a.GetComponentsInChildren<Renderer>().SelectMany(r => r.sharedMaterials).First(m => m.name.Contains("Accent"));
            var accentB = b.GetComponentsInChildren<Renderer>().SelectMany(r => r.sharedMaterials).First(m => m.name.Contains("Accent"));
            Color ca = accentA.GetColor("_BaseColor"), cb = accentB.GetColor("_BaseColor");
            Assert.Greater(Mathf.Abs(ca.r - cb.r) + Mathf.Abs(ca.b - cb.b), 0.8f, "warm orange vs cyan accents");
        }

        [Test]
        public void RemotePose_PutsTheHelmetAndHandsOnThePose_AndLocalHidesTheHelmet()
        {
            var avatar = SuitAvatar.Spawn(SuitAvatar.LookApex);
            try
            {
                avatar.floorMask = 0;
                var headPos = new Vector3(3f, 1.6f, -2f);
                var headRot = Quaternion.Euler(10f, 40f, 0f);
                var rPos = new Vector3(3.3f, 1.3f, -1.7f);
                var rRot = Quaternion.Euler(0f, 30f, 0f);
                avatar.SetTrackedPose(headPos, headRot, Vector3.zero, Quaternion.identity, false, rPos, rRot, true);
                avatar.Tick(Dt);
                Assert.Less(Vector3.Distance(avatar.helmet.position, headPos), 1e-4f);
                Assert.Less(Quaternion.Angle(avatar.helmet.rotation, headRot), 0.1f);
                Assert.Less(Vector3.Distance(avatar.handR.position, rPos), 1e-4f);
                Assert.Less(avatar.handL.position.y, avatar.LastPose.waist.y, "the untracked left hand rests");

                avatar.BindLocal(new GameObject("eye").transform, null, null);
                Assert.IsTrue(avatar.IsLocal);
                Assert.IsTrue(avatar.headRenderers.All(r => !r.enabled), "first person never sees the inside of the helmet");
            }
            finally
            {
                foreach (var go in Object.FindObjectsByType<GameObject>(FindObjectsSortMode.None))
                    if (go.name == "eye") Object.DestroyImmediate(go);
                Object.DestroyImmediate(avatar.gameObject);
            }
        }
    }
}
