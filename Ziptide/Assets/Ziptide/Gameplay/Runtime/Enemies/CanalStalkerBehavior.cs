using UnityEngine;
using Ziptide.Core;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// THE CANAL STALKER (⚖ Terry, bestiary tox_canal_stalker_01) — the amphibious thing that lives
    /// in the toxic canals and plays against your HULL, never against you on foot. Ride one, a low
    /// wake runs alongside and nothing happens. Ride two, it shoulders the boat: a real nudge, a
    /// deep thud, and the skiff yaws about ten degrees. Ride three, if you keep loitering, it puts
    /// itself across the channel and waits — then gives way.
    ///
    /// It is never lethal and never leaves the water: on land it simply is not there, which is why
    /// the canals are the only place it exists. Escalation lives in <see cref="CanalStalkerCore"/>;
    /// this is the body and the water it stays in. Logs ZIPTIDE: STALKER stage=… .
    /// </summary>
    public class CanalStalkerBehavior : CreatureBehaviorBase
    {
        public float swimSpeed = 3.4f;
        public float waterLevel = -0.35f;   // the canal surface the wake rides at

        /// <summary>
        /// This animal ESCORTS a boat along a canal, which the base class's defaults make
        /// impossible: a 12 m leash and a 10 m detect range pen it inside a circle smaller than the
        /// skiff's turning room, so the shadow would appear for a second and then be left behind
        /// forever. It owns a STRETCH of the ring canal instead — far enough to run alongside you
        /// for a real ride, still bounded so it never follows you into town.
        /// </summary>
        protected override void Awake()
        {
            leashRadius = 140f;
            detectRange = 60f;
            base.Awake();
        }

        private static readonly Color HideColor = new Color(0.18f, 0.26f, 0.20f);
        private static readonly Color StripeColor = new Color(0.76f, 0.96f, 0.21f);

        private Transform _boat;
        private StalkerStage _stage = StalkerStage.Absent;
        private float _linger;
        private float _blockStarted = float.NegativeInfinity;
        private bool _stunned;
        private float _stunUntil;

        private int _rideCount;
        private Transform _tail;
        private Transform _head;

        protected override void BuildVisuals()
        {
            var back=MakePart("Back",PrimitiveType.Capsule,Vector3.zero,
                new Vector3(.72f,.88f,.56f),HideColor,true);
            back.transform.localRotation=Quaternion.Euler(90,0,0);
            _head=MakePart("Head",PrimitiveType.Sphere,new Vector3(0,.04f,.83f),
                new Vector3(.78f,.39f,.91f),HideColor*1.16f).transform;
            _tail=MakePart("Tail",PrimitiveType.Capsule,new Vector3(0,0,-1.06f),
                new Vector3(.36f,.78f,.29f),HideColor*.8f).transform;
            foreach(int side in new[]{-1,1})
            {
                var stripe=MakePart(side<0?"Stripe_L":"Stripe_R",PrimitiveType.Capsule,
                    new Vector3(side*.215f,.205f,0),new Vector3(.055f,.53f,.05f),StripeColor);
                stripe.transform.localRotation=Quaternion.Euler(90,0,0);
            }
        }

        protected override void Tick(float dt, float dist)
        {
            if (_stunned && Time.time >= _stunUntil) _stunned = false;

            _boat = CanalRide.Hull;
            if (_boat && (_boat.position-Runtime.HomePos).sqrMagnitude > leashRadius*leashRadius)
                _boat = null;
            bool present = _boat != null;

            if (present)
            {
                if (_rideCount!=CanalRide.Trip)
                {
                    _rideCount=CanalRide.Trip;
                    _linger=0;
                    _stage=StalkerStage.Absent;
                }
                _linger += dt;
            }
            else
            {
                _linger = 0f;
            }

            var stage = CanalStalkerCore.Stage(_rideCount, _linger, present, _stunned);
            if (stage != _stage)
            {
                _stage = stage;
                if (stage == StalkerStage.Block) _blockStarted = Time.time;
                Debug.Log("ZIPTIDE: STALKER stage=" + stage + " ride=" + _rideCount
                    + " linger=" + _linger.ToString("F0"));
            }

            bool closing=(_stage==StalkerStage.Bump && CanalRide.RemainingYaw>0)
                || (_stage==StalkerStage.Block && Time.time-_blockStarted<CanalStalkerCore.BlockYieldSeconds);
            if (_head && _tail)
            {
                float wave=Mathf.Sin(Time.time*(closing?9f:4f));
                _tail.localRotation=Quaternion.Euler(90,wave*(closing?24f:12f),0);
                _tail.localPosition=new Vector3(-.22f*wave,0,-1.06f);
                _head.localPosition=Vector3.MoveTowards(_head.localPosition,
                    new Vector3(0,closing ? .42f:.04f,.83f),dt*.9f);
            }
            switch (_stage)
            {
                case StalkerStage.Absent: Patrol(dt); break;
                case StalkerStage.Shadow: Escort(dt); break;
                case StalkerStage.Bump: Shoulder(dt); break;
                case StalkerStage.Block: Block(dt); break;
            }

            // Stay in the water, whatever it is doing. A stalker on a plaza is a different animal.
            Vector3 p = transform.position;
            transform.position = new Vector3(p.x, Runtime.HomePos.y + waterLevel, p.z);
        }

        /// <summary>Nobody aboard: drift around its home stretch.</summary>
        private void Patrol(float dt)
        {
            Vector3 home = Runtime.HomePos + Vector3.up * waterLevel;
            Vector3 wander = home + new Vector3(Mathf.Sin(Time.time * 0.25f) * 4f, 0f,
                Mathf.Cos(Time.time * 0.19f) * 4f);
            CollideMove(Leashed(Vector3.MoveTowards(transform.position, wander, swimSpeed * 0.45f * dt)));
        }

        /// <summary>THE SHADOW: hold station off the boat's flank. Never closes.</summary>
        private void Escort(float dt)
        {
            if (_boat == null) { Patrol(dt); return; }
            Vector3 flank = _boat.position - _boat.right * CanalStalkerCore.ShadowDistance;
            flank.y = Runtime.HomePos.y + waterLevel;
            CollideMove(Leashed(Vector3.MoveTowards(transform.position, flank, swimSpeed * dt)));
            FaceToward(_boat.position, dt, 3f);
        }

        /// <summary>THE BUMP: close, shoulder the hull, then peel off. A warning with a thud.</summary>
        private void Shoulder(float dt)
        {
            if (_boat == null) { Patrol(dt); return; }
            if (CanalRide.RemainingYaw<=0) { Escort(dt); return; }
            Vector3 target = _boat.position;
            target.y = Runtime.HomePos.y + waterLevel;
            CollideMove(Leashed(Vector3.MoveTowards(transform.position, target, swimSpeed * 1.25f * dt)));
            FaceToward(_boat.position, dt, 6f);

            if (Vector3.Distance(transform.position, _boat.position) > 1.6f) return;

            // The nudge itself: a small yaw the vehicle's assist recovers from. Deliberately not a
            // shove — throwing the player's ride would be a comfort event, not a warning.
            CanalRide.ConsumeYaw(dt); // applied once by the pilot controller
        }

        /// <summary>THE BLOCK: sit across the channel ahead, then yield. It never traps you.</summary>
        private void Block(float dt)
        {
            if (_boat == null) { Patrol(dt); return; }

            if (Time.time - _blockStarted > CanalStalkerCore.BlockYieldSeconds)
            {
                Escort(dt);   // it made its point
                return;
            }

            Vector3 ahead = _boat.position + _boat.forward * 6f;
            ahead.y = Runtime.HomePos.y + waterLevel;
            CollideMove(Leashed(Vector3.MoveTowards(transform.position, ahead, swimSpeed * 1.4f * dt)));
            FaceToward(_boat.position, dt, 8f);
        }

        /// <summary>The player's answer works: a stunned stalker drops back to escorting.</summary>
        public override void OnStunned(float seconds)
        {
            _stunned = true;
            _stunUntil = Time.time + Mathf.Max(seconds, 1f);
            Debug.Log("ZIPTIDE: STALKER stunned=" + seconds.ToString("F1"));
        }

        public static void ResetRideHistory() => CanalRide.Reset();
    }
}
