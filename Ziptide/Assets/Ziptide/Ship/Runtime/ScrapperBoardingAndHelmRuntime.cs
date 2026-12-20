using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit;
using Ziptide.Core;
using Ziptide.Gameplay;

namespace Ziptide.Ship
{
    /// <summary>
    /// Controls the SLV-01 Scrapper's exterior aft boarding hatch/ramp, smooth VR player anchoring
    /// inside the moving vessel (preserving comfort / upright horizon), and cockpit XRI flight
    /// controls (yoke/stick, throttle lever, and launch switch) wired to <see cref="ShipFlightRuntime"/>
    /// and <see cref="ShipCastOffRuntime"/>.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class ScrapperBoardingAndHelmRuntime : MonoBehaviour
    {
        private const float HatchOpenYawDeg = 102f;
        [SerializeField] private bool orbitalHull;
        public void ConfigureOrbitalHull()
        {
            orbitalHull=true;
            startHatchOpen=false;
            interiorLocalBounds=new Bounds(new Vector3(0,4,0),new Vector3(10,9,23));
        }
        private const float RampOpenPitchDeg = 34f;
        private const float RampClosedPitchDeg = -68f;
        private const float HatchAnimSpeed = 140f;
        private const float YokeMaxDeg = 28f;
        private const float ThrottleMaxDeg = 35f;

        [Header("Hatch & Ramp")]
        [SerializeField] private Transform hatchDoorPivot;
        [SerializeField] private Transform boardingRampPivot;
        [SerializeField] private UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable[] hatchButtons =
            System.Array.Empty<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>();
        [SerializeField] private bool startHatchOpen = true;

        [Header("Cockpit XRI Flight Controls")]
        [SerializeField] private Transform flightYokePivot;
        [SerializeField] private Transform throttleLeverPivot;
        [SerializeField] private UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable launchSwitch;
        [SerializeField] private Transform cockpitStandAnchor;
        [SerializeField] private Transform mainDeckStandAnchor;

        [Header("Connected Flight / CastOff Owners")]
        [SerializeField] private ShipFlightRuntime flightRuntime;
        [SerializeField] private ShipCastOffRuntime castOffRuntime;

        [Header("Aboard Bounds (Ship-Local)")]
        [SerializeField] private Bounds interiorLocalBounds = new Bounds(
            new Vector3(0f, 1.85f, 1.15f),
            new Vector3(4.6f, 4.4f, 7.6f));

        private bool _hatchOpen = true;
        private float _hatchAngle = HatchOpenYawDeg;
        private float _rampAngle = RampOpenPitchDeg;

        private MountedControl _yokeGrab;
        private MountedControl _throttleGrab;
        private Quaternion _yokeRest = Quaternion.identity, _leverRest = Quaternion.identity;
        private Vector3 _yokeRestPos;
        private Vector3 _throttleRestPos;
        private float _throttleNormalized;
        private float _yokePitchNormalized;
        private float _yokeYawNormalized;

        private PlayerRigPersistence _rig;
        private CharacterController _rigController;
        private Vector3 _lastShipWorldPos;
        private bool _shipPosInitialized;

        public bool IsHatchOpen => _hatchOpen;
        public float ThrottleInput => _throttleNormalized;
        public float YokePitchInput => _yokePitchNormalized;
        public float YokeYawInput => _yokeYawNormalized;

        private void Awake()
        {
            ResolveHierarchy();
            _hatchOpen = startHatchOpen;
            _hatchAngle = _hatchOpen ? HatchOpenYawDeg : 0f;
            _rampAngle = _hatchOpen ? RampOpenPitchDeg : RampClosedPitchDeg;
            ApplyHatchPose();
        }

        private void Start()
        {
            if (flightRuntime == null) flightRuntime = FindObjectOfType<ShipFlightRuntime>();
            if (flightRuntime != null) flightRuntime.SetUseCustomCockpit(true);
            if (castOffRuntime == null) castOffRuntime = GetComponentInParent<ShipCastOffRuntime>();
            if (castOffRuntime == null) castOffRuntime = FindObjectOfType<ShipCastOffRuntime>();

            BindControls();
            _lastShipWorldPos = transform.position;
            _shipPosInitialized = true;
        }

        private void OnDestroy()
        {
            if (launchSwitch != null)
                launchSwitch.selectEntered.RemoveListener(OnLaunchPressed);
            for (int i = 0; i < hatchButtons.Length; i++)
                if (hatchButtons[i] != null)
                    hatchButtons[i].selectEntered.RemoveListener(OnHatchPressed);
        }

        public void SetHatchOpen(bool open)
        {
            if (orbitalHull && open) return;
            if (_hatchOpen == open) return;
            _hatchOpen = open;
            Debug.Log("ZIPTIDE: SCRAPPER_HATCH open=" + _hatchOpen);
        }

        public void ToggleHatch() => SetHatchOpen(!_hatchOpen);

        /// <summary>Teleports the player smoothly onto the cockpit deck after proving ground via ShipDeckCore.</summary>
        public bool BoardToCockpit()
        {
            if (cockpitStandAnchor == null) return false;
            return TryMoveRigToProvenAnchor(cockpitStandAnchor.position, "cockpit");
        }

        /// <summary>Teleports the player smoothly onto the main quarters/hydroponics deck.</summary>
        public bool BoardToMainDeck()
        {
            if (mainDeckStandAnchor == null) return false;
            return TryMoveRigToProvenAnchor(mainDeckStandAnchor.position, "main_deck");
        }

        /// <summary>Evaluates whether a world position sits inside the Scrapper's walkable deck envelope.</summary>
        public bool IsWorldPositionAboard(Vector3 worldPos)
        {
            Vector3 local = transform.InverseTransformPoint(worldPos);
            return interiorLocalBounds.Contains(local);
        }

        /// <summary>Triggers either active free-flight engagement (SpaceLane) or cast-off launch (berth).</summary>
        public void TriggerLaunchControl()
        {
            if (flightRuntime != null)
            {
                if (flightRuntime.IsFlying)
                {
                    flightRuntime.RequestExitFlight();
                    SetHatchOpen(true);
                }
                else
                {
                    SetHatchOpen(false);
                    flightRuntime.RequestEnterFlight();
                }
                return;
            }

            if (castOffRuntime != null)
            {
                SetHatchOpen(false);
                castOffRuntime.RequestLaunch();
            }
        }

        private void OnLaunchPressed(SelectEnterEventArgs _) => TriggerLaunchControl();
        private void OnHatchPressed(SelectEnterEventArgs _) => ToggleHatch();

        private void Update()
        {
            float dt = Time.deltaTime;
            float targetHatch = _hatchOpen ? HatchOpenYawDeg : 0f;
            float targetRamp = _hatchOpen ? RampOpenPitchDeg : RampClosedPitchDeg;
            _hatchAngle = Mathf.MoveTowards(_hatchAngle, targetHatch, dt * HatchAnimSpeed);
            _rampAngle = Mathf.MoveTowards(_rampAngle, targetRamp, dt * HatchAnimSpeed);
            ApplyHatchPose();

            ReadCockpitFlightControls(dt);
            SyncRigWithShipMotion();
        }

        private void ApplyHatchPose()
        {
            if (hatchDoorPivot != null)
                hatchDoorPivot.localRotation = Quaternion.Euler(0f, _hatchAngle, 0f);
            if (!orbitalHull && boardingRampPivot != null)
                boardingRampPivot.localRotation = Quaternion.Euler(_rampAngle, 0f, 0f);
        }

        private void ReadCockpitFlightControls(float dt)
        {
            bool leverHeld = false, yokeHeld = false;

            if (flightYokePivot != null)
            {
                if (_yokeGrab != null && _yokeGrab.isSelected)
                {
                    yokeHeld = true;
                    flightYokePivot.localPosition = _yokeRestPos;
                    float pitch = Mathf.Clamp(NormalizeSignedAngle((Quaternion.Inverse(_yokeRest) * flightYokePivot.localRotation).eulerAngles.x), -YokeMaxDeg, YokeMaxDeg);
                    float yaw = Mathf.Clamp(NormalizeSignedAngle((Quaternion.Inverse(_yokeRest) * flightYokePivot.localRotation).eulerAngles.y), -YokeMaxDeg, YokeMaxDeg);
                    flightYokePivot.localRotation = _yokeRest * Quaternion.Euler(pitch, yaw, 0f);
                    _yokePitchNormalized = pitch / YokeMaxDeg;
                    _yokeYawNormalized = yaw / YokeMaxDeg;
                }
                else
                {
                    flightYokePivot.localRotation = Quaternion.RotateTowards(
                        flightYokePivot.localRotation, _yokeRest, dt * 120f);
                    _yokePitchNormalized = 0f;
                    _yokeYawNormalized = 0f;
                }
            }

            if (throttleLeverPivot != null)
            {
                if (_throttleGrab != null && _throttleGrab.isSelected)
                {
                    leverHeld = true;
                    throttleLeverPivot.localPosition = _throttleRestPos;
                    float pitch = Mathf.Clamp(NormalizeSignedAngle((Quaternion.Inverse(_leverRest) * throttleLeverPivot.localRotation).eulerAngles.x), -ThrottleMaxDeg, ThrottleMaxDeg);
                    throttleLeverPivot.localRotation = _leverRest * Quaternion.Euler(pitch, 0f, 0f);
                    _throttleNormalized = pitch / ThrottleMaxDeg;
                }
            }

            if (!leverHeld)
            {
                _throttleNormalized = 0f;
                if (throttleLeverPivot)
                    throttleLeverPivot.localRotation = Quaternion.RotateTowards(
                        throttleLeverPivot.localRotation, _leverRest, dt * 120f);
            }
            if (flightRuntime)
                flightRuntime.SetExternalCockpitInput(_throttleNormalized, _yokePitchNormalized,
                    _yokeYawNormalized, flightRuntime.IsFlying && leverHeld, flightRuntime.IsFlying && yokeHeld);
        }

        private void OnDisable()
        {
            if (flightRuntime) flightRuntime.SetExternalCockpitInput(0f,0f,0f,false);
        }

        private void SyncRigWithShipMotion()
        {
            if (!_shipPosInitialized)
            {
                _lastShipWorldPos = transform.position;
                _shipPosInitialized = true;
                return;
            }

            Vector3 delta = transform.position - _lastShipWorldPos;
            _lastShipWorldPos = transform.position;
            if (delta.sqrMagnitude < 1e-8f) return;

            if (_rig == null)
            {
                _rig = FindObjectOfType<PlayerRigPersistence>();
                if (_rig != null) _rigController = _rig.GetComponent<CharacterController>();
            }
            if (_rig == null || !IsWorldPositionAboard(_rig.transform.position)) return;

            // Comfort-safe anchoring: translate the VR rig smoothly with the deck without rotating horizon.
            if (_rigController != null && _rigController.enabled)
                _rigController.Move(delta);
            else
                _rig.transform.position += delta;
        }

        private bool TryMoveRigToProvenAnchor(Vector3 candidate, string label)
        {
            if (_rig == null)
            {
                _rig = FindObjectOfType<PlayerRigPersistence>();
                if (_rig != null) _rigController = _rig.GetComponent<CharacterController>();
            }
            if (_rig == null) return false;

            Vector3 from = candidate + Vector3.up * ShipDeckCore.StandProbeLift;
            bool hit = Physics.Raycast(from, Vector3.down, out RaycastHit ground,
                ShipDeckCore.StandProbeLength, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
            float drop = hit ? candidate.y - ground.point.y : float.MaxValue;
            if (!ShipDeckCore.StandIsProven(hit, drop))
            {
                Debug.LogWarning("ZIPTIDE: SCRAPPER_BOARD_ABORT label=" + label + " reason=unproven_deck");
                return false;
            }

            Vector3 stand = new Vector3(candidate.x, ShipDeckCore.StandY(ground.point.y), candidate.z);
            ShipBoardingStation.PlaceTrackedRig(_rig.transform,stand);
            Debug.Log("ZIPTIDE: SCRAPPER_BOARD label=" + label + " pos=" + stand.ToString("F2"));
            return true;
        }

        private void ResolveHierarchy()
        {
            if (hatchDoorPivot == null) hatchDoorPivot = FindChildRecursive(transform, "BoardingHatch_Door");
            if (boardingRampPivot == null) boardingRampPivot = FindChildRecursive(transform, "BoardingRamp_Pivot");
            if (flightYokePivot == null) flightYokePivot = FindChildRecursive(transform, "FlightYoke_Pivot");
            if (throttleLeverPivot == null) throttleLeverPivot = FindChildRecursive(transform, "ThrottleLever_Pivot");
            if (cockpitStandAnchor == null) cockpitStandAnchor = FindChildRecursive(transform, "CockpitStandAnchor");
            if (mainDeckStandAnchor == null) mainDeckStandAnchor = FindChildRecursive(transform, "MainDeckStandAnchor");
            if (launchSwitch == null)
            {
                Transform sw = FindChildRecursive(transform, "LaunchSwitch");
                if (sw != null)
                    launchSwitch = sw.GetComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>();
            }
        }

        private void BindControls()
        {
            if (flightYokePivot != null)
            {
                _yokeRestPos = flightYokePivot.localPosition;
                _yokeRest = flightYokePivot.localRotation;
                _yokeGrab = new MountedControl(flightYokePivot);
            }
            if (throttleLeverPivot != null)
            {
                _throttleRestPos = throttleLeverPivot.localPosition;
                _leverRest = throttleLeverPivot.localRotation;
                _throttleGrab = new MountedControl(throttleLeverPivot);
            }
            if (launchSwitch != null)
                launchSwitch.selectEntered.AddListener(OnLaunchPressed);

            for (int i = 0; i < hatchButtons.Length; i++)
                if (hatchButtons[i] != null)
                    hatchButtons[i].selectEntered.AddListener(OnHatchPressed);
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
