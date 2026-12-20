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
        [Test] public void JetPackFollowsAllCatalogTorsosAndNeverCoversOwnerEyes()
        {
            foreach (var look in SuitAvatar.Looks)
            {
                var suit=SuitAvatar.Spawn(look);
                try
                {
                    suit.ShowBack(PlayerAvatarRig.PackPath);
                    var mount=suit.BackMount;
                    Assert.AreSame(suit.torso,mount.parent);
                    Assert.AreEqual(look==SuitAvatar.LookApex?-.194f:-.297f,mount.localPosition.z,.0001f);
                    var nodes=mount.GetComponentsInChildren<Transform>(true);
                    Transform Node(string n)=>System.Array.Find(nodes,t=>t.name==n);
                    Assert.IsTrue(Node("JetKit_Mk2") && Node("Turbine_L") && Node("Vent_R") && Node("Gauge_4"));
                    var jet=new Ziptide.Multiplayer.Augments.JetBurn();
                    suit.DrivePack(jet);
                    Assert.IsTrue(Node("Gauge_4").gameObject.activeSelf);
                    var shut=Node("Vent_R").localRotation;
                    jet.Step(0,9,10,true,3);
                    suit.DrivePack(jet);
                    Assert.IsFalse(Node("Gauge_0").gameObject.activeSelf);
                    Assert.Greater(Quaternion.Angle(shut,Node("Vent_R").localRotation),60);
                    jet.Reset();
                    suit.DrivePack(jet);
                    var renderer=mount.GetComponentInChildren<MeshRenderer>();
                    Assert.IsTrue(renderer.enabled);
                    Assert.AreEqual(0,mount.GetComponentsInChildren<Collider>().Length);
                    suit.BindLocal(suit.helmet,null,null);
                    Assert.IsFalse(renderer.enabled);
                    suit.ShowBack(null);
                    suit.BindLocal(null,null,null);
                    suit.ShowBack(PlayerAvatarRig.PackPath);
                    Assert.AreEqual(1,mount.childCount);
                    Assert.IsTrue(renderer.enabled);
                }
                finally { Object.DestroyImmediate(suit.gameObject); }
            }
        }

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
        [TestCase("goliath")]
        [TestCase("apex")]
        public void OwnerViewKeepsBothGlovesAndRestoresPreview(string look)
        {
            var avatar = SuitAvatar.Spawn(look);
            var eye = new GameObject("test eye");
            try
            {
                var original = avatar.GetComponentsInChildren<Renderer>(true).Where(r=>r.enabled).ToArray();
                avatar.BindLocal(eye.transform,null,null);
                Assert.IsTrue(original.Any(r=>r.enabled && r.transform.IsChildOf(avatar.handL)));
                Assert.IsTrue(original.Any(r=>r.enabled && r.transform.IsChildOf(avatar.handR)));
                Assert.IsFalse(original.Any(r=>r.enabled && !r.transform.IsChildOf(avatar.handL) &&
                    !r.transform.IsChildOf(avatar.handR)));
                avatar.BindLocal(null,null,null);
                Assert.IsTrue(original.All(r=>r.enabled));
            }
            finally { Object.DestroyImmediate(eye); Object.DestroyImmediate(avatar.gameObject); }
        }

        [Test]
        public void RillClearOfGazeAcrossTurnsAndRecentering()
        {
            var eye = new GameObject("test eye").transform;
            try
            {
                var p = Vector3.zero;
                for (int i=0;i<180;i++)
                {
                    eye.position=new Vector3(i>90 ? 35 : 0, 1.1f, 0);
                    eye.rotation=Quaternion.Euler(45*Mathf.Sin(i*.1f),i*7,0);
                    p=RillCompanion.ShoulderPoint(eye,p,i%60<30,1f/72,i/72f);
                    var angle=Vector3.Angle(eye.forward,p-eye.position);
                    Assert.That(angle, Is.InRange(21f,31f));
                    Assert.Less(Vector3.Dot(p-eye.position,eye.right),0f);
                }
            }
            finally { Object.DestroyImmediate(eye.gameObject); }
        }
        [Test]
        public void ScrapperPlayablePrefabRetainsHelmAndRamp()
        {
            var ship = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>(
                "Assets/Ziptide/Ship/Prefabs/SLV01_Scrapper.prefab");
            Assert.IsNotNull(ship);
            var tree = ship.GetComponentsInChildren<Transform>(true);
            var faults = new List<string>();
            foreach (string name in new[]{"FlightYoke_Pivot","ThrottleLever_Pivot","CockpitStandAnchor",
                "MainDeckStandAnchor","LaunchSwitch","BoardingRamp_Pivot","BoardingHatch_Door"})
            {
                var matches=tree.Where(t=>t.name==name).ToArray();
                if (matches.Length!=1) { faults.Add(name+" count="+matches.Length); continue; }
                if (name=="FlightYoke_Pivot" || name=="ThrottleLever_Pivot" || name=="LaunchSwitch")
                {
                    string type="XRSimpleInteractable";
                    if (!matches[0].GetComponent(type)) faults.Add(name+" missing "+type);
                    if (!matches[0].GetComponentInChildren<Collider>(true)) faults.Add(name+" missing collider");
                }
            }
            Assert.IsEmpty(faults,string.Join("; ",faults));
        }

        [Test]
        public void MossDuskResourcesImport()
        {
            var shader = Resources.Load<Shader>("MossPanorama");
            Assert.IsNotNull(shader);
            Assert.IsFalse(UnityEditor.ShaderUtil.ShaderHasError(shader));
            Assert.IsNotNull(Resources.Load<Texture2D>("MossDusk"));
        }
        [Test]
        public void MossDuskRendersFromInside()
        {
            if (SystemInfo.graphicsDeviceType==UnityEngine.Rendering.GraphicsDeviceType.Null) return;
            var dome=GameObject.CreatePrimitive(PrimitiveType.Sphere);
            var cameraGo=new GameObject("Moss preview");
            var foreground=GameObject.CreatePrimitive(PrimitiveType.Cube);
            var marker=new Material(Shader.Find("Universal Render Pipeline/Unlit"));
            marker.color=Color.magenta;
            foreground.layer=30;
            foreground.GetComponent<Renderer>().sharedMaterial=marker;
            var cam=cameraGo.AddComponent<Camera>();
            var mat=new Material(Resources.Load<Shader>("MossPanorama"));
            var rt=new RenderTexture(768,384,24);
            var prev=RenderTexture.active;
            var pixels=new Texture2D(768,384,TextureFormat.RGB24,false);
            try
            {
                dome.layer=30;
                dome.transform.localScale=Vector3.one*100;
                dome.GetComponent<Renderer>().sharedMaterial=mat;
                mat.SetTexture("_BaseMap",Resources.Load<Texture2D>("MossDusk"));
                cam.enabled=false;
                cam.cullingMask=1<<30;
                cam.targetTexture=rt;
                cam.clearFlags=CameraClearFlags.Skybox;
                cam.backgroundColor=Color.magenta;
                cam.fieldOfView=68;
                cam.transform.rotation=Quaternion.Euler(-18,31,0);
                // Keep the preview clear of any loaded level geometry sharing layer 30.
                dome.transform.position = cam.transform.position = new Vector3(0, 1000, 0);
                foreground.transform.position = cam.transform.position + cam.transform.forward*4;
                foreground.SetActive(false);
                cam.Render();
                RenderTexture.active=rt;
                pixels.ReadPixels(new Rect(0,0,768,384),0,0);
                pixels.Apply();
                Assert.Greater(pixels.GetPixel(384,192).g,.08f);
                Assert.Greater(mat.renderQueue,2500);
                Assert.Less(mat.renderQueue,3000);
                var dir=System.Environment.GetEnvironmentVariable("ZIPTIDE_TIDE_CAPTURE");
                if(!string.IsNullOrEmpty(dir))
                    System.IO.File.WriteAllBytes(System.IO.Path.Combine(dir,"MossDusk12.png"),pixels.EncodeToPNG());
                var center=pixels.GetPixel(384,192);
                foreground.SetActive(true);
                cam.Render();
                RenderTexture.active=rt;
                pixels.ReadPixels(new Rect(0,0,768,384),0,0);
                pixels.Apply();
                var near=pixels.GetPixel(384,192);
                Assert.Less(near.g,center.g*.5f,"Dome must not cover the ship");
                Assert.Greater(near.r,.65f);
            }
            finally
            {
                Object.DestroyImmediate(foreground);
                Object.DestroyImmediate(marker);
                RenderTexture.active=prev;
                cam.targetTexture=null;
                Object.DestroyImmediate(cameraGo);
                Object.DestroyImmediate(dome);
                Object.DestroyImmediate(mat);
                Object.DestroyImmediate(rt);
                Object.DestroyImmediate(pixels);
            }
        }
        [Test]
        public void RelayTrayOutsideRadiusIsStableButDroppedPartStillRecovers()
        {
            Assert.IsTrue(RepairPartSafetyRuntime.IsSafePlacement(4.10f,.90f,0f));
            Assert.IsFalse(RepairPartSafetyRuntime.IsSafePlacement(4.10f,.90f,1f));
            Assert.IsFalse(RepairPartSafetyRuntime.IsSafePlacement(2f,-2f,4f));
        }
        [Test]
        public void TutorialLetsPlayerTurnAndHoldGazeOnRill()
        {
            var eye = new GameObject("test eye").transform;
            try
            {
                var offset = RillCompanion.TutorialBearing(eye,Vector3.zero);
                Assert.Greater(Vector3.Angle(eye.forward,offset),18f);
                eye.rotation = Quaternion.LookRotation(offset);
                for(int frame=0;frame<72;frame++)
                {
                    offset=RillCompanion.TutorialBearing(eye,offset);
                    Assert.Less(Vector3.Angle(eye.forward,offset),18f);
                }
                eye.rotation=Quaternion.Euler(0,180,0);
                Assert.Less(Vector3.Angle(eye.forward,RillCompanion.TutorialBearing(eye,offset)),30f);
            }
            finally { Object.DestroyImmediate(eye.gameObject); }
        }
    }
}
