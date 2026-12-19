// â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
// PHOTON ADAPTER (A6-prep â€” docs/TWO_QUEST_SETUP.md is the activation guide)
//
// This file lives OUTSIDE the Ziptide asmdefs on purpose: with no .asmdef above it, it compiles
// into Assembly-CSharp â€” the SAME assembly PUN2 lands in when imported â€” and it can still see
// Ziptide.Multiplayer (autoReferenced). So: no Photon asmdef surgery, no dependency from our
// assemblies to Photon, and gameplay only ever talks to IPvpTransport via PvpNetHub.
//
// Until Terry (1) imports PUN2 and (2) runs  Ziptide â†’ Net â†’ Enable Photon (ZIPTIDE_PHOTON) ,
// everything below is inert text â€” CI compiles this project without Photon present.
// First activation is an operator+Terry pairing task (A6): expect an editor compile pass on this
// file with PUN2 actually installed before it reaches a headset.
// â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
#if ZIPTIDE_PHOTON
using System;
using ExitGames.Client.Photon;
using Photon.Pun;
using Photon.Realtime;
using UnityEngine;
using Ziptide.Multiplayer;

namespace ZiptideNet
{
    /// <summary>
    /// IPvpTransport over PUN2 RaiseEvent (one byte code per message kind, payload = object[]).
    /// Host = Photon MasterClient. Registered with <see cref="PvpNetHub"/> by <see cref="PhotonPvpLauncher"/>.
    /// </summary>
    public sealed class PhotonPvpTransport : IPvpTransport, IPvpCoopChannel, IOnEventCallback
    {
        private const byte EvPose = 11, EvFire = 12, EvHit = 13, EvScore = 14, EvWall = 15, EvCoop = 16;

        public PvpNetRole Role => PhotonNetwork.IsMasterClient ? PvpNetRole.Host : PvpNetRole.Client;
        public bool IsHost => PhotonNetwork.IsMasterClient;
        // The seat claimed in the room (P1..P4), not "host or not": three or four headsets need
        // distinct ids. -1 while the claim is in flight; presence and combat stay quiet until then.
        public int LocalPlayerId => PvpNetHub.LocalSeat;

        public event Action<PlayerPoseMsg> OnPose;
        public event Action<FireMsg> OnFire;
        public event Action<HitMsg> OnHit;
        public event Action<ScoreMsg> OnScore;
        public event Action<WallMsg> OnWall;
        public event Action<CoopMsg> OnCoop;

        // Team vs Spikes: bot snapshots are fire-and-forget (the next one replaces them); the rest is reliable.
        public void SendCoop(CoopMsg m) => PhotonNetwork.RaiseEvent(EvCoop, new object[]
        {
            (int)m.kind, m.a, m.b, m.c, m.pos, m.dir, m.f
        }, ToOthers, m.kind == CoopKind.Bot ? Unreliable : Reliable);

        private static readonly RaiseEventOptions ToOthers = new RaiseEventOptions { Receivers = ReceiverGroup.Others };
        private static readonly SendOptions Unreliable = new SendOptions { Reliability = false };
        private static readonly SendOptions Reliable = new SendOptions { Reliability = true };

        public void Enable() => PhotonNetwork.AddCallbackTarget(this);
        public void Disable() => PhotonNetwork.RemoveCallbackTarget(this);

        public void SendPose(PlayerPoseMsg m) => PhotonNetwork.RaiseEvent(EvPose, new object[]
        {
            m.playerId, m.headPos, m.headRot, m.lHandPos, m.lHandRot, m.rHandPos, m.rHandRot, m.heldWeapon
        }, ToOthers, Unreliable);

        public void SendFire(FireMsg m) => PhotonNetwork.RaiseEvent(EvFire, new object[]
        {
            m.shooterId, (int)m.weapon, m.origin, m.direction
        }, ToOthers, Reliable);

        public void SendHit(HitMsg m) => PhotonNetwork.RaiseEvent(EvHit, new object[]
        {
            m.attackerId, m.targetId, (int)m.weapon, m.amount, m.killed
        }, ToOthers, Reliable);

        public void SendScore(ScoreMsg m) => PhotonNetwork.RaiseEvent(EvScore, new object[]
        {
            m.score0, m.score1, (int)m.phase, m.winnerIndex
        }, ToOthers, Reliable);

        public void SendWall(WallMsg m) => PhotonNetwork.RaiseEvent(EvWall, new object[]
        {
            m.panelId, m.state
        }, ToOthers, Reliable);

        public void OnEvent(EventData e)
        {
            var d = e.CustomData as object[];
            if (d == null) return;
            switch (e.Code)
            {
                case EvPose:
                    OnPose?.Invoke(new PlayerPoseMsg
                    {
                        playerId = (int)d[0],
                        headPos = (Vector3)d[1], headRot = (Quaternion)d[2],
                        lHandPos = (Vector3)d[3], lHandRot = (Quaternion)d[4],
                        rHandPos = (Vector3)d[5], rHandRot = (Quaternion)d[6],
                        heldWeapon = (int)d[7],
                    });
                    break;
                case EvFire:
                    OnFire?.Invoke(new FireMsg
                    {
                        shooterId = (int)d[0], weapon = (PvpWeapon)(int)d[1],
                        origin = (Vector3)d[2], direction = (Vector3)d[3],
                    });
                    break;
                case EvHit:
                    OnHit?.Invoke(new HitMsg
                    {
                        attackerId = (int)d[0], targetId = (int)d[1],
                        weapon = (PvpWeapon)(int)d[2], amount = (int)d[3], killed = (bool)d[4],
                    });
                    break;
                case EvScore:
                    OnScore?.Invoke(new ScoreMsg
                    {
                        score0 = (int)d[0], score1 = (int)d[1],
                        phase = (PvpPhase)(int)d[2], winnerIndex = (int)d[3],
                    });
                    break;
                case EvCoop:
                    OnCoop?.Invoke(new CoopMsg
                    {
                        kind = (CoopKind)(int)d[0], a = (int)d[1], b = (int)d[2], c = (int)d[3],
                        pos = (Vector3)d[4], dir = (Vector3)d[5], f = (float)d[6],
                    });
                    break;
                case EvWall:
                    OnWall?.Invoke(new WallMsg { panelId = (int)d[0], state = (int)d[1] });
                    break;
            }
        }
    }

    /// <summary>
    /// Room-code session bootstrap: connect â†’ JoinOrCreateRoom("ZIP" + code, max 2) â†’ register the
    /// transport with PvpNetHub. Drop on a GameObject in the arena (A6 wires it to the lobby board;
    /// for the first two-headset smoke both devices use the same hardcoded room code).
    /// </summary>
    public class PhotonPvpLauncher : MonoBehaviourPunCallbacks, Ziptide.Gameplay.ICircuitRoom
    {
        public string roomCode;
        private PhotonPvpTransport _transport;
        private bool _closed;
        private bool Circuit => roomCode != null && roomCode.StartsWith("RUN-", StringComparison.Ordinal);
        private string Key => Circuit ? roomCode.Substring(0,10) : roomCode;
        private float _deadline;

        public bool Paired => !_closed && Circuit && PhotonNetwork.InRoom &&
            PhotonNetwork.CurrentRoom.Name == Key && PhotonNetwork.CurrentRoom.PlayerCount == 2;

        public int PeerBest
        {
            get
            {
                if (Paired)
                    foreach (var peer in PhotonNetwork.PlayerListOthers)
                        if (PhotonNetwork.CurrentRoom.CustomProperties["lap"+peer.ActorNumber] is int ms && ms > 0)
                            return ms;
                return 0;
            }
        }

        public bool Publish(int milliseconds) => Paired && milliseconds > 0 &&
            PhotonNetwork.CurrentRoom.SetCustomProperties(new ExitGames.Client.Photon.Hashtable
                { ["lap"+PhotonNetwork.LocalPlayer.ActorNumber] = milliseconds });

        private const string SeatKey = "zseat";
        private const string FamilyRegion = "usw"; // every headset in the house lands in one region
        private int _seat = -1;

        private void Start()
        {
            if (_closed) return;
            PhotonNetwork.AutomaticallySyncScene = false;
            var app = PhotonNetwork.PhotonServerSettings != null ? PhotonNetwork.PhotonServerSettings.AppSettings : null;
#if !UNITY_EDITOR
            if (app != null && string.IsNullOrEmpty(app.FixedRegion) && !PhotonNetwork.IsConnected)
                app.FixedRegion = FamilyRegion;
#endif
            _deadline = Time.realtimeSinceStartup + 25;
            if (PhotonNetwork.IsConnectedAndReady && !PhotonNetwork.InRoom) OnConnectedToMaster();
            else if (!PhotonNetwork.ConnectUsingSettings()) Fail("Connection busy. Retry.");
        }

        private void Update()
        {
            if (!_closed && _transport == null && Time.realtimeSinceStartup > _deadline)
                Fail("Connection timed out");
        }

        public override void OnConnectedToMaster()
        {
            if (_closed) return;
            PvpNetHub.Status = "Joining...";
            var options = new RoomOptions { MaxPlayers = Circuit ? 2 : NetSlots.MaxSeats, IsVisible = false };
            bool sent = !Circuit ? PhotonNetwork.JoinOrCreateRoom(Key, options, TypedLobby.Default) :
                roomCode.EndsWith(":H", StringComparison.Ordinal)
                    ? PhotonNetwork.CreateRoom(Key, options, TypedLobby.Default)
                    : PhotonNetwork.JoinRoom(Key);
            if (!sent) Fail("Room unavailable");
        }

        public override void OnJoinedRoom()
        {
            if (_closed) return;
            if (PhotonNetwork.CurrentRoom.Name != Key) { Fail("Room mismatch"); return; }
            _transport = new PhotonPvpTransport();
            _transport.Enable();
            if (Circuit) Ziptide.Gameplay.SlipstreamCircuit.Room = this;
            PvpNetHub.SetTransport(_transport);
            if (!Circuit) ClaimSeat();
            Count();
        }
        private void Count()
        {
            if (_closed || !PhotonNetwork.InRoom) return;
            int n = PhotonNetwork.CurrentRoom.PlayerCount;
            if (Circuit) PvpNetHub.Status = n == 2 ? "Connected 2/2" : "Waiting 1/2";
            else PvpNetHub.Status = "In room " + n + "/" + NetSlots.MaxSeats
                + (_seat >= 0 ? " - you are " + NetSlots.Label(_seat) : " - finding a seat");
        }
        public override void OnPlayerEnteredRoom(Player player) { PublishRoster(); Count(); }
        public override void OnPlayerLeftRoom(Player player)
        {
            if (Circuit) { Fail("Partner left. Pair again."); return; }
            PublishRoster();
            Count();
        }
        public override void OnPlayerPropertiesUpdate(Player target, ExitGames.Client.Photon.Hashtable changed)
        {
            if (_closed || Circuit || !PhotonNetwork.InRoom) return;
            if (NetSlots.MustRepick(Claims(), PhotonNetwork.LocalPlayer.ActorNumber, _seat)) ClaimSeat();
            else PublishRoster();
            Count();
        }

        // Seats live in each player's custom properties, so a leaver's seat frees itself.
        private System.Collections.Generic.Dictionary<int, int> Claims()
        {
            var claims = new System.Collections.Generic.Dictionary<int, int>();
            foreach (var p in PhotonNetwork.PlayerListOthers)
                if (p.CustomProperties[SeatKey] is int s) claims[p.ActorNumber] = s;
            if (_seat >= 0) claims[PhotonNetwork.LocalPlayer.ActorNumber] = _seat;
            return claims;
        }

        private void ClaimSeat()
        {
            int me = PhotonNetwork.LocalPlayer.ActorNumber;
            var others = Claims();
            others.Remove(me);
            int seat = NetSlots.Pick(others, me);
            if (seat < 0) { Fail("Room full (4 max)"); return; }
            _seat = seat;
            PhotonNetwork.LocalPlayer.SetCustomProperties(new ExitGames.Client.Photon.Hashtable { [SeatKey] = seat });
            Debug.Log("ZIPTIDE: NET_SEAT seat=" + NetSlots.Label(seat) + " actor=" + me);
            PublishRoster();
        }

        private void PublishRoster()
        {
            if (_closed || Circuit || !PhotonNetwork.InRoom) return;
            PvpNetHub.SetRoster(_seat, NetSlots.Roster(Claims()).ToArray());
        }
        public override void OnCreateRoomFailed(short code, string message) => Fail("Try a new code");
        public override void OnJoinRoomFailed(short code, string message) => Fail("Check code or room full");
        public override void OnDisconnected(DisconnectCause cause) => Fail("Offline: " + cause);

        private void Fail(string reason)
        {
            if (_closed) return;
            PvpNetHub.StopOnline();
            PvpNetHub.Status = reason;
        }
        public void Shutdown()
        {
            if (ReferenceEquals(Ziptide.Gameplay.SlipstreamCircuit.Room, this))
                Ziptide.Gameplay.SlipstreamCircuit.Room = null;
            _closed = true;
            _transport?.Disable();
            _transport = null;
            enabled = false;
        }
        private void OnDestroy() => Shutdown();
    }
}
#endif
