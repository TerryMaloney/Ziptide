using UnityEngine;

namespace Ziptide.Gameplay
{
    /// <summary>One world-oriented shell spans both scenes. Only TravelCoordinator moves the rig.</summary>
    public class ZiptideGateEffect : MonoBehaviour
    {
        private static readonly Color Teal = new Color(.13f,.83f,.91f);
        private AudioSource _voice;
        private bool _cozy;
        private int _cue;
        private static readonly float[] Beats={.075f,.315f,.735f};
        private static ZiptideGateEffect _active;
        private Material _mat;
        private Mesh _mesh;
        private Camera _eye;
        private float _elapsed, _phase;
        private bool _departure;
        private UnityEngine.XR.Interaction.Toolkit.ActionBasedController[] _controllers;
        private TextMesh _label;
        private const float Lead=1.45f, Release=1.22f;

        public static float PlayDeparture(Vector3 center, string destinationName = null,
            Color destSkyHorizon = default, Color destSkyZenith = default, Vector3? gatePos = null)
        {
            var fx=Open(center,gatePos,true,destSkyHorizon,destSkyZenith);
            if (!fx) return 0;
            if (!string.IsNullOrEmpty(destinationName))
            {
                var label=new GameObject("__Destination");
                label.transform.SetParent(fx.transform,false);
                label.transform.localPosition=new Vector3(0,-1.02f,4.6f);
                fx._label=label.AddComponent<TextMesh>();
                fx._label.text=destinationName.Replace('_',' ').ToUpperInvariant();
                fx._label.fontSize=64;
                fx._label.characterSize=.005f;
                fx._label.anchor=TextAnchor.MiddleCenter;
                fx._label.color=Color.clear;
            }
            Debug.Log("ZIPTIDE: ZIPTIDE_GATE depart dest="+destinationName+" effect=undertow");
            return Lead;
        }

        public static void PlayArrival(Vector3 center, Color skyHorizon=default, Color skyZenith=default)
        {
            Open(center,null,false,skyHorizon,skyZenith);
            Debug.Log("ZIPTIDE: ZIPTIDE_GATE arrive");
        }

        private static ZiptideGateEffect Open(Vector3 center, Vector3? gate, bool departing, Color sea, Color sky)
        {
            if (!_active)
            {
                var shader=Resources.Load<Shader>("Undertow");
                if (!shader || !shader.isSupported)
                {
                    Debug.LogWarning("ZIPTIDE: GATE_FAIL unsupported Undertow");
                    return null;
                }
                var go=new GameObject("__ZiptideFlash");
                DontDestroyOnLoad(go);
                _active=go.AddComponent<ZiptideGateEffect>();
                _active._mat=new Material(shader);
                _active._mesh=MakeShell();
                go.AddComponent<MeshFilter>().sharedMesh=_active._mesh;
                var r=go.AddComponent<MeshRenderer>();
                r.sharedMaterial=_active._mat;
                r.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
                r.receiveShadows=false;
                r.allowOcclusionWhenDynamic=false;
                _active._controllers=Object.FindObjectsOfType<UnityEngine.XR.Interaction.Toolkit.ActionBasedController>();
            }
            var fx=_active;
            fx._eye=Camera.main;
            Vector3 eye=fx._eye ? fx._eye.transform.position : center+Vector3.up*1.5f;
            Vector3 dir=fx._eye ? fx._eye.transform.forward : Vector3.forward;
            if (gate.HasValue)
            {
                var toward=Vector3.ProjectOnPlane(gate.Value-eye,Vector3.up);
                if (Vector3.Dot(toward.normalized,dir)>.6f) dir=Vector3.Slerp(dir,toward.normalized,.55f);
            }
            dir=Vector3.ProjectOnPlane(dir,Vector3.up);
            fx.transform.SetPositionAndRotation(eye, Quaternion.LookRotation(dir.sqrMagnitude>.001f ? dir : Vector3.forward));
            fx._mat.SetColor("_Ocean",sea.a>0 ? Color.Lerp(Teal,sea,.55f) : Teal);
            fx._mat.SetColor("_Sky",sky.a>0 ? sky : new Color(.22f,.29f,.87f));
            fx._elapsed=0;
            fx._departure=departing;
            fx._cozy=Ziptide.Core.ComfortSettings.CurrentPreset==Ziptide.Core.ComfortPreset.Cozy;
            fx._cue=0;
            fx._mat.SetFloat("_Energy",fx._cozy ? .36f : 1f);
            if (fx._label) Destroy(fx._label.gameObject);
            fx.Pose();
            fx.PlayAudio();
            return fx;
        }

        public static Mesh MakeShell()
        {
            const int n=96, rows=48;
            var v=new Vector3[(n+1)*(rows+1)];
            var uv=new Vector2[v.Length];
            var indices=new int[6*n*rows];
            int k=0;
            for(int j=0;j<=rows;j++)
            for(int i=0;i<=n;i++)
            {
                float u=(float)i/n, t=(float)j/rows, a=u*2*Mathf.PI, b=t*Mathf.PI;
                int p=j*(n+1)+i;
                v[p]=6*new Vector3(Mathf.Sin(b)*Mathf.Cos(a),Mathf.Sin(b)*Mathf.Sin(a),Mathf.Cos(b));
                uv[p]=new Vector2(u,t);
                if (i==n || j==rows) continue;
                indices[k++]=p; indices[k++]=p+1; indices[k++]=p+n+1;
                indices[k++]=p+1; indices[k++]=p+n+2; indices[k++]=p+n+1;
            }
            var mesh=new Mesh{name="Undertow | polar field",vertices=v,uv=uv,triangles=indices};
            mesh.UploadMeshData(true);
            return mesh;
        }

        private void LateUpdate()
        {
            if (!_eye) _eye=Camera.main;
            if (_eye) transform.position=_eye.transform.position;
            _elapsed+=Time.unscaledDeltaTime;
            float beat=Mathf.Clamp01(_elapsed/(_departure?Lead:Release));
            float surge=_departure ? Mathf.SmoothStep(.55f,1.8f,beat) : Mathf.SmoothStep(1.6f,.28f,beat);
            _phase+=Mathf.Min(Time.unscaledDeltaTime,.05f)*(_cozy ? .66f : 1.4f*surge);
            Pose();
            if (_elapsed>=(_departure ? 24f : Release)) Destroy(gameObject);
        }

        private void Pose()
        {
            float t=Mathf.Clamp01(_elapsed/(_departure ? Lead : Release));
            float close=_departure ? Mathf.SmoothStep(0,1,(t-.18f)/.76f) : 1-Mathf.SmoothStep(0,1,t/.84f);
            float alpha=_departure ? Mathf.SmoothStep(0,1,t/.46f) : 1-Mathf.SmoothStep(0,1,(t-.18f)/.82f);
            if (_departure && _elapsed>22) alpha*=Mathf.Clamp01((24-_elapsed)*.5f);
            _mat.SetFloat("_Surge",close);
            _mat.SetFloat("_Presence",alpha);
            _mat.SetFloat("_Phase",_phase);
            if (_label) _label.color=new Color(.76f,1,1,Mathf.Clamp01(Mathf.Min(t*6,(.78f-t)*7)));
            _mat.SetVector("_Notes",Signature(_elapsed,_departure));
            int count=_departure ? 3 : 1;
            while (_cue<count && _elapsed>=(_departure ? Beats[_cue] : .048f))
            {
                float at=_departure ? Beats[_cue] : .048f;
                _cue++;
                if (_elapsed-at<.10f && _controllers!=null)
                    foreach(var hand in _controllers)
                        if(hand && hand.isActiveAndEnabled)
                            hand.SendHapticImpulse((_cozy ? .055f:.12f)*(_departure ? .52f+.16f*_cue : .72f),.055f);
            }
        }

        public static Vector4 Signature(float elapsed,bool depart)
        {
            float Pulse(float start)
            {
                float age=elapsed-start;
                return Mathf.SmoothStep(0,1,age/.085f)*(1-Mathf.SmoothStep(0,1,(age-.085f)/.38f));
            }
            return depart ? new Vector4(Pulse(Beats[0]),Pulse(Beats[1]),Pulse(Beats[2]),0)
                          : new Vector4(Pulse(.214f),Pulse(.131f),Pulse(.048f),0);
        }

        private void OnDestroy()
        {
            AudioMixSettings.Changed-=Mix;
            if (_active==this) _active=null;
            if (_mat) Destroy(_mat);
            if (_mesh) Destroy(_mesh);
        }

        private void Mix()
        {
            if (_voice) _voice.volume=AudioMixSettings.Effective(Ziptide.Core.AudioBus.Sfx,_cozy ? .46f : .66f);
        }

        private void PlayAudio()
        {
            if (!_voice)
            {
                _voice=gameObject.AddComponent<AudioSource>();
                _voice.playOnAwake=false;
                _voice.spatialBlend=0;
                AudioMixSettings.Changed+=Mix;
            }
            _voice.Stop();
            _voice.clip=Resources.Load<AudioClip>(_departure ? "UndertowAudio/Call" : "UndertowAudio/Answer");
            Mix();
            if (_voice.clip) _voice.Play();
            else Debug.LogWarning("ZIPTIDE: missing Undertow audio");
        }
    }
}
