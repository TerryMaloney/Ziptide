using System.Collections;
using System.Reflection;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;
using UnityEngine.XR.Interaction.Toolkit.Interactables;
using Ziptide.Gameplay;
using Ziptide.Multiplayer.Conquest;

namespace Ziptide.Tests.PlayMode
{
    public class ConquestHandoffTests
    {
        [UnityTest]
        public IEnumerator PassTwice_HidesIntelAndAdvancesExactlyOneRound() => Pass(false);

        [UnityTest]
        public IEnumerator Claims_PagesWrapAndHandoffOpensAtHome() => Pass(true);

        private IEnumerator Pass(bool large)
        {
            var oldState = ConquestSession.State;
            var oldPending = ConquestSession.Pending;
            var oldSide = ConquestSession.ActiveSide;
            var oldMode = ConquestSession.Hotseat;
            var oldScene = ConquestSession.ReturnScene;
            var root = new GameObject("HandoffTest");
            var oldProtect = ConquestSession.ProtectSave;
            var state = large ? ClaimsMap.Create() : ConquestGalaxy.BuildTwoPlayer(ConquestGalaxy.ChapterOneTwoSeeds());
            var first = state.turn;
            try
            {
                ConquestSession.Clear();
                ConquestSession.State = state;
                root.AddComponent<ConquestTableRuntime>();
                yield return null;

                var board = root.transform.Find("PlaySurface");
                if (large)
                {
                    board.Find("Tile_< SECTOR").GetComponent<XRSimpleInteractable>().selectEntered.Invoke(null);
                    Assert.IsTrue(board.Find("Sector_9").gameObject.activeInHierarchy);
                    Assert.IsFalse(board.Find("Sector_0").gameObject.activeInHierarchy);
                    board.Find("Tile_SECTOR >").GetComponent<XRSimpleInteractable>().selectEntered.Invoke(null);
                    Assert.IsTrue(board.Find("Sector_0").gameObject.activeInHierarchy);
                }
                var gate = root.transform.Find("Handoff");
                var end = board.Find("Tile_END TURN").GetComponent<XRSimpleInteractable>();
                var ready = gate.Find("Tile_READY").GetComponent<XRSimpleInteractable>();
                Assert.IsTrue(board.gameObject.activeInHierarchy);
                Assert.IsFalse(gate.gameObject.activeInHierarchy);
                var profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
                var flags = profile?.flags;
                try
                {
                    if (profile != null) profile.flags = new System.Collections.Generic.List<string>();
                    board.Find("Tile_HOTSEAT").GetComponent<XRSimpleInteractable>().selectEntered.Invoke(null);
                    for (int i = 0; i < 2; i++)
                    {
                        end.selectEntered.Invoke(null);
                        end.selectEntered.Invoke(null); // queued second selection
                        ready.selectEntered.Invoke(null); // same frame, must be ignored
                        Assert.IsFalse(board.gameObject.activeInHierarchy);
                        Assert.IsTrue(gate.gameObject.activeInHierarchy);
                        Assert.AreEqual(1 - i, ConquestSession.ActiveSide);
                        Assert.AreEqual(first + i, state.turn);
                        foreach (var label in root.GetComponentsInChildren<TextMesh>())
                            StringAssert.DoesNotContain("FLUX", label.text);
                        // Expire the input guard without sleeping or allowing an autosave frame.
                        typeof(ConquestTableRuntime).GetField("_readyAt",
                            BindingFlags.Instance | BindingFlags.NonPublic)
                            .SetValue(root.GetComponent<ConquestTableRuntime>(), -1f);
                        ready.selectEntered.Invoke(null);
                        Assert.IsTrue(board.gameObject.activeInHierarchy);
                        Assert.IsFalse(gate.gameObject.activeInHierarchy);
                        if (large) Assert.IsTrue(board.Find(i==0 ? "Sector_5" : "Sector_0").gameObject.activeInHierarchy);
                        Assert.IsTrue(System.Array.Exists(board.GetComponentsInChildren<TextMesh>(),
                            t => t.text.Contains("FLUX") && t.text.Contains(i == 0 ? "RED" : "CYAN")));
                    }
                }
                finally { if (profile != null) profile.flags = flags; }
            }
            finally
            {
                root.SetActive(false);
                Object.Destroy(root);
                ConquestSession.ProtectSave = oldProtect;
                ConquestSession.State = oldState;
                ConquestSession.Pending = oldPending;
                ConquestSession.ActiveSide = oldSide;
                ConquestSession.Hotseat = oldMode;
                ConquestSession.ReturnScene = oldScene;
            }
        }
    }
}
