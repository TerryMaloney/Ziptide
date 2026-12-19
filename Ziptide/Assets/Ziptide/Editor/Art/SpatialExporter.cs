using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Ziptide.Gameplay;
using Ziptide.Ship;
using Ziptide.Content;
using Newtonsoft.Json;
using Object = UnityEngine.Object;

namespace Ziptide.Editor.Forge
{
    public static class SpatialExporter
    {
        static float[] V(Vector3 p)=>new[]{p.x,p.y,p.z};
        static string Id(Transform t) => (t.parent ? Id(t.parent)+"/":"")+t.name+"["+t.GetSiblingIndex()+"]";
        static string Floor(Vector3 p)
        {
            var ray = Physics.RaycastAll(p+Vector3.up*.18f,Vector3.down,.45f,~0,QueryTriggerInteraction.Ignore);
            var hit=ray.Where(x=>x.normal.y>.7f && (x.collider is BoxCollider || x.collider.name=="SandboxFloor")).OrderBy(x=>x.distance).FirstOrDefault();
            return hit.collider?Id(hit.collider.transform):null;
        }
        static object Box(BoxCollider c)
        {
            var t=c.transform;
            bool level=Mathf.Abs(t.up.y)>.99999f;
            var scale=t.lossyScale;
            return new {name=Id(t),kind="solid",
                center=V(t.TransformPoint(c.center)),basis=level?null:new[]{V(t.right),V(t.up),V(t.forward)},
                world_height=c.bounds.size.y,
                size=V(Vector3.Scale(c.size,new Vector3(Mathf.Abs(scale.x),Mathf.Abs(scale.y),Mathf.Abs(scale.z)))),
                yaw=level?t.eulerAngles.y:0f,tags=level?Array.Empty<string>():new[]{"oriented_box"}};
        }
        static object Cable(ZiplineRuntime line)
        {
            int n=Mathf.Max(2,Mathf.CeilToInt(Vector3.Distance(line.startAnchor,line.endAnchor)/.4f));
            var cable=new List<float[]>();var ride=new List<float[]>();
            bool tower=line.name=="SandboxZipline";
            if(tower)line.ConfigureTower();
            bool wreck=tower || line.name=="ExpeditionZip";
            float sag=line.CityShuttle?.19f:Vector3.Distance(line.startAnchor,line.endAnchor)*.04f;
            for(int i=0;i<=n;i++)
            {
                float t=(float)i/n;
                var center=Vector3.Lerp(line.startAnchor,line.endAnchor,t);
                cable.Add(V(center-Vector3.up*(4*t*(1-t)*sag)));
                if(wreck||line.CityShuttle)ride.Add(V(wreck?line.DeckPath(t):center-Vector3.up*2.6f));
            }
            Vector3 start=wreck?line.DeckPath(0):line.startAnchor-Vector3.up*2.6f;
            Vector3 end=wreck?line.DeckPath(1):line.endAnchor-Vector3.up*2.6f;
            return new{id=Id(line.transform),cable,launch_floor=Floor(start),landing_floor=Floor(end),
                fallback_route=tower?"SandboxLift":line.CityShuttle?"Dispatch bridge to Canal Row":"Wreck ladder",
                release_distance=0f,feet_path=ride,grip_height=line.CityShuttle?1.22f:wreck?1.1f:0};
        }
        static object Vehicle(VehicleRuntime vehicle)
        {
            var d=Resources.Load<VehicleDefinition>("Vehicles/"+vehicle.VehicleId);
            var t=vehicle.transform;
            var dock=GameObject.Find("SkiffLanding");
            var bounds=new Bounds(t.position,Vector3.zero);
            foreach(var r in t.GetComponentsInChildren<Renderer>()) bounds.Encapsulate(r.bounds);
            var workboat=t.Find("__VehicleVisual/CanalSkiff02");
            var seat=workboat?new Vector3(0,.43f,-1.05f):d?d.seatLocalPos:Vector3.zero;
            bounds.Encapsulate(t.TransformPoint(seat+Vector3.up*1.05f));
            bool skiff=vehicle.GetComponent<SkiffWaterLockRuntime>();
            var route=new List<float[]>();
            if(skiff)for(int n=0;n<=360;n++)route.Add(V(Quaternion.Euler(0,n,0)*Vector3.right*74+Vector3.up*t.position.y));
            return new{vehicle_id=vehicle.VehicleId,archetype=d?d.archetype.ToString():"unknown",
                position=V(t.position),yaw=t.eulerAngles.y,water_only=skiff,hover_height=workboat?.60f:d?d.hoverHeight:0,
                air_draft=workboat?3.35f:0f,
                hull_size=V(workboat?new Vector3(3.24f,4.03f,8.5f):bounds.size),seat_local=V(seat),
                seated_eye_above_seat=workboat?.84f:.86f,
                self_colliders=t.GetComponentsInChildren<Collider>().Select(c=>Id(c.transform)).ToArray(),
                recovery_points=skiff&&dock?new[]{V(dock.transform.TransformPoint(Vector3.up*.5f))}:Array.Empty<float[]>(),
                route};
        }
        public static void Run()
        {
            if(!Application.isBatchMode)throw new Exception("Use a fresh batch session to protect unsaved scenes");
            var dir=Path.GetFullPath("Library/ForgeSpatial");
            Directory.CreateDirectory(dir);
            EditorSceneManager.OpenScene("Assets/Ziptide/Scenes/SandboxTestLab.unity");
            Ziptide.Editor.Patching.ScenePatcherSandbox.PopulateActiveSandbox();
            EditorSceneManager.SaveScene(SceneManager.GetActiveScene());
            AssetDatabase.SaveAssets();
            EditorSceneManager.OpenScene("Assets/Ziptide/Scenes/ToxicCity.unity");
            Ziptide.Editor.Patching.ScenePatcherToxicCity.PopulateActiveToxicCity();
            EditorSceneManager.SaveScene(SceneManager.GetActiveScene());
            AssetDatabase.SaveAssets();
            if(System.Environment.GetEnvironmentVariable("ZIPTIDE_FAMILY_QA")=="1")
            {
                EditorSceneManager.OpenScene("Assets/Ziptide/Scenes/SpaceLane_Trial.unity");
                Ziptide.Editor.Patching.ScenePatcherSpaceLane.PatchActiveScene();
                EditorSceneManager.SaveScene(SceneManager.GetActiveScene());
            }
            Export(dir,new[]{"SandboxTestLab","ToxicCity"});
            Ziptide.Editor.Art.ExpeditionProbe.CheckCity();
        }

        public static void ExportHome()
        {
            if(!Application.isBatchMode) throw new Exception("Use a fresh batch session");
            var dir=Path.GetFullPath("Library/ForgeSpatial");
            Directory.CreateDirectory(dir);
            Export(dir,new[]{"W000_DriftIn"});
        }

        static void Export(string dir,string[] levels)
        {
            var hash=Ziptide.Build.PilotFingerprint.Capture();
            foreach(string level in levels)
            {
                string path="Assets/Ziptide/Scenes/"+(level=="W000_DriftIn"?"Generated/":"")+level+".unity";
                EditorSceneManager.OpenScene(path);
                if(level=="ToxicCity")ExpeditionKit.Wreck(GameObject.Find("__FLATS_EXPEDITION_SITE").transform);
                Physics.SyncTransforms();
                var tower=GameObject.Find("ClimbTower");
                var climbs=new List<object>();
                if(tower)
                {
                    var b=tower.GetComponent<Collider>().bounds;
                    var rail=GameObject.Find("CrestRail");
                    float grip=rail?rail.GetComponent<Collider>().bounds.max.y-b.max.y:0f;
                    climbs.Add(new{id=Id(tower.transform),crest=V(new Vector3(b.min.x,b.max.y,b.center.z)),
                        outward=V(Vector3.right),top_floor_depth=b.size.x,lip_height=0f,handhold_above_crest=grip,guard_rail=grip>.6f});
                }
                var boxes=Object.FindObjectsByType<BoxCollider>(FindObjectsSortMode.None).Where(c=>c.enabled&&!c.isTrigger).Select(Box).ToList();
                var floor=GameObject.Find("SandboxFloor");
                if(floor && floor.GetComponent<Collider>() is MeshCollider plane)
                {
                    var b=plane.bounds;
                    boxes.Add(new{name=Id(floor.transform),kind="walkable",center=V(b.center-Vector3.up*.025f),
                        size=V(new Vector3(b.size.x,.05f,b.size.z)),yaw=0,tags=new[]{"plane"}});
                }
                var doc=new{schema="ziptide.spatial_export.v1",scene=level,street_level=0f,
                    provenance=new{producer="Ziptide.Editor.Forge.SpatialExporter",evidence_tier="editor_execution",
                        source_revision=Environment.GetEnvironmentVariable("ZIPTIDE_REVISION"),worktree_dirty=true,
                        content_fingerprint=hash,unity_version=Application.unityVersion,scene_path=path,
                        scene_asset_hash=AssetDatabase.GetAssetDependencyHash(path).ToString(),exported_at_utc=DateTime.UtcNow.ToString("o")},
                    colliders=boxes.ToArray(),
                    vehicles=Object.FindObjectsByType<VehicleRuntime>(FindObjectsSortMode.None).Select(Vehicle).ToArray(),
                    ziplines=Object.FindObjectsByType<ZiplineRuntime>(FindObjectsSortMode.None).Select(Cable).ToArray(),climbs};
                File.WriteAllText(Path.Combine(dir,level+".json"),JsonConvert.SerializeObject(doc));
                Debug.Log("P26_EXPORT "+level+" boxes="+doc.colliders.Length+" rides="+doc.ziplines.Length);
            }

        }
    }
}
