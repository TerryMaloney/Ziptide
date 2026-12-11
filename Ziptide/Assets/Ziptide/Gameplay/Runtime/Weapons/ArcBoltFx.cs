using System.Collections.Generic;
using UnityEngine;
using Ziptide.Core;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// One flickering lightning link for the Arc Caster: a jagged main bolt plus up to two thin
    /// forks, re-drawn with a new seed every ~30 ms so it crackles, thinning out over ~0.2 s.
    /// Pooled (GamePool) so a trigger-happy kid never allocates per shot. Points come from the pure
    /// <see cref="ArcChainCore.BuildBolt"/>. URP Unlit, no shadows, no textures: cheap on Quest.
    /// </summary>
    public class ArcBoltFx : MonoBehaviour
    {
        public const string PoolKey = "arc_bolt";
        public const string FlashKey = "arc_flash";

        private const float Life = 0.2f;
        private const float FlickerInterval = 0.03f;
        private const float ForkMinLink = 1.0f;

        private static readonly Color CoreColor = new Color(0.80f, 0.97f, 1f);
        private static readonly Color ForkColor = new Color(0.35f, 0.78f, 1f);
        private static readonly Dictionary<Color, Material> MatCache = new Dictionary<Color, Material>();
        private static int _seedCounter;
        private static int _liveInstances;

        private LineRenderer _main;
        private LineRenderer _forkA;
        private LineRenderer _forkB;
        private readonly Vector3[] _points = new Vector3[ArcChainCore.MaxSegments + 1];
        private readonly Vector3[] _forkPoints = new Vector3[5];
        private Vector3 _from;
        private Vector3 _to;
        private float _baseWidth;
        private float _age;
        private float _nextFlicker;
        private int _seed;
        private bool _forks;

        /// <summary>Draw one link of the chain. <paramref name="linkIndex"/> 0 is muzzle to first
        /// target; later links are thinner and bluer.</summary>
        public static void SpawnLink(Vector3 from, Vector3 to, int linkIndex, float baseWidth = 0.035f)
        {
            var go = GamePool.Get(PoolKey, Build, from, maxRetained: 12);
            if (go == null) return;
            var fx = go.GetComponent<ArcBoltFx>();
            if (fx == null) fx = go.AddComponent<ArcBoltFx>();
            fx.Begin(from, to, ArcChainCore.LinkWidth(baseWidth, linkIndex), unchecked(++_seedCounter * 7919));
        }

        /// <summary>A short cyan light pop that throws shadows on dark walls. Callers keep this to
        /// two per shot (muzzle + first hit): Quest's per-object light limit is small.</summary>
        public static void SpawnFlash(Vector3 at, float intensity = 2.5f, float range = 5f)
        {
            var go = GamePool.Get(FlashKey, BuildFlash, at, maxRetained: 4);
            if (go == null) return;
            var fade = go.GetComponent<ArcFlashFade>();
            if (fade != null) fade.Begin(intensity, range);
        }

        private static GameObject Build()
        {
            var go = new GameObject("__ArcBolt");
            go.AddComponent<ArcBoltFx>().CreateLines();
            return go;
        }

        private static GameObject BuildFlash()
        {
            var go = new GameObject("__ArcFlash");
            var light = go.AddComponent<Light>();
            light.type = LightType.Point;
            light.color = new Color(0.55f, 0.88f, 1f);
            light.shadows = LightShadows.None;
            light.renderMode = LightRenderMode.ForcePixel;
            go.AddComponent<ArcFlashFade>();
            return go;
        }

        private void Awake()
        {
            _liveInstances++;
        }

        // The two bolt materials are shared by every pooled bolt. When the last bolt goes (pool
        // over its cap, or the scene unloads), destroy them; the next shot rebuilds them.
        private void OnDestroy()
        {
            _liveInstances--;
            if (_liveInstances > 0) return;
            _liveInstances = 0;
            foreach (var mat in MatCache.Values)
                if (mat != null) Destroy(mat);
            MatCache.Clear();
        }

        private void CreateLines()
        {
            _main = NewLine("Main", CoreColor);
            _forkA = NewLine("ForkA", ForkColor);
            _forkB = NewLine("ForkB", ForkColor);
        }

        private LineRenderer NewLine(string lineName, Color color)
        {
            var child = new GameObject(lineName);
            child.transform.SetParent(transform, false);
            var lr = child.AddComponent<LineRenderer>();
            lr.useWorldSpace = true;
            lr.material = Mat(color);
            lr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            lr.receiveShadows = false;
            lr.numCapVertices = 0;
            lr.numCornerVertices = 0;
            lr.positionCount = 0;
            return lr;
        }

        private void Begin(Vector3 from, Vector3 to, float width, int seed)
        {
            if (_main == null) CreateLines();
            _from = from;
            _to = to;
            _baseWidth = width;
            _seed = seed;
            _age = 0f;
            _nextFlicker = 0f;
            _forks = (to - from).sqrMagnitude > ForkMinLink * ForkMinLink;
            Redraw(1f);
        }

        private void Update()
        {
            _age += Time.deltaTime;
            if (_age >= Life)
            {
                GamePool.Release(PoolKey, gameObject);
                return;
            }
            if (_age >= _nextFlicker)
            {
                _nextFlicker = _age + FlickerInterval;
                _seed++;
                Redraw(1f - _age / Life);
            }
        }

        private void Redraw(float strength)
        {
            float w = _baseWidth * Mathf.Max(0.15f, strength);
            int segs = ArcChainCore.SegmentsFor(Vector3.Distance(_from, _to));
            int n = ArcChainCore.BuildBolt(_from, _to, _seed, ArcChainCore.DefaultJitter, segs, _points);
            SetLine(_main, _points, n, w, w * 0.6f);

            if (!_forks || n < 4)
            {
                _forkA.positionCount = 0;
                _forkB.positionCount = 0;
                return;
            }
            DrawFork(_forkA, n, _seed * 31 + 1, w);
            DrawFork(_forkB, n, _seed * 31 + 2, w);
        }

        private void DrawFork(LineRenderer lr, int mainCount, int seed, float mainWidth)
        {
            var rng = new ArcRng(seed);
            int at = 1 + (int)(rng.Next01() * (mainCount - 2));
            Vector3 start = _points[at];
            Vector3 along = (_to - _from).normalized;
            Vector3 sideways = new Vector3(rng.NextSigned(), rng.NextSigned(), rng.NextSigned());
            Vector3 dir = (along + sideways * 0.9f).normalized;
            float len = 0.35f + rng.Next01() * 0.5f;
            int n = ArcChainCore.BuildBolt(start, start + dir * len, seed, 0.08f, 4, _forkPoints);
            SetLine(lr, _forkPoints, n, mainWidth * 0.45f, 0.002f);
        }

        private static void SetLine(LineRenderer lr, Vector3[] pts, int count, float startWidth, float endWidth)
        {
            lr.positionCount = count;
            for (int i = 0; i < count; i++) lr.SetPosition(i, pts[i]);
            lr.startWidth = startWidth;
            lr.endWidth = endWidth;
        }

        private static Material Mat(Color color)
        {
            if (MatCache.TryGetValue(color, out var cached) && cached != null) return cached;
            var shader = Shader.Find("Universal Render Pipeline/Unlit");
            var mat = shader != null ? new Material(shader) : new Material(Shader.Find("Sprites/Default"));
            mat.SetColor("_BaseColor", color);
            mat.color = color;
            MatCache[color] = mat;
            return mat;
        }
    }

    /// <summary>Fades a pooled point light from its start intensity to zero, then returns it.</summary>
    public class ArcFlashFade : MonoBehaviour
    {
        private const float Life = 0.12f;
        private Light _light;
        private float _start;
        private float _age;

        public void Begin(float intensity, float range)
        {
            if (_light == null) _light = GetComponent<Light>();
            _start = intensity;
            _age = 0f;
            if (_light != null)
            {
                _light.range = range;
                _light.intensity = intensity;
            }
        }

        private void Update()
        {
            _age += Time.deltaTime;
            if (_light != null) _light.intensity = _start * Mathf.Clamp01(1f - _age / Life);
            if (_age >= Life) GamePool.Release(ArcBoltFx.FlashKey, gameObject);
        }
    }
}
