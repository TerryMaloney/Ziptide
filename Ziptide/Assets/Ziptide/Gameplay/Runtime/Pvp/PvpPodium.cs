using UnityEngine;
using Ziptide.Multiplayer;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// End-of-match card (SIDE_GAMES_30 #14): when a match ends, a holo panel appears in front of the player
    /// with the winner, every combatant's score and REMATCH / CLOSE tiles, instead of one HUD line. It
    /// disappears when the rematch starts (the director auto-rematches after its delay). Online it uses seat
    /// labels (P1..P4); solo it lists YOU and the Spikes. Ensured by <see cref="PvpHud"/>.
    /// </summary>
    public sealed class PvpPodium : MonoBehaviour
    {
        private PvpMatchDirector _dir;
        private Transform _card;
        private TextMesh _timer;
        private float _rematchAt;

        public static PvpPodium Ensure()
        {
            var existing = FindFirstObjectByType<PvpPodium>();
            return existing != null ? existing : new GameObject("__PvpPodium").AddComponent<PvpPodium>();
        }

        private void Start()
        {
            _dir = PvpMatchDirector.Instance;
            if (_dir == null) return;
            _dir.MatchEnded += Show;
            _dir.MatchRestarted += Hide;
        }

        private void OnDestroy()
        {
            if (_dir == null) return;
            _dir.MatchEnded -= Show;
            _dir.MatchRestarted -= Hide;
        }

        private void Show(int winnerIndex)
        {
            Hide();
            var cam = Camera.main;
            if (cam == null || _dir == null) return;
            Vector3 fwd = Vector3.ProjectOnPlane(cam.transform.forward, Vector3.up).normalized;
            if (fwd.sqrMagnitude < 0.01f) fwd = Vector3.forward;
            transform.position = cam.transform.position + fwd * 2.1f + Vector3.down * 0.15f;
            transform.rotation = Quaternion.LookRotation(fwd);

            bool online = PvpNetHub.InSeatedRoom;
            int me = PvpNetHub.LocalSeat;
            string headline = winnerIndex == 0 ? "YOU WIN!" : online
                ? NetSlots.Label(NetSlots.SeatOf(winnerIndex, me)) + " WINS" : "SPIKES WIN";
            _card = HoloUi.Panel(transform, "PodiumCard", Vector3.zero, 1.3f, 0.95f, headline, "MATCH OVER");

            // One line per combatant, highest first.
            int n = _dir.PlayerCount;
            var order = new System.Collections.Generic.List<int>();
            for (int i = 0; i < n; i++)
                if (!online || System.Array.IndexOf(PvpNetHub.Roster, NetSlots.SeatOf(i, me)) >= 0) order.Add(i);
            order.Sort((a, b) => _dir.Score(b).CompareTo(_dir.Score(a)));
            float y = 0.3f;
            foreach (int i in order)
            {
                string who = i == 0 ? "YOU" : online ? NetSlots.Label(NetSlots.SeatOf(i, me)) : "SPIKE " + i;
                var c = i == winnerIndex ? HoloUi.Accent : (i == 0 ? HoloUi.Text : HoloUi.TextDim);
                HoloUi.Label(_card, who, new Vector3(-0.35f, y, -0.012f), 0.04f, c, title: true, anchor: TextAnchor.MiddleLeft);
                HoloUi.Label(_card, _dir.Score(i).ToString(), new Vector3(0.4f, y, -0.012f), 0.045f, c, title: true);
                y -= 0.12f;
            }

            HoloTile.Create(_card, "REMATCH", "play again now", new Vector3(-0.3f, -0.36f, -0.01f), 0.5f, 0.2f,
                () => { Debug.Log("ZIPTIDE: PODIUM_REMATCH"); _dir.RematchNow(); }, HoloTile.Look.Go);
            HoloTile.Create(_card, "CLOSE", "back to the arena", new Vector3(0.3f, -0.36f, -0.01f), 0.5f, 0.2f, Hide);
            _timer = HoloUi.Label(_card, "", new Vector3(0f, -0.52f, -0.012f), 0.022f, HoloUi.TextDim);
            _rematchAt = Time.time + _dir.rematchDelay;
            Debug.Log("ZIPTIDE: PODIUM_SHOW winner=" + winnerIndex);
        }

        private void Update()
        {
            if (_timer != null) _timer.text = "next match in " + Mathf.Max(0, Mathf.CeilToInt(_rematchAt - Time.time));
        }

        private void Hide()
        {
            if (_card != null) Destroy(_card.gameObject);
            _card = null;
            _timer = null;
        }
    }

    /// <summary>
    /// Health pips over a Spike's head (SIDE_GAMES_30 #18): one small glowing bar per hit point, green →
    /// amber → red as it drops, always turned toward the player. Hidden while the bot is down.
    /// </summary>
    public sealed class PvpHealthPips : MonoBehaviour
    {
        private Renderer[] _pips;

        public static PvpHealthPips Attach(Transform bot, int max, float height)
        {
            var go = new GameObject("HealthPips");
            go.transform.SetParent(bot, false);
            go.transform.localPosition = new Vector3(0f, height, 0f);
            var p = go.AddComponent<PvpHealthPips>();
            max = Mathf.Clamp(max, 1, 10);
            p._pips = new Renderer[max];
            float w = 0.07f, gap = 0.02f, span = max * w + (max - 1) * gap;
            for (int i = 0; i < max; i++)
                p._pips[i] = HoloUi.Slab(go.transform, "Pip", new Vector3(-span * 0.5f + w * 0.5f + i * (w + gap), 0f, 0f),
                    new Vector3(w, 0.025f, 0.01f), HoloUi.Go);
            return p;
        }

        public void Set(int health)
        {
            if (_pips == null) return;
            gameObject.SetActive(health > 0);
            float frac = health / (float)_pips.Length;
            Color on = frac > 0.6f ? HoloUi.Go : frac > 0.3f ? HoloUi.Accent : HoloUi.Lock * 1.6f;
            for (int i = 0; i < _pips.Length; i++)
                HoloUi.Tint(_pips[i], i < health ? on : HoloUi.Glass);
        }

        private void LateUpdate()
        {
            var cam = Camera.main;
            if (cam == null) return;
            Vector3 d = transform.position - cam.transform.position;
            d.y = 0f;
            if (d.sqrMagnitude > 0.0001f) transform.rotation = Quaternion.LookRotation(d);
        }
    }
}
