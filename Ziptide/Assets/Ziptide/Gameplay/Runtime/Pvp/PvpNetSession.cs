using UnityEngine;
using Ziptide.Multiplayer;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// FAMILY ARENA (A6.2) — real human-vs-human play for 2–4 headsets in one Photon room.
    ///
    /// Rules of the road:
    /// • Seats (P1..P4) are network ids; locally I am always combatant 0 and remote seats map to 1..3
    ///   (<see cref="NetSlots"/>). Translation happens only here.
    /// • Target-authoritative hits: my weapon hits a <see cref="RemotePvpTarget"/>, which sends a HitMsg to
    ///   that player's headset. Their headset applies it to its own <see cref="PvpPlayer"/>; if it kills, it
    ///   announces {killer, victim, killed=true} and every headset credits the same kill — scoreboards agree.
    /// • Shots are drawn on the other headsets as tracers from the shooter's reported muzzle.
    /// • Seated online = Deathmatch with no bots (<see cref="PvpModeDirector"/> reads InSeatedRoom), every
    ///   player spawns at their own seat marker, and the match restarts when someone joins or leaves.
    /// Scene-scoped: leaving the arena leaves the room, so nobody ghosts into another world.
    /// Logs ZIPTIDE: NET_SEATED / NET_HIT_SENT / NET_HIT_TAKEN / NET_KILL.
    /// </summary>
    public sealed class PvpNetSession : MonoBehaviour
    {
        public static PvpNetSession Instance { get; private set; }

        private IPvpTransport _bound;
        private PvpMatchDirector _dir;
        private PvpPlayer _player;
        private int _appliedSeat = -2;
        private string _appliedRoster = "";
        private float _bannerUntil;
        private string _banner = "";

        // ── TEAM vs SPIKES state ───────────────────────────────────────────────────────────────────
        /// <summary>Room rule: true = everyone together against host-run Spike waves; false = free-for-all.</summary>
        public static bool CoopOnline { get; private set; }

        /// <summary>Back to free-for-all (leaving online, tests).</summary>
        public static void ResetRoomRules() => CoopOnline = false;
        private IPvpCoopChannel _coop;
        private readonly System.Collections.Generic.Dictionary<int, CoopBotPuppet> _puppets =
            new System.Collections.Generic.Dictionary<int, CoopBotPuppet>();
        private PvpBot[] _hostBots = new PvpBot[0];
        private float _nextBotScan, _nextSnapshot, _nextWaveSend;
        private string _coopStatus = "";

        /// <summary>Wave line for non-host headsets (mirrored from the host).</summary>
        public string CoopStatus => _coopStatus;

        /// <summary>Room name for this arena: one room per scene so different arenas never mix.</summary>
        public static string RoomFor(string sceneName) => "ZIP-" + (string.IsNullOrEmpty(sceneName) ? "ARENA" : sceneName);

        /// <summary>A short line for the HUD ("P3 joined"), empty when nothing new happened.</summary>
        public string Banner => Time.time < _bannerUntil ? _banner : "";

        public static PvpNetSession Ensure()
        {
            if (Instance != null) return Instance;
            var go = new GameObject("__PvpNetSession");
            return go.AddComponent<PvpNetSession>();
        }

        private void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(this); return; }
            Instance = this;
        }

        private void OnEnable()
        {
            PvpNetHub.TransportChanged += Rebind;
            PvpNetHub.RosterChanged += OnRoster;
            PvpFireFeed.Fired += OnLocalFire;
            PvpBot.BoltFired += OnBotFired;
            Rebind(PvpNetHub.Active);
        }

        private void Start()
        {
            _dir = PvpMatchDirector.Instance;
            _player = FindObjectOfType<PvpPlayer>();
            if (_dir != null) _dir.KillScored += OnKillScored;
            OnRoster();
        }

        private void OnDisable()
        {
            PvpNetHub.TransportChanged -= Rebind;
            PvpNetHub.RosterChanged -= OnRoster;
            PvpFireFeed.Fired -= OnLocalFire;
            PvpBot.BoltFired -= OnBotFired;
            PvpBot.RemoteTargetPicker = null;
            ClearPuppets();
            Unbind();
        }

        private void OnDestroy()
        {
            if (_dir != null) _dir.KillScored -= OnKillScored;
            if (Instance == this) Instance = null;
            // Leaving the arena (scene unload) leaves the room. Circuit races own their own rooms.
            if (PvpNetHub.IsOnline && !PvpNetHub.RoomCode.StartsWith("RUN-")) PvpNetHub.StopOnline();
            ResetRoomRules();
        }

        private void Rebind(IPvpTransport t)
        {
            if (_bound == t) return;
            Unbind();
            _bound = t;
            if (_bound != null) { _bound.OnHit += OnHit; _bound.OnFire += OnRemoteFire; }
            _coop = _bound as IPvpCoopChannel;
            if (_coop != null) _coop.OnCoop += OnCoop;
            OnRoster();
        }

        private void Unbind()
        {
            if (_bound != null) { _bound.OnHit -= OnHit; _bound.OnFire -= OnRemoteFire; }
            if (_coop != null) _coop.OnCoop -= OnCoop;
            _coop = null;
            _bound = null;
        }

        // ── Seats → spawn + rules ─────────────────────────────────────────────────────────────────
        private void OnRoster()
        {
            if (_player == null) _player = FindObjectOfType<PvpPlayer>();
            int seat = PvpNetHub.InSeatedRoom ? PvpNetHub.LocalSeat : -1;
            string roster = string.Join(",", PvpNetHub.Roster);
            if (seat == _appliedSeat && roster == _appliedRoster) return;

            int before = _appliedRoster.Length == 0 ? 0 : _appliedRoster.Split(',').Length;
            bool rosterGrew = _appliedSeat >= 0 && PvpNetHub.Roster.Length > before;
            bool wasSeated = _appliedSeat >= 0;
            _appliedSeat = seat;
            _appliedRoster = roster;

            if (_player != null) _player.spawnMarkerId = seat > 0 ? EnsureSeatMarker(seat) : "player";
            // The host tells newcomers which game the room is playing.
            if (seat >= 0 && PvpNetHub.Active.IsHost) SendMode();
            ClearPuppets(); // a host change or a leaver: the next snapshots rebuild them
            if (seat >= 0)
            {
                Say((rosterGrew ? "PLAYER JOINED - " : "ONLINE - ") + "YOU ARE " + NetSlots.Label(seat)
                    + "  (" + PvpNetHub.Roster.Length + " in room)");
                Debug.Log("ZIPTIDE: NET_SEATED seat=" + NetSlots.Label(seat) + " roster=" + roster);
            }
            else if (wasSeated)
            {
                Say("OFFLINE - bots are back");
            }
            // Fresh match whenever the seated room changes: scores, bots and spawns follow the room.
            // (Not while still connecting: an unseated session must not reset a solo match.)
            if (seat >= 0 || wasSeated) PvpModeDirector.Instance?.Restart();
        }

        private void Say(string line)
        {
            _banner = line;
            _bannerUntil = Time.time + 5f;
        }

        /// <summary>Seat 0 uses the arena's own player spawn; seats 1–3 get spread-out markers on the
        /// bot waypoint ring (the same spots bots spawn on), facing the arena centre.</summary>
        private static string EnsureSeatMarker(int seat)
        {
            string id = "net_seat_" + seat;
            foreach (var m in FindObjectsOfType<SpawnMarkerRuntime>())
                if (m != null && m.markerId == id) return id;

            Vector3 pos = Vector3.zero;
            var player = GameObject.Find(Ziptide.Core.ZiptideConstants.GoSpawnPlayer);
            Vector3 home = player != null ? player.transform.position : Vector3.zero;
            var nav = GameObject.Find("__PVP_BOTNAV");
            var ring = new System.Collections.Generic.List<Vector3>();
            if (nav != null)
                foreach (Transform c in nav.transform)
                    if (c.name.StartsWith("Way_")) ring.Add(c.position);
            if (ring.Count > 0)
            {
                // Pick the waypoints farthest from each other: sort by distance from home, spread by seat.
                ring.Sort((a, b) => (b - home).sqrMagnitude.CompareTo((a - home).sqrMagnitude));
                pos = ring[((seat - 1) * ring.Count / 3) % ring.Count];
            }
            else pos = home + Quaternion.Euler(0f, 120f * seat, 0f) * new Vector3(0f, 0f, 6f);

            var go = new GameObject("__NetSeatSpawn_" + seat);
            go.transform.position = pos;
            Vector3 face = home - pos; face.y = 0f;
            if (face.sqrMagnitude > 0.01f) go.transform.rotation = Quaternion.LookRotation(face);
            go.AddComponent<SpawnMarkerRuntime>().markerId = id;
            return id;
        }

        // ── TEAM vs SPIKES ────────────────────────────────────────────────────────────────────────
        /// <summary>Lobby tile: switch the room between free-for-all and team-vs-Spikes (anyone may).</summary>
        public void SetCoop(bool on)
        {
            if (CoopOnline == on) return;
            CoopOnline = on;
            SendMode();
            Say(on ? "TEAM vs SPIKES - everyone against the bots!" : "EVERYONE vs EVERYONE");
            ClearPuppets();
            PvpModeDirector.Instance?.Restart();
        }

        private void SendMode()
        {
            if (_coop != null && PvpNetHub.InSeatedRoom)
                _coop.SendCoop(new CoopMsg { kind = CoopKind.Mode, a = CoopOnline ? 1 : 0 });
        }

        /// <summary>I hit a mirrored Spike: the host owns its health.</summary>
        public void SendBotHit(int botId, PvpWeapon weapon)
        {
            if (_coop == null || !PvpNetHub.InSeatedRoom) return;
            _coop.SendCoop(new CoopMsg { kind = CoopKind.BotHit, a = botId, b = (int)weapon, c = PvpNetHub.LocalSeat });
        }

        /// <summary>Host: a Spike bolt reached another headset's player.</summary>
        public void SendSpikeHit(int seat)
        {
            if (!PvpNetHub.InSeatedRoom || seat < 0 || seat == PvpNetHub.LocalSeat) return;
            PvpNetHub.Active.SendHit(new HitMsg
            {
                attackerId = CoopRules.SpikeAttacker, targetId = seat, weapon = PvpWeapon.Taser,
                amount = PvpCombatant.DamageFor(PvpWeapon.Taser), killed = false,
            });
        }

        private void OnBotFired(PvpBot bot, Vector3 origin, Vector3 velocity)
        {
            if (_coop == null || !CoopOnline || !PvpNetHub.InSeatedRoom || !PvpNetHub.Active.IsHost) return;
            _coop.SendCoop(new CoopMsg { kind = CoopKind.BotFire, a = bot.NetId, pos = origin, dir = velocity });
        }

        private void OnCoop(CoopMsg m)
        {
            switch (m.kind)
            {
                case CoopKind.Mode:
                    bool on = m.a == 1;
                    if (on == CoopOnline) return;
                    CoopOnline = on;
                    Say(on ? "TEAM vs SPIKES - everyone against the bots!" : "EVERYONE vs EVERYONE");
                    ClearPuppets();
                    PvpModeDirector.Instance?.Restart();
                    break;
                case CoopKind.Bot:
                    if (!CoopOnline || PvpNetHub.Active.IsHost) return;
                    if (!_puppets.TryGetValue(m.a, out var puppet) || puppet == null)
                        _puppets[m.a] = puppet = CoopBotPuppet.Spawn(m.a, m.pos, m.f);
                    puppet.Apply(m.pos, m.f, m.b, m.c == 1);
                    break;
                case CoopKind.BotFire:
                    if (!CoopOnline || PvpNetHub.Active.IsHost) return;
                    var bolt = new GameObject("PvpBolt_Mirror");
                    bolt.transform.position = m.pos;
                    bolt.AddComponent<PvpBolt>().InitVisual(m.dir);
                    break;
                case CoopKind.BotHit:
                    if (!CoopOnline || !PvpNetHub.Active.IsHost) return;
                    foreach (var bot in _hostBots)
                        if (bot != null && bot.NetId == m.a)
                        {
                            PvpHitSource.Report(NetSlots.LocalIndexOf(m.c, PvpNetHub.LocalSeat));
                            bot.ReceiveHit((PvpWeapon)m.b, bot.transform.position, Vector3.zero);
                            break;
                        }
                    break;
                case CoopKind.Wave:
                    _coopStatus = "TEAM vs SPIKES  wave " + (m.f > 0.5f ? (m.a + 1) + " incoming..." : m.a + "  left " + m.b)
                        + "  score " + m.c;
                    break;
            }
        }

        private void Update()
        {
            bool coop = CoopOnline && PvpNetHub.InSeatedRoom && _coop != null;
            if (!coop)
            {
                if (_puppets.Count > 0) ClearPuppets();
                if (PvpBot.RemoteTargetPicker != null) PvpBot.RemoteTargetPicker = null;
                return;
            }
            if (!PvpNetHub.Active.IsHost)
            {
                PvpBot.RemoteTargetPicker = null;
                // A Spike the host stopped mentioning was cleared with its wave.
                System.Collections.Generic.List<int> gone = null;
                foreach (var kv in _puppets)
                    if (kv.Value == null || Time.time - kv.Value.LastHeard > 2f) (gone ??= new System.Collections.Generic.List<int>()).Add(kv.Key);
                if (gone != null)
                    foreach (int id in gone) { if (_puppets[id] != null) Destroy(_puppets[id].gameObject); _puppets.Remove(id); }
                return;
            }

            // Host: Spikes hunt the nearest human on ANY headset, and every headset sees them.
            if (PvpBot.RemoteTargetPicker == null)
                PvpBot.RemoteTargetPicker = pos => PvpOnlinePresence.Instance != null ? PvpOnlinePresence.Instance.NearestRemoteHead(pos) : null;
            if (Time.time >= _nextBotScan)
            {
                _nextBotScan = Time.time + 0.5f;
                _hostBots = FindObjectsByType<PvpBot>(FindObjectsSortMode.None);
            }
            if (Time.time >= _nextSnapshot)
            {
                _nextSnapshot = Time.time + 0.1f;
                foreach (var bot in _hostBots)
                {
                    if (bot == null || !bot.gameObject.activeInHierarchy) continue;
                    _coop.SendCoop(new CoopMsg
                    {
                        kind = CoopKind.Bot, a = bot.NetId, b = CoopRules.PoseCode(bot.Pose), c = bot.IsAlive ? 1 : 0,
                        pos = bot.transform.position, f = bot.transform.eulerAngles.y,
                    });
                }
            }
            if (Time.time >= _nextWaveSend && PvpModeDirector.Instance != null
                && PvpModeDirector.Instance.TryGetHorde(out int wave, out int alive, out int score, out bool between))
            {
                _nextWaveSend = Time.time + 1f;
                _coop.SendCoop(new CoopMsg { kind = CoopKind.Wave, a = wave, b = alive, c = score, f = between ? 1f : 0f });
            }
        }

        private void ClearPuppets()
        {
            foreach (var p in _puppets.Values) if (p != null) Destroy(p.gameObject);
            _puppets.Clear();
        }

        // ── Hits and kills ────────────────────────────────────────────────────────────────────────
        /// <summary>My weapon hit another headset's player: tell their headset (it owns their health).</summary>
        public void SendHitTo(int seat, PvpWeapon weapon)
        {
            if (!PvpNetHub.InSeatedRoom || seat < 0 || seat == PvpNetHub.LocalSeat) return;
            PvpNetHub.Active.SendHit(new HitMsg
            {
                attackerId = PvpNetHub.LocalSeat, targetId = seat, weapon = weapon,
                amount = PvpCombatant.DamageFor(weapon), killed = false,
            });
            Debug.Log("ZIPTIDE: NET_HIT_SENT target=" + NetSlots.Label(seat) + " weapon=" + weapon);
        }

        private void OnHit(HitMsg m)
        {
            if (!PvpNetHub.InSeatedRoom) return;
            int me = PvpNetHub.LocalSeat;
            if (!m.killed && m.targetId == me)
            {
                if (_player == null) _player = FindObjectOfType<PvpPlayer>();
                if (_player == null) return;
                Debug.Log("ZIPTIDE: NET_HIT_TAKEN from=" + NetSlots.Label(m.attackerId) + " weapon=" + m.weapon);
                // Same-frame attacker report → PvpPlayer's death credits the right local index.
                PvpHitSource.Report(NetSlots.LocalIndexOf(m.attackerId, me));
                Vector3 at = Camera.main != null ? Camera.main.transform.position : _player.transform.position;
                _player.ReceiveHit(m.weapon, at, Vector3.zero);
                return;
            }
            if (m.killed && m.targetId != me)
            {
                int killer = NetSlots.LocalIndexOf(m.attackerId, me);
                int victim = NetSlots.LocalIndexOf(m.targetId, me);
                _dir?.RegisterExternalKill(killer, victim);
                PvpOnlinePresence.Instance?.MarkDown(m.targetId, (float)PvpRules.SpawnProtectionSeconds + 0.5f);
                if (m.attackerId == me) Say("YOU TAGGED " + NetSlots.Label(m.targetId) + "!");
                Debug.Log("ZIPTIDE: NET_KILL killer=" + NetSlots.Label(m.attackerId) + " victim=" + NetSlots.Label(m.targetId));
            }
        }

        /// <summary>I went down (local index 0): announce it so every scoreboard credits the killer.</summary>
        private void OnKillScored(int killer, int killed)
        {
            if (!PvpNetHub.InSeatedRoom || killed != 0) return;
            int me = PvpNetHub.LocalSeat;
            int killerSeat = NetSlots.SeatOf(killer, me);
            if (killerSeat < 0 || killerSeat == me) return;
            PvpNetHub.Active.SendHit(new HitMsg
            {
                attackerId = killerSeat, targetId = me, weapon = PvpWeapon.Taser, amount = 0, killed = true,
            });
            Say("TAGGED BY " + NetSlots.Label(killerSeat) + " - back in the fight");
            Debug.Log("ZIPTIDE: NET_KILL killer=" + NetSlots.Label(killerSeat) + " victim=" + NetSlots.Label(me) + " (me)");
        }

        // ── Shots ─────────────────────────────────────────────────────────────────────────────────
        private void OnLocalFire(PvpWeapon weapon, Vector3 origin, Vector3 dir)
        {
            if (!PvpNetHub.InSeatedRoom) return;
            PvpNetHub.Active.SendFire(new FireMsg
            {
                shooterId = PvpNetHub.LocalSeat, weapon = weapon, origin = origin, direction = dir,
            });
        }

        private void OnRemoteFire(FireMsg m)
        {
            if (!PvpNetHub.InSeatedRoom || m.shooterId == PvpNetHub.LocalSeat) return;
            Vector3 dir = m.direction.sqrMagnitude > 0.0001f ? m.direction.normalized : Vector3.forward;
            float range = m.weapon == PvpWeapon.SonicThumper ? 0.6f : 30f;
            Vector3 end = m.origin + dir * range;
            if (Physics.Raycast(m.origin + dir * 0.2f, dir, out var hit, range, ~0, QueryTriggerInteraction.Ignore))
                end = hit.point;
            TracerFx.Spawn(m.origin, end, PvpFireFeed.ColorOf(m.weapon), 0.02f, 0.16f);
        }
    }
}
