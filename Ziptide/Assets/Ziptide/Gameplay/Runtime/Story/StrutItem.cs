using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// PORTAL SLICE step 4 — one grabbable strut from a brace rack. A thin translator: on release it
    /// asks its <see cref="StrutBraceRuntime"/> to snap it between two hubs (the rules live in
    /// Core's StrutGraph / StrutBraceRules); if the brace says no, it goes home to its rack slot so a
    /// child can never lose a bar. Grabbing a placed strut takes it back out of the frame.
    /// The strut's long axis is its local Y.
    /// </summary>
    public class StrutItem : MonoBehaviour
    {
        private const float Radius = 0.022f;

        private StrutBraceRuntime _brace;
        private Rigidbody _body;
        private UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable _grab;
        private Vector3 _homePosition;
        private Quaternion _homeRotation;
        private UnityEngine.XR.Interaction.Toolkit.Interactors.XRBaseInputInteractor _hand;

        public float Length { get; private set; }
        public string HubA { get; private set; }
        public string HubB { get; private set; }
        public bool IsPlaced => HubA != null;

        /// <summary>World position of the strut's two ends.</summary>
        public Vector3 EndA => transform.TransformPoint(Vector3.up * (Length * 0.5f));
        public Vector3 EndB => transform.TransformPoint(Vector3.down * (Length * 0.5f));

        /// <summary>Build the strut at its rack slot. The brace calls this right after AddComponent.</summary>
        public void Init(StrutBraceRuntime brace, float length, Vector3 homePosition, Quaternion homeRotation,
            Material material, XRInteractionManager manager)
        {
            _brace = brace;
            Length = length;
            _homePosition = homePosition;
            _homeRotation = homeRotation;
            transform.SetPositionAndRotation(homePosition, homeRotation);

            var visual = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            visual.name = "Bar";
            var visualCollider = visual.GetComponent<Collider>();
            if (visualCollider != null)
            {
                if (Application.isPlaying) Destroy(visualCollider); else DestroyImmediate(visualCollider);
            }
            visual.transform.SetParent(transform, false);
            visual.transform.localScale = new Vector3(Radius * 2f, length * 0.5f, Radius * 2f);
            var renderer = visual.GetComponent<Renderer>();
            if (renderer != null)
            {
                renderer.sharedMaterial = material;
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }

            var labelGo = new GameObject("LengthLabel");
            labelGo.transform.SetParent(transform, false);
            labelGo.transform.localPosition = new Vector3(0f, 0f, -0.04f);
            labelGo.transform.localRotation = Quaternion.Euler(0f, 0f, -90f); // reads level on the rack
            var label = labelGo.AddComponent<TextMesh>();
            label.text = Mathf.RoundToInt(length * 100f) + " cm";
            label.characterSize = 0.012f;
            label.fontSize = 48;
            label.anchor = TextAnchor.MiddleCenter;
            label.alignment = TextAlignment.Center;
            label.color = new Color(0.95f, 0.9f, 0.75f);

            var capsule = gameObject.AddComponent<CapsuleCollider>();
            capsule.direction = 1; // Y
            capsule.radius = 0.04f; // a little fatter than the bar, so small hands find it
            capsule.height = length;

            _body = gameObject.AddComponent<Rigidbody>();
            _body.isKinematic = true;
            _body.useGravity = false;

            _grab = gameObject.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();
            _grab.throwOnDetach = false;
            if (manager != null) _grab.interactionManager = manager;
            _grab.selectEntered.AddListener(OnGrabbed);
            _grab.selectExited.AddListener(OnReleased);
        }

        private void OnDestroy()
        {
            if (_grab == null) return;
            _grab.selectEntered.RemoveListener(OnGrabbed);
            _grab.selectExited.RemoveListener(OnReleased);
        }

        private void OnGrabbed(SelectEnterEventArgs args)
        {
            _hand = args != null
                ? args.interactorObject as UnityEngine.XR.Interaction.Toolkit.Interactors.XRBaseInputInteractor
                : null;
            if (IsPlaced && _brace != null) _brace.OnStrutLifted(this);
        }

        private void OnReleased(SelectExitEventArgs args)
        {
            if (_brace != null && _brace.TrySnap(this, _hand)) return;
            // Only a release near the mount counts as a miss; dropping it by the rack is just putting it back.
            if (_brace != null && _brace.IsNearMount(transform.position)) _brace.NoteMiss();
            ReturnHome();
        }

        /// <summary>Called by the brace once the graph accepted this strut between two hubs.</summary>
        public void SeatBetween(string hubA, string hubB, Vector3 worldA, Vector3 worldB)
        {
            HubA = hubA;
            HubB = hubB;
            Vector3 axis = worldA - worldB;
            Quaternion rotation = axis.sqrMagnitude > 1e-6f
                ? Quaternion.FromToRotation(Vector3.up, axis.normalized)
                : transform.rotation;
            HoldStill((worldA + worldB) * 0.5f, rotation);
        }

        /// <summary>Called by the brace when this strut is taken out of the frame.</summary>
        public void ClearSeat()
        {
            HubA = null;
            HubB = null;
        }

        public void ReturnHome()
        {
            ClearSeat();
            HoldStill(_homePosition, _homeRotation);
        }

        /// <summary>Script-side release for PlayMode tests and dev tools: the same path a hand takes.</summary>
        public bool ReleaseAt(Vector3 position, Quaternion rotation)
        {
            HoldStill(position, rotation);
            if (_brace != null && _brace.TrySnap(this, null)) return true;
            ReturnHome();
            return false;
        }

        private void HoldStill(Vector3 position, Quaternion rotation)
        {
            if (_body != null)
            {
                _body.isKinematic = true;
                _body.useGravity = false;
                _body.position = position;
                _body.rotation = rotation;
            }
            transform.SetPositionAndRotation(position, rotation);
        }
    }
}
