using UnityEngine;

using Ziptide.Content.Traversal;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// HARDWIRING 1.4 / WORLDS #23 — the ridable zipline: the SCENE TRANSLATOR for the pure
    /// <see cref="ZiplineRide"/> kinematics (along-cable gravity + drag + push-off + the hard comfort
    /// speed cap — all tested in Traversal). Place one GameObject with this component, set the two
    /// anchors (public Init or inspector), and it self-builds at Start: sagging cable visual (sag is
    /// visual-only, per the core's contract), anchor posts, and a grabbable handle at the start.
    ///
    /// Grab the handle and the RIG is delta-translated along the cable — never parented (the locked
    /// law) — so the ComfortVignette engages automatically from rig motion and fall-safety sees
    /// continuous movement. Select again to drop out; the handle glides home for the next rider.
    /// </summary>
    public class ZiplineRuntime : MonoBehaviour
    {
        [Tooltip("Cable start (the ride begins here — usually the HIGH end).")]
        public Vector3 startAnchor;
        [Tooltip("Cable end (the ride finishes here).")]
        public Vector3 endAnchor;
        [Tooltip("Comfort speed cap m/s (0 = the ride's default cap).")]
        public float maxSpeed = 0f;

        /// <summary>Neutral notification after the existing ride owner successfully starts a ride.</summary>
        public event System.Action RideStarted;

        /// <summary>Neutral notification after the existing ride owner ends and records its progress.</summary>
        public event System.Action<string, float> RideEnded;

        public bool CityShuttle => name=="__FIRST_HOUR_JOB_ZIPLINE";
        private const int CableSegments = 14;
        private const float SagFraction = 0.04f; // visual dip: 4% of span at mid-cable

        private Transform _handle;
        private Transform _rig;      // cached per ride — no per-frame finds
        private static ZiplineRuntime rider;
        public static bool Riding => rider && rider._ride != null;
        private void OnDisable() => EndRide("disabled");
        private ZiplineRide _ride;   // pure kinematics; null when idle
        private float _sag;
        private float _idleT;        // handle's glide-home progress while unheld
        private Vector3 _lastHandlePos;
        private bool _built;
        private float _releaseAfter;

        /// <summary>Author/patcher entry point (public Init — the no-reflection law).</summary>
        public void Init(Vector3 start, Vector3 end, float comfortCap = 0f)
        {
            startAnchor = start;
            endAnchor = end;
            maxSpeed = comfortCap;
        }

        /// <summary>
        /// True only for the exact designated zipline instance and the owner's canonical arrival reason.
        /// A release, another line, or a missing designated line never completes the semantic ride.
        /// </summary>
        public static bool IsDesignatedArrival(
            ZiplineRuntime reportedLine,
            ZiplineRuntime designatedLine,
            string reason)
        {
            return reportedLine != null &&
                   designatedLine != null &&
                   object.ReferenceEquals(reportedLine, designatedLine) &&
                   string.Equals(reason, "arrived", System.StringComparison.Ordinal);
        }

        public void ConfigureTower()
        {
            // Stay above the deck until the rider's back clears the lip.
            InitDeck(new Vector3(11.1f,7.45f,-8),new Vector3(0,2.45f,0),
                new Vector3(12.65f,5.05f,-9),new Vector3(0,.05f,0));
            SetOutboardGuide(new Vector3(11.7f,5.12f,-8.52f),new Vector3(10.8f,5.12f,-7.95f));
        }

        private void Start()
        {
            if (_built) return;
            if (Vector3.Distance(startAnchor, endAnchor) < 2f)
            {
                Debug.LogWarning("ZIPTIDE: ZIPLINE_DEGENERATE anchors too close — disabled");
                enabled = false;
                return;
            }
            if (name=="SandboxZipline") ConfigureTower();
            Build();
        }

        // ── Visual-only sag (the core rides the straight chord; the cable LOOKS like a cable). ──
        private static Vector3 SagSample(Vector3 a, Vector3 b, float sagMeters, float t)
        {
            Vector3 p = Vector3.LerpUnclamped(a, b, Mathf.Clamp01(t));
            p.y -= Mathf.Max(0f, sagMeters) * 4f * t * (1f - t);
            return p;
        }

        private void Build()
        {
            _built = true;
            _sag = CityShuttle ? .19f : Vector3.Distance(startAnchor, endAnchor) * SagFraction;

            // Cable: thin cylinders between successive sag samples (primitive-style, no
            // LineRenderer material dependency). No colliders — the HANDLE is the interactable.
            var dark = new Color(0.16f, 0.17f, 0.18f);
            Vector3 prev = SagSample(startAnchor, endAnchor, _sag, 0f);
            for (int i = 1; i <= CableSegments; i++)
            {
                Vector3 next = SagSample(startAnchor, endAnchor, _sag, i / (float)CableSegments);
                var seg = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                seg.name = "Cable" + i;
                Object.Destroy(seg.GetComponent<Collider>());
                seg.transform.SetParent(transform, true);
                seg.transform.position = (prev + next) * 0.5f;
                seg.transform.up = next - prev;
                seg.transform.localScale = new Vector3(0.04f, Vector3.Distance(prev, next) * .51f, .04f);
                ItemFactory.ApplyURPColor(seg, dark);
                prev = next;
            }
            Vector3 side = Vector3.Cross(Vector3.up, endAnchor - startAnchor).normalized;
            if (side.sqrMagnitude < .5f) side = Vector3.right;
            if(!deckRide){Post(startAnchor + side * (CityShuttle?.86f:.48f)); Post(endAnchor + side * (CityShuttle?.86f:.48f));}

            // The grab handle: a bar hanging just under the cable at the start.
            var handleGo = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            handleGo.name = "ZipHandle";
            handleGo.transform.SetParent(transform, true);
            handleGo.transform.localScale = new Vector3(.076f, .30f, .076f);
            handleGo.transform.up = side;
            var col = handleGo.GetComponent<Collider>();
            if (col != null) { col.enabled = false; Destroy(col); }
            var hit = handleGo.AddComponent<BoxCollider>();
            hit.size = new Vector3(3.6f, 2.25f, 3.6f);
            ItemFactory.ApplyURPColor(handleGo, new Color(0.95f, 0.75f, 0.25f)); // signal yellow
            if (CityShuttle)
            {
                var strap = GameObject.CreatePrimitive(PrimitiveType.Cube);
                strap.name = "Shuttle strap";
                var strapCollider = strap.GetComponent<Collider>();
                strapCollider.enabled = false;
                Destroy(strapCollider);
                strap.transform.SetParent(transform, true);
                ItemFactory.ApplyURPColor(strap, dark);
                _strap = strap.transform;
            }
            _handle = handleGo.transform;
            PlaceHandle(0f);

            var grab = handleGo.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>();
            grab.colliders.Clear();
            grab.colliders.Add(hit);
            grab.selectEntered.AddListener(_ => SelectHandle());
            Debug.Log("ZIPTIDE: ZIPLINE_READY len=" +
                Vector3.Distance(startAnchor, endAnchor).ToString("F0") + "m");
        }

        private void Post(Vector3 at)
        {
            var post = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            post.name = "ZipPost";
            post.transform.SetParent(transform, true);
            post.transform.position = at - new Vector3(0f, 1.1f, 0f);
            post.transform.localScale = new Vector3(0.14f, 1.1f, 0.14f);
            ItemFactory.ApplyURPColor(post, new Color(0.22f, 0.23f, 0.24f));
        }

        private bool deckRide;
        private Vector3 board, correction;

        /// <summary>Separate reachable launch and touchdown from high cable attachments.</summary>
        public void InitDeck(Vector3 top, Vector3 cableEnd, Vector3 stand, Vector3 landing)
        {
            Init(top,cableEnd,3.15f);
            deckRide=true;
            board=stand;
            touchdown=landing;
        }
        private Vector3 touchdown, inboard, outboard;
        private bool hasOutboard;
        public void SetOutboardGuide(Vector3 first,Vector3 guide){hasOutboard=true;inboard=first;outboard=guide;}
        public Vector3 DeckPath(float t)
        {
            var davit=startAnchor-Vector3.up*2.4f;
            if(hasOutboard)
            {
                if(t<.11f) return Vector3.Lerp(board,inboard,t/.11f);
                if(t<.24f) return Vector3.Lerp(inboard,outboard,(t-.11f)/.13f);
                return Vector3.Lerp(outboard,touchdown,(t-.24f)/.76f);
            }
            return t<.2f ? Vector3.Lerp(board,davit,t*5f)
                         : Vector3.Lerp(davit,touchdown,(t-.2f)*1.25f);
        }

        private Transform _strap;
        private void PlaceHandle(float t)
        {
            Vector3 onCable = SagSample(startAnchor, endAnchor, _sag, t);
            if(CityShuttle)
            {
                _handle.position = Vector3.Lerp(startAnchor,endAnchor,t)-Vector3.up*1.38f;
                if (_strap)
                {
                    _strap.position = (onCable + _handle.position) * .5f;
                    _strap.localScale = new Vector3(.024f, onCable.y - _handle.position.y, .024f);
                }
                _lastHandlePos=_handle.position;
                return;
            }
            _handle.position = deckRide ? DeckPath(t)+Vector3.up*1.1f : onCable - new Vector3(0f, 0.28f, 0f); // hangs under the cable
            _lastHandlePos = _handle.position;
        }

        private static TVec3 ToT(Vector3 v) => new TVec3(v.x, v.y, v.z);

        private void SelectHandle()
        {
            if (_ride != null)
            {
                if (Time.time >= _releaseAfter) EndRide("released");
                return;
            }
            if (Object.FindObjectOfType<PlayerRigPersistence>()) BeginRide();
        }

        private void BeginRide()
        {
            if (Riding || _ride != null || _idleT > 0f) return;
            var rig = Object.FindObjectOfType<PlayerRigPersistence>();
            _rig = rig != null ? rig.transform : null;
            if(CityShuttle)
            {
                var pad=startAnchor-Vector3.up*2.6f;
                if(!_rig || Vector3.Distance(pad,_rig.position)>.90f) return;
                correction=pad-_rig.position;
            }
            if(deckRide)
            {
                if(!_rig || Vector3.Distance(_rig.position,board)>.95f) return;
                correction=board-_rig.position;
            }
            _releaseAfter = Time.time + .4f;
            _ride = maxSpeed > 0f
                ? new ZiplineRide(ToT(startAnchor), ToT(endAnchor), maxSpeed)
                : new ZiplineRide(ToT(startAnchor), ToT(endAnchor));
            Debug.Log("ZIPTIDE: ZIPLINE_RIDE_START");
            rider=this;
            PublishRideStarted();
        }

        private void EndRide(string reason)
        {
            if (_ride == null) return;
            float progress = _ride.Progress;
            _idleT = progress; // handle glides home from wherever the ride ended
            Debug.Log("ZIPTIDE: ZIPLINE_RIDE_END reason=" + reason +
                " t=" + progress.ToString("F2"));
            _ride = null;
            if (rider==this) rider=null;
            PublishRideEnded(reason, progress);
        }

        private void PublishRideStarted()
        {
            System.Action subscribers = RideStarted;
            if (subscribers == null) return;

            foreach (System.Action subscriber in subscribers.GetInvocationList())
            {
                try
                {
                    subscriber();
                }
                catch (System.Exception ex)
                {
                    Debug.LogWarning("ZIPTIDE: ZIPLINE_SUBSCRIBER_FAIL phase=start reason=" + ex.Message);
                }
            }
        }

        private void PublishRideEnded(string reason, float progress)
        {
            System.Action<string, float> subscribers = RideEnded;
            if (subscribers == null) return;

            foreach (System.Action<string, float> subscriber in subscribers.GetInvocationList())
            {
                try
                {
                    subscriber(reason, progress);
                }
                catch (System.Exception ex)
                {
                    Debug.LogWarning("ZIPTIDE: ZIPLINE_SUBSCRIBER_FAIL phase=end reason=" + ex.Message);
                }
            }
        }

        private void Update()
        {
            if (!_built) return;

            if (_ride != null)
            {
                float previous=_ride.Progress;
                _ride.Step(Time.deltaTime);
                Vector3 before = _lastHandlePos;
                PlaceHandle(_ride.Progress);
                Vector3 delta = _handle.position - before;
                if(deckRide || CityShuttle) delta+=correction*(Mathf.Clamp01(_ride.Progress*10)-Mathf.Clamp01(previous*10));
                if (_rig != null) _rig.position += delta; // delta-translate — NEVER parent the rig
                if (_ride.Arrived) EndRide("arrived");
            }
            else if (_idleT > 0f)
            {
                // Unheld: the handle glides home so the line is ready for the next ride.
                _idleT = Mathf.Max(0f, _idleT - Time.deltaTime * 0.25f);
                PlaceHandle(_idleT);
            }
        }
    }
}
