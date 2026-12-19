using System.Collections.Generic;
using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit;
using Ziptide.Multiplayer;
using Ziptide.Multiplayer.Modes;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// THE MATCH BOARD (M7a A3-scene) — a physical panel near the arena spawn: pick a MODE, a bot
    /// DIFFICULTY, a bot COUNT, then hit START. Tiles are XRSimpleInteractables (the travel-door
    /// idiom: ray-select, hover tint) built entirely at runtime, so the patcher only places this one
    /// component. Selection writes <see cref="ArenaMatchConfig"/> (static — survives restarts) and
    /// START routes through <see cref="PvpModeDirector.Restart"/>. Arena choice stays with the travel
    /// doors — this board is everything else.
    /// </summary>
    public class ArenaLobbyBoard : MonoBehaviour
    {
        private const float TileW = 0.55f, TileH = 0.28f, TileGap = 0.08f, RowGap = 0.14f;

        private static readonly Color PanelColor = new Color(0.10f, 0.12f, 0.15f);
        private static readonly Color TileColor = new Color(0.16f, 0.30f, 0.38f);
        private static readonly Color TileHover = new Color(0.24f, 0.44f, 0.55f);
        private static readonly Color TileSelected = new Color(0.90f, 0.70f, 0.18f);
        private static readonly Color StartColor = new Color(0.18f, 0.55f, 0.28f);
        private static readonly Color LabelColor = new Color(0.88f, 0.94f, 1f);

        private struct Tile { public Renderer R; public int Row; public int Col; }
        private readonly List<Tile> _tiles = new List<Tile>();
        private int _selMode, _selDiff = 1, _selBots; // defaults: Deathmatch / regular / 1 bot

        private static readonly (string label, PvpModeKind kind)[] Modes =
        {
            ("DEATHMATCH", PvpModeKind.Deathmatch),
            ("GUN GAME", PvpModeKind.GunGame),
            ("KOTH", PvpModeKind.KingOfTheHill),
            ("FRAGMENT", PvpModeKind.FragmentRush),
            ("HORDE", PvpModeKind.Horde),
        };

        // "How this mode works", shown beside the board for the SELECTED mode (Test Day 1:
        // "we need a really good looking menu somewhere that explains how the games work").
        private static readonly string[] ModeRules =
        {
            "Down the bots with any weapon.\nFirst to the score cap wins.",
            "Each down unlocks a new pickup.\nWatch for the ring. First to 7 wins.",
            "Hold the marked zone to bank time.\nMost zone time when it ends wins.",
            "Grab the fragment and KEEP it.\nCarrying scores; dropping stops it.",
            "Drone waves, rising pressure.\nSurvive and clear every wave.",
        };
        private TextMesh _rules;
        private TextMesh _netLabel;
        private Renderer _onlineTile;
        private Renderer _coopTile;
        private static readonly Color OnlineColor = new Color(0.20f, 0.30f, 0.55f);
        private static readonly Color OnlineLive = new Color(0.90f, 0.55f, 0.20f);
        private static readonly string[] Difficulties = { "rookie", "regular", "veteran", "nightmare" };
        private static readonly string[] BotCounts = { "1 BOT", "2 BOTS", "3 BOTS" };

        private void Start()
        {
            Build();
        }

        private void Build()
        {
            // Backboard
            float w = Modes.Length * (TileW + TileGap) + TileGap;
            float h = 4f * (TileH + RowGap) + 0.5f;
            var panel = GameObject.CreatePrimitive(PrimitiveType.Cube);
            panel.name = "BoardPanel";
            panel.transform.SetParent(transform, false);
            panel.transform.localPosition = new Vector3(0f, 1.5f, 0.03f);
            panel.transform.localScale = new Vector3(w, h, 0.05f);
            panel.GetComponent<Collider>().enabled = false;
            Paint(panel, PanelColor);

            // characterSize multiplies fontSize(64): 0.09/0.045 rendered ~6x oversize, sprawling
            // every label across its neighbors (Test Day 1: "text that runs on top of other text").
            MakeLabel("PROVING FLOORS", new Vector3(0f, 1.5f + h / 2f + 0.12f, 0f), 0.022f);

            BuildRow(0, Row(0), ModeLabels());
            BuildRow(1, Row(1), UpperAll(Difficulties));
            BuildRow(2, Row(2), BotCounts);
            BuildStart(new Vector3(0f, Row(3), 0f));
            BuildOnline(new Vector3(1.5f * TileW + TileGap, Row(3), 0f));
            BuildDaily(new Vector3(-1.5f * TileW - TileGap, Row(3), 0f));

            // The "how this mode works" side panel — live text for the selected mode.
            var rulesPanel = GameObject.CreatePrimitive(PrimitiveType.Cube);
            rulesPanel.name = "RulesPanel";
            rulesPanel.transform.SetParent(transform, false);
            rulesPanel.transform.localPosition = new Vector3(w * 0.5f + 0.85f, 1.5f, 0.03f);
            rulesPanel.transform.localScale = new Vector3(1.35f, 1.1f, 0.05f);
            rulesPanel.GetComponent<Collider>().enabled = false;
            Paint(rulesPanel, PanelColor);
            MakeLabel("HOW IT WORKS", new Vector3(w * 0.5f + 0.85f, 1.5f + 0.68f, 0f), 0.014f);
            var rulesGo = MakeLabel("", new Vector3(w * 0.5f + 0.85f, 1.5f, -0.05f), 0.01f);
            _rules = rulesGo.GetComponent<TextMesh>();

            RefreshTints();
        }

        private static float Row(int i) => 2.35f - i * (TileH + RowGap);

        private static string[] ModeLabels()
        {
            var l = new string[Modes.Length];
            for (int i = 0; i < Modes.Length; i++) l[i] = Modes[i].label;
            return l;
        }

        private static string[] UpperAll(string[] src)
        {
            var l = new string[src.Length];
            for (int i = 0; i < src.Length; i++) l[i] = src[i].ToUpperInvariant();
            return l;
        }

        private void BuildRow(int row, float y, string[] labels)
        {
            float startX = -(labels.Length - 1) * (TileW + TileGap) * 0.5f;
            for (int col = 0; col < labels.Length; col++)
            {
                int r = row, c = col;
                var tile = MakeTile(labels[col], new Vector3(startX + col * (TileW + TileGap), y, 0f),
                    TileColor, () => OnPick(r, c));
                _tiles.Add(new Tile { R = tile, Row = row, Col = col });
            }
        }

        private void BuildStart(Vector3 pos)
        {
            MakeTile("START MATCH", pos, StartColor, () =>
            {
                ArenaMatchConfig.Mode = Modes[_selMode].kind;
                ArenaMatchConfig.Difficulty = Difficulties[_selDiff];
                ArenaMatchConfig.BotCount = _selBots + 1;
                ArenaMatchConfig.DailyChallenge = false; // a normal match — the daily is its own tile
                Debug.Log("ZIPTIDE: LOBBY_START mode=" + ArenaMatchConfig.Mode
                    + " difficulty=" + ArenaMatchConfig.Difficulty + " bots=" + ArenaMatchConfig.BotCount);
                PvpModeDirector.Instance?.Restart();
            }, wide: true);
        }

        /// <summary>A5 (MP100 #62): today's challenge — a deterministic mode/difficulty combo,
        /// identical for every player on the same UTC day; winning it pays a bonus once per day
        /// (the progression runtime enforces the once). Locked difficulties fall back to Regular
        /// so a fresh player always has a daily they can actually run.</summary>
        private void BuildDaily(Vector3 pos)
        {
            MakeTile("DAILY RUN", pos, new Color(0.85f, 0.68f, 0.22f), () =>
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
                Debug.Log("ZIPTIDE: LOBBY_DAILY day=" + day + " mode=" + ArenaMatchConfig.Mode
                    + " difficulty=" + diff);
                PvpModeDirector.Instance?.Restart();
            });
        }

        // A6.2 — the ONLINE toggle: up to four headsets in the SAME arena press it and land in one room
        // (one room per arena scene, so players in different arenas never ghost into each other). Seated
        // online play is human-vs-human deathmatch (PvpNetSession). Photon-free here: StartOnline
        // no-ops gracefully in a build without netcode.
        private void BuildOnline(Vector3 pos)
        {
            _onlineTile = MakeTile("GO ONLINE", pos, OnlineColor, () =>
            {
                if (Ziptide.Multiplayer.PvpNetHub.IsOnline)
                {
                    Ziptide.Multiplayer.PvpNetHub.StopOnline();
                    Debug.Log("ZIPTIDE: LOBBY_ONLINE_STOP");
                }
                else
                {
                    PvpOnlinePresence.Ensure();
                    PvpNetSession.Ensure();
                    string room = PvpNetSession.RoomFor(gameObject.scene.name);
                    bool ok = Ziptide.Multiplayer.PvpNetHub.StartOnline(room);
                    Debug.Log("ZIPTIDE: LOBBY_ONLINE_START room=" + room + " ok=" + ok);
                }
            });
            // TEAM vs SPIKES: anyone in the room flips it, the whole room follows (PvpNetSession.SetCoop).
            _coopTile = MakeTile("TEAM vs SPIKES", pos + new Vector3(0f, -(TileH + RowGap) - 0.12f, 0f), OnlineColor, () =>
            {
                var session = PvpNetSession.Ensure();
                session.SetCoop(!PvpNetSession.CoopOnline);
                Debug.Log("ZIPTIDE: LOBBY_COOP on=" + PvpNetSession.CoopOnline);
            });
            var netGo = MakeLabel("", pos + new Vector3(0f, -0.22f, -0.05f), 0.009f);
            _netLabel = netGo.GetComponent<TextMesh>();
        }

        private float _nextProbeAt;

        private void Update()
        {
            if (_netLabel != null)
                _netLabel.text = "NET: " + Ziptide.Multiplayer.PvpNetHub.Status
                    + (Ziptide.Multiplayer.PvpNetHub.IsOnline ? "" : "\nPlay together: everyone in this arena presses GO ONLINE");
            if (_onlineTile != null)
                Paint(_onlineTile.gameObject, Ziptide.Multiplayer.PvpNetHub.IsOnline ? OnlineLive : OnlineColor);
            if (_coopTile != null)
                Paint(_coopTile.gameObject, PvpNetSession.CoopOnline ? OnlineLive : OnlineColor);

            // DS-09 evidence (log-only, 1 Hz, only while a ray points near the board): what the ray
            // ACTUALLY hits + board facing. Distinguishes facing/occlusion/layer/manager faults —
            // the forensic-required capture before any behavior change.
            if (Time.unscaledTime >= _nextProbeAt)
            {
                _nextProbeAt = Time.unscaledTime + 1f;
                ProbeAim();
            }
        }

        private void ProbeAim()
        {
            var cam = Camera.main;
            foreach (var ray in FindObjectsOfType<UnityEngine.XR.Interaction.Toolkit.Interactors.XRRayInteractor>())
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
                    return; // the tile stays dark — the ladder is the message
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
                bool sel = (t.Row == 0 && t.Col == _selMode)
                        || (t.Row == 1 && t.Col == _selDiff)
                        || (t.Row == 2 && t.Col == _selBots);
                bool locked = t.Row == 1 && DiffLocked(t.Col);
                if (t.R != null)
                    Paint(t.R.gameObject, locked ? TileColor * 0.35f : sel ? TileSelected : TileColor);
            }
            if (_rules != null && _selMode >= 0 && _selMode < ModeRules.Length)
                _rules.text = ModeRules[_selMode];
        }

        // ── Construction helpers (the travel-door idiom) ─────────────────────────────────────────
        private Renderer MakeTile(string label, Vector3 localPos, Color color, System.Action onSelect, bool wide = false)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = "Tile_" + label.Replace(' ', '_');
            go.transform.SetParent(transform, false);
            go.transform.localPosition = localPos;
            go.transform.localScale = new Vector3(wide ? TileW * 2f : TileW, TileH, 0.06f);
            Paint(go, color);

            var interactable = go.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>();
            var mgr = FindObjectOfType<XRInteractionManager>();
            if (mgr != null) interactable.interactionManager = mgr;
            var r = go.GetComponent<Renderer>();
            // DS-09 evidence (log-only): hover/select with the BOUND manager instance — a tile bound
            // to a stale/duplicate XRInteractionManager is one candidate for "can't select".
            interactable.selectEntered.AddListener(_ =>
            {
                Debug.Log("ZIPTIDE: BOARD_PROBE evt=select tile=" + go.name
                    + " mgr=" + (interactable.interactionManager != null
                        ? interactable.interactionManager.GetInstanceID().ToString() : "NONE")
                    + " layer=" + go.layer);
                onSelect();
            });
            interactable.hoverEntered.AddListener(_ =>
            {
                Debug.Log("ZIPTIDE: BOARD_PROBE evt=hover tile=" + go.name
                    + " mgr=" + (interactable.interactionManager != null
                        ? interactable.interactionManager.GetInstanceID().ToString() : "NONE"));
                Paint(go, TileHover);
            });
            interactable.hoverExited.AddListener(_ => RefreshTintsAndStart(go, color));

            MakeLabel(label, localPos + new Vector3(0f, 0f, -0.05f), 0.011f);
            return r;
        }

        private void RefreshTintsAndStart(GameObject go, Color baseColor)
        {
            // Hover-exit restores: selected tiles re-tint gold via RefreshTints; START keeps its green.
            if (go.name == "Tile_START_MATCH") Paint(go, baseColor);
            else RefreshTints();
        }

        private GameObject MakeLabel(string text, Vector3 localPos, float size)
        {
            var go = new GameObject("Label_" + text.Replace(' ', '_'));
            go.transform.SetParent(transform, false);
            go.transform.localPosition = localPos;
            go.transform.localScale = Vector3.one; // TextMesh scale stays neutral (stretch gotcha)
            var tm = go.AddComponent<TextMesh>();
            tm.text = text;
            tm.characterSize = size;
            tm.fontSize = 64;
            tm.anchor = TextAnchor.MiddleCenter;
            tm.alignment = TextAlignment.Center;
            tm.color = LabelColor;
            return go;
        }

        private static void Paint(GameObject go, Color c)
        {
            ItemFactory.ApplyURPColor(go, c);
            var r = go.GetComponent<Renderer>();
            if (r != null) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }
    }
}
