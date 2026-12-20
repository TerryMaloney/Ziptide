#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Ziptide.Editor.Patching
{
    /// <summary>
    /// Pilot 28 static probe for the W000 full-hull berth (family QA). Batch only; regenerates W000 in
    /// memory, never saves. Checks floor support and standing clearance along the bunk -> ramp walk and
    /// at every place the boarding station or console puts the player, lists anything intruding into the
    /// hull keep-out, counts render cost and writes review captures. Geometry evidence, not headset proof.
    /// </summary>
    public static class Pilot28W000Probe
    {
        const string Out = "Library/Pilot28C/probe";
        static readonly List<string> Fails = new List<string>();

        public static void Run()
        {
            if (!Application.isBatchMode) throw new System.InvalidOperationException("batch only");
            System.Environment.SetEnvironmentVariable("ZIPTIDE_FAMILY_QA", "1");
            Fails.Clear();
            CheckOverpass();
            Directory.CreateDirectory(Out);
            EditorSceneManager.OpenScene(FirstHourSurfaceAuthor.W000ScenePath, OpenSceneMode.Single);
            WorldStubGenerator.PatchActiveSceneIfGenerated();
            Physics.SyncTransforms();

            var ship = GameObject.Find("Ship_Static_Placeholder")?.transform;
            if (!ship) { Fail("no Ship_Static_Placeholder"); Finish(); return; }
            var hull = ship.Find("SLV01_Scrapper");
            Need(hull, "SLV01_Scrapper under ship root");
            Need(ship.Find("CastOffConsole_Anchor"), "CastOffConsole_Anchor");
            Need(hull ? hull.Find("Colliders/Col_CockpitDeckFloor") : null, "Col_CockpitDeckFloor alias");
            Need(ship.GetComponent<Ziptide.Gameplay.ShipCastOffRuntime>(), "ShipCastOffRuntime");
            Need(ship.GetComponent<Ziptide.Gameplay.ShipBoardingStation>(), "ShipBoardingStation");
            Debug.Log("P28_PROBE ship=" + ship.position.ToString("F2") + " yaw=" + ship.eulerAngles.y.ToString("F1"));

            // Walk: bunk -> street -> bay gate -> ramp toe, every 0.5 m.
            var walk = new List<Vector3>();
            for (float z = 1f; z <= 20.5f; z += 0.5f) walk.Add(new Vector3(0f, 0f, z));
            int bad = 0;
            foreach (var p in walk) if (!Stand(p, "walk", ship, quiet: true)) bad++;
            Debug.Log("P28_PROBE walk_points=" + walk.Count + " failed=" + bad);
            if (bad > 0) Fail("walk has " + bad + " unsupported/blocked points");

            // Ramp: toe to hinge, surface must exist under the centreline.
            var ramp = hull ? hull.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "BoardingRamp_Pivot") : null;
            if (ramp)
                for (float s = 0.2f; s <= 4.1f; s += 0.5f)
                {
                    var q = ramp.TransformPoint(new Vector3(0f, 0f, -s));
                    if (!Physics.Raycast(q + Vector3.up * 0.6f, Vector3.down, out var h, 1.2f, ~0, QueryTriggerInteraction.Ignore))
                        Fail("ramp surface missing at " + q.ToString("F2"));
                }
            // Named stand points.
            Stand(ship.TransformPoint(W000FullHullBerth.CockpitLocal), "cockpit_stand", ship);
            Stand(ship.TransformPoint(new Vector3(1.6f, 6.0f, 6.95f)), "console_reader", ship);
            Stand(ship.TransformPoint(new Vector3(0f, 0.1f, -1.3f)), "main_deck", ship);
            Stand(ship.TransformPoint(W000FullHullBerth.DoorLocal) + Vector3.forward, "berth_return", ship);
            Stand(ship.TransformPoint(W000FullHullBerth.VaultLocal) + new Vector3(0f, 0f, 0f), "quarters_floor", ship, allowShip: true);

            // Hull keep-out: nothing that is not the ship (or a floor slab) may sit inside it.
            var c = ship.TransformPoint(new Vector3(0f, (-1.05f + 11.63f) * 0.5f, (-12.6f + 14.58f) * 0.5f));
            var half = new Vector3(6.8f, (11.63f + 1.05f) * 0.5f, (14.58f + 12.6f) * 0.5f);
            var intruders = Physics.OverlapBox(c, half, ship.rotation, ~0, QueryTriggerInteraction.Ignore)
                .Where(k => !k.transform.IsChildOf(ship) && k.bounds.max.y > 0.15f).Select(k => Path(k.transform)).Distinct().ToList();
            Debug.Log("P28_PROBE hull_intruders=" + intruders.Count + (intruders.Count > 0 ? " " + string.Join(" | ", intruders.Take(12)) : ""));
            if (intruders.Count > 0) Fail("hull keep-out intruded");

            // Cost.
            var rs = Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            int tris = 0;
            foreach (var r in rs)
                if (r.enabled && r.TryGetComponent<MeshFilter>(out var mf) && mf.sharedMesh) tris += mf.sharedMesh.triangles.Length / 3;
            int mats = rs.SelectMany(r => r.sharedMaterials).Where(m => m).Distinct().Count();
            Debug.Log("P28_PROBE cost renderers=" + rs.Count(r => r.enabled) + " triangles=" + tris + " materials=" + mats);

            // Material health: any renderer whose shader is unsupported/error renders magenta on device too.
            var badMats = Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)
                .Where(r => r.enabled).SelectMany(r => r.sharedMaterials.Select(m => (r, m)))
                .Where(x => x.m == null || x.m.shader == null || !x.m.shader.isSupported || x.m.shader.name.Contains("InternalError"))
                .Select(x => Path(x.r.transform) + " mat=" + (x.m ? x.m.name + " shader=" + (x.m.shader ? x.m.shader.name : "null") : "null")).Distinct().ToList();
            badMats.AddRange(Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)
                .Where(r => r.enabled && r.sharedMaterials.Any(m => m && m.HasProperty("_BaseColor") && m.GetColor("_BaseColor") == new Color(1f, 0f, 1f, 1f)))
                .Select(r => Path(r.transform) + " visible magenta"));
            Debug.Log("P28_PROBE bad_materials=" + badMats.Count);
            foreach (var b in badMats.Take(40)) Debug.Log("P28_PROBE badmat " + b);
            if (badMats.Count > 0) Fail("renderers with broken/missing materials");
            // Which renderers sit in front of the bridge camera (for the magenta check).
            var bc = ship.TransformPoint(new Vector3(0f, 7.6f, 5.4f));
            foreach (var r in Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
                if (r.enabled && r.bounds.Intersects(new Bounds(ship.TransformPoint(new Vector3(0f, 7.2f, 7.5f)), new Vector3(5f, 2.5f, 3f))))
                    Debug.Log("P28_PROBE bridge_renderer " + Path(r.transform) + " mats=" + string.Join(",", r.sharedMaterials.Select(m => m ? m.name + "[" + m.shader.name + "]" : "null")));
            // Review captures (needs a graphics device: run without -nographics).
            Shot("gate_view", new Vector3(0f, 1.6f, 10f), new Vector3(0f, 6f, 40f));
            Shot("aerial", new Vector3(24f, 26f, 6f), new Vector3(0f, 2f, 36f));
            Shot("ramp_foot", new Vector3(-3.5f, 1.6f, 18.5f), new Vector3(0f, 2.5f, 26f));
            Shot("bridge", ship.TransformPoint(new Vector3(0f, 7.6f, 5.4f)), ship.TransformPoint(new Vector3(1.2f, 6.9f, 8.2f)));
            Finish();
        }

        static bool Stand(Vector3 p, string label, Transform ship, bool quiet = false, bool allowShip = true)
        {
            if (!Physics.Raycast(p + Vector3.up * 0.8f, Vector3.down, out var hit, 1.6f, ~0, QueryTriggerInteraction.Ignore) || hit.normal.y < 0.9f)
            {
                if (!quiet) Fail(label + " no floor at " + p.ToString("F2")); else Debug.Log("P28_PROBE nofloor " + label + " " + p.ToString("F2"));
                return false;
            }
            var foot = hit.point;
            var blockers = Physics.OverlapCapsule(foot + Vector3.up * 0.32f, foot + Vector3.up * 1.76f, 0.25f, ~0, QueryTriggerInteraction.Ignore)
                .Where(k => k != hit.collider && k.attachedRigidbody == null).Select(k => Path(k.transform)).ToList();
            if (blockers.Count > 0)
            {
                string msg = label + " blocked at " + foot.ToString("F2") + " by " + string.Join(", ", blockers.Take(4));
                if (!quiet) Fail(msg); else Debug.Log("P28_PROBE blocked " + msg);
                return false;
            }
            if (!quiet) Debug.Log("P28_PROBE stand_ok " + label + " foot=" + foot.ToString("F2") + " on=" + hit.collider.name);
            return true;
        }

        static void Shot(string id, Vector3 from, Vector3 at)
        {
            var go = new GameObject("P28_ProbeCam");
            var cam = go.AddComponent<Camera>();
            cam.transform.position = from; cam.transform.LookAt(at);
            cam.fieldOfView = 70f; cam.nearClipPlane = 0.05f; cam.farClipPlane = 600f;
            var rt = new RenderTexture(1280, 720, 24);
            cam.targetTexture = rt; cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(1280, 720, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, 1280, 720), 0, 0); tex.Apply();
            File.WriteAllBytes(Out + "/w000_" + id + ".png", tex.EncodeToPNG());
            RenderTexture.active = null; cam.targetTexture = null;
            Object.DestroyImmediate(rt); Object.DestroyImmediate(tex); Object.DestroyImmediate(go);
        }

        static void Need(Object o, string what) { if (!o) Fail("missing " + what); else Debug.Log("P28_PROBE found " + what); }
        static void Fail(string m) { Fails.Add(m); Debug.Log("P28_PROBE FAIL " + m); }
        static string Path(Transform t) { var s = t.name; while (t.parent) { t = t.parent; s = t.name + "/" + s; } return s; }
        static void CheckOverpass()
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var floor = GameObject.CreatePrimitive(PrimitiveType.Cube);
            floor.transform.position = Vector3.down * .5f;
            var bridge = GameObject.CreatePrimitive(PrimitiveType.Cube);
            bridge.transform.position = Vector3.up * 2.5f;
            var bike = new GameObject("SupportProbe").AddComponent<Ziptide.Ship.VehicleRuntime>();
            bike.transform.position = Vector3.up * .6f;
            var method = typeof(Ziptide.Ship.VehicleRuntime).GetMethod("TryGroundYAt",
                System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic);
            object[] args = {bike.transform.position, 0f};
            Physics.SyncTransforms();
            if (!(bool)method.Invoke(bike,args) || Mathf.Abs((float)args[1]) > .001f)
                Fail("overpass selected instead of road");
            floor.SetActive(false);
            Physics.SyncTransforms();
            if ((bool)method.Invoke(bike,args)) Fail("overpass selected over a void");
            bridge.SetActive(false);
            Debug.Log("P28_SUPPORT_CHECK failures=" + Fails.Count);
        }

        static void Finish() { Debug.Log("P28_PROBE_VERDICT " + (Fails.Count == 0 ? "PASS" : "FAIL count=" + Fails.Count)); }
    }
}
#endif
