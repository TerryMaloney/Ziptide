using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;
using Ziptide.Content;
using Ziptide.Core;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// RILL — the companion drone (GAME_PLAN M1; spec MASTER_BUILD_PLAN §5). Lives on the persistent
    /// rig (ensured by <see cref="PlayerRigPersistence"/>) so it crosses scenes automatically. Delivers
    /// SUBTITLE lines from the authored <see cref="RillLineLibrary"/> (Resources/Story/RillLines):
    /// on world entry (scene name) and on story-flag grants (1s profile poll — flags are granted by
    /// job/world completion, so a poll is plenty). A small hovering orb near the left shoulder gives the
    /// voice a body; its glow follows <see cref="RillState"/>. VO clips slot into the same lines at the
    /// M6 audio pass. Also owns a <see cref="FollowUpTracker"/> (added 2026-07-06, "companion memory" —
    /// docs/systems/COMPANION_MEMORY.md): a flag being granted can start a countdown, in gate crossings,
    /// to a line that fires unprompted much later — RILL bringing something back up on her own clock,
    /// not just reacting the moment it happens. Logs ZIPTIDE: RILL_LINE per delivery.
    /// </summary>
    public class RillCompanion : MonoBehaviour
    {
        private const float LineSeconds = 5f;
        private const float PollSeconds = 1f;
        private const string SaidFlagPrefix = "RILL_SAID_";

        private RillLineLibrary _library;
        private Transform _cam;
        private GameObject _orb;
        private Renderer _orbRenderer;
        private Material _orbMat;
        private Material[] _shell;
        private Mesh _robot;

        [System.Serializable]
        private class ShellData
        {
            public float[] v, n;
            public int[] t, m;
        }

        private void ReleaseShell()
        {
            if (_shell != null)
                foreach (var mat in _shell) if (mat && mat != _orbMat) Destroy(mat);
            if (_robot) Destroy(_robot);
            if (_orbMat) Destroy(_orbMat);
            _shell = null;
        }

        private void FitShell(Shader shader)
        {
            var asset = Resources.Load<TextAsset>("RillShell");
            if (!asset) return;
            var d = JsonUtility.FromJson<ShellData>(asset.text);
            var points = new Vector3[d.v.Length / 3];
            var normals = new Vector3[points.Length];
            for (int i = 0, j = 0; i < points.Length; i++, j += 3)
            {
                points[i] = new Vector3(d.v[j],d.v[j+1],d.v[j+2]);
                normals[i] = new Vector3(d.n[j],d.n[j+1],d.n[j+2]);
            }
            _robot = new Mesh { name="RILL / Lantern", vertices=points, normals=normals, subMeshCount=5 };
            var colors = new[] { new Color(.30f,.235f,.17f), new Color(.02f,.035f,.06f),
                Color.cyan, new Color(.66f,.45f,.21f), new Color(.33f,.33f,.32f) };
            var lit = Shader.Find("Universal Render Pipeline/Lit");
            _shell = new Material[5];
            for (int k=0; k<5; k++)
            {
                var indices = new System.Collections.Generic.List<int>();
                for (int i=0; i<d.m.Length; i++)
                    if (d.m[i]==k)
                        for (int j=0; j<3; j++) indices.Add(d.t[3*i+j]);
                _robot.SetTriangles(indices,k);
                _shell[k] = k==2 ? _orbMat : new Material(lit ? lit : shader) { color=colors[k] };
                if (lit && (k==0 || k==3 || k==4))
                {
                    _shell[k].SetFloat("_Metallic", k==0 ? .65f : k==3 ? .85f : .70f);
                    _shell[k].SetFloat("_Smoothness", k==0 ? .58f : k==3 ? .67f : .55f);
                }
            }
            _orb.GetComponent<MeshFilter>().sharedMesh = _robot;
            _orbRenderer.sharedMaterials = _shell;
            _orb.transform.localScale = Vector3.one * .12f;
            Debug.Log("ZIPTIDE: RILL_SHELL triangles=" + d.m.Length);
        }
        private TextMesh _text;

        private readonly Queue<RillLine> _pending = new Queue<RillLine>();
        private readonly List<RillLine> _scratch = new List<RillLine>();
        private readonly List<RillLine> _dueFollowUps = new List<RillLine>();
        private FollowUpTracker _followUps = new FollowUpTracker();
        private readonly HashSet<string> _knownFlags = new HashSet<string>();
        private PlayerProfile _boundProfile;
        private AudioSource _voice;

        // Persistent rig, per-profile conversation. Synchronize before event handlers too:
        // the first callback after Load can arrive before the next Update.
        private PlayerProfile SyncProfile()
        {
            var current = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            if (ReferenceEquals(current, _boundProfile)) return current;
            _boundProfile = current;
            _pending.Clear();
            _scratch.Clear();
            _dueFollowUps.Clear();
            _followUps = new FollowUpTracker();
            _knownFlags.Clear();
            if (current?.flags != null) _knownFlags.UnionWith(current.flags);
            _lineTimer = _pollTimer = _revealStarted = 0f;
            _currentFullText = "";
            if (_text != null) _text.text = "";
            if (_voice != null) _voice.Stop();
            Debug.Log("ZIPTIDE: RILL_PROFILE_REBOUND history=" + _knownFlags.Count);
            return current;
        }
        private float _lineTimer;
        private float _pollTimer;
        private string _currentFullText = "";
        private float _revealStarted;
        private const float CharsPerSecond = 34f; // the typewriter reveal — RILL speaks, not pastes

        private static readonly Color DormantColor = new Color(0.25f, 0.45f, 0.65f);
        private static readonly Color StirringColor = new Color(0.30f, 0.80f, 0.95f);
        private static readonly Color RememberingColor = new Color(0.13f, 0.87f, 0.61f);
        private static readonly Color LateColor = new Color(1f, 0.61f, 0.15f);

        private void Awake()
        {
            _library = Resources.Load<RillLineLibrary>("Story/RillLines");
            if (_library == null)
                Debug.LogWarning("ZIPTIDE: RILL_LINES_MISSING Resources/Story/RillLines not found");
            SceneManager.sceneLoaded += OnSceneLoaded;
        }

        private void OnDestroy()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            ReleaseShell();
            if (_orb) Destroy(_orb);
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            _cityCue=null;
            EnqueueMatching(RillTrigger.WorldEnter, scene.name);
        }

        private void Update()
        {
            EnsureVisuals();
            PollFlags();
            DriveSubtitle();
            DriveOrb();
        }

        // ── Line selection ───────────────────────────────────────────────────

        /// <summary>THE ZIPTIDE is rising — RILL speaks over the tide. Destination-specific lines
        /// beat the wildcard pool; one match is picked at random so crossings stay fresh. RILL
        /// lives on the persistent rig, so the subtitle carries across the scene cut.</summary>
        public static void OnGateDeparture(string destSceneName)
        {
            var rill = Object.FindObjectOfType<RillCompanion>();
            if (rill != null) rill.EnqueueGateLine(destSceneName);
        }

        private void EnqueueGateLine(string destSceneName)
        {
            var profile = SyncProfile();
            // Ticks unconditionally, before any early-return below — a FollowUp's clock runs on every
            // gate crossing regardless of whether this specific crossing also has an ordinary gate line.
            _dueFollowUps.Clear();
            _followUps.TickGateCrossing(_dueFollowUps);
            for (int i = 0; i < _dueFollowUps.Count; i++) _pending.Enqueue(_dueFollowUps[i]);

            if (_library == null) return;

            _scratch.Clear();
            _library.Collect(RillTrigger.GateDeparture, destSceneName, _scratch);
            // Drop already-said once-lines BEFORE the wildcard fallback, so a spent specific
            // line doesn't silence the generic pool.
            for (int i = _scratch.Count - 1; i >= 0; i--)
                if (_scratch[i].once && profile != null && profile.HasFlag(SaidFlagPrefix + _scratch[i].id))
                    _scratch.RemoveAt(i);
            if (_scratch.Count == 0)
                _library.Collect(RillTrigger.GateDeparture, "*", _scratch);
            if (_scratch.Count == 0) return;

            var line = _scratch[Random.Range(0, _scratch.Count)];
            if (line.once && profile != null)
            {
                if (profile.HasFlag(SaidFlagPrefix + line.id)) return;
                profile.SetFlag(SaidFlagPrefix + line.id);
            }
            _pending.Enqueue(line);
        }

        /// <summary>
        /// Deliver one specific line by id. This is the ONLY way a Cue line ever reaches the player:
        /// the first-hour director asks for a teaching line after that beat's hesitation interval, so a
        /// player who simply does the thing never hears it. Uses the same once-latch and subtitle path
        /// as every other line, so nothing about delivery or VO forks. Returns false when the library
        /// is missing, the id is unknown, or the line has already been said on this save — the caller
        /// logs the gap instead of the game speaking an empty subtitle.
        /// </summary>
        public bool SayById(string lineId)
        {
            var profile = SyncProfile();
            if (_library == null || string.IsNullOrEmpty(lineId)) return false;
            if (!_library.TryGetById(lineId, out RillLine line) || line == null) return false;

            if (line.once && profile != null)
            {
                if (profile.HasFlag(SaidFlagPrefix + line.id)) return false;
                profile.SetFlag(SaidFlagPrefix + line.id);
            }

            _pending.Enqueue(line);
            return true;
        }

        private void EnqueueMatching(RillTrigger trigger, string key)
        {
            var profile = SyncProfile();
            if (_library == null) return;

            _scratch.Clear();
            _library.Collect(trigger, key, _scratch);
            for (int i = 0; i < _scratch.Count; i++)
            {
                var line = _scratch[i];
                if (line.once && profile != null && profile.HasFlag(SaidFlagPrefix + line.id)) continue;
                if (line.once && profile != null) profile.SetFlag(SaidFlagPrefix + line.id);
                _pending.Enqueue(line);
            }
        }

        /// <summary>A flag just became true — start the countdown on any FollowUp line watching it, so
        /// RILL (or Cal) can bring it back up several gate crossings from now, unprompted.</summary>
        private void RegisterFollowUps(string flag)
        {
            if (_library == null) return;
            _scratch.Clear();
            _library.Collect(RillTrigger.FollowUp, flag, _scratch);
            for (int i = 0; i < _scratch.Count; i++) _followUps.Register(_scratch[i]);
        }

        private void PollFlags()
        {
            var profile = SyncProfile();
            _pollTimer -= Time.deltaTime;
            if (_pollTimer > 0f) return;
            _pollTimer = PollSeconds;

            if (profile == null || profile.flags == null) return;

            for (int i = 0; i < profile.flags.Count; i++)
            {
                string flag = profile.flags[i];
                if (flag == null || flag.StartsWith(SaidFlagPrefix) || !_knownFlags.Add(flag)) continue;
                EnqueueMatching(RillTrigger.FlagSet, flag);
                RegisterFollowUps(flag);
            }
        }

        // ── Delivery ─────────────────────────────────────────────────────────

        private RillLine _cityCue;
        public void BriefCity(string key,string text)
        {
            _cityCue=new RillLine{id="city_"+key,text=text,once=false};
        }

        private void DriveSubtitle()
        {
            if (_text == null) return;

            if (_lineTimer > 0f)
            {
                _lineTimer -= Time.deltaTime;
                // Typewriter reveal: characters arrive at speaking pace, so a line READS as spoken —
                // and long lines hold the screen until they finish revealing plus a beat.
                int visible = Mathf.Min(_currentFullText.Length,
                    Mathf.FloorToInt((Time.time - _revealStarted) * CharsPerSecond));
                _text.text = visible > 0 ? _currentFullText.Substring(0, visible) : "";
                if (_lineTimer <= 0f) { _text.text = ""; _currentFullText = ""; }
            }

            if (_lineTimer <= 0f && (_cityCue!=null || _pending.Count > 0))
            {
                var line = _cityCue ?? _pending.Dequeue();
                _cityCue=null;
                // Wrap BEFORE the reveal so the typewriter substring includes the line breaks —
                // TextMesh has no wrapping and unwrapped lines ran off-screen on device.
                _currentFullText = SubtitleText.Wrap(line.FormatSubtitle());
                _revealStarted = Time.time;
                _lineTimer = LineSeconds + _currentFullText.Length / CharsPerSecond; // reveal + read time
                if (line.voClip != null)
                {
                    // Keep the source addressable so a profile change can stop old dialogue.
                    if (_voice == null)
                    {
                        _voice = (_orb != null ? _orb : gameObject).AddComponent<AudioSource>();
                        _voice.playOnAwake = false;
                        _voice.spatialBlend = 1f;
                    }
                    _voice.PlayOneShot(line.voClip, 0.9f);
                }
                Debug.Log("ZIPTIDE: RILL_LINE id=" + line.id);
            }
        }

        // ── Visuals (self-built; TextMesh per project convention — no TMP) ───

        private void EnsureVisuals()
        {
            if (_cam == null)
            {
                var cam = GetComponentInChildren<Camera>();
                if (cam == null) cam = Camera.main;
                if (cam != null) _cam = cam.transform;
                if (_cam == null) return;
            }

            if (_orb == null)
            {
                ReleaseShell();
                _orb = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                _orb.name = "__RillOrb";
                var menu = GetComponent<PlayerMenuRuntime>();
                if (menu != null) menu.AttachRillHelp(_orb.transform);
                var col = _orb.GetComponent<Collider>();
                if (col != null) Destroy(col);
                _orb.transform.localScale = Vector3.one * 0.07f;
                _orbRenderer = _orb.GetComponent<Renderer>();
                if (_orbRenderer != null)
                {
                    var shader = Shader.Find("Universal Render Pipeline/Unlit");
                    if (shader == null) shader = Shader.Find("Universal Render Pipeline/Lit");
                    if (shader != null)
                    {
                        _orbMat = new Material(shader);
                        _orbRenderer.sharedMaterial = _orbMat;
                        FitShell(shader);
                        _orbRenderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                    }
                }
            }

            if (_text == null)
            {
                var go = new GameObject("__RillSubtitle");
                _text = go.AddComponent<TextMesh>();
                _text.characterSize = 0.013f; // same apparent size as 0.009 @ 0.9 m, now at 1.3 m
                _text.fontSize = 64;
                _text.anchor = TextAnchor.MiddleCenter;
                _text.alignment = TextAlignment.Center;
                _text.color = new Color(0.75f, 0.92f, 1f);
                _text.text = "";
            }
        }

        /// <summary>Stay outside the work area even after a snap turn or teleport.</summary>
        public static Vector3 ShoulderPoint(Transform eye, Vector3 previous, bool speaking, float dt, float time)
        {
            // Fixed angular limits keep the eye in both lenses, off the interaction axis.
            var q = Quaternion.Inverse(eye.rotation) * (previous - eye.position);
            var goal = new Vector3(speaking ? -.36f : -.46f, .025f + .012f*Mathf.Sin(time*1.7f), .87f);
            if (q.z < .60f || q.z > 1.15f || q.x > -.20f || q.x < -.68f) q = goal;
            q = Vector3.Lerp(q, goal, 1f - Mathf.Exp(-7f * dt));
            q.x = Mathf.Clamp(q.x, -.57f*q.z, -.39f*q.z);
            q.y = Mathf.Clamp(q.y, -.10f*q.z, .13f*q.z);
            return eye.position + eye.rotation * q;
        }

        private Vector3 _lookOffset;
        private bool _holdingLook;

        /// <summary>During the gaze tutorial, follow translation but keep a stable bearing
        /// so turning toward RILL can actually satisfy the 18 degree dwell cone.</summary>
        public static Vector3 TutorialBearing(Transform eye, Vector3 previousOffset)
        {
            if (previousOffset.sqrMagnitude > .25f &&
                Vector3.Dot(eye.forward,previousOffset.normalized) > .5f) return previousOffset;
            return eye.rotation * new Vector3(-.37f,.035f,.89f);
        }

        private void DriveOrb()
        {
            if (_cam == null) return;

            if (_orb != null)
            {
                var observer = Ziptide.Gameplay.Tutorial.FirstHourObservationAdapter.Instance;
                bool looking = observer && observer.IsTracking &&
                    observer.ActiveBeatId == Ziptide.Gameplay.Tutorial.FirstHourObservationAdapter.LookBeatId;
                if (looking)
                {
                    _lookOffset = TutorialBearing(_cam, _holdingLook ? _lookOffset : Vector3.zero);
                    _orb.transform.position = _cam.position + _lookOffset;
                }
                else
                {
                    _orb.transform.position = ShoulderPoint(_cam, _orb.transform.position,
                        _lineTimer > 0f, Time.deltaTime, Time.time);
                }
                _holdingLook = looking;

                Vector3 facing = _orb.transform.position - _cam.position;
                if (facing.sqrMagnitude > .0001f)
                    _orb.transform.rotation = Quaternion.LookRotation(facing);
                if (_orbMat != null)
                {
                    var profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
                    Color c = StateColor(RillState.Compute(profile));
                    float pulse = _lineTimer > 0f ? 0.75f + 0.25f * Mathf.Sin(Time.time * 9f) : 0.55f; // brighter while speaking
                    c *= pulse;
                    if (_orbMat.HasProperty("_BaseColor")) _orbMat.SetColor("_BaseColor", c);
                    else _orbMat.color = c;
                }
            }

            if (_text != null)
            {
                // Subtitle low-center (cinema subtitle zone — NOT mid-gaze), billboarded, with a
                // short alpha fade-in so lines arrive instead of popping "in your face".
                // Test Day 1: pushed deeper (0.9→1.3 m) and lower (~24° below gaze) so it sits at
                // the bottom of the view like film subtitles; characterSize compensates the range.
                _text.transform.position = _cam.position + _cam.forward * 1.3f - _cam.up * 0.58f;
                _text.transform.rotation = Quaternion.LookRotation(_text.transform.position - _cam.position);
                float alpha = _lineTimer > 0f ? Mathf.Clamp01((Time.time - _revealStarted) / 0.45f) : 1f;
                var c = _text.color; c.a = alpha; _text.color = c;
            }
        }

        private static Color StateColor(RillMemoryState state)
        {
            switch (state)
            {
                case RillMemoryState.Dormant: return DormantColor;
                case RillMemoryState.Stirring: return StirringColor;
                case RillMemoryState.Remembering: return RememberingColor;
                default: return LateColor;
            }
        }
    }
}
