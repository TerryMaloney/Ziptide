using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit;
using Ziptide.Content;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// The hands-on repair fantasy: pull the access panel, seat the replacement part, then press power.
    /// Each established interaction owner provides restrained local feedback without introducing a second
    /// repair state, global haptic manager, or gameplay dependency on presentation.
    /// </summary>
    public class RepairableMachine : MonoBehaviour, IScannable
    {
        private static readonly Color BodyColor = new Color(0.16f, 0.17f, 0.20f);
        private static readonly Color PanelColor = new Color(0.32f, 0.20f, 0.14f);
        private static readonly Color SocketEmpty = new Color(0.55f, 0.25f, 0.20f);
        private static readonly Color PartColor = new Color(0.85f, 0.65f, 0.25f);
        private static readonly Color SwitchOff = new Color(0.45f, 0.15f, 0.12f);
        private static readonly Color SwitchReady = new Color(1.0f, 0.48f, 0.08f);
        private static readonly Color RunningColor = new Color(0.25f, 0.75f, 0.55f);
        private const float SeatDistance = 0.3f;

        private MachineSpawnDefinition _def;
        private JobDirector _director;
        private RepairStage _stage = RepairStage.Panel;

        public string MachineId => _def != null ? _def.machineId : null;
        public RepairStage CurrentStage => _stage;
        public event System.Action<RepairStage> StageChanged;
        public bool IsRepaired => _stage == RepairStage.Running;

        public Transform ScanTransform => transform;
        public ScanKind ScanKind => Ziptide.Gameplay.ScanKind.Objective;
        public bool ScanActive => _stage != RepairStage.Running;

        private GameObject _panel;
        private bool IsCistern => MachineId == "cistern_pump";
        private Transform _wheel, _flow;
        private Vector3 _valveHome;
        private Rigidbody _valveBody;
        private UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable _valveGrab;
        private float _recallAt;

        private void DressPump()
        {
            var shell = FoundryShell.At(transform, Vector3.zero);
            shell.name = "Cinder | pressure manifold";
            var home = transform.InverseTransformPoint(_valveHome);
            shell.Lathe(0, new Vector3(home.x,0,home.z), Quaternion.identity,
                0,0,.25f,0,.17f,.12f,.08f,.64f,.18f,.7f,0,.7f);
            shell.Drum(1, home-Vector3.up*.21f, home-Vector3.up*.17f,.18f);
            for(int side=-1;side<=1;side+=2)
            {
                var foot = new Vector3(side*.57f,0,.17f);
                shell.Lathe(0, foot, Quaternion.identity,0,0,.23f,0,.18f,.23f,.18f,1.6f,.12f,1.75f,0,1.75f);
                shell.Drum(1,foot+Vector3.up*1.22f,foot+Vector3.up*1.36f,.21f);
                shell.Drum(1,foot+Vector3.up*1.58f,new Vector3(0,2.05f,.17f),.12f);
            }
            shell.Seal();
            var wheel = FoundryShell.At(transform,new Vector3(0,2.07f,-.03f));
            _wheel=wheel.transform;
            wheel.Drum(0,Vector3.back*.09f,Vector3.forward*.2f,.17f);
            for(int i=0;i<6;i++)
            {
                var spin = Quaternion.Euler(0,0,60*i);
                wheel.Drum(1,spin*Vector3.right*.12f,spin*new Vector3(.42f,.12f,0),.069f);
            }
            wheel.Seal();
            var flow=FoundryShell.At(transform,new Vector3(-.6f,0,-.04f));
            flow.Drum(2,Vector3.up*.19f,Vector3.up*1.22f,.063f);
            flow.Drum(2,new Vector3(1.2f,.19f,0),new Vector3(1.2f,1.22f,0),.063f);
            flow.Seal();
            _flow=flow.transform;
            _flow.localScale=new Vector3(1,0.001f,1);
            _flow.gameObject.SetActive(false);
        }

        private void TickPump()
        {
            if (IsRepaired && _wheel && _flow)
            {
                _wheel.Rotate(0,0,-60*Time.deltaTime);
                if (!_flow.gameObject.activeSelf) _flow.gameObject.SetActive(true);
                if (_flow.localScale.y<1)
                    _flow.localScale=Vector3.MoveTowards(_flow.localScale,Vector3.one,Time.deltaTime*.55f);
            }
            if (!_part || !_valveGrab || !_valveBody || _valveGrab.isSelected ||
                _recallAt<=0 || Time.time<_recallAt) return;
            _recallAt=0;
            _valveBody.useGravity=false;
            _valveBody.constraints=RigidbodyConstraints.FreezeAll;
            _valveBody.position=_valveHome;
            _valveBody.rotation=Quaternion.identity;
            Debug.Log("ZIPTIDE: CINDER_VALVE_RETURN");
        }

        private bool IsGateCoupler => MachineId == "gate_coupler";
        public string NextRepairHint => _stage == RepairStage.Panel ? "1   GRAB GOLD CELL" :
            _stage == RepairStage.Part ? "2   BRING CELL TO CYAN SLOT" :
            _stage == RepairStage.Power ? "3   PRESS AMBER POWER" : "READY   >   PUNCH IT";
        private Transform _part;
        private Transform _socket;
        private Renderer _socketRenderer;
        private Renderer _switchRenderer;
        private Renderer _statusLamp;
        private GameObject _powerSwitch;
        private TextMesh _label;
        private AudioSource _feelAudio;
        private UnityEngine.XR.Interaction.Toolkit.Interactors.XRBaseInputInteractor _lastPartHand;
        private Coroutine _surfacePulse;
        private Renderer _pulsingRenderer;
        private Color _pulsingBaseColor;
        private MaterialPropertyBlock _surfaceBlock;
        private List<Material> _ownedMaterials;
        private AudioClip _panelReleaseClip;
        private AudioClip _partSeatClip;
        private AudioClip _powerOnClip;

        /// <summary>Build and arm the machine. The spawner calls this immediately after AddComponent.</summary>
        public void Init(MachineSpawnDefinition def, JobDirector director)
        {
            _def = def ?? new MachineSpawnDefinition();
            _director = director;
            Build();
        }

        /// <summary>Apply a checkpoint only to a freshly built machine. No interaction signals,
        /// haptics, audio or repair reports are replayed. Persistence belongs to the director.</summary>
        public bool RestoreStage(RepairStage stage)
        {
            if (_def == null || _stage != RepairStage.Panel || (int)stage < (int)RepairStage.Panel || (int)stage > (int)RepairStage.Running) return false;
            _stage = stage;
            if (_panel != null) _panel.SetActive(stage == RepairStage.Panel);
            if (_socket != null) _socket.gameObject.SetActive((int)stage >= (int)RepairStage.Part);
            if ((int)stage >= (int)RepairStage.Power && _part != null)
            {
                _part.gameObject.SetActive(false);
                if (Application.isPlaying) Destroy(_part.gameObject); else DestroyImmediate(_part.gameObject);
                _part = null;
            }
            Tint(_socketRenderer, (int)stage >= (int)RepairStage.Power ? PartColor : SocketEmpty);
            if (_powerSwitch != null) _powerSwitch.SetActive((int)stage >= (int)RepairStage.Power);
            Tint(_switchRenderer, stage == RepairStage.Running ? RunningColor : SwitchReady);
            Tint(_statusLamp, stage == RepairStage.Running ? RunningColor : SwitchOff);
            UpdateLabel();
            return true;
        }

        private void OnDisable()
        {
            StopSurfacePulseAndRestore();
        }

        private void OnDestroy()
        {
            StopSurfacePulseAndRestore();
            DestroyOwnedClip(ref _panelReleaseClip);
            DestroyOwnedClip(ref _partSeatClip);
            DestroyOwnedClip(ref _powerOnClip);

            if (_ownedMaterials == null) return;
            for (int i = 0; i < _ownedMaterials.Count; i++)
            {
                if (_ownedMaterials[i] != null)
                    Destroy(_ownedMaterials[i]);
            }
            _ownedMaterials.Clear();
        }

        private void Build()
        {
            _feelAudio = gameObject.AddComponent<AudioSource>();
            _feelAudio.playOnAwake = false;
            _feelAudio.spatialBlend = 1f;
            _feelAudio.rolloffMode = AudioRolloffMode.Linear;
            _feelAudio.minDistance = 0.4f;
            _feelAudio.maxDistance = 8f;
            _feelAudio.volume = 0.48f;

            var body = GameObject.CreatePrimitive(PrimitiveType.Cube);
            body.name = "Body";
            body.transform.SetParent(transform, false);
            body.transform.localPosition = new Vector3(0f, 0.75f, 0f);
            body.transform.localScale = new Vector3(1.0f, 1.5f, 0.7f);
            Paint(body, BodyColor);

            var lamp = GameObject.CreatePrimitive(PrimitiveType.Cube);
            lamp.name = "StatusIndicator";
            StripCollider(lamp);
            lamp.transform.SetParent(transform, false);
            lamp.transform.localPosition = new Vector3(0f, 1.34f, -0.37f);
            lamp.transform.localScale = new Vector3(0.18f, 0.07f, 0.035f);
            Paint(lamp, SwitchOff);
            _statusLamp = lamp.GetComponent<Renderer>();

            var labelGo = new GameObject("Label");
            _label = labelGo.AddComponent<TextMesh>();
            _label.characterSize = 0.035f;
            _label.fontSize = 48;
            _label.anchor = TextAnchor.MiddleCenter;
            _label.alignment = TextAlignment.Center;
            _label.color = new Color(1f, 0.85f, 0.6f);
            labelGo.transform.SetParent(transform, false);
            labelGo.transform.localPosition = new Vector3(0f, 1.58f, -0.38f);

            var socket = GameObject.CreatePrimitive(PrimitiveType.Cube);
            socket.name = "Socket";
            StripCollider(socket);
            socket.transform.SetParent(transform, false);
            socket.transform.localPosition = new Vector3(0f, 0.85f, (IsGateCoupler || IsCistern) ? -0.405f : -0.30f);
            socket.transform.localScale = new Vector3(0.24f, 0.24f, 0.12f);
            Paint(socket, (IsGateCoupler || IsCistern) ? Color.cyan : SocketEmpty);
            _socket = socket.transform;
            _socketRenderer = socket.GetComponent<Renderer>();
            socket.SetActive(false);

            var panel = new GameObject("Panel");
            _panel = panel;
            panel.transform.SetParent(transform, false);
            panel.transform.localPosition = new Vector3(0f, 0.85f, -0.42f);
            var panelCol = panel.AddComponent<BoxCollider>();
            panelCol.size = new Vector3(0.5f, 0.5f, 0.06f);
            var panelRb = panel.AddComponent<Rigidbody>();
            panelRb.isKinematic = false;
            panelRb.useGravity = false;
            panelRb.constraints = RigidbodyConstraints.FreezeAll;
            var panelGrab = panel.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();
            panelGrab.throwOnDetach = false;
            WireManager(panelGrab);
            panelGrab.selectEntered.AddListener(args =>
                OnPanelPulled(panel, panelRb, SelectingController(args)));
            panelGrab.selectExited.AddListener(_ => SettleLooseBody(panelRb, useGravity: true));
            var panelVisual = GameObject.CreatePrimitive(PrimitiveType.Cube);
            panelVisual.name = "Plate";
            StripCollider(panelVisual);
            panelVisual.transform.SetParent(panel.transform, false);
            panelVisual.transform.localScale = new Vector3(0.5f, 0.5f, 0.05f);
            Paint(panelVisual, IsGateCoupler ? new Color(.05f,.38f,.44f) : PanelColor);

            var sw = GameObject.CreatePrimitive(PrimitiveType.Cube);
            sw.name = "PowerSwitch_PRESS";
            sw.transform.SetParent(transform, false);
            sw.transform.localPosition = new Vector3(0f, 0.72f, -0.43f);
            sw.transform.localScale = new Vector3(0.34f, 0.24f, 0.10f);
            Paint(sw, SwitchReady);
            _switchRenderer = sw.GetComponent<Renderer>();
            var swCollider = sw.GetComponent<BoxCollider>();
            if (swCollider != null)
                swCollider.size = new Vector3(1.35f, 1.40f, 1.80f);
            var swInteractable = sw.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>();
            WireManager(swInteractable);
            swInteractable.selectEntered.AddListener(args =>
                OnSwitchFlipped(SelectingController(args)));

            var switchLabelGo = new GameObject("PowerSwitchLabel");
            switchLabelGo.transform.SetParent(sw.transform, false);
            switchLabelGo.transform.localPosition = new Vector3(0f, 0f, -0.58f);
            switchLabelGo.transform.localScale = new Vector3(1f / 0.34f, 1f / 0.24f, 1f / 0.10f) * 0.16f;
            var switchLabel = switchLabelGo.AddComponent<TextMesh>();
            switchLabel.text = "PRESS POWER";
            switchLabel.characterSize = 0.04f;
            switchLabel.fontSize = 48;
            switchLabel.anchor = TextAnchor.MiddleCenter;
            switchLabel.alignment = TextAlignment.Center;
            switchLabel.color = Color.white;

            _powerSwitch = sw;
            _powerSwitch.SetActive(false);

            Vector3 partPos = _def.partLocalPosition == Vector3.zero
                ? transform.position + new Vector3(0.8f, 0.9f, 0f)
                : transform.parent != null
                    ? transform.parent.TransformPoint(_def.partLocalPosition + Vector3.up * 0.9f)
                    : _def.partLocalPosition + Vector3.up * 0.9f;
            var part = new GameObject("Part_" + _def.partItemId);
            part.transform.position = partPos;
            var partCol = part.AddComponent<SphereCollider>();
            partCol.radius = 0.12f;
            var partRb = part.AddComponent<Rigidbody>();
            partRb.isKinematic = false;
            partRb.useGravity = false;
            partRb.constraints = RigidbodyConstraints.FreezeAll;
            var partGrab = part.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();
            if (IsCistern && Application.isPlaying)
            {
                _valveHome=partPos;
                _valveBody=partRb;
                _valveGrab=partGrab;
                if(ExpeditionKit.Fit(this)) body.GetComponent<Renderer>().enabled=false;
                else DressPump();
            }
            partGrab.throwOnDetach = false;
            WireManager(partGrab);
            partGrab.selectEntered.AddListener(args =>
            {
                _recallAt=0;
                _lastPartHand = SelectingController(args);
                // Let a first-time player start with the loose cell. Keep the ordinary
                // repair events and power step; never remove a panel held by another hand.
                if (IsGateCoupler && _stage == RepairStage.Panel && panel && !panelGrab.isSelected)
                {
                    OnPanelPulled(panel, panelRb, _lastPartHand);
                    panel.SetActive(false);
                }
                if (partRb == null) return;
                partRb.linearVelocity = Vector3.zero;
                partRb.angularVelocity = Vector3.zero;
                partRb.constraints = RigidbodyConstraints.None;
                partRb.useGravity = false;
            });
            partGrab.selectExited.AddListener(_ =>
            {
                if (IsCistern && _part && partRb && (int)_stage <= (int)RepairStage.Part)
                {
                    _recallAt=Time.time+1.25f;
                    SettleLooseBody(partRb, useGravity:false);
                    return;
                }
                if (partRb == null || _part == null || _stage != RepairStage.Part) return;
                SettleLooseBody(partRb, useGravity: true);
            });
            var partVisual = GameObject.CreatePrimitive(IsCistern ? PrimitiveType.Cylinder : IsGateCoupler ? PrimitiveType.Capsule : PrimitiveType.Cube);
            partVisual.name = "PartVisual";
            StripCollider(partVisual);
            partVisual.transform.SetParent(part.transform, false);
            partVisual.transform.localScale = new Vector3(0.18f, IsGateCoupler ? .14f : .18f, 0.18f);
            Paint(partVisual, PartColor);
            if (IsCistern)
            {
                partVisual.transform.localScale=new Vector3(.23f,.045f,.23f);
                partVisual.transform.localRotation=Quaternion.Euler(90,0,0);
            }
            var partLabel = new GameObject("PartLabel");
            var ptm = partLabel.AddComponent<TextMesh>();
            ptm.text = (_def.partItemId ?? "part").Replace('_', ' ');
            ptm.characterSize = IsCistern ? .006f : .025f;
            ptm.fontSize = 48;
            ptm.anchor = TextAnchor.MiddleCenter;
            ptm.alignment = TextAlignment.Center;
            ptm.color = PartColor;
            partLabel.transform.SetParent(part.transform, false);
            partLabel.transform.localPosition = Vector3.up * 0.25f;
            _part = part.transform;

            UpdateLabel();
        }

        private void Update()
        {
            if (IsCistern) TickPump();
            if (_stage == RepairStage.Part && _part != null && _socket != null &&
                (Vector3.Distance(_part.position, _socket.position) <= SeatDistance ||
                 (IsGateCoupler && _lastPartHand != null && Vector3.Distance(_part.position,_socket.position)<=.52f)))
            {
                SeatPart();
            }

            Camera cam = Camera.main;
            if (cam != null && _label != null)
                _label.transform.rotation = Quaternion.LookRotation(_label.transform.position - cam.transform.position);
        }

        private void OnPanelPulled(GameObject panel, Rigidbody rb, UnityEngine.XR.Interaction.Toolkit.Interactors.XRBaseInputInteractor hand)
        {
            if (_stage != RepairStage.Panel) return;
            StopSurfacePulseAndRestore();
            _stage = RepairStage.Part;
            rb.constraints = RigidbodyConstraints.None;
            rb.useGravity = true;
            panel.transform.SetParent(null, true);
            if (_socket != null) _socket.gameObject.SetActive(true);
            SendFeedback(hand, "repair_panel", 0.22f, 0.045f, PanelReleaseClip());
            PulseSurface(_socketRenderer, IsGateCoupler ? Color.cyan : SocketEmpty, PartColor, 0.28f);
            Debug.Log("ZIPTIDE: MACHINE_STAGE id=" + _def.machineId + " stage=panel_off");
            UpdateLabel();
            PublishStageChanged();
        }

        private void SeatPart()
        {
            StopSurfacePulseAndRestore();
            _stage = RepairStage.Power;
            Destroy(_part.gameObject);
            _part = null;
            Tint(_socketRenderer, PartColor);
            if (_powerSwitch != null) _powerSwitch.SetActive(true);
            Tint(_switchRenderer, SwitchReady);
            SendFeedback(_lastPartHand, "repair_part_seated", 0.38f, 0.075f, PartSeatClip());
            PulseSurface(_switchRenderer, SwitchReady, Color.white, 0.32f);
            _lastPartHand = null;
            Debug.Log("ZIPTIDE: MACHINE_STAGE id=" + _def.machineId + " stage=part_seated");
            UpdateLabel();
            PublishStageChanged();
        }

        private void OnSwitchFlipped(UnityEngine.XR.Interaction.Toolkit.Interactors.XRBaseInputInteractor hand)
        {
            if (_stage != RepairStage.Power) return;
            StopSurfacePulseAndRestore();
            _stage = RepairStage.Running;
            Tint(_switchRenderer, RunningColor);
            Tint(_statusLamp, RunningColor);
            SendFeedback(hand, "repair_power_on", 0.62f, 0.12f, PowerOnClip());
            PulseSurface(_statusLamp, RunningColor, Color.white, 0.48f);
            if (_director == null) _director = FindObjectOfType<JobDirector>();
            if (_director != null) _director.ReportRepair(_def.machineId);

            // THEMATIC_SPINE Â§3.1. Only the signal relay â€” the first repair the player makes to the
            // NETWORK rather than to their own ship. Said over every machine it would be wallpaper;
            // said once, over that one, it is the whole game in eight words.
            if (_def.machineId == "signal_relay")
            {
                var spineRill = FindObjectOfType<RillCompanion>();
                if (spineRill != null) spineRill.SayById("SPINE_RELAY_DONE");
            }
            Debug.Log("ZIPTIDE: MACHINE_REPAIRED id=" + _def.machineId
                + " instance=" + GetInstanceID()
                + " director=" + (_director != null ? _director.GetInstanceID().ToString() : "NONE"));
            UpdateLabel();
            PublishStageChanged();
        }

        private void SendFeedback(UnityEngine.XR.Interaction.Toolkit.Interactors.XRBaseInputInteractor hand, string verb,
            float amplitude, float duration, AudioClip clip)
        {
            if (hand != null)
            {
                hand.SendHapticImpulse(amplitude, duration);
                Debug.Log("ZIPTIDE: HAPTIC verb=" + verb + " hand=" + hand.gameObject.name
                    + " amp=" + amplitude.ToString("F2") + " sec=" + duration.ToString("F3"));
            }

            if (_feelAudio != null && clip != null)
                _feelAudio.PlayOneShot(clip);
        }

        private void PulseSurface(Renderer renderer, Color baseColor, Color peak, float seconds)
        {
            if (renderer == null) return;
            StopSurfacePulseAndRestore();
            _pulsingRenderer = renderer;
            _pulsingBaseColor = baseColor;
            _surfacePulse = StartCoroutine(PulseSurfaceRoutine(renderer, baseColor, peak, seconds));
        }

        private IEnumerator PulseSurfaceRoutine(Renderer renderer, Color baseColor, Color peak, float seconds)
        {
            float half = Mathf.Max(0.04f, seconds * 0.5f);
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                float p = t < half ? t / half : 1f - (t - half) / half;
                ApplySurfaceColor(renderer, Color.Lerp(baseColor, peak, Mathf.Clamp01(p)));
                yield return null;
            }

            ApplySurfaceColor(renderer, baseColor);
            _surfacePulse = null;
            _pulsingRenderer = null;
        }

        private void StopSurfacePulseAndRestore()
        {
            if (_surfacePulse != null)
            {
                StopCoroutine(_surfacePulse);
                _surfacePulse = null;
            }

            if (_pulsingRenderer != null)
                ApplySurfaceColor(_pulsingRenderer, _pulsingBaseColor);
            _pulsingRenderer = null;
        }

        private static UnityEngine.XR.Interaction.Toolkit.Interactors.XRBaseInputInteractor SelectingController(SelectEnterEventArgs args)
        {
            return args != null ? args.interactorObject as UnityEngine.XR.Interaction.Toolkit.Interactors.XRBaseInputInteractor : null;
        }

        private AudioClip PanelReleaseClip()
        {
            if (_panelReleaseClip == null)
                _panelReleaseClip = BuildStageClip("Repair_PanelRelease", 170f, 95f, 0.11f, 0.22f);
            return _panelReleaseClip;
        }

        private AudioClip PartSeatClip()
        {
            if (_partSeatClip == null)
                _partSeatClip = BuildStageClip("Repair_PartSeat", 260f, 390f, 0.13f, 0.08f);
            return _partSeatClip;
        }

        private AudioClip PowerOnClip()
        {
            if (_powerOnClip == null)
                _powerOnClip = BuildStageClip("Repair_PowerOn", 240f, 660f, 0.28f, 0.04f);
            return _powerOnClip;
        }

        internal static AudioClip BuildStageClip(string name, float fromHz, float toHz,
            float duration, float noiseAmount)
        {
            const int sampleRate = 22050;
            int count = Mathf.CeilToInt(sampleRate * duration);
            var samples = new float[count];
            uint noise = 0x9E3779B9u;
            for (int i = 0; i < count; i++)
            {
                float t = i / (float)sampleRate;
                float p = Mathf.Clamp01(t / duration);
                float frequency = Mathf.Lerp(fromHz, toHz, p);
                float envelope = Mathf.Sin(Mathf.PI * p) * Mathf.Exp(-t * 3.2f);
                float tone = Mathf.Sin(2f * Mathf.PI * frequency * t);
                noise = noise * 1664525u + 1013904223u;
                float n = ((noise >> 8) & 0xFFFFu) / 32768f - 1f;
                samples[i] = Mathf.Clamp((tone * 0.52f + n * noiseAmount) * envelope, -0.72f, 0.72f);
            }

            AudioClip clip = AudioClip.Create(name, count, 1, sampleRate, false);
            clip.SetData(samples, 0);
            return clip;
        }

        private static void DestroyOwnedClip(ref AudioClip clip)
        {
            if (clip == null) return;
            Destroy(clip);
            clip = null;
        }

        private void PublishStageChanged()
        {
            RepairStageSignals.PublishStageSafely(
                StageChanged,
                _stage,
                ex => Debug.LogWarning("ZIPTIDE: REPAIR_STAGE_SUBSCRIBER_FAIL id=" + MachineId
                    + " stage=" + _stage + " reason=" + ex.Message));
        }

        private void UpdateLabel()
        {
            if (_label == null) return;
            if (IsCistern)
            {
                _label.characterSize=.009f;
                _label.text = _stage==RepairStage.Panel ? "1   PULL PANEL" :
                    _stage==RepairStage.Part ? "2   GOLD VALVE > BLUE SLOT" :
                    _stage==RepairStage.Power ? "3   PRESS POWER" : "WATER ONLINE";
                return;
            }
            if (IsGateCoupler)
            {
                _label.characterSize = .012f;
                _label.text = NextRepairHint;
                _label.color = _stage == RepairStage.Part ? Color.cyan :
                    IsRepaired ? RunningColor : new Color(1f,.76f,.25f);
                return;
            }
            string name = string.IsNullOrEmpty(_def.displayName)
                ? (_def.machineId ?? "machine").Replace('_', ' ')
                : _def.displayName;
            switch (_stage)
            {
                case RepairStage.Panel:
                    _label.text = name + "\n< pull the access panel >";
                    break;
                case RepairStage.Part:
                    _label.text = name + "\n< seat the " + (_def.partItemId ?? "part").Replace('_', ' ') + " >";
                    break;
                case RepairStage.Power:
                    _label.text = name + "\n< press the illuminated POWER switch >";
                    break;
                default:
                    _label.text = name + "\nRUNNING";
                    _label.color = RunningColor;
                    break;
            }
        }

        private static void WireManager(UnityEngine.XR.Interaction.Toolkit.Interactables.XRBaseInteractable interactable)
        {
            XRInteractionManager manager = FindObjectOfType<XRInteractionManager>();
            if (manager != null) interactable.interactionManager = manager;
        }

        private static void SettleLooseBody(Rigidbody body, bool useGravity)
        {
            if (body == null) return;
            body.isKinematic = false;
            body.constraints = RigidbodyConstraints.None;
            body.useGravity = useGravity;
            body.linearVelocity = Vector3.zero;
            body.angularVelocity = Vector3.zero;
        }

        private static void StripCollider(GameObject go)
        {
            Collider collider = go.GetComponent<Collider>();
            if (collider == null) return;
            if (Application.isPlaying) Destroy(collider);
            else DestroyImmediate(collider);
        }

        private void Paint(GameObject go, Color color)
        {
            Renderer renderer = go.GetComponent<Renderer>();
            if (renderer == null) return;
            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) shader = Shader.Find("Standard");
            if (shader == null) return;

            var material = new Material(shader);
            SetMaterialColor(material, color);
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;

            if (_ownedMaterials == null)
                _ownedMaterials = new List<Material>(6);
            _ownedMaterials.Add(material);
        }

        private void Tint(Renderer renderer, Color color)
        {
            ApplySurfaceColor(renderer, color);
        }

        private void ApplySurfaceColor(Renderer renderer, Color color)
        {
            if (renderer == null || renderer.sharedMaterial == null) return;
            string property = renderer.sharedMaterial.HasProperty("_BaseColor") ? "_BaseColor" :
                (renderer.sharedMaterial.HasProperty("_Color") ? "_Color" : null);
            if (property == null) return;

            if (_surfaceBlock == null)
                _surfaceBlock = new MaterialPropertyBlock();
            renderer.GetPropertyBlock(_surfaceBlock);
            _surfaceBlock.SetColor(property, color);
            renderer.SetPropertyBlock(_surfaceBlock);
        }

        private static void SetMaterialColor(Material material, Color color)
        {
            if (material == null) return;
            if (material.HasProperty("_BaseColor")) material.SetColor("_BaseColor", color);
            else if (material.HasProperty("_Color")) material.SetColor("_Color", color);
        }
    }
}
