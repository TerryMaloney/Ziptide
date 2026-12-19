using System;
using System.Collections;
using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;
using Ziptide.Gameplay;
using Ziptide.Multiplayer;
using Object = UnityEngine.Object;

namespace Ziptide.Tests.PlayMode
{
    /// <summary>
    /// The 2026-12-19 arena pass: Spike bodies on bots, and a full online hit → kill → scoreboard exchange
    /// over a fake transport (no Photon, no second headset), seen from seat P2.
    /// </summary>
    public class FamilyArenaTests
    {
        private sealed class FakeTransport : IPvpTransport
        {
            public readonly List<HitMsg> Hits = new List<HitMsg>();
            public readonly List<FireMsg> Fires = new List<FireMsg>();
            public PvpNetRole Role => PvpNetRole.Client;
            public bool IsHost => false;
            public int LocalPlayerId => PvpNetHub.LocalSeat;
            public void SendPose(PlayerPoseMsg msg) { }
            public void SendFire(FireMsg msg) => Fires.Add(msg);
            public void SendHit(HitMsg msg) => Hits.Add(msg);
            public void SendScore(ScoreMsg msg) { }
            public void SendWall(WallMsg msg) { }
            public event Action<PlayerPoseMsg> OnPose { add { } remove { } }
            public event Action<FireMsg> OnFire;
            public event Action<HitMsg> OnHit;
            public event Action<ScoreMsg> OnScore { add { } remove { } }
            public event Action<WallMsg> OnWall { add { } remove { } }
            public void Deliver(HitMsg m) => OnHit?.Invoke(m);
            public void Deliver(FireMsg m) => OnFire?.Invoke(m);
        }

        private readonly List<Object> _spawned = new List<Object>();

        [TearDown]
        public void TearDown()
        {
            PvpNetHub.SetTransport(null);
            PvpNetHub.SetRoster(-1, null);
            foreach (var o in _spawned) if (o != null) Object.Destroy(o);
            _spawned.Clear();
            foreach (var m in Object.FindObjectsByType<SpawnMarkerRuntime>(FindObjectsSortMode.None))
                if (m != null && m.markerId.StartsWith("net_seat_")) Object.Destroy(m.gameObject);
        }

        [UnityTest]
        public IEnumerator BotWearsSpikeAndKeepsOnlyItsCapsuleHitbox()
        {
            var bot = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            _spawned.Add(bot);
            bot.transform.position = new Vector3(900, 100, 900);
            var pvpBot = bot.AddComponent<PvpBot>();
            yield return null;

            var body = bot.transform.Find("SpikeBody");
            Assert.IsNotNull(body, "Spike body missing (Resources/Expedition/SpikeStalker_Bot)");
            Assert.IsFalse(bot.GetComponent<MeshRenderer>().enabled, "red capsule still visible");
            Assert.AreEqual(1, bot.GetComponentsInChildren<Collider>(true).Length, "only the capsule may collide");
            Assert.IsEmpty(bot.GetComponentsInChildren<CreatureRuntime>(true), "Spike AI must be stripped");
            Assert.IsNotNull(body.GetComponent<Animator>(), "Spike animator missing");
            Assert.AreEqual(-1f, body.localPosition.y, 0.01f, "feet should sit at the capsule bottom");

            var visual = body.GetComponent<PvpBotSpikeVisual>();
            visual.Telegraph();
            Assert.AreEqual("AimAnticipation", visual.Pose);
            pvpBot.ReceiveHit(PvpWeapon.Gravity, bot.transform.position, Vector3.forward);
            yield return null;
            Assert.IsTrue(pvpBot.IsAlive);
        }

        [UnityTest]
        public IEnumerator CountdownHoldsBotsAndMyHitsShowMarkers()
        {
            PvpCountdown.Run();
            yield return null;
            Assert.IsTrue(PvpCountdown.Active, "bots hold during 3-2-1");
            yield return new WaitForSeconds(3.8f);
            Assert.IsFalse(PvpCountdown.Active, "GO releases them");

            var bot = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            _spawned.Add(bot);
            bot.transform.position = new Vector3(980, 100, 980);
            var pvpBot = bot.AddComponent<PvpBot>();
            yield return null;
            PvpHitSource.Report(0);
            pvpBot.ReceiveHit(PvpWeapon.Taser, bot.transform.position, Vector3.forward);
            Assert.IsNotNull(GameObject.Find("__HitMarker"), "my hit pops a marker");
            yield return new WaitForSeconds(0.9f);
            Assert.IsNull(GameObject.Find("__HitMarker"), "and it fades away");
        }
        [UnityTest]
        public IEnumerator PodiumShowsWinnerAndRematchClearsIt_SpikesWearHealthPips()
        {
            var camGo = new GameObject("PodiumCam") { tag = "MainCamera" };
            _spawned.Add(camGo);
            camGo.AddComponent<Camera>().transform.position = new Vector3(1000, 1.6f, 1000);
            var dirGo = new GameObject("PvpMatchDirector");
            _spawned.Add(dirGo);
            var dir = dirGo.AddComponent<PvpMatchDirector>();
            var podium = PvpPodium.Ensure();
            _spawned.Add(podium.gameObject);
            yield return null;
            dir.Reconfigure(2, 1);
            dir.RegisterExternalKill(0, 1);
            Assert.AreEqual(PvpPhase.Ended, dir.Phase);
            Assert.IsNotNull(GameObject.Find("PodiumCard"), "the podium appears when the match ends");
            dir.RematchNow();
            yield return null;
            Assert.IsNull(GameObject.Find("PodiumCard"), "and clears on rematch");

            var bot = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            _spawned.Add(bot);
            bot.transform.position = new Vector3(1010, 100, 1010);
            var pvpBot = bot.AddComponent<PvpBot>();
            yield return null;
            var pips = bot.transform.Find("HealthPips");
            Assert.IsNotNull(pips, "Spike shows its health");
            Assert.AreEqual(PvpRules.MaxHealth, pips.childCount);
        }
        [UnityTest]
        public IEnumerator OnlineHitsKillsAndScoresAgreeFromSeatP2()
        {
            var dirGo = new GameObject("PvpMatchDirector");
            _spawned.Add(dirGo);
            var dir = dirGo.AddComponent<PvpMatchDirector>();
            var playerGo = new GameObject("PvpPlayer");
            _spawned.Add(playerGo);
            var player = playerGo.AddComponent<PvpPlayer>();
            yield return null;

            var net = new FakeTransport();
            PvpNetHub.SetTransport(net);
            PvpNetHub.SetRoster(1, new[] { 0, 1, 2 }); // I am P2 in a three-headset room
            dir.Reconfigure(NetSlots.MaxSeats, 3);
            var sessionGo = new GameObject("Session");
            _spawned.Add(sessionGo);
            sessionGo.AddComponent<PvpNetSession>();
            yield return null;
            Assert.IsTrue(PvpNetHub.InSeatedRoom);
            Assert.AreEqual("net_seat_1", player.spawnMarkerId, "P2 spawns at its own seat marker");

            // 1. My weapon hits P3's avatar → a hit goes to seat 2, attributed to me (seat 1).
            var remote = new GameObject("Remote");
            _spawned.Add(remote);
            var target = remote.AddComponent<RemotePvpTarget>();
            target.Init(2);
            Assert.AreEqual(2, target.PlayerIndex, "P3 is local index 2 when I am P2");
            target.ReceiveHit(PvpWeapon.Taser, Vector3.zero, Vector3.forward);
            Assert.AreEqual(1, net.Hits.Count);
            Assert.AreEqual(1, net.Hits[0].attackerId);
            Assert.AreEqual(2, net.Hits[0].targetId);
            Assert.IsFalse(net.Hits[0].killed);

            // 2. P1 shoots me until I drop → my headset announces the kill, credited to P1.
            net.Hits.Clear();
            for (int i = 0; i < 40 && player.IsAlive && net.Hits.Count == 0; i++)
                net.Deliver(new HitMsg { attackerId = 0, targetId = 1, weapon = PvpWeapon.Gravity, amount = 1 });
            Assert.AreEqual(1, net.Hits.Count, "my death must be announced exactly once");
            Assert.IsTrue(net.Hits[0].killed);
            Assert.AreEqual(0, net.Hits[0].attackerId);
            Assert.AreEqual(1, net.Hits[0].targetId);
            Assert.AreEqual(1, dir.Score(NetSlots.LocalIndexOf(0, 1)), "P1 scored on my board");
            StringAssert.Contains("TAGGED BY P1", PvpNetSession.Instance.Banner);

            // 3. Another headset announces P3 downed P1 → my board credits P3, no re-announce.
            net.Hits.Clear();
            net.Deliver(new HitMsg { attackerId = 2, targetId = 0, killed = true });
            Assert.AreEqual(1, dir.Score(NetSlots.LocalIndexOf(2, 1)), "P3 scored on my board");
            Assert.IsEmpty(net.Hits, "remote kills are never re-broadcast");
            net.Deliver(new HitMsg { attackerId = 1, targetId = 2, killed = true });
            Assert.AreEqual(1, dir.Score(0), "my tag on P3 counts for me");
            StringAssert.Contains("YOU TAGGED P3", PvpNetSession.Instance.Banner);

            // 4. Shots: mine go out under my seat; theirs are drawn, not re-sent.
            PvpFireFeed.Report(PvpWeapon.Taser, Vector3.zero, Vector3.forward);
            Assert.AreEqual(1, net.Fires.Count);
            Assert.AreEqual(1, net.Fires[0].shooterId);
            net.Deliver(new FireMsg { shooterId = 0, weapon = PvpWeapon.Taser, origin = Vector3.zero, direction = Vector3.forward });
            Assert.AreEqual(1, net.Fires.Count);
        }
    }
}
