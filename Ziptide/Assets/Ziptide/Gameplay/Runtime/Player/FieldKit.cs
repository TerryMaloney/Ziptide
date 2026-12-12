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
        readonly List<string> rows=new List<string>();
        readonly List<GameObject> lessons=new List<GameObject>();
        readonly List<GameObject> tabs=new List<GameObject>();
        readonly List<Material> kitMaterials=new List<Material>();
        static readonly Color Ink=new Color(.095f,.19f,.26f);
        static readonly Color Teal=new Color(.07f,.43f,.42f);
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
            text.fontSize=56;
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
            tile.AddComponent<Selectable>().selectEntered.AddListener(_=>{if(_open && root.activeInHierarchy) action();});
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

        void BuildFieldKit()
        {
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
            page=id; armed=-1; menuOwner=Profile; offset=0; noticeUntil=0; confirmLesson=0;
            for(int i=0;i<tabs.Count;i++)
                tabs[i].transform.GetChild(0).GetComponent<Renderer>().sharedMaterial=Shade(i==page?Teal:Ink);
            RefreshPage();
        }

        void RefreshPage()
        {
            refresh=Time.unscaledTime+.5f;
            var p=Profile;
            bool help=page==3;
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
            readout.transform.localPosition=new Vector3(0,help ? .105f : .025f,-.04f);
            rows.Clear();
            if(choosing) rows.Add(WorkOrders.Advice(shownOrder));
            else if(help) rows.Add("RILL   /   Show me");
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
            pageInfo.text=choosing ? NameOf(shownOrder.Split('/')[0])+"  /  Both pay equally" : help?(InLab ? "Choose a guide" : "Lessons in Sandbox Test Lab"):
                (rows.Count>4?(offset/4+1)+" / "+((rows.Count+3)/4)+"    ":"")+"Y  CLOSE";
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
                if(_open) ShowPage(3);
            });
        }

        void TickFieldKit()
        {
            if(!view) view=GetComponentInChildren<Camera>();

            if(!view || !Application.isFocused || suspended || TravelCoordinator.IsTravelling || UnityEngine.SceneManagement.SceneManager.GetActiveScene().name==ZiptideConstants.SceneBoot)
            {
                HideWrist();
                if(guide) guide.SetActive(false);
                if(badge) badge.SetActive(false);
                return;
            }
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
            float palm=Vector3.Dot(grip*Vector3.left,Vector3.up);
            if(palm<(pressed ? .24f : .54f) || delta.magnitude<.22f || delta.magnitude>.95f ||
                Vector3.Dot(delta.normalized,view.transform.forward)<.54f)
            { HideWrist(); return; }
            if(!wrist)
            {
                wrist=Block(transform,"Hold HUD",Vector3.zero,new Vector3(.125f,.068f,.028f),Teal,true);
                Caption(wrist.transform,"HUD",new Vector3(0,.06f,-.57f),.076f);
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
            wrist.SetActive(true);
            if(Time.unscaledTime>=nextSense || !ReferenceEquals(Profile,senseOwner))
            {
                senseOwner=Profile;
                nextSense=Time.unscaledTime+1;
                sprout.SetActive(FieldRewards.Ready(senseOwner,System.DateTimeOffset.UtcNow.ToUnixTimeSeconds()));
            }
            var at=view.transform.position+delta-grip*Vector3.forward*.105f+Vector3.up*.065f;
            wrist.transform.SetPositionAndRotation(at,Quaternion.LookRotation(at-view.transform.position));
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
            if(wrist) Destroy(wrist);
            if(badge) Destroy(badge);
            foreach(var m in kitMaterials) if(m) Destroy(m);
        }
    }
}
