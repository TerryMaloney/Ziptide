using System.Collections;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;
using UnityEngine.XR.Interaction.Toolkit.Interactables;
using Ziptide.Gameplay;
using Ziptide.Multiplayer.Conquest;

namespace Ziptide.Tests.PlayMode
{
    public class ClaimsRoomTests
    {
        sealed class Wire : IClaimsLink
        {
            public ClaimsMatch Host=new ClaimsMatch();
            public bool Paired { get; private set; }=true;
            public string Status=>"local";
            public event System.Action<string> Received;
            public bool Send(string packet)
            {
                if(packet!="sync") Assert.True(Host.Apply(1,packet));
                return true;
            }
            public void Deliver() => Received?.Invoke(Host.Snapshot(true));
            public void Close() => Paired=false;
        }

        [UnityTest] public IEnumerator GuestPlaysRestoredHostAndLeavesSoloUntouched()
        {
            var state=ConquestSession.State;
            var pending=ConquestSession.Pending;
            var old=ClaimsMatch.Connect;
            var mode=ConquestSession.Hotseat;
            var side=ConquestSession.ActiveSide;
            var root=new GameObject("DuelTest");
            var wire=new Wire();
            var solo=ConquestGalaxy.BuildTwoPlayer(ConquestGalaxy.ChapterOneTwoSeeds());
            string original=ConquestSave.Serialize(solo);
            void Tap(string path)
            {
                var t=root.transform.Find(path);
                Assert.IsTrue(t && t.gameObject.activeInHierarchy,path);
                t.GetComponent<XRSimpleInteractable>().selectEntered.Invoke(null);
            }
            try
            {
                ConquestSession.State=solo;
                ConquestSession.Pending=null;
                ConquestSession.Hotseat=false;
                ConquestSession.ActiveSide=0;
                ClaimsMatch.Connect=(code,host)=>{
                    Assert.AreEqual("123456",code);
                    Assert.False(host);
                    return wire;
                };
                root.AddComponent<ConquestTableRuntime>();
                yield return null;
                Tap("PlaySurface/Tile_ONLINE");
                for(int i=1;i<=6;i++) Tap("ClaimsInvite/Tile_"+i);
                Tap("ClaimsInvite/Tile_JOIN");
                Assert.True(wire.Host.Apply(0,wire.Host.Order("pass")));
                wire.Host=ClaimsMatch.Read(wire.Host.Snapshot());
                wire.Deliver();
                yield return null;
                Assert.True(root.transform.Find("PlaySurface/Sector_5").gameObject.activeInHierarchy);
                Tap("PlaySurface/Tile_Scout Skiff");
                Tap("PlaySurface/Tile_Scout Skiff");
                Assert.AreEqual(1,wire.Host.Board.GetPlayer(1).fleetVesselIds.Count);
                wire.Deliver();
                Tap("PlaySurface/Tile_END TURN");
                wire.Deliver();
                Assert.AreEqual(2,wire.Host.Board.turn);
                Tap("PlaySurface/Tile_END TURN");
                Assert.AreEqual(0,wire.Host.Side);
                Tap("PlaySurface/Tile_LEAVE");
                yield return null;
                Assert.False(wire.Paired);
                Assert.AreSame(solo,ConquestSession.State);
                Assert.AreEqual(original,ConquestSave.Serialize(solo));
                Assert.True(root.transform.Find("PlaySurface/Sector_0").gameObject.activeInHierarchy);
            }
            finally
            {
                root.SetActive(false);
                Object.Destroy(root);
                ClaimsMatch.Connect=old;
                ConquestSession.State=state;
                ConquestSession.Pending=pending;
                ConquestSession.Hotseat=mode;
                ConquestSession.ActiveSide=side;
            }
        }
    }
}
