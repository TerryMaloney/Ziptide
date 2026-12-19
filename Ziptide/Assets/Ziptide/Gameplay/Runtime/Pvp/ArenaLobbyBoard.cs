using System.Collections.Generic;
using UnityEngine;
using Ziptide.Multiplayer;
using Ziptide.Multiplayer.Modes;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// THE MATCH BOARD (M7a A3-scene) — a physical panel near the arena spawn: pick a MODE, a bot
    /// DIFFICULTY, a bot COUNT, then hit START. Built at runtime on the Ziptide holo UI kit
    /// (<see cref="HoloUi"/>/<see cref="HoloTile"/>, 2026-12-19 redesign: dark glass, glowing rims, lift on
    /// hover, press on select, section headers, a live mode card), so the patcher only places this one
    /// component. Selection writes <see cref="ArenaMatchConfig"/> (static — survives restarts) and START
    /// routes through <see cref="PvpModeDirector.Restart"/>. Arena choice stays with the travel doors.
    /// </summary>
    public class ArenaLobbyBoard : MonoBehaviour
    {
        private const float TileW = 0.5f, TileH = 0.24f, Gap = 0.06f;
        private const float BoardY = 1.45f;

        private struct Tile { public HoloTile T; public int Row; public int Col; }
        private readonly List<Tile> _tiles = new List<Tile>();
        private int _selMode, _selDiff = 1, _selBots; // defaults: Deathmatch / regular / 1 bot

        private static readonly (string label, string sub, PvpModeKind kind)[] Modes =
        {
            ("DEATHMATCH", "first to the cap", PvpModeKind.Deathmatch),
            ("GUN GAME", "new gun every tag", PvpModeKind.GunGame),
            ("KING OF HILL", "hold the zone", PvpModeKind.KingOfTheHill),
            ("FRAGMENT", "carry it home", PvpModeKind.FragmentRush),
            ("HORDE", "survive the waves", PvpModeKind.Horde),
        };

        // "How this mode works", shown on the mode card for the SELECTED mode (Test Day 1:
        // "we need a really good looking menu somewhere that explains how the games work").
        private static readonly string[] ModeRules =
        {
            "Tag the Spikes with any weapon.\nFirst to the score cap wins.",
            "Every tag unlocks a new weapon.\nGrab it from the ring. First to 7 wins.",
            "Stand in the glowing zone to bank time.\nMost zone time wins.",
            "Grab the fragment and run it home.\nGet tagged and you drop it.",
            "Waves of Spikes and creatures.\nClear every wave to keep going.",
        };
        private static readonly string[] Difficulties = { "rookie", "regular", "veteran", "nightmare" };
        private static readonly string[] DiffSubs = { "easy aim", "fair fight", "sharp shooters", "no mercy" };
        private static readonly string[] BotCounts = { "1 SPIKE", "2 SPIKES", "3 SPIKES" };

        private TextMesh _cardTitle, _cardBody, _cardFoot;
        private TextMesh _netLabel;
        private HoloTile _start, _online, _coop;
        private float _nextProbeAt;

        private void Start()
        {
            Build();
        }

        private static float RowY(int i) => BoardY + 0.68f - i * (TileH + 0.12f);

        private void Build()
        {
            float w = Modes.Length * (TileW + Gap) - Gap + 0.16f;
            float h = 1.9f; // rows 0-3 plus the co-op tile under GO ONLINE, with header room
            HoloUi.Panel(transform, "BoardPanel", new Vector3(0f, BoardY + 0.04f, 0.03f), w, h,
                "PROVING FLOORS", "MATCH BOARD  //  point and pull the trigger");

            float delay = 0f;
            BuildRow(0, "MODE", ModeLabels(), ModeSubs(), ref delay);
            BuildRow(1, "DIFFICULTY", UpperAll(Difficulties), DiffSubs, ref delay);
            BuildRow(2, "OPPONENTS", BotCounts, null, ref delay);
            BuildActions(RowY(3), ref delay);

            // The mode card beside the board: big name, the rules, and the online hint.
            float cx = w * 0.5f + 0.78f;
            var card = HoloUi.Panel(transform, "ModeCard", new Vector3(cx, BoardY + 0.12f, 0.03f), 1.2f, 1.05f,
                "HOW IT WORKS", null);
            _cardTitle = HoloUi.Label(card, "", new Vector3(0f, 0.32f, -0.012f), 0.04f, HoloUi.Accent, title: true);
            _cardBody = HoloUi.Label(card, "", new Vector3(0f, 0.02f, -0.012f), 0.036f, HoloUi.Text);
            _cardFoot = HoloUi.Label(card, "", new Vector3(0f, -0.38f, -0.012f), 0.024f, HoloUi.TextDim);

            RefreshTints();
        }

        private static string[] ModeLabels() { var l = new string[Modes.Length]; for (int i = 0; i < l.Length; i++) l[i] = Modes[i].label; return l; }
        private static string[] ModeSubs() { var l = new string[Modes.Length]; for (int i = 0; i < l.Length; i++) l[i] = Modes[i].sub; return l; }

        private static string[] UpperAll(string[] src)
        {
            var l = new string[src.Length];
            for (int i = 0; i < src.Length; i++) l[i] = src[i].ToUpperInvariant();
            return l;
        }

        private void BuildRow(int row, string header, string[] labels, string[] subs, ref float delay)
        {
            float y = RowY(row);
            float rowW = Modes.Length * (TileW + Gap) - Gap;
            HoloUi.Label(transform, header, new Vector3(-rowW * 0.5f, y + TileH * 0.5f + 0.04f, -0.01f), 0.024f,
                HoloUi.Rim, title: true, anchor: TextAnchor.MiddleLeft);
            float startX = -(labels.Length - 1) * (TileW + Gap) * 0.5f;
            for (int col = 0; col < labels.Length; col++)
            {
                int r = row, c = col;
                var tile = HoloTile.Create(transform, labels[col], subs != null ? subs[col] : null,
                    new Vector3(startX + col * (TileW + Gap), y, 0f), TileW, TileH, () => OnPick(r, c),
                    appearDelay: delay);
                delay += 0.03f;
                _tiles.Add(new Tile { T = tile, Row = row, Col = col });
            }
        }

        private void BuildActions(float y, ref float delay)
        {
            float step = TileW + Gap;
            _start = HoloTile.Create(transform, "START MATCH", "-", new Vector3(0f, y, 0f), TileW * 2f + Gap, TileH + 0.04f, () =>
            {
                ArenaMatchConfig.Mode = Modes[_selMode].kind;
                ArenaMatchConfig.Difficulty = Difficulties[_selDiff];
                ArenaMatchConfig.BotCount = _selBots + 1;
                ArenaMatchConfig.DailyChallenge = false; // a normal match — the daily is its own tile
                Debug.Log("ZIPTIDE: LOBBY_START mode=" + ArenaMatchConfig.Mode
                    + " difficulty=" + ArenaMatchConfig.Difficulty + " bots=" + ArenaMatchConfig.BotCount);
                PvpModeDirector.Instance?.Restart();
            }, HoloTile.Look.Go, delay += 0.05f);

            HoloTile.Create(transform, "DAILY RUN", "today's challenge", new Vector3(-step * 2f, y, 0f), TileW, TileH,
                StartDaily, HoloTile.Look.Normal, delay += 0.03f);

            // A6.2 — the ONLINE toggle: up to four headsets in the SAME arena press it and land in one room
            // (one room per arena scene, so players in different arenas never ghost into each other). Photon-
            // free here: StartOnline no-ops gracefully in a build without netcode.
            _online = HoloTile.Create(transform, "GO ONLINE", "play together", new Vector3(step * 2f, y, 0f), TileW, TileH, () =>
            {
                if (PvpNetHub.IsOnline)
                {
                    PvpNetHub.StopOnline();
                    Debug.Log("ZIPTIDE: LOBBY_ONLINE_STOP");
                }
                else
                {
                    PvpOnlinePresence.Ensure();
                    PvpNetSession.Ensure();
                    string room = PvpNetSession.RoomFor(gameObject.scene.name);
                    bool ok = PvpNetHub.StartOnline(room);
                    Debug.Log("ZIPTIDE: LOBBY_ONLINE_START room=" + room + " ok=" + ok);
                }
            }, HoloTile.Look.Normal, delay += 0.03f);

            // TEAM vs SPIKES: anyone in the room flips it, the whole room follows (PvpNetSession.SetCoop).
            _coop = HoloTile.Create(transform, "TEAM vs SPIKES", "online co-op", new Vector3(step * 2f, y - TileH - 0.06f, 0f),
                TileW, TileH * 0.8f, () =>
                {
                    var session = PvpNetSession.Ensure();
                    session.SetCoop(!PvpNetSession.CoopOnline);
                    Debug.Log("ZIPTIDE: LOBBY_COOP on=" + PvpNetSession.CoopOnline);
                }, HoloTile.Look.Normal, delay += 0.03f);

            _netLabel = HoloUi.Label(transform, "", new Vector3(0f, y - TileH * 0.5f - 0.11f, -0.01f), 0.024f, HoloUi.TextDim);
        }

        /// <summary>A5 (MP100 #62): today's challenge — a deterministic mode/difficulty combo,
        /// identical for every player on the same UTC day; winning it pays a bonus once per day
        /// (the progression runtime enforces the once). Locked difficulties fall back to Regular
        /// so a fresh player always has a daily they can actually run.</summary>
        private void StartDaily()
        {
            int day = PvpProgression.UtcDayNumber(System.DateTimeOffset.UtcNow.ToUnixTimeSeconds());
            PvpProgression.PickDaily(day, 1, Modes.Length, out _, out int modeIdx, out string diff);
            int diffIdx = System.Array.IndexOf(Difficulties, diff);
            if (diffIdx < 0 || DiffLocked(diffIdx)) { diff = PvpProgression.Regular; diffIdx = 1; }
            _selMode = modeIdx;
            _selDiff = diffIdx;
            RefreshTints();
            ArenaMatchConfig.Mode = Modes[modeIdx].kind;
            ArenaMatchConfig.Difficulty = diff;
            ArenaMatchConfig.BotCount = _selBots + 1;
            ArenaMatchConfig.DailyChallenge = true;
            Debug.Log("ZIPTIDE: LOBBY_DAILY day=" + day + " mode=" + ArenaMatchConfig.Mode + " difficulty=" + diff);
            PvpModeDirector.Instance?.Restart();
        }

        private void Update()
        {
            bool online = PvpNetHub.IsOnline;
            if (_netLabel != null)
                _netLabel.text = online ? "NET  " + PvpNetHub.Status
                    : "PLAY TOGETHER: everyone in this arena presses GO ONLINE";
            if (_online != null)
            {
                _online.SetLook(online ? HoloTile.Look.Live : HoloTile.Look.Normal);
                _online.SetTitle(online ? "LEAVE ONLINE" : "GO ONLINE");
                _online.SetSub(online ? (PvpNetHub.LocalSeat >= 0 ? "you are " + NetSlots.Label(PvpNetHub.LocalSeat) : "connecting...") : "play together");
            }
            if (_coop != null)
            {
                _coop.SetLook(PvpNetSession.CoopOnline ? HoloTile.Look.Live : HoloTile.Look.Normal);
                _coop.SetSub(PvpNetSession.CoopOnline ? "ON - team vs bots" : "online co-op");
            }
            if (_cardFoot != null)
                _cardFoot.text = PvpNetHub.InSeatedRoom
                    ? (PvpNetSession.CoopOnline ? "ONLINE: everyone vs the Spikes" : "ONLINE: everyone vs everyone")
                    : "Solo vs Spike bots  //  GO ONLINE to play together";

            // DS-09 evidence (log-only, 1 Hz, only while a ray points near the board): what the ray
            // ACTUALLY hits + board facing. Distinguishes facing/occlusion/layer/manager faults.
            if (Time.unscaledTime >= _nextProbeAt)
            {
                _nextProbeAt = Time.unscaledTime + 1f;
                ProbeAim();
            }
        }

        private void ProbeAim()
        {
            var cam = Camera.main;
            foreach (var ray in FindObjectsByType<UnityEngine.XR.Interaction.Toolkit.Interactors.XRRayInteractor>(FindObjectsSortMode.None))
            {
                if (ray == null || !ray.isActiveAndEnabled) continue;
                Vector3 toBoard = transform.position - ray.transform.position;
                if (toBoard.sqrMagnitude > 36f) continue;                       // > 6 m away — not us
                if (Vector3.Angle(ray.transform.forward, toBoard) > 35f) continue; // not aiming near the board

                bool hit3d = ray.TryGetCurrent3DRaycastHit(out var hit);
                float facingDot = cam != null
                    ? Vector3.Dot(transform.forward, (cam.transform.position - transform.position).normalized)
                    : 0f;
                Debug.Log("ZIPTIDE: BOARD_PROBE evt=aim ray=" + ray.gameObject.name
                    + " hit=" + (hit3d ? PathOf(hit.collider) : "none")
                    + " layer=" + (hit3d && hit.collider != null ? hit.collider.gameObject.layer.ToString() : "-")
                    + " dist=" + (hit3d ? hit.distance.ToString("F2") : "-")
                    + " boardFacingDot=" + facingDot.ToString("F2"));
            }
        }

        private static string PathOf(Component c)
        {
            if (c == null) return "null";
            var sb = new System.Text.StringBuilder(c.name);
            for (var p = c.transform.parent; p != null; p = p.parent)
                sb.Insert(0, p.name + "/");
            return sb.ToString();
        }

        /// <summary>A5 (MP100 #61): the unlock ladder — Veteran and Nightmare rows are earned.
        /// Rookie/Regular are always open (col 0/1).</summary>
        private static bool DiffLocked(int col)
        {
            if (col < 2) return false;
            var profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            if (profile == null) return false; // no profile = dev context — never wall the tester
            return !profile.HasFlag(col == 2 ? PvpProgression.FlagVeteranUnlocked
                                             : PvpProgression.FlagNightmareUnlocked);
        }

        private void OnPick(int row, int col)
        {
            if (row == 0) _selMode = col;
            else if (row == 1)
            {
                if (DiffLocked(col))
                {
                    Debug.Log("ZIPTIDE: PVP_DIFF_LOCKED difficulty=" + Difficulties[col]
                        + " (win " + (col == 2 ? "3 Regular+" : "3 Veteran+") + " matches)");
                    return; // the tile stays red — the ladder is the message
                }
                _selDiff = col;
            }
            else if (row == 2) _selBots = col;
            RefreshTints();
        }

        private void RefreshTints()
        {
            foreach (var t in _tiles)
            {
                if (t.T == null) continue;
                bool sel = (t.Row == 0 && t.Col == _selMode)
                        || (t.Row == 1 && t.Col == _selDiff)
                        || (t.Row == 2 && t.Col == _selBots);
                bool locked = t.Row == 1 && DiffLocked(t.Col);
                t.T.SetLocked(locked, locked ? (t.Col == 2 ? "win 3 on Regular" : "win 3 on Veteran") : null);
                t.T.SetSelected(sel && !locked);
            }
            if (_start != null)
                _start.SetSub(Modes[_selMode].label + "  //  " + Difficulties[_selDiff].ToUpperInvariant()
                    + "  //  " + BotCounts[_selBots]);
            if (_cardTitle != null && _selMode >= 0 && _selMode < ModeRules.Length)
            {
                _cardTitle.text = Modes[_selMode].label;
                _cardBody.text = ModeRules[_selMode];
            }
        }
    }
}
