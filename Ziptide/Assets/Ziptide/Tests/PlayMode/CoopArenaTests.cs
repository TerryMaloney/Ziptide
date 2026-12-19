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
    /// <summary>TEAM vs SPIKES over a fake transport: the non-host mirror and the host's side.</summary>
    public class CoopArenaTests
    {
        private sealed class FakeCoop : IPvpTransport, IPvpCoopChannel
        {
            public bool Host;
            public readonly List<HitMsg> Hits = new List<HitMsg>();
            public readonly List<CoopMsg> Sent = new List<CoopMsg>();
            public PvpNetRole Role => Host ? PvpNetRole.Host : PvpNetRole.Client;
            public bool IsHost => Host;
            public int LocalPlayerId => PvpNetHub.LocalSeat;
            public void SendPose(PlayerPoseMsg msg) { }
            public void SendFire(FireMsg msg) { }
            public void SendHit(HitMsg msg) => Hits.Add(msg);
            public void SendScore(ScoreMsg msg) { }
            public void SendWall(WallMsg msg) { }
            public void SendCoop(CoopMsg msg) => Sent.Add(msg);
            public event Action<PlayerPoseMsg> OnPose { add { } remove { } }
            public event Action<FireMsg> OnFire { add { } remove { } }
            public event Action<HitMsg> OnHit;
            public event Action<ScoreMsg> OnScore { add { } remove { } }
            public event Action<WallMsg> OnWall { add { } remove { } }
            public event Action<CoopMsg> OnCoop;
            public void Deliver(HitMsg m) => OnHit?.Invoke(m);
            public void Deliver(CoopMsg m) => OnCoop?.Invoke(m);
        }

        private readonly List<Object> _spawned = new List<Object>();

        [TearDown]
        public void TearDown()
        {
            foreach (var o in _spawned) if (o != null) Object.Destroy(o);
            _spawned.Clear();
            foreach (var p in Object.FindObjectsByType<CoopBotPuppet>(FindObjectsSortMode.None)) Object.Destroy(p.gameObject);
            foreach (var m in Object.FindObjectsByType<SpawnMarkerRuntime>(FindObjectsSortMode.None))
                if (m != null && m.markerId.StartsWith("net_seat_")) Object.Destroy(m.gameObject);
            PvpNetHub.SetTransport(null);
            PvpNetHub.SetRoster(-1, null);
            PvpNetSession.ResetRoomRules();
            PvpBot.RemoteTargetPicker = null;
        }

        private IEnumerator Room(FakeCoop net, int mySeat)
        {
            var dirGo = new GameObject("PvpMatchDirector");
            _spawned.Add(dirGo);
            dirGo.AddComponent<PvpMatchDirector>();
            var playerGo = new GameObject("PvpPlayer");
            _spawned.Add(playerGo);
            playerGo.AddComponent<PvpPlayer>();
            yield return null;
            PvpNetHub.SetTransport(net);
            PvpNetHub.SetRoster(mySeat, new[] { 0, 1, 2 });
            PvpMatchDirector.Instance.Reconfigure(NetSlots.MaxSeats, 10);
            var s = new GameObject("Session");
            _spawned.Add(s);
            s.AddComponent<PvpNetSession>();
            yield return null;
            net.Deliver(new CoopMsg { kind = CoopKind.Mode, a = 1 });
            Assert.IsTrue(PvpNetSession.CoopOnline, "the room switched to TEAM vs SPIKES");
        }

        [UnityTest]
        public IEnumerator NonHostMirrorsSpikesAndSendsHitsToTheHost()
        {
            var net = new FakeCoop { Host = false };
            yield return Room(net, 1);

            net.Deliver(new CoopMsg { kind = CoopKind.Bot, a = 42, b = 0, c = 1, pos = new Vector3(905, 100, 905), f = 90 });
            var puppet = Object.FindFirstObjectByType<CoopBotPuppet>();
            Assert.IsNotNull(puppet, "the host's Spike appears");
            Assert.IsNotNull(puppet.transform.Find("SpikeBody"), "as Spike, not a capsule");

            puppet.ReceiveHit(PvpWeapon.Taser, puppet.transform.position, Vector3.forward);
            Assert.IsTrue(net.Sent.Exists(m => m.kind == CoopKind.BotHit && m.a == 42 && m.c == 1), "hit goes to the host");

            net.Deliver(new CoopMsg { kind = CoopKind.BotFire, a = 42, pos = new Vector3(905, 101, 905), dir = Vector3.forward * 5 });
            Assert.IsNotNull(GameObject.Find("PvpBolt_Mirror"), "the host's bolt is drawn");

            net.Deliver(new CoopMsg { kind = CoopKind.Wave, a = 2, b = 1, c = 7, f = 0 });
            StringAssert.Contains("wave 2", PvpNetSession.Instance.CoopStatus);

            var mate = new GameObject("Teammate");
            _spawned.Add(mate);
            var target = mate.AddComponent<RemotePvpTarget>();
            target.Init(0);
            target.ReceiveHit(PvpWeapon.Taser, Vector3.zero, Vector3.forward);
            Assert.IsEmpty(net.Hits, "no friendly fire in TEAM vs SPIKES");

            var player = Object.FindFirstObjectByType<PvpPlayer>();
            for (int i = 0; i < 40 && player.IsAlive; i++)
                net.Deliver(new HitMsg { attackerId = CoopRules.SpikeAttacker, targetId = 1, weapon = PvpWeapon.Taser });
            yield return null;
            Assert.IsEmpty(net.Hits, "going down to a Spike is a respawn, never an announced kill");
            Assert.AreEqual(0, PvpMatchDirector.Instance.Score(1) + PvpMatchDirector.Instance.Score(2), "nobody scored my death");

            net.Deliver(new CoopMsg { kind = CoopKind.Mode, a = 0 });
            Assert.IsFalse(PvpNetSession.CoopOnline);
            yield return null; // Destroy lands at end of frame
            Assert.IsNull(Object.FindFirstObjectByType<CoopBotPuppet>(), "puppets cleared with the mode");
        }

        [UnityTest]
        public IEnumerator HostMirrorsItsSpikesAndAppliesRemoteHits()
        {
            var net = new FakeCoop { Host = true };
            yield return Room(net, 0);

            var botGo = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            _spawned.Add(botGo);
            botGo.transform.position = new Vector3(950, 100, 950);
            var bot = botGo.AddComponent<PvpBot>();
            yield return new WaitForSeconds(0.7f);

            Assert.IsTrue(net.Sent.Exists(m => m.kind == CoopKind.Bot && m.a == bot.NetId && m.c == 1), "snapshots go out");
            Assert.IsNotNull(PvpBot.RemoteTargetPicker, "host Spikes hunt every headset's players");

            for (int i = 0; i < 40 && bot.IsAlive; i++)
                net.Deliver(new CoopMsg { kind = CoopKind.BotHit, a = bot.NetId, b = (int)PvpWeapon.Gravity, c = 2 });
            Assert.IsFalse(bot.IsAlive, "P3's hits downed the host's Spike");

            PvpNetSession.Instance.SendSpikeHit(2);
            Assert.AreEqual(1, net.Hits.Count);
            Assert.AreEqual(CoopRules.SpikeAttacker, net.Hits[0].attackerId);
            Assert.AreEqual(2, net.Hits[0].targetId);
        }
    }
}
