using System.Linq;
using NUnit.Framework;
using UnityEngine;
using Ziptide.Ship;
using Ziptide.Gameplay;

namespace Ziptide.Tests.PlayMode
{
    public class PilotVesselTests
    {
        [UnityEngine.TestTools.UnityTest]
        public System.Collections.IEnumerator CanalHullKeepsItsAuthorGeometryAndRejectsBankOverlap()
        {
            var boat=new GameObject("QA full skiff");
            var floor=GameObject.CreatePrimitive(PrimitiveType.Cube);
            floor.transform.position=new Vector3(74,-.35f,0);
            floor.transform.localScale=new Vector3(10,.2f,24);
            var span=GameObject.CreatePrimitive(PrimitiveType.Cube);
            span.transform.position=new Vector3(74,3.55f,5);
            span.transform.localScale=new Vector3(10,.3f,2);
            try
            {
                boat.transform.position=new Vector3(74,.35f,0);
                var runtime=boat.AddComponent<VehicleRuntime>();
                runtime.Configure("tide_skiff");
                var water=boat.AddComponent<SkiffWaterLockRuntime>();
                water.Configure(74,9,null);
                var visual=new GameObject("__VehicleVisual").transform;
                visual.SetParent(boat.transform,false);
                var model=new GameObject("CanalSkiff02").transform;
                model.SetParent(visual,false);
                model.localPosition=Vector3.down*.05f;
                runtime.UseWorkboat(model);
                boat.AddComponent<VehicleSafetyRuntime>();
                yield return null;
                yield return null;
                Assert.IsTrue(runtime.IsWorkboat);
                Assert.IsTrue(model && model.parent==visual);
                Assert.That(model.position.y,Is.EqualTo(.3f).Within(.001f));
                Assert.That(boat.transform.Find("MountGrip").localPosition.y,Is.EqualTo(.9f).Within(.001f));
                Assert.IsTrue(runtime.HullFits(boat.transform.position,0));
                Assert.IsTrue(water.Accepts(new Vector3(77,0,0)));
                Assert.IsFalse(runtime.HullFits(new Vector3(77,0,0),0));
                var next=new Vector3(74,28,1);
                Assert.IsTrue(water.ConstrainStep(boat.transform.position,ref next,.35f));
                Assert.That(next.y,Is.EqualTo(.35f).Within(.001f));
                for(int z=1;z<=8;z++)
                {
                    var at=new Vector3(74,.35f,z);
                    boat.transform.position=at;
                    Physics.SyncTransforms();
                    yield return null;
                    Assert.Less(Vector3.Distance(at,boat.transform.position),.001f,"rollback at "+z);
                }
                boat.transform.position=new Vector3(74,20,8);
                yield return null;
                Assert.Less(Vector3.Distance(new Vector3(74,.35f,8),boat.transform.position),.001f);
            }
            finally { Object.Destroy(boat); Object.Destroy(floor); Object.Destroy(span); }
        }
        [UnityEngine.TestTools.UnityTest]
        public System.Collections.IEnumerator SkiffAndRillLoadOnLiveComponents()
        {
            var boat=new GameObject("Pilot skiff");
            var rig=new GameObject("Pilot rig");
            try
            {
                boat.transform.position=new Vector3(85,12,18);
                boat.transform.rotation=Quaternion.Euler(0,83,0);
                boat.AddComponent<VehicleRuntime>().Configure("tide_skiff");
                rig.AddComponent<Camera>();
                rig.AddComponent<RillCompanion>();
                yield return null;
                yield return null;
                var view=boat.transform.Find("__VehicleVisual");
                Transform Part(string id)=>view.GetComponentsInChildren<Transform>(true).Single(t=>t.name==id);
                Vector3 At(string id)=>boat.transform.InverseTransformPoint(Part(id).position);
                Assert.That(Vector3.Distance(At("SOCKET_Seat"),new Vector3(0,.55f,-.2f)),Is.LessThan(.015f));
                Assert.That(At("SOCKET_Waterline").y,Is.EqualTo(-.5f).Within(.015f));
                Assert.That(Vector3.Distance(At("SOCKET_MountGrip"),boat.transform.Find("MountGrip").localPosition),Is.LessThan(.015f));
                Assert.That(Part("SkiffHull").GetComponent<BoxCollider>().size.z,Is.EqualTo(2.35f).Within(.001f));
                var anim=view.GetComponentInChildren<Animation>();
                Assert.IsNotNull(anim.clip);
                var hook=At("SOCKET_CraneHook");
                anim.clip.SampleAnimation(anim.gameObject,2.5f);
                Assert.Greater(Vector3.Distance(hook,At("SOCKET_CraneHook")),.05f);
                var orb=GameObject.Find("__RillOrb");
                var mesh=orb.GetComponent<MeshFilter>().sharedMesh;
                float width=mesh.bounds.size.x*orb.transform.localScale.x;
                Debug.Log("PILOT_RILL width="+width+" tris="+mesh.triangles.Length/3);
                Assert.That(width,Is.InRange(.09f,.12f));
                Assert.AreEqual(5,mesh.subMeshCount);
                var mats=orb.GetComponent<MeshRenderer>().sharedMaterials;
                Assert.That(mats[0].GetFloat("_Metallic"),Is.EqualTo(.65f).Within(.01f));
                Assert.AreNotSame(mats[2],mats[0]);
            }
            finally {Object.Destroy(boat); Object.Destroy(rig);}
        }
    }
}
