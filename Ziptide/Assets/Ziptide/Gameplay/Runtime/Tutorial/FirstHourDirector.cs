using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;
using Ziptide.Content;
using Ziptide.Core;
// FH-S01's adapter lives one namespace deeper than the rest of the tutorial surfaces.
using Ziptide.Gameplay.Tutorial;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// FH-S08 — the first hour's conductor.
    ///
    /// It owns NOTHING. Every verb in the first hour already has an owner: the Home Hub owns the boot
    /// choice, the comfort console owns comfort, RepairableMachine owns repair stages, JobRuntime owns
    /// jobs, TravelCoordinator owns travel, CreatureRuntime owns the disable. This class listens to
    /// those owners, feeds their neutral signals into the pure <see cref="FirstHourProgressCore"/>,
    /// writes back the flags the contract says a completed beat grants, and — only when the player has
    /// visibly stalled — asks RILL for that beat's teaching line by id.
    ///
    /// THE TEACHING LAW: a hint fires only after the beat's authored hesitation interval. A player who
    /// simply does the thing hears nothing at all. The game teaches by waiting, not by narrating.
    ///
    /// Failure is always quiet and non-blocking. A missing contract asset, a missing line library or a
    /// missing owner disables orchestration and logs why; it never blocks base gameplay, never locks
    /// input, and never moves the rig.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class FirstHourDirector : MonoBehaviour
    {
        /// <summary>Profile flag prefix marking one completed beat, so a reload resumes mid-hour.</summary>
        public const string BeatFlagPrefix = "FH_BEAT_";

        /// <summary>The contract's own name for "the tutorial is finished".</summary>
        public const string ContractDoneFlag = "TUTORIAL_DONE";

        private const float RebindDelaySeconds = 0.5f;

        public static FirstHourDirector Instance { get; private set; }

        private FirstHourContractDefinition _contract;
        private FirstHourProgressCore _core;
        private PlayerProfile _profile;
        private bool _bootReadyObserved;
        private RillCompanion _rill;

        private readonly List<RepairableMachine> _machines = new List<RepairableMachine>();
        private readonly List<ZiplineRuntime> _ziplines = new List<ZiplineRuntime>();
        private readonly List<TargetRuntime> _targets = new List<TargetRuntime>();
        private JobRuntime _job;
        private bool _jobWasLive;

        private string _watchedBeatId;
        private float _beatStartedAt;
        private float _rebindAt;
        private bool _disabled;
        private bool _outboundTravelDone;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void EnsureExists()
        {
            if (Instance != null || FindObjectOfType<FirstHourDirector>() != null) return;
            var go = new GameObject("__FirstHourDirector");
            DontDestroyOnLoad(go);
            go.AddComponent<FirstHourDirector>();
        }

        private void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(gameObject); return; }
            Instance = this;
            DontDestroyOnLoad(gameObject);

            _contract = Resources.Load<FirstHourContractDefinition>(
                FirstHourContractDefinition.ResourcesPath);
            if (_contract == null || _contract.beats == null || _contract.beats.Count == 0)
            {
                Disable("contract_missing");
                return;
            }

            _profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            _core = new FirstHourProgressCore(MapBeats(_contract), CompletedBeatIdsFromProfile(_profile));
            if (!_core.IsEnabled)
            {
                Disable(_core.DisabledReasonCode);
                return;
            }

            Debug.Log("ZIPTIDE: FIRST_HOUR_DIRECTOR ready beats=" + _contract.beats.Count
                + " resumedAt=" + (_core.CurrentBeatId ?? "complete"));
            RestoreOutboundEvidence();
            Subscribe();
            OnBeatChanged();
        }

        private void OnDestroy()
        {
            if (Instance == this) Instance = null;
            Unsubscribe();
        }

        // ── Contract → pure core ─────────────────────────────────────────────

        private static IEnumerable<FirstHourProgressBeat> MapBeats(FirstHourContractDefinition contract)
        {
            var mapped = new List<FirstHourProgressBeat>();
            for (int i = 0; i < contract.beats.Count; i++)
            {
                FirstHourBeatDefinition beat = contract.beats[i];
                if (beat == null) continue;
                mapped.Add(new FirstHourProgressBeat(
                    beat.id,
                    beat.required,
                    beat.prerequisites,
                    beat.completionSignal != null ? beat.completionSignal.id : null,
                    beat.setsFlags,
                    beat.hesitationSeconds,
                    beat.rillLine != null ? beat.rillLine.id : null));
            }
            return mapped;
        }

        /// <summary>
        /// A returning save must resume where it stopped, not replay the tutorial. Completed beats are
        /// stored one flag each so the record survives any save-schema change that adds fields.
        /// </summary>
        private static IEnumerable<string> CompletedBeatIdsFromProfile(PlayerProfile profile)
        {
            var done = new List<string>();
            if (profile == null || profile.flags == null) return done;

            for (int i = 0; i < profile.flags.Count; i++)
            {
                string flag = profile.flags[i];
                if (!string.IsNullOrEmpty(flag) && flag.StartsWith(BeatFlagPrefix, StringComparison.Ordinal))
                    done.Add(flag.Substring(BeatFlagPrefix.Length));
            }
            return done;
        }

        // Profile identity, not playerId, is the lifecycle boundary: Load can replace the same
        // player's object with a different saved point. Never retain that object's old core/latches.
        private bool RefreshProfile()
        {
            PlayerProfile current = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            if (ReferenceEquals(_profile, current)) return false;
            _profile = current;
            UnbindSceneOwners();
            FirstHourObservationAdapter.Instance?.CancelBeat();
            _rill = null;
            _outboundTravelDone = false;
            _core = current != null && _contract != null
                ? new FirstHourProgressCore(MapBeats(_contract), CompletedBeatIdsFromProfile(current)) : null;
            RestoreOutboundEvidence();
            _rebindAt = Time.unscaledTime + RebindDelaySeconds;
            OnBeatChanged();
            Debug.Log("ZIPTIDE: FIRST_HOUR_PROFILE_REBOUND beat=" + (_core?.CurrentBeatId ?? "none"));
            return true;
        }

        private void RestoreOutboundEvidence()
        {
            if (_core == null || !_core.IsEnabled || _contract == null) return;
            foreach (var beat in _contract.beats)
                if (beat?.completionSignal?.id == "TRAVEL_W000_TO_W001_COMPLETE" && _core.IsBeatComplete(beat.id))
                    _outboundTravelDone = true;
        }

        private void Disable(string reason)
        {
            _disabled = true;
            Debug.Log("ZIPTIDE: FIRST_HOUR_DIRECTOR_DISABLED reason=" + reason);
        }

        // ── Owner subscriptions ──────────────────────────────────────────────

        private void Subscribe()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;

            HomeHubRuntime.BootPresentationReady += OnBootReady;
            HomeHubRuntime.NewGameProfileCreated += OnNewGameProfile;
            ComfortConsoleRuntime.PresetConfirmed += OnComfortConfirmed;
            FirstHourBunkObjectRuntime.NamedBunkObjectGrabbed += OnBunkObjectGrabbed;
            FirstDestinationHelmRuntime.FirstDestinationSelected += OnFirstDestinationSelected;
            HolsterSocketInteractor.ItemHolstered += OnItemHolstered;
            TravelCoordinator.TravelCompleted += OnTravelCompleted;
            CreatureRuntime.CreatureDisabled += OnCreatureDisabled;
            WristScanner.ScanResultPublished += OnScanResult;

            BindObserver(FirstHourObservationAdapter.Instance);
        }

        private void Unsubscribe()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;

            HomeHubRuntime.BootPresentationReady -= OnBootReady;
            HomeHubRuntime.NewGameProfileCreated -= OnNewGameProfile;
            ComfortConsoleRuntime.PresetConfirmed -= OnComfortConfirmed;
            FirstHourBunkObjectRuntime.NamedBunkObjectGrabbed -= OnBunkObjectGrabbed;
            FirstDestinationHelmRuntime.FirstDestinationSelected -= OnFirstDestinationSelected;
            HolsterSocketInteractor.ItemHolstered -= OnItemHolstered;
            TravelCoordinator.TravelCompleted -= OnTravelCompleted;
            CreatureRuntime.CreatureDisabled -= OnCreatureDisabled;
            WristScanner.ScanResultPublished -= OnScanResult;

            BindObserver(null);

            UnbindSceneOwners();
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            RefreshProfile();
            // Runtime-created machines, ziplines and targets do not exist yet on the frame a scene
            // finishes loading — JobDirector materialises them in its own Start. Rebind a moment later.
            _rebindAt = Time.unscaledTime + RebindDelaySeconds;
        }

        /// <summary>
        /// Per-instance owners cannot be reached through a static event, so they are re-found whenever
        /// a world loads. Every subscription is matched by an unbind first, so a re-entered world can
        /// never double-count a repair stage or a zipline arrival.
        /// </summary>
        private void BindSceneOwners()
        {
            UnbindSceneOwners();

            _machines.AddRange(FindObjectsOfType<RepairableMachine>(true));
            for (int i = 0; i < _machines.Count; i++)
                if (_machines[i] != null) _machines[i].StageChanged += OnRepairStageChanged;

            _ziplines.AddRange(FindObjectsOfType<ZiplineRuntime>(true));
            for (int i = 0; i < _ziplines.Count; i++)
                if (_ziplines[i] != null) _ziplines[i].RideEnded += OnZiplineRideEnded;

            _targets.AddRange(FindObjectsOfType<TargetRuntime>(true));
            for (int i = 0; i < _targets.Count; i++)
                if (_targets[i] != null && _targets[i].OnHit != null)
                    _targets[i].OnHit.AddListener(OnPracticeTargetHit);

            var director = FindObjectOfType<JobDirector>();
            _job = director != null ? director.Runtime : null;
            _jobWasLive = _job != null && _job.Definition != null;
            if (_job != null)
            {
                _job.StepChanged += OnJobStepChanged;
                _job.JobCompleted += OnJobCompleted;
            }

            Debug.Log("ZIPTIDE: FIRST_HOUR_BIND scene=" + SceneManager.GetActiveScene().name
                + " machines=" + _machines.Count + " ziplines=" + _ziplines.Count
                + " targets=" + _targets.Count + " job=" + (_job != null));
        }

        private void UnbindSceneOwners()
        {
            for (int i = 0; i < _machines.Count; i++)
                if (_machines[i] != null) _machines[i].StageChanged -= OnRepairStageChanged;
            _machines.Clear();

            for (int i = 0; i < _ziplines.Count; i++)
                if (_ziplines[i] != null) _ziplines[i].RideEnded -= OnZiplineRideEnded;
            _ziplines.Clear();

            for (int i = 0; i < _targets.Count; i++)
                if (_targets[i] != null && _targets[i].OnHit != null)
                    _targets[i].OnHit.RemoveListener(OnPracticeTargetHit);
            _targets.Clear();

            if (_job != null)
            {
                _job.StepChanged -= OnJobStepChanged;
                _job.JobCompleted -= OnJobCompleted;
                _job = null;
            }
            _jobWasLive = false;
        }

        // ── Signal translation ───────────────────────────────────────────────

        private void OnBootReady(bool canContinue)
        {
            _bootReadyObserved = true;
            RefreshProfile();
            Accept("BOOT_PRESENTATION_READY");
        }

        private void OnNewGameProfile(PlayerProfile profile)
        {
            if (profile == null || SaveSystem.Instance == null || !ReferenceEquals(profile, SaveSystem.Instance.Profile)) return;
            RefreshProfile();
            // The visible Home Hub precedes profile creation. Carry only that actually observed
            // fact into the new profile; no gameplay/teaching beat is fabricated or replayed.
            if (_bootReadyObserved) Accept("BOOT_PRESENTATION_READY");
            Accept("NEW_GAME_PROFILE_CREATED");
        }
        private void OnComfortConfirmed(ComfortPreset preset) => Accept("COMFORT_PRESET_CONFIRMED");
        private void OnBunkObjectGrabbed(string itemId) => Accept("NAMED_BUNK_OBJECT_GRABBED");
        private void OnFirstDestinationSelected(string destination) => Accept("HELM_FIRST_DESTINATION_SELECTED");
        private void OnItemHolstered(string itemId) => Accept("ITEM_HOLSTERED");
        private void OnPracticeTargetHit() => Accept("FIRST_PRACTICE_TARGET_HIT");

        private void OnTravelCompleted(string sceneName)
        {
            RefreshProfile();
            if (string.IsNullOrEmpty(sceneName)) return;
            if (sceneName == ZiptideConstants.SceneToxicCity)
            {
                _outboundTravelDone = true;
                Accept("TRAVEL_W000_TO_W001_COMPLETE");
            }
            else if (sceneName == ZiptideConstants.SceneW000 && _outboundTravelDone)
            {
                Accept("TRAVEL_W001_TO_W000_COMPLETE");
            }
        }

        private void OnRepairStageChanged(RepairStage stage)
        {
            switch (stage)
            {
                case RepairStage.Part: Accept("FIRST_MACHINE_ACCESS_OPENED"); break;   // panel pulled
                case RepairStage.Power: Accept("FIRST_REPAIR_PART_SEATED"); break;     // part seated
                case RepairStage.Running: Accept("FIRST_MACHINE_POWERED"); break;      // power pressed
            }
        }

        private void OnZiplineRideEnded(string reason, float seconds)
        {
            // Only a completed ride counts. Letting go halfway is not learning the verb.
            if (reason == "arrived") Accept("FIRST_JOB_ZIPLINE_USED");
        }

        private void OnJobStepChanged()
        {
            if (RefreshProfile()) return;
            bool live = _job != null && _job.Definition != null;
            _jobWasLive = live;
            if (live) ReconcileCityJob(SceneManager.GetActiveScene().name);
        }

        // A kiosk can start the job before the delayed scene bind, or during arrival.
        // Reconcile only the still-bound city contract, never an unrelated live job.
        private void ReconcileCityJob(string scene)
        {
            if (scene == ZiptideConstants.SceneToxicCity && _jobWasLive &&
                _job?.Definition?.jobId == "toxiccity_contract" && IsWaitingFor("FIRST_JOB_ACCEPTED"))
                Accept("FIRST_JOB_ACCEPTED");
        }

        internal bool IsWaitingFor(string signal)
        {
            RefreshProfile();
            return !_disabled && _profile != null && _core != null && _core.CurrentSignalId == signal;
        }

        private void OnJobCompleted() => Accept("FIRST_JOB_REWARD_ROUTED");

        /// <summary>
        /// The scan beat completes on a REAL pulse that actually contained the faulty machine — not on
        /// waving the wrist at nothing. The scanner publishes empty pulses too, and those must not
        /// teach the player that scanning worked.
        /// </summary>
        private void OnScanResult(WristScanResult result)
        {
            if (result == null) return;
            for (int i = 0; i < result.Targets.Count; i++)
            {
                var machine = result.Targets[i].Source as RepairableMachine;
                if (machine != null && !machine.IsRepaired)
                {
                    Accept("FIRST_MACHINE_FAULT_SCANNED");
                    return;
                }
            }
        }

        /// <summary>
        /// The encounter beat belongs to THE signature creature. A swarm bug falling over on the far
        /// side of the canal is not the player resolving their first encounter, and letting it count
        /// would quietly skip the beat the whole scene was staged for.
        /// </summary>
        private void OnCreatureDisabled(CreatureRuntime creature)
        {
            if (creature == null) return;

            var orchestrator = FirstHourW001Orchestrator.Instance;
            if (orchestrator != null && orchestrator.Signature != null && orchestrator.Signature != creature)
                return;

            Accept("SIGNATURE_CREATURE_REDIRECTED_OR_DISABLED");
        }

        // ── The core loop ────────────────────────────────────────────────────

        /// <summary>
        /// Hand one owner signal to the pure core. Everything the core rejects — early, unknown,
        /// duplicate — is a deliberate no-op: an owner is always allowed to fire, and the contract
        /// decides whether it means anything yet.
        /// </summary>
        public void Accept(string signalId)
        {
            // If a departing owner discovers replacement, drop its in-flight signal. Explicit
            // boot/New Game/travel handlers synchronize before delivering their authoritative event.
            if (RefreshProfile() || _profile == null || _disabled || _core == null) return;

            FirstHourSignalResult result = _core.AcceptSignal(signalId);
            if (!result.Advanced) return;

            PersistBeat(result.CompletedBeatId);
            GrantFlags(result.GrantedFlags);

            Debug.Log("ZIPTIDE: FIRST_HOUR_BEAT done=" + result.CompletedBeatId
                + " signal=" + signalId + " next=" + (result.CurrentBeatId ?? "complete"));

            if (result.IsComplete)
                Debug.Log("ZIPTIDE: FIRST_HOUR_COMPLETE beats=" + _core.CompletedBeatIds.Count);

            OnBeatChanged();
        }

        private void PersistBeat(string beatId)
        {
            if (string.IsNullOrEmpty(beatId)) return;
            _profile?.SetFlag(BeatFlagPrefix + beatId);
        }

        private void GrantFlags(IReadOnlyList<string> flags)
        {
            if (flags == null || flags.Count == 0) return;
            PlayerProfile profile = _profile;
            if (profile == null) return;

            for (int i = 0; i < flags.Count; i++)
            {
                string flag = flags[i];
                if (string.IsNullOrEmpty(flag)) continue;
                profile.SetFlag(flag);

                // The contract speaks its own vocabulary; the rest of the game reads ZiptideFlags.
                // This is the ONE translation between them.
                if (flag == ContractDoneFlag) profile.SetFlag(ZiptideFlags.TUTORIAL_COMPLETE);
            }
        }

        private FirstHourObservationAdapter _observer;

        // The adapter may be created after the director or replaced across a scene change.
        // Subscribe before arming a one-shot observation and detach from the exact old source.
        private void BindObserver(FirstHourObservationAdapter next)
        {
            if (ReferenceEquals(_observer, next)) return;
            if (!ReferenceEquals(_observer, null)) _observer.SignalCompleted -= Accept;
            _observer = next;
            if (_observer != null) _observer.SignalCompleted += Accept;
        }

        private void OnBeatChanged()
        {
            _watchedBeatId = _core != null ? _core.CurrentBeatId : null;
            _beatStartedAt = Time.unscaledTime;

            // Hand the observation beats to their adapter — it owns look/move/arrival measurement.
            var adapter = FirstHourObservationAdapter.Instance;
            BindObserver(adapter);
            if (adapter == null) return;
            if (string.IsNullOrEmpty(_watchedBeatId) || !adapter.BeginBeat(_watchedBeatId)) adapter.CancelBeat();
        }

        private void Update()
        {
            RefreshProfile();
            if (_profile == null || _disabled || _core == null) return;

            if (_rebindAt > 0f && Time.unscaledTime >= _rebindAt)
            {
                _rebindAt = 0f;
                BindSceneOwners();
                OnBeatChanged();
            }

            if (_jobWasLive && _core.CurrentSignalId == "FIRST_JOB_ACCEPTED")
                ReconcileCityJob(SceneManager.GetActiveScene().name);

            // The beat can change without a signal we heard (a save restore, a blocked prerequisite
            // clearing), so keep the hesitation clock honest.
            string current = _core.CurrentBeatId;
            if (current != _watchedBeatId || !ReferenceEquals(_observer, FirstHourObservationAdapter.Instance))
                OnBeatChanged();

            if (!_core.ShouldOfferHint(Time.unscaledTime - _beatStartedAt)) return;
            if(current=="FH_COMFORT_CONSOLE" && SceneManager.GetActiveScene().name!=ZiptideConstants.SceneW000) return;
            DeliverHint();
        }

        private void DeliverHint()
        {
            string lineId = _core.CurrentHintLineId;
            if (string.IsNullOrEmpty(lineId)) return;

            if (_rill == null) _rill = FindObjectOfType<RillCompanion>();
            if (_rill == null) return; // try again next frame; the rig may still be assembling

            if (_rill.SayById(lineId))
                Debug.Log("ZIPTIDE: FIRST_HOUR_HINT beat=" + _core.CurrentBeatId + " line=" + lineId);
            else
                Debug.Log("ZIPTIDE: FIRST_HOUR_HINT_SKIPPED beat=" + _core.CurrentBeatId
                    + " line=" + lineId + " reason=already_said_or_missing");

            // Latch either way: a line already said on this save must not re-arm every frame.
            _core.MarkHintDelivered();
        }
    }
}
