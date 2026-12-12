using NUnit.Framework;
using UnityEngine;
using Ziptide.Content;
using Ziptide.Core;
using Ziptide.Gameplay;
using Ziptide.Multiplayer.Conquest;
using Ziptide.Ship;

namespace Ziptide.Tests
{
    public class FlightLeagueTests
    {
        [Test] public void GaugeIsIncludedAndImportsWithoutErrors()
        {
            var shader=Resources.Load<Shader>("FlightGauge");
            Assert.IsNotNull(shader);
            Assert.False(UnityEditor.ShaderUtil.ShaderHasError(shader));
        }

        [Test] public void SweepCatchesFastFlybyButNotWideMiss()
        {
            var course=new FlightCourseCore(new[]{Vector3.zero},6);
            Assert.False(course.Advance(new Vector3(7,0,-12),new Vector3(7,0,12)));
            Assert.True(course.Advance(Vector3.back*12,Vector3.forward*12));
            Assert.True(course.IsComplete);
        }

        [Test] public void GuideYieldsAndManualRecordIsIndependent()
        {
            var frame=new FlightInputFrame { Throttle=1,Strafe=-.6f };
            FlightDirector.Assist(default,FlightParams.Default,new Vector3(12,10,60),ref frame);
            Assert.AreEqual(-.6f,frame.Strafe);
            Assert.Greater(frame.Pitch,0);
            var p=new PlayerProfile();
            Assert.True(FlightDirector.Record(p,"lane",true,12000));
            Assert.False(FlightDirector.Record(p,"lane",true,13000));
            Assert.True(FlightDirector.Record(p,"lane",false,17000));
            Assert.AreEqual(12000,FlightDirector.Best(p,"lane",true));
            Assert.AreEqual(17000,FlightDirector.Best(p,"lane",false));
        }

        [Test] public void PilotCanClearActualFiveGateRouteWithGuide()
        {
            var route=new[]{new Vector3(0,3,60),new Vector3(14,7,130),new Vector3(-8,12,210),
                new Vector3(-28,6,295),new Vector3(0,10,380)};
            var course=new FlightCourseCore(route,6);
            var ship=new FlightState();
            var p=FlightParams.Default;
            for(int i=0;i<72*40 && !course.IsComplete;i++)
            {
                var frame=new FlightInputFrame { Throttle=.65f };
                FlightDirector.Assist(ship,p,route[course.NextRing],ref frame);
                var old=ship.position;
                ship=FlightModel.Tick(ship,p,frame.Throttle,frame.Pitch,frame.Strafe,false,1f/72);
                course.Advance(old,ship.position);
            }
            Assert.AreEqual(5,course.NextRing);
        }

        [TestCase(4,1,false)]
        [TestCase(5,3,false)]
        [TestCase(6,2,true)]
        [TestCase(7,7,false)]
        [TestCase(8,8,true)]
        public void LeaguePersistsEverySeatAndProducesOnce(int count,int humans,bool teams)
        {
            var s=ClaimsLeague.Create(count,humans,teams,true,true);
            Assert.AreEqual(humans==1?7:5,s.players[0].flux);
            Assert.True(s.BuildWorks(0,s.planets[0].planetId));
            Assert.False(s.BuildWorks(0,s.planets[0].planetId));
            int before=s.players[0].Stock(s.planets[0].resourceType);
            int active=0;
            for(int i=0;i<humans;i++)
            {
                var data=ConquestSave.Serialize(s,humans>1,active);
                s=ClaimsMap.Create(data);
                Assert.AreEqual(count,s.players.Count);
                Assert.AreEqual(data,ConquestSave.Serialize(s,humans>1,active));
                ConquestSave.ReadMode(data,out _,out int restored);
                Assert.AreEqual(active,restored);
                active=ClaimsLeague.Next(s,active);
            }
            Assert.AreEqual(0,active);
            Assert.AreEqual(2,s.turn);
            Assert.GreaterOrEqual(s.players[0].Stock(s.planets[0].resourceType),before+3);
            if(count>humans) Assert.IsTrue(s.players[humans].fleetVesselIds.Count>0 || s.CountOwned(humans)>1 ||
                s.players[humans].alloy<7);
        }

        [Test] public void AlliesShareSectorsAndCannotTakeEachOthersWorlds()
        {
            var s=ClaimsLeague.Create(4,4,true);
            for(int i=0;i<48;i++) s.planets[i].ownerId=i%2==0?0:2;
            Assert.False(s.CanAttack(0,s.planets[0].planetId,s.planets[1].planetId));
            Assert.AreEqual(6,ClaimsLeague.Sectors(s,2));
            Assert.AreEqual(0,ClaimsLeague.Winner(s));
        }
    }
}
