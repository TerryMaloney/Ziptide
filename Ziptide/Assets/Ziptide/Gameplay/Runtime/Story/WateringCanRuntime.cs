using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit;
using Ziptide.Content;
using Ziptide.Core;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// GARDEN AAA 4.2c — the watering can, the design doc's signature hands-on moment: grab it,
    /// TILT it past ~55° and water actually pours (the pure <see cref="PourCore"/> law — the feel
    /// is pinned by tests, not frame luck). Pour enough onto a plot and it counts as a TEND through
    /// the one garden pipeline (GardenPlotRuntime.TryTend → GardenService). The can empties in ~2s
    /// of full tilt and refills on any plot's soil the moment it's upright — kid-simple, no fill
    /// station to hunt for. A visible water level + a falling stream read the state at a glance.
    /// One can spawns beside the FIRST garden plot in a scene (EnsureNear guard).
    /// Logs GARDEN_POUR / GARDEN_TEND (via the plot).
    /// </summary>
    public class WateringCanRuntime : MonoBehaviour
    {
        private const float TendPourNeeded = 0.25f;  // a quarter can waters one plot
        private const float PlotReach = 1.6f;        // pour must be near-ish the soil — no sprinkler sniping
        private const float RefillTiltMaxDeg = 25f;  // upright near soil = refill

        private Vector3 _home;
        private Rigidbody _body;
        private CanState _can = CanState.Full;
        private float _pouredOnPlot;
        private GardenPlotRuntime _nearPlot;
        private float _scanTimer;

        private ToolDefinition _canTool;
        private Transform _stream;
        private bool _trigger;
        private TextMesh _tip;
        private float _until;

        private void Feedback(string message)
        {
            _tip.text=message;
            _until=Time.time+1.8f;
        }
        private Transform _waterLevel;
        public bool IsHeld => TryGetComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>(out var grab) && grab.isSelected;

        /// <summary>Spawn one can beside the first plot of a scene (idempotent).</summary>
        public static void EnsureNear(Vector3 position)
        {
            if (Object.FindObjectOfType<WateringCanRuntime>() != null) return;

            var go = new GameObject("WateringCan");
            go.transform.position = position + new Vector3(0.7f, 0.6f, 0f);
            var col = go.AddComponent<BoxCollider>();
            col.size = new Vector3(0.22f, 0.26f, 0.34f);
            var rb = go.AddComponent<Rigidbody>();
            rb.useGravity = true;
            var grab = go.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();
            var mgr = Object.FindObjectOfType<XRInteractionManager>();
            if (mgr != null) grab.interactionManager = mgr;
            go.AddComponent<WateringCanRuntime>();
        }

        private void Start()
        {
            _home = transform.position;
            _body = GetComponent<Rigidbody>();
            _canTool = Resources.Load<ToolDefinition>("Garden/watering_can");

            BuildVisual();
        }

        private void BuildVisual()
        {
            var kit=FoundryShell.At(transform,Vector3.zero);
            kit.Lathe(1,Vector3.zero,Quaternion.identity,0,-.12f,.085f,-.12f,.108f,-.09f,.102f,.065f,.072f,.104f,.066f,.12f,0,.12f);
            kit.Drum(0,new Vector3(0,.02f,.05f),new Vector3(0,.106f,.245f),.026f);
            kit.Drum(2,new Vector3(0,.106f,.245f),new Vector3(0,.11f,.26f),.038f);
            kit.Drum(0,new Vector3(0,-.07f,-.07f),new Vector3(0,-.05f,-.165f),.018f);
            kit.Drum(0,new Vector3(0,.07f,-.07f),new Vector3(0,.06f,-.165f),.018f);
            kit.Drum(0,new Vector3(0,-.05f,-.165f),new Vector3(0,.06f,-.165f),.022f);
            kit.Seal();
            var grab=GetComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();
            if(grab){
                grab.activated.AddListener(_=>_trigger=true);
                grab.deactivated.AddListener(_=>_trigger=false);
                grab.selectExited.AddListener(_=>_trigger=false);
            }
            _tip=new GameObject("Pour guide").AddComponent<TextMesh>();
            _tip.transform.SetParent(transform,false);
            _tip.anchor=TextAnchor.MiddleCenter;
            _tip.fontSize=48;
            _tip.characterSize=.0035f;
            _tip.color=Color.cyan;
            var level = GameObject.CreatePrimitive(PrimitiveType.Cube);
            level.name = "WaterLevel"; StripCollider(level);
            level.transform.SetParent(transform, false);
            level.transform.localScale = new Vector3(0.16f, 0.18f, 0.16f);
            Paint(level, new Color(0.25f, 0.6f, 0.95f));
            _waterLevel = level.transform;

            // The falling stream — hidden until the pour law says water is moving.
            var stream = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            stream.name = "Stream"; StripCollider(stream);
            stream.transform.SetParent(transform, false);
            stream.transform.localPosition = new Vector3(0f, -0.15f, 0.28f);
            stream.transform.localScale = new Vector3(0.03f, 0.5f, 0.03f);
            Paint(stream, new Color(0.35f, 0.7f, 1f, 0.9f));
            _stream = stream.transform;
            stream.SetActive(false);
        }

        private void Update()
        {
            if (_body && transform.position.y < _home.y - 6f && !IsHeld && !_body.isKinematic)
            {
                _body.linearVelocity = Vector3.zero;
                _body.angularVelocity = Vector3.zero;
                _body.position = _home;
                _body.rotation = Quaternion.identity;
                _can = CanState.Full;
                _pouredOnPlot = 0f;
                _nearPlot = null;
                _scanTimer = 0f;
                return;
            }
            bool held=IsHeld;
            float tilt = !held ? 0f : _trigger ? PourCore.PourFullDeg : Vector3.Angle(transform.up, Vector3.up);
            var cam=Camera.main;
            if(cam){
                _tip.transform.position=transform.position+Vector3.up*.2f;
                _tip.transform.rotation=Quaternion.LookRotation(_tip.transform.position-cam.transform.position);
                _tip.gameObject.SetActive((cam.transform.position-transform.position).sqrMagnitude<5f);
                if(Time.time>=_until) _tip.text=!held?"GRAB CAN":_nearPlot==null?"MOVE OVER SOIL":
                    _can.fill01<.01f?"UPRIGHT TO REFILL":"TILT / HOLD TRIGGER";
            }
            _can = PourCore.Tick(_can, tilt, Time.deltaTime, out float poured);

            bool pouring = poured > 0f;
            if (_stream != null && _stream.gameObject.activeSelf != pouring)
                _stream.gameObject.SetActive(pouring);
            if (_stream != null && pouring)
                {
                    Vector3 tip=transform.TransformPoint(0,.11f,.26f);
                    float drop=_nearPlot ? Mathf.Clamp(tip.y-_nearPlot.transform.position.y-.06f,.04f,2f) : .48f;
                    _stream.position=tip-Vector3.up*drop*.5f;
                    _stream.rotation=Quaternion.identity;
                    _stream.localScale=new Vector3(.019f,drop*.5f,.019f);
                } // water falls DOWN however the can is held
            if (_waterLevel != null)
                {
                _waterLevel.localScale=new Vector3(.221f,.14f*Mathf.Max(.02f,_can.fill01),.018f);
                _waterLevel.localPosition=Vector3.up*(-.08f+.07f*_can.fill01);
            }

            // Find the plot under the pour (cheap scan on a timer — gardens are small).
            _scanTimer -= Time.deltaTime;
            if (_scanTimer <= 0f)
            {
                _scanTimer = 0.4f;
                var next = NearestPlot();
                if (next != _nearPlot) _pouredOnPlot = 0f;
                _nearPlot = next;
            }
            if (_nearPlot == null) return;

            if (pouring)
            {
                _pouredOnPlot += poured;
                if (_pouredOnPlot >= TendPourNeeded)
                {
                    _pouredOnPlot = 0f;
                    Debug.Log("ZIPTIDE: GARDEN_POUR plotTend fill=" + _can.fill01.ToString("F2"));
                    var outcome=_nearPlot.TryTend(_canTool);
                    Feedback(outcome==TendStatus.Success?"WATERED!":outcome==TendStatus.AlreadyTended?"ALREADY WATERED":
                        outcome==TendStatus.ToolNotApplicable?"NO WATER NEEDED":"PLANT A SEED FIRST");
                }
            }
            else if (tilt <= RefillTiltMaxDeg && _can.fill01 < 1f)
            {
                // Upright near a plot = refill. Kid-simple; no fill station to hunt for.
                _can = PourCore.Refill(_can);
                _pouredOnPlot = 0f;
                Debug.Log("ZIPTIDE: GARDEN_POUR refill");
            }
        }

        private GardenPlotRuntime NearestPlot()
        {
            GardenPlotRuntime best = null;
            float bestSqr = PlotReach * PlotReach;
            foreach (var plot in Object.FindObjectsOfType<GardenPlotRuntime>())
            {
                Vector3 diff=plot.transform.position-transform.TransformPoint(0,.11f,.26f);
                if(diff.y>.16f || diff.y < -2.2f) continue;
                float d=diff.x*diff.x+diff.z*diff.z;
                if(d>.72f*.72f) continue;
                if (d < bestSqr) { bestSqr = d; best = plot; }
            }
            return best;
        }

        private static void StripCollider(GameObject go)
        {
            var c = go.GetComponent<Collider>();
            if (c != null) Destroy(c);
        }

        private static void Paint(GameObject go, Color color)
        {
            var r = go.GetComponent<Renderer>();
            if (r == null) return;
            var shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) shader = Shader.Find("Standard");
            if (shader == null) return;
            var mat = new Material(shader);
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", color);
            else if (mat.HasProperty("_Color")) mat.SetColor("_Color", color);
            r.sharedMaterial = mat;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }
    }
}
