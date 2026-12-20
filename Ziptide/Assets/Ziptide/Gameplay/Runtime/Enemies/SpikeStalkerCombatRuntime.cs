using UnityEngine;

namespace Ziptide.Gameplay
{
    /// <summary>Single sandbox encounter. Owns four reusable visual instances.</summary>
    public sealed class SpikeStalkerCombatRuntime : CreatureBehaviorBase
    {
        public CapsuleCollider body,weak;
        public Transform head,muzzle,upper,lower;
        public GameObject projectile;
        readonly Transform[] pool=new Transform[4];
        readonly float[] expires=new float[4];
        readonly RaycastHit[] hits=new RaycastHit[16];
        Quaternion upperRest,lowerRest;
        float next,aim;
        PlayerStunReceiver receiver;
        public static void Place(Transform marker)
        {
            if(!marker) return;
            var prefab=Resources.Load<GameObject>("Expedition/SpikeStalker_Bot");
            if(!prefab) prefab=Resources.Load<GameObject>("Enemies/SpikeStalker_Bot");
            if(!prefab) return;
            var go=Instantiate(prefab,marker.position+new Vector3(1.7f,-.1f,2.8f),Quaternion.Euler(0,210,0));
            UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(go,marker.gameObject.scene);
            Debug.Log("ZIPTIDE: SPIKE_SPAWN "+go.transform.position);
        }
        protected override void BuildVisuals()
        {
            heat=GetComponent<SpikeStalkerHitReactionRuntime>();
            voice=Emitter(muzzle.gameObject);
            foreach(var node in GetComponentsInChildren<Transform>(true))
                if(node.name=="ANCHOR_AudioVoice"){speaker=Emitter(node.gameObject);break;}
            feet=Emitter(gameObject);
            stepSound=Resources.Load<AudioClip>("Audio/Spike/step");
            windup=Resources.Load<AudioClip>("Audio/Spike/charge");
            shot=Resources.Load<AudioClip>("Audio/Spike/launch");
            impact=Resources.Load<AudioClip>("Audio/Spike/impact");
            motion=GetComponent<Animator>();
            if(motion && (!motion.enabled || !motion.runtimeAnimatorController)) motion=null;
            if(!motion)
            {
                foreach(var bone in GetComponentsInChildren<Transform>(true))
                {
                    int index=bone.name.EndsWith("_R") ? 1 : 0;
                    if(bone.name=="Thigh_L" || bone.name=="Thigh_R")
                    {thighs[index]=bone;hipRest[index]=bone.localRotation;}
                    if(bone.name=="Shin_L" || bone.name=="Shin_R")
                    {shins[index]=bone;kneeRest[index]=bone.localRotation;}
                }
            }
            upperRest=upper.localRotation; lowerRest=lower.localRotation;
            for(int i=0;i<pool.Length;i++)
            {
                pool[i]=Instantiate(projectile,transform).transform;
                pool[i].gameObject.SetActive(false);
            }
            next=Time.time+2;
            if(motion){pose="Idle";motion.Play("Base Layer.Idle",0,0);}
        }
        public float HitScale(Vector3 point)=>weak && weak.enabled &&
            (weak.ClosestPoint(point)-point).sqrMagnitude<.0004f ? 2f : 1f;

        bool Sweep(Vector3 from,Vector3 dir,float distance,out Collider closest)
        {
            closest=null;
            int n=Physics.RaycastNonAlloc(from,dir,hits,distance,~0,QueryTriggerInteraction.Ignore);
            for(int i=0;i<n;i++)
            {
                var h=hits[i];
                if(h.distance>distance || h.collider.transform.IsChildOf(transform)) continue;
                distance=h.distance; closest=h.collider;
            }
            return closest!=null;
        }
        void Contact(Vector3 point)
        {
            if(!receiver) receiver=FindObjectOfType<PlayerStunReceiver>();
            if(!receiver){Debug.LogWarning("ZIPTIDE: SPIKE_NO_RECEIVER");return;}
            receiver.ApplyHit(1,.45f,.65f,point);
            foreach(var node in new[]{UnityEngine.XR.XRNode.LeftHand,UnityEngine.XR.XRNode.RightHand})
                UnityEngine.XR.InputDevices.GetDeviceAtXRNode(node).SendHapticImpulse(0,.32f,.09f);
            Debug.Log("ZIPTIDE: SPIKE_CONTACT damageRequest=1");
        }
        protected override void Tick(float dt,float dist)
        {
            for(int i=0;i<pool.Length;i++)
            {
                var bolt=pool[i];
                if(!bolt.gameObject.activeSelf) continue;
                float step=dt*6;
                if(Time.time>=expires[i]) bolt.gameObject.SetActive(false);
                else if(Sweep(bolt.position,bolt.forward,step,out var hit))
                {
                    if(IsPlayerRig(hit.transform)) Contact(bolt.position);
                    bolt.gameObject.SetActive(false);
                }
                else if(receiver && (receiver.HitPoint-bolt.position).sqrMagnitude<=.09f)
                {
                    Contact(bolt.position);
                    bolt.gameObject.SetActive(false);
                }
                else bolt.position+=bolt.forward*step;
            }
            turning=false;
            Blocked=false;
            var delta=Player ? Player.position-head.position : Vector3.zero;
            if(!Player || dist>detectRange ||
                (Sweep(head.position,delta.normalized,delta.magnitude,out var obstruction) &&
                 !IsPlayerRig(obstruction.transform)))
            {
                Relax(dt);
                Patrol(dt);
                if(motion) Animate(false,dt);
                return;
            }
            if(speaker && motion && Time.time>=alertAfter && pose!="Hit")
            {
                Pose("Alert");
                if(windup) speaker.PlayOneShot(windup,.35f);
                next=Time.time+1.6f;
            }
            alertAfter=Time.time+5;
            if(pose=="Alert" && Time.time-poseStart<.52f){Stride(0,dt); FaceToward(Player.position,dt);return;}
            turning=Vector3.Angle(transform.forward,Vector3.ProjectOnPlane(delta,Vector3.up))>25;
            FaceToward(Player.position,dt);
            // Distance to the tracked head includes height. Stop at horizontal firing range.
            dist=Vector3.ProjectOnPlane(Player.position-transform.position,Vector3.up).magnitude;
            if(dist>5f)
                Step(Player.position,dt,Mathf.Min(speaker && dist>7.5f ? 2.6f : .85f,(dist-5f)/Mathf.Max(dt,.001f)));
            else
                Stride(0,dt);
            aim=Mathf.MoveTowards(aim,1,dt*2);
            if(motion){Animate(true,dt);return;}
            upper.localRotation=upperRest;lower.localRotation=lowerRest;
            upper.rotation=Quaternion.Slerp(Quaternion.identity,
                Quaternion.FromToRotation(muzzle.position-upper.position,Player.position-upper.position),aim*.55f)*upper.rotation;
            lower.rotation=Quaternion.Slerp(Quaternion.identity,
                Quaternion.FromToRotation(muzzle.forward,Player.position-muzzle.position),aim)*lower.rotation;
            Fire();
        }

        void Fire()
        {
            if(!receiver) receiver=FindObjectOfType<PlayerStunReceiver>();
            var d=Player.position-muzzle.position;
            if(aim<1 || (!motion && Time.time<next) || Vector3.Dot(transform.forward,d.normalized)<.7f) return;
            if(Sweep(muzzle.position,d.normalized,d.magnitude,out var cover) && !IsPlayerRig(cover.transform)) return;
            for(int i=0;i<pool.Length;i++)
            {
                if(pool[i].gameObject.activeSelf) continue;
                pool[i].SetParent(null,true);
                pool[i].SetPositionAndRotation(muzzle.position,Quaternion.LookRotation(d));
                expires[i]=Time.time+2f;
                pool[i].gameObject.SetActive(true);
                LaunchCount++;
                flashUntil=Time.time+.085f;
                Tell(1);
                if(shot) voice.PlayOneShot(shot,.72f);
                next=Time.time+2.5f;
                break;
            }
        }
        SpikeStalkerHitReactionRuntime heat;
        AudioSource voice,feet,speaker;
        float alertAfter;
        AudioClip stepSound,windup,shot,impact;
        float footDistance,flashUntil;
        public int Footfalls {get; private set;}
        public float ChargeLevel {get; private set;}

        static AudioSource Emitter(GameObject owner)
        {
            var source=owner.AddComponent<AudioSource>();
            source.playOnAwake=false;
            source.spatialBlend=1;
            source.dopplerLevel=0;
            source.minDistance=2;
            source.maxDistance=14;
            source.rolloffMode=AudioRolloffMode.Linear;
            return source;
        }

        void Tell(float value)
        {
            ChargeLevel=value;
            if(heat) heat.Charge(value);
        }

        Animator motion;
        string pose;
        float poseStart;
        bool fired;
        public int LaunchCount {get; private set;}
        public string CurrentPose=>pose;
        void Pose(string name,float speed=1)
        {
            if(!motion) return;
            motion.speed=speed;
            if(pose==name) return;
            if(pose=="AimAnticipation") voice.Stop();
            if(name=="AimAnticipation" && windup) voice.PlayOneShot(windup,.64f);
            pose=name;
            poseStart=Time.time;
            if(name=="Discharge") fired=false;
            motion.CrossFadeInFixedTime("Base Layer."+name,.055f,0,0);
        }

        public void ImpactPose()
        {
            if(feet && impact) feet.PlayOneShot(impact,.55f);
            flashUntil=0;
            Tell(0);
            if(!motion) return;
            Pose("Hit");
            next=Mathf.Max(next,Time.time+1.1f);
        }

        void Animate(bool visible,float dt)
        {
            float elapsed=Time.time-poseStart;
            if(pose=="Hit" && elapsed<.5f) return;
            if(pose=="Discharge")
            {
                if(elapsed<.3f) return;
                Pose("Settle");return;
            }
            if(pose=="Settle" && elapsed<.6f) return;
            if(visible && Time.time>=next-.5f)
            {
                if(pose!="AimAnticipation"){Pose("AimAnticipation");return;}
                if(elapsed>=.5f && aim>=1)
                {
                    Pose("Discharge");
                    next=Time.time+2.5f;
                }
                return;
            }
            if(speaker && GroundSpeed>1.3f) Pose("Run",GroundSpeed/2.6f);
            else if(GroundSpeed>.01f) Pose("Walk",GroundSpeed/.85f);
            else Pose(turning?"Turn":"Idle");
        }
        bool turning;

        void LateUpdate()
        {
            if(!Runtime || !Runtime.IsActive){Tell(0);return;}
            Tell(Time.time<flashUntil ? 1 : pose=="AimAnticipation" ? Mathf.Clamp01((Time.time-poseStart)*2)*.8f : 0);
            if(!motion || !Player || pose!="Discharge" ||
                fired || Time.time-poseStart<1f/30f) return;
            fired=true;
            var ray=Player.position-head.position;
            if(ray.magnitude>detectRange || (Sweep(head.position,ray.normalized,ray.magnitude,out var wall)
                && !IsPlayerRig(wall.transform))) return;
            Fire();
        }
        int side=1;
        float phase,weight,retry;
        readonly Transform[] thighs=new Transform[2], shins=new Transform[2];
        readonly Quaternion[] hipRest=new Quaternion[2], kneeRest=new Quaternion[2];
        public float GroundSpeed {get; private set;}
        public bool Blocked {get; private set;}

        void Patrol(float dt)
        {
            if(Time.time<retry){Stride(0,dt);return;}
            var goal=Runtime.HomePos+Vector3.right*(side*Mathf.Min(1.65f,leashRadius));
            if((goal-transform.position).sqrMagnitude<.025f)
            {
                side=-side;
                retry=Time.time+.45f;
                Stride(0,dt);
                return;
            }
            turning=Vector3.Angle(transform.forward,goal-transform.position)>25;
            FaceToward(goal,dt);
            if(Vector3.Dot(transform.forward,(goal-transform.position).normalized)<.75f)
            {Stride(0,dt);return;}
            Step(goal,dt,.58f);
            if(Blocked){side=-side;retry=Time.time+.65f;}
        }

        void Step(Vector3 target,float dt,float speed)
        {
            var dir=Vector3.ProjectOnPlane(target-transform.position,Vector3.up).normalized;
            var goal=Leashed(transform.position+dir*(dt*speed));
            var offset=goal-transform.position;
            var center=transform.TransformPoint(body.center);
            var span=Vector3.up*(body.height*.5f-body.radius);
            Blocked=offset.sqrMagnitude<1e-8f ||
                Physics.CapsuleCast(center-span,center+span,body.radius,offset.normalized,
                    offset.magnitude+.03f,~0,QueryTriggerInteraction.Ignore) ||
                !Physics.Raycast(goal+dir*.48f+Vector3.up*.35f,Vector3.down,out var floor,
                    .6f,~0,QueryTriggerInteraction.Ignore) || floor.normal.y<.8f;
            if(!Blocked) transform.position=goal;
            Stride(Blocked ? 0 : offset.magnitude,dt);
        }

        // Temporary mechanical gait only for the original clipless rig. Advance by real travel.
        void Stride(float metres,float dt)
        {
            if(metres<=0) footDistance=0;
            else if(!motion || pose=="Walk" || pose=="Run")
            {
                footDistance+=metres;
                if(footDistance>=.595f)
                {
                    footDistance-=.595f;
                    Footfalls++;
                    if(stepSound) feet.PlayOneShot(stepSound,.48f);
                }
            }
            GroundSpeed=metres/Mathf.Max(.001f,dt);
            phase=(phase+metres*2*Mathf.PI/1.24f)%(2*Mathf.PI);
            weight=Mathf.MoveTowards(weight,metres>0?1:0,dt*7);
            for(int i=0;i<2;i++)
            {
                if(!thighs[i] || !shins[i]) continue;
                float swing=Mathf.Sin(phase+i*Mathf.PI);
                var axis=thighs[i].parent.InverseTransformDirection(transform.right);
                thighs[i].localRotation=Quaternion.AngleAxis(-swing*16*weight,axis)*hipRest[i];
                var kneeAxis=shins[i].parent.InverseTransformDirection(transform.right);
                shins[i].localRotation=Quaternion.AngleAxis(Mathf.Max(0,Mathf.Cos(phase+i*Mathf.PI))*21*weight,kneeAxis)*kneeRest[i];
            }
        }

        void Relax(float dt)
        {
            aim=0;
            if(motion) return;
            upper.localRotation=Quaternion.Slerp(upper.localRotation,upperRest,dt*6);
            lower.localRotation=Quaternion.Slerp(lower.localRotation,lowerRest,dt*6);
        }
        void ClearPool()
        {
            foreach(var b in pool) if(b) b.gameObject.SetActive(false);
            flashUntil=0;
            if(voice) voice.Stop();
            if(feet) feet.Stop();
            Tell(0);
            weight=0;Blocked=false;Stride(0,1);
            aim=0;next=Time.time+1.5f;
        }
        public override void OnStunned(float seconds)
        {
            ClearPool();
            if(!speaker){ImpactPose();return;}
            Pose("Stun");
            if(impact) speaker.PlayOneShot(impact,.5f);
        }
        public void Defeat()
        {
            if(!speaker) return;
            speaker.Stop();
            Pose("Defeat");
            alertAfter=0;
        }
        void OnDisable()=>ClearPool();
        void OnDestroy(){foreach(var b in pool) if(b && !b.parent) Destroy(b.gameObject);}
    }
}
