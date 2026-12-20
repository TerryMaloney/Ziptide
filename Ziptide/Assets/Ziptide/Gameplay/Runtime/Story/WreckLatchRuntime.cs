using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit.Interactables;
using UnityEngine.XR.Interaction.Toolkit.Interactors;
using Ziptide.Core;

namespace Ziptide.Gameplay
{
    /// <summary>Local salvage latch. Unlocking never grants the item or mutates the mission.</summary>
    public sealed class WreckRelease
    {
        public const float GraceSeconds = 25f;
        public int Contacts { get; private set; }
        public bool Open => Contacts == 3;
        public float NearbySeconds { get; private set; }

        public bool Touch(int index)
        {
            if (index < 0 || index > 1 || (Contacts & (1 << index)) != 0) return false;
            Contacts |= 1 << index;
            return true;
        }

        public void Advance(bool nearby, bool hasLog, float dt)
        {
            if (!nearby || Open) return;
            NearbySeconds += Mathf.Clamp(dt, 0, .25f);
            if (hasLog || NearbySeconds >= GraceSeconds) Contacts = 3;
        }
    }

    /// <summary>One local lock on the existing flats pickup, independent of job order.</summary>
    public sealed class WreckLatchRuntime : MonoBehaviour
    {
        readonly WreckRelease release = new WreckRelease();
        readonly Transform[] pads = new Transform[2];
        readonly LineRenderer[] arcs = new LineRenderer[2];
        XRGrabInteractable grip;
        Transform frame;
        Material amber, teal;
        AudioSource speaker;
        AudioClip tick, chord;
        bool built, released;
        public bool IsOpen => released || !built;
        public int Contacts => release.Contacts;

        /// <summary>Shared salvage call: two separated notes, independent of the ambient track.</summary>
        internal static AudioClip MakeSignal()
        {
            const int rate=22050;
            var samples=new float[rate/2];
            for(int i=0;i<samples.Length;i++)
            {
                float t=(float)i/rate;
                float u=t<.22f?t:t-.22f;
                float f=t<.22f?330f:495f;
                float level=Mathf.Clamp01(u*100)*Mathf.Clamp01((.5f-t)*30)*Mathf.Exp(-12f*u);
                samples[i]=level*(.38f*Mathf.Sin(2*Mathf.PI*f*u)+.09f*Mathf.Sin(4*Mathf.PI*f*u));
            }
            var clip=AudioClip.Create("Salvage pair",samples.Length,1,rate,false);
            clip.SetData(samples,0);
            return clip;
        }

        public void Attach(XRGrabInteractable target)
        {
            if (!target || built) return;
            grip = target;
            var shader = Shader.Find("Universal Render Pipeline/Unlit");
            if (!shader) return; // default pickup remains usable
            amber = new Material(shader) { color = new Color(1f,.52f,.065f) };
            teal = new Material(shader) { color = new Color(.06f,1f,.84f) };
            frame = new GameObject("Wreck / split release").transform;
            frame.SetParent(transform,false);
            // Face the survey marker; local up stays world up.
            frame.localRotation = Quaternion.Euler(0, -112, 0);
            speaker = frame.gameObject.AddComponent<AudioSource>();
            speaker.playOnAwake = false;
            speaker.spatialBlend = 1;
            speaker.minDistance = 1;
            speaker.maxDistance = 8;
            tick = RepairableMachine.BuildStageClip("Latch",260,410,.16f,.04f);
            chord = MakeSignal();
            for (int i=0;i<2;i++)
            {
                int side=i==0?-1:1;
                var pad = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                pad.name = "Latch " + i;
                pads[i] = pad.transform;
                pad.transform.SetParent(frame,false);
                pad.transform.localPosition = new Vector3(side*.34f,-.045f,0);
                pad.transform.localScale = new Vector3(.18f,.18f,.13f);
                pad.GetComponent<MeshRenderer>().sharedMaterial = amber;
                var button = pad.AddComponent<XRSimpleInteractable>();
                if (grip.interactionManager) button.interactionManager = grip.interactionManager;
                int index=i;
                button.selectEntered.AddListener(args => Press(index,args.interactorObject as XRBaseInputInteractor));
                var arc = new GameObject("Interlock " + i).AddComponent<LineRenderer>();
                arcs[i]=arc;
                arc.transform.SetParent(frame,false);
                arc.useWorldSpace=false;
                arc.sharedMaterial=amber;
                arc.widthMultiplier=.024f;
                arc.positionCount=19;
                arc.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
                for (int j=0;j<=18;j++)
                {
                    float a=(j-9)*Mathf.PI/20;
                    arc.SetPosition(j,new Vector3(side*.24f*Mathf.Cos(a),.24f*Mathf.Sin(a),0));
                }
            }
            // Disable only after both paths are ready. Do not change checkpoint ownership.
            built=true;
            grip.enabled=false;
            grip.GetComponent<SphereCollider>().enabled=false;
        }

        void Press(int index, XRBaseInputInteractor hand)
        {
            if (!built || released || !release.Touch(index)) return;
            pads[index].GetComponent<MeshRenderer>().sharedMaterial=teal;
            arcs[index].sharedMaterial=teal;
            if (hand) hand.SendHapticImpulse(.32f,.06f);
            Debug.Log("ZIPTIDE: WRECK_CONTACT index="+index);
            if (release.Open) Unlock("contacts");
            else speaker.PlayOneShot(tick);
        }

        void Unlock(string reason)
        {
            if (released) return;
            released=true;
            grip.GetComponent<SphereCollider>().enabled=true;
            grip.enabled=true;
            speaker.PlayOneShot(chord);
            Debug.Log("ZIPTIDE: WRECK_OPEN reason="+reason);
        }

        void Update()
        {
            if (!built || !grip) return;
            if (released)
            {
                for (int i=0;i<2;i++)
                {
                    pads[i].gameObject.SetActive(false);
                    arcs[i].sharedMaterial=teal;
                    arcs[i].transform.localPosition=Vector3.MoveTowards(arcs[i].transform.localPosition,
                        Vector3.right*(i==0?-.28f:.28f),Time.deltaTime*.65f);
                }
                if (arcs[0].transform.localPosition.x<=-.28f && !speaker.isPlaying) enabled=false;
                return;
            }
            var cam=Camera.main;
            bool near=cam && (cam.transform.position-transform.position).sqrMagnitude<9f;
            if (!cam) { Unlock("no_camera"); return; }
            if (!near) return;
            var profile=SaveSystem.Instance ? SaveSystem.Instance.Profile : null;
            bool log=profile!=null && profile.HasFlag("WAKER_LOG_FLATS");
            release.Advance(true,log,Time.deltaTime);
            if (release.Open) { Unlock(log?"log":"assist"); return; }
            for (int i=0;i<2;i++)
            {
                bool done=(release.Contacts & (1<<i))!=0;
                arcs[i].widthMultiplier=done ? .014f:.025f+.008f*Mathf.Sin(Time.time*4);
                if (done) arcs[i].transform.localPosition=Vector3.right*(i==0?-.07f:.07f);
            }
        }

        void OnDisable()
        {
            if (frame) frame.gameObject.SetActive(false);
            if (built && grip && !released)
            {
                grip.GetComponent<SphereCollider>().enabled=true;
                grip.enabled=true;
                released=true;
            }
        }

        void OnDestroy()
        {
            if (tick) Destroy(tick);
            if (chord) Destroy(chord);
            if (amber) Destroy(amber);
            if (teal) Destroy(teal);
        }
    }
}
