using UnityEngine;

namespace Ziptide.Ship
{
    /// <summary>One shaped frame of pilot intent, ready for FlightModel.Tick / SnapYaw.</summary>
    public struct FlightInputFrame
    {
        public float Throttle;     // -1..1 — signed target speed fraction (negative = reverse)
        public float Strafe;       // -1..1 — lateral slide intent (FlightModel caps the speed)
        public float Pitch;        // -1..1 — slow world tilt
        public float Yaw;
        public int YawSnap;        // -1 / 0 / +1 — at most one discrete snap per frame
    }

    /// <summary>Cross-frame state for the snap-yaw latch. Keep one per pilot and pass by ref.</summary>
    public struct FlightYawLatch
    {
        public bool Armed;          // true = the next threshold-crossing snaps immediately
        public float NextRepeatAt;  // while held past threshold, the next auto-repeat time
    }

    /// <summary>
    /// Analog steering by default. Shape retains the legacy comfort latch for explicit callers.
    /// </summary>
    public static class FlightInputCore
    {
        public static FlightInputFrame ShapeAnalog(Vector2 left, Vector2 right)
        {
            float yaw = Rescale(right.x);
            return new FlightInputFrame {
                Throttle = Rescale(left.y), Strafe = Rescale(left.x), Pitch = Rescale(right.y),
                Yaw = yaw * (.4f + .6f * Mathf.Abs(yaw))
            };
        }

        /// <summary>Physical controls own only their held axes. Never sum duplicate inputs.</summary>
        public static FlightInputFrame WithHelm(FlightInputFrame sticks, bool lever, float thrust,
            bool yoke, float pitch, float yaw)
        {
            if (lever) sticks.Throttle = Mathf.Clamp(thrust,-1f,1f);
            if (yoke)
            {
                sticks.YawSnap = 0;
                sticks.Yaw = Mathf.Clamp(yaw,-1f,1f);
                sticks.Pitch = Mathf.Clamp(pitch,-1f,1f);
            }
            return sticks;
        }

        /// <summary>Tap is inert. Fire once per deliberate hold, then require release.</summary>
        public static bool HoldRoll(bool down, float dt, ref float held)
        {
            if (!down) { held = 0f; return false; }
            if (held < 0f) return false;
            held += Mathf.Clamp(dt, 0, .05f);
            if (held < .55f) return false;
            held = -1f;
            return true;
        }

        public static float TurnDegrees(float yaw, float seconds)
            => yaw * 65f * Mathf.Clamp(seconds, 0f, .05f);

        public const float Deadzone = 0.15f;
        public const float SnapThreshold = 0.6f;
        public const float RearmThreshold = 0.3f;
        public const float RepeatSeconds = 0.4f; // held-stick snap cadence (walking snap-turn feel)

        /// <summary>Shape raw sticks into a flight frame. <paramref name="latch"/> is the snap-yaw
        /// state — keep it across frames. <paramref name="now"/> is the pilot's clock (Time.time
        /// in the runtime; any monotonic value in tests).</summary>
        public static FlightInputFrame Shape(Vector2 leftStick, Vector2 rightStick,
            ref FlightYawLatch latch, float now)
        {
            var frame = new FlightInputFrame
            {
                Throttle = Rescale(leftStick.y),
                Strafe = Rescale(leftStick.x),
                Pitch = Mathf.Abs(rightStick.y) > Deadzone
                    ? Mathf.Clamp(rightStick.y, -1f, 1f)
                    : 0f,
            };

            float x = rightStick.x;
            if (Mathf.Abs(x) >= SnapThreshold)
            {
                if (latch.Armed || now >= latch.NextRepeatAt)
                {
                    frame.YawSnap = x > 0f ? 1 : -1;
                    latch.Armed = false;
                    latch.NextRepeatAt = now + RepeatSeconds;
                }
            }
            else if (Mathf.Abs(x) <= RearmThreshold)
            {
                latch.Armed = true;
            }
            return frame;
        }

        /// <summary>Signed axis: symmetric deadzone, rescaled so full deflection = ±1.</summary>
        private static float Rescale(float v)
        {
            if (v > Deadzone) return Mathf.Clamp01((v - Deadzone) / (1f - Deadzone));
            if (v < -Deadzone) return -Mathf.Clamp01((-v - Deadzone) / (1f - Deadzone));
            return 0f;
        }
    }
}
