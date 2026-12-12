using UnityEngine;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// Body proportions for the salvage-suit avatar, in metres. "Head" is the EYE point the headset
    /// reports; "grip" is the controller pose XRI reports. Avatar space: +Z forward, +Y up, +X right.
    /// </summary>
    [System.Serializable]
    public struct SuitBodyDims
    {
        [Tooltip("Floor to eyes, standing straight.")] public float eyeHeight;
        [Tooltip("Eyes to the neck joint, in head space (down and back).")] public Vector3 neckFromEyes;
        [Tooltip("Neck joint to the waist pivot.")] public float torsoLength;
        public float shoulderHalfWidth;
        [Tooltip("Shoulder joints below the neck joint.")] public float shoulderDrop;
        public float upperArm;
        public float forearm;
        [Tooltip("Controller grip anchor to the wrist, in hand space (back along the hand).")] public Vector3 wristFromGrip;
        public float hipHalfWidth;
        [Tooltip("Hip joints below the waist pivot.")] public float hipDrop;
        public float thigh;
        public float shin;
        [Tooltip("Ankle joint above the sole.")] public float ankleHeight;

        public float ArmReach => upperArm + forearm;

        public static SuitBodyDims Default => new SuitBodyDims
        {
            eyeHeight = 1.65f,
            neckFromEyes = new Vector3(0f, -0.13f, -0.08f),
            torsoLength = 0.46f,
            shoulderHalfWidth = 0.19f,
            shoulderDrop = 0.06f,
            upperArm = 0.29f,
            forearm = 0.27f,
            wristFromGrip = new Vector3(0f, 0.01f, -0.075f),
            hipHalfWidth = 0.095f,
            hipDrop = 0.07f,
            thigh = 0.465f,   // meshes are 0.47/0.46: 5 mm of overlap hides the joint
            shin = 0.455f,
            ankleHeight = 0.08f,
        };
    }

    /// <summary>One tracked device this frame. <c>tracked == false</c> means "no trustworthy pose".</summary>
    public struct SuitTrackedPose
    {
        public Vector3 position;
        public Quaternion rotation;
        public bool tracked;

        public SuitTrackedPose(Vector3 position, Quaternion rotation, bool tracked = true)
        {
            this.position = position;
            this.rotation = rotation;
            this.tracked = tracked;
        }

        public static SuitTrackedPose Lost => new SuitTrackedPose(Vector3.zero, Quaternion.identity, false);
    }

    /// <summary>A two-bone chain: shoulder/elbow/wrist (+ the hand grip) or hip/knee/ankle (+ the foot).</summary>
    public struct SuitLimb
    {
        public Vector3 root, joint, end;
        /// <summary>Arms: the hand's grip point (the controller pose). Legs: same as <see cref="end"/>.</summary>
        public Vector3 effector;
        public Quaternion effectorRotation;
    }

    /// <summary>Every world-space joint the avatar needs this frame.</summary>
    public struct SuitBodyPose
    {
        public Vector3 head;
        public Quaternion headRotation;
        public Vector3 neck;
        public Vector3 waist;
        public Quaternion chestRotation;
        public Quaternion pelvisRotation;
        public SuitLimb leftArm, rightArm, leftLeg, rightLeg;
        /// <summary>0 = hand at rest by the hip (tracking lost), 1 = hand on the controller pose.</summary>
        public float leftHandWeight, rightHandWeight;
        /// <summary>True when the hand is further away than the arm reaches (the hand stays put).</summary>
        public bool leftReachClamped, rightReachClamped;
    }

    /// <summary>
    /// Pure, deterministic full-body estimate from three poses (head + two hands) for the salvage-suit
    /// avatar. Stateful only for smoothing: torso yaw follows the head with a neck-twist limit and a
    /// nudge toward the hands; hands blend to a resting pose when tracking drops and back when it
    /// returns; legs plant under the hips and take procedural steps when the body moves.
    /// No Unity objects are touched; <see cref="SuitAvatar"/> applies the result to the meshes.
    /// </summary>
    public sealed class SuitBodySolver
    {
        public const float MaxNeckTwist = 55f;          // degrees the head may turn before the body follows hard
        public const float YawFollowRate = 5f;          // 1/s exponential follow of the body yaw
        public const float HandBlendSeconds = 0.25f;    // rest <-> tracked hand blend
        public const float StrideLength = 0.75f;        // metres per full two-step cycle
        public const float StepHeight = 0.09f;
        public const float StepReach = 0.22f;

        public SuitBodyDims dims;

        private bool _init;
        private float _yaw;
        private float _wL, _wR;
        private SuitTrackedPose _lastL, _lastR;
        private Vector3 _lastWaist, _velocity;
        private float _phase;

        public SuitBodySolver() : this(SuitBodyDims.Default) { }
        public SuitBodySolver(SuitBodyDims dims) { this.dims = dims; }

        /// <summary>Forget all smoothing (teleport / respawn): the next Solve snaps.</summary>
        public void Reset() => _init = false;

        public SuitBodyPose Solve(SuitTrackedPose head, SuitTrackedPose left, SuitTrackedPose right,
            float floorY, float deltaTime)
        {
            float dt = Mathf.Clamp(deltaTime, 0f, 0.1f);
            Quaternion headRot = Normalized(head.rotation);
            float headYaw = YawOf(headRot);
            float headPitch = PitchOf(headRot);

            if (!_init)
            {
                _yaw = headYaw;
                _wL = left.tracked ? 1f : 0f;
                _wR = right.tracked ? 1f : 0f;
                _lastL = left.tracked ? left : SuitTrackedPose.Lost;
                _lastR = right.tracked ? right : SuitTrackedPose.Lost;
                _velocity = Vector3.zero;
                _phase = 0f;
            }

            // ── Body yaw: the head's yaw, nudged toward where the hands are working ──
            float target = headYaw;
            if (left.tracked && right.tracked)
            {
                Vector3 mid = (left.position + right.position) * 0.5f - head.position;
                mid.y = 0f;
                if (mid.sqrMagnitude > 0.01f)
                {
                    float delta = Mathf.DeltaAngle(headYaw, Mathf.Atan2(mid.x, mid.z) * Mathf.Rad2Deg);
                    if (Mathf.Abs(delta) < 80f) target = headYaw + delta * 0.4f;
                }
            }
            _yaw = _init ? Mathf.LerpAngle(_yaw, target, 1f - Mathf.Exp(-YawFollowRate * dt)) : target;
            float twist = Mathf.DeltaAngle(_yaw, headYaw);
            if (Mathf.Abs(twist) > MaxNeckTwist) _yaw = headYaw - Mathf.Sign(twist) * MaxNeckTwist;

            Quaternion yawRot = Quaternion.Euler(0f, _yaw, 0f);
            Quaternion chestRot = yawRot * Quaternion.Euler(Mathf.Clamp(headPitch * 0.3f, -10f, 20f), 0f, 0f);

            // ── Spine: neck hangs off the head (half its pitch), torso hangs off the neck ──
            Vector3 neck = head.position + Quaternion.Euler(headPitch * 0.5f, headYaw, 0f) * dims.neckFromEyes;
            Vector3 waist = neck - chestRot * Vector3.up * dims.torsoLength;

            var pose = new SuitBodyPose
            {
                head = head.position,
                headRotation = headRot,
                neck = neck,
                waist = waist,
                chestRotation = chestRot,
                pelvisRotation = yawRot,
            };

            // ── Arms ──
            _wL = Mathf.MoveTowards(_wL, left.tracked ? 1f : 0f, dt / HandBlendSeconds);
            _wR = Mathf.MoveTowards(_wR, right.tracked ? 1f : 0f, dt / HandBlendSeconds);
            if (left.tracked) _lastL = left;
            if (right.tracked) _lastR = right;
            pose.leftArm = SolveArm(-1f, neck, chestRot, _lastL, _wL, out pose.leftReachClamped);
            pose.rightArm = SolveArm(1f, neck, chestRot, _lastR, _wR, out pose.rightReachClamped);
            pose.leftHandWeight = _wL;
            pose.rightHandWeight = _wR;

            // ── Legs: planted under the hips, stepping when the body moves ──
            if (_init && dt > 1e-5f)
            {
                Vector3 v = (waist - _lastWaist) / dt;
                v.y = 0f;
                if (v.magnitude > 6f) v = Vector3.zero; // a teleport, not a walk
                _velocity = Vector3.Lerp(_velocity, v, 1f - Mathf.Exp(-8f * dt));
            }
            float speed = Mathf.Min(_velocity.magnitude, 4f);
            _phase = Mathf.Repeat(_phase + speed * dt / StrideLength * Mathf.PI * 2f, Mathf.PI * 2f);
            float amp = Mathf.Clamp01(speed / 1.5f);
            Vector3 moveDir = speed > 0.05f ? _velocity / Mathf.Max(_velocity.magnitude, 1e-5f) : yawRot * Vector3.forward;
            pose.leftLeg = SolveLeg(-1f, waist, yawRot, floorY, moveDir, amp, _phase);
            pose.rightLeg = SolveLeg(1f, waist, yawRot, floorY, moveDir, amp, _phase + Mathf.PI);

            _lastWaist = waist;
            _init = true;
            return pose;
        }

        private SuitLimb SolveArm(float side, Vector3 neck, Quaternion chestRot, SuitTrackedPose last, float weight,
            out bool reachClamped)
        {
            Vector3 shoulder = neck + chestRot * new Vector3(side * dims.shoulderHalfWidth, -dims.shoulderDrop, 0f);

            // Rest: arm hanging by the side, hand pointing down and a little forward.
            Quaternion restRot = chestRot * Quaternion.Euler(75f, 0f, 0f);
            Vector3 restWrist = shoulder + chestRot * new Vector3(side * 0.05f, -(dims.ArmReach - 0.03f), 0.05f);
            Vector3 restGrip = restWrist - restRot * dims.wristFromGrip;

            Vector3 grip = restGrip;
            Quaternion gripRot = restRot;
            if (weight > 0f && last.tracked)
            {
                grip = Vector3.Lerp(restGrip, last.position, weight);
                gripRot = Quaternion.Slerp(restRot, Normalized(last.rotation), weight);
            }

            // The hand is authoritative (it is where the gun is). The arm reaches as far as it can.
            Vector3 wrist = grip + gripRot * dims.wristFromGrip;
            float reach = dims.ArmReach;
            Vector3 toWrist = wrist - shoulder;
            reachClamped = toWrist.magnitude > reach;
            Vector3 armEnd = reachClamped ? shoulder + toWrist.normalized * reach : wrist;

            Vector3 pole = chestRot * new Vector3(side * 0.5f, -1f, -0.6f);
            Vector3 elbow = TwoBoneJoint(shoulder, armEnd, dims.upperArm, dims.forearm, pole);
            return new SuitLimb { root = shoulder, joint = elbow, end = armEnd, effector = grip, effectorRotation = gripRot };
        }

        private SuitLimb SolveLeg(float side, Vector3 waist, Quaternion yawRot, float floorY, Vector3 moveDir,
            float amp, float phase)
        {
            Vector3 hip = waist + yawRot * new Vector3(side * dims.hipHalfWidth, -dims.hipDrop, 0f);
            Vector3 ankle = new Vector3(hip.x, floorY + dims.ankleHeight, hip.z) + yawRot * new Vector3(side * 0.02f, 0f, 0.03f);
            ankle += moveDir * (Mathf.Sin(phase) * StepReach * amp)
                   + Vector3.up * (Mathf.Max(0f, Mathf.Cos(phase)) * StepHeight * amp);

            // Taller than the suit, or in the air: the leg hangs straight and the foot lifts.
            float legReach = dims.thigh + dims.shin;
            Vector3 toAnkle = ankle - hip;
            if (toAnkle.magnitude > legReach) ankle = hip + toAnkle.normalized * legReach;

            Vector3 knee = TwoBoneJoint(hip, ankle, dims.thigh, dims.shin, yawRot * Vector3.forward);
            return new SuitLimb { root = hip, joint = knee, end = ankle, effector = ankle, effectorRotation = yawRot };
        }

        /// <summary>
        /// Middle joint of a two-bone chain from <paramref name="root"/> toward <paramref name="end"/>,
        /// bent toward <paramref name="pole"/>. Segment lengths are exact; an unreachable end leaves the
        /// chain straight toward it.
        /// </summary>
        public static Vector3 TwoBoneJoint(Vector3 root, Vector3 end, float upper, float lower, Vector3 pole)
        {
            Vector3 d = end - root;
            float len = d.magnitude;
            if (len < 1e-5f)
            {
                Vector3 p = pole.sqrMagnitude > 1e-8f ? pole.normalized : Vector3.down;
                return root + p * upper;
            }
            Vector3 dir = d / len;
            float c = Mathf.Clamp(len, Mathf.Abs(upper - lower) + 1e-4f, upper + lower - 1e-4f);
            float along = (upper * upper - lower * lower + c * c) / (2f * c);
            float height = Mathf.Sqrt(Mathf.Max(0f, upper * upper - along * along));

            Vector3 bend = pole - dir * Vector3.Dot(pole, dir);
            if (bend.sqrMagnitude < 1e-8f)
            {
                bend = Vector3.Cross(dir, Vector3.right);
                if (bend.sqrMagnitude < 1e-8f) bend = Vector3.Cross(dir, Vector3.forward);
            }
            return root + dir * along + bend.normalized * height;
        }

        /// <summary>Heading of a rotation in degrees (0 = +Z). Looking straight up/down uses the head's up.</summary>
        public static float YawOf(Quaternion rotation)
        {
            Vector3 f = rotation * Vector3.forward;
            Vector3 flat = new Vector3(f.x, 0f, f.z);
            if (flat.sqrMagnitude < 1e-4f)
            {
                Vector3 u = rotation * Vector3.up * -Mathf.Sign(f.y);
                flat = new Vector3(u.x, 0f, u.z);
                if (flat.sqrMagnitude < 1e-8f) return 0f;
            }
            return Mathf.Atan2(flat.x, flat.z) * Mathf.Rad2Deg;
        }

        /// <summary>Pitch in degrees, Unity sign (positive = looking down).</summary>
        public static float PitchOf(Quaternion rotation)
        {
            Vector3 f = rotation * Vector3.forward;
            return -Mathf.Asin(Mathf.Clamp(f.y, -1f, 1f)) * Mathf.Rad2Deg;
        }

        private static Quaternion Normalized(Quaternion q)
        {
            float m = Mathf.Sqrt(q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w);
            return m < 1e-6f ? Quaternion.identity : new Quaternion(q.x / m, q.y / m, q.z / m, q.w / m);
        }
    }
}
