using System.Collections;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;
using Ziptide.Content;
using Ziptide.Core;
using Ziptide.Gameplay;
using Ziptide.Multiplayer.Conquest;
using Ziptide.Ship;

namespace Ziptide.Tests.PlayMode
{
    public class RelayFlightTests
    {
        [UnityTest] public IEnumerator RelayCountsOnlyNewOrderedGatesAndUnhooksOnUnload()
        {
            var old=ConquestSession.Pending;
            var root=new GameObject("RelayTest");
            var hook=FlightSignals.GateCleared;
            var back=FlightSignals.ReturnToTable;
            try
            {
                var attempt=new MissionAttempt(ConquestMissionLibrary.Relay("relay_70",MissionSide.Defense,false));
                attempt.Accept();
                ConquestSession.Pending=new PendingBattle { attempt=attempt };
                root.AddComponent<ConquestMissionRuntime>();
                yield return null;
                FlightSignals.GateCleared?.Invoke(2);
                Assert.AreEqual(0,attempt.objectivesDone);
                FlightSignals.GateCleared?.Invoke(1);
                FlightSignals.GateCleared?.Invoke(1);
                Assert.AreEqual(1,attempt.objectivesDone);
                FlightSignals.GateCleared?.Invoke(2);
                FlightSignals.GateCleared?.Invoke(3);
                Assert.AreEqual(MissionPhase.Won,attempt.phase);
                Assert.Less(attempt.ResultTilt(),0);
            }
            finally
            {
                root.SetActive(false);
                Object.Destroy(root);
                ConquestSession.Pending=old;
            }
            yield return null;
            Assert.AreEqual(hook,FlightSignals.GateCleared);
            Assert.AreEqual(back,FlightSignals.ReturnToTable);
        }

        [Test] public void GaugeHasOneMeshNoPhysicsAndHidesWhenDocked()
        {
            var root=new GameObject("Gauge");
            try
            {
                var gauge=root.AddComponent<ApproachGauge>();
                gauge.Show(default,FlightParams.Default,new Vector3(0,0,30),false);
                var renderer=root.GetComponent<MeshRenderer>();
                Assert.IsNotNull(renderer);
                Assert.True(renderer.enabled);
                Assert.AreEqual(36,root.GetComponent<MeshFilter>().sharedMesh.vertexCount);
                Assert.IsNull(root.GetComponent<Collider>());
                gauge.Hide();
                Assert.False(renderer.enabled);
            }
            finally { Object.Destroy(root); }
        }
    }
}
