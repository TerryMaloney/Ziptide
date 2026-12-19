using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// A Ziptide holo button (<see cref="HoloUi"/>): dark glass face on a glowing rim, an accent tab on
    /// the left that lights when selected, a title line and an optional sub line. It lifts toward the
    /// pointing hand on hover (with a tick + light buzz), presses in and flashes on select (confirm +
    /// firm buzz), and builds in with a short staggered fly-in. The root is unscaled; only its parts are.
    /// The collider is a box on the root, so XRI ray hover/select works like the old cube tiles.
    /// </summary>
    public sealed class HoloTile : MonoBehaviour
    {
        public enum Look { Normal, Go, Live }

        private Renderer _rim, _face, _tab;
        private TextMesh _title, _sub;
        private Transform _body;
        private System.Action _onSelect;
        private AudioSource _voice;
        private Look _look;
        private bool _hover, _selected, _locked;
        private float _pressUntil, _flashUntil, _appearAt;
        private float _z, _scale = 0.01f;
        private float _w, _h;

        public bool Selected => _selected;
        public string Title => _title != null ? _title.text : "";

        public static HoloTile Create(Transform parent, string title, string sub, Vector3 localPos, float w, float h,
            System.Action onSelect, Look look = Look.Normal, float appearDelay = 0f)
        {
            var go = new GameObject("Holo_" + title.Replace(' ', '_'));
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            var tile = go.AddComponent<HoloTile>();
            tile.Build(title, sub, w, h, onSelect, look, appearDelay);
            return tile;
        }

        private void Build(string title, string sub, float w, float h, System.Action onSelect, Look look, float delay)
        {
            _w = w; _h = h; _onSelect = onSelect; _look = look;
            _appearAt = Time.time + delay;

            var box = gameObject.AddComponent<BoxCollider>();
            box.size = new Vector3(w, h, 0.05f);

            _body = new GameObject("Body").transform;
            _body.SetParent(transform, false);
            _rim = HoloUi.Slab(_body, "Rim", new Vector3(0f, 0f, 0.006f), new Vector3(w, h, 0.02f), HoloUi.RimDim);
            _face = HoloUi.Slab(_body, "Face", new Vector3(0f, 0f, -0.002f), new Vector3(w - 0.014f, h - 0.014f, 0.02f), HoloUi.Glass);
            _tab = HoloUi.Slab(_body, "Tab", new Vector3(-w * 0.5f + 0.018f, 0f, -0.014f), new Vector3(0.012f, h * 0.62f, 0.004f), HoloUi.RimDim);

            bool hasSub = !string.IsNullOrEmpty(sub);
            // Auto-fit: Orbitron is wide (~0.92 cap-height per glyph), Jura narrower (~0.55).
            float titleH = Mathf.Min(0.03f, h * 0.17f, (w - 0.08f) / (Mathf.Max(6, title.Length) * 0.92f));
            _title = HoloUi.Label(_body, title, new Vector3(0.01f, hasSub ? h * 0.14f : 0f, -0.016f),
                titleH, HoloUi.Text, title: true);
            if (hasSub)
                _sub = HoloUi.Label(_body, sub, new Vector3(0.01f, -h * 0.22f, -0.016f),
                    Mathf.Min(0.026f, h * 0.12f, (w - 0.06f) / (Mathf.Max(10, sub.Length) * 0.55f)), HoloUi.TextDim);

            var interactable = gameObject.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>();
            var mgr = FindFirstObjectByType<XRInteractionManager>();
            if (mgr != null) interactable.interactionManager = mgr;
            interactable.hoverEntered.AddListener(args =>
            {
                _hover = true;
                Voice()?.PlayOneShot(HoloUi.Tick, 0.5f);
                HoloUi.Buzz(args.interactorObject as Object, 0.12f, 0.02f);
            });
            interactable.hoverExited.AddListener(_ => _hover = false);
            interactable.selectEntered.AddListener(args =>
            {
                _pressUntil = Time.time + 0.12f;
                _flashUntil = Time.time + 0.18f;
                Voice()?.PlayOneShot(_locked ? HoloUi.Deny : HoloUi.Confirm, 0.8f);
                HoloUi.Buzz(args.interactorObject as Object, _locked ? 0.25f : 0.5f, _locked ? 0.08f : 0.05f);
                Debug.Log("ZIPTIDE: HOLO_SELECT tile=" + gameObject.name + (_locked ? " locked" : ""));
                _onSelect?.Invoke();
            });
            Paint();
        }

        private AudioSource Voice()
        {
            if (_voice == null && transform.parent != null) _voice = HoloUi.VoiceFor(transform.parent);
            return _voice;
        }

        public void SetSelected(bool on) { if (_selected != on) { _selected = on; Paint(); } }
        public void SetLocked(bool on, string why = null)
        {
            _locked = on;
            if (_sub != null && why != null) _sub.text = why;
            Paint();
        }
        public void SetLook(Look look) { if (_look != look) { _look = look; Paint(); } }
        public void SetTitle(string text) { if (_title != null) _title.text = text; }
        public void SetSub(string text) { if (_sub != null) _sub.text = text; }

        private void Update()
        {
            // Build-in: fly forward from 15 cm behind the board and grow, staggered by the board.
            bool shown = Time.time >= _appearAt;
            float targetScale = shown ? (_hover && !_locked ? 1.045f : 1f) : 0.01f;
            float targetZ = !shown ? 0.15f : Time.time < _pressUntil ? 0.012f : (_hover && !_locked ? -0.035f : 0f);
            float k = 1f - Mathf.Exp(-Time.deltaTime * 18f);
            _scale = Mathf.Lerp(_scale, targetScale, k);
            _z = Mathf.Lerp(_z, targetZ, k);
            _body.localScale = new Vector3(_scale, _scale, 1f);
            _body.localPosition = new Vector3(0f, 0f, _z);
            if (_hover || Time.time < _flashUntil + 0.05f) Paint();
        }

        private void Paint()
        {
            if (_rim == null) return;
            bool flash = Time.time < _flashUntil;
            Color rim, face, tab, text = HoloUi.Text;
            if (_locked)
            {
                rim = HoloUi.Lock * 0.6f; face = HoloUi.Glass; tab = HoloUi.Lock; text = HoloUi.TextDim;
            }
            else if (_selected || _look == Look.Live)
            {
                rim = HoloUi.Accent; face = HoloUi.AccentGlass; tab = HoloUi.Accent;
            }
            else if (_look == Look.Go)
            {
                rim = HoloUi.Go; face = new Color(0.03f, 0.14f, 0.08f); tab = HoloUi.Go;
            }
            else
            {
                rim = _hover ? HoloUi.Rim : HoloUi.RimDim; face = _hover ? HoloUi.GlassHover : HoloUi.Glass;
                tab = _hover ? HoloUi.Rim : HoloUi.RimDim;
            }
            if (_hover && !_locked) rim = Color.Lerp(rim, Color.white, 0.25f);
            if (flash) { rim = Color.white; face = Color.Lerp(face, rim, 0.35f); }
            HoloUi.Tint(_rim, rim);
            HoloUi.Tint(_face, face);
            HoloUi.Tint(_tab, tab);
            if (_title != null) _title.color = text;
        }
    }
}
