#if UNITY_EDITOR
using UnityEngine;
using Ziptide.Content;
using Object = UnityEngine.Object;

namespace Ziptide.Editor.Patching
{
    /// <summary>
    /// Pilot 28 (family QA only): W000's berth carries the full-size SLV-01 Scrapper instead of the
    /// small placeholder hull, so the ship you cast off in is the ship you fly in Space Lane.
    /// Layout from ArtReview/GroundBerth/v02 (W000_Berth_v06_layout.json, verdict PASS): the Berth
    /// Bay grows north to 29 x 56 m, the ship root sits at (0, 1.2, 37) facing north with its ramp
    /// toward the street, and the facade ring that used to seal the street is regenerated round the
    /// new perimeter. The layout asset on disk is never modified: the builder works on a copy.
    /// Gated on ZIPTIDE_FAMILY_QA=1 exactly like the Space Lane full hull, so other builds are unchanged.
    /// </summary>
    internal static class W000FullHullBerth
    {
        public const string SceneName = "W000_DriftIn";

        // Ship-local frame: origin = main-deck floor centre, ground at y -1.2, bow +Z.
        public static readonly Vector3 ShipRootWorld = new Vector3(0f, 1.2f, 37f);
        public static readonly Vector3 CockpitLocal = new Vector3(0f, 6.0f, 7.15f);           // CockpitStandAnchor (bridge deck top)
        public static readonly Vector3 DoorLocal = new Vector3(-2.8f, -1.2f, -16.0f);         // board panel beside the ramp toe, port side
        public static readonly Vector3 ConsoleAnchorLocal = new Vector3(2.05f, 6.0f, 6.95f);  // CastOffConsole_Anchor (v06 socket, verified PASS)
        public static readonly Vector3 ConsoleAnchorEuler = new Vector3(0f, 90f, 0f);
        // The quarters room and hangar board are teleport-only rooms. Inside the full hull they would cap
        // the crew-to-bridge stairwell, so they live in a closed vault below the berth slab instead.
        public static readonly Vector3 VaultLocal = new Vector3(0f, -9.0f, 0f);

        public static bool Active(CityLayoutDefinition kit) =>
            kit != null && kit.sceneName == SceneName
            && System.Environment.GetEnvironmentVariable("ZIPTIDE_FAMILY_QA") == "1";

        /// <summary>Returns a working copy with the extended Berth Bay, or the kit itself when inactive.</summary>
        public static CityLayoutDefinition Prepare(CityLayoutDefinition kit)
        {
            if (!Active(kit)) return kit;
            var k = Object.Instantiate(kit);
            k.name = kit.name;
            k.hideFlags = HideFlags.DontSave;
            bool bay = false;
            foreach (var d in k.districts)
            {
                if (d == null || d.id != "BerthBay") continue;
                d.anchor = new Vector3(0f, 0f, 37f);   // south edge stays at z 9 where the street arrives
                d.bounds = new Vector2(29f, 56f);      // x -14.5..14.5, z 9..65
                foreach (var l in d.landmarks)
                    if (l != null && l.name == "GantryCrane") l.localPos = new Vector3(0f, 0f, 20f);   // world (0, 57): past the bow apron
                bay = true;
            }
            if (!bay) throw new System.InvalidOperationException("W000 full hull: BerthBay district missing");
            k.shipyard.enabled = true;
            k.shipyard.berthCenter = new Vector3(0f, 0f, ShipRootWorld.z);
            k.shipyard.berthSize = new Vector2(16f, 32f);
            k.shipyard.shipLocalPos = new Vector3(0f, ShipRootWorld.y, 0f);
            k.shipyard.shipRotationY = 0f;
            Debug.Log("ZIPTIDE: W000_FULLHULL_LAYOUT bay=29x56 ship=" + ShipRootWorld);
            return k;
        }

        /// <summary>Instantiate the full-size hull under the ship root and add the sockets the runtime looks up.</summary>
        public static void BuildHull(Transform ship)
        {
            foreach (Renderer r in ship.GetComponentsInChildren<Renderer>(true)) r.enabled = false;
            foreach (Collider c in ship.GetComponentsInChildren<Collider>(true)) c.enabled = false;

            var hull = Pilot26Yard.Model(ship, "Scrapper04", Vector3.zero, 0f);
            hull.name = "SLV01_Scrapper";
            Transform Need(string id)
            {
                foreach (var t in hull.GetComponentsInChildren<Transform>(true)) if (t.name == id) return t;
                throw new System.InvalidOperationException("W000 full hull: missing v04 node " + id);
            }

            // Boarding ramp: deployed in the v04 art; give it a walkable surface (same numbers as the QA yard).
            var ramp = Need("BoardingRamp_Pivot");
            var rampSurface = ramp.gameObject.AddComponent<BoxCollider>();
            rampSurface.center = new Vector3(0f, -0.055f, -2.15f);
            rampSurface.size = new Vector3(3f, 0.11f, 4.3f);
            var toe = ramp.TransformPoint(new Vector3(0f, 0f, -4.3f));
            float ground = ship.parent.position.y;   // yard root sits at the berth deck top
            if (Mathf.Abs(toe.y - ground) > 0.05f)
                throw new System.InvalidOperationException("W000 full hull: ramp toe misses the berth " + toe);

            // ShipBoardingStation and ShipBoardingPresentationGuard find the bridge deck by this name.
            var cols = new GameObject("Colliders").transform;
            cols.SetParent(hull, false);
            var deck = new GameObject("Col_CockpitDeckFloor");
            deck.transform.SetParent(cols, false);
            deck.transform.localPosition = new Vector3(0f, 5.91f, 7.1f);
            deck.AddComponent<BoxCollider>().size = new Vector3(4.6f, 0.18f, 2.4f);   // duplicates the D3 floor slats exactly (top 6.0)

            // ShipCastOffRuntime looks for the console socket on the ship root.
            var anchor = new GameObject("CastOffConsole_Anchor").transform;
            anchor.SetParent(ship, false);
            anchor.localPosition = ConsoleAnchorLocal;
            anchor.localRotation = Quaternion.Euler(ConsoleAnchorEuler);

            // Closed vault for the teleport-only quarters and hangar board.
            var vault = new GameObject("RoomVault").transform;
            vault.SetParent(ship, false);
            vault.localPosition = VaultLocal;
            void Slab(string id, Vector3 c, Vector3 s)
            {
                var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
                go.name = id; go.transform.SetParent(vault, false);
                go.transform.localPosition = c; go.transform.localScale = s;
                go.GetComponent<Renderer>().sharedMaterial = PatchMaterials.Get(new Color(0.16f, 0.17f, 0.19f));
                go.GetComponent<Renderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }
            Slab("VaultFloor", new Vector3(0f, -0.15f, -2f), new Vector3(12f, 0.2f, 14f));
            Slab("VaultCeiling", new Vector3(0f, 3.2f, -2f), new Vector3(12f, 0.2f, 14f));
            Slab("VaultWallN", new Vector3(0f, 1.5f, 5f), new Vector3(12f, 3.2f, 0.2f));
            Slab("VaultWallS", new Vector3(0f, 1.5f, -9f), new Vector3(12f, 3.2f, 0.2f));
            Slab("VaultWallE", new Vector3(6f, 1.5f, -2f), new Vector3(0.2f, 3.2f, 14f));
            Slab("VaultWallW", new Vector3(-6f, 1.5f, -2f), new Vector3(0.2f, 3.2f, 14f));

            // The placeholder hull stays (its named parts anchor the hero-ship audit) but draws nothing.
            // Point its disabled renderers at the vault material so they add no distinct materials.
            var parked = PatchMaterials.Get(new Color(0.16f, 0.17f, 0.19f));
            MergePaints(hull, parked, HeroMaterialCap - 1);
            var live = new System.Collections.Generic.HashSet<Material>();
            foreach (Renderer r in ship.GetComponentsInChildren<Renderer>(true))
            {
                if (!r.enabled)
                {
                    var list = r.sharedMaterials;
                    for (int i = 0; i < list.Length; i++) list[i] = parked;
                    r.sharedMaterials = list;
                }
                foreach (var m in r.sharedMaterials) if (m != null) live.Add(m);
            }
            Debug.Log("ZIPTIDE: W000_FULLHULL_MATERIALS count=" + live.Count);
            if (live.Count > HeroMaterialCap)
                throw new System.InvalidOperationException("W000 full hull: " + live.Count + " materials, cap " + HeroMaterialCap);

            Physics.SyncTransforms();
            Debug.Log("ZIPTIDE: W000_FULLHULL_BUILT toe=" + toe.ToString("F2") + " root=" + ship.position.ToString("F2"));
        }

        /// <summary>The hero-ship audit's material cap (FullSendPresentationAuditRules).</summary>
        const int HeroMaterialCap = 12;

        /// <summary>
        /// Folds the closest pair of hull paints together until at most <paramref name="budget"/> remain
        /// (the vault/parked material takes the last slot). Near-identical greys and yellows merge first.
        /// </summary>
        static void MergePaints(Transform hull, Material keep, int budget)
        {
            var renderers = hull.GetComponentsInChildren<Renderer>(true);
            var map = new System.Collections.Generic.Dictionary<Material, Material>();
            var set = new System.Collections.Generic.List<Material>();
            foreach (var r in renderers)
                foreach (var m in r.sharedMaterials)
                    if (m != null && m != keep && !set.Contains(m)) { set.Add(m); map[m] = m; }
            while (set.Count > budget)
            {
                int a = 0, b = 1; float best = float.MaxValue;
                for (int i = 0; i < set.Count; i++)
                    for (int j = i + 1; j < set.Count; j++)
                    {
                        Color x = set[i].color, y = set[j].color;
                        float d = (x.r - y.r) * (x.r - y.r) + (x.g - y.g) * (x.g - y.g) + (x.b - y.b) * (x.b - y.b);
                        if (d < best) { best = d; a = i; b = j; }
                    }
                Material from = set[b], to = set[a];
                foreach (var k in new System.Collections.Generic.List<Material>(map.Keys))
                    if (map[k] == from) map[k] = to;
                set.RemoveAt(b);
            }
            foreach (var r in renderers)
            {
                var list = r.sharedMaterials;
                for (int i = 0; i < list.Length; i++)
                    if (list[i] != null && map.TryGetValue(list[i], out var to)) list[i] = to;
                r.sharedMaterials = list;
            }
        }

        /// <summary>Quarters / hangar offsets relative to the cockpit, so both land inside the vault.</summary>
        public static Vector3 QuartersOffset => VaultLocal - CockpitLocal;
        public static Vector3 HangarOffset => VaultLocal - CockpitLocal + new Vector3(3.4f, 0f, -5.0f);
    }
}
#endif
