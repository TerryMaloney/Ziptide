using NUnit.Framework;
using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit.Interactables;
using Ziptide.Gameplay;
using Ziptide.Content;

namespace Ziptide.Tests.PlayMode
{
    public class WreckLatchTests
    {
        [Test]
        public void MovingBeaconCatchesGrazingPassButRejectsLaneReset()
        {
            var a=new Vector3(-3,0,5.8f);
            var b=new Vector3(3,0,5.8f);
            Assert.True(SpaceSalvageItemRuntime.WithinPass(a,b,out var nearest));
            Assert.Less(nearest.magnitude,6f);
            Assert.False(SpaceSalvageItemRuntime.WithinPass(Vector3.left*50,Vector3.right*50,out _));
            Assert.False(SpaceSalvageItemRuntime.WithinPass(a+Vector3.forward,b+Vector3.forward,out _));
        }

        [Test]
        public void LogAndAssistRequireProximity()
        {
            var latch=new WreckRelease();
            latch.Advance(false,true,100);
            Assert.IsFalse(latch.Open);
            latch.Advance(true,true,0);
            Assert.IsTrue(latch.Open);
            var fallback=new WreckRelease();
            fallback.Advance(true,false,100);
            Assert.IsFalse(fallback.Open);
            for(int i=0;i<100;i++) fallback.Advance(true,false,.25f);
            Assert.IsTrue(fallback.Open);
        }

        [UnityEngine.TestTools.UnityTest]
        public System.Collections.IEnumerator EitherOrderAndDuplicatePress()
        {
            foreach(int start in new[]{0,1})
            {
                var go=new GameObject("Wreck test");
                try
                {
                    go.AddComponent<CollectibleRuntime>().Init(new CollectibleSpawnDefinition{
                        placementId="flats_half",itemId="artifact_half_b"},null);
                    var latch=go.GetComponent<WreckLatchRuntime>();
                    var buttons=go.GetComponentsInChildren<XRSimpleInteractable>();
                    var grip=go.GetComponent<XRGrabInteractable>();
                    Assert.AreEqual(2,buttons.Length);
                    Assert.False(grip.enabled);
                    var args=new UnityEngine.XR.Interaction.Toolkit.SelectEnterEventArgs();
                    buttons[start].selectEntered.Invoke(args);
                    buttons[start].selectEntered.Invoke(args);
                    Assert.False(grip.enabled);
                    buttons[1-start].selectEntered.Invoke(args);
                    Assert.True(grip.enabled && go.GetComponent<SphereCollider>().enabled);
                    Assert.True(latch.IsOpen);
                    yield return null;
                    Assert.True(go && grip.enabled);
                }
                finally { Object.Destroy(go); }
                yield return null;
            }
        }
    }
}
