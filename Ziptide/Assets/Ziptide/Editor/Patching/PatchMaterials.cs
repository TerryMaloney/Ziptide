#if UNITY_EDITOR
using System.Collections.Generic;
using UnityEngine;
using System.Linq;

namespace Ziptide.Editor.Patching
{
    /// <summary>
    /// ONE MATERIAL PER LOOK, FOR THE WHOLE BAKE.
    ///
    /// ToxicCity audits at 333 unique materials against a hard cap of 60, and the cause is not content.
    /// Every patcher that paints a cube used to own a private cache — or no cache at all — so the same
    /// worn grey authored in four files was four materials, and two authors created a fresh one for
    /// every single object they painted (nineteen lanterns × three parts = 57 materials for two
    /// colours; five berth pads = another thirty-odd for four).
    ///
    /// This is the shared cache. It is keyed on what actually makes two materials different at draw
    /// time — the colour and the emission — so anything that looks the same IS the same instance, and
    /// the renderer count can then collapse into static batches instead of standing as separate draws.
    ///
    /// Nearby flat colours share a ZPAL swatch. Outliers retain their original values.
    ///
    /// Call <see cref="Reset"/> at the top of a bake. Materials created here are scene-embedded (no
    /// AssetDatabase entry), so an instance must never be carried from one scene into the next.
    /// </summary>
    public static class PatchMaterials
    {
        private readonly struct Key : System.IEquatable<Key>
        {
            private readonly Color _color;
            private readonly float _emission;

            public Key(Color color, float emission) { _color = color; _emission = emission; }

            public bool Equals(Key other) => _color == other._color && _emission == other._emission;
            public override bool Equals(object obj) => obj is Key k && Equals(k);
            public override int GetHashCode() => _color.GetHashCode() ^ _emission.GetHashCode();
        }

        private static readonly Dictionary<Key, Material> _cache = new Dictionary<Key, Material>();

        /// <summary>How many distinct looks this bake has asked for. The number the budget cares about.</summary>
        public static int Count => _cache.Count + _panes.Count;

        /// <summary>Drop everything. MUST run per scene — these materials live inside the scene file.</summary>
        public static void Reset()
        {
            _cache.Clear();
            _panes.Clear();
        }

        private static readonly Dictionary<Color, Material> _panes = new Dictionary<Color, Material>();

        /// <summary>
        /// Interior-mapped window glass (BUILDING_INTERIORS Tier A), one instance per tint per bake.
        /// Building kits used to make one per window, so a styled district carried hundreds of copies.
        /// Null when the shader is not in the project, so callers fall back to <see cref="Get(Color)"/>.
        /// </summary>
        public static Material InteriorPane(Color tint)
        {
            if (_panes.TryGetValue(tint, out var cached) && cached != null) return cached;
            var shader = Shader.Find("Ziptide/InteriorMapping");
            if (shader == null) return null;
            var m = new Material(shader) { name = "Pane_" + ColorUtility.ToHtmlStringRGB(tint) };
            m.SetColor("_GlassTint", tint);
            _panes[tint] = m;
            return m;
        }

        /// <summary>An opaque unlit-shaded colour.</summary>
        public static Material Get(Color color) => Get(color, 0f);

        /// <summary>
        /// A colour, optionally emissive. <paramref name="emission"/> is the multiplier applied to the
        /// colour for `_EmissionColor`; 0 means no emission. It is part of the key because a glowing
        /// amber globe and a painted amber post are genuinely two different draws.
        /// </summary>
        public static Material Get(Color color, float emission)
        {
            var request = new Key(color, emission);
            if (_cache.TryGetValue(request, out var hit) && hit != null) return hit;
            var lab = Lab(color);
            float best = float.PositiveInfinity;
            Swatch nearest = default;
            foreach (var cell in Palette)
            {
                if (Kind(color, emission) != Kind(cell.color, cell.glow)) continue;
                float distance = (cell.lab - lab).sqrMagnitude;
                if (distance >= best) continue;
                nearest = cell;
                best = distance;
            }
            if (best <= 4.5f * 4.5f)
                return _cache[request] = CreateOrReuse(nearest.color, nearest.glow);
            Debug.Log("ZIPTIDE: ZPAL_MISS color=" + ColorUtility.ToHtmlStringRGB(color));
            return CreateOrReuse(color, emission);
        }

        private static int Kind(Color c, float glow) => glow > 0 ? 2 : c.a < 1 ? 1 : 0;

        // CIE76 uses Euclidean distance in D65 Lab, starting with authored sRGB.
        private static Vector3 Lab(Color c)
        {
            float Linear(float v) => v <= .04045f ? v / 12.92f : Mathf.Pow((v + .055f) / 1.055f, 2.4f);
            float F(float v) => v > .00885645f ? Mathf.Pow(v, 1f / 3f) : 7.787037f * v + 16f / 116f;
            float r = Linear(c.r), g = Linear(c.g), b = Linear(c.b);
            float x = F((.4124564f*r + .3575761f*g + .1804375f*b) / .95047f);
            float y = F(.2126729f*r + .7151522f*g + .072175f*b);
            float z = F((.0193339f*r + .119192f*g + .9503041f*b) / 1.08883f);
            return new Vector3(116*y - 16, 500*(x-y), 200*(y-z));
        }

        private readonly struct Swatch
        {
            public readonly Color color;
            public readonly Vector3 lab;
            public readonly float glow;
            public Swatch(int rgb, float alpha, float emission)
            {
                color = new Color((rgb >> 16)/255f, ((rgb >> 8)&255)/255f, (rgb&255)/255f, alpha);
                lab = Lab(color);
                glow = emission;
            }
        }

        // MaterialConsolidation/v01/export/ZPAL_cells.json, lit cells only.
        // Reserved glow cells without a specified intensity use the atlas maximum.
        private static readonly Swatch[] Palette = {
            new Swatch(0x28C8DC, 1.0f, 0f),
            new Swatch(0xE0A82E, 1.0f, 0f),
            new Swatch(0x5EE0A0, 1.0f, 0f),
            new Swatch(0xF0A020, 1.0f, 0f),
            new Swatch(0xE8502E, 1.0f, 0f),
            new Swatch(0xD8DEE4, 1.0f, 0f),
            new Swatch(0x73472E, 1.0f, 0f),
            new Swatch(0x4C4A45, 1.0f, 0f),
            new Swatch(0x57595E, 1.0f, 0f),
            new Swatch(0x474C54, 1.0f, 0f),
            new Swatch(0x94B8AD, 1.0f, 0f),
            new Swatch(0x292B33, 1.0f, 0f),
            new Swatch(0x523B26, 1.0f, 0f),
            new Swatch(0x3D424C, 1.0f, 0f),
            new Swatch(0x735438, 1.0f, 0f),
            new Swatch(0x38731F, 1.0f, 0f),
            new Swatch(0xF08D14, 1.0f, 0f),
            new Swatch(0x6B737A, 1.0f, 0f),
            new Swatch(0x66666B, 1.0f, 0f),
            new Swatch(0xE6BF1A, 1.0f, 0f),
            new Swatch(0x141F24, 1.0f, 0f),
            new Swatch(0x615C54, 1.0f, 0f),
            new Swatch(0x3D3B38, 1.0f, 0f),
            new Swatch(0x806173, 1.0f, 0f),
            new Swatch(0xF29E33, 1.0f, 0f),
            new Swatch(0x736B5C, 1.0f, 0f),
            new Swatch(0xFFDE9E, 1.0f, 0f),
            new Swatch(0x5C7A6B, 1.0f, 0f),
            new Swatch(0x9E6B47, 1.0f, 0f),
            new Swatch(0x8C8570, 1.0f, 0f),
            new Swatch(0x594A42, 1.0f, 0f),
            new Swatch(0xFFB852, 1.0f, 0f),
            new Swatch(0x1D3C10, 1.0f, 0f),
            new Swatch(0x8C6B1F, 1.0f, 0f),
            new Swatch(0xAD6BEB, 1.0f, 0f),
            new Swatch(0x815716, 1.0f, 0f),
            new Swatch(0x614C38, 1.0f, 0f),
            new Swatch(0xCA9FF2, 1.0f, 0f),
            new Swatch(0x8C7359, 1.0f, 0f),
            new Swatch(0x575247, 1.0f, 0f),
            new Swatch(0xF2C074, 1.0f, 0f),
            new Swatch(0x706E66, 1.0f, 0f),
            new Swatch(0x5F3B81, 1.0f, 0f),
            new Swatch(0x796755, 1.0f, 0f),
            new Swatch(0x7A5C33, 1.0f, 0f),
            new Swatch(0x8C8052, 1.0f, 0f),
            new Swatch(0x28C8DC, 1.0f, 1.9f),
            new Swatch(0xE0A82E, 1.0f, 1.9f),
            new Swatch(0x5EE0A0, 1.0f, 1.9f),
            new Swatch(0xF0A020, 1.0f, 1.9f),
            new Swatch(0xE8502E, 1.0f, 1.9f),
            new Swatch(0xFFB852, 1.0f, 1.8f),
            new Swatch(0xF1BC30, 1.0f, 1.276f),
            new Swatch(0x38731F, 1.0f, 0.855f),
            new Swatch(0xE6BF1A, 1.0f, 1.71f),
            new Swatch(0xEBF2FF, 1.0f, 1.8f),
            new Swatch(0xFF3D2E, 1.0f, 1.8f),
            new Swatch(0xB29B6F, 0.7f, 0f),
        };

        public static void CheckPalette()
        {
            if (!Application.isBatchMode) throw new System.InvalidOperationException();
            var scene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene("Assets/Ziptide/Scenes/ToxicCity.unity");
            int Count() => scene.GetRootGameObjects().SelectMany(go => go.GetComponentsInChildren<Renderer>(true))
                .SelectMany(renderer => renderer.sharedMaterials).Where(m => m != null).Distinct().Count();
            int Renderers() => scene.GetRootGameObjects().Sum(go => go.GetComponentsInChildren<Renderer>(true).Length);
            int before = Count(), initialRenderers = Renderers();
            Reset();
            Color cyan = new Color32(40,200,220,255);
            if (Get(cyan) != Get(new Color32(41,200,220,255)) || Get(cyan) == Get(cyan, 1f)
                || Get(cyan) == Get(new Color(0,0,0,0.5f)) || Get(new Color(1,0,1)).color != new Color(1,0,1))
                throw new System.Exception("ZPAL identity, kind or miss check failed");
            ScenePatcherToxicCity.PopulateActiveToxicCity();
            ToxicCityStageASaveHook.ApplyToScene(scene);
            ToxicCityStageBSaveHook.ApplyToScene(scene);
            int after = Count();
            Debug.Log($"ZPAL_CHECK saved={before} rebuilt={after} renderers={initialRenderers}->{Renderers()}");
            if (after <= 0 || after >= before) throw new System.Exception("No material reduction");
        }

        private static Material CreateOrReuse(Color color, float emission)
        {
            var key = new Key(color, emission);
            if (_cache.TryGetValue(key, out var cached) && cached != null) return cached;

            var shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) shader = Shader.Find("Standard");
            if (shader == null) return null;

            var m = new Material(shader)
            {
                name = "City_" + ColorUtility.ToHtmlStringRGB(color) + (emission > 0f ? "_E" : ""),
            };
            if (m.HasProperty("_BaseColor")) m.SetColor("_BaseColor", color);
            else if (m.HasProperty("_Color")) m.SetColor("_Color", color);

            if (emission > 0f && m.HasProperty("_EmissionColor"))
            {
                m.EnableKeyword("_EMISSION");
                m.SetColor("_EmissionColor", color * emission);
            }

            _cache[key] = m;
            return m;
        }

        /// <summary>
        /// Paint a renderer and turn its shadow off. Shadow casting is off across the city on purpose:
        /// a stand-in cube that casts is a cube that costs, and the lighting is doing none of the work.
        /// </summary>
        public static void Paint(GameObject go, Color color, float emission = 0f)
        {
            if (go == null) return;
            var r = go.GetComponent<Renderer>();
            if (r == null) return;
            var m = Get(color, emission);
            if (m != null) r.sharedMaterial = m;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }
    }
}
#endif
