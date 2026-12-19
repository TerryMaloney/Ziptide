using System.Collections.Generic;
using UnityEngine;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// ZIPTIDE HOLO UI — one visual system for in-world menus (Terry, 2026-12-19: "those big buttons work
    /// but they're super ugly"). Research basis (docs/design/SIDE_GAMES_30.md §Menus):
    /// • physical depth: tiles are slabs that LIFT toward you on hover and PRESS in on select
    ///   (the Beat the Beats approach: depth draws the eye without extra shaders);
    /// • every state reads differently (idle / hover / pressed / selected / locked);
    /// • dark glass behind light content (Meta: dark backgrounds improve hover visibility);
    /// • one palette for every menu; colour = meaning (teal = choice, amber = selected/go, red = locked);
    /// • steep type hierarchy: Orbitron for titles, Jura for labels and body;
    /// • a distinct tick on hover and confirm on select, with matching haptics.
    /// Quest-cheap: unlit, one shared material, per-renderer colour blocks, no textures, no shadows.
    /// </summary>
    public static class HoloUi
    {
        // ── Palette (Tideborn salvage tech: teal light on dark glass, amber for "go") ────────────────
        public static readonly Color Glass = new Color(0.035f, 0.055f, 0.075f);
        public static readonly Color GlassHover = new Color(0.06f, 0.11f, 0.14f);
        public static readonly Color Rim = new Color(0.16f, 0.62f, 0.72f);
        public static readonly Color RimDim = new Color(0.10f, 0.30f, 0.36f);
        public static readonly Color Accent = new Color(1.00f, 0.66f, 0.18f);
        public static readonly Color AccentGlass = new Color(0.20f, 0.12f, 0.03f);
        public static readonly Color Go = new Color(0.30f, 0.95f, 0.55f);
        public static readonly Color Lock = new Color(0.55f, 0.20f, 0.20f);
        public static readonly Color Text = new Color(0.86f, 0.95f, 1.00f);
        public static readonly Color TextDim = new Color(0.50f, 0.66f, 0.72f);

        private static Material _mat;
        private static MaterialPropertyBlock _block;
        private static Font _title, _body;
        private static AudioClip _tick, _confirm, _deny;
        private static readonly int BaseColor = Shader.PropertyToID("_BaseColor");
        private static readonly int ColorId = Shader.PropertyToID("_Color");

        public static Material Material
        {
            get
            {
                if (_mat != null) return _mat;
                var shader = Shader.Find("Universal Render Pipeline/Unlit");
                if (shader == null) shader = Shader.Find("Universal Render Pipeline/Lit");
                if (shader == null) shader = Shader.Find("Unlit/Color");
                _mat = new Material(shader) { name = "HoloUi", enableInstancing = true };
                return _mat;
            }
        }

        /// <summary>Colour one renderer without creating a material (property block on the shared one).</summary>
        public static void Tint(Renderer r, Color c)
        {
            if (r == null) return;
            _block ??= new MaterialPropertyBlock();
            r.GetPropertyBlock(_block);
            _block.SetColor(BaseColor, c);
            _block.SetColor(ColorId, c);
            r.SetPropertyBlock(_block);
        }

        /// <summary>A flat slab part (no collider, no shadows) on the shared material.</summary>
        public static Renderer Slab(Transform parent, string name, Vector3 localPos, Vector3 size, Color c)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            Object.DestroyImmediate(go.GetComponent<Collider>()); // never catch a ray or a sweep, even this frame
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localScale = size;
            var r = go.GetComponent<Renderer>();
            r.sharedMaterial = Material;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
            Tint(r, c);
            return r;
        }

        public static Font TitleFont => _title != null ? _title : (_title = Resources.Load<Font>("Fonts/Orbitron-Black"));
        public static Font BodyFont => _body != null ? _body : (_body = Resources.Load<Font>("Fonts/Jura-Medium"));

        /// <summary>World text. <paramref name="height"/> is the cap height in metres (readable ≈ 0.025+ at 2 m).</summary>
        public static TextMesh Label(Transform parent, string text, Vector3 localPos, float height, Color c,
            bool title = false, TextAnchor anchor = TextAnchor.MiddleCenter)
        {
            var go = new GameObject("Text_" + (text.Length > 16 ? text.Substring(0, 16) : text));
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localRotation = Quaternion.identity;
            var tm = go.AddComponent<TextMesh>();
            var font = title ? TitleFont : BodyFont;
            if (font != null)
            {
                tm.font = font;
                go.GetComponent<MeshRenderer>().sharedMaterial = font.material;
            }
            tm.text = text;
            tm.fontSize = 96;
            tm.characterSize = height * 10f / 96f * 1.6f;
            tm.anchor = anchor;
            tm.alignment = anchor == TextAnchor.MiddleLeft || anchor == TextAnchor.UpperLeft ? TextAlignment.Left : TextAlignment.Center;
            tm.color = c;
            // Undo any parent scale so text never stretches with its tile (the "stretch gotcha").
            var s = parent.lossyScale;
            go.transform.localScale = new Vector3(1f / Mathf.Max(0.0001f, s.x), 1f / Mathf.Max(0.0001f, s.y), 1f);
            return tm;
        }

        // ── Sound: synthesized once, no assets ─────────────────────────────────────────────────────
        public static AudioClip Tick => _tick != null ? _tick : (_tick = Blip("holo_tick", 1850f, 0.035f, 0.35f));
        public static AudioClip Confirm => _confirm != null ? _confirm : (_confirm = Chirp("holo_confirm", 660f, 1320f, 0.14f, 0.45f));
        public static AudioClip Deny => _deny != null ? _deny : (_deny = Chirp("holo_deny", 330f, 220f, 0.16f, 0.4f));

        private static AudioClip Blip(string name, float hz, float seconds, float gain)
        {
            const int rate = 44100;
            int n = Mathf.CeilToInt(rate * seconds);
            var data = new float[n];
            for (int i = 0; i < n; i++)
            {
                float t = i / (float)rate;
                float env = Mathf.Exp(-t * 90f);
                data[i] = Mathf.Sin(2f * Mathf.PI * hz * t) * env * gain;
            }
            var clip = AudioClip.Create(name, n, 1, rate, false);
            clip.SetData(data, 0);
            return clip;
        }

        private static AudioClip Chirp(string name, float from, float to, float seconds, float gain)
        {
            const int rate = 44100;
            int n = Mathf.CeilToInt(rate * seconds);
            var data = new float[n];
            float phase = 0f;
            for (int i = 0; i < n; i++)
            {
                float u = i / (float)n;
                float hz = Mathf.Lerp(from, to, u * u);
                phase += 2f * Mathf.PI * hz / rate;
                float env = Mathf.Min(1f, u * 40f) * (1f - u) * (1f - u);
                // Two partials: a clean tone plus a soft fifth so it reads "techy", not "beep".
                data[i] = (Mathf.Sin(phase) + 0.35f * Mathf.Sin(phase * 1.5f)) * env * gain;
            }
            var clip = AudioClip.Create(name, n, 1, rate, false);
            clip.SetData(data, 0);
            return clip;
        }

        /// <summary>One shared, spatial UI voice per menu root.</summary>
        public static AudioSource VoiceFor(Transform root)
        {
            var src = root.GetComponent<AudioSource>();
            if (src != null) return src;
            src = root.gameObject.AddComponent<AudioSource>();
            src.playOnAwake = false;
            src.spatialBlend = 0.6f;
            src.minDistance = 1.5f;
            src.maxDistance = 8f;
            src.dopplerLevel = 0f;
            src.volume = 0.7f;
            return src;
        }

        public static void Buzz(Object interactorObject, float amplitude, float seconds)
        {
            if (interactorObject is UnityEngine.XR.Interaction.Toolkit.Interactors.XRBaseInputInteractor hand)
                hand.SendHapticImpulse(amplitude, seconds);
        }

        /// <summary>Corner brackets: four short L-shaped marks, the sci-fi frame cue at almost no cost.</summary>
        public static void Brackets(Transform parent, float w, float h, float z, float arm, float thick, Color c)
        {
            for (int sx = -1; sx <= 1; sx += 2)
                for (int sy = -1; sy <= 1; sy += 2)
                {
                    Vector3 corner = new Vector3(sx * w * 0.5f, sy * h * 0.5f, z);
                    Slab(parent, "Bracket", corner + new Vector3(-sx * arm * 0.5f, 0f, 0f), new Vector3(arm, thick, 0.004f), c);
                    Slab(parent, "Bracket", corner + new Vector3(0f, -sy * arm * 0.5f, 0f), new Vector3(thick, arm, 0.004f), c);
                }
        }

        /// <summary>A framed dark-glass panel with a title bar: the backdrop every menu sits on.</summary>
        public static Transform Panel(Transform parent, string name, Vector3 localPos, float w, float h,
            string title, string subtitle)
        {
            var root = new GameObject(name).transform;
            root.SetParent(parent, false);
            root.localPosition = localPos;
            Slab(root, "Rim", new Vector3(0f, 0f, 0.012f), new Vector3(w + 0.03f, h + 0.03f, 0.01f), RimDim);
            Slab(root, "Glass", new Vector3(0f, 0f, 0.004f), new Vector3(w, h, 0.012f), Glass);
            Brackets(root, w + 0.07f, h + 0.07f, -0.002f, 0.12f, 0.012f, Rim);
            if (!string.IsNullOrEmpty(title))
            {
                float top = h * 0.5f;
                Slab(root, "TitleBar", new Vector3(0f, top - 0.004f, -0.004f), new Vector3(w * 0.92f, 0.006f, 0.004f), Rim);
                Label(root, title, new Vector3(0f, top + 0.135f, -0.01f), 0.055f, Text, title: true);
                if (!string.IsNullOrEmpty(subtitle))
                    Label(root, subtitle, new Vector3(0f, top + 0.055f, -0.01f), 0.026f, TextDim);
            }
            return root;
        }
    }
}
