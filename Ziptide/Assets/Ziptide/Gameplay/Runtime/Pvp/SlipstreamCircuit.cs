using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit.Interactables;
using Ziptide.Multiplayer;
using System.Collections.Generic;

namespace Ziptide.Gameplay
{
    public sealed class SlipstreamCircuit : MonoBehaviour
    {
        public static ICircuitRoom Room;
        readonly SlipstreamLap lap = new SlipstreamLap();
        public int Completed => lap.Completed;
        public int TargetGate => lap.Next;
        public bool Racing => lap.Running;
        public Vector3 GatePoint(float approach)
        {
            return transform.TransformPoint(SlipstreamLap.Route[lap.Next] -
                SlipstreamLap.Forward(lap.Next)*approach + Vector3.up*1.25f);
        }

        readonly List<Renderer> arches = new List<Renderer>();
        readonly List<Material> materials = new List<Material>();
        Material hull, trim, cyan, gold, slate;
        TextMesh scores, pairing, prompt, split;
        int highlighted = -1;
        Transform rotor, pointer;
        SuitAvatar displaySuit;
        PlayerAvatarRig displayOwner;
        Vector3 previous;
        bool sampled, requested, paired;
        string digits = "";
        float refresh, timeout;
        int published, onlineBest;
        static Vector3 V(float x,float y,float z) => new Vector3(x,y,z);

        Material Paint(Color color, bool glow = false)
        {
            var m = new Material(Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard"));
            m.color = color;
            if (glow) { m.EnableKeyword("_EMISSION"); m.SetColor("_EmissionColor",color*1.6f); }
            materials.Add(m);
            return m;
        }

        Renderer Part(string id, Vector3 p, Vector3 size, Material m, bool solid=false,
                      float yaw=0, PrimitiveType shape=PrimitiveType.Cube)
        {
            var go = GameObject.CreatePrimitive(shape);
            go.name = id;
            go.transform.SetParent(transform,false);
            go.transform.localPosition = p;
            go.transform.localScale = size;
            go.transform.localRotation = Quaternion.Euler(0,yaw,0);
            if (!solid) { var c=go.GetComponent<Collider>(); c.enabled=false; Destroy(c); }
            var r=go.GetComponent<Renderer>();
            r.sharedMaterial=m;
            r.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            return r;
        }

        TextMesh Sign(string text, Vector3 pos, float yaw, float size)
        {
            var t = new GameObject("CircuitLabel").AddComponent<TextMesh>();
            t.transform.SetParent(transform,false);
            t.transform.localPosition=pos;
            t.transform.localRotation=Quaternion.Euler(0,yaw,0);
            t.fontSize=64; t.characterSize=size; t.anchor=TextAnchor.MiddleCenter;
            t.alignment=TextAlignment.Center; t.text=text;
            return t;
        }

        void Start()
        {
            hull=Paint(new Color(.055f,.105f,.16f));
            slate=Paint(new Color(.15f,.24f,.32f));
            trim=Paint(new Color(.45f,.65f,.76f));
            cyan=Paint(new Color(.02f,.78f,.95f),true);
            gold=Paint(new Color(1,.45f,.045f),true);
            Part("Race deck",V(0,-.18f,0),V(34,.36f,34),hull,true);
            for(int i=0;i<4;i++)
            {
                var q=Quaternion.Euler(0,i*90,0);
                if(i!=3) Part("Rail",q*V(0,.55f,16.8f),V(34,1.1f,.32f),slate,true,i*90);
                else foreach(int side in new[]{-1,1})
                    Part("Entry rail",V(-16.8f,.55f,side*9.6f),V(.32f,1.1f,14.8f),slate,true);
                for(int j=-3;j<=3;j++)
                {
                    if(i==3) continue;
                    float h=4+Mathf.Abs(j*7+i*3)%9;
                    Part("Breakwater",q*V(j*5,h/2,19),V(2.6f,h/2,2.6f),slate,false,0,PrimitiveType.Cylinder);
                    Part("Beacon",q*V(j*5,h,19),V(2.7f,.09f,2.7f),cyan,false,0,PrimitiveType.Cylinder);
                }
            }
            // The west edge meets the existing lab. Leave its full entrance unobstructed.
            for(int i=0;i<6;i++)
            {
                var p=V(-29+i*2,0.015f,0);
                foreach(int side in new[]{-1,1})
                    Part("East",p+V(0,0,side*.3f),V(.88f,.015f,.10f),cyan,false,side*45);
            }
            Sign("TIDE-RUNNING  /  TIME TRIAL",V(-28,1.65f,0),90,.009f);
            Sign("TURN RIGHT TO THE CONSOLE",V(-15.7f,1.9f,0),90,.006f);
            Part("Reactor",V(0,3,0),V(6,3,6),slate,true,0,PrimitiveType.Cylinder);
            rotor=new GameObject("Tidal rotor").transform;
            rotor.SetParent(transform,false);
            for(int i=0;i<12;i++)
            {
                var q=Quaternion.Euler(0,i*30,0);
                Part("Fin",q*V(0,5,3.3f),V(.4f,8,.8f),hull,true,i*30);
                Part("Arc",q*V(0,8,4.4f),V(1.9f,.2f,.3f),i%3==0?gold:cyan,false,i*30)
                    .transform.SetParent(rotor,true);
            }
            Part("Core",V(0,7,0),V(3,3,3),cyan,false,0,PrimitiveType.Sphere);
            pointer = new GameObject("Next gate beacon").transform;
            pointer.SetParent(transform,false);
            foreach (int side in new[]{-1,1})
            {
                var arm=Part("Chevron",V(.32f*side,0,0),V(.9f,.13f,.13f),gold);
                arm.transform.localRotation=Quaternion.Euler(0,0,side*42);
                arm.transform.SetParent(pointer,true);
            }
            var route=SlipstreamLap.Route;
            for(int i=0;i<route.Length;i++)
            {
                var p=route[i];
                float yaw=Quaternion.LookRotation(SlipstreamLap.Forward(i)).eulerAngles.y;
                var q=Quaternion.Euler(0,yaw,0);
                foreach(int side in new[]{-1,1})
                {
                    Part("Pylon",p+q*V(side*2.2f,1.65f,0),V(.36f,3.3f,.46f),slate,true,yaw);
                    Part("Edge",p+q*V(side*2.2f,1.65f,-.25f),V(.09f,3.3f,.05f),cyan,false,yaw);
                }
                arches.Add(Part("Gate "+i,p+V(0,3.4f,0),V(4.8f,.22f,.5f),cyan,false,yaw));
                Sign(i==0?"START  /  FINISH":i.ToString("00"),p+q*V(0,3,-.26f),yaw,.013f);
                var d=route[(i+1)%route.Length]-p;
                Part("Guide",p+d*.5f+Vector3.up*.012f,V(.09f,.015f,d.magnitude-.25f),
                    trim,false,Quaternion.LookRotation(d).eulerAngles.y);
            }
            foreach(var p in new[]{V(-8,0,5),V(2,0,12),V(15,0,2),V(-2,0,-12)})
            {
                Part("Baffle",p+Vector3.up*1.1f,V(2,1.1f,2),slate,true,0,PrimitiveType.Cylinder);
                Part("Crown",p+Vector3.up*2.25f,V(2.1f,.065f,2.1f),gold,false,0,PrimitiveType.Cylinder);
            }
            Part("Console",V(-9.4f,1.57f,-2.6f),V(.18f,2.94f,4.6f),slate,true);
            scores=Sign("",V(-9.53f,2.64f,-2.6f),90,.009f);
            pairing=Sign("",V(-9.53f,2,-2.6f),90,.0075f);
            split=Sign("",V(0,0,0),0,.009f);
            prompt=Sign("",V(-13,4,0),0,.01f);
            Sign("WAKE GUILD  /  PAIR HERE  /  OR RUN SOLO\nFace START and follow the amber gates",V(-10,3.55f,-2.6f),90,.009f);
            for(int i=0;i<10;i++)
            {
                int key=i;
                Button(i.ToString(),-4.34f+i%5*.38f,1.52f-i/5*.39f,
                    ()=> { if(!requested && digits.Length<6) digits+=key; });
            }
            Button("HOST",-2.15f,1.52f,()=>Connect(true),.75f);
            Button("JOIN",-1.25f,1.52f,()=>Connect(false),.75f);
            Button("CLEAR",-2.15f,1.13f,()=>{ if(!requested) digits=""; },.75f);
            Button("LEAVE",-1.25f,1.13f,Leave,.75f);
            Button("RESET LAP",-2.6f,.61f,()=>lap.Cancel(),1.55f);
            // Inside the curve, clear of the race and the console. One static suit at a time.
            Part("Suit plinth",V(-7,.075f,2.8f),V(1.65f,.075f,1.65f),slate,true,0,PrimitiveType.Cylinder);
            Part("Suit trim",V(-7,.15f,2.8f),V(1.63f,.012f,1.63f),cyan,false,0,PrimitiveType.Cylinder);
            Sign("SUIT BAY",V(-7,2.4f,2.8f),90,.012f);
            SuitKey("GOLIATH",SuitAvatar.LookGoliath,2.28f);
            SuitKey("APEX",SuitAvatar.LookApex,3.32f);
            Debug.Log("ZIPTIDE: SLIPSTREAM_READY gates="+route.Length);
        }

        void SuitKey(string label,string look,float z)
        {
            var key=Part(label,V(-7.9f,.88f,z),V(.1f,.27f,.82f),hull,true);
            Sign("WEAR "+label,V(-7.96f,.88f,z),90,.0065f);
            key.gameObject.AddComponent<XRSimpleInteractable>().selectEntered.AddListener(_ =>
            {
                var rig=FindFirstObjectByType<PlayerAvatarRig>();
                if (rig && !rig.Wear(look))
                    Debug.LogWarning("ZIPTIDE: SUIT_BIND_PENDING "+look);
                bool hide=displaySuit!=null && displaySuit.lookId==look;
                if(displaySuit!=null) Destroy(displaySuit.gameObject);
                displaySuit=null;
                if(hide) return;
                displaySuit=SuitAvatar.Spawn(look,transform);
                if(displaySuit==null) return;
                displaySuit.transform.localPosition=V(-7,.17f,2.8f);
                displaySuit.transform.localRotation=Quaternion.Euler(0,-90,0);
                displayOwner=rig;
                displaySuit.Tick(0);
                displaySuit.enabled=false;
                Debug.Log("ZIPTIDE: SUIT_PREVIEW "+look);
            });
        }

        void Button(string name,float z,float y,System.Action action,float width=.32f)
        {
            var b=Part(name,V(-9.57f,y,z),V(.1f,.31f,width),hull,true);
            b.gameObject.AddComponent<XRSimpleInteractable>().selectEntered.AddListener(_=>action());
            Sign(name,V(-9.64f,y,z),90,.007f);
        }

        void Connect(bool host)
        {
            if(requested || PvpNetHub.IsOnline || (!host && digits.Length!=6)) return;
            if(host)
            {
                using var random=System.Security.Cryptography.RandomNumberGenerator.Create();
                var bytes=new byte[4];
                random.GetBytes(bytes);
                digits=(System.BitConverter.ToUInt32(bytes,0)%1000000).ToString("D6");
            }
            requested=PvpNetHub.StartOnline("RUN-"+digits+(host?":H":":J"));
            timeout=Time.realtimeSinceStartup+28;
            if(requested) PvpOnlinePresence.Ensure();
        }

        void Leave()
        {
            if(requested || PvpNetHub.IsOnline) PvpNetHub.StopOnline();
            requested=paired=false;
            digits="";
            published=onlineBest=0;
        }

        static string TimeText(int ms) => ms==0 ? "--" : (ms/1000f).ToString("0.000")+"s";
        void Update()
        {
            if(displaySuit && displayOwner) displayOwner.UpdatePack(displaySuit);
            else if(displaySuit) displaySuit.ShowBack(null);
            rotor.Rotate(0,Time.deltaTime*10,0);
            pointer.localPosition=SlipstreamLap.Route[lap.Next]+Vector3.up*(4.75f+.13f*Mathf.Sin(Time.time*3));
            var cam=Camera.main;
            double now=Time.realtimeSinceStartupAsDouble;
            if(cam!=null)
            {
                Vector3 pos=transform.InverseTransformPoint(cam.transform.position);
                var bearing=pointer.localPosition-pos;
                bearing.y=0;
                if (bearing.sqrMagnitude>.01f) pointer.localRotation=Quaternion.LookRotation(bearing);
                int before=lap.Completed;
                if(sampled && lap.Step(previous,pos,now) && lap.Completed!=before)
                {
                    if(paired && Room!=null && Room.Paired && (onlineBest==0 || lap.Last<onlineBest)) onlineBest=lap.Last;
                    var save=SaveSystem.Instance;
                    if(save && save.Profile!=null && !save.Profile.HasFlag("lodge:lap"))
                    {
                        save.Profile.SetFlag("lodge:lap");
                        save.TrySave();
                    }
                    Debug.Log("ZIPTIDE: SLIPSTREAM_LAP ms="+lap.Last);
                }
                previous=pos;
            }
            sampled=cam!=null;
            if(now<refresh) return;
            refresh=(float)now+.12f;
            bool both=requested && Room!=null && Room.Paired;
            if(both!=paired) { lap.Cancel(); paired=both; published=onlineBest=0; }
            if(requested && Room==null && !PvpNetHub.IsOnline &&
                (!PvpNetHub.Status.StartsWith("connecting") && !PvpNetHub.Status.StartsWith("Joining") || now>timeout))
            {
                string reason=PvpNetHub.Status;
                Leave();
                PvpNetHub.Status=reason;
            }
            if(paired && onlineBest!=published && Room.Publish(onlineBest)) published=onlineBest;
            if(highlighted!=lap.Next)
            {
                if(highlighted>=0) arches[highlighted].sharedMaterial=cyan;
                highlighted=lap.Next;
                arches[highlighted].sharedMaterial=gold;
            }
            split.transform.position=GatePoint(0)+Vector3.up*2.58f+Vector3.right*1.45f;
            if(cam!=null) split.transform.rotation=Quaternion.LookRotation(split.transform.position-cam.transform.position);
            split.text=lap.NewBest ? "PERSONAL BEST  "+TimeText(lap.Best) :
                !lap.HasDelta ? "" : lap.DeltaMs==0 ? "EVEN" :
                (lap.DeltaMs<0 ? "AHEAD  " : "BEHIND  ")+TimeText(Mathf.Abs(lap.DeltaMs));
            split.color=lap.NewBest || lap.DeltaMs<=0 ? new Color(.34f,1,.72f) : new Color(1,.74f,.35f);
            string next=lap.Next==0?(lap.Running?"FINISH":"START"):lap.Next.ToString("00");
            prompt.text=lap.Running?"NEXT  "+next+"   /   "+lap.Elapsed(now).ToString("0.0")+"s":"CROSS HERE  TO  01";
            scores.text="TIDE-RUNNING    /    "+(paired?"DUEL":"TIME TRIAL")+"\n"+
                "LAST  "+TimeText(lap.Last)+"     BEST  "+TimeText(lap.Best)+"\n"+
                (paired?"YOU  "+TimeText(onlineBest)+"    PARTNER  "+TimeText(Room.PeerBest):
                "NEXT  "+next+"    /    11 CHECKPOINTS");
            pairing.text=(requested?"ROOM  ":"ENTER  ")+digits.PadRight(6,'_')+"    "+PvpNetHub.Status;
        }
        void OnApplicationPause(bool paused) { if(paused) { sampled=false; lap.Cancel(); } }
        void OnDestroy()
        {
            if(requested) Leave();
            foreach(var m in materials) Destroy(m);
        }
    }
}
