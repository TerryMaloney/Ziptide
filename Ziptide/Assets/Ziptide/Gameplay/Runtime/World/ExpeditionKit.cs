using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit.Interactables;

namespace Ziptide.Gameplay
{
    /// <summary>Dress existing expedition gameplay without duplicating progression or save ownership.</summary>
    public sealed class ExpeditionKit : MonoBehaviour
    {
        static Transform Part(Transform parent,string id,Vector3 local)
        {
            var prefab=Resources.Load<GameObject>("Expedition/"+id);
            if(!prefab) return null;
            var t=Instantiate(prefab,parent,false).transform;
            t.name=id;
            t.localPosition=local;
            return t;
        }
        static Transform Find(Transform root,string id)
        {
            foreach(var t in root.GetComponentsInChildren<Transform>(true))
                if(t.name.StartsWith(id,System.StringComparison.Ordinal)) return t;
            return null;
        }
        static GameObject Point(Transform parent,string id,Vector3 pos)
        {
            var go=new GameObject(id);
            go.transform.SetParent(parent,false);
            go.transform.position=pos;
            return go;
        }
        static void Grip(Transform parent,Vector3 pos)
        {
            var go=Point(parent,"ExpeditionGrip",pos);
            var box=go.AddComponent<BoxCollider>();
            box.size=new Vector3(.36f,.26f,.28f);
            box.isTrigger=true;
            go.AddComponent<ClimbableSurface>().buildHoldVisuals=false;
        }
        static ZiplineRuntime Zip(Transform root,Vector3 board,Vector3 top,Vector3 land)
        {
            var line=Point(root,"ExpeditionZip",board).AddComponent<ZiplineRuntime>();
            line.InitDeck(top,land+Vector3.up*2.4f,board,land);
            return line;
        }
        public static void Wreck(Transform site)
        {
            var marker=Find(site,"Marker_flats_site");
            if(!marker || site.Find("Wreck")) return;
            var wreck=Part(site,"Wreck",Vector3.zero);
            if(!wreck) return;
            wreck.SetPositionAndRotation(marker.position-new Vector3(0,.1f,-3),Quaternion.identity);
            foreach(var id in new[]{"SurveySkiffWreck","Scatter","BurnOffStack/Pipe","BurnOffStack/Collar"})
            {
                var old=site.Find(id);
                if(old) old.gameObject.SetActive(false);
            }
            var stack=site.Find("BurnOffStack");
            if(stack)
            {
                stack.position=Find(wreck,"SOCKET_SmokeOrigin").position-Vector3.up*7;
                foreach(var c in stack.GetComponentsInChildren<Collider>()) c.enabled=false;
            }
            var a=Find(wreck,"SOCKET_Ladder_Bottom").position;
            var b=Find(wreck,"SOCKET_Ladder_Top").position;
            int n=Mathf.Max(1,Mathf.CeilToInt(Vector3.Distance(a,b)/.42f));
            for(int i=0;i<=n;i++) Grip(wreck,Vector3.Lerp(a,b,(float)i/n));
            // Keep the equipped rider clear of the davit through a 20 cm sideways lean.
            Zip(wreck,Find(wreck,"SOCKET_ZipBoard").position + wreck.TransformVector(.55f,.035f,.08f),Find(wreck,"SOCKET_ZipTop").position,
                Find(wreck,"SOCKET_ZipLand").position-Vector3.up)
                .SetOutboardGuide(wreck.TransformPoint(-1.25f,6.8f,4.45f),wreck.TransformPoint(-3.7f,7.08f,4.3f));
        }

        RepairableMachine machine;
        Transform wheel,off,on;
        readonly Transform[] water=new Transform[2];
        readonly Vector3[] full=new Vector3[2];
        readonly Renderer[] glyphs=new Renderer[3];
        readonly AudioClip[] notes=new AudioClip[6];
        AudioSource source;
        MaterialPropertyBlock block;
        int stage,match;
        float elapsed;
        bool running;
        public bool MelodySolved {get;private set;}
        public static bool Fit(RepairableMachine owner)
        {
            if(owner.GetComponent<ExpeditionKit>()) return true;
            var pump=Part(owner.transform,"Pump",Vector3.zero);
            if(!pump) return false;
            owner.gameObject.AddComponent<ExpeditionKit>().Setup(owner,pump);
            return true;
        }
        void Setup(RepairableMachine owner,Transform pump)
        {
            machine=owner;
            wheel=Find(pump,"Pump_Flywheel");
            block=new MaterialPropertyBlock();
            for(int i=0;i<3;i++) glyphs[i]=Find(pump,"Pump_RelaySignature_"+i).GetComponent<Renderer>();
            for(int i=0;i<2;i++)
            {
                water[i]=Find(pump,"Pump_SightWater_"+(i==0?"L":"R"));
                full[i]=water[i].localScale;
            }
            source=pump.gameObject.AddComponent<AudioSource>();
            source.spatialBlend=.75f;
            source.minDistance=2;
            source.playOnAwake=false;
            var bells=Part(pump,"Module_PipeBells",new Vector3(-3,-.1f,-1.65f));
            for(int i=0;i<6;i++)
            {
                int note=i;
                notes[i]=Resources.Load<AudioClip>("UndertowAudio/Pipe"+(i+1));
                var hit=Point(bells,"Strike"+i,Find(bells,"SOCKET_PipeBell_"+i+"_").position);
                hit.AddComponent<SphereCollider>().radius=.17f;
                hit.AddComponent<XRSimpleInteractable>().selectEntered.AddListener(_=>Strike(note));
            }
            var wall=Part(pump,"Module_GlyphWall_4m",new Vector3(4,-.1f,.6f));
            off=Find(wall,"Glyphs_WaterOff");
            on=Find(wall,"Glyphs_WaterOn");
            var col=wall.gameObject.AddComponent<BoxCollider>();
            col.size=new Vector3(4,4,.32f); col.center=Vector3.up*2;
            SetWater(0);
        }
        void Start()
        {
            running=machine.IsRepaired;
            if(running){stage=3;elapsed=2;SetWater(1);Paint(3);}
            else Paint(0);
            if(gameObject.scene.name=="W002_DryCistern") BuildClimb();
        }

        void BuildClimb()
        {
            var wall=Part(transform,"Module_ClimbWall_4x6",new Vector3(8,-.1f,.6f));
            foreach(var t in wall.GetComponentsInChildren<Transform>())
                if(t.name.StartsWith("SOCKET_ClimbGrip_")) Grip(wall,t.position);
            var solid=wall.gameObject.AddComponent<BoxCollider>();
            solid.center=Vector3.up*3;
            solid.size=new Vector3(4,6,.38f);
            var deck=Part(wall,"Module_FloorChannel_4x4",new Vector3(0,6,2));
            var floor=deck.gameObject.AddComponent<BoxCollider>();
            floor.center=Vector3.down*.12f;
            floor.size=new Vector3(4,.24f,4);
            Grip(wall,wall.TransformPoint(0,6.1f,.1f));
            var board=wall.TransformPoint(1,6,.7f);
            Vector3 land=wall.TransformPoint(1,0,-13);
            if(Physics.Raycast(land+Vector3.up*3,Vector3.down,out var hit,8f,~0,QueryTriggerInteraction.Ignore)
                && hit.normal.y>.88f) land=hit.point;
            else
            {
                var pad=Part(wall,"Module_FloorChannel_4x4",new Vector3(1,0,-13));
                var surface=pad.gameObject.AddComponent<BoxCollider>();
                surface.center=Vector3.down*.12f;
                surface.size=floor.size;
            }
            Zip(wall,board,board+new Vector3(0,2.4f,-1.5f),land);
        }
        void SetWater(float fill)
        {
            on.gameObject.SetActive(fill>0);
            off.gameObject.SetActive(fill<=0);
            for(int i=0;i<2;i++)
            {
                var size=full[i];
                size.z*=Mathf.Max(.001f,fill);
                water[i].localScale=size;
            }
        }
        void Paint(int count)
        {
            for(int i=0;i<3;i++)
            {
                block.Clear();
                if(i<count) block.SetColor("_BaseColor",MelodySolved ? new Color(1,.64f,.08f) : new Color(.12f,1,.9f));
                glyphs[i].SetPropertyBlock(block);
            }
        }
        void Play(int i)
        {
            if(notes[i]) source.PlayOneShot(notes[i],AudioMixSettings.Effective(Ziptide.Core.AudioBus.Sfx,.6f));
        }
        public void Strike(int i)
        {
            if(i<0 || i>=6) return;
            Play(i);
            if(stage<3 || MelodySolved) return;
            match=i==match*2 ? match+1 : i==0 ? 1 : 0;
            MelodySolved=match==3;
            Paint(match);
            if(MelodySolved) Debug.Log("ZIPTIDE: CISTERN_MELODY");
        }
        void Update()
        {
            if(!machine || !machine.IsRepaired) return;
            if(!running){ running=true; elapsed=0; }
            wheel.Rotate(Vector3.up,-60*Time.deltaTime,Space.Self);
            if(elapsed>=2) return;
            elapsed+=Time.deltaTime;
            SetWater(Mathf.Clamp01(elapsed*.65f));
            while(stage<3 && elapsed>=(stage==0?0:stage==1?.24f:.66f))
            {
                Play(stage*2);
                Paint(++stage);
            }
        }
    }
}
