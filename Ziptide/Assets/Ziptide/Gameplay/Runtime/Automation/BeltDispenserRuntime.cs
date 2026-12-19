using UnityEngine;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// HARDWIRING 4.1c — the belt-tile dispenser: a pedestal that always has a fresh grabbable
    /// <see cref="BeltTileItem"/> waiting on top. Take one and the next appears after a beat
    /// (capped so a mischievous player can't carpet the world in loose slabs). Patch-time = this
    /// component + a position only; everything builds at runtime in Start().
    /// </summary>
    public class BeltDispenserRuntime : MonoBehaviour
    {
        [Tooltip("Max loose (unplaced) tiles allowed in the scene at once.")]
        public int maxLoose = 6;

        private const float RestockDelay = 0.6f;
        private BeltTileItem _current;
        public BeltTileItem Current => _current;
        private float _restockAt = -1f;

        private void Start()
        {
            // The pedestal.
            var post = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            post.name = "DispenserPost";
            post.transform.SetParent(transform, false);
            post.transform.localPosition = new Vector3(0f, 0.5f, 0f);
            post.transform.localScale = new Vector3(0.45f, .5f, 0.45f);
            ItemFactory.ApplyURPColor(post, new Color(0.22f, 0.24f, 0.26f));
            var band = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            band.name = "DispenserBand";
            var bc = band.GetComponent<Collider>();
            if (bc != null) Destroy(bc);
            band.transform.SetParent(transform, false);
            band.transform.localPosition = new Vector3(0f, 0.92f, 0f);
            band.transform.localScale = new Vector3(0.47f, 0.025f, 0.47f);
            ItemFactory.ApplyURPColor(band, new Color(0.35f, 0.95f, 0.75f));
            foreach (var r in GetComponentsInChildren<Renderer>())
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;

            Restock();
            BuildDriver();
        }

        private TextMesh _instructions;
        private UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable _driver;
        private Vector3 _park;
        private float _feedbackUntil;

        private void BuildDriver()
        {
            var tool=new GameObject("Torque driver");
            _park=transform.position+transform.right*.4f+Vector3.up;
            tool.transform.position=_park;
            tool.transform.rotation=transform.rotation;
            var shell=FoundryShell.At(tool.transform,Vector3.zero);
            shell.Drum(1,Vector3.down*.14f,Vector3.up*.08f,.037f);
            shell.Drum(0,new Vector3(0,.05f,-.08f),new Vector3(0,.05f,.16f),.061f);
            shell.Drum(2,new Vector3(0,.05f,.16f),new Vector3(0,.05f,.25f),.028f);
            shell.Seal();
            tool.AddComponent<BoxCollider>().size=new Vector3(.14f,.27f,.25f);
            var body=tool.AddComponent<Rigidbody>();
            body.isKinematic=true;
            body.useGravity=false;
            _driver=tool.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();
            _driver.throwOnDetach=false;
            _driver.selectExited.AddListener(_=>{if(tool){tool.transform.SetPositionAndRotation(_park,transform.rotation);}});
            _driver.activated.AddListener(_=>UseDriver());
            _instructions=new GameObject("Assembly guide").AddComponent<TextMesh>();
            _instructions.transform.SetParent(transform,false);
            _instructions.anchor=TextAnchor.MiddleCenter;
            _instructions.alignment=TextAlignment.Center;
            _instructions.fontSize=48;
            _instructions.characterSize=.005f;
        }

        private void UseDriver()
        {
            Vector3 at=_driver.transform.TransformPoint(0,.05f,.25f);
            _feedbackUntil=Time.time+1.1f;
            _instructions.text="POINT AT A ROLLER";
            foreach(var floor in BeltFloorRuntime.Active)
            {
                if(!floor || !floor.TryWorldToCell(at,out int x,out int z)) continue;
                if(floor.RepairAt(at)) _instructions.text="CONNECTED!";
                else if(floor.TurnModule(at)) _instructions.text="TURNED 90 DEGREES";
                else if(floor.CanPlaceAt(x,z)) _instructions.text="DROP A ROLLER HERE";
                else _instructions.text="FIXED END";
                break;
            }
        }

        private Transform _aim;
        private float _nextTip;

        private void ShowAim()
        {
            if(!_aim)
            {
                var shell=FoundryShell.At(transform,Vector3.zero);
                shell.Lathe(2,Vector3.zero,Quaternion.identity,.29f,0,.31f,.01f,.26f,.01f,.26f,0);
                shell.Seal();
                _aim=shell.transform;
            }
            _aim.gameObject.SetActive(false);
            Vector3 tip=_driver.transform.TransformPoint(0,.05f,.25f);
            foreach(var floor in BeltFloorRuntime.Active)
            {
                if(!floor || !floor.TryWorldToCell(tip,out int x,out int z)) continue;
                _aim.gameObject.SetActive(true);
                _aim.position=floor.GridToWorld(x,z)+Vector3.up*.185f;
                _aim.localScale=Vector3.one*floor.cellSize;
                if(Time.time>=_feedbackUntil) _instructions.text=floor.MissingAt(x,z)?"TRIGGER: REPAIR":
                    floor.CanPlaceAt(x,z)?"DROP A ROLLER HERE":"TRIGGER: TURN";
                return;
            }
            if(Time.time>=_feedbackUntil) _instructions.text="TIP OVER ROLLER";
        }

        private void Guide()
        {
            if(!_driver || !_instructions) return;
            bool held=_driver.isSelected;
            var cam=Camera.main;
            if(!cam) return;
            _instructions.transform.position=held ? _driver.transform.position+Vector3.up*.21f :
                transform.position+Vector3.up*1.46f;
            var delta=_instructions.transform.position-cam.transform.position;
            _instructions.gameObject.SetActive(delta.sqrMagnitude<14f);
            if(delta.sqrMagnitude>.001f) _instructions.transform.rotation=Quaternion.LookRotation(delta);
            if(held){ShowAim();return;}
            if(_aim) _aim.gameObject.SetActive(false);
            if(Time.time<_nextTip || Time.time<_feedbackUntil) return;
            _nextTip=Time.time+.3f;
            var hint="GRAB + DROP ROLLERS\nCORE  >  GOLD FUNNEL";
            foreach(var floor in BeltFloorRuntime.Active)
            {
                if(!floor || (floor.transform.position-transform.position).sqrMagnitude>36) continue;
                hint=floor.MissingParts>0 ? "GRAB THE DRIVER\nTRIGGER OVER GOLD RING" :
                    floor.Delivered>0 ? "DELIVERED: "+floor.Delivered+"\nTAP A ROLLER TO LIFT" : hint;
                break;
            }
            _instructions.text=hint;
        }

        private void Update()
        {
            // Current tile taken (a hand grabbed it, or it was placed/destroyed)? Queue the next.
            Guide();
            bool gone = _current == null || _current.WasGrabbed;
            if (gone && _restockAt < 0f) _restockAt = Time.time + RestockDelay;

            if (_restockAt > 0f && Time.time >= _restockAt)
            {
                _restockAt = -1f;
                if (CountLoose() < maxLoose) Restock();
                else _restockAt = Time.time + 2f; // world is carpeted — check again later
            }
        }

        private void Restock()
        {
            _current = BeltTileItem.Spawn(transform.position + Vector3.up * 1.15f);
        }

        private static int CountLoose()
            => Object.FindObjectsOfType<BeltTileItem>().Length;
    }
}
