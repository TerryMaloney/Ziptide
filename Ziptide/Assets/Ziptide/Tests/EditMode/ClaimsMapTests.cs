using System.Collections.Generic;
using NUnit.Framework;
using Ziptide.Gameplay;
using Ziptide.Multiplayer.Conquest;

namespace Ziptide.Tests
{
    public class ClaimsMapTests
    {
        [Test]
        public void BoardIsConnectedAndReversible()
        {
            var s=ClaimsMap.Create();
            Assert.AreEqual(80,s.planets.Count);
            var seen=new HashSet<string>();
            var q=new Queue<string>();
            q.Enqueue(s.planets[0].planetId);
            while(q.Count>0)
            {
                var id=q.Dequeue();
                if(!seen.Add(id)) continue;
                var node=s.GetPlanet(id);
                CollectionAssert.AllItemsAreUnique(node.adjacentPlanetIds);
                foreach(var next in node.adjacentPlanetIds)
                {
                    CollectionAssert.Contains(s.GetPlanet(next).adjacentPlanetIds,id);
                    q.Enqueue(next);
                }
            }
            Assert.AreEqual(80,seen.Count);
            Assert.AreEqual(1,s.CountOwned(0));
            Assert.AreEqual(1,s.CountOwned(1));
            for(int i=0;i<40;i++)
            {
                var a=s.planets[i];
                var b=s.planets[i+40];
                Assert.AreEqual(a.resourceType,b.resourceType);
                Assert.AreEqual(a.defenseLevel,b.defenseLevel);
                foreach(var id in a.adjacentPlanetIds)
                    CollectionAssert.Contains(b.adjacentPlanetIds,s.planets[(s.planets.IndexOf(s.GetPlanet(id))+40)%80].planetId);
            }
        }

        [Test]
        public void HotseatAndLegacyGamesResumeOnTheirOwnBoards()
        {
            var s=ClaimsMap.Create();
            s.planets[79].ownerId=1;
            s.turn=19;
            var data=ConquestSave.Serialize(s,true,1);
            var restored=ClaimsMap.Create(data);
            Assert.AreEqual(data,ConquestSave.Serialize(restored,true,1));
            Assert.AreEqual(1,restored.planets[79].ownerId);
            CollectionAssert.Contains(restored.planets[76].adjacentPlanetIds,restored.planets[2].planetId);
            Assert.IsNull(ClaimsMap.Create(data.Substring(0,data.LastIndexOf('|'))));
            Assert.IsNull(ClaimsMap.Create(data.Replace("claims80v1","claims80v2")));
            var old=ConquestGalaxy.BuildTwoPlayer(ConquestGalaxy.ChapterOneTwoSeeds());
            Assert.AreEqual(12,ClaimsMap.Create(ConquestSave.Serialize(old)).planets.Count);
        }

        [Test]
        public void CompleteSectorsAwardBonusAndCanBeBroken()
        {
            var s=ClaimsMap.Create();
            for(int i=0;i<48;i++) s.planets[i].ownerId=0;
            Assert.AreEqual(6,ClaimsMap.Held(s,0));
            s.planets[0].ownerId=1;
            Assert.AreEqual(5,ClaimsMap.Held(s,0));
            var crew=s.GetPlayer(0);
            int before=crew.bloommatter;
            s.EndTurn();
            Assert.GreaterOrEqual(crew.bloommatter,before+5);
            Assert.GreaterOrEqual(s.GetPlayer(1).alloy,7);
        }
    }
}
