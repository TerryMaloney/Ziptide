using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit;
using Ziptide.Gameplay;

namespace Ziptide.Ship
{
    /// <summary>
    /// Pure joint-angle solver for the SLV-01 Scrapper's left-flank robotic grabbing arm.
    /// Keeps kinematics deterministic and EditMode-testable without scene physics.
    /// </summary>
    public static class ScrapperArmKinematics
    {
        public const float MaxSwingDegrees = 38f;
        public const float UpperRestPitchDegrees = -10f;
        public const float UpperExtendedPitchDegrees = 26f;
        public const float ForeRestPitchDegrees = 18f;
        public const float ForeExtendedPitchDegrees = -32f;
        public const float FingerOpenDegrees = -22f;
        public const float FingerClosedDegrees = 18f;

        public readonly struct JointPose
        {
            public readonly float ShoulderYawDeg;
            public readonly float UpperPitchDeg;
            public readonly float ForePitchDeg;
            public readonly float WristPitchDeg;
            public readonly float FingerCurlDeg;

            public JointPose(float shoulderYawDeg, float upperPitchDeg, float forePitchDeg,
                float wristPitchDeg, float fingerCurlDeg)
            {
                ShoulderYawDeg = shoulderYawDeg;
                UpperPitchDeg = upperPitchDeg;
                ForePitchDeg = forePitchDeg;
                WristPitchDeg = wristPitchDeg;
                FingerCurlDeg = fingerCurlDeg;
            }
        }

        public static JointPose Solve(float swingNormalized, float extend01, float clawClosed01)
        {
            float swing = Mathf.Clamp(swingNormalized, -1f, 1f);
            float ext = Mathf.Clamp01(extend01);
            float closed = Mathf.Clamp01(clawClosed01);

            float shoulderYaw = swing * MaxSwingDegrees;
            float upperPitch = Mathf.Lerp(UpperRestPitchDegrees, UpperExtendedPitchDegrees, ext);
            float forePitch = Mathf.Lerp(ForeRestPitchDegrees, ForeExtendedPitchDegrees, ext);
            float wristPitch = -(upperPitch + forePitch) * 0.45f;
            float fingerCurl = Mathf.Lerp(FingerOpenDegrees, FingerClosedDegrees, closed);

            return new JointPose(shoulderYaw, upperPitch, forePitch, wristPitch, fingerCurl);
        }
    }

    /// <summary>
    /// Controls the SLV-01 Scrapper's articulated forward port-flank robotic salvage arm from
    /// cockpit XRI levers and latches onto <see cref="SpaceSalvageItemRuntime"/> / salvageable items.
    /// Zero per-frame GC allocations: uses pre-allocated NonAlloc overlap buffers and cached targets.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class ScrapperGrabbingArmRuntime : MonoBehaviour
    {
        public const float DefaultLatchRadius = 1.75f;
        private const float JointSmoothSpeed = 6.5f;
        private const float LeverMaxPitchDeg = 32f;

        [Header("Arm Joint Pivots")]
        [SerializeField] private Transform shoulderPivot;
        [SerializeField] private Transform upperPivot;
        [SerializeField] private Transform forePivot;
        [SerializeField] private Transform wristPivot;
        [SerializeField] private Transform[] fingerPivots = Array.Empty<Transform>();

        [Header("Cockpit XRI Controls")]
        [SerializeField] private Transform swingLeverPivot;
        [SerializeField] private Transform extendLeverPivot;
        [SerializeField] private UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable clawToggleButton;
        [SerializeField] private float latchRadius = DefaultLatchRadius;

        private readonly Collider[] _overlapBuffer = new Collider[16];
        private readonly List<SpaceSalvageItemRuntime> _salvageNodes = new List<SpaceSalvageItemRuntime>();

        private float _targetSwing;
        private float _targetExtend = 0.25f;
        private bool _targetClosed;
        private float _swing;
        private float _extend = 0.25f;
        private float _closed01;

        private MountedControl _swingGrab;
        private MountedControl _extendGrab;
        private Vector3 _swingLeverRestPos;
        private Vector3 _extendLeverRestPos;

        private GameObject _latchedObject;
        private Rigidbody _latchedBody;
        private bool _latchedWasKinematic;
        private Transform _latchedPrevParent;

        public float SwingInput => _swing;
        public float ExtendInput => _extend;
        public bool IsClawClosed => _targetClosed;
        public GameObject LatchedObject => _latchedObject;
        public Transform WristTip => wristPivot;

        private void Awake()
        {
            ResolveHierarchy();
        }

        private void Start()
        {
            RefreshSalvageCache();
            BindCockpitControls();
            ApplyJointPose(_swing, _extend, _closed01);
        }

        private void OnDestroy()
        {
            if (clawToggleButton != null)
                clawToggleButton.selectEntered.RemoveListener(OnClawButtonPressed);
        }

        /// <summary>Programmatic / test entry point to drive the arm without XRI hand grabs.</summary>
        public void SetControlInputs(float swingNormalized, float extend01, bool closeClaw)
        {
            _targetSwing = Mathf.Clamp(swingNormalized, -1f, 1f);
            _targetExtend = Mathf.Clamp01(extend01);
            if (closeClaw != _targetClosed)
            {
                _targetClosed = closeClaw;
                if (closeClaw) TryLatchNearest();
                else ReleaseLatchedItem();
            }
        }

        /// <summary>Refresh cached salvage markers after scene/lane changes.</summary>
        public void RefreshSalvageCache()
        {
            _salvageNodes.Clear();
            SpaceSalvageItemRuntime[] nodes = FindObjectsOfType<SpaceSalvageItemRuntime>(true);
            for (int i = 0; i < nodes.Length; i++)
                if (nodes[i] != null) _salvageNodes.Add(nodes[i]);
        }

        public void ToggleClaw()
        {
            SetControlInputs(_targetSwing, _targetExtend, !_targetClosed);
        }

        private void OnClawButtonPressed(SelectEnterEventArgs _) => ToggleClaw();

        private void Update()
        {
            ReadLeverAngles();

            float dt = Time.deltaTime;
            _swing = Mathf.MoveTowards(_swing, _targetSwing, dt * JointSmoothSpeed * 0.5f);
            _extend = Mathf.MoveTowards(_extend, _targetExtend, dt * JointSmoothSpeed * 0.4f);
            float goalClosed = _targetClosed ? 1f : 0f;
            _closed01 = Mathf.MoveTowards(_closed01, goalClosed, dt * JointSmoothSpeed);

            ApplyJointPose(_swing, _extend, _closed01);
        }

        private void ReadLeverAngles()
        {
            if (_swingGrab != null && _swingGrab.isSelected)
            {
                swingLeverPivot.localPosition = _swingLeverRestPos;
                float pitch = NormalizeSignedAngle(swingLeverPivot.localEulerAngles.x);
                float clamped = Mathf.Clamp(pitch, -LeverMaxPitchDeg, LeverMaxPitchDeg);
                swingLeverPivot.localRotation = Quaternion.Euler(clamped, 0f, 0f);
                _targetSwing = clamped / LeverMaxPitchDeg;
            }
            if (_extendGrab != null && _extendGrab.isSelected)
            {
                extendLeverPivot.localPosition = _extendLeverRestPos;
                float pitch = NormalizeSignedAngle(extendLeverPivot.localEulerAngles.x);
                float clamped = Mathf.Clamp(pitch, -LeverMaxPitchDeg, LeverMaxPitchDeg);
                extendLeverPivot.localRotation = Quaternion.Euler(clamped, 0f, 0f);
                _targetExtend = Mathf.InverseLerp(-LeverMaxPitchDeg, LeverMaxPitchDeg, clamped);
            }
        }

        private void ApplyJointPose(float swing, float extend, float closed01)
        {
            ScrapperArmKinematics.JointPose pose = ScrapperArmKinematics.Solve(swing, extend, closed01);

            if (shoulderPivot != null)
                shoulderPivot.localRotation = Quaternion.Euler(0f, pose.ShoulderYawDeg, 0f);
            if (upperPivot != null)
                upperPivot.localRotation = Quaternion.Euler(pose.UpperPitchDeg, 0f, 0f);
            if (forePivot != null)
                forePivot.localRotation = Quaternion.Euler(pose.ForePitchDeg, 0f, 0f);
            if (wristPivot != null)
                wristPivot.localRotation = Quaternion.Euler(pose.WristPitchDeg, 0f, 0f);

            for (int i = 0; i < fingerPivots.Length; i++)
            {
                if (fingerPivots[i] == null) continue;
                float yaw = i == 0 ? -120f : i == 1 ? 0f : 120f;
                fingerPivots[i].localRotation = Quaternion.Euler(pose.FingerCurlDeg, yaw, 0f);
            }
        }

        /// <summary>
        /// Attempts to latch onto a nearby <see cref="SpaceSalvageItemRuntime"/> or physical salvage
        /// item near the claw tip. Returns true if an item was latched.
        /// </summary>
        public bool TryLatchNearest()
        {
            if (wristPivot == null) ResolveHierarchy();
            if (_latchedObject != null || wristPivot == null) return _latchedObject != null;

            Vector3 tipPos = wristPivot.position;
            float radiusSqr = latchRadius * latchRadius;

            // 1. Check cached SpaceSalvageItemRuntime nodes first (even before player walks within 6m).
            for (int i = _salvageNodes.Count - 1; i >= 0; i--)
            {
                SpaceSalvageItemRuntime node = _salvageNodes[i];
                if (node == null) { _salvageNodes.RemoveAt(i); continue; }
                if ((node.transform.position - tipPos).sqrMagnitude <= radiusSqr)
                {
                    GameObject spawned = node.MaterialiseNow();
                    if (spawned != null)
                    {
                        LatchObject(spawned);
                        return true;
                    }
                }
            }

            // 2. Non-alloc overlap check for already-materialised ItemRuntime / salvageable objects.
            int count = Physics.OverlapSphereNonAlloc(tipPos, latchRadius, _overlapBuffer,
                ~0, QueryTriggerInteraction.Collide);
            float bestSqr = float.MaxValue;
            GameObject bestTarget = null;
            for (int i = 0; i < count; i++)
            {
                Collider col = _overlapBuffer[i];
                if (col == null || col.transform.IsChildOf(transform)) continue;

                ItemRuntime item = col.GetComponentInParent<ItemRuntime>();
                if (item != null)
                {
                    float d = (item.transform.position - tipPos).sqrMagnitude;
                    if (d < bestSqr) { bestSqr = d; bestTarget = item.gameObject; }
                    continue;
                }

                SpaceSalvageItemRuntime node = col.GetComponentInParent<SpaceSalvageItemRuntime>();
                if (node != null)
                {
                    GameObject spawned = node.MaterialiseNow();
                    if (spawned != null)
                    {
                        LatchObject(spawned);
                        return true;
                    }
                }
            }

            if (bestTarget != null)
            {
                LatchObject(bestTarget);
                return true;
            }
            return false;
        }

        private void LatchObject(GameObject target)
        {
            if (target == null || wristPivot == null) return;
            _latchedObject = target;
            _latchedPrevParent = target.transform.parent;
            _latchedBody = target.GetComponent<Rigidbody>();
            if (_latchedBody != null)
            {
                _latchedWasKinematic = _latchedBody.isKinematic;
                _latchedBody.linearVelocity = Vector3.zero;
                _latchedBody.angularVelocity = Vector3.zero;
                _latchedBody.isKinematic = true;
            }
            target.transform.SetParent(wristPivot, true);
            target.transform.localPosition = new Vector3(0f, -0.18f, 0.25f);
            Debug.Log("ZIPTIDE: SCRAPPER_CLAW_LATCH item=" + target.name);
        }

        /// <summary>Releases any currently latched salvage item cleanly back into the world.</summary>
        public GameObject ReleaseLatchedItem()
        {
            if (_latchedObject == null) return null;
            GameObject released = _latchedObject;
            released.transform.SetParent(_latchedPrevParent, true);
            if (_latchedBody != null)
                _latchedBody.isKinematic = _latchedWasKinematic;

            _latchedObject = null;
            _latchedBody = null;
            _latchedPrevParent = null;
            Debug.Log("ZIPTIDE: SCRAPPER_CLAW_RELEASE item=" + released.name);
            return released;
        }

        /// <summary>Moves a latched item directly into an open cargo socket on <see cref="ScrapperInteriorPersistence"/>.</summary>
        public bool DepositToCargo(ScrapperInteriorPersistence interior)
        {
            if (_latchedObject == null || interior == null) return false;
            GameObject item = ReleaseLatchedItem();
            return interior.TryStoreItemInCargo(item);
        }

        private void ResolveHierarchy()
        {
            if (shoulderPivot == null) shoulderPivot = FindChildRecursive(transform, "ClawArm_Shoulder");
            if (upperPivot == null) upperPivot = FindChildRecursive(transform, "ClawArm_Upper");
            if (forePivot == null) forePivot = FindChildRecursive(transform, "ClawArm_Fore");
            if (wristPivot == null) wristPivot = FindChildRecursive(transform, "ClawArm_Wrist");
            if (fingerPivots == null || fingerPivots.Length == 0)
            {
                fingerPivots = new[]
                {
                    FindChildRecursive(transform, "ClawFinger_0"),
                    FindChildRecursive(transform, "ClawFinger_1"),
                    FindChildRecursive(transform, "ClawFinger_2"),
                };
            }
            if (swingLeverPivot == null) swingLeverPivot = FindChildRecursive(transform, "ArmSwingLever_Pivot");
            if (extendLeverPivot == null) extendLeverPivot = FindChildRecursive(transform, "ArmExtendLever_Pivot");
            if (clawToggleButton == null)
            {
                Transform btn = FindChildRecursive(transform, "ClawToggle_Button");
                if (btn != null)
                    clawToggleButton = btn.GetComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>();
            }
        }

        private void BindCockpitControls()
        {
            if (swingLeverPivot != null)
            {
                _swingLeverRestPos = swingLeverPivot.localPosition;
                _swingGrab = new MountedControl(swingLeverPivot);
            }
            if (extendLeverPivot != null)
            {
                _extendLeverRestPos = extendLeverPivot.localPosition;
                _extendGrab = new MountedControl(extendLeverPivot);
            }
            if (clawToggleButton != null)
                clawToggleButton.selectEntered.AddListener(OnClawButtonPressed);
        }

        private static Transform FindChildRecursive(Transform root, string targetName)
        {
            if (root == null) return null;
            if (root.name == targetName) return root;
            for (int i = 0; i < root.childCount; i++)
            {
                Transform found = FindChildRecursive(root.GetChild(i), targetName);
                if (found != null) return found;
            }
            return null;
        }

        private static float NormalizeSignedAngle(float deg)
        {
            while (deg > 180f) deg -= 360f;
            while (deg < -180f) deg += 360f;
            return deg;
        }
    }
}
