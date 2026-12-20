using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit;
using Ziptide.Content.Traversal;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// HARDWIRING 1.4c — the JUMP PAD translator for the pure <see cref="JumpPad"/> ballistics. Step
    /// on the pad and it flies the rig along the precomputed arc (<see cref="JumpPad.PositionAt"/> —
    /// one source of truth with the tests): fixed apex margin so every pad feels the same, continuous
    /// locomotion suspended for the ~1s of flight (stick input mid-arc fights the launch), rig
    /// delta-positioned each frame, never parented. The ComfortVignette engages from rig motion.
    /// </summary>
    public class JumpPadRuntime : MonoBehaviour
    {
        [Tooltip("Where the arc lands (world space).")]
        public Vector3 target;
        [Tooltip("Pad trigger radius.")]
        public float padRadius = 0.8f;
        [Tooltip("Seconds before the pad can launch again.")]
        public float cooldown = 1.5f;

        private Transform _rig;
        private ActionBasedContinuousMoveProvider _move;
        private Vector3 _launchFrom;
        private TVec3 _velocity;
        private float _flightT = -1f;   // <0 = idle
        private float _flightSeconds;
        private float _nextLaunchAt;
        private bool _built;

        /// <summary>Author/patcher entry point.</summary>
        public void Init(Vector3 landingTarget)
        {
            target = landingTarget;
        }

        private void Start()
        {
            if (_built) return;
            _built = true;
            var pad = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            pad.name = "JumpPadDisc";
            var col = pad.GetComponent<Collider>();
            if (col != null) Object.Destroy(col); // proximity-triggered, not physics-triggered
            pad.transform.SetParent(transform, true);
            pad.transform.position = transform.position;
            pad.transform.localScale = new Vector3(padRadius * 2f, 0.06f, padRadius * 2f);
            ItemFactory.ApplyURPColor(pad, new Color(0.4f, 0.9f, 0.55f)); // launch green
            Debug.Log("ZIPTIDE: JUMPPAD_READY");
        }

        private void Update()
        {
            if (!_built) return;
            if (_rig == null)
            {
                var rig = Object.FindObjectOfType<PlayerRigPersistence>();
                _rig = rig != null ? rig.transform : null;
                if (_rig == null) return;
            }

            if (_flightT >= 0f)
            {
                _flightT += Time.deltaTime;
                float t = Mathf.Min(_flightT, _flightSeconds);
                var p = JumpPad.PositionAt(
                    new TVec3(_launchFrom.x, _launchFrom.y, _launchFrom.z), _velocity, 9.81f, t);
                _rig.position = new Vector3(p.X, p.Y, p.Z);
                if (_flightT >= _flightSeconds) Land();
                return;
            }

            if (Time.time < _nextLaunchAt) return;
            Vector3 flat = _rig.position - transform.position; flat.y = 0f;
            bool onPad = flat.magnitude <= padRadius
                      && Mathf.Abs(_rig.position.y - transform.position.y) <= 0.6f;
            if (onPad) Launch();
        }

        private void Launch()
        {
            _launchFrom = _rig.position;
            var from = new TVec3(_launchFrom.x, _launchFrom.y, _launchFrom.z);
            var to = new TVec3(target.x, target.y, target.z);
            _velocity = JumpPad.LaunchVelocity(from, to);

            // Flight time re-derives from the same apex math the core used (one truth, no drift).
            float g = 9.81f;
            float apexY = Mathf.Max(_launchFrom.y, target.y) + 2f;
            _flightSeconds = Mathf.Sqrt(2f * (apexY - _launchFrom.y) / g)
                           + Mathf.Sqrt(2f * (apexY - target.y) / g);
            _flightT = 0f;
            _nextLaunchAt = Time.time + _flightSeconds + cooldown;
            SuspendMove(true);
            Debug.Log("ZIPTIDE: JUMPPAD_LAUNCH t=" + _flightSeconds.ToString("F2") + "s");
        }

        private void Land()
        {
            _flightT = -1f;
            SuspendMove(false);
            Debug.Log("ZIPTIDE: JUMPPAD_LAND");
        }

        private void SuspendMove(bool suspend)
        {
            if (_move == null && _rig != null)
                _move = _rig.GetComponentInChildren<ActionBasedContinuousMoveProvider>(true);
            if (_move != null) _move.enabled = !suspend;
        }
    }
}
