using NUnit.Framework;
using System.Reflection;
using UnityEngine;
using Ziptide.Gameplay;

namespace Ziptide.Tests.PlayMode
{
    public class ArenaPanelTests
    {
        [Test]
        public void HeadOnBotRoundsPanelWithoutCrossingSolidBricks()
        {
            var origin = new Vector3(700, 100, 700);
            var panel = new GameObject("IsolatedPanel");
            var actor = new GameObject("IsolatedBot");
            try
            {
                panel.SetActive(false);
                panel.transform.position = origin;
                var wall = panel.AddComponent<BreakableWall>();
                wall.cols = 5;
                wall.rows = 4;
                panel.SetActive(true);
                actor.transform.position = origin - Vector3.forward * 2;
                var bot = actor.AddComponent<PvpBot>();
                var move = typeof(PvpBot).GetMethod("CollideMove", BindingFlags.NonPublic | BindingFlags.Instance);
                Physics.SyncTransforms();
                var target = origin + Vector3.forward * 4;
                for (int i = 0; i < 350; i++)
                {
                    var from = actor.transform.position;
                    var to = Vector3.MoveTowards(from, target, 0.04f);
                    var next = (Vector3)move.Invoke(bot, new object[] { from, to });
                    var offset = next - origin;
                    Assert.IsFalse(Mathf.Abs(offset.x) < 1.9f && Mathf.Abs(offset.z) < 0.4f,
                        "Bot passed through solid bricks");
                    actor.transform.position = next;
                    if ((next - target).sqrMagnitude < 0.01f) break;
                }
                Assert.Less(Vector3.Distance(actor.transform.position, target), 0.1f);
            }
            finally
            {
                Object.Destroy(actor);
                Object.Destroy(panel);
            }
        }
    }
}
