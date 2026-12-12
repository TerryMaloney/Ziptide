using NUnit.Framework;
using Ziptide.Content.Automation;
using Ziptide.Core;
using Ziptide.Gameplay;

namespace Ziptide.Tests.EditMode
{
    public class FieldKitTests
    {
        [Test]
        public void SenseIsPerOwnerAndOnlyShowsMatureUnpickedPlants()
        {
            var p=new PlayerProfile();
            var plot=new PlotState { plantedAtUnix=10,growSeconds=100 };
            p.GetWorld("lab",true).plots.Add(plot);
            Assert.IsFalse(FieldRewards.Ready(p,110));
            Assert.IsTrue(FieldRewards.Deliver(p));
            Assert.IsFalse(FieldRewards.Deliver(p));
            Assert.IsFalse(FieldRewards.Ready(p,109));
            Assert.IsTrue(FieldRewards.Ready(p,110));
            Assert.IsFalse(new PlayerProfile().HasFlag(FieldRewards.HarvestSense));
            plot.harvested=true;
            Assert.IsFalse(FieldRewards.Ready(p,120));
        }

        [Test]
        public void InterruptedSelectionCannotAccumulateOrRepeat()
        {
            var h = new WristHold();
            for (int i=0;i<6;i++) Assert.IsFalse(h.Tick(true,true,.1f));
            Assert.IsFalse(h.Tick(false,true,.1f));
            Assert.IsFalse(h.Tick(true,true,5f));
            Assert.IsFalse(h.Tick(true,false,.1f));
            int opens=0;
            for (int i=0;i<120;i++) if(h.Tick(true,true,1f/60)) opens++;
            Assert.AreEqual(1,opens);
            h.Tick(true,false,0);
            Assert.AreEqual(0,h.Progress);
        }

        [Test]
        public void SeedBookStartsFreeAndDoesNotLeakAcrossProfiles()
        {
            var first=new PlayerProfile();
            var second=new PlayerProfile();
            SeedJournal.Record(first,"dew_bulb");
            SeedJournal.Record(first,"glass_reed");
            SeedJournal.Record(first,"glass_reed");
            Assert.AreEqual(2,SeedJournal.List(first).Count);
            var saved = new PlotState { plantId="glass_reed" };
            Assert.AreEqual("glass_reed", SeedJournal.Variety(first,saved,"dew_bulb"));
            Assert.AreEqual("dew_bulb", SeedJournal.Variety(second,null,"glass_reed"));
            Assert.IsTrue(SeedJournal.Known(first,"glass_reed"));
            Assert.IsFalse(SeedJournal.Known(second,"glass_reed"));
            CollectionAssert.AreEqual(new[]{"dew_bulb"},SeedJournal.List(second));
        }

        [Test]
        public void WorkingDetourCountsButLoopsAndUnrelatedTilesDoNot()
        {
            var grid=new BeltLattice(6,3);
            grid.PlacePort(0,0,BeltDir.East);
            grid.PlaceSink(5,0);
            grid.PlaceBelt(1,0,BeltDir.North);
            for(int i=1;i<4;i++) grid.PlaceBelt(i,1,BeltDir.East);
            grid.PlaceBelt(4,1,BeltDir.South);
            grid.PlaceBelt(4,0,BeltDir.East);
            grid.PlaceBelt(2,2,BeltDir.East);
            Assert.IsTrue(FieldLesson.ReachesDepot(grid,new BeltCoord(2,1)));
            Assert.IsFalse(FieldLesson.ReachesDepot(grid,new BeltCoord(2,2)));
            grid.Clear(4,0);
            grid.PlaceBelt(4,0,BeltDir.North);
            Assert.IsFalse(FieldLesson.ReachesDepot(grid));
        }

        [Test]
        public void FixingTilesOutOfOrderDoesNotHideAWrongTurn()
        {
            var grid=new BeltLattice(6,3);
            grid.PlacePort(0,0,BeltDir.East);
            grid.PlaceSink(5,0);
            grid.PlaceBelt(2,0,BeltDir.West);
            grid.PlaceBelt(4,0,BeltDir.East);
            Assert.AreEqual(1,FieldLesson.Gap(grid));
            grid.PlaceBelt(1,0,BeltDir.East);
            grid.PlaceBelt(3,0,BeltDir.East);
            Assert.AreEqual(2,FieldLesson.Gap(grid));
            grid.Clear(2,0);
            grid.PlaceBelt(2,0,BeltDir.East);
            Assert.AreEqual(0,FieldLesson.Gap(grid));
        }
    }
}
