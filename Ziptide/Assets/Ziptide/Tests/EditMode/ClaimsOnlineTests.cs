using NUnit.Framework;
using Ziptide.Gameplay;

namespace Ziptide.Tests
{
    public class ClaimsOnlineTests
    {
        [Test] public void HostRejectsReplaysAndForeignOrdersAndResumesAtRed()
        {
            var game=new ClaimsMatch();
            var first=game.Order("fleet","scout_skiff");
            Assert.False(game.Apply(1,first));
            Assert.True(game.Apply(0,first));
            string after=game.Snapshot();
            Assert.False(game.Apply(0,first));
            Assert.False(game.Apply(0,game.Order("build",game.Board.planets[40].planetId,"shield_spire")));
            Assert.False(game.Apply(0,"C1~1~pass~~~-1"));
            Assert.False(game.Apply(0,game.Order("fleet","imaginary")));
            Assert.AreEqual(after,game.Snapshot());
            Assert.True(game.Apply(0,game.Order("pass")));
            var loaded=ClaimsMatch.Read(game.Snapshot());
            Assert.AreEqual(game.Snapshot(),loaded.Snapshot());
            Assert.AreEqual(1,loaded.Side);
            Assert.True(loaded.Apply(1,loaded.Order("pass")));
            Assert.AreEqual(2,loaded.Board.turn);
            Assert.AreEqual(0,loaded.Side);
        }

        [Test] public void GuestViewHidesInventoryAndDistantDefenses()
        {
            var game=new ClaimsMatch();
            var home=game.Board.planets[0];
            Assert.True(game.Apply(0,game.Order("fleet","scout_skiff")));
            Assert.True(game.Apply(0,game.Order("build",home.planetId,"shield_spire")));
            var data=game.Snapshot(true);
            StringAssert.DoesNotContain("shield_spire",data);
            StringAssert.DoesNotContain("scout_skiff",data);
            Assert.IsNull(ClaimsMatch.Read(data));
            var guest=ClaimsMatch.Read(data,true);
            Assert.AreEqual(0,guest.Board.GetPlayer(0).flux);
            Assert.AreEqual(5,guest.Board.GetPlayer(1).flux);
            Assert.AreEqual(-1,guest.Board.planets[0].ownerId);
            Assert.AreEqual(1,guest.Board.planets[40].ownerId);
            Assert.AreEqual(0,home.ownerId);
            Assert.AreEqual(1,game.Board.GetPlayer(0).fleetVesselIds.Count);
        }

        [Test] public void GuestCanCommitOnlyAnOwnedAdjacentWaveOnce()
        {
            var host=new ClaimsMatch();
            Assert.True(host.Apply(0,host.Order("pass")));
            Assert.True(host.Apply(1,host.Order("fleet","scout_skiff")));
            var guest=ClaimsMatch.Read(host.Snapshot(true),true);
            var nodes=guest.Board.planets;
            string from=nodes[40].planetId, target=nodes[41].planetId;
            Assert.False(host.Apply(1,guest.Order("claim",from,nodes[60].planetId)));
            Assert.False(host.Apply(1,guest.Order("claim",from,target,1)));
            var order=guest.Order("claim",from,target);
            Assert.True(host.Apply(1,order));
            Assert.False(host.Apply(1,order));
            Assert.AreEqual(1,host.Board.GetPlayer(1).attacksThisTurn);
            Assert.AreEqual(host.Snapshot(true),ClaimsMatch.Read(host.Snapshot()).Snapshot(true));
        }
    }
}
