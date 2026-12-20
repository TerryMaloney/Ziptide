using WorkOrders = Ziptide.Content.WorkOrders;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.XR;
using Ziptide.Core;
using Ziptide.Content.Automation;
using Selectable = UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable;

namespace Ziptide.Gameplay
{
    // Saved ownership is separate from tutorial state: free play earns the same rewards.
    public static class FieldRewards
    {
        public const string HarvestSense="ability:harvest_sense";
        public const string FirstDelivery="earned:bloom_delivery";
        public static bool Deliver(PlayerProfile profile)
        {
            if(profile==null || profile.HasFlag(FirstDelivery)) return false;
            profile.SetFlag(FirstDelivery);
            profile.SetFlag(HarvestSense);
            SeedJournal.Record(profile,"glass_reed");
            return true;
        }

        public static bool Ready(PlayerProfile profile,long now)
        {
            if(profile==null || !profile.HasFlag(HarvestSense)) return false;
            foreach(var world in profile.worlds)
                if(world?.plots!=null) foreach(var plot in world.plots)
                    if(plot!=null && !plot.harvested && plot.IsReady(now)) return true;
            return false;
        }
    }

    public static class SeedJournal
    {
        const string Prefix="seed:grown:";
        const string Starter="dew_bulb";
        public static bool Known(PlayerProfile p,string id) => id==Starter || p.HasFlag(Prefix+id);
        public static string Variety(PlayerProfile p, PlotState planted, string selected)
            => planted!=null ? planted.plantId : Known(p,selected) ? selected : Starter;
        public static void Record(PlayerProfile p,string id)
        {
            if (!string.IsNullOrEmpty(id)) p.SetFlag(Prefix+id);
        }
        public static List<string> List(PlayerProfile p)
        {
            var seeds=new List<string>{Starter};
            foreach(var flag in p.flags)
                if(flag!=null && flag.StartsWith(Prefix,System.StringComparison.Ordinal) && flag.Length>Prefix.Length)
                {
                    string id=flag.Substring(Prefix.Length);
                    if(!seeds.Contains(id)) seeds.Add(id);
                }
            return seeds;
        }
    }

    public static class FieldLesson
    {
        public static bool ReachesDepot(BeltLattice grid, BeltCoord? via=null)
        {
            var path=BeltRoute.Trace(grid,0,0);
            if(path.Count==0) return false;
            var end=path[path.Count-1];
            return end.X==5 && end.Z==0 && grid.KindAt(5,0)==CellKind.Sink &&
                (!via.HasValue || path.Contains(via.Value));
        }

        public static int Gap(BeltLattice grid)
        {
            for(int x=1;x<=4;x++)
                if(grid.KindAt(x,0)!=CellKind.Belt || grid.DirAt(x,0)!=BeltDir.East) return x;
            return 0;
        }
    }

    public sealed class WristHold
    {
        public float Progress { get; private set; }
        private bool latched;
        public bool Tick(bool visible, bool pressed, float dt)
        {
            if (!visible || !pressed) { Progress=0; latched=false; return false; }
            if (latched) return false;
            Progress=Mathf.Min(1,Progress+Mathf.Clamp(dt,0,.1f)/.65f);
            return latched=Progress>=1;
        }
    }

    public sealed partial class PlayerMenuRuntime
    {
        readonly WristHold hold=new WristHold();
        float wristGrace,practiceUntil;
        GameObject practice;
        public static bool WristVisible(float palm,float distance,float aim,bool held)
        {
            return distance>=(held?.14f:.19f) && distance<=(held?1.12f:.99f)
                && aim>=(held?.29f:.46f) && palm>=(held?.02f:.32f);
        }
        readonly List<string> rows=new List<string>();
        readonly List<GameObject> lessons=new List<GameObject>();
        readonly List<GameObject> tabs=new List<GameObject>();
        readonly List<Material> kitMaterials=new List<Material>();
        static readonly Color Ink=new Color(.042f,.095f,.137f);
        static readonly Color Teal=new Color(.045f,.32f,.34f);
        static readonly Color Mint=new Color(.45f,1,.79f);
        TextMesh readout, pageInfo, guideText;
        GameObject wrist, badge, guide, prev, next, cycle;
        float noticeUntil;
        string notice;
        Transform fill, arrow;
        GameObject sprout;
        float nextSense;
        PlayerProfile senseOwner;
        Camera view;
        int page, offset, lesson, baseline;
        float refresh, guideRefresh, finishAt;
        bool pressed, suspended;
        BloomWorks station;
        SlipstreamCircuit race;
        int confirmLesson, pendingLesson;
        PlayerProfile pendingOwner;
        float confirmUntil, pendingUntil;
        static bool InLab => UnityEngine.SceneManagement.SceneManager.GetActiveScene().name==ZiptideConstants.SceneSandbox;
        static bool CanVisitLab => ReferenceEquals(RecoveryRuntimeGate.ActiveProfile,RecoveryExposureProfiles.FullDevelopment)
            && RecoveryRuntimeGate.Allows(RecoveryFeatureId.DevWarpBoard)
            && Application.CanStreamedLevelBeLoaded(ZiptideConstants.SceneSandbox);
        PlayerProfile guideOwner;
        WateringCanRuntime can;
        BeltTileItem picked;
        static PlayerProfile Profile => SaveSystem.Instance!=null ? SaveSystem.Instance.Profile : null;

        static TextMesh Caption(Transform parent,string label,Vector3 at,float size)
        {
            var text=new GameObject("Caption").AddComponent<TextMesh>();
            text.transform.SetParent(parent,false);
            text.transform.localPosition=at;
            text.anchor=TextAnchor.MiddleCenter;
            text.alignment=TextAlignment.Center;
            text.fontSize=64;
            text.color=new Color(.87f,.96f,1f);
            size*=.875f;
            text.characterSize=size;
            text.text=label;
            return text;
        }

        Material Shade(Color color)
        {
            foreach(var m in kitMaterials) if(m && m.color==color) return m;
            var shader=Shader.Find("Universal Render Pipeline/Unlit") ?? Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
            var material=new Material(shader){color=color};
            kitMaterials.Add(material);
            return material;
        }

        GameObject Block(Transform parent,string name,Vector3 at,Vector3 size,Color color,bool solid=false)
        {
            var go=GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name=name;
            go.transform.SetParent(parent,false);
            go.transform.localPosition=at;
            go.transform.localScale=size;
            if(!solid) { go.GetComponent<Collider>().enabled=false; StripCollider(go); }
            var r=go.GetComponent<Renderer>();
            r.sharedMaterial=Shade(color);
            r.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            return go;
        }

        GameObject Key(string label,float x,float y,float width,System.Action action)
        {
            var root=new GameObject("Key_"+label);
            root.transform.SetParent(_menuRoot.transform,false);
            root.transform.localPosition=new Vector3(x,y,-.055f);
            var tile=Block(root.transform,label,Vector3.zero,new Vector3(width,.105f,.032f),Ink,true);
            var target=tile.AddComponent<Selectable>();
            var accent=Block(root.transform,"Focus",new Vector3(0,-.044f,-.017f),
                new Vector3(width*.78f,.004f,.002f),Teal).GetComponent<Renderer>();
            var surface=tile.GetComponent<Renderer>();
            var focus=Block(root.transform,"Selection rail",new Vector3(-width*.465f,0,-.017f),
                new Vector3(.006f,.069f,.002f),Teal).GetComponent<Renderer>();
            void PaintKey(bool aimed,bool selected)
            {
                surface.sharedMaterial=Shade(selected ? Teal : aimed ? new Color(.068f,.19f,.24f) : Ink);
                accent.sharedMaterial=focus.sharedMaterial=Shade(selected ? new Color(1,.68f,.19f) : aimed ? Mint : Teal);
                accent.transform.localScale=new Vector3(width*(selected?.94f:aimed?.86f:.68f),.005f,.002f);
            }
            target.hoverEntered.AddListener(_=>PaintKey(true,target.isSelected));
            target.hoverExited.AddListener(_=>PaintKey(false,false));
            target.selectExited.AddListener(_=>PaintKey(target.isHovered,false));
            target.selectEntered.AddListener(_=>PaintKey(true,true));
            target.selectEntered.AddListener(_=>{if(_open && root.activeInHierarchy) action();});
            Caption(root.transform,label,new Vector3(0,0,-.02f),.0054f);
            return root;
        }

        // Small geometric pictograms: crate, sprout, belt, question mark. No emoji font required.
        void Icon(Transform parent,int kind)
        {
            void Stroke(float x,float y,float w,float h,float angle=0)
            {
                var g=Block(parent,"Glyph",new Vector3(x,y,-.022f),new Vector3(w,h,.003f),Mint);
                g.transform.localRotation=Quaternion.Euler(0,0,angle);
            }
            if(kind==0) { Stroke(0,0,.055f,.04f); Stroke(0,.025f,.065f,.007f); }
            if(kind==1) { Stroke(0,-.01f,.006f,.04f); Stroke(-.014f,.008f,.036f,.014f,-35); Stroke(.014f,.016f,.036f,.014f,35); }
            if(kind==2) { Stroke(0,-.016f,.068f,.008f); Stroke(-.018f,.005f,.024f,.024f); Stroke(.015f,.005f,.024f,.024f); }
            if(kind==4)
            {
                Stroke(-.025f,0,.006f,.056f);
                for(int x=0;x<4;x++) for(int y=0;y<3;y++)
                    if((x+y)%2==0) Stroke(-.016f+x*.012f,.022f-y*.012f,.012f,.012f);
            }
            if(kind==3) Caption(parent,"?",new Vector3(0,0,-.023f),.012f).color=Mint;
        }

        GameObject specTile, needTile;
        string shownOrder;
        PlayerProfile orderOwner;
        void Decide(bool need)
        {
            if(!ReferenceEquals(Profile,orderOwner) || !WorkOrders.Close(Profile,shownOrder,need)) return;
            SaveSystem.Instance.Save();
            shownOrder=null;
            ShowPage(0);
        }

        GameObject runnerKey, jetKey, jetPreview, meter;
        Transform timeBar, heatBar;
        TextMesh meterLabel;
        DashLocomotion meterOwner;
        bool warned;
        Material meterReady, meterWarn, meterLock;

        void TickMeter()
        {
            if(!meterOwner) meterOwner=GetComponent<DashLocomotion>();
            var loan=meterOwner?.Loan;
            double now=Time.timeAsDouble;
            if(!meterOwner || !meterOwner.enabled || _open || loan.Seconds(now)==0)
            {
                if(meter && meter.activeSelf) meter.SetActive(false);
                warned=false;
                return;
            }
            if(!meter)
            {
                meterReady=Shade(Mint);
                meterWarn=Shade(new Color(1,.42f,.08f));
                meterLock=Shade(new Color(.5f,.71f,1));
                meter=new GameObject("Field reserve");
                meter.transform.SetParent(view.transform,false);
                meter.transform.localPosition=new Vector3(.19f,-.245f,.78f);
                Block(meter.transform,"Backing",Vector3.zero,new Vector3(.165f,.052f,.003f),Ink);
                timeBar=Block(meter.transform,"Time",Vector3.zero,Vector3.one,Mint).transform;
                heatBar=Block(meter.transform,"Cool reserve",Vector3.zero,Vector3.one,Mint).transform;
                meterLabel=Caption(meter.transform,"",new Vector3(0,.012f,-.004f),.0034f);
            }
            if(!meter.activeSelf) meter.SetActive(true);
            var timer=loan.TimeMeter(now);
            var reserve=loan.Jet.Meter;
            bool jet=loan.Active(now)=="jet_kit";
            bool alarm=jet && (reserve.Warning || reserve.Locked);
            if(alarm && !warned)
                InputDevices.GetDeviceAtXRNode(XRNode.RightHand).SendHapticImpulse(0,.34f,.12f);
            warned=alarm;
            string label=timer.Locked ? "CHARGE" : !jet ? ">> RUN" :
                reserve.Locked ? "COOL" : reserve.Warning ? "! HOT" :
                loan.Jet.Burning ? "^^ LIFT" : "JET";
            if(meterLabel.text!=label) meterLabel.text=label;
            Bar(timeBar,timer,-.002f);
            if(heatBar.gameObject.activeSelf!=jet) heatBar.gameObject.SetActive(jet);
            if(jet) Bar(heatBar,reserve,-.016f);
        }

        void Bar(Transform bar,Ziptide.Multiplayer.Augments.AbilityMeter data,float y)
        {
            float width=.148f*data.Available;
            bar.localScale=new Vector3(width,.008f,.002f);
            bar.localPosition=new Vector3((width-.148f)*.5f,y,-.003f);
            var mat=data.Locked ? meterLock : data.Warning ? meterWarn : meterReady;
            var renderer=bar.GetComponent<Renderer>();
            if(renderer.sharedMaterial!=mat) renderer.sharedMaterial=mat;
        }
        void ClearLoan(UnityEngine.SceneManagement.Scene oldScene, UnityEngine.SceneManagement.Scene newScene)
            => GetComponent<DashLocomotion>()?.Loan.Clear();

        void Borrow(string id)
        {
            var dash=GetComponent<DashLocomotion>();
            if(!dash || !_suspended.Contains(dash) || TravelCoordinator.IsTravelling ||
                !Ziptide.Multiplayer.Augments.FieldLoan.Supported(UnityEngine.SceneManagement.SceneManager.GetActiveScene().name)) return;
            var def=ItemFactory.FindDefinition(id) as Ziptide.Content.AugmentDefinition;
            if(!def || !dash.Loan.Start(def.effectId,def.magnitude,def.durationSeconds,def.cooldownSeconds,Time.timeAsDouble)) return;
            Debug.Log("ZIPTIDE: FIELD_LOAN id="+def.effectId);
            CloseMenu("field_loan");
        }

        void BuildFieldKit()
        {
            if(CanVisitLab && Application.identifier=="com.terrymaloney.ziptest")
                practice=Key("Cinder QA",0,-.122f,.31f,PracticeCinder);
            var pack=Resources.Load<GameObject>(PlayerAvatarRig.PackPath);
            if(pack)
            {
                jetPreview=Instantiate(pack,_menuRoot.transform,false);
                jetPreview.transform.localPosition=new Vector3(.29f,-.115f,-.08f);
                jetPreview.transform.localRotation=Quaternion.Euler(0,25,0);
                jetPreview.transform.localScale=Vector3.one*.24f;
                jetPreview.SetActive(false);
            }
            runnerKey=Key(">> Run  L3",-.268f,-.119f,.29f,()=>Borrow("augment_current_runner"));
            jetKey=Key("^^ Jet  A",.268f,-.119f,.29f,()=>Borrow("augment_jet_kit"));
            string[] labels={"Cargo","Garden","Factory","RILL","Play"};
            int count=PlayEnabled ? 5 : 4;
            if(PlayEnabled) BuildPlay();
            for(int i=0;i<count;i++)
            {
                int id=i;
                var key=Key(labels[i],(i-(count-1)*.5f)*(.99f/count),.229f,.94f/count,()=>ShowPage(id));
                key.transform.Find("Caption").localPosition+=Vector3.right*.032f;
                var glyph=new GameObject("Icon").transform;
                glyph.SetParent(key.transform,false);
                glyph.localPosition=Vector3.left*.069f;
                Icon(glyph,i==4?4:i);
                tabs.Add(key);
            }
            readout=Caption(_menuRoot.transform,"",new Vector3(0,.035f,-.04f),.0059f);
            pageInfo=Caption(_menuRoot.transform,"",new Vector3(0,-.139f,-.04f),.0049f);
            pageInfo.color=Mint;
            cycle=Key("Seed >",.419f,-.124f,.165f,()=>{
                var bloom=FindFirstObjectByType<BloomWorks>();
                offset=0;
                notice=bloom && bloom.Planter && bloom.Planter.CycleSeed(Profile)
                    ? "Seed changed at BloomWorks" : "Need empty soil and another variety";
                noticeUntil=Time.unscaledTime+3;
                RefreshPage();
            });
            specTile=Key("To spec",-.17f,-.012f,.27f,()=>Decide(false));
            needTile=Key("To need",.17f,-.012f,.27f,()=>Decide(true));
            prev=Key("<",-.45f,0,.098f,()=>{offset-=4;RefreshPage();});
            next=Key(">",.45f,0,.098f,()=>{offset+=4;RefreshPage();});
            for(int i=1;i<=3;i++)
            {
                int id=i;
                var button=Key(i==1?"Grow":i==2?"Build":"Race",(i-2)*.25f,-.012f,.23f,()=>Teach(id));
                button.transform.Find("Caption").localPosition+=Vector3.right*.035f;
                var glyph=new GameObject("Icon").transform;
                glyph.SetParent(button.transform,false);
                glyph.localPosition=Vector3.left*.08f;
                Icon(glyph,i==3?4:i);
                lessons.Add(button);
            }
            lessons.Add(Key("Stop",.452f,-.012f,.123f,()=>{StopLesson();ShowPage(3);}));
        }

        void ShowPage(int id)
        {
            practiceUntil=0; page=id; armed=-1; menuOwner=Profile; offset=0; noticeUntil=0; confirmLesson=0;
            for(int i=0;i<tabs.Count;i++)
                tabs[i].transform.GetChild(0).GetComponent<Renderer>().sharedMaterial=Shade(i==page?Teal:Ink);
            RefreshPage();
        }

        void RefreshPage()
        {
            refresh=Time.unscaledTime+.5f;
            var p=Profile;
            var dash=GetComponent<DashLocomotion>();
            bool powers=page==0 && dash && Ziptide.Multiplayer.Augments.FieldLoan.Supported(UnityEngine.SceneManagement.SceneManager.GetActiveScene().name);
            if(jetPreview) jetPreview.SetActive(powers && dash.Loan.Active(Time.timeAsDouble)=="jet_kit");
            if(jetPreview && jetPreview.activeSelf) JetPackView.Apply(jetPreview,dash.Loan.Jet);
            if(!powers) runnerKey.SetActive(false);
            if(!powers) jetKey.SetActive(false);
            bool help=page==3;
            if(practice) practice.SetActive(help && InLab && CanVisitLab && lesson==0 && !TravelCoordinator.IsTravelling);
            orderOwner=p;
            shownOrder=help ? WorkOrders.Next(p) : null;
            bool choosing=shownOrder!=null;
            specTile.SetActive(choosing);
            needTile.SetActive(choosing);
            cycle.SetActive(page==1 && UnityEngine.SceneManagement.SceneManager.GetActiveScene().name==ZiptideConstants.SceneSandbox);
            for(int i=0;i<lessons.Count;i++) lessons[i].SetActive(help && !choosing && (i<3 || lesson!=0));
            foreach(var activity in activities) if(activity) activity.SetActive(page==4);
            readout.gameObject.SetActive(page!=4);
            if(page==4)
            {
                prev.SetActive(false); next.SetActive(false);
                PaintPlay();
                return;
            }
            readout.transform.localPosition=new Vector3(0,help ? .105f : powers ? .052f : .025f,-.04f);
            rows.Clear();
            if(choosing) rows.Add(WorkOrders.Advice(shownOrder));
            else if(help) rows.Add(InLab ? "RILL   /   Show me" : NextAction(p));
            else if(p==null) rows.Add("Waiting for profile");
            else if(page==0)
            {
                foreach(var r in p.resources)
                    if(r!=null && r.amount>0) rows.Add(NameOf(r.id)+"    "+r.amount.ToString("0.##"));
                if(WorkOrders.Next(p)!=null) rows.Insert(0,"Repair done   /   Ask RILL");
                rows.Add("Lodge   /   Spec "+WorkOrders.Count(p,false)+"   Need "+WorkOrders.Count(p,true));
                rows.Add("Patternwrite   /   "+WorkOrders.PatternLabel(p));
                var world=Ziptide.Content.FoundryCatalog.Current.ForScene(UnityEngine.SceneManagement.SceneManager.GetActiveScene().name);
                if(world!=null)
                {
                    rows.Add(world.id=="W002" ? "Cinder   /   Dry Cistern" : world.name);
                    var catalog=Ziptide.Content.FoundryCatalog.Current;
                    var people=System.Array.Find(catalog.peoples,x=>x.id==world.peopleId);
                    rows.Add(people.name+"   /   "+world.verb);
                }
                foreach(var dispatch in Ziptide.Content.LodgeDispatch.Published)
                    if(dispatch.Visible(p)) rows.Add(dispatch.Caption);
            }
            else if(page==1)
            {
                long now=System.DateTimeOffset.UtcNow.ToUnixTimeSeconds();
                foreach(var world in p.worlds)
                    if(world?.plots!=null) foreach(var plot in world.plots)
                        if(plot!=null && !plot.harvested)
                            rows.Add(NameOf(plot.plantId)+"   "+(plot.IsReady(now)?"READY":
                                Mathf.FloorToInt((float)plot.GrowthProgress(now)*100)+"%")+"   "+NameOf(world.worldId));
                if(rows.Count==0) rows.Add("No crops growing");
                if(p.HasFlag(FieldRewards.HarvestSense)) rows.Add("Harvest Sense   /   Sprout = ready");
                foreach(var id in SeedJournal.List(p)) rows.Add("Seed   /   "+NameOf(id));
            }
            else
            {
                int machines=0, edits=0;
                foreach(var world in p.worlds)
                {
                    if(world==null) continue;
                    machines+=(world.factory?.Count??0)+(world.mines?.Count??0);
                    if(world.beltFloors!=null) foreach(var f in world.beltFloors) edits+=f?.placed?.Count??0;
                }
                rows.Add("Machines   "+machines);
                rows.Add("Tiles placed   "+edits);
                rows.Add("Pods pending   "+BloomDelivery.Pending(p));
                rows.Add("Local lines   "+BeltFloorRuntime.Active.Count);
            }
            if(Time.unscaledTime<noticeUntil) rows[0]=notice;
            offset=Mathf.Clamp(offset,0,(rows.Count-1)/4*4);
            prev.SetActive(offset>0); next.SetActive(offset+4<rows.Count);
            readout.text=string.Join("\n",rows.GetRange(offset,Mathf.Min(4,rows.Count-offset)));
            pageInfo.text=SaveSystem.Instance && SaveSystem.Instance.Practice ? "TEST SAVE  /  Restart to leave" : choosing ? NameOf(shownOrder.Split('/')[0])+"  /  Both pay equally" : help?(InLab ? "Choose a guide" : "Lessons in Sandbox Test Lab"):
                (rows.Count>4?(offset/4+1)+" / "+((rows.Count+3)/4)+"    ":"")+"Y  CLOSE";
            if(powers)
            {
                var now=Time.timeAsDouble;
                int left=dash.Loan.Seconds(now);
                var active=dash.Loan.Active(now);
                bool onFoot=_suspended.Contains(dash) && !ClimbCoordinator.Holding && !ZiplineRuntime.Riding;
                pageInfo.text=!onFoot ? "On foot only" : left==0 ? "Hold" : (active=="jet_kit" ? "Jet " : active!=null ? "Run " : "Wait ")+left+"s";
                runnerKey.SetActive(left==0 && onFoot);
                jetKey.SetActive(left==0 && onFoot);
            }
        }

        static string NameOf(string id)
        {
            var name=(id??"").Replace('_',' ');
            return name.Length>16 ? name.Substring(0,15)+"." : name;
        }

        public void AttachRillHelp(Transform orb)
        {
            if(badge) Destroy(badge);
            badge=Block(orb,"Ask RILL",new Vector3(0,-1.03f,0),new Vector3(.9f,.9f,.35f),Teal,true);
            Caption(badge.transform,"?",new Vector3(0,0,-.6f),.14f);
            badge.AddComponent<Selectable>().selectEntered.AddListener(_=>{
                if(!isActiveAndEnabled || _open || TravelCoordinator.IsTravelling) return;
                OpenMenu();
                if(!_open) return;
                ShowPage(3);
                // A deliberate selection on the orb is stronger evidence than passive gaze.
                // Do not grant this for a wrist-menu shortcut or an unrelated tutorial beat.
                var observer = Tutorial.FirstHourObservationAdapter.Instance;
                if (observer && observer.IsTracking &&
                    observer.ActiveBeatId == Tutorial.FirstHourObservationAdapter.LookBeatId &&
                    FirstHourDirector.Instance)
                    FirstHourDirector.Instance.Accept(Tutorial.FirstHourObservationAdapter.LookSignalId);
            });
        }

        void TickFieldKit()
        {
            if(!view) view=GetComponentInChildren<Camera>();

            if(!view || !Application.isFocused || suspended || TravelCoordinator.IsTravelling || UnityEngine.SceneManagement.SceneManager.GetActiveScene().name==ZiptideConstants.SceneBoot)
            {
                if(meter) meter.SetActive(false);
                HideWrist();
                if(guide) guide.SetActive(false);
                if(badge) badge.SetActive(false);
                return;
            }
            TickMeter();
            if(pendingLesson!=0)
            {
                if(Time.unscaledTime>=pendingUntil || !ReferenceEquals(Profile,pendingOwner))
                    ClearPending();
                else if(InLab && Time.unscaledTime>=guideRefresh)
                {
                    guideRefresh=Time.unscaledTime+.25f;
                    int id=pendingLesson;
                    if(Ready(id)) { ClearPending(); BeginLesson(id); }
                }
            }
            if(badge)
            {
                badge.SetActive(!_open);
                badge.transform.rotation=Quaternion.LookRotation(badge.transform.position-view.transform.position);
            }
            if(_open)
            {
                if(guide) guide.SetActive(false);
                if(Time.unscaledTime>=refresh) RefreshPage();
                return;
            }
            TickWrist();
            if(lesson!=0 && !_open) TickLesson();
        }

        void TickWrist()
        {
            var device=InputDevices.GetDeviceAtXRNode(XRNode.RightHand);
            if(!device.isValid || !device.TryGetFeatureValue(CommonUsages.isTracked,out bool tracked) || !tracked ||
               !device.TryGetFeatureValue(CommonUsages.devicePosition,out Vector3 pos) ||
               !device.TryGetFeatureValue(CommonUsages.deviceRotation,out Quaternion rot))
            { HideWrist(); return; }
            var head=InputDevices.GetDeviceAtXRNode(XRNode.Head);
            if(!head.TryGetFeatureValue(CommonUsages.devicePosition,out Vector3 eyes) ||
                !head.TryGetFeatureValue(CommonUsages.deviceRotation,out Quaternion gaze))
            { HideWrist(); return; }
            var localToWorld=view.transform.rotation*Quaternion.Inverse(gaze);
            var delta=localToWorld*(pos-eyes);
            var grip=localToWorld*rot;
            // Compare in tracking space transformed to the actual viewing frame.
            var normal=grip*Vector3.left;
            float palm=Mathf.Max(Vector3.Dot(normal,Vector3.up),
                Vector3.Dot(normal,-delta.normalized)*.85f);
            bool showing=wrist && wrist.activeSelf;
            if(WristVisible(palm,delta.magnitude,Vector3.Dot(delta.normalized,view.transform.forward),showing))
                wristGrace=Time.unscaledTime+.18f;
            else if(!showing || Time.unscaledTime>wristGrace){ HideWrist(); return; }
            if(!wrist)
            {
                wrist=Block(transform,"Hold HUD",Vector3.zero,new Vector3(.178f,.089f,.016f),Ink,true);
                var title=Caption(wrist.transform,"HOLD",new Vector3(0,.06f,-.57f),.065f);
                title.transform.localScale=new Vector3(.52f,1,1);
                title.color=Mint;
                Block(wrist.transform,"Rail",new Vector3(-.47f,0,-.54f),new Vector3(.024f,.82f,.08f),Teal);
                fill=Block(wrist.transform,"Hold progress",new Vector3(0,-.37f,-.6f),new Vector3(.01f,.09f,.04f),Mint).transform;
                sprout=new GameObject("Harvest Sense");
                sprout.transform.SetParent(wrist.transform,false);
                sprout.transform.localPosition=new Vector3(.69f,0,0);
                Block(sprout.transform,"Stem",Vector3.zero,new Vector3(.035f,.52f,.18f),Mint);
                for(int side=-1;side<=1;side+=2)
                    Block(sprout.transform,"Leaf",new Vector3(side*.078f,.16f,0),
                        new Vector3(.18f,.15f,.24f),Mint).transform.localRotation=Quaternion.Euler(0,0,side*30);
                sprout.SetActive(false);
                var key=wrist.AddComponent<Selectable>();
                key.selectEntered.AddListener(_=>pressed=true);
                key.selectExited.AddListener(_=>pressed=false);
            }
            if(!showing) wrist.SetActive(true);
            if(Time.unscaledTime>=nextSense || !ReferenceEquals(Profile,senseOwner))
            {
                senseOwner=Profile;
                nextSense=Time.unscaledTime+1;
                sprout.SetActive(FieldRewards.Ready(senseOwner,System.DateTimeOffset.UtcNow.ToUnixTimeSeconds()));
            }
            var at=view.transform.position+delta-grip*Vector3.forward*.105f+Vector3.up*.065f;
            var toPanel=at-view.transform.position;
            if(toPanel.sqrMagnitude<.01f){HideWrist();return;}
            var face=Quaternion.LookRotation(toPanel,Mathf.Abs(toPanel.normalized.y)>.96f ? view.transform.up : Vector3.up);
            float k=showing ? 1-Mathf.Exp(-24*Time.unscaledDeltaTime) : 1;
            wrist.transform.SetPositionAndRotation(Vector3.Lerp(wrist.transform.position,at,k),
                Quaternion.Slerp(wrist.transform.rotation,face,k));
            bool open=hold.Tick(true,pressed,Time.unscaledDeltaTime);
            fill.localScale=new Vector3(.02f+.89f*hold.Progress,.09f,.04f);
            if(open)
            {
                device.SendHapticImpulse(0,.35f,.055f);
                OpenMenu();
            }
        }

        void HideWrist()
        {
            pressed=false;
            hold.Tick(false,false,0);
            if(wrist && wrist.activeSelf) wrist.SetActive(false);
        }

        void ClearPending()
        {
            pendingLesson=0;
            pendingOwner=null;
        }

        bool Ready(int id)
        {
            if (!InLab || Profile==null) return false;
            if(id==4)
            {
                tableGuide=FindFirstObjectByType<ConquestTableRuntime>();
                return tableGuide!=null;
            }
            if (id==3)
            {
                race=FindFirstObjectByType<SlipstreamCircuit>();
                return race!=null;
            }
            station=FindFirstObjectByType<BloomWorks>();
            return station && station.Line && station.Line.Lattice!=null;
        }

        static string NextAction(PlayerProfile p)
        {
            if(p==null) return "RILL   /   Show me";
            var scene=UnityEngine.SceneManagement.SceneManager.GetActiveScene().name;
            if(scene=="W000_DriftIn" && !p.HasFlag(ZiptideFlags.ARTIFACT_HALF_A))
                {
                var launch=UnityEngine.Object.FindFirstObjectByType<ShipCastOffRuntime>();
                return launch && launch.ReadyToLaunch ? "Ship  /  PUNCH IT for orbital salvage" : "Repair the ship coupler";
            }
            if(scene==ZiptideConstants.SceneToxicCity || scene==ZiptideConstants.SceneW002)
            {
                var director=UnityEngine.Object.FindFirstObjectByType<JobDirector>();
                var job=director ? director.Runtime : null;
                if(job!=null && !job.IsComplete && !string.IsNullOrWhiteSpace(job.StepText))
                    return job.StepText;
            }
            if(scene==ZiptideConstants.SceneW002) return p.HasFlag(ZiptideFlags.W002_COMPLETE) ?
                "Basin read  /  Return to ship" : "Blue gallery  >  Valve  >  Pump  >  Basin";
            if(!p.HasFlag(ZiptideFlags.ARTIFACT_HALF_A)) return "Flight lane  /  Take the glint in the debris";
            if(scene!=ZiptideConstants.SceneToxicCity) return "Dock in Toxic City  /  Find the gold arch";
            if(!p.HasFlag(ZiptideFlags.ARTIFACT_HALF_B)) return "Flats wreck  /  Take the glowing half";
            if(!p.HasFlag("toxiccity_complete")) return "Finish city contract  /  Report at berth";
            if(!p.HasFlag(ZiptideFlags.ARTIFACT_JOINED)) return "One half in each hand  /  Bring together";
            if(!p.HasFlag(ZiptideFlags.KEY_SEATED)) return "Place key in ring beside PUNCH IT";
            return "PUNCH IT  /  Fly to Dry Cistern";
        }

        void PracticeCinder()
        {
            if(!InLab || !CanVisitLab || lesson!=0 || !SaveSystem.Instance ||
               Application.identifier!="com.terrymaloney.ziptest" || TravelCoordinator.IsTravelling ||
               !Application.CanStreamedLevelBeLoaded(ZiptideConstants.SceneW002)) return;
            if(Time.unscaledTime>=practiceUntil){
                notice="Tap again: test save until restart";
                noticeUntil=practiceUntil=Time.unscaledTime+5;
                RefreshPage();
                return;
            }
            if(!SaveSystem.Instance.BeginCinderPractice()) return;
            CloseMenu("cinder_qa");
            TravelCoordinator.TravelTo(ZiptideConstants.SceneW002);
        }

        void Teach(int id)
        {
            if(TravelCoordinator.IsTravelling) return;
            if(TripBlocked())
            {
                notice="Finish mission or leave room first";
                noticeUntil=Time.unscaledTime+3;
                RefreshPage();
                return;
            }
            if(Ready(id)) { ClearPending(); BeginLesson(id); return; }
            if(!InLab && CanVisitLab && Profile!=null)
            {
                if(confirmLesson==id && Time.unscaledTime<confirmUntil)
                {
                    StopLesson();
                    pendingLesson=id;
                    pendingOwner=Profile;
                    pendingUntil=Time.unscaledTime+90;
                    CloseMenu("rill_trip");
                    FlightSignals.DockRequested?.Invoke();
                    TravelCoordinator.TravelTo(ZiptideConstants.SceneSandbox);
                    return;
                }
                confirmLesson=id;
                confirmUntil=Time.unscaledTime+5;
                notice="Tap again to travel to Sandbox";
            }
            else notice=InLab ? "Lesson unavailable here" : "Needs the full Sandbox build";
            noticeUntil=Time.unscaledTime+5;
            RefreshPage();
        }

        void BeginLesson(int id)
        {
            StopLesson();
            guideOwner=Profile;
            lesson=id;
            baseline=id==4 ? 0 : id==3 ? race.Completed : id==1 ? station.Delivered : station.Line.ManualPlacements;
            can=FindFirstObjectByType<WateringCanRuntime>();
            if(!guide)
            {
                guide=new GameObject("RILL Guide");
                guide.transform.SetParent(transform,false);
                arrow=new GameObject("Pointer").transform;
                arrow.SetParent(guide.transform,false);
                for(int side=-1;side<=1;side+=2)
                    Block(arrow,"Wing",new Vector3(.048f*side,0,0),new Vector3(.145f,.028f,.022f),Mint)
                        .transform.localRotation=Quaternion.Euler(0,0,side*43);
                guideText=Caption(guide.transform,"",Vector3.zero,.006f);
                guideText.color=Mint;
            }
            if (_open) CloseMenu("rill_guide");
            Debug.Log("ZIPTIDE: FIELD_LESSON start="+id);
        }

        Vector3 waypoint;
        string hint, shownHint;
        void Aim(Vector3 target,string message)
        {
            waypoint=target;
            hint=message;
        }

        void TickLesson()
        {
            if((lesson==4 ? !tableGuide : lesson==3 ? !race : !station || !station.Line) || !ReferenceEquals(Profile,guideOwner) ||
                (finishAt>0 && Time.unscaledTime>=finishAt)) { StopLesson(); return; }
            guide.SetActive(true);
            if(Time.unscaledTime>=guideRefresh && finishAt==0)
            {
                guideRefresh=Time.unscaledTime+.15f;
                ChooseStep();
            }
            var eye=view.transform;
            var dir=waypoint-eye.position;
            float depth=Vector3.Dot(dir,eye.forward);
            float side=Vector3.Dot(dir,eye.right);
            bool off=depth<=0 || Mathf.Abs(side)>depth*.64f || Mathf.Abs(Vector3.Dot(dir,eye.up))>depth*.54f;
            var at=waypoint+Vector3.up*(.19f+.034f*Mathf.Sin(Time.unscaledTime*4));
            if(off)
            {
                var planar=new Vector2(side,Vector3.Dot(dir,eye.up));
                if(planar.sqrMagnitude<.001f || depth<0) planar=new Vector2(side<0?-1:1,0);
                planar.Normalize();
                at=eye.position+eye.forward*.85f+eye.right*planar.x*.33f+eye.up*planar.y*.23f;
                arrow.localRotation=Quaternion.Euler(0,0,Mathf.Atan2(planar.y,planar.x)*Mathf.Rad2Deg+90);
            }
            else arrow.localRotation=Quaternion.identity;
            guide.transform.SetPositionAndRotation(at,Quaternion.LookRotation(at-eye.position));
            guide.transform.localScale=Vector3.one*Mathf.Clamp(Vector3.Distance(at,eye.position),.48f,4);
            guideText.transform.localPosition=Vector3.up*.107f;
            if(shownHint!=hint) { shownHint=hint; guideText.text="RILL   /   "+hint; }
        }

        void Complete(Vector3 target)
        {
            if(lesson==2 && !guideOwner.HasFlag("lodge:line"))
            {
                guideOwner.SetFlag("lodge:line");
                SaveSystem.Instance.TrySave();
            }
            Aim(target,"Done!");
            finishAt=Time.unscaledTime+2.5f;
            Debug.Log("ZIPTIDE: FIELD_LESSON complete="+lesson);
        }

        void ChooseStep()
        {
            if(lesson==4)
            {
                var front=tableGuide.transform.TransformPoint(new Vector3(0,1.15f,-.85f));
                if(Vector3.Distance(view.transform.position,front)<1.65f)
                {
                    Aim(front,"Select a cyan world");
                    finishAt=Time.unscaledTime+3;
                }
                else Aim(front,"Claims table");
                return;
            }
            if (lesson==3)
            {
                var centre=race.GatePoint(0);
                if (race.Completed>baseline) { Complete(centre); return; }
                var entry=race.GatePoint(2);
                var direction=(centre-entry).normalized;
                var delta=view.transform.position-centre;
                float along=Vector3.Dot(delta,direction);
                float across=Mathf.Abs(Vector3.Dot(delta,Vector3.Cross(direction,Vector3.up)));
                bool recover=along>=0 || (along> -1.5f && across>1.9f);
                Aim(recover ? entry : race.GatePoint(-.85f),recover ? "This side first" :
                    race.TargetGate==0 ? (race.Racing ? "Finish!" : "Start here") : "Gate "+race.TargetGate);
                return;
            }
            var line=station.Line;
            var grid=line.Lattice;
            var soil=station.transform.position;
            var depot=line.GridToWorld(5,0)+Vector3.up*.36f;
            if(lesson==1 && station.Delivered>baseline) { Complete(depot); return; }
            if(lesson==2 || BloomDelivery.Pending(guideOwner)>0)
            {
                int missing=FieldLesson.Gap(grid);
                // Preserve working custom routes. The starter line still teaches one on-route repair.
                bool custom=missing!=0 && FieldLesson.ReachesDepot(grid);
                if((custom || missing==0) && lesson==1) { Aim(depot,"Watch the pod"); return; }
                if(custom || (missing==0 && line.ManualPlacements>baseline &&
                    FieldLesson.ReachesDepot(grid,line.LastPlacement))) { Complete(depot); return; }
                if(missing==0) missing=2;
                var point=line.GridToWorld(missing,0)+Vector3.up*.12f;
                if(grid.KindAt(missing,0)!=CellKind.Empty)
                {
                    Aim(point,"Lift this tile");
                    return;
                }
                if(!picked || !picked.IsHeld)
                {
                    picked=null;
                    var spare=station.Dispenser ? station.Dispenser.Current : null;
                    float nearest=float.PositiveInfinity;
                    foreach(var tile in FindObjectsByType<BeltTileItem>(FindObjectsSortMode.None))
                    {
                        if(tile.gameObject.scene!=line.gameObject.scene) continue;
                        if(tile.IsHeld) { picked=tile; break; }
                        float d=(tile.transform.position-view.transform.position).sqrMagnitude;
                        if(d<nearest) { nearest=d; spare=tile; }
                    }
                    if(!picked)
                    {
                        Aim(spare ? spare.transform.position : point,spare ? "Grab a tile" : "Pick up a tile");
                        return;
                    }
                }
                Aim(point,"Point to gold. Release");
                return;
            }
            var world=guideOwner.GetWorld(station.gameObject.scene.name);
            var plot=world?.plots?.Find(x=>x!=null && x.plotId=="sandbox_bloom" && !x.harvested);
            if(plot==null) { Aim(soil,"Tap soil"); return; }
            long now=System.DateTimeOffset.UtcNow.ToUnixTimeSeconds();
            if(plot.IsReady(now)) { Aim(soil,"Harvest"); return; }
            if(can && !(plot.appliedTendToolIds?.Contains("watering_can")??false))
            {
                if(can.IsHeld) Aim(soil,"Tip the can");
                else Aim(can.transform.position,"Grab the can");
                return;
            }
            Aim(soil,"Growing   "+(int)(plot.GrowthProgress(now)*100)+"%");
        }

        void StopLesson()
        {
            lesson=0; guideOwner=null; picked=null; can=null;
            guideRefresh=finishAt=0;
            if(guide) guide.SetActive(false);
        }
        void ResetGuide()
        {
            StopLesson();
            HideWrist();
            if(badge) badge.SetActive(false);
        }
        void OnApplicationPause(bool pause)
        {
            suspended=pause;
            if(!pause) return;
            HideWrist();
            if(_open) CloseMenu("paused");
            if(guide) guide.SetActive(false);
        }
        void DisposeFieldKit()
        {
            if(guide) Destroy(guide);
            if(meter) Destroy(meter);
            if(wrist) Destroy(wrist);
            if(badge) Destroy(badge);
            foreach(var m in kitMaterials) if(m) Destroy(m);
        }
    }
}
