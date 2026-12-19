using UnityEngine;
using Ziptide.Multiplayer;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// Minimal PvP HUD: health + score floating in the lower view. Built from a TextMesh (avoids the TMP
    /// import issues that have bitten the dev menu) and billboarded to the camera each frame. Scene-scoped.
    /// </summary>
    public class PvpHud : MonoBehaviour
    {
        private Transform _cam;
        private TextMesh _text;
        private PvpPlayer _player;
        private bool _snapped;

        private void Start()
        {
            var rig = FindObjectOfType<PlayerRigPersistence>();
            if (rig != null) _cam = rig.GetComponentInChildren<Camera>()?.transform;
            if (_cam == null && Camera.main != null) _cam = Camera.main.transform;
            _player = FindObjectOfType<PvpPlayer>();
            BuildText();
            PvpPodium.Ensure(); // end-of-match card (SIDE_GAMES_30 #14)
        }

        private void BuildText()
        {
            var go = new GameObject("PvpHudText");
            go.transform.SetParent(transform, false);
            _text = go.AddComponent<TextMesh>();
            _text.characterSize = 0.012f;
            _text.fontSize = 64;
            _text.anchor = TextAnchor.MiddleCenter;
            _text.alignment = TextAlignment.Center;
            _text.color = new Color(0.85f, 0.95f, 1f);
        }

        private void Update()
        {
            if (_cam == null || _text == null) return;

            // An instrument, not a blindfold (Test Day 1: "massive, right up in your face,
            // blocking most of my view"): ~1.6 m out, ~28 degrees below gaze, smaller glyphs,
            // and a lazy follow so it trails the view instead of riding glued to it.
            Vector3 target = _cam.position + _cam.forward * 1.6f - _cam.up * 0.85f;
            _text.transform.position = _snapped
                ? Vector3.Lerp(_text.transform.position, target, Time.deltaTime * 5f)
                : target;
            _snapped = true;
            _text.transform.rotation = Quaternion.LookRotation(_text.transform.position - _cam.position);

            var dir = PvpMatchDirector.Instance;
            int hp = _player != null && _player.Combatant != null ? _player.Combatant.Health : PvpRules.MaxHealth;

            // "You 3 - 1 Bots" sums every opponent so N-way FFA stays one readable number.
            int you = dir != null ? dir.Score(0) : 0;
            int opp = 0;
            if (dir != null)
                for (int i = 1; i < dir.PlayerCount; i++) opp += dir.Score(i);

            string modeLine = PvpModeDirector.Instance != null && PvpModeDirector.Instance.StatusLine.Length > 0
                ? "\n" + PvpModeDirector.Instance.StatusLine : "";

            if (PvpNetHub.InSeatedRoom)
            {
                _text.text = OnlineBoard(dir, hp, modeLine);
                return;
            }

            _text.text = "PROVING FLOORS\nHP " + hp + "/" + PvpRules.MaxHealth + "    You " + you + " - " + opp
                + (dir != null && dir.PlayerCount > 2 ? " Bots" : " Bot")
                + modeLine
                + (dir != null && dir.Phase == PvpPhase.Ended
                    ? "\nWINNER: " + (dir.Match.WinnerIndex == 0 ? "YOU" : "BOT") : "");
        }

        /// <summary>Family arena: one line per seat in the room ("P1 3  P2 5 (you)  P3 1"), the winner
        /// by seat label, and the session's join/leave banner.</summary>
        private static string OnlineBoard(PvpMatchDirector dir, int hp, string modeLine)
        {
            int me = PvpNetHub.LocalSeat;
            if (PvpNetSession.CoopOnline)
            {
                var team = new System.Text.StringBuilder("TEAM vs SPIKES  -  YOU ARE ").Append(NetSlots.Label(me))
                    .Append("  (").Append(PvpNetHub.Roster.Length).Append(" players)");
                team.Append("\nHP ").Append(hp).Append('/').Append(PvpRules.MaxHealth).Append(modeLine);
                string b = PvpNetSession.Instance != null ? PvpNetSession.Instance.Banner : "";
                if (b.Length > 0) team.Append('\n').Append(b);
                return team.ToString();
            }
            var sb = new System.Text.StringBuilder("FAMILY ARENA  -  YOU ARE ").Append(NetSlots.Label(me));
            sb.Append("\nHP ").Append(hp).Append('/').Append(PvpRules.MaxHealth).Append("   ");
            foreach (int seat in PvpNetHub.Roster)
            {
                int local = NetSlots.LocalIndexOf(seat, me);
                int score = dir != null ? dir.Score(local) : 0;
                sb.Append(' ').Append(NetSlots.Label(seat)).Append(' ').Append(score);
                if (seat == me) sb.Append("(you)");
                sb.Append(' ');
            }
            sb.Append(modeLine);
            if (dir != null && dir.Phase == PvpPhase.Ended)
            {
                int winnerSeat = NetSlots.SeatOf(dir.Match.WinnerIndex, me);
                sb.Append("\nWINNER: ").Append(winnerSeat == me ? "YOU!" : NetSlots.Label(winnerSeat));
            }
            string banner = PvpNetSession.Instance != null ? PvpNetSession.Instance.Banner : "";
            if (banner.Length > 0) sb.Append('\n').Append(banner);
            return sb.ToString();
        }
    }
}
