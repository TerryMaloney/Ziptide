using System.Collections;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;
using Ziptide.Gameplay;
using Ziptide.Content;

namespace Ziptide.Tests.PlayMode
{
    public class ExpeditionTests
    {
        [UnityTest]
        public IEnumerator CheckpointAndEcho()
        {
            var go=new GameObject("PumpProbe");
            try
            {
                var m=go.AddComponent<RepairableMachine>();
                m.Init(new MachineSpawnDefinition{machineId="cistern_pump"},null);
                Assert.IsTrue(m.RestoreStage(RepairStage.Running));
                yield return null;
                var kit=go.GetComponent<ExpeditionKit>();
                Assert.IsFalse(go.transform.Find("Pump").GetComponent<AudioSource>().isPlaying);
                kit.Strike(0); kit.Strike(3); kit.Strike(4);
                Assert.IsFalse(kit.MelodySolved);
                kit.Strike(0); kit.Strike(2); kit.Strike(4);
                Assert.IsTrue(kit.MelodySolved);
                Assert.IsTrue(m.IsRepaired);
            }
            finally {Object.Destroy(go);}
        }
        [UnityTest]
        public IEnumerator WreckRoute()
        {
            var site=new GameObject("Site");
            try
            {
                var marker=new GameObject("Marker_flats_site").transform;
                marker.parent=site.transform;
                marker.position=new Vector3(151.55f,.1f,84.5f);
                ExpeditionKit.Wreck(site.transform);
                ExpeditionKit.Wreck(site.transform);
                yield return null;
                var rides=site.GetComponentsInChildren<ZiplineRuntime>();
                Assert.AreEqual(1,rides.Length);
                Assert.Less(Vector3.Distance(rides[0].DeckPath(0),new Vector3(150.104f,5.891f,93.745f)),.1f);
                Assert.Less(Vector3.Distance(rides[0].DeckPath(1),new Vector3(146.55f,-.3f,75.5f)),.1f);
                Assert.Greater(site.GetComponentsInChildren<ClimbableSurface>().Length,1);
            }
            finally {Object.Destroy(site);}
        }
        [UnityTest]
        public IEnumerator Bot()
        {
            var go=Object.Instantiate(Resources.Load<GameObject>("Expedition/SpikeStalker_Bot"));
            try
            {
                yield return null;
                var ai=go.GetComponent<SpikeStalkerCombatRuntime>();
                Assert.AreEqual(3,go.GetComponentInChildren<LODGroup>().lodCount);
                ai.OnStunned(1);
                Assert.AreEqual("Stun",ai.CurrentPose);
                ai.Defeat();
                Assert.AreEqual("Defeat",ai.CurrentPose);
            }
            finally {Object.Destroy(go);}
        }
    }
}
