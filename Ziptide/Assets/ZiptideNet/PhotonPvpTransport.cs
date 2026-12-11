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
    public sealed class PhotonPvpTransport : IPvpTransport, IOnEventCallback
    {
        private const byte EvPose = 11, EvFire = 12, EvHit = 13, EvScore = 14, EvWall = 15;

        public PvpNetRole Role => PhotonNetwork.IsMasterClient ? PvpNetRole.Host : PvpNetRole.Client;
        public bool IsHost => PhotonNetwork.IsMasterClient;
        public int LocalPlayerId => PhotonNetwork.IsMasterClient ? 0 : 1;

        public event Action<PlayerPoseMsg> OnPose;
        public event Action<FireMsg> OnFire;
        public event Action<HitMsg> OnHit;
        public event Action<ScoreMsg> OnScore;
        public event Action<WallMsg> OnWall;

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

        private void Start()
        {
            if (_closed) return;
            PhotonNetwork.AutomaticallySyncScene = false;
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
            var options = new RoomOptions { MaxPlayers = 2, IsVisible = false };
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
            Count();
        }
        private void Count()
        {
            if (!_closed && PhotonNetwork.InRoom)
                PvpNetHub.Status = PhotonNetwork.CurrentRoom.PlayerCount == 2 ? "Connected 2/2" : "Waiting 1/2";
        }
        public override void OnPlayerEnteredRoom(Player player) => Count();
        public override void OnPlayerLeftRoom(Player player)
        {
            if (Circuit) Fail("Partner left. Pair again.");
            else Count();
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
