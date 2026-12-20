using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit;
using Ziptide.Core;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// THE KEY SOCKET — the first hour's peak, on the hull of the player's own ship.
    ///
    /// Canon (`docs/design/FIRST_HOUR_DIRECTORS_CUT.md` §2.4–2.5): the joined key beacons back to
    /// Cal's own berth, and its fitting matches the coupler she repaired at minute eight. Seating it
    /// lights a destination no chart of hers names — and THEN the Ziptide is allowed to happen.
    ///
    /// This is the piece that makes Terry's complaint go away. `PUNCH IT` out of W000 is now an
    /// ordinary cast-off to a salvage job with no gate FX; the gate is re-armed here, by an object
    /// the player found, joined and seated with their hands. The spectacle is earned instead of spent.
    ///
    /// It owns nothing: `ShipCastOffRuntime` still owns arming and launch, `TravelCoordinator` still
    /// owns travel. This socket changes a destination and sets a flag.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class KeySocketRuntime : MonoBehaviour
    {
        private const float SeatRadius = 0.25f;
        private const float ScanIntervalSeconds = 0.1f;

        [SerializeField] private string keyItemId = ArtifactJoinRuntime.KeyItemId;
        [SerializeField] private string destinationScene = ZiptideConstants.SceneW002;

        private bool _seated;
        private float _nextScanAt;

        /// <summary>Author entry point (public Init — the no-reflection law).</summary>
        public void Configure(string itemId, string destination)
        {
            if (!string.IsNullOrEmpty(itemId)) keyItemId = itemId;
            if (!string.IsNullOrEmpty(destination)) destinationScene = destination;
        }

        private Transform _dock;
        private float _nextRecovery;
        private bool _offered;
        public Vector3 SeatPosition => _dock ? _dock.position : transform.position;

        private void DockAtHelm()
        {
            if (_dock) return;
            var ship=GetComponentInParent<ShipCastOffRuntime>();
            if (!ship || !ship.ConsoleAnchor) return;
            _dock=new GameObject("Tide key | join cradle").transform;
            _dock.SetParent(ship.ConsoleAnchor,false);
            _dock.localPosition=new Vector3(.49f,.97f,-.26f);
            var bezel=FoundryShell.At(_dock,Vector3.zero);
            bezel.Drum(0,new Vector3(-.33f,-.18f,.14f),new Vector3(0,-.18f,.14f),.048f);
            bezel.Drum(1,new Vector3(0,-.18f,.14f),Vector3.forward*.08f,.055f);
            bezel.Lathe(0,Vector3.forward*.03f,Quaternion.Euler(90,0,0),
                0,0,.19f,0,.205f,.035f,.17f,.09f,0,.09f);
            bezel.Seal();
            var ring=transform.Find("SocketRing");
            if (ring) Mount(ring);
        }

        private void Mount(Transform ring)
        {
            ring.SetParent(_dock,false);
            ring.localPosition=Vector3.zero;
            ring.localRotation=Quaternion.Euler(90,0,0);
        }

        /// <summary>Re-present earned, missing story pieces only while at the console.
        /// Never copy a held, socketed, holstered or inactive piece.</summary>
        private void RestoreAtBerth()
        {
            if (!_dock || TravelCoordinator.IsTravelling || Time.unscaledTime<_nextRecovery) return;
            _nextRecovery=Time.unscaledTime+1.5f;
            var p=SaveSystem.Instance!=null ? SaveSystem.Instance.Profile : null;
            if (p==null || p.HasFlag(ZiptideFlags.KEY_SEATED)) return;
            bool joined=p.HasFlag(ZiptideFlags.ARTIFACT_JOINED);
            if (!joined && !(p.HasFlag(ZiptideFlags.ARTIFACT_HALF_A) && p.HasFlag(ZiptideFlags.ARTIFACT_HALF_B))) return;
            var cam=Camera.main;
            if (!cam || (cam.transform.position-SeatPosition).sqrMagnitude>6.25f) return;
            var items=Object.FindObjectsOfType<ItemRuntime>(true);
            if (joined) Present(keyItemId,0,items);
            else
            {
                Present(ArtifactJoinRuntime.HalfAItemId,-.16f,items);
                Present(ArtifactJoinRuntime.HalfBItemId,.16f,items);
            }
            if (!_offered)
            {
                var rill=FindObjectOfType<RillCompanion>();
                if (rill) rill.BriefCity("join_cradle",joined ?
                    "Place the key in the round socket beside the launch button." :
                    "Hold one half in each hand. Bring them together, then put the key in the round socket.");
                _offered=true;
            }
        }

        private void Present(string id,float side,ItemRuntime[] items)
        {
            Vector3 at=_dock.TransformPoint(side,.25f,-.16f);
            GameObject piece=null;
            foreach (var item in items)
            {
                if (!item || !item.Definition || item.Definition.itemId!=id) continue;
                var grab=item.GetComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();
                if (!grab || grab.isSelected || item.transform.parent || !item.gameObject.activeInHierarchy) return;
                if ((item.transform.position-at).sqrMagnitude<.16f) return;
                piece=item.gameObject;
                break;
            }
            if (!piece) piece=ItemFactory.Create(id,at);
            if (!piece) return;
            var rb=piece.GetComponent<Rigidbody>();
            if (rb)
            {
                if (!rb.isKinematic) { rb.linearVelocity=Vector3.zero; rb.angularVelocity=Vector3.zero; }
                rb.useGravity=false;
            }
            piece.transform.SetPositionAndRotation(at,_dock.rotation);
            Debug.Log("ZIPTIDE: ARTIFACT_CRADLE id="+id);
        }

        private void Start()
        {
            PlayerProfile profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            if (profile != null && profile.HasFlag(ZiptideFlags.KEY_SEATED))
            {
                // Already seated on a previous session. Re-arm the route silently — a reload must not
                // quietly send the player back to the salvage lane on a ship that has already crossed.
                _seated = true;
                ArmTheTide(silent: true);
                BuildSocketVisual(lit: true);
                return;
            }

            BuildSocketVisual(lit: false);
        }

        private void Update()
        {
            DockAtHelm();
            if (_seated || Time.unscaledTime < _nextScanAt) return;
            _nextScanAt = Time.unscaledTime + ScanIntervalSeconds;

            RestoreAtBerth();
            var eye = Camera.main;
            if (eye && (eye.transform.position-SeatPosition).sqrMagnitude>9f) return;
            ItemRuntime key = FindHeldKey();
            if (key == null) return;
            if (Vector3.Distance(key.transform.position, SeatPosition) > SeatRadius) return;

            Seat(key);
        }

        private ItemRuntime FindHeldKey()
        {
            ItemRuntime[] items = FindObjectsOfType<ItemRuntime>();
            for (int i = 0; i < items.Length; i++)
            {
                ItemRuntime item = items[i];
                if (item == null || item.Definition == null) continue;
                if (item.Definition.itemId != keyItemId) continue;

                var grab = item.GetComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();
                if (grab == null || !grab.isSelected) continue;

                foreach (UnityEngine.XR.Interaction.Toolkit.Interactors.IXRSelectInteractor interactor in grab.interactorsSelecting)
                {
                    var hand = interactor as UnityEngine.XR.Interaction.Toolkit.Interactors.XRBaseInputInteractor;
                    if (hand != null && hand.isActiveAndEnabled) return item;
                }
            }
            return null;
        }

        private void Seat(ItemRuntime key)
        {
            _seated = true;

            // The key STAYS. The changed ship is the story, not a trophy in a menu — it is mounted on
            // the hull and it glows from here to the end of the game.
            key.transform.SetParent(_dock ? _dock : transform, worldPositionStays: false);
            key.transform.localPosition = Vector3.zero;
            key.transform.localRotation = Quaternion.identity;

            var grab = key.GetComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();
            if (grab != null) grab.enabled = false;      // seated for good
            var body = key.GetComponent<Rigidbody>();
            if (body != null) body.isKinematic = true;

            PlayerProfile profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            profile?.SetFlag(ZiptideFlags.KEY_SEATED);

            BuildSocketVisual(lit: true);
            ArmTheTide(silent: false);

            Debug.Log("ZIPTIDE: KEY_SEATED destination=" + destinationScene);
        }

        /// <summary>
        /// Re-point the ship and give the gate back. Until this runs, `PUNCH IT` is an ordinary
        /// cast-off to the salvage lane with the gate suppressed.
        /// </summary>
        private void ArmTheTide(bool silent)
        {
            // PARENT CHAIN ONLY. A scene-wide search would happily arm a DIFFERENT ship: the moment
            // a world has two berths, the key seated in yours would re-point somebody else's hull.
            // If this socket is not mounted on a launch owner, that is a build error worth hearing
            // about, not something to paper over by grabbing the first ship in the scene.
            var castOff = GetComponentInParent<ShipCastOffRuntime>();
            if (castOff == null)
            {
                Debug.LogWarning("ZIPTIDE: KEY_SEAT_NO_CASTOFF — this socket is not mounted on a ship "
                    + "that owns a launch, so the tide cannot be armed. Check where the author placed it.");
                return;
            }

            castOff.Configure(destinationScene, suppressGate: false);
            if (!silent)
                Debug.Log("ZIPTIDE: ZIPTIDE_ARMED destination=" + destinationScene);
        }

        /// <summary>The socket ring. Dark until the key is in it, then lit forever.</summary>
        private void BuildSocketVisual(bool lit)
        {
            Transform existing = (_dock ? _dock : transform).Find("SocketRing");
            if (existing != null) Destroy(existing.gameObject);

            var ring = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            ring.name = "SocketRing";
            ring.transform.SetParent(transform, false);
            ring.transform.localScale = new Vector3(0.34f, 0.02f, 0.34f);
            if (_dock) Mount(ring.transform);
            var collider = ring.GetComponent<Collider>();
            if (collider != null) Destroy(collider);

            var renderer = ring.GetComponent<Renderer>();
            if (renderer == null) return;
            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) shader = Shader.Find("Standard");
            if (shader == null) return;

            Color colour = lit ? new Color(0.45f, 0.9f, 0.85f) : new Color(0.22f, 0.24f, 0.27f);
            var material = new Material(shader);
            if (material.HasProperty("_BaseColor")) material.SetColor("_BaseColor", colour);
            if (lit && material.HasProperty("_EmissionColor"))
            {
                material.EnableKeyword("_EMISSION");
                material.SetColor("_EmissionColor", colour * 2.4f);
            }
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }
    }
}
