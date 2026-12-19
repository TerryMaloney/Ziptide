using System.Linq;
using NUnit.Framework;
using UnityEngine;
using Ziptide.Gameplay;

namespace Ziptide.Tests.EditMode
{
    public class SpikeContracts
    {
        [Test]
        public void WristHasDifferentEnterAndExitThresholds()
        {
            Assert.IsTrue(Ziptide.Gameplay.PlayerMenuRuntime.WristVisible(.36f,.5f,.6f,false));
            Assert.IsFalse(Ziptide.Gameplay.PlayerMenuRuntime.WristVisible(.12f,.5f,.6f,false));
            Assert.IsTrue(Ziptide.Gameplay.PlayerMenuRuntime.WristVisible(.12f,.5f,.6f,true));
            Assert.IsFalse(Ziptide.Gameplay.PlayerMenuRuntime.WristVisible(.8f,.5f,-.1f,true));
        }

        [Test]
        public void CanalStepRejectsOverheadHeightAndRetainsWaterLevelAtEdge()
        {
            var go = new GameObject("canal test");
            try
            {
                var water = go.AddComponent<Ziptide.Ship.SkiffWaterLockRuntime>();
                water.Configure(40, 8, null);
                var start = new Vector3(40, .35f, 0);
                var next = new Vector3(40, 150, 1);
                Assert.IsTrue(water.ConstrainStep(start, ref next, .35f));
                Assert.AreEqual(new Vector3(40, .35f, 1), next);
                next = new Vector3(1, -20, 0);
                Assert.IsFalse(water.ConstrainStep(start + Vector3.up * 70, ref next, .35f));
                Assert.AreEqual(start, next);
            }
            finally { Object.DestroyImmediate(go); }
        }

        const string Key="Enemies/SpikeStalker_Bot";
        [Test]
        public void OffsetHeadLandsOverDeckWithoutForcingControllerOn()
        {
            var rig=new GameObject("offset rig");
            try
            {
                rig.transform.rotation=Quaternion.Euler(0,65,0);
                var cc=rig.AddComponent<CharacterController>();
                cc.enabled=false;
                var eye=new GameObject("head").AddComponent<Camera>();
                eye.transform.SetParent(rig.transform,false);
                eye.transform.localPosition=new Vector3(.9f,1.91f,-.65f);
                var goal=new Vector3(-3,2.59f,4);
                ShipBoardingStation.PlaceTrackedRig(rig.transform,goal);
                Assert.Less(Vector3.Distance(eye.transform.position,goal+Vector3.up*1.91f),.001f);
                Assert.IsFalse(cc.enabled);
            }
            finally {Object.DestroyImmediate(rig);}
        }

        [Test]
        public void CockpitRouteClearsTallCapsule()
        {
            var prefab=UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Ziptide/Ship/Prefabs/SLV01_Scrapper.prefab");
            var ship=Object.Instantiate(prefab,new Vector3(1300,1200,900),Quaternion.identity);
            try
            {
                Physics.SyncTransforms();
                var ramp=ship.transform.Find("Colliders/Col_CockpitStairRamp");
                Assert.Less(Vector3.Angle(ramp.up,Vector3.up),45);
                for(int i=0;i<=48;i++)
                {
                    float z=-1.2f+i*.1f;
                    var foot=ship.transform.TransformPoint(0,Mathf.Lerp(.04f,2.49f,(z+.65f)/3.05f),z);
                    Assert.IsTrue(Physics.Raycast(foot+Vector3.up*.12f,Vector3.down,.17f), "gap "+z);
                    foreach(var hit in Physics.OverlapCapsule(foot+Vector3.up*.42f,foot+Vector3.up*1.85f,.22f,~0,QueryTriggerInteraction.Ignore))
                        Assert.Fail("blocked at "+z+" by "+hit.name);
                }
            }
            finally {Object.DestroyImmediate(ship);}
        }

        [Test]
        public void RigAndAtlas()
        {
            var root=Resources.Load<GameObject>(Key);
            var ai=root.GetComponent<SpikeStalkerCombatRuntime>();
            var skin=root.GetComponentInChildren<SkinnedMeshRenderer>(true);
            Assert.NotNull(skin);
            var names=root.GetComponentsInChildren<Transform>(true).Select(t=>t.name).ToArray();
            foreach(string id in ("Root Pelvis Spine_01 Spine_02 Chest Neck Head DorsalSpike Clavicle_L UpperArm_L Forearm_L Hand_L "+
                "Clavicle_R UpperArm_R Forearm_R Hand_R Thigh_L Shin_L Ankle_L Toe_L Thigh_R Shin_R Ankle_R Toe_R "+
                "ANCHOR_HeadLook ANCHOR_WeakpointDorsal ANCHOR_MuzzleRightHand COL_BodyCapsule COL_Hitbox_Chest COL_Hitbox_DorsalSpike").Split(' '))
                Assert.AreEqual(1,names.Count(x=>x==id),id);
            Assert.IsTrue(ai.muzzle.IsChildOf(ai.lower));
            Assert.Less(Vector3.Distance(ai.weak.transform.position,new Vector3(0,2.24f,-.44f)),.01f);
            Assert.Less(Vector3.Distance(root.GetComponentInChildren<BoxCollider>().transform.position,
                new Vector3(0,1.66f,.04f)),.01f);
            Assert.IsTrue(ai.weak.transform.IsChildOf(namesToTransform(root,"DorsalSpike")));
            var all=root.GetComponentsInChildren<Renderer>(true).Concat(ai.projectile.GetComponentsInChildren<Renderer>(true));
            var mat=all.SelectMany(r=>r.sharedMaterials).Distinct().Single();
            Assert.AreEqual("Mat_SpikeStalker_Bot",mat.name);
            Assert.AreEqual("Universal Render Pipeline/Lit",mat.shader.name);
            Assert.IsTrue(mat.enableInstancing);
            foreach(string id in new[]{"_BaseMap","_OcclusionMap","_MetallicGlossMap","_BumpMap","_EmissionMap"})
                Assert.IsNotNull(mat.GetTexture(id),id);
            Assert.LessOrEqual(skin.sharedMesh.triangles.Length/3,14500);
            Assert.LessOrEqual(ai.projectile.GetComponentsInChildren<MeshFilter>(true).Sum(m=>m.sharedMesh.triangles.Length/3),400);
        }
        [Test,Category("SpikeStalker.Import")]
        public void CorrectedRigCarriesLauncherAndSharedAtlas()
        {
            const string dir="Assets/Ziptide/Editor/SpikeReview/v03/";
            var bot=UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>(dir+"SpikeStalker_Bot.prefab");
            var spike=UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>(dir+"SpikeProjectile.prefab");
            var skin=bot.GetComponentInChildren<SkinnedMeshRenderer>(true);
            Assert.NotNull(skin.sharedMaterial);
            Assert.AreSame(skin.sharedMaterial,spike.GetComponentInChildren<MeshRenderer>(true).sharedMaterial);
            Assert.Greater(bot.transform.InverseTransformPoint(namesToTransform(bot,"UpperArm_R").position).x,.2f);
            var clips=bot.GetComponentInChildren<Animator>().runtimeAnimatorController.animationClips;
            Assert.AreEqual(7,clips.Distinct().Count());
        }

        [Test,Category("Scrapper.Import")]
        public void VisibleControlsAndBoardingArtMatchWalkableEnds()
        {
            var ship=UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Ziptide/Ship/Prefabs/SLV01_Scrapper.prefab");
            Transform Part(string n)=>namesToTransform(ship,n);
            float Z(Transform t)=>ship.transform.InverseTransformPoint(t.position).z;
            var stand=Part("CockpitStandAnchor");
            var deck=Part("Col_CockpitDeckFloor").GetComponent<BoxCollider>();
            var local=deck.transform.InverseTransformPoint(stand.position)-deck.center;
            Assert.Less(Mathf.Abs(local.z),deck.size.z/2);
            Assert.Less(Mathf.Abs(local.x),deck.size.x/2);
            foreach(var name in new[]{"FlightYoke_Pivot","ThrottleLever_Pivot","ArmSwingLever_Pivot","ArmExtendLever_Pivot"})
            {
                var lever=Part(name);
                Assert.IsNotNull(lever.GetComponent("XRSimpleInteractable"),name);
                Assert.IsNull(lever.GetComponent("XRGrabInteractable"),name);
                var handle=lever.TransformPoint(Vector3.up*.28f);
                var shoulder=stand.position+Vector3.up*1.05f;
                Assert.Less(Vector3.Distance(handle,shoulder),.59f,name);
                Assert.True(lever.GetComponent<BoxCollider>().bounds.Contains(handle) ||
                    Vector3.Distance(lever.GetComponent<BoxCollider>().center,lever.InverseTransformPoint(handle))<.17f);
            }
            Assert.Greater(Z(Part("CargoRack_2")),3);
            var hatch=Part("BoardingHatch_Door");
            var ramp=Part("BoardingRamp_Pivot");
            Assert.That(Z(Part("FlightYoke_Pivot")),Is.EqualTo(4.12f).Within(.1f));
            Assert.That(Z(hatch),Is.EqualTo(-2.60f).Within(.1f));
            Assert.That(ramp.GetComponent<BoxCollider>().center.z,Is.EqualTo(1.25f).Within(.01f));
            Assert.That(hatch.GetComponent<BoxCollider>().center.x,Is.EqualTo(-.75f).Within(.01f));
        }

        static Transform namesToTransform(GameObject root,string name)=>root.GetComponentsInChildren<Transform>(true).Single(t=>t.name==name);

        [Test]
        public void HeatAndWeakPointStayLocal()
        {
            var prefab=Resources.Load<GameObject>(Key);
            var go=Object.Instantiate(prefab);
            try
            {
                var skin=go.GetComponentInChildren<SkinnedMeshRenderer>();
                var ai=go.GetComponent<SpikeStalkerCombatRuntime>();
                Physics.SyncTransforms();
                Assert.AreEqual(2,ai.HitScale(ai.weak.bounds.center));
                Assert.AreEqual(1,ai.HitScale(ai.body.bounds.center));
                var mat=skin.sharedMaterial;
                var heat=go.GetComponent<SpikeStalkerHitReactionRuntime>();
                var b=new MaterialPropertyBlock();
                for(int i=0;i<25;i++){heat.Impact(); heat.Cool(.1f);}
                heat.Impact();
                skin.GetPropertyBlock(b);
                Assert.AreEqual(4.5f,b.GetColor("_EmissionColor").r,.01f);
                heat.Cool(1f);
                skin.GetPropertyBlock(b);
                Assert.AreEqual(1.1f,b.GetColor("_EmissionColor").r,.01f);
                Assert.AreSame(mat,skin.sharedMaterial);
                Assert.AreSame(prefab.GetComponentInChildren<SkinnedMeshRenderer>().sharedMaterial,mat);
                StringAssert.DoesNotContain(".material",UnityEditor.MonoScript.FromMonoBehaviour(heat).text);
            }
            finally {Object.DestroyImmediate(go);}
        }
    }
}