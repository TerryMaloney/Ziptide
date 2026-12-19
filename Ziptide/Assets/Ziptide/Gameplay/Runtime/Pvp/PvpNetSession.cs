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
            Unbind();
        }

        private void OnDestroy()
        {
            if (_dir != null) _dir.KillScored -= OnKillScored;
            if (Instance == this) Instance = null;
            // Leaving the arena (scene unload) leaves the room. Circuit races own their own rooms.
            if (PvpNetHub.IsOnline && !PvpNetHub.RoomCode.StartsWith("RUN-")) PvpNetHub.StopOnline();
        }

        private void Rebind(IPvpTransport t)
        {
            if (_bound == t) return;
            Unbind();
            _bound = t;
            if (_bound != null) { _bound.OnHit += OnHit; _bound.OnFire += OnRemoteFire; }
            OnRoster();
        }

        private void Unbind()
        {
            if (_bound != null) { _bound.OnHit -= OnHit; _bound.OnFire -= OnRemoteFire; }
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
