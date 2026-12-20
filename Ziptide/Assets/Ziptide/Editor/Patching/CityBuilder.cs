#if UNITY_EDITOR
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Ziptide.Content;
using Ziptide.Core;
using Ziptide.Gameplay;

namespace Ziptide.Editor.Patching
{
    /// <summary>
    /// SHARED geometry core for data-driven city worlds. Consumes a <see cref="CityLayoutDefinition"/>
    /// and builds districts, streets/walkways, canals, facades, hero interiors, the shipyard, skyline +
    /// fog, and drone spawns under a single root. This is the "World Build Kit": every city world's
    /// patcher is a thin shell that calls <see cref="Build"/>, so cloning a world = author a new layout
    /// asset + a ~40-line patcher. No hand-edited scene YAML; the build self-generates the scene.
    /// </summary>
    public static class CityBuilder
    {
        // Mechanical constants the patcher owns (never authored in the kit).
        private const float SlabThickness = 1f;
        private const float RailHeight = 1.1f;
        private const float RailThickness = 0.08f;
        private const float TierStep = 3f;          // elevated walkway lift over canals
        private const float WindowInset = 0.06f;

        /// <summary>Build the whole city under <paramref name="root"/>. Deterministic given kit.seed
        /// (caller should Random.InitState(kit.seed) first).</summary>
        public static void Build(Transform root, CityLayoutDefinition kit)
        {
            if (root == null || kit == null) return;
            kit = W000FullHullBerth.Prepare(kit);   // Pilot 28 family QA: full-size W000 berth (copy; asset untouched)
            // One cache for the whole scene bake. Reset here, NOT at the end: the authors that run
            // after CityBuilder (wayfinding, berths, the approach) share it, and clearing on the way
            // out would hand them a fresh set of duplicates of everything this method just made.
            PatchMaterials.Reset();

            BuildSkylineAndFog(root, kit);
            // Quality Bar P1: heightfield terrain + arrival vista UNDER the districts (no-op unless
            // kit.experience.enabled). Runs after fog setup so it can thin fog for vista visibility.
            WorldExperienceBuilder.Build(root, kit);
            // CITY_VISUAL_SPEC §1: the approved concentric shell — tower island, canal ring, wedges,
            // breached sea wall, harbour, outskirts and the horizon gate pillars. No-op unless the
            // layout opts in, and each ring has its own switch so a world with hand-authored walkable
            // districts can adopt the shape without a 78 m tower landing in a working plaza.
            RingCityBuilder.Build(root, kit);
            BuildCanals(root, kit);

            foreach (var d in kit.districts)
                if (d != null)
                {
                    BuildDistrict(root, kit, d);
                    // ARCHITECTURE V2.5 H1 (announced append, HANDOFF qqq): real generated buildings —
                    // lots + grammar + enterable doorways. No-op unless the district opts in via
                    // buildingStyleId, so every existing world renders exactly as before.
                    try { BuildingBuilder.Build(root, d, kit.walkwayHeight, kit.seed); }
                    catch (System.Exception ex) { Debug.LogWarning("[Ziptide] BuildingBuilder warning for " + d.id + ": " + ex.Message); }
                }

            foreach (var c in kit.connections)
                if (c != null) BuildConnection(root, kit, c);

            BuildShipyard(root, kit);
            WorldPoiBuilder.Build(root, kit);      // P1c gameplay pockets (no-op without experience+pois)
            WorldDressingBuilder.Build(root, kit); // P1d route cairns + P1e biome scatter (same gate)
            BuildDroneZones(root, kit);
            BuildHazardZones(root, kit);
            BuildCreatureZones(root, kit);

            Debug.Log("ZIPTIDE: CITY_MATERIALS distinct=" + PatchMaterials.Count + " scene=" + kit.sceneName);
        }

        // ── Materials (one instance per look, shared across EVERY patcher) ───
        // This used to be a private per-color cache, which meant the same worn grey authored here and
        // in the POI builder and in the dressing builder was three materials. PatchMaterials is the
        // one cache; nothing changes colour, the scene just stops describing the same grey repeatedly.
        private static Material Mat(Color c) => PatchMaterials.Get(c);

        private static GameObject Cube(Transform parent, string name, Vector3 pos, Vector3 scale,
            Color color, bool collider, bool staticBatch = true)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            go.transform.localScale = scale;
            var col = go.GetComponent<Collider>();
            if (col != null)
            {
                if (collider) col.enabled = true;
                else Object.DestroyImmediate(col);
            }
            var r = go.GetComponent<Renderer>();
            if (r != null)
            {
                r.sharedMaterial = Mat(color);
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }

            // STATIC BATCHING. The city is ~1700 renderers and almost none of it moves; batching
            // merges everything sharing a material into one draw, which is the entire payoff of the
            // shared cache above. `WorldDressingBuilder` has done this since it shipped and says why:
            // "hundreds of props must not mean hundreds of draws". CityBuilder — which builds most of
            // the city, including roughly six hundred facade windows that all share one material —
            // never did.
            //
            // ⚠ Pass staticBatch:false for ANYTHING THAT MOVES. A static-flagged moving object is a
            // silent bug: Unity bakes it into a combined mesh and the transform stops mattering.
            if (staticBatch) GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.BatchingStatic);
            return go;
        }

        private static GlobalPalette Pal(CityLayoutDefinition kit, DistrictDef d)
            => (d != null && d.useOverride && d.paletteOverride != null) ? d.paletteOverride : kit.palette;

        // ── Skyline + fog ─────────────────────────────────────────────────────
        private static void BuildSkylineAndFog(Transform root, CityLayoutDefinition kit)
        {
            RenderSettings.fog = kit.fogEnabled;
            if (kit.fogEnabled)
            {
                RenderSettings.fogMode = FogMode.ExponentialSquared;
                RenderSettings.fogColor = kit.fogColor;
                RenderSettings.fogDensity = kit.fogDensity;
            }

            var skyRoot = NewChild(root, "Skyline");
            for (int i = 0; i < kit.skylineCount; i++)
            {
                float a = (i / (float)Mathf.Max(1, kit.skylineCount)) * Mathf.PI * 2f;
                float r = kit.skylineRingRadius * (0.85f + Random.value * 0.3f);
                float h = Mathf.Lerp(kit.skylineMinHeight, kit.skylineMaxHeight, Random.value);
                float w = 6f + Random.value * 10f;
                var pos = new Vector3(Mathf.Cos(a) * r, kit.walkwayHeight + h * 0.5f - SlabThickness, Mathf.Sin(a) * r);
                Cube(skyRoot, "Silhouette_" + i, pos, new Vector3(w, h, w), kit.palette.skyline, false);
            }

            if (kit.sceneName == ZiptideConstants.SceneToxicCity) BuildTheThrow(skyRoot, kit);
        }

        /// <summary>
        /// THE THROW — the mass driver on the horizon (docs/design/THE_CATCH.md §4). This world's
        /// whole economy is getting mass off the ground, and a wet industrial moon does that with an
        /// electromagnetic track rather than fuel. It is the ground end of the same system as the
        /// catch rings the player just flew: you came DOWN that corridor.
        ///
        /// Unreachable horizon geometry on purpose — a landmark, not a location. Its job is to make
        /// the sky and the city one place instead of two levels, and to be the thing a player points
        /// at and asks about.
        /// </summary>
        private static void BuildTheThrow(Transform skyRoot, CityLayoutDefinition kit)
        {
            var throwRoot = NewChild(skyRoot, "TheThrow");
            // North-east, beyond the skyline ring, climbing away from the water.
            float bearing = 55f * Mathf.Deg2Rad;
            float distance = kit.skylineRingRadius * 1.35f;
            var basePos = new Vector3(Mathf.Cos(bearing) * distance, kit.walkwayHeight, Mathf.Sin(bearing) * distance);

            // The track itself: a long shallow ramp of segments climbing toward the sky, each one
            // a little higher — the silhouette of something built to throw, not to hold.
            const int segments = 14;
            for (int i = 0; i < segments; i++)
            {
                float t = i / (float)(segments - 1);
                var pos = basePos
                          + new Vector3(-Mathf.Cos(bearing), 0f, -Mathf.Sin(bearing)) * (t * -95f)
                          + Vector3.up * (6f + t * t * 62f);
                var seg = Cube(throwRoot, "Track_" + i, pos, new Vector3(9f, 4.5f, 16f),
                    kit.palette.skyline, false);
                seg.transform.localRotation = Quaternion.Euler(-Mathf.Lerp(2f, 26f, t), -55f, 0f);

                // Accelerator coil houses along the track, and the running lights that make it read
                // at night — the same amber the catch rings use, because it is the same system.
                if (i % 3 != 0) continue;
                Cube(seg.transform, "CoilHouse", new Vector3(0f, 0.75f, 0f), new Vector3(1.35f, 0.7f, 0.35f),
                    kit.palette.metal, false);
                Cube(seg.transform, "Lamp", new Vector3(0.6f, 1.15f, 0f), new Vector3(0.2f, 0.2f, 0.2f),
                    new Color(0.95f, 0.62f, 0.2f), false);
            }

            // The muzzle gantry at the top of the climb — where a pod leaves the ground for good.
            var muzzle = basePos + new Vector3(-Mathf.Cos(bearing), 0f, -Mathf.Sin(bearing)) * -95f
                         + Vector3.up * 74f;
            Cube(throwRoot, "MuzzleGantry", muzzle, new Vector3(26f, 20f, 8f), kit.palette.skyline, false);
        }

        // ── Canals (decorative; collider stripped) ───────────────────────────
        private static void BuildCanals(Transform root, CityLayoutDefinition kit)
        {
            if (kit.canals == null || kit.canals.Count == 0) return;
            var canalRoot = NewChild(root, "Canals");
            for (int i = 0; i < kit.canals.Count; i++)
            {
                var c = kit.canals[i];
                if (c == null) continue;
                Color col = c.useOverride ? c.colorOverride : kit.palette.toxic;
                var pos = new Vector3(c.center.x, kit.walkwayHeight - c.depth, c.center.z);
                // NO collider — you can never spawn-snap onto goo; the fall-net catches drops.
                Cube(canalRoot, "Canal_" + i, pos, new Vector3(c.size.x, 0.4f, c.size.y), col, false);
            }
        }

        // ── Districts ─────────────────────────────────────────────────────────
        internal static void BuildDistrict(Transform root, CityLayoutDefinition kit, DistrictDef d)
        {
            var districtRoot = NewChild(root, "District_" + d.id);
            districtRoot.localPosition = d.anchor;
            var pal = Pal(kit, d);

            // Walkable ground slab — TOP at walkwayHeight, collider ON.
            Cube(districtRoot, d.id + "_Ground",
                new Vector3(0f, kit.walkwayHeight - SlabThickness * 0.5f, 0f),
                new Vector3(d.bounds.x, SlabThickness, d.bounds.y), pal.concrete, true);

            BuildFacadeRing(districtRoot, kit, d, pal);
            if(kit.sceneName==ZiptideConstants.SceneToxicCity && string.IsNullOrEmpty(d.buildingStyleId)) QuayFronts(districtRoot,pal,kit,d);
            DressRoofs(districtRoot, d.roofKit, pal);

            if (d.landmarks != null)
                foreach (var lm in d.landmarks)
                    if (lm != null) BuildLandmark(districtRoot, kit, lm, pal);

            if (d.heroBuildings != null)
                foreach (var hb in d.heroBuildings)
                    if (hb != null) BuildHeroBuilding(districtRoot, kit, d, hb, pal);

            if (d.props != null)
                foreach (var p in d.props)
                    if (p != null) ScatterProps(districtRoot, kit, p, pal);
        }

        // ── Landmarks ─────────────────────────────────────────────────────────
        // A landmark used to be one cube, always. That is why the shipyard read as "a bunch of box
        // areas": a 16 m box and a 1.6 m box are THE SAME BOX until something in frame has a size the
        // player already knows. A Crane now wears a ruler at eye level — ladder rungs at the pitch a
        // real ladder uses, a walkway with a handrail, a cab a person could stand in — and
        // LandmarkScaleCore owns the numbers so they cannot drift. Detail stops at the core's ceiling:
        // rungs at 30 m are three pixels and a draw call each.
        //
        // Tower stays EXACTLY the single cube it has always been. That is deliberate: twelve authored
        // worlds carry thin landmarks that are thin on purpose (W002's LightShaft, W003's prisms), and
        // bolting an operator cab onto a shaft of light would be a cross-world regression shipped in
        // the name of a hangar fix. Scale detail is opt-in, per landmark.
        private static void BuildLandmark(Transform districtRoot, CityLayoutDefinition kit, LandmarkDef lm, GlobalPalette pal)
        {
            float w = Mathf.Max(0.2f, lm.width);
            float h = Mathf.Max(0.2f, lm.height);

            if (lm.kind != LandmarkKind.Crane || h < LandmarkScaleCore.MinDetailedHeight)
            {
                Cube(districtRoot, "Landmark_" + lm.name,
                    new Vector3(lm.localPos.x, kit.walkwayHeight + h * 0.5f, lm.localPos.z),
                    new Vector3(w, h, w), pal.building2, true);
                return;
            }

            var root = NewChild(districtRoot, "Landmark_" + lm.name);
            root.localPosition = new Vector3(lm.localPos.x, kit.walkwayHeight, lm.localPos.z);

            // The mast itself — the only piece that keeps a collider. Everything below is decoration
            // and a collider on a rung is a snag hazard the player can neither see nor climb.
            Cube(root, "Mast", new Vector3(0f, h * 0.5f, 0f), new Vector3(w, h, w), pal.building2, true);

            float face = w * 0.5f;
            float rungLen = w * 0.5f;

            // Ladder: two stringers and the rungs between them, on the +Z face.
            float ladderTop = LandmarkScaleCore.RungY(Mathf.Max(0, LandmarkScaleCore.RungCount(h) - 1));
            for (int s = -1; s <= 1; s += 2)
                Cube(root, "LadderStringer_" + (s < 0 ? "a" : "b"),
                    new Vector3(s * rungLen * 0.5f, ladderTop * 0.5f, face + LandmarkScaleCore.RungReach),
                    new Vector3(LandmarkScaleCore.RungThickness, ladderTop, LandmarkScaleCore.RungThickness),
                    pal.rail, false);

            int rungs = LandmarkScaleCore.RungCount(h);
            for (int i = 0; i < rungs; i++)
                Cube(root, "Rung_" + i,
                    new Vector3(0f, LandmarkScaleCore.RungY(i), face + LandmarkScaleCore.RungReach),
                    new Vector3(rungLen, LandmarkScaleCore.RungThickness, LandmarkScaleCore.RungThickness),
                    pal.rail, false);

            // Walkway + a rail post at each corner. A deck with nothing on it reads as a shelf; the
            // posts are what say "a person stands here".
            float wy = LandmarkScaleCore.WalkwayY(h);
            float deck = w + 1.6f;
            Cube(root, "Walkway", new Vector3(0f, wy, 0f), new Vector3(deck, 0.12f, deck), pal.catwalk, false);
            for (int i = 0; i < 4; i++)
            {
                float sx = (i < 2) ? -1f : 1f;
                float sz = (i % 2 == 0) ? -1f : 1f;
                Cube(root, "WalkwayPost_" + i,
                    new Vector3(sx * deck * 0.5f, wy + RailHeight * 0.5f, sz * deck * 0.5f),
                    new Vector3(RailThickness, RailHeight, RailThickness), pal.rail, false);
            }

            // The cab. Sized off a standing operator, which is the whole reason it is here.
            Vector3 cab = LandmarkScaleCore.CabSize(w);
            Cube(root, "Cab", new Vector3(0f, LandmarkScaleCore.CabY(h), 0f), cab, pal.metal, false);

            // A crane's jib is what makes the yard read as a WORKING yard rather than a monument, and
            // the hook hanging off it is the only object here at a height the eye can measure against
            // the deck. Reach scales with the mast so a taller crane looks like it could lift more.
            float jib = Mathf.Clamp(h * 0.55f, 4f, 12f);
            float jibY = h - 1.2f;
            Cube(root, "Jib", new Vector3(jib * 0.5f - w * 0.25f, jibY, 0f),
                new Vector3(jib, 0.5f, 0.5f), pal.building2, false);
            Cube(root, "JibTieBack", new Vector3(-jib * 0.22f, jibY, 0f),
                new Vector3(jib * 0.45f, 0.35f, 0.35f), pal.building2, false);

            // §2.3: ONE thing that moves, slowly. The rig hangs off the jib and CraneHookRuntime
            // creeps the hook up and down — the cheapest "the world is running without me" signal
            // there is, and worth more to the yard's sense of scale than five more static props.
            var rig = NewChild(root, "HookRig");
            rig.localPosition = new Vector3(jib * 0.7f, jibY, 0f);
            // staticBatch:false — CraneHookRuntime drives both of these every frame, and a
            // static-flagged moving object is baked into a combined mesh where its transform stops
            // mattering. The hook would silently stop creeping and nothing would say why.
            var cable = Cube(rig, "HookLine", Vector3.zero, new Vector3(0.08f, 1f, 0.08f), pal.rail, false, staticBatch: false);
            var hookGo = Cube(rig, "Hook", Vector3.zero, new Vector3(0.45f, 0.6f, 0.45f), pal.rail, false, staticBatch: false);
            rig.gameObject.AddComponent<CraneHookRuntime>().Init(
                hookGo.transform, cable.transform,
                CraneHookCore.DefaultMinDrop, CraneHookCore.DefaultMaxDrop, CraneHookCore.DefaultPeriod);
        }

        // No RNG or colliders. Keep the roof silhouette inside the existing footprint.
        // Window positions and facade gaps consume exactly the legacy stream.
        public static int DressRoofs(Transform district, RoofKit kit, GlobalPalette pal)
        {
            if (kit == RoofKit.Original) return 0;
            int count = 0, seen = 0;
            int original = district.childCount;
            for (int i = 0; i < original && seen < 8; i++)
            {
                var face = district.GetChild(i);
                if (!face.name.StartsWith("Facade_", System.StringComparison.Ordinal)) continue;
                seen++;
                var size = face.localScale;
                var top = face.localPosition + Vector3.up * (size.y * .5f);
                var root = NewChild(district, "Crown_" + i);
                if (root.childCount != 0) continue;
                root.localPosition = top;
                root.localRotation = Quaternion.Euler(0, size.z > size.x ? 90 : 0, 0);
                float width = Mathf.Max(size.x, size.z) * .78f;
                void Panel(string name, float x, float y, float w, float h, float depth, Color color, float tilt=0)
                {
                    var part = Cube(root, name, new Vector3(x,y,0), new Vector3(w,h,depth), color, false);
                    part.transform.localRotation = Quaternion.Euler(tilt,0,0);
                }
                switch (kit)
                {
                    case RoofKit.Solar:
                        Panel("Spine",0,.33f,.4f,.66f,.4f,pal.metal);
                        Panel("Collector",0,.68f,width,.16f,2,pal.facadeWindow,-25);
                        break;
                    case RoofKit.Foundry:
                        Panel("Stack",-.55f,1,.77f,2,.8f,pal.metal);
                        Panel("Cap",-.55f,2,.94f,.23f,.96f,pal.accent);
                        Panel("Vent",.56f,.62f,.78f,1.24f,.81f,pal.building2);
                        break;
                    case RoofKit.Garden:
                        Panel("Tray",0,.18f,width,.36f,1.7f,pal.metal);
                        Panel("Canopy",0,.6f,width*.9f,.55f,1.52f,pal.accent);
                        Panel("Crown",.33f,1,width*.48f,.37f,1.15f,pal.building2);
                        break;
                }
                count++;
            }
            return count;
        }

        // Facades line the district edges with GAPS (walkable streets pass between them).
        // Consolidate only freshly authored static facades. Keep colliders and
        // names for navigation, and consume the original RNG before this pass.
        public static bool CoversRoute(CityLayoutDefinition kit,DistrictDef district,Vector3 center,Vector3 size)
        {
            var box=new Bounds(new Vector3(center.x,0,center.z),new Vector3(size.x+1.2f,2,size.z+1.2f));
            foreach(var link in kit.connections)
            {
                if(link==null || link.tier>0) continue;
                string other=link.fromDistrictId==district.id?link.toDistrictId:
                    link.toDistrictId==district.id?link.fromDistrictId:null;
                if(other==null) continue;
                var next=FindDistrict(kit,other);
                if(next==null) continue;
                Vector3 axis=Vector3.ProjectOnPlane(next.anchor-district.anchor,Vector3.up).normalized;
                var transverse=Vector3.Cross(Vector3.up,axis);
                float padding=Mathf.Min(1.2f,link.width*.3f);
                for(int lane=-1;lane<=1;lane++)
                    if(box.IntersectRay(new Ray(transverse*(lane*padding),axis))) return true;
            }
            if(district.heroBuildings!=null) foreach(var hero in district.heroBuildings)
            {
                if(hero==null) continue;
                var door=hero.localPos+hero.doorLocalPos;
                if(box.Contains(new Vector3(door.x,0,door.z))) return true;
            }
            return false;
        }

        // End a rail only where its outside edge is still supported by the plaza.
        public static float RailInset(Vector2 bounds,Vector3 direction,float width)
        {
            float x=Mathf.Abs(direction.x),z=Mathf.Abs(direction.z);
            float half=width*.5f+.2f;
            float a=(bounds.x*.5f-z*half)/Mathf.Max(.001f,x);
            float b=(bounds.y*.5f-x*half)/Mathf.Max(.001f,z);
            return Mathf.Max(0,Mathf.Min(a,b)-.4f);
        }

        private static void QuayFronts(Transform district, GlobalPalette pal,CityLayoutDefinition kit,DistrictDef districtDef)
        {
            var vertices = new List<Vector3>();
            var tris = new List<int>[5];
            for(int k=0;k<tris.Length;k++) tris[k]=new List<int>();
            int buildings=0, panes=0;
            void Quad(int slot,Vector3 a, Vector3 b, Vector3 c, Vector3 d)
            {
                int i=vertices.Count;
                vertices.Add(a);vertices.Add(b);vertices.Add(c);vertices.Add(d);
                var t=tris[slot];
                t.Add(i);t.Add(i+1);t.Add(i+2);t.Add(i);t.Add(i+2);t.Add(i+3);
            }
            // Omit procedural filler only where it would seal a road or entry.
            var gaps=new List<Transform>();
            foreach(Transform face in district)
            {
                if(!face.name.StartsWith("Facade_",System.StringComparison.Ordinal)) continue;
                if(CoversRoute(kit,districtDef,face.localPosition,face.localScale))
                {
                    gaps.Add(face);
                    continue;
                }
                var old=face.GetComponent<MeshRenderer>();
                if(!old) continue;
                int finish=old.sharedMaterial==Mat(pal.building1)?0:1;
                var size=face.localScale;
                float h=size.y;
                bool alongX=face.name.StartsWith("Facade_X",System.StringComparison.Ordinal);
                var forward=alongX?Vector3.forward:Vector3.right;
                if(Vector3.Dot(face.localPosition,forward)>0) forward=-forward;
                var right=Vector3.Cross(Vector3.up,forward);
                Vector3 foot=face.localPosition-Vector3.up*(h*.5f);
                float w=(alongX?size.x:size.z)*.5f, d=(alongX?size.z:size.x)*.5f;
                Vector3 P(float x,float y,float z)=>foot+right*x+Vector3.up*y+forward*z;
                Vector3 Corner(int i,float y,float rim)
                {
                    float x=w+rim,z=d+rim, cut=.36f+rim*.35f;
                    switch(i%8){
                        case 0:return P(-x+cut,y,z);
                        case 1:return P(x-cut,y,z);
                        case 2:return P(x,y,z-cut);
                        case 3:return P(x,y,-z+cut);
                        case 4:return P(x-cut,y,-z);
                        case 5:return P(-x+cut,y,-z);
                        case 6:return P(-x,y,-z+cut);
                        default:return P(-x,y,z-cut);
                    }
                }
                void Course(int slot,float low,float high,float a,float b)
                {
                    for(int k=0;k<8;k++)
                        Quad(slot,Corner(k,low,a),Corner(k+1,low,a),Corner(k+1,high,b),Corner(k,high,b));
                }
                Course(2,0,.38f,.05f,0);
                Course(finish,.38f,h-.46f,0,0);
                Course(2,h-.46f,h-.24f,0,.12f);
                Course(4,h-.24f,h-.15f,.12f,.12f);
                Course(2,h-.15f,h,.12f,-.1f);
                for(int i=1;i<=5;i+=2)
                    Quad(2,Corner(0,h,-.1f),Corner(i,h,-.1f),Corner(i+1,h,-.1f),Corner(i+2,h,-.1f));
                void Panel(int slot,float x,float y,float rx,float ry,float z)
                    =>Quad(slot,P(x-rx,y-ry,z),P(x+rx,y-ry,z),P(x+rx,y+ry,z),P(x-rx,y+ry,z));
                foreach(Transform pane in face)
                {
                    if(pane.name!="Win") continue;
                    float x=Vector3.Dot(Vector3.Scale(pane.localPosition,size),right);
                    float y=(pane.localPosition.y+.5f)*h;
                    x=Mathf.Clamp(x,-w+.86f,w-.86f);
                    Panel(2,x,y,.51f,.42f,d+.012f);
                    Panel(3,x,y,.43f,.30f,d+.035f);
                    Panel(2,x,y,.03f,.30f,d+.05f);
                    Panel(4,x,y-.34f,.46f,.035f,d+.055f);
                    Object.DestroyImmediate(pane.GetComponent<MeshRenderer>());
                    Object.DestroyImmediate(pane.GetComponent<MeshFilter>());
                    panes++;
                }
                Object.DestroyImmediate(old);
                Object.DestroyImmediate(face.GetComponent<MeshFilter>());
                buildings++;
            }
            foreach(var gap in gaps) Object.DestroyImmediate(gap.gameObject);
            if(buildings==0) return;
            var result=NewChild(district,"CanalFronts");
            var mesh=new Mesh{name="Quay | "+district.name};
            if(vertices.Count>65535) mesh.indexFormat=UnityEngine.Rendering.IndexFormat.UInt32;
            mesh.SetVertices(vertices);mesh.subMeshCount=5;
            for(int i=0;i<5;i++) mesh.SetTriangles(tris[i],i);
            mesh.RecalculateNormals();
            result.gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;
            var renderer=result.gameObject.AddComponent<MeshRenderer>();
            renderer.sharedMaterials=new[]{Mat(pal.building1),Mat(pal.building2),Mat(pal.metal),Mat(pal.facadeWindow),Mat(pal.accent)};
            renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            Debug.Log("ZIPTIDE: CANAL_FRONTS "+district.name+" buildings="+buildings+" windows="+panes);
        }

        private static void BuildFacadeRing(Transform districtRoot, CityLayoutDefinition kit, DistrictDef d, GlobalPalette pal)
        {
            float halfX = d.bounds.x * 0.5f;
            float halfZ = d.bounds.y * 0.5f;
            float tierH = 4f + Mathf.Clamp(d.heightTier, 0, 3) * 3f;
            float stride = 7f;

            // Two edges along X (north/south), two along Z (east/west). Stride leaves gaps to walk through.
            EdgeFacades(districtRoot, kit, pal, tierH, -halfX + 3f, halfX - 3f, stride, isXEdge: true, edgeOffset: halfZ - 2f);
            EdgeFacades(districtRoot, kit, pal, tierH, -halfX + 3f, halfX - 3f, stride, isXEdge: true, edgeOffset: -(halfZ - 2f));
            EdgeFacades(districtRoot, kit, pal, tierH, -halfZ + 3f, halfZ - 3f, stride, isXEdge: false, edgeOffset: halfX - 2f);
            EdgeFacades(districtRoot, kit, pal, tierH, -halfZ + 3f, halfZ - 3f, stride, isXEdge: false, edgeOffset: -(halfX - 2f));
        }

        private static void EdgeFacades(Transform districtRoot, CityLayoutDefinition kit, GlobalPalette pal,
            float baseHeight, float from, float to, float stride, bool isXEdge, float edgeOffset)
        {
            int idx = 0;
            for (float t = from; t <= to; t += stride)
            {
                if (Random.value < 0.25f) continue; // gaps = walkable streets between buildings
                float h = baseHeight * (0.7f + Random.value * 0.8f);
                float w = 3.5f + Random.value * 2f;
                Color c = (idx % 2 == 0) ? pal.building1 : pal.building2;
                Vector3 pos = isXEdge
                    ? new Vector3(t, kit.walkwayHeight + h * 0.5f, edgeOffset)
                    : new Vector3(edgeOffset, kit.walkwayHeight + h * 0.5f, t);
                var b = Cube(districtRoot, "Facade_" + (isXEdge ? "X" : "Z") + "_" + idx,
                    pos, new Vector3(isXEdge ? w : 3f, h, isXEdge ? 3f : w), c, true);
                AddFakeDepthWindows(b, pal, isXEdge);
                idx++;
            }
        }

        // Inset dark emissive-ish cubes give cheap fake interior depth on facades.
        private static void AddFakeDepthWindows(GameObject building, GlobalPalette pal, bool isXEdge)
        {
            Vector3 s = building.transform.localScale;
            int cols = Mathf.Max(1, Mathf.FloorToInt((isXEdge ? s.x : s.z) / 1.4f));
            int rows = Mathf.Max(1, Mathf.FloorToInt(s.y / 1.6f));
            float faceZ = isXEdge ? (-(s.z * 0.5f) - WindowInset) : 0f;
            float faceX = isXEdge ? 0f : (-(s.x * 0.5f) - WindowInset);
            for (int r = 0; r < rows; r++)
            {
                for (int c = 0; c < cols; c++)
                {
                    if (Random.value < 0.35f) continue;
                    float u = ((c + 0.5f) / cols - 0.5f) * (isXEdge ? s.x : s.z) * 0.9f;
                    float vy = ((r + 0.5f) / rows - 0.5f) * s.y * 0.85f;
                    // Window is a child; convert to LOCAL scale (parent is scaled, so divide).
                    var w = GameObject.CreatePrimitive(PrimitiveType.Cube);
                    w.name = "Win";
                    w.transform.SetParent(building.transform, false);
                    var col = w.GetComponent<Collider>();
                    if (col != null) Object.DestroyImmediate(col);
                    Vector3 worldWin = isXEdge ? new Vector3(0.9f, 0.7f, 0.12f) : new Vector3(0.12f, 0.7f, 0.9f);
                    w.transform.localScale = new Vector3(worldWin.x / s.x, worldWin.y / s.y, worldWin.z / s.z);
                    w.transform.localPosition = isXEdge
                        ? new Vector3(u / s.x, vy / s.y, faceZ / s.z)
                        : new Vector3(faceX / s.x, vy / s.y, u / s.z);
                    var rend = w.GetComponent<Renderer>();
                    if (rend != null) { rend.sharedMaterial = Mat(pal.facadeWindow); rend.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; }
                }
            }
        }

        // ── Hero (enterable) buildings ───────────────────────────────────────
        private static void BuildHeroBuilding(Transform districtRoot, CityLayoutDefinition kit, DistrictDef d, HeroBuildingDef hb, GlobalPalette pal)
        {
            var hbRoot = NewChild(districtRoot, "Hero_" + hb.id);
            hbRoot.localPosition = new Vector3(hb.localPos.x, kit.walkwayHeight, hb.localPos.z);

            float w = hb.footprint.x, depth = hb.footprint.y, h = hb.height, wall = 0.3f;
            Color shell = pal.building1;

            // Floor + ceiling.
            Cube(hbRoot, hb.id + "_Floor", new Vector3(0f, 0.05f, 0f), new Vector3(w, 0.1f, depth), pal.concrete, true);
            Cube(hbRoot, hb.id + "_Ceiling", new Vector3(0f, h, 0f), new Vector3(w, wall, depth), shell, true);

            // Four walls, with a door GAP on the wall nearest doorLocalPos.
            bool doorOnZNeg = Mathf.Abs(hb.doorLocalPos.z) >= Mathf.Abs(hb.doorLocalPos.x) && hb.doorLocalPos.z < 0f;
            bool doorOnZPos = Mathf.Abs(hb.doorLocalPos.z) >= Mathf.Abs(hb.doorLocalPos.x) && hb.doorLocalPos.z > 0f;
            bool doorOnXNeg = Mathf.Abs(hb.doorLocalPos.x) > Mathf.Abs(hb.doorLocalPos.z) && hb.doorLocalPos.x < 0f;
            bool doorOnXPos = Mathf.Abs(hb.doorLocalPos.x) > Mathf.Abs(hb.doorLocalPos.z) && hb.doorLocalPos.x > 0f;

            BuildWallWithMaybeGap(hbRoot, hb.id + "_Wall_Zn", new Vector3(0f, h * 0.5f, -depth * 0.5f), new Vector3(w, h, wall), shell, doorOnZNeg, true);
            BuildWallWithMaybeGap(hbRoot, hb.id + "_Wall_Zp", new Vector3(0f, h * 0.5f, depth * 0.5f), new Vector3(w, h, wall), shell, doorOnZPos, true);
            BuildWallWithMaybeGap(hbRoot, hb.id + "_Wall_Xn", new Vector3(-w * 0.5f, h * 0.5f, 0f), new Vector3(wall, h, depth), shell, doorOnXNeg, false);
            BuildWallWithMaybeGap(hbRoot, hb.id + "_Wall_Xp", new Vector3(w * 0.5f, h * 0.5f, 0f), new Vector3(wall, h, depth), shell, doorOnXPos, false);

            // Interior marker (named) for jobs/spawns; pure transform.
            if (!string.IsNullOrEmpty(hb.interiorMarkerId))
            {
                var marker = new GameObject("Marker_" + hb.interiorMarkerId);
                marker.transform.SetParent(hbRoot, false);
                marker.transform.localPosition = new Vector3(0f, 0.2f, 0f);
            }

            // A simple interior interactable plinth for JobGiver/Mission kinds.
            if (hb.interior != InteriorKind.Empty)
            {
                Cube(hbRoot, hb.id + "_Interactable",
                    new Vector3(0f, 0.6f, depth * 0.25f), new Vector3(1f, 1.2f, 1f), pal.accent, true);
            }

            FurnishHeroInterior(hbRoot, kit, hb, w, depth);
        }

        /// <summary>
        /// Put something in the room. Until now every enterable building in the city was a floor, a
        /// ceiling, four walls, a door gap and ONE accent cube — including Dispatch, where the player
        /// accepts the contract that is the whole first level.
        ///
        /// `RoomFurnishCore` and `InteriorFurnisher` (16 furniture kinds, clearance maths, tested)
        /// already existed; they were reachable only through BuildingBuilder's lot-generated tenements,
        /// and ToxicCity generates no lot buildings at all. This is the missing call, not new
        /// machinery — the tier decides how much of it a building deserves.
        /// </summary>
        private static void FurnishHeroInterior(
            Transform hbRoot, CityLayoutDefinition kit, HeroBuildingDef hb, float width, float depth)
        {
            var footprint = new Vector2(width, depth);
            float area = InteriorTierCore.AreaOf(footprint);

            // A hero building with an interior kind IS the route — that outranks any budget. A
            // contract you cannot walk into is a broken level (MISS_LEDGER #21's whole lesson).
            bool servesRoute = hb.interior != InteriorKind.Empty;
            InteriorTier tier = InteriorTierCore.Evaluate(area, servesRoute, vestibulesAlreadySpent: 0);
            if (tier == InteriorTier.Facade)
            {
                Debug.Log("ZIPTIDE: INTERIOR_TIER id=" + hb.id + " tier=Facade area="
                    + area.ToString("F1") + " cause=too_small_to_stand_in");
                return;
            }

            Rect floor = InteriorTierCore.UsableFloor(footprint);
            int seed = kit.seed ^ (hb.id != null ? hb.id.GetHashCode() : 0);

            // Vestibules are ONE room by construction; only a Full interior large enough to be worth
            // it gets cut into rooms. Partitioning a small room produces corridors nobody can walk.
            InteriorPlan plan;
            if (tier == InteriorTier.Full && InteriorTierCore.ShouldPartition(area))
            {
                plan = RoomPartitioner.Partition(floor, corridorWidth: 1.2f, minRoomArea: 9f,
                    maxAspect: 2.4f, seed: seed);
            }
            else
            {
                plan = new InteriorPlan
                {
                    Rooms = new List<Rect> { floor },
                    Corridors = new List<Rect>(),
                };
            }

            // The entry is the door, so role assignment puts the foyer where the player walks in and
            // the private rooms deepest — the furnish core already knows how to read that.
            var entry = new Vector2(hb.doorLocalPos.x, hb.doorLocalPos.z);

            BuildingStyleDefinition style = ResolveInteriorStyle(kit);
            Transform[] rooms = InteriorFurnisher.Furnish(hbRoot, plan, entry, style, seed);

            Debug.Log("ZIPTIDE: INTERIOR_TIER id=" + hb.id + " tier=" + tier
                + " area=" + area.ToString("F1") + " rooms=" + (rooms != null ? rooms.Length : 0)
                + " partitioned=" + (plan.Corridors.Count > 0));
        }

        /// <summary>
        /// The style the furnisher draws with. NEVER returns null.
        ///
        /// That guarantee is load-bearing, not defensive: `InteriorFurnisher` reads `style.trimColor`
        /// unconditionally, so a missing asset does not degrade to plain furniture — it throws inside
        /// the bake and takes the whole scene patch down with it. The first version of this method
        /// looked up the wrong folder and returned null with only a warning, and the comment claimed
        /// a fallback the code did not implement. CI caught it; the guarantee is now real.
        /// </summary>
        private static BuildingStyleDefinition ResolveInteriorStyle(CityLayoutDefinition kit)
        {
            const string stylePath = "Assets/Ziptide/Resources/BuildingStyles/toxic_tenement.asset";
            var style = AssetDatabase.LoadAssetAtPath<BuildingStyleDefinition>(stylePath);
            if (style != null) return style;

            Debug.LogWarning("ZIPTIDE: INTERIOR_STYLE_MISSING path=" + stylePath
                + " — furnishing with an in-memory default so the bake still completes");
            return ScriptableObject.CreateInstance<BuildingStyleDefinition>();
        }

        private static void BuildWallWithMaybeGap(Transform parent, string name, Vector3 center, Vector3 size, Color color, bool gap, bool gapAlongX)
        {
            if (!gap)
            {
                Cube(parent, name, center, size, color, true);
                return;
            }
            // Split the wall into two panels leaving a ~1.4m doorway in the middle.
            float doorW = 1.4f;
            if (gapAlongX)
            {
                float side = (size.x - doorW) * 0.5f;
                Cube(parent, name + "_a", center + new Vector3(-(doorW * 0.5f + side * 0.5f), 0f, 0f), new Vector3(side, size.y, size.z), color, true);
                Cube(parent, name + "_b", center + new Vector3((doorW * 0.5f + side * 0.5f), 0f, 0f), new Vector3(side, size.y, size.z), color, true);
            }
            else
            {
                float side = (size.z - doorW) * 0.5f;
                Cube(parent, name + "_a", center + new Vector3(0f, 0f, -(doorW * 0.5f + side * 0.5f)), new Vector3(size.x, size.y, side), color, true);
                Cube(parent, name + "_b", center + new Vector3(0f, 0f, (doorW * 0.5f + side * 0.5f)), new Vector3(size.x, size.y, side), color, true);
            }
        }

        private static void ScatterProps(Transform districtRoot, CityLayoutDefinition kit, PropPatchDef p, GlobalPalette pal)
        {
            var patchRoot = NewChild(districtRoot, "Props_" + p.kind);
            int n = Mathf.RoundToInt(p.size.x * p.size.y * p.density * 0.05f);
            for (int i = 0; i < n; i++)
            {
                float x = p.center.x + (Random.value - 0.5f) * p.size.x;
                float z = p.center.z + (Random.value - 0.5f) * p.size.y;
                float s = 0.6f + Random.value * 0.8f;
                Cube(patchRoot, p.kind + "_" + i, new Vector3(x, kit.walkwayHeight + s * 0.5f, z), new Vector3(s, s, s), pal.rail, true);
            }
        }

        // ── Connections (streets / walkways / bridges / ramps) ───────────────
        private static void BuildConnection(Transform root, CityLayoutDefinition kit, ConnectionDef c)
        {
            var from = FindDistrict(kit, c.fromDistrictId);
            var to = FindDistrict(kit, c.toDistrictId);
            if (from == null || to == null) return;

            var connRoot = root.Find("Connections") ?? NewChild(root, "Connections");
            Vector3 a = from.anchor;
            Vector3 b = to.anchor;
            float y = kit.walkwayHeight + (c.tier > 0 ? TierStep : 0f);

            Vector3 mid = (a + b) * 0.5f; mid.y = y - SlabThickness * 0.5f;
            Vector3 delta = b - a; delta.y = 0f;
            float length = delta.magnitude;
            float angle = Mathf.Atan2(delta.x, delta.z) * Mathf.Rad2Deg;

            string name = c.kind + "_" + c.fromDistrictId + "_" + c.toDistrictId;
            // Terminate the southern road at the foot of the raised ring crossing.
            var ring = kit.rings;
            if (name == "GroundStreet_Shipyard_Dispatch" && kit.sceneName == ZiptideConstants.SceneToxicCity &&
                ring != null && ring.enabled && ring.buildCanalRing && ring.causewayCount == 4 &&
                Mathf.Abs(ring.canalRingRadius - 74f) < .01f && Mathf.Abs(ring.canalWidth - 9f) < .01f &&
                Mathf.Abs(a.x) < .01f && Mathf.Abs(b.x) < .01f && a.z < -89 && b.z >= -59)
            {
                length = -89f - a.z;
                mid.z = a.z + length * .5f;
            }
            var slab = Cube(connRoot, name, Vector3.zero, new Vector3(c.width, SlabThickness, length), kit.palette.catwalk, true);
            slab.transform.SetParent(connRoot, true);
            slab.transform.position = root.TransformPoint(mid);
            slab.transform.rotation = Quaternion.Euler(0f, angle, 0f);

            // Railings on elevated/over-canal walkways and bridges (the catwalk-fall fix).
            if (c.kind == ConnectionKind.ElevatedWalkway || c.kind == ConnectionKind.Bridge || c.tier > 0)
            {
                bool plaza=kit.sceneName==ZiptideConstants.SceneToxicCity && c.tier==0 &&
                    Mathf.Abs(from.anchor.y-to.anchor.y)<.01f;
                float start=plaza?RailInset(from.bounds,delta.normalized,c.width):0;
                float end=plaza?RailInset(to.bounds,delta.normalized,c.width):0;
                if(length>start+end)
                    AddRailings(slab,c.width,length-start-end,kit.palette.rail,(start-end)*.5f);
            }
        }

        private static void AddRailings(GameObject slab, float width, float length, Color color,float offset=0)
        {
            for (int side = -1; side <= 1; side += 2)
            {
                var rail = GameObject.CreatePrimitive(PrimitiveType.Cube);
                rail.name = "Railing_" + (side < 0 ? "L" : "R");
                rail.transform.SetParent(slab.transform, false);
                // Convert to local scale (parent slab is scaled).
                Vector3 ps = slab.transform.localScale;
                rail.transform.localScale = new Vector3(RailThickness / ps.x, RailHeight / ps.y, length / ps.z);
                rail.transform.localPosition = new Vector3(side * (width * 0.5f) / ps.x, (SlabThickness * 0.5f + RailHeight * 0.5f) / ps.y, offset/ps.z);
                var r = rail.GetComponent<Renderer>();
                if (r != null) { r.sharedMaterial = Mat(color); r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; }
            }
        }

        // ── Shipyard (static ship + berth) ───────────────────────────────────
        private static void BuildShipyard(Transform root, CityLayoutDefinition kit)
        {
            var s = kit.shipyard;
            if (s == null || !s.enabled) return;
            var yardRoot = NewChild(root, "Shipyard");
            yardRoot.localPosition = s.berthCenter;

            // Berth deck (walkable).
            Cube(yardRoot, "BerthDeck", new Vector3(0f, kit.walkwayHeight - SlabThickness * 0.5f, 0f),
                new Vector3(s.berthSize.x, SlabThickness, s.berthSize.y), kit.palette.metal, true);

            // Static ship (blue-collar salvage rig) — walkable-proof, not flyable. P4a: the hull is a
            // real ~19-part silhouette now (ShipHullBuilder), same bounding box, so the boarding
            // station's deck/panel offsets below are unchanged.
            var ship = NewChild(yardRoot, "Ship_Static_Placeholder");
            ship.localPosition = new Vector3(s.shipLocalPos.x, kit.walkwayHeight + s.shipLocalPos.y, s.shipLocalPos.z);
            ship.localRotation = Quaternion.Euler(0f, s.shipRotationY, 0f);
            ShipHullBuilder.Build(ship, s.shipSize, kit.palette);

            var scrapperPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(
                Ziptide.Editor.Art.ScrapperPrefabBuilder.PrefabPath);
            if (W000FullHullBerth.Active(kit))
                W000FullHullBerth.BuildHull(ship);
            else if (scrapperPrefab != null)
            {
                foreach (Renderer primR in ship.GetComponentsInChildren<Renderer>(true))
                    primR.enabled = false;
                // The replacement hull owns collision too. The berth is a sibling, not a child.
                foreach (Collider oldHull in ship.GetComponentsInChildren<Collider>(true))
                    oldHull.enabled = false;
                var slv = (GameObject)PrefabUtility.InstantiatePrefab(scrapperPrefab);
                slv.name = "SLV01_Scrapper";
                slv.transform.SetParent(ship, false);
                slv.transform.localPosition = Vector3.zero;
            }

            // PUNCH IT — the two berths whose launch is a STORY BEAT rather than a boarding station.
            //
            // W000: the tutorial's final beat. The launch is the outbound salvage leg with the gate
            // suppressed; the Ziptide is reserved for the key transit (FIRST_HOUR_DIRECTORS_CUT §5).
            //
            // ⚖ ToxicCity: the berth the first hour ENDS at (Terry, 2026-07-29 — the join happens
            // back at the berth after the drive). Until now only W000's ship carried a socket, so
            // the minute-45 beat had nowhere to happen at all. Here the launch is gated on the KEY
            // instead of a coupler: no machine to repair, and no route until the artifact gives the
            // ship one.
            //
            // BOTH are authored gate-SUPPRESSED. Only KeySocketRuntime may ever hand the gate back
            // (ArtifactThreadTests pins that invariant), and it does so at the moment the key is
            // seated — which is the whole point of the beat.
            if (kit.sceneName == "W000_DriftIn")
            {
                // The AUTHOR owns the route, not the .unity file — a regenerated world always ships
                // the current one rather than whatever string was serialized months ago.
                var castOff = ship.GetComponent<ShipCastOffRuntime>()
                    ?? ship.gameObject.AddComponent<ShipCastOffRuntime>();
                castOff.Configure(ZiptideConstants.SceneSpaceLane, suppressGate: true);
                AddKeySocketAndBeacon(ship);
            }
            else if (kit.sceneName == ZiptideConstants.SceneToxicCity)
            {
                var castOff = ship.GetComponent<ShipCastOffRuntime>()
                    ?? ship.gameObject.AddComponent<ShipCastOffRuntime>();
                castOff.Configure(ZiptideConstants.SceneW002, suppressGate: true);
                castOff.ConfigureKeyGate(required: true, machineId: "");
                AddKeySocketAndBeacon(ship);
            }

            AddBoardingStation(ship, kit, s);
            return;
        }

        /// <summary>
        /// THE KEY SOCKET on the hull beside the cast-off console — dark through the whole first
        /// act, then lit by an object the player found, joined and seated with their own hands —
        /// plus the beacon thread that hangs between the joined key and this socket, so "follow the
        /// beacon back to your berth" is something you can SEE rather than something you're told.
        /// </summary>
        private static void AddKeySocketAndBeacon(Transform ship)
        {
            var socket = ship.GetComponent<KeySocketRuntime>()
                ?? ship.gameObject.AddComponent<KeySocketRuntime>();
            socket.Configure(ArtifactJoinRuntime.KeyItemId, ZiptideConstants.SceneW002);
            ship.gameObject.AddComponent<BeaconThreadRuntime>();
        }

        private static void AddBoardingStation(Transform ship, CityLayoutDefinition kit, ShipyardBerthDef s)
        {
            // S1 (GAME_PLAN M4 / SHIPS.md): the berthed ship is BOARDABLE — a travel station wearing a
            // ship costume. Destinations = every authored world pack whose scene ships in the build
            // (skip Exit return-packs and this world's own pack); story-gating happens at runtime.
            var station = ship.gameObject.AddComponent<ShipBoardingStation>();
            if (W000FullHullBerth.Active(kit))
            {
                station.Configure(CollectDestinationPacks(kit.sceneName), W000FullHullBerth.CockpitLocal, W000FullHullBerth.DoorLocal);
                station.ConfigureRooms(W000FullHullBerth.QuartersOffset, W000FullHullBerth.HangarOffset);
                return;
            }
            bool hasSlv01 = ship.Find("SLV01_Scrapper") != null;
            Vector3 cockpitPos = hasSlv01
                ? new Vector3(0f, 2.52f, 3.45f)
                : new Vector3(0f, s.shipSize.y * 0.75f, s.shipSize.z * 0.25f);   // cockpit deck on the hull top
            station.Configure(CollectDestinationPacks(kit.sceneName),
                cockpitPos,
                new Vector3(-s.shipSize.x * 0.5f - 1.2f, 0.2f, 0f));           // boarding panel by the door side
        }

        private static List<WorldPackDefinition> CollectDestinationPacks(string currentSceneName)
        {
            var packs = new List<WorldPackDefinition>();
            var enabledScenes = new HashSet<string>();
            foreach (var sc in EditorBuildSettings.scenes)
                if (sc.enabled && !string.IsNullOrEmpty(sc.path))
                    enabledScenes.Add(System.IO.Path.GetFileNameWithoutExtension(sc.path));

            foreach (var guid in AssetDatabase.FindAssets("t:WorldPackDefinition",
                         new[] { "Assets/Ziptide/Content/Worlds/Packs" }))
            {
                var pack = AssetDatabase.LoadAssetAtPath<WorldPackDefinition>(AssetDatabase.GUIDToAssetPath(guid));
                if (pack == null || string.IsNullOrEmpty(pack.sceneName)) continue;
                if (pack.name.Contains("Exit")) continue;                 // return-packs aren't destinations
                if (pack.sceneName == currentSceneName) continue;         // not the world we're parked in
                if (!enabledScenes.Contains(pack.sceneName)) continue;    // only scenes that actually ship
                packs.Add(pack);
            }
            packs.Sort((a, b) => string.CompareOrdinal(a.packId, b.packId));
            return packs;
        }

        // ── Creatures (GAME_PLAN M3 — archetype behavior attached by data) ───
        private static void BuildCreatureZones(Transform root, CityLayoutDefinition kit)
        {
            if (kit.creatureZones == null || kit.creatureZones.Count == 0) return;
            var creatureRoot = NewChild(root, "Creatures");
            foreach (var z in kit.creatureZones)
            {
                if (z == null) continue;
                for (int i = 0; i < z.count; i++)
                {
                    float a = (i / (float)Mathf.Max(1, z.count)) * Mathf.PI * 2f;
                    var pos = new Vector3(
                        z.center.x + Mathf.Cos(a) * z.radius,
                        kit.walkwayHeight + 0.5f,
                        z.center.z + Mathf.Sin(a) * z.radius);
                    MakeCreature(creatureRoot, z.id + "_" + i, pos, z.creatureId, z.respawnDelay);
                }
            }
        }

        // Internal: WorldPoiBuilder stages CombatCamp encounters through the same creature factory.
        internal static void MakeCreature(Transform parent, string name, Vector3 pos, string creatureId, float respawnDelay)
        {
            if (creatureId == "spike_stalker")
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(
                    "Assets/Ziptide/Resources/Enemies/SpikeStalker_Bot.prefab");
                var spike = (GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(prefab, parent);
                spike.name = name;
                spike.transform.position = pos;
                var runtime = spike.GetComponent<CreatureRuntime>();
                runtime.respawnDelay = respawnDelay;
                UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(runtime);
                return;
            }

            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.position = pos;

            var rt = go.AddComponent<CreatureRuntime>();
            rt.creatureId = creatureId;
            rt.respawnDelay = respawnDelay;

            // Behavior by data: special ids get explicit cases; else the definition's archetype.
            switch (creatureId)
            {
                case "warden": go.AddComponent<WardenBehavior>(); return;
                case "witness_mite": go.AddComponent<WitnessMiteBehavior>(); return;
                case "light_grazer": go.AddComponent<LightGrazerBehavior>(); return;
                case "tether_swarm": go.AddComponent<TetherSwarmBehavior>(); return;
                case "husk_molter": go.AddComponent<HuskMolterBehavior>(); return;
                case "tox_canal_stalker_01": go.AddComponent<CanalStalkerBehavior>(); return;
            }
            var def = AssetDatabase.LoadAssetAtPath<CreatureDefinition>(
                "Assets/Ziptide/Resources/Enemies/" + creatureId + ".asset");
            var archetype = def != null ? def.archetype : CreatureArchetype.Swarmer;
            switch (archetype)
            {
                case CreatureArchetype.Bruiser:
                    go.AddComponent<BruiserBehavior>();
                    break;
                case CreatureArchetype.WallCrawler:
                    go.AddComponent<WallCrawlerBehavior>();
                    break;
                case CreatureArchetype.Flyer:
                    go.AddComponent<FlyerBehavior>();
                    break;
                default:
                    go.AddComponent<SwarmerBehavior>();
                    break;
            }
        }

        // ── Hazards (biome mechanics — GAME_PLAN M2) ─────────────────────────
        private static void BuildHazardZones(Transform root, CityLayoutDefinition kit)
        {
            if (kit.hazards == null || kit.hazards.Count == 0) return;
            var hazardRoot = NewChild(root, "Hazards");
            foreach (var h in kit.hazards)
            {
                if (h == null) continue;
                var go = new GameObject("Hazard_" + h.id);
                go.transform.SetParent(hazardRoot, false);
                go.transform.position = new Vector3(h.center.x, kit.walkwayHeight, h.center.z);
                go.AddComponent<HazardZoneRuntime>().Init(h);
            }
        }

        // ── Drones (passive here; combat wired in MakeDrone) ─────────────────
        private static void BuildDroneZones(Transform root, CityLayoutDefinition kit)
        {
            if (kit.droneZones == null || kit.droneZones.Count == 0) return;
            var droneRoot = NewChild(root, "Drones");
            foreach (var z in kit.droneZones)
            {
                if (z == null) continue;
                for (int i = 0; i < z.count; i++)
                {
                    float a = (i / (float)Mathf.Max(1, z.count)) * Mathf.PI * 2f;
                    var pos = new Vector3(
                        z.center.x + Mathf.Cos(a) * z.radius,
                        kit.walkwayHeight + 3f + Random.value * 1.5f,
                        z.center.z + Mathf.Sin(a) * z.radius);
                    MakeDrone(droneRoot, z.id + "_" + i, pos, z.respawnDelay, z.combat, z.variantId);
                }
            }
        }

        private static void MakeDrone(Transform parent, string name, Vector3 pos, float respawnDelay, bool combat, string variantId)
        {
            var drone = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            drone.name = name;
            drone.transform.SetParent(parent, false);
            drone.transform.position = pos;
            drone.transform.localScale = new Vector3(0.4f, 0.2f, 0.4f);
            var dr = drone.AddComponent<DroneRuntime>();
            dr.respawnDelay = respawnDelay;

            if (combat)
            {
                var cb = drone.AddComponent<DroneCombatBehavior>();
                if (!string.IsNullOrEmpty(variantId))
                {
                    var prof = Resources.Load<Ziptide.Content.DroneCombatProfile>("Enemies/" + variantId);
                    if (prof != null) cb.profile = prof;
                }
            }
        }

        // ── Small helpers ────────────────────────────────────────────────────
        private static Transform NewChild(Transform parent, string name)
        {
            var existing = parent.Find(name);
            if (existing != null) return existing;
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            return go.transform;
        }

        private static DistrictDef FindDistrict(CityLayoutDefinition kit, string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            foreach (var d in kit.districts)
                if (d != null && d.id == id) return d;
            return null;
        }
    }
}
#endif
