using System.Collections.Generic;
using UnityEngine;
using Ziptide.Content;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// Scene-level owner of JobRuntime. References WorldPackDefinition, updates ObjectiveBoard, creates spawn markers, and wires DispatchKiosk and delivery/target callbacks.
    /// </summary>
    public partial class JobDirector : MonoBehaviour
    {
        [Tooltip("World pack for this scene (jobs + spawn markers).")]
        [SerializeField] private WorldPackDefinition worldPack;

        [Tooltip("Optional: assign or will be found by name.")]
        [SerializeField] private ObjectiveBoard objectiveBoard;

        [Tooltip("Optional: assign or will be found by name.")]
        [SerializeField] private DispatchKiosk dispatchKiosk;

        private JobRuntime _runtime = new JobRuntime();
        private readonly List<Transform> _markerTransforms = new List<Transform>();
        private readonly Dictionary<string, Transform> _resolvedMarkers = new Dictionary<string, Transform>();
        private readonly HashSet<string> _reportedMissingMarkers = new HashSet<string>();
        private Transform _playerTransform;
        private float _goToCheckTimer;

        public JobRuntime Runtime => _runtime;
        public WorldPackDefinition WorldPack => worldPack;

        private void Start()
        {
            if (worldPack == null) return;

            // Fail-loud pack sanity check — bad data (empty ids, null steps) logs instead of silently
            // no-opping jobs. Warnings only; the world still runs so a data slip can't brick a build.
            var issues = WorldPackValidator.Validate(worldPack);
            for (int i = 0; i < issues.Count; i++)
                Debug.LogWarning("ZIPTIDE: PACK_VALIDATION_FAIL pack=" + worldPack.packId + " issue=" + issues[i]);

            // Non-blocking story-gate diagnostic: if the player reached this world without its required
            // flags, log it (don't yank them mid-scene — enforcement belongs at the travel/offer UI, which
            // touches the locked travel contract). Helps catch out-of-order travel during testing.
            var profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            string missing = WorldGating.FirstMissingRequirement(worldPack, profile);
            if (missing != null)
                Debug.Log("ZIPTIDE: WORLD_LOCKED world=" + worldPack.packId + " missingFlag=" + missing);

            InitializeMissionCheckpoint();
            _playerTransform = GetPlayerTransform();
            CreateSpawnMarkers();
            CreateCollectibles();
            CreateChoices();
            CreateMachines();
            CreateMines();
            CreateGardens();
            CreateBuildSockets();
            // HARDWIRING 4.1i (automation lane, announced append): belt pads are pack data like
            // mines/gardens — the spawner owns all logic, this stays a one-line seam.
            BeltPadSpawner.CreateAll(worldPack, transform, gameObject.scene.name);
            EnsureBoardAndKiosk();
            _runtime.StepChanged += OnStepChanged;
            _runtime.JobCompleted += OnJobCompleted;
            DroneRuntime.OnDroneDisabled += OnDroneDisabled;
            OnStepChanged();
        }

        private void OnDestroy()
        {
            UnbindMissionCheckpoint();
            _runtime.StepChanged -= OnStepChanged;
            _runtime.JobCompleted -= OnJobCompleted;
            DroneRuntime.OnDroneDisabled -= OnDroneDisabled;
        }

        private void Update()
        {
            if (worldPack == null || _playerTransform == null) return;
            _goToCheckTimer -= Time.deltaTime;
            if (_goToCheckTimer <= 0f)
            {
                _goToCheckTimer = 0.3f;
                CheckGoToMarker();
            }
        }

        /// <summary>
        /// Called by DispatchKiosk when player accepts a job. Starts the given job by index.
        /// </summary>
        public void StartJobByIndex(int index)
        {
            if (worldPack == null || worldPack.jobs == null || index < 0 || index >= worldPack.jobs.Count) return;
            if (UsesMissionCheckpoints)
            {
                if (!MissionProfileIsCurrent()) return;
                _mission.StartOrResume();
                PersistMissionCheckpoint();
            }
            else _runtime.StartJob(worldPack.jobs[index]);
        }

        /// <summary>
        /// Called by DeliveryCradleSocketInteractor when an item is placed.
        /// </summary>
        public void ReportDeliver(string socketId, string itemId)
        {
            if (UsesMissionCheckpoints && !MissionProfileIsCurrent()) return;
            _runtime.ReportDeliver(socketId, itemId);
            PersistMissionCheckpoint();
        }

        /// <summary>
        /// Called by JobTarget when a target is hit.
        /// </summary>
        public void ReportTargetHit()
        {
            if (UsesMissionCheckpoints && !MissionProfileIsCurrent()) return;
            _runtime.ReportTargetHit();
            PersistMissionCheckpoint();
        }

        /// <summary>
        /// Called when player collects an item (e.g. Collectible with ItemRuntime grabbed). For CollectItemIdCountStep.
        /// </summary>
        public void ReportCollect(string itemId)
        {
            if (UsesMissionCheckpoints) return; // persistent pickups report their placement identity
            _runtime.ReportCollect(itemId);
        }

        /// <summary>
        /// Called by RepairableMachine when its final repair stage completes. For RepairMachineCountStep.
        /// </summary>
        public void ReportRepair(string machineId)
        {
            // DS-10 evidence (log-only): pins WHICH director instance forwarded the repair — a
            // duplicate director/runtime pair is one of the candidate divergence causes.
            Debug.Log("ZIPTIDE: REPAIR_TRACE hop=director id=" + GetInstanceID()
                + " machine=" + machineId + " scene=" + gameObject.scene.name);
            if (UsesMissionCheckpoints)
            {
                if (!MissionProfileIsCurrent()) return;
                _mission.SetRepairStage(machineId, (int)RepairStage.Running);
                PersistMissionCheckpoint();
            }
            else _runtime.ReportRepair(machineId);
        }

        private void OnDroneDisabled(DroneRuntime drone)
        {
            if (UsesMissionCheckpoints && !MissionProfileIsCurrent()) return;
            _runtime.ReportDroneDisabled();
            PersistMissionCheckpoint();
        }

        private void CreateSpawnMarkers()
        {
            if (worldPack.spawnMarkers == null) return;
            var root = new GameObject("SpawnMarkers");
            root.transform.SetParent(transform);
            foreach (var m in worldPack.spawnMarkers)
            {
                var go = new GameObject("Marker_" + m.markerId);
                go.transform.SetParent(root.transform);
                go.transform.localPosition = m.localPosition;
                go.transform.localEulerAngles = m.localEulerAngles;
                _markerTransforms.Add(go.transform);
            }
        }

        // Materialize the pack's build sockets at runtime (built machines persist as MineStates).
        private void CreateBuildSockets()
        {
            if (worldPack.sockets == null || worldPack.sockets.Count == 0) return;
            var root = new GameObject("BuildSockets");
            root.transform.SetParent(transform);
            string worldId = gameObject.scene.name;
            foreach (var s in worldPack.sockets)
            {
                if (s == null) continue;
                var go = new GameObject("Socket_" + s.id);
                go.transform.SetParent(root.transform);
                go.transform.localPosition = s.localPosition;
                go.AddComponent<BuildSocketRuntime>().Init(s, worldId);
            }
        }

        // Materialize the pack's garden planters at runtime (bound to this world's PlotState save).
        private void CreateGardens()
        {
            if (worldPack.gardens == null || worldPack.gardens.Count == 0) return;
            var root = new GameObject("Gardens");
            root.transform.SetParent(transform);
            string worldId = gameObject.scene.name; // same key WorldRuntime uses for ECON_RESOLVE
            GameObject first = null;
            foreach (var g in worldPack.gardens)
            {
                if (g == null) continue;
                var go = new GameObject("Garden_" + g.id);
                go.transform.SetParent(root.transform);
                go.transform.localPosition = g.localPosition;
                go.AddComponent<GardenPlotRuntime>().Init(g, worldId);
                if (first == null) first = go;
                Debug.Log("ZIPTIDE: GARDEN_SPAWNED id=" + g.id + " pos=" + go.transform.position.ToString("F1"));
            }
            // Test Day 1: gardens existed but were invisible in practice — a soft green beacon
            // marks the first plot of each world so the system is discoverable.
            if (first != null) ObjectiveBeacon.Attach(first, new Color(0.4f, 0.9f, 0.45f), 9f);
        }

        // Materialize the pack's placed extractors at runtime (bound to this world's idle-economy save).
        private void CreateMines()
        {
            if (worldPack.mines == null || worldPack.mines.Count == 0) return;
            var root = new GameObject("Mines");
            root.transform.SetParent(transform);
            string worldId = gameObject.scene.name; // same key WorldRuntime uses for ECON_RESOLVE
            foreach (var m in worldPack.mines)
            {
                if (m == null) continue;
                var go = new GameObject("Mine_" + m.id);
                go.transform.SetParent(root.transform);
                go.transform.localPosition = m.localPosition;
                go.AddComponent<MiningRigRuntime>().Init(m, worldId);
            }
        }

        // Materialize the pack's repairable machines at runtime (same pure-data pattern as the markers).
        private void CreateMachines()
        {
            if (worldPack.machines == null || worldPack.machines.Count == 0) return;
            var root = new GameObject("Machines");
            root.transform.SetParent(transform);
            foreach (var m in worldPack.machines)
            {
                if (m == null) continue;
                var go = new GameObject("Machine_" + m.machineId);
                go.transform.SetParent(root.transform);
                go.transform.localPosition = m.localPosition;
                var machine = go.AddComponent<RepairableMachine>();
                machine.Init(m, this);
                BindMissionMachine(machine);
                // PORTAL SLICE: a machine with an authored strut brace waits for it (after the stage
                // restore above, so a machine already opened comes back braced).
                StrutBraceRuntime.AttachTo(machine);
            }
        }

        // Materialize the pack's choice set-pieces at runtime (same pure-data pattern as the markers).
        private void CreateChoices()
        {
            if (worldPack.choices == null || worldPack.choices.Count == 0) return;
            var root = new GameObject("Choices");
            root.transform.SetParent(transform);
            foreach (var c in worldPack.choices)
            {
                if (c == null) continue;
                var go = new GameObject("Choice_" + c.choiceId);
                go.transform.SetParent(root.transform);
                go.transform.localPosition = c.localPosition;
                go.AddComponent<ChoiceStation>().Init(c);
            }
        }

        // Materialize the pack's collectible pickups at runtime (same pure-data pattern as the
        // spawn markers — no scene objects, survives world regeneration).
        private void CreateCollectibles()
        {
            if (worldPack.collectibles == null || worldPack.collectibles.Count == 0) return;
            var root = new GameObject("Collectibles");
            root.transform.SetParent(transform);
            foreach (var c in worldPack.collectibles)
            {
                if (c == null) continue;
                if (_mission == null || !_mission.IsConsumed(c.placementId))
                {
                    var go = new GameObject("Collectible_" + c.itemId);
                    go.transform.SetParent(root.transform);
                    go.transform.localPosition = c.localPosition + Vector3.up * 0.9f; // hover at grab height
                    go.AddComponent<CollectibleRuntime>().Init(c, this);
                }

                // A fragment pickup gets a playback console beside it — the de-garble device lives
                // where the recording was found. Re-visits show the message clearer as tiers rise.
                if (!string.IsNullOrEmpty(c.flagOnCollect) && c.flagOnCollect.StartsWith("FRAGMENT_"))
                {
                    var console = new GameObject("TransmissionConsole_" + c.itemId);
                    console.transform.SetParent(root.transform);
                    console.transform.localPosition = c.localPosition + new Vector3(1.5f, 0f, 0f);
                    console.AddComponent<TransmissionConsole>();
                }
            }
        }

        private void CheckGoToMarker()
        {
            var step = _runtime.GetCurrentStep() as GoToMarkerStepDefinition;
            if (step == null) return;

            Transform marker = ResolveMarker(step.markerId);
            if (marker == null) return;

            float dist = Vector3.Distance(_playerTransform.position, marker.position);
            if (dist <= step.arriveDistance)
            {
                if (UsesMissionCheckpoints && !MissionProfileIsCurrent()) return;
                _runtime.ReportGoToArrived(step.markerId);
                PersistMissionCheckpoint();
            }
        }

        /// <summary>
        /// Find the transform a <c>GoToMarker</c> step means. Pack-declared markers win; authored
        /// scene markers are the fallback.
        ///
        /// ⚠ WHY THE FALLBACK EXISTS. This used to search only <see cref="_markerTransforms"/> — the
        /// markers this director creates from <c>worldPack.spawnMarkers</c>. But world builders also
        /// author <c>Marker_&lt;id&gt;</c> objects straight into the scene (hero-building interiors,
        /// berths, POIs), and those are never in the pack. ToxicCity shipped with exactly ONE pack
        /// marker (<c>player</c>) while its contract's steps pointed at <c>dispatch_inside</c>,
        /// <c>relay_node</c> and <c>shipyard_office</c> — objects that were right there in the scene.
        /// Three of the first level's four contract steps could therefore never complete, which also
        /// meant <c>toxiccity_complete</c> was never granted and W002 stayed locked forever. The step
        /// data was right, the scene was right, and the lookup silently returned null.
        ///
        /// Resolution is cached per id, and an unresolvable id is reported ONCE as a loud diagnostic
        /// rather than stalling in silence.
        /// </summary>
        public Transform ResolveMarker(string markerId)
        {
            if (string.IsNullOrEmpty(markerId)) return null;

            if (_resolvedMarkers.TryGetValue(markerId, out var cached) && cached != null)
                return cached;

            string wanted = "Marker_" + markerId;

            for (int i = 0; i < _markerTransforms.Count; i++)
            {
                var t = _markerTransforms[i];
                if (t != null && t.name == wanted)
                {
                    _resolvedMarkers[markerId] = t;
                    return t;
                }
            }

            var roots = gameObject.scene.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
            {
                var found = FindDescendantNamed(roots[i].transform, wanted);
                if (found == null) continue;
                _resolvedMarkers[markerId] = found;
                Debug.Log("ZIPTIDE: JOB_MARKER_RESOLVED id=" + markerId + " source=scene");
                return found;
            }

            if (_reportedMissingMarkers.Add(markerId))
                Debug.LogWarning("ZIPTIDE: JOB_MARKER_MISSING id=" + markerId
                    + " pack=" + (worldPack != null ? worldPack.packId : "?")
                    + " scene=" + gameObject.scene.name
                    + " — this step can never complete.");

            return null;
        }

        private static Transform FindDescendantNamed(Transform root, string wanted)
        {
            if (root == null) return null;
            if (root.name == wanted) return root;
            for (int i = 0; i < root.childCount; i++)
            {
                var found = FindDescendantNamed(root.GetChild(i), wanted);
                if (found != null) return found;
            }
            return null;
        }

        private void EnsureBoardAndKiosk()
        {
            if (objectiveBoard == null)
                objectiveBoard = FindObjectOfType<ObjectiveBoard>();
            if (objectiveBoard != null)
                objectiveBoard.Bind(this);

            if (dispatchKiosk == null)
                dispatchKiosk = FindObjectOfType<DispatchKiosk>();
            if (dispatchKiosk != null)
                dispatchKiosk.Bind(this);
        }

        private void OnStepChanged()
        {
            if (objectiveBoard != null)
                objectiveBoard.RefreshText();
        }

        private void OnJobCompleted()
        {
            if (objectiveBoard != null)
                objectiveBoard.RefreshText();

            if (UsesMissionCheckpoints) return; // commit once the full physical/logical event has settled

            // Pay the job's reward + set its completion flag into the live profile. Uses Architect's
            // JobRewards.Grant + the self-bootstrapping SaveSystem (so no _Boot edit needed). This is the
            // one runtime call that makes the Toxic City bounty actually pay.
            var profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            if (profile != null && _runtime.Definition != null)
            {
                JobRewards.Grant(_runtime.Definition, profile);
                Debug.Log("ZIPTIDE: JOB_REWARD_GRANTED job=" + _runtime.Definition.jobId);

                // World-level story flags (RILL beat + Signal threshold + W###_COMPLETE) that a single
                // job completionFlag can't all carry. Granted when the world's contract finishes.
                int worldFlags = WorldGating.GrantWorldFlags(worldPack, profile);
                if (worldFlags > 0)
                    Debug.Log("ZIPTIDE: WORLD_FLAGS_GRANTED world=" +
                              (worldPack != null ? worldPack.packId : "?") + " count=" + worldFlags);

                // A grant may have included a FRAGMENT_T#_FOUND — re-derive the Transmission clarity
                // tier so the de-garble UI always reads a consistent value.
                int clarity = Ziptide.Core.TransmissionProgress.SyncClarityFlags(profile);
                if (clarity > 0)
                    Debug.Log("ZIPTIDE: TRANSMISSION_CLARITY tier=" +
                              Ziptide.Core.TransmissionProgress.ComputeTier(profile));
            }
        }

        private Transform GetPlayerTransform()
        {
            var xr = GameObject.Find("XR Origin");
            if (xr != null) return xr.transform;
            var cam = Camera.main;
            if (cam != null) return cam.transform;
            return transform;
        }
    }
}
