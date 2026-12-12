using System.Collections;
using System.Reflection;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;
using UnityEngine.XR.Interaction.Toolkit.Interactables;
using Ziptide.Gameplay;

namespace Ziptide.Tests.PlayMode
{
    public class LodgePlayTests
    {
        [UnityTest] public IEnumerator MenuSwitchesWithoutTravelAndResetsConfirmation()
        {
            var root=new GameObject("LodgeMenuFixture");
            try
            {
                root.AddComponent<Camera>();
                var menu=root.AddComponent<PlayerMenuRuntime>();
                var type=typeof(PlayerMenuRuntime);
                const BindingFlags flags=BindingFlags.Instance|BindingFlags.NonPublic;
                void Toggle() => type.GetMethod("OpenMenu",flags).Invoke(menu,null);
                Toggle();
                var board=(GameObject)type.GetField("_menuRoot",flags).GetValue(menu);
                void Tap(string label)
                {
                    var button=board.transform.Find("Key_"+label+"/"+label);
                    Assert.IsTrue(button && button.gameObject.activeInHierarchy,label);
                    button.GetComponent<XRSimpleInteractable>().selectEntered.Invoke(null);
                }
                foreach(string label in new[]{"Race","Fly","Arena","Grow","Build","Claims"})
                    Assert.True(board.transform.Find("Key_"+label).gameObject.activeInHierarchy);
                Tap("Race");
                Assert.True(menu.IsOpen);
                Tap("Garden");
                Assert.False(board.transform.Find("Key_Race").gameObject.activeInHierarchy);
                Tap("RILL");
                Tap("Play");
                Assert.AreEqual(-1,type.GetField("armed",flags).GetValue(menu));
                Assert.True(board.transform.Find("Key_Race").gameObject.activeInHierarchy);
                Assert.False(board.transform.Find("Key_Stop").gameObject.activeInHierarchy);
            }
            finally { root.SetActive(false); Object.Destroy(root); }
            yield return null;
        }
    }
}
