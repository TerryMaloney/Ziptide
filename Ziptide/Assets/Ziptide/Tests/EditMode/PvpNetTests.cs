using NUnit.Framework;
using Ziptide.Multiplayer;

namespace Ziptide.Tests.EditMode
{
    /// <summary>
    /// PvP network-contract tests (Phase 3 prep). Guards the transport seam via the loopback double:
    /// Send* must deliver the exact payload through On*. Pure/headless — no Photon, no scene.
    /// </summary>
    public class PvpNetTests
    {
        [Test]
        public void Slipstream_SplitsFollowTheBestCompleteLapOnly()
        {
            var lap=new Ziptide.Gameplay.SlipstreamLap();
            void Cross(int i,double now)
            {
                var centre=Ziptide.Gameplay.SlipstreamLap.Route[i]+UnityEngine.Vector3.up;
                var f=Ziptide.Gameplay.SlipstreamLap.Forward(i);
                Assert.IsTrue(lap.Step(centre-f,centre+f,now));
            }
            Cross(0,0);
            for(int i=1;i<=12;i++) Cross(i%12,i);
            Assert.IsTrue(lap.NewBest);
            Assert.AreEqual(1,lap.Completed);
            Cross(1,12.5);
            Assert.AreEqual(-500,lap.DeltaMs);
            lap.Cancel();
            Assert.IsFalse(lap.HasDelta);
            Cross(0,20);
            Cross(1,21.25);
            Assert.AreEqual(250,lap.DeltaMs);
            for(int i=2;i<=12;i++) Cross(i%12,20+i*1.25);
            Assert.AreEqual(3000,lap.DeltaMs);
            Assert.AreEqual(12000,lap.Best);
            Assert.AreEqual(2,lap.Completed);
        }

        [Test]
        public void Slipstream_CannotSkipReverseOrStartWide()
        {
            var lap = new Ziptide.Gameplay.SlipstreamLap();
            var p = Ziptide.Gameplay.SlipstreamLap.Route[0] + UnityEngine.Vector3.up;
            var z = UnityEngine.Vector3.forward;
            var x = UnityEngine.Vector3.right;
            Assert.IsFalse(lap.Step(p+z,p-z,1));
            Assert.IsFalse(lap.Step(p+3*x-z,p+3*x+z,2));
            Assert.IsTrue(lap.Step(p-z,p+z,3));
            Assert.IsFalse(lap.Step(p-z,p+z,4));
            Assert.AreEqual(1,lap.Next);
            Assert.IsFalse(lap.Step(p,p+6*x,5));
            Assert.IsFalse(lap.Running);
            Assert.AreEqual(0,lap.Best);
        }

        [Test]
        public void Slipstream_TraversesRealGeometryAndKeepsFasterLap()
        {
            var lap = new Ziptide.Gameplay.SlipstreamLap();
            var route = Ziptide.Gameplay.SlipstreamLap.Route;
            double time=0;
            var prev=route[0]+UnityEngine.Vector3.up-UnityEngine.Vector3.forward;
            Assert.IsTrue(lap.Step(prev,route[0]+UnityEngine.Vector3.up,0));
            for(int run=1;run<=2;run++)
            {
                for(int i=0;i<route.Length;i++)
                {
                    var a=route[i]+UnityEngine.Vector3.up;
                    var b=route[(i+1)%route.Length]+UnityEngine.Vector3.up;
                    for(int j=0;j<8;j++)
                    {
                        time+=run/8.0;
                        lap.Step(UnityEngine.Vector3.Lerp(a,b,j/8f),
                            UnityEngine.Vector3.Lerp(a,b,(j+1)/8f),time);
                    }
                    Assert.AreEqual((i+2)%route.Length,lap.Next);
                }
                Assert.AreEqual(12000*run,lap.Last);
                Assert.AreEqual(12000,lap.Best);
            }
        }


        [Test]
        public void Loopback_IsHost_LocalPlayerZero()
        {
            var t = new LoopbackPvpTransport();
            Assert.IsTrue(t.IsHost);
            Assert.AreEqual(PvpNetRole.Host, t.Role);
            Assert.AreEqual(0, t.LocalPlayerId);
        }

        [Test]
        public void Loopback_Fire_DeliversPayload()
        {
            var t = new LoopbackPvpTransport();
            FireMsg got = default;
            int calls = 0;
            t.OnFire += m => { got = m; calls++; };

            t.SendFire(new FireMsg { shooterId = 1, weapon = PvpWeapon.Taser });

            Assert.AreEqual(1, calls);
            Assert.AreEqual(1, got.shooterId);
            Assert.AreEqual(PvpWeapon.Taser, got.weapon);
        }

        [Test]
        public void Loopback_Hit_DeliversKillFlagAndAmount()
        {
            var t = new LoopbackPvpTransport();
            HitMsg got = default;
            t.OnHit += m => got = m;

            t.SendHit(new HitMsg { attackerId = 0, targetId = 1, weapon = PvpWeapon.Gravity, amount = 1, killed = true });

            Assert.AreEqual(1, got.targetId);
            Assert.AreEqual(PvpWeapon.Gravity, got.weapon);
            Assert.AreEqual(1, got.amount);
            Assert.IsTrue(got.killed);
        }

        [Test]
        public void Loopback_Score_DeliversPhaseAndWinner()
        {
            var t = new LoopbackPvpTransport();
            ScoreMsg got = default;
            t.OnScore += m => got = m;

            t.SendScore(new ScoreMsg { score0 = 10, score1 = 7, phase = PvpPhase.Ended, winnerIndex = 0 });

            Assert.AreEqual(PvpPhase.Ended, got.phase);
            Assert.AreEqual(0, got.winnerIndex);
            Assert.AreEqual(10, got.score0);
        }

        [Test]
        public void Loopback_Wall_DeliversPanelState()
        {
            var t = new LoopbackPvpTransport();
            WallMsg got = default;
            t.OnWall += m => got = m;

            t.SendWall(new WallMsg { panelId = 42, state = 2 });

            Assert.AreEqual(42, got.panelId);
            Assert.AreEqual(2, got.state);
        }

        [Test]
        public void Loopback_NoSubscriber_DoesNotThrow()
        {
            var t = new LoopbackPvpTransport();
            Assert.DoesNotThrow(() => t.SendPose(new PlayerPoseMsg { playerId = 1, heldWeapon = -1 }));
        }

        [Test]
        public void Loopback_Pose_RoundTripsHeadAndHands()
        {
            var t = new LoopbackPvpTransport();
            PlayerPoseMsg got = default;
            t.OnPose += m => got = m;

            t.SendPose(new PlayerPoseMsg
            {
                playerId = 3,
                headPos = new UnityEngine.Vector3(1, 2, 3),
                rHandPos = new UnityEngine.Vector3(4, 5, 6),
                heldWeapon = 2,
            });

            Assert.AreEqual(3, got.playerId);
            Assert.AreEqual(new UnityEngine.Vector3(1, 2, 3), got.headPos);
            Assert.AreEqual(new UnityEngine.Vector3(4, 5, 6), got.rHandPos);
            Assert.AreEqual(2, got.heldWeapon);
        }

        [Test]
        public void Hub_StartOnline_NoNetcode_StaysOnLoopback_AndReportsUnavailable()
        {
            // No adapter installed (headless test = no ZIPTIDE_PHOTON): StartOnline must not throw,
            // must return false, and must leave gameplay on the loopback transport.
            PvpNetHub.OnlineStarter = null;
            bool ok = PvpNetHub.StartOnline("ZIP-777");

            Assert.IsFalse(ok, "with no netcode compiled in, going online must fail gracefully");
            Assert.IsFalse(PvpNetHub.IsOnline);
            Assert.AreEqual("ZIP-777", PvpNetHub.RoomCode, "the requested room code is still recorded");
            Assert.IsInstanceOf<LoopbackPvpTransport>(PvpNetHub.Active);
        }

        [Test]
        public void Hub_StartOnline_InvokesInstalledStarterWithRoomCode()
        {
            string seen = null;
            PvpNetHub.OnlineStarter = code => { seen = code; return true; };
            try
            {
                bool ok = PvpNetHub.StartOnline("ZIP-042");
                Assert.IsTrue(ok);
                Assert.AreEqual("ZIP-042", seen, "the starter receives the room code");
            }
            finally { PvpNetHub.OnlineStarter = null; }
        }

        [Test]
        public void Hub_IsOnline_FollowsTransportSwap()
        {
            PvpNetHub.SetTransport(null);
            Assert.IsFalse(PvpNetHub.IsOnline, "loopback default is not online");

            PvpNetHub.SetTransport(new LoopbackPvpTransport());
            Assert.IsFalse(PvpNetHub.IsOnline, "an explicit loopback is still not online");

            PvpNetHub.SetTransport(new FakeOnlineTransport());
            Assert.IsTrue(PvpNetHub.IsOnline, "a non-loopback transport reads as online");

            PvpNetHub.SetTransport(null); // leave the static hub clean for other tests
        }

        /// <summary>A minimal non-loopback transport so IsOnline flips true without Photon.</summary>
        private sealed class FakeOnlineTransport : IPvpTransport
        {
            public PvpNetRole Role => PvpNetRole.Client;
            public bool IsHost => false;
            public int LocalPlayerId => 1;
            public event System.Action<PlayerPoseMsg> OnPose;
            public event System.Action<FireMsg> OnFire;
            public event System.Action<HitMsg> OnHit;
            public event System.Action<ScoreMsg> OnScore;
            public event System.Action<WallMsg> OnWall;
            public void SendPose(PlayerPoseMsg m) => OnPose?.Invoke(m);
            public void SendFire(FireMsg m) => OnFire?.Invoke(m);
            public void SendHit(HitMsg m) => OnHit?.Invoke(m);
            public void SendScore(ScoreMsg m) => OnScore?.Invoke(m);
            public void SendWall(WallMsg m) => OnWall?.Invoke(m);
        }
    }
}
