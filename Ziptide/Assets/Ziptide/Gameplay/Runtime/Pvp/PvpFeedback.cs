using UnityEngine;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// 3-2-1-GO before every round (SIDE_GAMES_30 #12). Big Orbitron numbers pop in front of the player
    /// with a tick per number and a chirp on GO; Spike bots hold still until GO (<see cref="Active"/>).
    /// Started by <see cref="PvpModeDirector"/> whenever a round is (re)configured: lobby START, rematch,
    /// a player joining or leaving online.
    /// </summary>
    public sealed class PvpCountdown : MonoBehaviour
    {
        /// <summary>True while counting: bots wait (players may move into position).</summary>
        public static bool Active => _instance != null && _instance._step < 4;

        private static PvpCountdown _instance;
        private TextMesh _text;
        private Transform _cam;
        private AudioSource _voice;
        private float _stepAt;
        private int _step = -1;
        private const float StepSeconds = 0.8f;

        public static void Run()
        {
            if (_instance != null) Destroy(_instance.gameObject);
            var go = new GameObject("__PvpCountdown");
            _instance = go.AddComponent<PvpCountdown>();
        }

        private void Start()
        {
            var cam = Camera.main;
            _cam = cam != null ? cam.transform : null;
            _text = HoloUi.Label(transform, "", Vector3.zero, 0.22f, HoloUi.Accent, title: true);
            _voice = gameObject.AddComponent<AudioSource>();
            _voice.playOnAwake = false;
            _voice.spatialBlend = 0f;
            _voice.volume = 0.8f;
            _stepAt = Time.time + 0.35f;
            Debug.Log("ZIPTIDE: PVP_COUNTDOWN start");
        }

        private void Update()
        {
            if (_cam != null)
            {
                Vector3 fwd = Vector3.ProjectOnPlane(_cam.forward, Vector3.up).normalized;
                if (fwd.sqrMagnitude < 0.01f) fwd = Vector3.forward;
                transform.position = _cam.position + fwd * 2.2f + Vector3.up * 0.15f;
                transform.rotation = Quaternion.LookRotation(transform.position - _cam.position);
            }
            if (Time.time >= _stepAt && _step < 4)
            {
                _step++;
                _stepAt = Time.time + StepSeconds;
                bool go = _step == 3;
                if (_step <= 3)
                {
                    _text.text = go ? "GO!" : (3 - _step).ToString();
                    _text.color = go ? HoloUi.Go : HoloUi.Accent;
                    _voice.PlayOneShot(go ? HoloUi.Confirm : HoloUi.Tick, go ? 1f : 0.9f);
                    transform.localScale = Vector3.one * 1.6f; // pop, then settle
                }
                if (_step == 4) { Debug.Log("ZIPTIDE: PVP_COUNTDOWN go"); Destroy(gameObject, 0.1f); }
            }
            transform.localScale = Vector3.Lerp(transform.localScale, Vector3.one, 1f - Mathf.Exp(-Time.deltaTime * 10f));
        }

        private void OnDestroy() { if (_instance == this) _instance = null; }
    }

    /// <summary>
    /// Hit markers (SIDE_GAMES_30 #13): when MY weapon lands on a bot, a mirrored Spike or another
    /// player, a small "HIT" pops at the impact and floats up; a takedown shows "DOWN!". Only for the
    /// local player's own hits (the same-frame <see cref="PvpHitSource"/> report says who fired).
    /// </summary>
    public sealed class PvpHitMarker : MonoBehaviour
    {
        private TextMesh _text;
        private float _born;
        private Color _color;
        private static AudioSource _voice;

        /// <summary>Call from a target's ReceiveHit; shows only if the local player (index 0) fired.</summary>
        public static void ShowIfMine(Vector3 point, bool down)
        {
            if (PvpHitSource.Current != 0) return;
            var go = new GameObject("__HitMarker");
            go.transform.position = point;
            var m = go.AddComponent<PvpHitMarker>();
            m._color = down ? HoloUi.Accent : HoloUi.Text;
            m._text = HoloUi.Label(go.transform, down ? "DOWN!" : "HIT", Vector3.zero, down ? 0.07f : 0.045f, m._color, title: true);
            m._born = Time.time;
            if (_voice == null)
            {
                var v = new GameObject("__HitMarkerVoice");
                Object.DontDestroyOnLoad(v);
                _voice = v.AddComponent<AudioSource>();
                _voice.playOnAwake = false;
                _voice.spatialBlend = 0f;
                _voice.volume = 0.55f;
            }
            _voice.pitch = down ? 0.8f : 1.25f;
            _voice.PlayOneShot(down ? HoloUi.Confirm : HoloUi.Tick);
        }

        private void Update()
        {
            float age = Time.time - _born;
            transform.position += Vector3.up * Time.deltaTime * 0.35f;
            var cam = Camera.main;
            if (cam != null) transform.rotation = Quaternion.LookRotation(transform.position - cam.transform.position);
            float fade = Mathf.Clamp01(1f - (age - 0.35f) / 0.35f);
            if (_text != null) { var c = _color; c.a = fade; _text.color = c; }
            if (age > 0.75f) Destroy(gameObject);
        }
    }
}
