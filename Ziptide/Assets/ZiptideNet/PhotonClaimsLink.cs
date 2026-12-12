#if ZIPTIDE_PHOTON
using System;
using ExitGames.Client.Photon;
using Photon.Pun;
using Photon.Realtime;
using UnityEngine;
using Ziptide.Core;
using Ziptide.Gameplay;

namespace ZiptideNet
{
    /// <summary>Exclusive use of the existing Photon client. Never migrate authority to a guest.</summary>
    public sealed class PhotonClaimsLink : MonoBehaviourPunCallbacks, IOnEventCallback, IClaimsLink
    {
        const byte EventCode=42;
        static PhotonClaimsLink current;
        public static bool Busy => current!=null;
        bool host,closed,joined;
        string key;
        float deadline;
        int peer;
        public event Action<string> Received;
        public string Status { get; private set; }="Connecting";
        public bool Paired => !closed && joined && peer>0 && PhotonNetwork.InRoom &&
            PhotonNetwork.CurrentRoom.Name==key && PhotonNetwork.CurrentRoom.PlayerCount==2 &&
            PhotonNetwork.IsMasterClient==host;

        public static IClaimsLink Open(string code,bool create)
        {
            if(Busy || PhotonNetwork.IsConnected || !RecoveryRuntimeGate.Allows(RecoveryFeatureId.NetBootstrap) ||
               code==null || code.Length!=6 || Array.Exists(code.ToCharArray(),c=>c<'0'||c>'9')) return null;
            var link=new GameObject("ClaimsLink").AddComponent<PhotonClaimsLink>();
            current=link;
            link.key="CLAIMS1-"+code;
            link.host=create;
            link.deadline=Time.realtimeSinceStartup+25;
            PhotonNetwork.AutomaticallySyncScene=false;
            if(!PhotonNetwork.ConnectUsingSettings()) { link.Fail("Network busy"); return null; }
            return link;
        }

        void Update()
        {
            if(!closed && !joined && Time.realtimeSinceStartup>deadline) Fail("Connection timeout");
        }
        public override void OnConnectedToMaster()
        {
            if(closed || joined) return;
            bool sent=host ? PhotonNetwork.CreateRoom(key,new RoomOptions { MaxPlayers=2, IsVisible=false },TypedLobby.Default)
                           : PhotonNetwork.JoinRoom(key);
            if(!sent) Fail("Room unavailable");
        }
        public override void OnJoinedRoom()
        {
            if(closed) return;
            if(PhotonNetwork.CurrentRoom.Name!=key || PhotonNetwork.IsMasterClient!=host)
            { Fail("Room changed"); return; }
            joined=true;
            Status="Waiting for partner";
            foreach(var player in PhotonNetwork.PlayerListOthers) Pair(player);
        }
        void Pair(Player player)
        {
            if(closed || !joined || player.IsLocal) return;
            peer=player.ActorNumber;
            Status="Connected";
            if(host) PhotonNetwork.CurrentRoom.IsOpen=false;
        }
        public override void OnPlayerEnteredRoom(Player player) => Pair(player);
        public override void OnPlayerLeftRoom(Player player) => Fail("Partner left. Reopen with RESUME");
        public override void OnMasterClientSwitched(Player player) => Fail("Host left. Request new code");
        public override void OnJoinRoomFailed(short code,string message) => Fail("Check code or room full");
        public override void OnCreateRoomFailed(short code,string message) => Fail("Try another code");
        public override void OnDisconnected(DisconnectCause cause) => Fail("Connection lost");
        public void OnEvent(EventData e)
        {
            if(Paired && e.Code==EventCode && e.Sender==peer && e.CustomData is string data &&
               data.Length<=(host ? 180 : 48000)) Received?.Invoke(data);
        }
        public bool Send(string packet) => Paired && PhotonNetwork.RaiseEvent(EventCode,packet,
            new RaiseEventOptions { Receivers=ReceiverGroup.Others },SendOptions.SendReliable);
        void Fail(string message)
        {
            if(closed) return;
            Status=message;
            Close();
        }
        public void Close()
        {
            if(closed) return;
            closed=true;
            enabled=false;
            if(current==this)
            {
                current=null;
                PhotonNetwork.Disconnect();
            }
            Destroy(gameObject);
        }
        void OnDestroy() { if(!closed) Close(); }
    }
}
#endif
