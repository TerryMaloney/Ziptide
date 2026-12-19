using NUnit.Framework;
using UnityEngine;
using Ziptide.Ship;

namespace Ziptide.Tests.EditMode
{
    /// <summary>
    /// P4b stick-shaping contracts (Xbox-parity pass v1.2): signed symmetric throttle AND strafe
    /// (both rescaled past the deadzone — FlightModel owns the speed caps), pitch deadzone, and
    /// the snap-yaw HOLD-TO-REPEAT latch — the first flick snaps immediately, holding repeats on a
    /// fixed cadence (never faster), and returning near center re-arms the instant response. Snaps
    /// stay discrete: analog flight is tested separately. Pure, headless.
    /// </summary>
    public class FlightInputCoreTests
    {
        [Test]
        public void AnalogPilot_HasFineControlAndConsistentTravel()
        {
            float Y(float x) => FlightInputCore.ShapeAnalog(Vector2.up, new Vector2(x,0)).Yaw;
            Assert.AreEqual(0f, Y(.14f));
            Assert.That(Y(.5f), Is.InRange(.1f,.4f));
            Assert.AreEqual(-Y(.5f), Y(-.5f));
            foreach (var hz in new[]{72,90})
                Assert.AreEqual(65f, FlightInputCore.TurnDegrees(Y(1),1f/hz)*hz,.001f);
            Assert.Less(FlightInputCore.TurnDegrees(Y(1),.5f),4f);
        }

        [Test]
        public void Throttle_IsSigned_AndSymmetricallyRescaledPastDeadzone()
        {
            var latch = new FlightYawLatch { Armed = true };
            Assert.AreEqual(0f, FlightInputCore.Shape(new Vector2(0f, 0.1f), Vector2.zero, ref latch, 0f).Throttle,
                "Inside the deadzone the throttle must stay zero.");
            Assert.AreEqual(0f, FlightInputCore.Shape(new Vector2(0f, -0.1f), Vector2.zero, ref latch, 0f).Throttle,
                "The deadzone is symmetric — a resting stick never reverses.");
            Assert.AreEqual(1f, FlightInputCore.Shape(new Vector2(0f, 1f), Vector2.zero, ref latch, 0f).Throttle, 1e-4f,
                "Full deflection must reach full throttle despite the deadzone rescale.");
            Assert.AreEqual(-1f, FlightInputCore.Shape(new Vector2(0f, -1f), Vector2.zero, ref latch, 0f).Throttle, 1e-4f,
                "Full pull-back is full reverse intent (FlightModel caps the actual reverse speed).");
            float half = FlightInputCore.Shape(new Vector2(0f, 0.575f), Vector2.zero, ref latch, 0f).Throttle;
            Assert.AreEqual(0.5f, half, 1e-3f, "Deadzone rescale should be linear to full deflection.");
        }

        [Test]
        public void Strafe_FillsLeftStickX_WithTheSameShaping()
        {
            var latch = new FlightYawLatch { Armed = true };
            Assert.AreEqual(0f, FlightInputCore.Shape(new Vector2(0.1f, 0f), Vector2.zero, ref latch, 0f).Strafe,
                "Strafe respects the deadzone.");
            Assert.AreEqual(1f, FlightInputCore.Shape(new Vector2(1f, 0f), Vector2.zero, ref latch, 0f).Strafe, 1e-4f);
            Assert.AreEqual(-0.5f, FlightInputCore.Shape(new Vector2(-0.575f, 0f), Vector2.zero, ref latch, 0f).Strafe, 1e-3f,
                "Strafe shaping mirrors throttle shaping in both directions.");
        }

        [Test]
        public void Pitch_HasDeadzone_AndPassesThrough()
        {
            var latch = new FlightYawLatch { Armed = true };
            Assert.AreEqual(0f, FlightInputCore.Shape(Vector2.zero, new Vector2(0f, 0.1f), ref latch, 0f).Pitch);
            Assert.AreEqual(-0.8f, FlightInputCore.Shape(Vector2.zero, new Vector2(0f, -0.8f), ref latch, 0f).Pitch, 1e-4f);
        }

        [Test]
        public void YawFlick_SnapsImmediately_ThenRepeatsOnCadence_WhileHeld()
        {
            var latch = new FlightYawLatch { Armed = true };
            var held = new Vector2(0.9f, 0f);

            Assert.AreEqual(1, FlightInputCore.Shape(Vector2.zero, held, ref latch, 10.0f).YawSnap,
                "An armed flick snaps immediately.");
            Assert.AreEqual(0, FlightInputCore.Shape(Vector2.zero, held, ref latch, 10.1f).YawSnap,
                "Holding does not snap again before the repeat cadence.");
            Assert.AreEqual(0, FlightInputCore.Shape(Vector2.zero, held, ref latch, 10.3f).YawSnap);
            Assert.AreEqual(1, FlightInputCore.Shape(Vector2.zero, held, ref latch, 10.0f + FlightInputCore.RepeatSeconds).YawSnap,
                "Holding the stick repeats a snap on the cadence — Xbox players keep turning.");
            Assert.AreEqual(0, FlightInputCore.Shape(Vector2.zero, held, ref latch, 10.5f).YawSnap,
                "…and the cadence restarts after each repeat (never faster).");
        }

        [Test]
        public void YawLatch_RearmsNearCenter_ForInstantResponse()
        {
            var latch = new FlightYawLatch { Armed = true };
            FlightInputCore.Shape(Vector2.zero, new Vector2(0.9f, 0f), ref latch, 20.0f);   // snap
            FlightInputCore.Shape(Vector2.zero, new Vector2(0.45f, 0f), ref latch, 20.05f); // between zones: nothing
            Assert.IsFalse(latch.Armed, "Between rearm and snap thresholds nothing fires or rearms.");

            FlightInputCore.Shape(Vector2.zero, new Vector2(0.1f, 0f), ref latch, 20.1f);   // near center
            var second = FlightInputCore.Shape(Vector2.zero, new Vector2(-0.9f, 0f), ref latch, 20.15f);
            Assert.AreEqual(-1, second.YawSnap,
                "After re-arming near center a new flick snaps the other way immediately, no cadence wait.");
        }
        [Test]
        public void HelmOverridesOnlyGrabbedAxesAndReleasesImmediately()
        {
            var sticks = new FlightInputFrame { Throttle=.7f, Strafe=.3f, Pitch=.8f, Yaw=-.9f };
            var y = FlightInputCore.WithHelm(sticks,false,1,true,-.2f,.25f);
            Assert.AreEqual(.25f,y.Yaw);
            Assert.AreEqual(-.2f,y.Pitch);
            Assert.AreEqual(.7f,y.Throttle);
            Assert.AreEqual(.3f,y.Strafe);
            var t = FlightInputCore.WithHelm(sticks,true,0,false,1,1);
            Assert.AreEqual(0f,t.Throttle);
            Assert.AreEqual(sticks.Yaw,t.Yaw);
            Assert.AreEqual(sticks,FlightInputCore.WithHelm(sticks,false,1,false,1,1));
        }
        [Test]
        public void RollIgnoresTapsAndDoesNotRepeat()
        {
            float held=0;
            for(int n=0;n<12;n++)
                Assert.IsFalse(FlightInputCore.HoldRoll(n%3!=2,.05f,ref held));
            int count=0;
            for(int n=0;n<144;n++)
                if(FlightInputCore.HoldRoll(true,1f/72,ref held)) count++;
            Assert.AreEqual(1,count);
        }
    }
}
