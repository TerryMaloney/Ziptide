using NUnit.Framework;
using UnityEngine;

namespace Ziptide.Tests.PlayMode
{
    public sealed class SpikeMotionTests
    {
#if UNITY_EDITOR
        [UnityEngine.TestTools.UnityTest]
        [Category("SpikeStalker.Movement"),Category("SpikeStalker.Combat")]
        public System.Collections.IEnumerator ReviewClipsDriveBonesAndLaunch()
        {
            var prefab=UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>(
                "Assets/Ziptide/Editor/SpikeReview/v03/SpikeStalker_Bot.prefab");
            Assert.IsNotNull(prefab);
            var root=new GameObject("Review");
            try
            {
                Vector3 at=new Vector3(50,10,50);
                var floor=GameObject.CreatePrimitive(PrimitiveType.Cube);
                floor.transform.SetParent(root.transform);
                floor.transform.position=at-Vector3.up*.1f;
                floor.transform.localScale=new Vector3(20,.2f,20);
                var cam=new GameObject("Head");
                cam.transform.SetParent(root.transform);
                cam.tag="MainCamera";
                cam.AddComponent<Camera>();
                cam.AddComponent<AudioListener>();
                cam.transform.position=at+Vector3.forward*12+Vector3.up*1.5f;
                Physics.SyncTransforms();
                var go=Object.Instantiate(prefab,at,Quaternion.identity,root.transform);
                var ai=go.GetComponent<Ziptide.Gameplay.SpikeStalkerCombatRuntime>();
                var animator=go.GetComponent<Animator>();
                Assert.IsFalse(animator.applyRootMotion);
                Assert.IsTrue(ai.muzzle.IsChildOf(ai.lower));
                Assert.Greater(go.transform.InverseTransformPoint(ai.upper.position).x,.2f);
                Transform Bone(string name)=>System.Array.Find(go.GetComponentsInChildren<Transform>(),t=>t.name==name);
                var review=System.Environment.GetEnvironmentVariable("ZIPTIDE_SPIKE_CAPTURE");
                var camera=cam.GetComponent<Camera>();
                var key=new GameObject("Key").AddComponent<Light>();
                key.transform.SetParent(root.transform);
                key.type=LightType.Directional;
                key.intensity=1.3f;
                key.transform.rotation=Quaternion.Euler(38,205,0);
                void Capture(string name)
                {
                    if(string.IsNullOrEmpty(review)) return;
                    System.IO.Directory.CreateDirectory(review);
                    var old=RenderTexture.active;
                    var target=RenderTexture.GetTemporary(768,768,24);
                    var image=new Texture2D(768,768,TextureFormat.RGB24,false);
                    try
                    {
                        camera.transform.LookAt(go.transform.position+Vector3.up*1.27f);
                        camera.fieldOfView=44;
                        camera.clearFlags=CameraClearFlags.SolidColor;
                        camera.backgroundColor=new Color(.16f,.21f,.27f);
                        camera.targetTexture=target;
                        camera.Render();
                        RenderTexture.active=target;
                        image.ReadPixels(new Rect(0,0,768,768),0,0);
                        image.Apply();
                        System.IO.File.WriteAllBytes(System.IO.Path.Combine(review,name+".png"),image.EncodeToPNG());
                    }
                    finally
                    {
                        camera.targetTexture=null;
                        RenderTexture.active=old;
                        RenderTexture.ReleaseTemporary(target);
                        Object.Destroy(image);
                    }
                }
                var thigh=Bone("Thigh_L");
                var spine=Bone("Spine_01");
                var bind=spine.localRotation;
                var leg=thigh.localRotation;
                float flex=0;
                var poses=new System.Collections.Generic.HashSet<string>();
                poses.Add(ai.CurrentPose);
                var start=Time.time;
                while(Time.time-start<1.7f)
                {
                    yield return null;
                    poses.Add(ai.CurrentPose);
                    flex=Mathf.Max(flex,Quaternion.Angle(leg,thigh.localRotation));
                }
                Debug.Log("SPIKE_REVIEW flex="+flex+" spine="+Quaternion.Angle(bind,spine.localRotation)+" local shoulder="+go.transform.InverseTransformPoint(ai.upper.position));
                Assert.Greater(flex,3f,"leg still in bind pose");
                Assert.Greater(go.transform.position.x-at.x,.2f);
                cam.transform.position=go.transform.position+Vector3.forward*4+Vector3.up*1.5f;
                Assert.Greater(ai.Footfalls,0);
                float peak=0;
                bool warning=false,launch=false;
                start=Time.time;
                while(Time.time-start<2.1f)
                {
                    yield return null;
                    poses.Add(ai.CurrentPose);
                    if(ai.LaunchCount==0) peak=Mathf.Max(peak,ai.ChargeLevel);
                    if(!warning && peak>.53f){warning=true;Capture("01-warning");}
                    if(!launch && ai.LaunchCount>0){launch=true;Capture("02-launch");}
                }
                Assert.IsTrue(warning && launch);
                Assert.Greater(peak,.3f);
                Assert.AreEqual(1,ai.LaunchCount,string.Join(",",poses));
                go.GetComponent<Ziptide.Gameplay.SpikeStalkerHitReactionRuntime>().Impact();
                yield return null;
                poses.Add(ai.CurrentPose);
                var fx=go.GetComponent<Ziptide.Gameplay.SpikeStalkerHitReactionRuntime>();
                var block=new MaterialPropertyBlock();
                var skin=go.GetComponentInChildren<SkinnedMeshRenderer>();
                skin.GetPropertyBlock(block);
                Assert.IsNotNull(fx.overheated);
                Assert.AreSame(fx.overheated,block.GetTexture("_BaseMap"));
                Assert.IsFalse(fx.beacon.enabled);
                Capture("03-impact");
                Debug.Log("SPIKE_ACTIONS "+string.Join(",",poses));
                CollectionAssert.IsSubsetOf("Idle Turn Walk AimAnticipation Discharge Settle Hit".Split(' '),poses);
                var cover=GameObject.CreatePrimitive(PrimitiveType.Cube);
                cover.transform.SetParent(root.transform);
                cover.transform.position=go.transform.position+Vector3.up*1.5f+Vector3.forward*2;
                cover.transform.localScale=new Vector3(12,4,.25f);
                yield return new WaitForSeconds(3);
                skin.GetPropertyBlock(block);
                Assert.AreSame(skin.sharedMaterial.GetTexture("_BaseMap"),block.GetTexture("_BaseMap"));
                Assert.AreEqual(1,ai.LaunchCount,"fired through cover");
            }
            finally {Object.Destroy(root);}
        }
#endif

        [UnityEngine.TestTools.UnityTest]
        public System.Collections.IEnumerator SpikePatrolPursuitAndCover()
        {
            var root=new GameObject("Spike fixture");
            var origin=new Vector3(100,10,100);
            GameObject Box(Vector3 center,Vector3 size)
            {
                var obj=GameObject.CreatePrimitive(PrimitiveType.Cube);
                obj.transform.SetParent(root.transform);
                obj.transform.position=origin+center;
                obj.transform.localScale=size;
                return obj;
            }
            try
            {
                var ground=Box(Vector3.down*.1f,new Vector3(16,.2f,16));
                var camera=new GameObject("TestHead");
                camera.transform.SetParent(root.transform);
                camera.tag="MainCamera";
                camera.AddComponent<Camera>();
                camera.AddComponent<AudioListener>();
                camera.transform.position=origin+new Vector3(0,1.5f,12);
                Physics.SyncTransforms();
                var bot=Object.Instantiate(Resources.Load<GameObject>("Enemies/SpikeStalker_Bot"),
                    origin,Quaternion.identity,root.transform);
                var thigh=System.Array.Find(bot.GetComponentsInChildren<Transform>(),t=>t.name=="Thigh_L");
                var rest=thigh.localRotation;
                float until=Time.time+2,angle=0;
                while(Time.time<until)
                {
                    yield return null;
                    angle=Mathf.Max(angle,Quaternion.Angle(rest,thigh.localRotation));
                }
                Assert.Greater(bot.transform.position.x-origin.x,.25f,"no patrol displacement");
                Assert.Greater(angle,3,"no gait");
                var start=bot.transform.position;
                camera.transform.position=start+new Vector3(0,1.5f,8);
                yield return new WaitForSeconds(2);
                Assert.That(bot.transform.position.z-start.z,Is.InRange(1.45f,2.05f),"clear pursuit");
                var near=bot.transform.position;
                camera.transform.position=near+new Vector3(0,1.5f,4);
                yield return new WaitForSeconds(.45f);
                Assert.Less(Vector3.Distance(near,bot.transform.position),.02f,"sliding at firing range");
                camera.transform.position=near+new Vector3(0,1.5f,8);
                var curb=Box(near-origin+new Vector3(0,.25f,.6f),new Vector3(3,.5f,.2f));
                yield return new WaitForSeconds(.6f);
                Assert.Less(bot.transform.position.z-near.z,.13f,"walked through curb");
                curb.SetActive(false);
                ground.SetActive(false);
                var edge=bot.transform.position;
                yield return new WaitForSeconds(.4f);
                Assert.Less(Vector3.Distance(edge,bot.transform.position),.02f,"walked off edge");
            }
            finally {Object.Destroy(root);}
        }
    }
}
