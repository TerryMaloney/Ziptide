using System.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Ziptide.Core
{
    /// <summary>
    /// THE GAME'S OWN VITALS (the forgotten architecture, 2026-07-10) — frame-time and memory
    /// telemetry plus the travel janitor. Why it exists: 57 files create runtime Materials/Textures/
    /// AudioClips and NOTHING ever called Resources.UnloadUnusedAssets — Unity never auto-destroys
    /// runtime-created resources, so every travel leaked orphans and long VR sessions marched toward
    /// OOM. As the richness bar multiplies procedural content, this component is the counterweight:
    ///   · FPS vitals: average, 1%-low, dropped frames vs the 72Hz budget (FrameStats pure core).
    ///   · Memory census: Material/Texture2D/Mesh/AudioClip object counts + allocated MB.
    ///   · THE JANITOR: after every world load, Resources.UnloadUnusedAssets() sweeps orphans and
    ///     logs exactly what it freed — the travel-soak leak test reads these lines.
    /// Logcat contract (Terry's diagnosis surface):
    ///   ZIPTIDE: HEALTH fps=71.8 low1=63.2 dropped=4/720 mats=412 tex=189 mesh=143 clips=9 memMB=612
    ///   ZIPTIDE: HEALTH_SWEEP scene=W005_OxidizedCanopy freed mats=37 tex=12 mesh=8 clips=3
    ///   ZIPTIDE: HEALTH_SLOW low1=54.1 — sustained budget misses (investigate the current world)
    /// </summary>
    public class RuntimeHealthMonitor : MonoBehaviour
    {
        private const float ReportEverySeconds = 30f;
        private const float BudgetMs = 1000f / 72f;
        private const float SlowOnePercentLowFps = 60f;

        private static RuntimeHealthMonitor _instance;

        private FrameStats _stats;
        private float _nextReportAt;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void EnsureExists()
        {
            if (!Application.isEditor && Application.identifier=="com.terrymaloney.ziptest")
            {
                var stamp=Resources.Load<TextAsset>("Pilot26Fingerprint");
                Debug.Log("ZIPTIDE: QA_INPUTS sha256="+(stamp ? stamp.text : "missing")+" guid="+Application.buildGUID);
            }
            if (!RecoveryRuntimeGate.Allows(RecoveryFeatureId.RuntimeHealthMonitor)) return;
            if (_instance != null) return;
            var go = new GameObject("__RuntimeHealth");
            DontDestroyOnLoad(go);
            go.AddComponent<RuntimeHealthMonitor>();
        }

        private void Awake()
        {
            if (_instance != null && _instance != this) { Destroy(gameObject); return; }
            _instance = this;
            _stats = new FrameStats(720);
            OpenFrameTrace();
            _nextReportAt = Time.unscaledTime + ReportEverySeconds;
            SceneManager.sceneLoaded += OnSceneLoaded;
            Debug.Log("ZIPTIDE: HEALTH_READY budgetMs=" + BudgetMs.ToString("F1"));
        }

        // Only in the private QA player. Aggregate every frame without retaining head or hand poses.
        private System.IO.StreamWriter trace;
        private string traceWorld;
        private int frames, misses, lines;
        private float elapsed, worst;

        private void OpenFrameTrace()
        {
            if (Application.identifier != "com.terrymaloney.ziptest" || Application.isEditor ||
                !ReferenceEquals(RecoveryRuntimeGate.ActiveProfile, RecoveryExposureProfiles.FullDevelopment)) return;
            try
            {
                traceWorld = SceneManager.GetActiveScene().name;
                string file = "frames-" + System.DateTime.UtcNow.ToString("yyyyMMdd-HHmmss-fff") + ".csv";
                trace = new System.IO.StreamWriter(System.IO.Path.Combine(Application.persistentDataPath, file));
                trace.WriteLine("buildGuid,world,event,endSec,frameCount,elapsedSec,peakMs,overBudget,budgetMs");
                Debug.Log("ZIPTIDE: FRAME_TRACE guid=" + Application.buildGUID + " file=" + file);
            }
            catch (System.Exception) { CloseTrace(); }
        }

        private void SampleFrameTrace()
        {
            if (trace == null) return;
            float dt = Time.unscaledDeltaTime;
            frames++;
            elapsed += dt;
            worst = Mathf.Max(worst, dt * 1000f);
            if (dt * 1000f > BudgetMs) misses++;
            if (elapsed >= 1f) FlushFrameTrace("sample");
        }

        private void FlushFrameTrace(string reason)
        {
            if (trace == null) return;
            try
            {
                trace.WriteLine(System.FormattableString.Invariant(
                    $"{Application.buildGUID},{traceWorld},{reason},{Time.unscaledTime:F3},{frames},{elapsed:F4},{worst:F2},{misses},{BudgetMs:F3}"));
                if (++lines % 5 == 0 || reason != "sample") trace.Flush();
                frames = misses = 0;
                elapsed = worst = 0;
                if (lines >= 43200) CloseTrace();
            }
            catch (System.Exception) { CloseTrace(); }
        }

        private void CloseTrace()
        {
            try { trace?.Dispose(); }
            catch (System.Exception) { }
            trace = null;
        }

        private void OnApplicationPause(bool paused) => FlushFrameTrace(paused ? "pause" : "resume");

        private void OnDestroy()
        {
            FlushFrameTrace("end");
            CloseTrace();
            if (_instance == this) { SceneManager.sceneLoaded -= OnSceneLoaded; _instance = null; }
        }

        private void Update()
        {
            _stats.Push(Time.unscaledDeltaTime * 1000f);
            SampleFrameTrace();
            if (Time.unscaledTime < _nextReportAt) return;
            _nextReportAt = Time.unscaledTime + ReportEverySeconds;
            Report();
        }

        private void Report()
        {
            var census = Census.Take();
            float low1 = _stats.OnePercentLowFps;
            Debug.Log("ZIPTIDE: PERF_SCENE world="+SceneManager.GetActiveScene().name+" hz="+Screen.currentResolution.refreshRateRatio.value.ToString("F1")+" source=unity_frame_delta");
            Debug.Log("ZIPTIDE: HEALTH fps=" + _stats.AverageFps.ToString("F1") +
                      " low1=" + low1.ToString("F1") +
                      " dropped=" + _stats.DroppedFrames(BudgetMs) + "/" + _stats.Count +
                      " mats=" + census.Materials + " tex=" + census.Textures +
                      " mesh=" + census.Meshes + " clips=" + census.Clips +
                      " memMB=" + census.AllocatedMB);
            // Keep the loading hitch in HEALTH, but two frames cannot establish a sustained low.
            if (_stats.Count < 100)
                Debug.Log("ZIPTIDE: HEALTH_WARMUP frames=" + _stats.Count);
            else if (low1 > 0f && low1 < SlowOnePercentLowFps)
                Debug.Log("ZIPTIDE: HEALTH_SLOW low1=" + low1.ToString("F1") +
                          " — sustained budget misses (investigate the current world)");
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (scene.name == ZiptideConstants.SceneBoot) return;
            FlushFrameTrace("change");
            traceWorld = scene.name;
            _stats.Reset();
            StartCoroutine(SweepAfterLoad(scene.name));
        }

        private IEnumerator SweepAfterLoad(string sceneName)
        {
            yield return new WaitForSecondsRealtime(1.5f);
            var before = Census.Take();
            var op = Resources.UnloadUnusedAssets();
            yield return op;
            var after = Census.Take();
            Debug.Log("ZIPTIDE: HEALTH_SWEEP scene=" + sceneName +
                      " freed mats=" + (before.Materials - after.Materials) +
                      " tex=" + (before.Textures - after.Textures) +
                      " mesh=" + (before.Meshes - after.Meshes) +
                      " clips=" + (before.Clips - after.Clips) +
                      " memMB=" + after.AllocatedMB);
        }

        private struct Census
        {
            public int Materials, Textures, Meshes, Clips;
            public long AllocatedMB;

            public static Census Take() => new Census
            {
                Materials = Resources.FindObjectsOfTypeAll<Material>().Length,
                Textures = Resources.FindObjectsOfTypeAll<Texture2D>().Length,
                Meshes = Resources.FindObjectsOfTypeAll<Mesh>().Length,
                Clips = Resources.FindObjectsOfTypeAll<AudioClip>().Length,
                AllocatedMB = UnityEngine.Profiling.Profiler.GetTotalAllocatedMemoryLong() / (1024 * 1024),
            };
        }
    }
}
