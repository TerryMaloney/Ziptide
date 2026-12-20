using UnityEngine;
using UnityEngine.SceneManagement;
using Ziptide.Core;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// FH-S08's other half â€” the two first-hour beats that no existing owner can raise on its own.
    ///
    /// 1. SIGNATURE_CREATURE_OBSERVED. The contract says the player gets a SAFE READ WINDOW before the
    ///    encounter turns into pressure: they must actually look at the creature, from outside its
    ///    personal space, for long enough to notice its tell. No owner measures "you looked at that
    ///    thing and understood it", so this does â€” read-only, from the real tracked head pose.
    ///
    /// 2. FIRST_HOUR_PAYOFF_OBSERVED. The tutorial's last beat is the changed ship. It completes ONLY
    ///    when the visible decal is actually on the hull â€” not when the flag is set. If the flag is
    ///    there and the plate is not, saved progress is preserved and the beat stays open, loudly.
    ///    A payoff you cannot see is not a payoff, and auto-completing it would hide a real bug.
    ///
    /// It owns no creature state, no ship state and no progression state; it observes and reports.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class FirstHourW001Orchestrator : MonoBehaviour
    {
        /// <summary>The species the first hour stages its encounter around.</summary>
        public const string SignatureCreatureId = "husk_molter";

        /// <summary>The decal W001's completed contract earns (ShipLoadoutCore milestone table).</summary>
        public const string FirstContractDecal = "decal_first_contract";

        // Personal space: reading a creature means watching it from OUTSIDE its reach. Closing to
        // touch is not observation, and rewarding it would teach exactly the wrong instinct.
        public const float MinimumSafeDistance = 3f;
        private const float MaximumUsefulDistance = 28f;
        private const float RequiredViewDot = 0.82f;      // roughly the centre third of the view
        private const float RequiredDwellSeconds = 2.5f;
        private const float ScanIntervalSeconds = 0.25f;

        public static FirstHourW001Orchestrator Instance { get; private set; }

        private CreatureRuntime _signature;
        private float _dwell;
        private float _nextScanAt;
        private PlayerProfile _profile;
        private bool _observedPublished;
        private bool _payoffPublished;
        private bool _payoffGapLogged;
        private bool _speciesFallbackLogged;

        /// <summary>The instance the first hour is staged around; null until one is found.</summary>
        public CreatureRuntime Signature => _signature;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void EnsureExists()
        {
            if (Instance != null || FindObjectOfType<FirstHourW001Orchestrator>() != null) return;
            var go = new GameObject("__FirstHourW001Orchestrator");
            DontDestroyOnLoad(go);
            go.AddComponent<FirstHourW001Orchestrator>();
        }

        private void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(gameObject); return; }
            Instance = this;
            DontDestroyOnLoad(gameObject);
            SceneManager.sceneLoaded += OnSceneLoaded;
        }

        private void OnDestroy()
        {
            if (Instance == this) Instance = null;
            SceneManager.sceneLoaded -= OnSceneLoaded;
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            // Creature instances belong to their world; a new world means a new search.
            _signature = null;
            _dwell = 0f;
            _observedPublished = false;
            _payoffGapLogged = false;
        }

        private void SyncProfile(PlayerProfile profile)
        {
            if (ReferenceEquals(profile, _profile)) return;
            _profile = profile;
            _signature = null;
            _dwell = 0f;
            _observedPublished = _payoffPublished = _payoffGapLogged = _speciesFallbackLogged = false;
        }

        private void Update()
        {
            if (Time.unscaledTime < _nextScanAt) return;
            _nextScanAt = Time.unscaledTime + ScanIntervalSeconds;

            SyncProfile(SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null);
            string scene = SceneManager.GetActiveScene().name;
            if (scene == ZiptideConstants.SceneToxicCity) { TickObservation(); GuideCity(); }
            else if (scene == ZiptideConstants.SceneW002) GuideCinder();
            else if (scene == ZiptideConstants.SceneW000) TickPayoff();
        }

        // â”€â”€ 1. The safe read window â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

        private JobDirector _city;
        private DispatchKiosk _dock;
        private RepairableMachine _relay;
        private TextMesh _destination;
        private string _lastBrief;
        private DroneRuntime[] _drones;
        private float _retry;

        private void DressPort(string marker,int district)
        {
            var point=_city.ResolveMarker(marker);
            if(!point || !point.parent) return;
            var building=point.parent;
            var roof=building.Find(building.name.Replace("Hero_","")+"_Ceiling");
            if(!roof || building.Find("Canal crown")) return;
            float h=roof.localPosition.y, z=-roof.localScale.z*.5f;
            var trim=FoundryShell.At(building,Vector3.zero);
            trim.name="Canal crown";
            for(int side=-1;side<=1;side+=2)
            {
                Vector3 P(float x,float y,float d)=>new Vector3(x*side,y,d);
                trim.Drum(0,P(1.73f,.03f,z-.18f),P(1.73f,h-.5f,z-.18f),.22f);
                trim.Drum(2,P(1.73f,.65f,z-.39f),P(1.73f,h-.55f,z-.39f),.044f);
                trim.Drum(1,P(1.73f,h-.5f,z-.18f),P(1.16f,h-.09f,z-.18f),.23f);
                trim.Drum(0,P(1.16f,h-.09f,z-.18f),P(0,h-.09f,z-.18f),.23f);
                float edge=roof.localScale.x*.5f;
                trim.Drum(1,P(edge,0,z),P(edge,h+.38f,z),.35f);
                trim.Drum(0,P(edge,h,z),P(edge,h,-z),.36f);
                for(int i=0;i<3;i++)
                    trim.Drum(2,P(edge,h-.45f-i*.34f,z),P(edge,h-.39f-i*.34f,z),.37f);
            }
            if(district==0)
                trim.Lathe(1,Vector3.up*h,Quaternion.identity,3,0,3,.27f,2.5f,.82f,1.7f,1.29f,.85f,1.55f,0,1.65f);
            else if(district==1)
                for(int j=-1;j<=1;j++){
                    var p=new Vector3(j*1.55f,h,0);
                    trim.Drum(0,p,p+Vector3.up*(5-2*Mathf.Abs(j)),.34f);
                    trim.Drum(2,p+Vector3.up*(5-2*Mathf.Abs(j)),p+Vector3.up*(6-2*Mathf.Abs(j)),.24f);
                }
            else for(int j=-1;j<=1;j++)
                trim.Drum(1,new Vector3(-3,h+.32f,j*1.8f),new Vector3(3,h+.32f,j*1.8f),.68f);
            trim.Seal();
        }

        // Presentation reads the live job. It never advances a step or writes a save.
        public static bool SignalOnline(JobRuntime job, bool saved)
        {
            if (saved) return true;
            var def = job?.Definition;
            if (!def || def.jobId != "toxiccity_contract") return false;
            if (job.IsComplete) return true;
            for (int i = 0; i < job.CurrentStepIndex && i < def.steps.Count; ++i)
                if (def.steps[i] is Ziptide.Content.RepairMachineCountStepDefinition) return true;
            return false;
        }

        bool CityRestored => _profile != null && (_profile.HasFlag(ZiptideFlags.W001_COMPLETE)
            || _profile.HasFlag("toxiccity_complete"));

        Transform _port, _bridge, _ferry, _escort, _lanterns;
        bool _powered, _crossed;
        float _serviceTime;
        Vector3 _routeCentre;

        static Transform Packet(Transform parent, float scale)
        {
            var boat = FoundryShell.At(parent, Vector3.zero, scale);
            boat.name = "Tideborn | sunfish ferry";
            boat.Loft(0, Vector3.zero, new Vector3(0,0,-5), new Vector3(1.5f,.56f,-4),
                new Vector3(2,.9f,-1.5f), new Vector3(1.7f,.78f,1.9f),
                new Vector3(.8f,.45f,4), new Vector3(0,0,5.2f));
            boat.Loft(1, Vector3.up*.32f, new Vector3(0,0,-4.6f), new Vector3(1.85f,.24f,-3.6f),
                new Vector3(2.11f,.34f,0), new Vector3(1.22f,.26f,3.45f), new Vector3(0,0,5.3f));
            boat.Loft(2, Vector3.up*.98f, new Vector3(0,0,-3), new Vector3(1.31f,.64f,-2),
                new Vector3(1.42f,.69f,.65f), new Vector3(.85f,.4f,2), new Vector3(0,0,2.7f));
            boat.Loft(0, Vector3.up*1.47f, new Vector3(0,0,-3.3f), new Vector3(1.56f,.39f,-2),
                new Vector3(1.53f,.37f,.65f), new Vector3(0,0,2.3f));
            for (int side = -1; side <= 1; side += 2)
            {
                var pod = new Vector3(side*2.08f,-.26f,-1);
                boat.Loft(1,pod,new Vector3(0,0,-2.5f),new Vector3(.56f,.56f,-2.4f),
                    new Vector3(.65f,.65f,-1),new Vector3(.43f,.43f,1.55f),new Vector3(0,0,2.6f));
                boat.Drum(2,pod-Vector3.forward*2.64f,pod-Vector3.forward*2.4f,.39f);
                for(int i=-1;i<=1;i++)
                    boat.Drum(0,new Vector3(side*1.39f,.53f,i),new Vector3(side*1.27f,1.48f,i-.22f),.081f);
            }
            boat.Seal();
            return boat.transform;
        }

        void OpenPort()
        {
            _port = null;
            _bridge = null;
            _crossed = false;
            var city = GameObject.Find("__TOXIC_CITY_ROOT");
            if (!city || city.scene != _city.gameObject.scene) return;
            _bridge = city.transform.Find("Connections/Bridge_CanalRow_Dispatch");
            if (!_bridge) return;
            _port = new GameObject("Moss | signal fleet").transform;
            _port.SetParent(city.transform,false);
            _routeCentre = _bridge.position + Vector3.up*24f;
            _ferry = Packet(_port,1);
            _escort = Packet(_port,.68f);
            var lights = FoundryShell.At(_port, Vector3.zero);
            lights.name = "Crossing | running lights";
            var deck = _bridge.position + Vector3.up*(_bridge.lossyScale.y*.5f+.035f);
            // Twin leaning ribs sit beyond the handrails. A split crest leaves the crossing open.
            var arch = FoundryShell.At(_port, _port.InverseTransformPoint(deck));
            arch.name = "Tide gate | wishbone";
            arch.transform.rotation = _bridge.rotation;
            float span = _bridge.lossyScale.x*.5f;
            for (int side=-1;side<=1;side+=2)
            {
                for(int end=-1;end<=1;end+=2)
                {
                    var foot = new Vector3((span+.43f)*side,-.42f,end*6);
                    var knee = new Vector3((span+1)*side,4.6f,end*3.7f);
                    var crown = new Vector3(side*1.45f,8.2f,end*.08f);
                    arch.Drum(0,foot,knee,.4f);
                    arch.Drum(1,knee,crown,.32f);
                    arch.Drum(2,knee-Vector3.right*side*.27f,crown-Vector3.right*side*.27f,.066f);
                    arch.Drum(1,foot,Vector3.Lerp(foot,knee,.29f),.51f);
                }
                var pivot = new Vector3(side*1.45f,8.2f,0);
                arch.Drum(0,pivot-Vector3.forward*.42f,pivot+Vector3.forward*.42f,.71f);
                arch.Drum(2,pivot-Vector3.forward*.49f,pivot+Vector3.forward*.49f,.45f);
            }
            arch.Seal();
            for(int i=-6;i<=6;i++)
            {
                Vector3 mid = deck + _bridge.forward*(_bridge.lossyScale.z*i/16);
                for(int side=-1;side<=1;side+=2)
                {
                    var p=mid+_bridge.right*(side*_bridge.lossyScale.x*.39f);
                    lights.Loft(2,_port.InverseTransformPoint(p),new Vector3(0,0,-.38f),
                        new Vector3(.13f,.045f,0),new Vector3(0,0,.38f));
                }
            }
            lights.Seal();
            _lanterns=lights.transform;
            _serviceTime=0;
            _powered=SignalOnline(_city.Runtime,CityRestored);
            _lanterns.gameObject.SetActive(_powered);
            MoveFleet();
            Debug.Log("ZIPTIDE: MOSS_FLEET online="+_powered);
        }

        void MoveFleet()
        {
            if (!_port || !_ferry || !_escort) return;
            if (_powered) _serviceTime += Time.deltaTime;
            float t = _serviceTime;
            // Ease out of the holding pattern; neither craft moves the player or owns a collider.
            float a = .21f * (t - 2f*(1f-Mathf.Exp(-t*.5f)));
            Fly(_ferry,a,0);
            Fly(_escort,a+Mathf.PI,5);
        }

        void Fly(Transform craft,float a,float lift)
        {
            var forward = new Vector3(31*Mathf.Cos(a),0,-19*Mathf.Sin(a));
            var point = new Vector3(31*Mathf.Sin(a),lift+.24f*Mathf.Sin(Time.time+lift),19*Mathf.Cos(a));
            craft.SetPositionAndRotation(_routeCentre+point,Quaternion.LookRotation(forward));
        }

        // Reuse the same bearing and subtitle channel as Moss. No second mission state.
        private void GuideCinder()
        {
            if (TravelCoordinator.IsTravelling || !Camera.main) return;
            if (!_city) _city=FindObjectOfType<JobDirector>();
            if (!_dock) _dock=FindObjectOfType<DispatchKiosk>();
            if (!_city || !_dock || _city.gameObject.scene.name!=ZiptideConstants.SceneW002) return;
            if (!_destination) CreateBearing();
            var job=_city.Runtime;
            Transform target=_dock.transform;
            string key="arrival", label="TAP DISPATCH";
            string line="Cinder has gone dry. The Tideborn need their pump back. Tap Dispatch.";
            if (job!=null && job.Definition && job.Definition.jobId!="w002_pumps")
            {
                _destination.gameObject.SetActive(false);
                return;
            }
            if ((job!=null && job.IsComplete) || ((job==null || !job.Definition) &&
                _profile!=null && _profile.HasFlag(ZiptideFlags.W002_COMPLETE)))
            {
                key="basin";
                target=null;
                line="Water is moving again. The stone below this basin is older than the pump. Who built it?";
            }
            else if (job!=null && job.Definition)
            {
                var step=job.GetCurrentStep();
                key="step"+job.CurrentStepIndex;
                var eye=Camera.main.transform.position;
                if (step is Ziptide.Content.GoToMarkerStepDefinition go)
                {
                    target=_city.ResolveMarker(go.markerId);
                    if (go.markerId=="poi_camp_a")
                    {
                        label="GALLERY CAMP";
                        line="Follow the bearing to camp. The miners left samples where the water used to run.";
                    }
                    else if (go.markerId=="poi_works")
                    {
                        label="PUMP WORKS";
                        line="Three samples. Head for the works. The valve is on a stand beside the pump.";
                    }
                    else
                    {
                        label="BASIN HEART";
                        line="Listen. The pump is running. Check the old basin. The green hopper at the works is yours to collect.";
                    }
                }
                else if (step is Ziptide.Content.CollectItemIdCountStepDefinition collect)
                {
                    target=null;
                    var pile=_city.transform.Find("Collectibles");
                    float best=float.MaxValue;
                    if (pile) foreach (Transform item in pile)
                    {
                        if (!item.gameObject.activeInHierarchy || item.name!="Collectible_"+collect.itemId) continue;
                        float d=(item.position-eye).sqrMagnitude;
                        if (d<best) {best=d; target=item;}
                    }
                    label="SAMPLES  "+job.CollectProgress+"/"+collect.count;
                    line="Pick up a crystal at camp, the ruins and the grove. I'll point to the nearest one left.";
                    var grove=_city.transform.Find("Gardens/Garden_garden_grove_0");
                    if (grove && (grove.position-eye).sqrMagnitude<100)
                    {
                        key="grove";
                        line="That green beacon marks a garden. Tap the soil to try planting. We can come back for it.";
                    }
                }
                else if (step is Ziptide.Content.DisableDronesCountStepDefinition drones)
                {
                    target=NearestDrone(eye);
                    label="DRONES  "+job.DroneProgress+"/"+drones.count;
                    line="Three drones are blocking the gallery. Look for movement above camp.";
                }
                else if (step is Ziptide.Content.RepairMachineCountStepDefinition repair)
                {
                    if (!_relay) _relay=_city.transform.Find("Machines/Machine_"+repair.machineId)?.GetComponent<RepairableMachine>();
                    target=_relay ? _relay.transform : _city.ResolveMarker("poi_works");
                    label="PULL PANEL";
                    line="Pull the front panel away. The gold valve sits on the stand.";
                    if (_relay)
                    {
                        key+=_relay.CurrentStage.ToString();
                        if (_relay.CurrentStage==RepairStage.Part)
                        {
                            label="FIT VALVE";
                            line="Bring the gold valve to the blue slot. If you drop it, it returns to the stand.";
                        }
                        else if (_relay.CurrentStage==RepairStage.Power)
                        {
                            label="PRESS POWER";
                            line="Press the amber switch. Watch the gauges.";
                        }
                    }
                }
                else { _destination.gameObject.SetActive(false); return; }
                var socket=_city.transform.Find("BuildSockets/Socket_socket_works");
                if (socket && !_worksOffered && (socket.position-eye).sqrMagnitude<36 &&
                    step is Ziptide.Content.GoToMarkerStepDefinition end && end.markerId=="poi_story" &&
                    !socket.Find("BuiltRig_socket_works"))
                {
                    _worksOffered=true;
                    line="The blue base builds another extractor for 40 credits. It's optional. The basin is ahead.";
                    key="expansion";
                    _offerUntil=Time.time+6;
                }
                else if (_worksOffered && Time.time<_offerUntil && _lastBrief=="cinder_expansion")
                    key="expansion";
            }
            if ("cinder_"+key!=_lastBrief)
            {
                var rill=FindObjectOfType<RillCompanion>();
                if (rill)
                {
                    _lastBrief="cinder_"+key;
                    rill.BriefCity(_lastBrief,line);
                    Debug.Log("ZIPTIDE: CINDER_GUIDE "+key+" "+label);
                }
            }
            ShowBearing(target,label,Camera.main);
        }

        private bool _worksOffered;
        private float _offerUntil;

        private Transform NearestDrone(Vector3 eye)
        {
            if (_drones==null || Time.time>_retry)
            {
                _drones=FindObjectsOfType<DroneRuntime>();
                _retry=Time.time+3;
            }
            Transform target=null;
            float best=float.MaxValue;
            foreach (var drone in _drones)
                if (drone && drone.IsActive && drone.gameObject.scene==_city.gameObject.scene)
                {
                    float d=(drone.transform.position-eye).sqrMagnitude;
                    if (d<best) {best=d;target=drone.transform;}
                }
            return target;
        }

        private void CreateBearing()
        {
                var tag=new GameObject("RILL | route bearing");
                tag.transform.SetParent(_dock.transform,false);
                _destination=tag.AddComponent<TextMesh>();
                _destination.alignment=TextAlignment.Center;
                _destination.anchor=TextAnchor.MiddleCenter;
                _destination.fontSize=56;
                _destination.characterSize=.003f;
                _destination.color=new Color(.6f,1f,.94f);
                _lastBrief=null;
                _drones=null;
                _worksOffered=false;
                _relay=null;
        }

        private void GuideCity()
        {
            if(TravelCoordinator.IsTravelling) return;
            var cam=Camera.main;
            if(!cam) return;
            if(!_city) _city=FindObjectOfType<JobDirector>();
            if(!_dock) _dock=FindObjectOfType<DispatchKiosk>();
            if(!_city || !_dock) return;
            if(!_destination)
            {
                CreateBearing();
                DressPort("dispatch_inside",0);
                DressPort("relay_node",1);
                DressPort("shipyard_office",2);
                OpenPort();
                _lastBrief=null;
                _drones=null;
                _retry=0;
            }
            var job=_city.Runtime;
            bool completed = CityRestored;
            if (_port && !_powered && SignalOnline(job,completed))
            {
                _powered=true;
                _lanterns.gameObject.SetActive(true);
                Debug.Log("ZIPTIDE: MOSS_SERVICE_RESTORED");
            }
            Transform target=_dock.transform;
            string key="arrival", label="TAP DISPATCH";
            string story="Cal, the Tideborn lost their canal signal. Ferries are stranded. Tap the glowing core at Dispatch.";
            if (completed && (job==null || !job.Definition))
            {
                key="homecoming";
                story="Look up, Cal. Those ferries are running because of you.";
                target=null;
            }
            if(job!=null && job.Definition!=null)
            {
                if(job.Definition.jobId!="toxiccity_contract") { _destination.gameObject.SetActive(false); return; }
                var step=job.GetCurrentStep();
                key="step"+job.CurrentStepIndex;
                if(job.IsComplete){
                    key="safe"; label="SIGNAL RESTORED";
                    story="The ferries can move again. But someone changed that relay. That code isn't from Moss.";
                    target=null;
                }
                else if(step is Ziptide.Content.GoToMarkerStepDefinition go)
                {
                    target=_city.ResolveMarker(go.markerId);
                    label=go.markerId=="dispatch_inside"?"DOCKMASTER":go.markerId=="relay_node"?"RELAY VAULT":
                        go.markerId=="flats_site"?"SURVEY SITE":"SHIPYARD";
                    if (go.markerId=="relay_node" && target && _bridge && !_crossed)
                    {
                        var toRelay=Vector3.ProjectOnPlane(target.position-_bridge.position,Vector3.up);
                        var offset=cam.transform.position-_bridge.position;
                        if (Vector3.Dot(offset,toRelay)>=0 || Vector3.ProjectOnPlane(offset,Vector3.up).sqrMagnitude<10)
                            _crossed=true;
                        else {target=_bridge;label="CROSS BRIDGE";}
                    }
                    story=go.markerId=="dispatch_inside"?"Meet the Dockmaster inside Dispatch Hall.":
                        go.markerId=="relay_node"?"The signal died across the canal. Cross under the gold arch to the relay vault.":
                        go.markerId=="flats_site"?"The ferries are moving! Take the crawler through the breach. There is another signal.":
                        "Bring the survey back to the shipyard.";
                    // The survey marker advances the job before the separate pickup is held.
                    // Prefer the nearby shard but never make a missing pickup block reporting.
                    if (go.markerId=="shipyard_office" && _profile!=null &&
                        !_profile.HasFlag(ZiptideFlags.ARTIFACT_HALF_B) &&
                        !_profile.HasFlag(ZiptideFlags.KEY_SEATED))
                    {
                        var shard=_city.transform.Find("Collectibles/Collectible_artifact_half_b");
                        if (shard && shard.gameObject.activeInHierarchy)
                        {
                            target=shard;
                            key="wreck_salvage";
                            label="HUMMING HALF";
                            story="Wait. Hear that? Pick up the glowing half beside the wreck.";
                        }
                    }
                }
                else if(step is Ziptide.Content.DisableDronesCountStepDefinition drones)
                {
                    target=NearestDrone(cam.transform.position);
                    label="CLEAR DRONES  "+job.DroneProgress+"/"+drones.count;
                    story="The maintenance drones have gone wild. Clear them so the repair crew can cross.";
                }
                else if(step is Ziptide.Content.RepairMachineCountStepDefinition repair)
                {
                    if(!_relay) foreach(var item in FindObjectsOfType<RepairableMachine>())
                        if(item.MachineId==repair.machineId){_relay=item;break;}
                    target=_relay?_relay.transform:null;
                    label=!_relay?"RELAY":_relay.CurrentStage==RepairStage.Panel?"PULL PANEL":
                        _relay.CurrentStage==RepairStage.Part?"FIT CELL":"PRESS POWER";
                    story="Pull off the panel. Find the loose cell nearby, fit it into the socket, then press power.";
                }
                else { _destination.gameObject.SetActive(false); return; }
            }
            if ((completed || (job!=null && job.IsComplete)) && _profile!=null &&
                !_profile.HasFlag(ZiptideFlags.KEY_SEATED))
            {
                if (!_profile.HasFlag(ZiptideFlags.ARTIFACT_HALF_B))
                {
                    var half=_city.transform.Find("Collectibles/Collectible_artifact_half_b");
                    if (half)
                    {
                        key="survey_half"; label="HUMMING HALF"; target=half;
                        story="The ferries are moving. Something on the flats is still answering the relay.";
                    }
                }
                else if (_profile.HasFlag(ZiptideFlags.ARTIFACT_HALF_A))
                {
                    var seat=FindObjectOfType<KeySocketRuntime>();
                    if (seat)
                    {
                        key="cradle"; label="SHIP HELM"; target=seat.transform;
                        story="Both halves are calling to the ship. Look beside the launch button.";
                    }
                }
                else
                {
                    key="first_half";
                    story="The other half is in the flight lane. Check the salvage on your next flight.";
                }
            }
            if ((key=="wreck_salvage" || key=="survey_half") && target &&
                target.TryGetComponent<WreckLatchRuntime>(out var latch) && !latch.IsOpen)
            {
                key="wreck_contacts";
                label="RELEASE";
                story="Two lights on the wreck. Touch both, or pick up the survey log nearby.";
            }
            if(key!=_lastBrief){
                var rill=FindObjectOfType<RillCompanion>();
                if(rill){rill.BriefCity(key,story);_lastBrief=key;Debug.Log("ZIPTIDE: MOSS_GUIDE "+key+" "+label);}
            }
            ShowBearing(target,label,cam);
        }

        private void ShowBearing(Transform target,string label,Camera cam)
        {
            _destination.gameObject.SetActive(target!=null);
            if(!target) return;
            var delta=Vector3.ProjectOnPlane(target.position-cam.transform.position,Vector3.up);
            var forward=Vector3.ProjectOnPlane(cam.transform.forward,Vector3.up).normalized;
            float angle=Vector3.SignedAngle(forward,delta,Vector3.up);
            _bearingAngle=Mathf.Clamp(angle,-26f,26f);

            _destination.text=(angle < -27?"<<  ":"")+label+(angle>27?"  >>":"")+
                "   "+Mathf.RoundToInt(delta.magnitude)+" m";
        }

        private float _bearingAngle;
        private void LateUpdate()
        {
            MoveFleet();
            if(!_destination || !_destination.gameObject.activeInHierarchy) return;
            var cam=Camera.main;
            if(!cam) return;
            var direction=Quaternion.AngleAxis(_bearingAngle,Vector3.up)*cam.transform.forward;
            _destination.transform.position=cam.transform.position+direction*1.55f-cam.transform.up*.36f;
            _destination.transform.rotation=Quaternion.LookRotation(direction,cam.transform.up);
        }

        private void TickObservation()
        {
            if (_observedPublished) return;
            if (_signature == null || _signature.IsDisabled) _signature = FindSignature();
            if (_signature == null) return;

            var director = FirstHourDirector.Instance;
            if (director == null || !director.IsWaitingFor("SIGNATURE_CREATURE_OBSERVED"))
            {
                _dwell = 0f;
                return;
            }
            Camera cam = Camera.main;
            if (cam == null) return;

            Vector3 toCreature = _signature.transform.position - cam.transform.position;
            float distance = toCreature.magnitude;
            if (distance < MinimumSafeDistance || distance > MaximumUsefulDistance)
            {
                _dwell = 0f;
                return;
            }

            float facing = Vector3.Dot(cam.transform.forward, toCreature / Mathf.Max(distance, 0.0001f));
            if (facing < RequiredViewDot)
            {
                _dwell = 0f;
                return;
            }

            _dwell += ScanIntervalSeconds;
            if (_dwell < RequiredDwellSeconds) return;

            _observedPublished = true;
            Debug.Log("ZIPTIDE: FIRST_HOUR_CREATURE id=" + _signature.creatureId
                + " state=observed distance=" + distance.ToString("F1"));
            FirstHourDirector.Instance?.Accept("SIGNATURE_CREATURE_OBSERVED");
        }

        private CreatureRuntime FindSignature()
        {
            CreatureRuntime[] all = FindObjectsOfType<CreatureRuntime>();
            CreatureRuntime fallback = null;
            for (int i = 0; i < all.Length; i++)
            {
                CreatureRuntime candidate = all[i];
                if (candidate == null || candidate.IsDisabled) continue;
                if (candidate.creatureId == SignatureCreatureId) return candidate;
                if (fallback == null) fallback = candidate;
            }

            // A world that has not yet had its signature species authored still deserves a working
            // encounter beat rather than a dead tutorial. Say so, once, and use what is there.
            if (fallback != null && !_speciesFallbackLogged)
            {
                _speciesFallbackLogged = true;
                Debug.Log("ZIPTIDE: FIRST_HOUR_CREATURE_FALLBACK wanted=" + SignatureCreatureId
                    + " using=" + fallback.creatureId);
            }
            return fallback;
        }

        // â”€â”€ 2. The changed ship â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

        private void TickPayoff()
        {
            if (_payoffPublished) return;

            PlayerProfile profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            if (profile == null || !profile.HasFlag(ZiptideFlags.W001_COMPLETE)) return;

            var director = FirstHourDirector.Instance;
            if (director == null || !director.IsWaitingFor("FIRST_HOUR_PAYOFF_OBSERVED")) return;

            bool visible = FindDecalPlate() != null;
            if (!visible)
            {
                if (_payoffGapLogged) return;
                _payoffGapLogged = true;
                Debug.LogWarning("ZIPTIDE: FIRST_HOUR_PAYOFF decal=" + FirstContractDecal
                    + " present=False â€” progress preserved, beat left OPEN."
                    + " The contract is complete but the ship does not show it.");
                return;
            }

            _payoffPublished = true;
            Debug.Log("ZIPTIDE: FIRST_HOUR_PAYOFF decal=" + FirstContractDecal + " present=True");
            FirstHourDirector.Instance?.Accept("FIRST_HOUR_PAYOFF_OBSERVED");
        }

        /// <summary>
        /// The decal is a real quad named after the milestone, parented under the hull's
        /// "JourneyDecals" rail by ShipRefit. Looking for the object â€” not the flag that earned it â€”
        /// is the whole point of this check.
        /// </summary>
        private static Transform FindDecalPlate()
        {
            ShipBoardingStation[] ships = FindObjectsOfType<ShipBoardingStation>();
            for (int i = 0; i < ships.Length; i++)
            {
                if (ships[i] == null) continue;
                Transform rail = ships[i].transform.Find("JourneyDecals");
                Transform plate = rail != null ? rail.Find(FirstContractDecal) : null;
                if (plate != null) return plate;
            }
            return null;
        }
    }
}
