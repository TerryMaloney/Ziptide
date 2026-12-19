using UnityEngine;
using UnityEditor.SceneManagement;
using Ziptide.Gameplay;
using System.Linq;
namespace Ziptide.Editor.Art
{
    public static class ExpeditionProbe
    {
        static void Ground(Vector3 p)
        {
            var hits=Physics.RaycastAll(p+Vector3.up*4,Vector3.down,16,~0,QueryTriggerInteraction.Ignore);
            Debug.Log("EX_FLOOR "+p+" "+string.Join(" ",hits.OrderBy(x=>x.distance).Take(4).Select(x=>x.collider.name+":"+x.point.y.ToString("F2"))));
        }
        static void Route(ZiplineRuntime ride)
        {
            Physics.SyncTransforms();
            Ground(ride.DeckPath(0)); Ground(ride.DeckPath(1));
            var blocked=new System.Collections.Generic.HashSet<string>();
            for(int i=0;i<=100;i++)
            {
                var p=ride.DeckPath(.01f*i);
                foreach(var c in Physics.OverlapCapsule(p+Vector3.up*.38f,p+Vector3.up*1.72f,.23f,~0,QueryTriggerInteraction.Ignore))
                    blocked.Add(c.name+":"+i);
            }
            Debug.Log("EX_SWEEP "+ride.gameObject.scene.name+" "+string.Join(",",blocked));
        }
        public static void Pilot26()
        {
            EditorSceneManager.OpenScene("Assets/Ziptide/Scenes/ToxicCity.unity");
            Ziptide.Editor.Patching.ScenePatcherToxicCity.PopulateActiveToxicCity();
            EditorSceneManager.SaveScene(UnityEngine.SceneManagement.SceneManager.GetActiveScene());
            CheckCity();
        }
        public static void CheckCity()
        {
            EditorSceneManager.OpenScene("Assets/Ziptide/Scenes/ToxicCity.unity");
            ExpeditionKit.Wreck(GameObject.Find("__FLATS_EXPEDITION_SITE").transform);
            Physics.SyncTransforms();
            bool job=false,wreck=false;
            foreach(var line in Object.FindObjectsByType<ZiplineRuntime>(FindObjectsSortMode.None))
            {
                bool deck=line.name=="ExpeditionZip";
                job|=line.CityShuttle; wreck|=deck;
                var hits=new System.Collections.Generic.HashSet<string>();
                int n=Mathf.Max(101,Mathf.CeilToInt(Vector3.Distance(line.startAnchor,line.endAnchor)*12));
                for(int i=0;i<=n;i++)
                {
                    float t=i/(float)n;
                    var chord=Vector3.Lerp(line.startAnchor,line.endAnchor,t);
                    var foot=deck?line.DeckPath(t):chord-Vector3.up*2.6f;
                    var sag=line.CityShuttle?.19f:Vector3.Distance(line.startAnchor,line.endAnchor)*.04f;
                    var cable=chord-Vector3.up*(4*t*(1-t)*sag);
                    foreach(var c in Physics.OverlapSphere(cable,.025f,~0,QueryTriggerInteraction.Ignore))
                        if(!(deck && (t<.08f||t>.96f))) hits.Add("cable:"+c.name);
                    // Include +/- 20 cm of room-scale lean beyond the equipped capsule.
                    if (line.CityShuttle || deck)
                    {
                        var travel = deck ? line.DeckPath(Mathf.Min(1,t+.002f))-line.DeckPath(Mathf.Max(0,t-.002f)) :
                            line.endAnchor-line.startAnchor;
                        var side = Vector3.Cross(Vector3.up, travel).normalized;
                        foreach (var offset in new[] { -.2f, .2f })
                        {
                            var basePoint = foot + side * offset + Vector3.up*(deck?.06f:0);
                            foreach (var c in Physics.OverlapCapsule(basePoint + Vector3.up*.42f,
                                basePoint + Vector3.up*1.65f,.40f,~0,QueryTriggerInteraction.Ignore))
                                hits.Add("equipped:" + c.name);
                        }
                    }
                    float r=deck?.26f:.40f;
                    foreach(var c in Physics.OverlapCapsule(foot+Vector3.up*(r+.08f),foot+Vector3.up*(2.05f-r),r,~0,QueryTriggerInteraction.Ignore))
                        hits.Add("rider:"+c.name);
                }
                Debug.Log("P26_AUDIT "+line.name+" samples="+(n+1)+" a="+line.startAnchor+" b="+line.endAnchor+" hits="+string.Join(",",hits));
                Ground(line.CityShuttle?line.startAnchor:line.DeckPath(0));
                Ground(line.CityShuttle?line.endAnchor:line.DeckPath(1));
            }
            if(!job || !wreck) throw new System.Exception("Missing city route");
            CheckRing();
            var pier = GameObject.Find("SkiffLanding");
            if (!pier) throw new System.Exception("Missing physical skiff return point");
            var feet = pier.transform.TransformPoint(new Vector3(0, .5f, 0)) + Vector3.up * .06f;
            var obstructions = Physics.OverlapCapsule(feet + Vector3.up*.31f, feet + Vector3.up*1.76f,
                .30f, ~0, QueryTriggerInteraction.Ignore);
            Debug.Log("P26_DOCK " + feet + " obstacles=" + string.Join(",",obstructions.Select(c=>c.name)));
        }

        static void CheckRing()
        {
            // Candidate v02 air draft plus margin. Exclude the existing skiff from its own sweep.
            var blocked = new System.Collections.Generic.HashSet<string>();
            for (int i = 0; i < 1440; i++)
            {
                var rot = Quaternion.Euler(0, -i * .25f, 0);
                var center = rot * Vector3.right * 74f + Vector3.up * 1.465f;
                foreach (var col in Physics.OverlapBox(center, new Vector3(1.62f,1.685f,4.525f),
                    rot, ~0, QueryTriggerInteraction.Ignore))
                    if (!col.GetComponentInParent<Ziptide.Ship.SkiffWaterLockRuntime>())
                        blocked.Add(col.name);
            }
            Debug.Log("P26_CANAL samples=1440 obstacles=" + string.Join(",",blocked));
            var issues = new System.Collections.Generic.HashSet<string>();
            for (int i = 0; i <= 320; i++)
            {
                float z = -90 + i * .1f;
                float expected = Mathf.Clamp01((15 - Mathf.Abs(z+74)) / 9f) * 3.65f;
                var foot = new Vector3(0, expected, z);
                if (!Physics.Raycast(foot+Vector3.up*.15f, Vector3.down, out var hit, .25f,
                    ~0, QueryTriggerInteraction.Ignore) || Mathf.Abs(hit.point.y-expected)>.07f)
                    issues.Add("floor@" + z.ToString("F1"));
                foreach (var col in Physics.OverlapCapsule(foot+Vector3.up*.41f,foot+Vector3.up*1.72f,
                    .3f,~0,QueryTriggerInteraction.Ignore))
                    issues.Add(col.name);
            }
            Debug.Log("P26_BRIDGE samples=321 obstacles="+string.Join(",",issues));
        }
        public static void Run()
        {
            EditorSceneManager.OpenScene("Assets/Ziptide/Scenes/ToxicCity.unity");
            var site=GameObject.Find("__FLATS_EXPEDITION_SITE").transform;
            ExpeditionKit.Wreck(site);
            Route(site.GetComponentInChildren<ZiplineRuntime>());
            EditorSceneManager.OpenScene("Assets/Ziptide/Scenes/Generated/W002_DryCistern.unity");
            var go=new GameObject("PumpProbe");
            go.transform.position=new Vector3(113.15401f,7.047499f,69.3744f);
            ExpeditionKit.Fit(go.AddComponent<RepairableMachine>());
            Physics.SyncTransforms();
            go.GetComponent<ExpeditionKit>().SendMessage("Start");
            Route(go.GetComponentInChildren<ZiplineRuntime>());
            foreach(var offset in new[]{new Vector3(-3,0,-2),new Vector3(0,0,-1),new Vector3(8,0,-.5f),new Vector3(9,0,-12)})
                Ground(go.transform.position+offset);
        }
    }
}
