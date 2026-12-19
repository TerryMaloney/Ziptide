using UnityEngine;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// The SALVAGE-SUIT player avatar (Terry's Goliath concepts): a rigid-segment armoured suit driven
    /// by three poses, head plus two hands. <see cref="SuitBodySolver"/> estimates the rest of the body
    /// (torso follows the headset, arms reach the hands, legs plant and step); this component puts the
    /// meshes on those joints every frame.
    ///
    /// Two ways to drive it (docs/systems/PLAYER_AVATAR.md):
    /// <list type="bullet">
    /// <item>REMOTE (network): call <see cref="SetTrackedPose"/> whenever a pose arrives, at any rate.
    /// The avatar smooths between updates, drops a hand to its side when that hand stops being
    /// tracked, and drops both after <see cref="handStaleSeconds"/> without any pose.</item>
    /// <item>LOCAL (first person): call <see cref="BindLocal"/> with the rig's camera and controllers.
    /// The helmet is hidden so the player never sees the inside of their own face.</item>
    /// </list>
    /// Spawn by look id through <see cref="Spawn"/> (Resources/Avatars/SuitAvatar_&lt;look&gt;).
    /// Pure look: no colliders, no physics, shadows off.
    /// </summary>
    public sealed class SuitAvatar : MonoBehaviour
    {
        public const string ResourcePrefix = "Avatars/SuitAvatar_";
        public const string LookGoliath = "goliath";
        public const string LookApex = "apex";
        [System.Serializable] public sealed class Look { public string id, prefab; public string[] liverySlots; }
        [System.Serializable] private sealed class Catalog { public Look[] looks; }
        private static Look[] catalog;
        public static Look[] CatalogEntries => catalog ??= JsonUtility.FromJson<Catalog>(
            Resources.Load<TextAsset>("Avatars/LodgeRigs").text).looks;
        public static string[] Looks => System.Array.ConvertAll(CatalogEntries, item => item.id);

        [Header("Parts (assigned by SuitAvatarAuthor)")]
        public Transform helmet;
        public Transform torso;
        public Transform pelvis;
        public Transform upperArmL, upperArmR, forearmL, forearmR, handL, handR;
        public Transform thighL, thighR, shinL, shinR, footL, footR;
        [Tooltip("Renderers hidden in first person (the helmet).")]
        public Renderer[] headRenderers = new Renderer[0];

        [Header("Look")]
        public string lookId = LookGoliath;

        [Header("Behaviour")]
        public SuitBodyDims dims = SuitBodyDims.Default;
        [Tooltip("Seconds without any pose before both hands drop to rest.")]
        public float handStaleSeconds = 0.5f;
        [Tooltip("Remote smoothing rate (1/s). Higher = snappier, lower = smoother over a 20 Hz feed.")]
        public float remoteSmoothing = 18f;
        [Tooltip("Floor probe: physics layers the feet stand on.")]
        public LayerMask floorMask = ~0;

        private SuitBodySolver _solver;
        private System.Collections.Generic.List<Renderer> _hiddenForOwner;
        private Transform _bindHead, _bindLeft, _bindRight;
        private bool _hasPose;
        private float _lastPoseTime;
        private Vector3 _headPos, _lPos, _rPos, _headTarget, _lTarget, _rTarget;
        private Quaternion _headRot = Quaternion.identity, _lRot = Quaternion.identity, _rRot = Quaternion.identity;
        private Quaternion _headRotTarget = Quaternion.identity, _lRotTarget = Quaternion.identity, _rRotTarget = Quaternion.identity;
        private bool _lTracked, _rTracked;

        private Transform backMount;
        private GameObject backItem;
        private string backId;

        /// <summary>Common back attachment in torso space. X right, Y up, Z forward; dimensions in metres.</summary>
        public Transform BackMount
        {
            get
            {
                if (!backMount && torso)
                {
                    backMount=new GameObject("SOCKET_Back").transform;
                    backMount.SetParent(torso,false);
                    backMount.localPosition=new Vector3(0,dims.torsoLength*.52f,lookId==LookApex ? -.194f : lookId==LookGoliath ? -.297f : -.217f);
                }
                return backMount;
            }
        }

        public void DrivePack(Ziptide.Multiplayer.Augments.JetBurn jet)
        {
            if(backItem && backItem.activeSelf) JetPackView.Apply(backItem,jet);
        }

        public void ShowBack(string resource)
        {
            if (backItem && resource==backId)
            {
                if (!backItem.activeSelf) backItem.SetActive(true);
                return;
            }
            if (backItem && backItem.activeSelf) backItem.SetActive(false);
            if (string.IsNullOrEmpty(resource) || !BackMount) return;
            var prefab=Resources.Load<GameObject>(resource);
            if (!prefab) return;
            if (backItem)
            {
                if (Application.isPlaying) Destroy(backItem);
                else DestroyImmediate(backItem);
            }
            backItem=Instantiate(prefab,BackMount,false);
            backId=resource;
            if (IsLocal)
                foreach (var renderer in backItem.GetComponentsInChildren<Renderer>())
                {
                    renderer.enabled=false;
                    _hiddenForOwner.Add(renderer);
                }
        }

        public bool IsLocal => _bindHead != null;

        /// <summary>The last solved body (world space), for anything that wants joint positions.</summary>
        public SuitBodyPose LastPose { get; private set; }

        /// <summary>Instantiate the avatar for <paramref name="lookId"/>; null if that look is not shipped.</summary>
        public static SuitAvatar Spawn(string lookId, Transform parent = null)
        {
            var look = System.Array.Find(CatalogEntries, item => item.id == lookId);
            var prefab = look == null ? null : Resources.Load<GameObject>(look.prefab);
            if (prefab == null)
            {
                Debug.LogWarning("ZIPTIDE: AVATAR_LOOK_MISSING look=" + lookId);
                return null;
            }
            var go = Instantiate(prefab, parent);
            go.name = "SuitAvatar_" + lookId;
            return go.GetComponent<SuitAvatar>();
        }

        /// <summary>
        /// REMOTE: the latest network pose, world space. Head = the headset's EYE pose (camera
        /// transform); hands = each controller's pose (XRI controller transform, the grip). Pass
        /// <c>tracked = false</c> for a hand with no trustworthy pose (the avatar rests it).
        /// </summary>
        public void SetTrackedPose(Vector3 headPosition, Quaternion headRotation,
            Vector3 leftPosition, Quaternion leftRotation, bool leftTracked,
            Vector3 rightPosition, Quaternion rightRotation, bool rightTracked)
        {
            _headTarget = headPosition; _headRotTarget = headRotation;
            if (leftTracked) { _lTarget = leftPosition; _lRotTarget = leftRotation; }
            if (rightTracked) { _rTarget = rightPosition; _rRotTarget = rightRotation; }
            _lTracked = leftTracked;
            _rTracked = rightTracked;
            if (!_hasPose)
            {
                _headPos = _headTarget; _headRot = _headRotTarget;
                _lPos = _lTarget; _lRot = _lRotTarget;
                _rPos = _rTarget; _rRot = _rRotTarget;
                _hasPose = true;
            }
            _lastPoseTime = Time.time;
        }

        /// <summary>LOCAL: render only glove descendants. Full pose remains available to the solver.</summary>
        public void BindLocal(Transform head, Transform leftHand, Transform rightHand)
        {
            _bindHead = head;
            _bindLeft = leftHand;
            _bindRight = rightHand;
            if (_hiddenForOwner != null)
            {
                foreach (var r in _hiddenForOwner) if (r) r.enabled = true;
                _hiddenForOwner.Clear();
            }
            if (head)
            {
                _hiddenForOwner ??= new System.Collections.Generic.List<Renderer>();
                foreach (var r in GetComponentsInChildren<Renderer>(true))
                {
                    if (!r.enabled || (handL && r.transform.IsChildOf(handL)) ||
                        (handR && r.transform.IsChildOf(handR))) continue;
                    _hiddenForOwner.Add(r);
                    r.enabled = false;
                }
            }
            _solver?.Reset();
        }

        /// <summary>Forget smoothing (after a teleport or respawn) so the next pose snaps.</summary>
        public void Snap()
        {
            _hasPose = false;
            _solver?.Reset();
        }

        private void LateUpdate() => Tick(Time.deltaTime);

        /// <summary>Solve and pose the meshes. Runs from LateUpdate; public for tests and tools.</summary>
        public void Tick(float deltaTime)
        {
            if (_solver == null) _solver = new SuitBodySolver(dims);
            _solver.dims = dims;

            SuitTrackedPose head, left, right;
            if (_bindHead != null)
            {
                head = new SuitTrackedPose(_bindHead.position, _bindHead.rotation);
                left = Device(_bindLeft);
                right = Device(_bindRight);
            }
            else if (_hasPose)
            {
                float k = 1f - Mathf.Exp(-remoteSmoothing * Mathf.Max(0f, deltaTime));
                _headPos = Vector3.Lerp(_headPos, _headTarget, k);
                _headRot = Quaternion.Slerp(_headRot, _headRotTarget, k);
                _lPos = Vector3.Lerp(_lPos, _lTarget, k);
                _lRot = Quaternion.Slerp(_lRot, _lRotTarget, k);
                _rPos = Vector3.Lerp(_rPos, _rTarget, k);
                _rRot = Quaternion.Slerp(_rRot, _rRotTarget, k);
                bool fresh = Time.time - _lastPoseTime <= handStaleSeconds;
                head = new SuitTrackedPose(_headPos, _headRot);
                left = new SuitTrackedPose(_lPos, _lRot, _lTracked && fresh);
                right = new SuitTrackedPose(_rPos, _rRot, _rTracked && fresh);
            }
            else
            {
                // No pose yet: stand at the root, facing its forward (prefab preview, spawn frame).
                head = new SuitTrackedPose(transform.position + Vector3.up * dims.eyeHeight,
                    Quaternion.Euler(0f, transform.eulerAngles.y, 0f));
                left = SuitTrackedPose.Lost;
                right = SuitTrackedPose.Lost;
            }

            var pose = _solver.Solve(head, left, right, FloorUnder(head.position), deltaTime);
            Apply(pose);
            LastPose = pose;
        }

        private static SuitTrackedPose Device(Transform t) =>
            t != null && t.gameObject.activeInHierarchy ? new SuitTrackedPose(t.position, t.rotation) : SuitTrackedPose.Lost;

        private float FloorUnder(Vector3 headPosition)
        {
            if (Physics.Raycast(headPosition, Vector3.down, out RaycastHit hit, dims.eyeHeight + 0.8f, floorMask,
                    QueryTriggerInteraction.Ignore))
                return hit.point.y;
            return headPosition.y - dims.eyeHeight;
        }

        private void Apply(SuitBodyPose p)
        {
            Place(helmet, p.head, p.headRotation);
            Place(torso, p.waist, p.chestRotation);
            Place(pelvis, p.waist, p.pelvisRotation);

            Vector3 outL = p.chestRotation * Vector3.left, outR = p.chestRotation * Vector3.right;
            Segment(upperArmL, p.leftArm.root, p.leftArm.joint, outL);
            Segment(forearmL, p.leftArm.joint, p.leftArm.end, outL);
            Place(handL, p.leftArm.effector, p.leftArm.effectorRotation);
            Segment(upperArmR, p.rightArm.root, p.rightArm.joint, outR);
            Segment(forearmR, p.rightArm.joint, p.rightArm.end, outR);
            Place(handR, p.rightArm.effector, p.rightArm.effectorRotation);

            Vector3 fwd = p.pelvisRotation * Vector3.forward;
            Segment(thighL, p.leftLeg.root, p.leftLeg.joint, fwd);
            Segment(shinL, p.leftLeg.joint, p.leftLeg.end, fwd);
            Place(footL, p.leftLeg.end, p.leftLeg.effectorRotation);
            Segment(thighR, p.rightLeg.root, p.rightLeg.joint, fwd);
            Segment(shinR, p.rightLeg.joint, p.rightLeg.end, fwd);
            Place(footR, p.rightLeg.end, p.rightLeg.effectorRotation);
        }

        private static void Place(Transform t, Vector3 position, Quaternion rotation)
        {
            if (t != null) t.SetPositionAndRotation(position, rotation);
        }

        /// <summary>Segment meshes run along their local +Z from the joint they hang on.</summary>
        private static void Segment(Transform t, Vector3 from, Vector3 to, Vector3 upHint)
        {
            if (t == null) return;
            Vector3 dir = to - from;
            t.SetPositionAndRotation(from, dir.sqrMagnitude > 1e-8f ? Quaternion.LookRotation(dir, upHint) : t.rotation);
        }
    }
}
