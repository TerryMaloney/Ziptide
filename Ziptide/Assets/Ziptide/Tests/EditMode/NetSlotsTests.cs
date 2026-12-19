using System.Collections.Generic;
using NUnit.Framework;
using Ziptide.Multiplayer;

namespace Ziptide.Tests.EditMode
{
    /// <summary>Family arena seats: claims, conflicts and the seat ↔ local-index mapping.</summary>
    public class NetSlotsTests
    {
        [Test]
        public void PickTakesTheLowestFreeSeat()
        {
            var claims = new Dictionary<int, int> { [1] = 0, [3] = 2 };
            Assert.AreEqual(1, NetSlots.Pick(claims, myActor: 5));
        }

        [Test]
        public void PickIgnoresMyOwnOldClaim()
        {
            var claims = new Dictionary<int, int> { [5] = 0 };
            Assert.AreEqual(0, NetSlots.Pick(claims, myActor: 5));
        }

        [Test]
        public void FullRoomHasNoSeat()
        {
            var claims = new Dictionary<int, int> { [1] = 0, [2] = 1, [3] = 2, [4] = 3 };
            Assert.AreEqual(-1, NetSlots.Pick(claims, myActor: 9));
        }

        [Test]
        public void LaterActorGivesWayOnAClash()
        {
            var claims = new Dictionary<int, int> { [2] = 1, [4] = 1 };
            Assert.IsFalse(NetSlots.MustRepick(claims, myActor: 2, mySeat: 1));
            Assert.IsTrue(NetSlots.MustRepick(claims, myActor: 4, mySeat: 1));
            Assert.IsTrue(NetSlots.MustRepick(claims, myActor: 4, mySeat: -1));
        }

        [Test]
        public void SeatToLocalIndexIsABijectionForEverySeat()
        {
            for (int mine = 0; mine < NetSlots.MaxSeats; mine++)
            {
                var used = new HashSet<int>();
                for (int seat = 0; seat < NetSlots.MaxSeats; seat++)
                {
                    int local = NetSlots.LocalIndexOf(seat, mine);
                    Assert.That(local, Is.InRange(0, NetSlots.MaxSeats - 1));
                    Assert.IsTrue(used.Add(local), "duplicate local index");
                    Assert.AreEqual(seat, NetSlots.SeatOf(local, mine), "round trip");
                }
                Assert.AreEqual(0, NetSlots.LocalIndexOf(mine, mine), "I am always local 0");
            }
        }

        [Test]
        public void RosterIsSortedAndDeduplicated()
        {
            var claims = new Dictionary<int, int> { [7] = 3, [1] = 0, [4] = 3, [9] = -1, [5] = 9 };
            CollectionAssert.AreEqual(new[] { 0, 3 }, NetSlots.Roster(claims));
        }

        [Test]
        public void HubRosterRaisesOnlyOnChangeAndClearsWhenOffline()
        {
            int raised = 0;
            void Count() => raised++;
            PvpNetHub.RosterChanged += Count;
            try
            {
                PvpNetHub.SetRoster(1, new[] { 0, 1 });
                PvpNetHub.SetRoster(1, new[] { 0, 1 });
                Assert.AreEqual(1, raised);
                Assert.AreEqual(1, PvpNetHub.LocalSeat);
                Assert.IsFalse(PvpNetHub.InSeatedRoom, "loopback is never a seated room");
                PvpNetHub.StopOnline();
                Assert.AreEqual(-1, PvpNetHub.LocalSeat);
                Assert.AreEqual(0, PvpNetHub.Roster.Length);
                Assert.AreEqual(2, raised);
            }
            finally
            {
                PvpNetHub.RosterChanged -= Count;
                PvpNetHub.SetRoster(-1, null);
            }
        }
    }
}
