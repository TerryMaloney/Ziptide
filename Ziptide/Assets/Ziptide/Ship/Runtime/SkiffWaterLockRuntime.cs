using System.Collections.Generic;
using UnityEngine;
using Ziptide.Core;

namespace Ziptide.Ship
{
    /// <summary>
    /// Keeps the tide skiff in the water (<see cref="CanalWaterCore"/>). Without it the boat is a
    /// ground vehicle that happens to be boat-shaped and can be driven up the plaza steps, which
    /// makes the canals scenery again.
    ///
    /// The lock is a NUDGE, not a wall: drift out of the channel and the hull is pushed back as if
    /// it grounded out on the bank. No teleporting, no freezing, no camera authority — all three
    /// would be comfort violations in a headset, and none of them would teach the player where the
    /// water is. Serialized by the city bake from the layout's own canal data, so the water the
    /// lock knows about is exactly the water the builder drew.
    /// </summary>
    [RequireComponent(typeof(VehicleRuntime))]
    public class SkiffWaterLockRuntime : MonoBehaviour
    {
        [Tooltip("Ring canal radius from the layout's rings block (0 = no ring canal).")]
        [SerializeField] private float ringCanalRadius;

        [Tooltip("Ring canal width from the layout's rings block.")]
        [SerializeField] private float ringCanalWidth;

        [Tooltip("Authored canal rectangles: centre XZ packed as (x, z) with size (x, z).")]
        [SerializeField] private List<Vector4> canalRects = new List<Vector4>();

        private readonly List<CanalRect> _rects = new List<CanalRect>();
        private bool _wasAshore;

        /// <summary>Author entry point (public Init idiom — the no-reflection law).</summary>
        public void Configure(float radius, float width, IList<Vector4> rects)
        {
            ringCanalRadius = radius;
            ringCanalWidth = width;
            canalRects.Clear();
            if (rects != null) canalRects.AddRange(rects);
            Rebuild();
        }

        private VehicleRuntime _vehicle;
        private void Awake() => _vehicle=GetComponent<VehicleRuntime>();
        private void Start() => Rebuild();
        private readonly QuayRun _run=new QuayRun();
        private LineRenderer _arch;
        private Material _light;
        private bool _aboard;
        private float _surface, _finishUntil;
        // Reuse one escort silhouette, beam, pulse and impact outline for the entire run.
        private Transform _escort, _pulse;
        private LineRenderer _beam, _zone;
        private Material _steel, _hot;
        private int _best=-1;

        private Transform Pod(Transform parent,string label,Vector3 pos,Vector3 size,Material paint)
        {
            var part=GameObject.CreatePrimitive(PrimitiveType.Sphere);
            part.name=label;
            part.GetComponent<Collider>().enabled=false;
            part.transform.SetParent(parent,false);
            part.transform.localPosition=pos;
            part.transform.localScale=size;
            var renderer=part.GetComponent<MeshRenderer>();
            renderer.sharedMaterial=paint;
            renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            return part.transform;
        }

        private LineRenderer Signal(string label,int count)
        {
            var go=new GameObject(label);
            go.transform.SetParent(_escort,false);
            var line=go.AddComponent<LineRenderer>();
            line.sharedMaterial=_hot;
            line.useWorldSpace=true;
            line.positionCount=count;
            line.widthMultiplier=.07f;
            line.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            return line;
        }

        private void PrepareEscort()
        {
            if(_escort || !_light) return;
            _hot=new Material(_light.shader){color=new Color(1,.09f,.025f)};
            _steel=new Material(Shader.Find("Universal Render Pipeline/Lit") ?? _light.shader)
                {color=new Color(.39f,.25f,.14f)};
            _escort=new GameObject("Quay / patrol signal").transform;
            _escort.SetParent(transform,false);
            Pod(_escort,"Carapace",Vector3.zero,new Vector3(.87f,.82f,.96f),_steel);
            Pod(_escort,"Optic",Vector3.forward*.44f,Vector3.one*.28f,_hot);
            foreach(int sign in new[]{-1,1})
            {
                Pod(_escort,"Shroud",new Vector3(.62f*sign,-.1f,0),new Vector3(.65f,.16f,.65f),_steel);
                Pod(_escort,"Hub",new Vector3(.62f*sign,-.18f,0),new Vector3(.28f,.09f,.28f),_hot);
            }
            _pulse=Pod(_escort,"Pulse",Vector3.zero,Vector3.one*.24f,_hot);
            _beam=Signal("Trace",2);
            _zone=Signal("Charged water",24);
            _zone.loop=true;
            _escort.gameObject.SetActive(false);
        }

        private void HideEscort()
        {
            if(_escort && _escort.gameObject.activeSelf) _escort.gameObject.SetActive(false);
        }

        private void Pursuit()
        {
            if(!_run.Guarded && !_run.Recon) { HideEscort(); return; }
            PrepareEscort();
            Vector3 hull=transform.position;
            Vector3 side=_run.Target.normalized;
            Vector3 gate=_run.Target+Vector3.up*_surface;
            float range=Vector3.Distance(gate,hull);
            if(!_escort || range>20f || !CanalWaterCore.InRingCanal(hull,ringCanalRadius,ringCanalWidth))
            {
                HideEscort();
                _run.Advance(0,false);
                return;
            }
            if(!_escort.gameObject.activeSelf) _escort.gameObject.SetActive(true);
            float scan=Mathf.Sin(Time.time*2.6f);
            Vector3 target=(_run.Recon ? gate+side*(scan*2f) : _run.Strike+Vector3.up*_surface)
                +Vector3.up*.14f;
            Vector3 pos=gate+side*(1.95f*(_run.Cleared==4?-1:1)+.36f*scan)
                +Vector3.up*(3.35f+.14f*scan);
            _escort.position=pos;
            _escort.rotation=Quaternion.LookRotation((hull+Vector3.up)-pos);
            _run.Advance(Time.deltaTime,true);
            var cue=DroneThreatPresentationCore.Resolve(_run.Charge/1.1f,_run.Guarded && _run.Charge<1.1f,false);
            _beam.enabled=_run.Recon || cue.ShowAimLine;
            _beam.widthMultiplier=_run.Recon ? .055f:cue.LineWidth;
            _beam.SetPosition(0,pos);
            _beam.SetPosition(1,target);
            _pulse.gameObject.SetActive(_run.Guarded && _run.Flight<1);
            _pulse.position=Vector3.Lerp(pos+_escort.forward*.51f,target,_run.Flight);
            _pulse.localScale=Vector3.one*Mathf.Max(.2f,cue.OrbScale);
            _zone.enabled=_run.Guarded;
            if(!_run.Guarded) return;
            _zone.widthMultiplier=_run.Charge>=1.55f ? .18f:.055f;
            for(int i=0;i<24;i++)
            {
                float a=i*Mathf.PI/12;
                _zone.SetPosition(i,target+new Vector3(Mathf.Sin(a),0,Mathf.Cos(a))*1.45f);
            }
        }

        private void OnDisable()
        {
            HideEscort();
            CanalRide.Report(transform,false);
            _aboard=false;
            if(_arch) _arch.enabled=false;
        }
        private void OnDestroy()
        {
            if(_steel) Destroy(_steel);
            if(_hot) Destroy(_hot);
            if(_light) Destroy(_light);
        }
        private void Update()
        {
            bool riding=_vehicle && _vehicle.isActiveAndEnabled && _vehicle.IsRiding;
            CanalRide.Report(transform,riding);
            if(!riding)
            {
                HideEscort();
                _aboard=false;
                if(_arch) _arch.enabled=false;
                return;
            }
            if(_vehicle.RidePaused) { HideEscort(); _run.Advance(0,false); return; }
            if(!_aboard)
            {
                _aboard=true;
                _surface=transform.position.y;
                _run.Begin(transform.position,ringCanalRadius,ringCanalWidth,CanalRide.Trip);
            }
            if(_run.Finished)
            {
                if(_arch && Time.time>=_finishUntil) _arch.enabled=false;
                return;
            }
            Pursuit();
            int prior=_run.Tags;
            bool guarded=_run.Guarded;
            bool started=_run.Started;
            if(_run.Visit(transform.position))
            {
                HideEscort();
                if(guarded) Debug.Log("ZIPTIDE: QUAY "+(_run.Tags>prior?"tag":"evade"));
                Debug.Log("ZIPTIDE: QUAY gate="+_run.Cleared+"/"+QuayRun.Count);
                if(_run.Finished)
                {
                    _best=Mathf.Max(_best,_run.Dodges);
                    _vehicle.CelebrateQuayRun();
                    if(_light) _light.color=_run.Tags==0 ? Color.green : new Color(1,.68f,.12f);
                    Debug.Log("ZIPTIDE: QUAY finish dodges="+_run.Dodges+" best="+_best);
                    _finishUntil=Time.time+1.2f;

                }
                else ShowArch();
            }
            else if(!started && _run.Started) ShowArch();
        }

        // One reusable world-space line. No trigger colliders, camera changes or save writes.
        private void ShowArch()
        {
            if(!_arch)
            {
                var shader=Shader.Find("Universal Render Pipeline/Unlit");
                if(!shader) return;
                var marker=new GameObject("Quay signal");
                marker.transform.SetParent(transform,false);
                _arch=marker.AddComponent<LineRenderer>();
                _arch.useWorldSpace=true;
                _arch.positionCount=17;
                _arch.widthMultiplier=.105f;
                _arch.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
                _light=new Material(shader);
                _arch.sharedMaterial=_light;
            }
            _arch.enabled=true;
            _light.color=_run.Cleared==QuayRun.Count-1 ? new Color(1,.68f,.12f) : Color.cyan;
            Vector3 side=_run.Target.normalized;
            for(int i=0;i<=16;i++)
            {
                float t=Mathf.PI*i/16;
                _arch.SetPosition(i,_run.Target+side*(2.4f*Mathf.Cos(t))
                    +Vector3.up*(_surface+.12f+3.15f*Mathf.Sin(t)));
            }
        }

        private void Rebuild()
        {
            _rects.Clear();
            foreach (var packed in canalRects)
                _rects.Add(new CanalRect(new Vector3(packed.x, 0f, packed.y),
                    new Vector2(packed.z, packed.w)));
        }

        public bool HasChannel => _rects.Count>0 || ringCanalRadius>0;
        public bool ConstrainStep(Vector3 current, ref Vector3 next, float waterY)
        {
            bool valid = Accepts(next);
            if (!valid) next = current;
            next.y = waterY;
            return valid;
        }

        // Recovery permits drift beyond the bank. Full-size hull clearance never does.
        public bool ContainsHullPoint(Vector3 p)
        {
            float radius=Mathf.Sqrt(p.x*p.x+p.z*p.z);
            if(ringCanalRadius>0 && Mathf.Abs(radius-ringCanalRadius)<=ringCanalWidth*.5f)return true;
            for(int i=0;i<_rects.Count;i++)
            {
                var r=_rects[i];
                if(Mathf.Abs(p.x-r.Center.x)<=r.HalfSize.x && Mathf.Abs(p.z-r.Center.y)<=r.HalfSize.y)return true;
            }
            return false;
        }

        public bool Accepts(Vector3 p) => CanalWaterCore.IsNavigable(p,_rects,ringCanalRadius,ringCanalWidth);

        private void FixedUpdate()
        {
            if (_rects.Count == 0 && ringCanalRadius <= 0f) return;

            Vector3 pos = transform.position;
            bool navigable = CanalWaterCore.IsNavigable(pos, _rects, ringCanalRadius, ringCanalWidth);

            if (navigable)
            {
                if (_wasAshore)
                {
                    _wasAshore = false;
                    Debug.Log("ZIPTIDE: SKIFF_WATER state=afloat");
                }
                return;
            }

            if (!_wasAshore)
            {
                _wasAshore = true;
                Debug.Log("ZIPTIDE: SKIFF_WATER state=aground pos=" + pos.ToString("F1"));
            }

            Vector3 push = CanalWaterCore.CorrectionDirection(pos, _rects, ringCanalRadius, ringCanalWidth);
            if (push.sqrMagnitude < 0.0001f) return;
            transform.position = pos + push * (CanalWaterCore.CorrectionSpeed * Time.fixedDeltaTime);
        }
    }
}
