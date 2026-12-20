using NUnit.Framework;
using Ziptide.Gameplay;
using Ziptide.Multiplayer.Augments;

namespace Ziptide.Tests.EditMode
{
    /// <summary>A4.5/4.6/4.7 pure layer: the augment clock, the slot rule, the effect hooks, the
    /// shared charge pool, and the locator's tiers/afterglow/Sixth-Sense scale. Headless.</summary>
    public class EquipmentSwapTests
    {
        [Test] public void SwappingDoesNotRefillSpentDash()
        {
            var go=new UnityEngine.GameObject();
            try
            {
                var c=go.AddComponent<AugmentController>();
                var dash=UnityEngine.Resources.Load<Ziptide.Content.AugmentDefinition>("Items/AugmentSurgeDash");
                var other=UnityEngine.Resources.Load<Ziptide.Content.AugmentDefinition>("Items/AugmentOverclock");
                c.Equip(dash);
                Assert.IsTrue(c.ActiveClock.TryActivate(100));
                Assert.AreEqual("surge_dash",c.Equip(other));
                Assert.IsTrue(c.ActiveClock.IsReady(101));
                c.Equip(dash);
                Assert.IsFalse(c.ActiveClock.TryActivate(101));
                Assert.IsTrue(c.ActiveClock.TryActivate(100+dash.cooldownSeconds));
            }
            finally { UnityEngine.Object.DestroyImmediate(go); AugmentEffects.ResetAll(); }
        }
    }

    public class FieldLoanTests
    {
        [TestCase(72)] [TestCase(90)] [TestCase(120)]
        public void JetFeathersWarnsLocksThenRequiresRelease(int hz)
        {
            var jet=new JetBurn();
            float dt=1f/hz, v=3;
            for(int i=0;i<hz/2;i++) v=jet.Step(v,16,3,true,dt);
            float warm=jet.Heat;
            for(int i=0;i<hz/4;i++) v=jet.Step(v,16,3,false,dt);
            Assert.Less(jet.Heat,warm);
            Assert.Less(v,0);
            float first=jet.Step(v,16,3,true,dt);
            Assert.Less(first,v);
            v=first;
            for(int i=0;i<hz/2;i++) v=jet.Step(v,16,3,true,dt);
            Assert.Greater(v,0);
            bool warning=false;
            for(int i=0;i<3*hz && !jet.Locked;i++)
            {
                warning |= jet.Meter.Warning;
                jet.Step(0,16,3,true,dt);
            }
            Assert.IsTrue(warning && jet.Locked);
            for(int i=0;i<hz*4;i++) jet.Step(0,16,3,true,dt);
            Assert.IsFalse(jet.Locked || jet.Burning);
            jet.Step(0,16,3,false,dt);
            jet.Step(0,16,3,true,dt);
            Assert.IsTrue(jet.Burning);
        }

        [Test] public void MeterReflectsActualChargesAndTimedRecharge()
        {
            var pool=new Ziptide.Multiplayer.WeaponCharge(2,4);
            pool.TryFire(0);
            Assert.IsTrue(AbilityMeter.Charges(pool,0).Warning);
            pool.TryFire(1);
            Assert.IsTrue(AbilityMeter.Charges(pool,3).Locked);
            Assert.AreEqual(.5f,AbilityMeter.Charges(pool,3).Available);
            Assert.AreEqual(1,AbilityMeter.Charges(pool,5).Available);
            var loan=new FieldLoan();
            loan.Start("jet_kit",3,15,24,0);
            Assert.IsTrue(loan.TimeMeter(13).Warning);
            Assert.IsTrue(loan.TimeMeter(16).Locked);
            Assert.AreEqual(.5f,loan.TimeMeter(27).Available);
        }

        [Test] public void LoanExpiresBeforeSharedCooldownAndTravelClearsBoth()
        {
            var loan=new FieldLoan();
            Assert.IsTrue(loan.Start("current_runner",1.35f,12,24,100));
            Assert.AreEqual(1.35f,loan.Sprint(111));
            Assert.AreEqual(1f,loan.Sprint(112));
            Assert.AreEqual(24,loan.Seconds(112));
            Assert.IsFalse(loan.Start("jet_kit",3,15,24,135.9));
            Assert.IsTrue(loan.Start("jet_kit",3,15,24,136));
            Assert.AreEqual(3,loan.Lift(150));
            Assert.AreEqual(0,loan.Lift(151));
            loan.Clear();
            Assert.AreEqual(0,loan.Seconds(152));
            Assert.IsFalse(loan.Start("bogus",1,12,24,153));
            Assert.IsFalse(FieldLoan.Supported("Arena"));
        }

        [TestCase("CurrentRunner","current_runner")]
        [TestCase("JetKit","jet_kit")]
        public void ResourceIsRealLoan(string suffix,string effect)
        {
            var d=UnityEngine.Resources.Load<Ziptide.Content.AugmentDefinition>("Items/Augment"+suffix);
            Assert.AreEqual("augment_"+effect,d.itemId);
            Assert.AreEqual(effect,d.effectId);
            Assert.IsTrue(new FieldLoan().Start(effect,d.magnitude,d.durationSeconds,d.cooldownSeconds,0));
        }
    }

    public class AugmentCoreTests
    {
        [TearDown]
        public void ResetStatics() => AugmentEffects.ResetAll(); // never leak a hook into another test

        // ── AugmentClock ─────────────────────────────────────────────────────
        [Test]
        public void Clock_ActiveThenCooldown_ThenReadyAgain()
        {
            var c = new AugmentClock(cooldownSeconds: 20, durationSeconds: 2);
            Assert.IsTrue(c.TryActivate(100));
            Assert.IsTrue(c.IsActive(101), "1s in — effect running");
            Assert.IsFalse(c.IsActive(102.5), "2.5s in — effect over");
            Assert.IsFalse(c.TryActivate(105), "cooldown runs AFTER the effect (until t=122)");
            Assert.IsFalse(c.TryActivate(121.9));
            Assert.IsTrue(c.TryActivate(122.1), "ready again");
        }

        [Test]
        public void Clock_ZeroDuration_GoesStraightToCooldown()
        {
            var c = new AugmentClock(cooldownSeconds: 8, durationSeconds: 0); // Surge Dash shape
            Assert.IsTrue(c.TryActivate(10));
            Assert.IsFalse(c.IsActive(10.01), "instant burst — never 'active'");
            Assert.IsFalse(c.TryActivate(17.9));
            Assert.IsTrue(c.TryActivate(18.1));
        }

        [Test]
        public void Clock_ReadyProgress_FillsOverTheCooldown()
        {
            var c = new AugmentClock(cooldownSeconds: 10, durationSeconds: 0);
            c.TryActivate(0);
            Assert.AreEqual(0.5f, c.ReadyProgress(5), 0.01f);
            Assert.AreEqual(1f, c.ReadyProgress(10.1), 0.01f);
        }

        // ── AugmentLoadout ───────────────────────────────────────────────────
        [Test]
        public void Loadout_OneActiveOnePassive_SwapReturnsTheDisplaced()
        {
            var l = new AugmentLoadout();
            Assert.IsNull(l.Equip(AugmentKind.Active, "surge_dash"));
            Assert.IsNull(l.Equip(AugmentKind.Passive, "sure_step"));
            Assert.AreEqual("surge_dash", l.Equip(AugmentKind.Active, "bubble_guard"),
                "equipping a second active SWAPS — slot scarcity is the balance");
            Assert.AreEqual("bubble_guard", l.ActiveId);
            Assert.AreEqual("sure_step", l.PassiveId, "the passive slot is untouched");
            Assert.IsTrue(l.Has("sure_step"));
            Assert.IsFalse(l.Has("surge_dash"), "displaced = no longer equipped");
        }

        // ── SharedChargePool (A4.6 heart) ────────────────────────────────────
        [Test]
        public void SharedPool_BothHands_DrainTheSamePool()
        {
            var p = new SharedChargePool(maxCharges: 2, rechargeSeconds: 1.5);
            Assert.IsTrue(p.TryFire(0));   // left hand
            Assert.IsTrue(p.TryFire(0.1)); // right hand — same pool
            Assert.IsFalse(p.TryFire(0.2), "two hands, TWO shots total — dual-wield adds no DPS");
            Assert.IsTrue(p.CanFire(1.8), "recharged together");
        }

        // ── LocatorState A4.7 ────────────────────────────────────────────────
        [Test]
        public void Locator_Tiers_CarryTheSpecTimings()
        {
            Assert.AreEqual(60.0, LocatorState.ForTier(1).CooldownSeconds, 1e-6);
            Assert.AreEqual(0.0, LocatorState.ForTier(1).AfterglowSeconds, 1e-6, "tier 1 = no trail");
            Assert.AreEqual(45.0, LocatorState.ForTier(2).CooldownSeconds, 1e-6);
            Assert.AreEqual(8.0, LocatorState.ForTier(2).AfterglowSeconds, 1e-6);
            Assert.AreEqual(30.0, LocatorState.ForTier(3).CooldownSeconds, 1e-6);
        }

        [Test]
        public void Locator_Afterglow_OpensOnPing_AndFades()
        {
            var s = new LocatorState(holdSeconds: 1.0, cooldownSeconds: 10.0, afterglowSeconds: 8.0);
            Assert.IsFalse(s.InAfterglow(0));
            // Hold to the ping.
            bool pinged = false;
            for (double t = 0; t <= 1.05 && !pinged; t += 0.05) pinged = s.Tick(t, 0.05, held: true);
            Assert.IsTrue(pinged);
            Assert.IsTrue(s.InAfterglow(5), "5s later the trail still glows");
            Assert.Greater(s.AfterglowRemaining(2), s.AfterglowRemaining(7), "and it FADES");
            Assert.IsFalse(s.InAfterglow(12), "expired");
        }

        [Test]
        public void Locator_SixthSense_HalvesTheCooldown_AtPingTime()
        {
            var s = new LocatorState(holdSeconds: 1.0, cooldownSeconds: 10.0);
            AugmentEffects.LocatorCooldownScale = 0.5f;
            bool pinged = false;
            for (double t = 0; t <= 1.05 && !pinged; t += 0.05) pinged = s.Tick(t, 0.05, held: true);
            Assert.IsTrue(pinged);
            Assert.IsFalse(s.Tick(4.0, 0.05, held: true), "still cooling at 4s...");
            s.Tick(6.2, 0.05, held: false); // ping fired at ~1s + 5s scaled cooldown → ready ~6s
            Assert.IsFalse(s.OnCooldown, "ready at ~6s, not ~11 — Sixth Sense halved it");
        }

        // ── AugmentEffects hooks ─────────────────────────────────────────────
        [Test]
        public void Effects_ResetAll_RestoresEveryDefault()
        {
            AugmentEffects.WeaponCooldownScale = 0.5f;
            AugmentEffects.SlowResistance = 0.5f;
            AugmentEffects.LocatorCooldownScale = 0.5f;
            AugmentEffects.MagnetReachMeters = 3f;
            AugmentEffects.ResetAll();
            Assert.AreEqual(1f, AugmentEffects.WeaponCooldownScale);
            Assert.AreEqual(0f, AugmentEffects.SlowResistance);
            Assert.AreEqual(1f, AugmentEffects.LocatorCooldownScale);
            Assert.AreEqual(0f, AugmentEffects.MagnetReachMeters);
        }
    }
}
