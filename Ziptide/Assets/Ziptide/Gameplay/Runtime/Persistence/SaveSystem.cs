using System.IO;
using UnityEngine;
using Ziptide.Core;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// Owns the live <see cref="PlayerProfile"/> and persists it to disk as JSON in
    /// Application.persistentDataPath. Lives beside TravelCoordinator / AudioDirector as a
    /// DontDestroyOnLoad singleton, self-bootstrapped by <see cref="EnsureExists"/> (no scene edit).
    ///
    /// Save points: app pause, app quit, and every scene travel (TravelCoordinator calls
    /// <see cref="AutosaveNow"/> before the departing scene unloads — HARDWIRING Phase 0.1).
    /// The pure serialize/migrate logic lives in Ziptide.Core.ProfileSerializer and is covered by
    /// EditMode tests, so this layer is verified headlessly.
    /// </summary>
    public class SaveSystem : MonoBehaviour
    {
        public static SaveSystem Instance { get; private set; }

        private const string FileName = "profile.json";
        private const string GoName = "SaveSystem";

        public PlayerProfile Profile { get; private set; }

        /// <summary>Participants capture pending state before every write, including pause/quit/travel.
        /// Throwing aborts the write; participants must not recursively invoke Save.</summary>
        public event System.Action BeforeSave;
        private bool _saving;

        public bool Practice { get; private set; }
        public static string SavePath => Path.Combine(Application.persistentDataPath,
            Instance && Instance.Practice ? "cinder-practice.json" : FileName);
        public bool BeginCinderPractice()
        {
            if(Practice) return true;
            if(Application.identifier!="com.terrymaloney.ziptest" || Profile==null ||
               UnityEngine.SceneManagement.SceneManager.GetActiveScene().name!=ZiptideConstants.SceneSandbox ||
               !ReferenceEquals(RecoveryRuntimeGate.ActiveProfile,RecoveryExposureProfiles.FullDevelopment) ||
               !RecoveryRuntimeGate.Allows(RecoveryFeatureId.DevWarpBoard) || !TrySave()) return false;
            if(!ProfileSerializer.TryDeserialize(ProfileSerializer.Serialize(Profile),out var copy)) return false;
            Practice=true;
            Profile=copy;
            Debug.Log("ZIPTIDE: CINDER_PRACTICE isolated="+SavePath);
            return true;
        }

        /// <summary>
        /// True only when the atomic save store can supply a valid main or backup profile. Merely
        /// finding a corrupt file is not enough to expose Continue on the cold-boot surface.
        /// </summary>
        public static bool HasExistingProfile
        {
            get
            {
                string json = SaveFileStore.ReadBestVersion(
                    SavePath,
                    text => ProfileSerializer.TryDeserialize(text, out _),
                    out _);
                return json != null;
            }
        }

        /// <summary>
        /// Self-bootstrap: guarantee a live profile exists at runtime without editing the _Boot scene.
        /// Creates the DontDestroyOnLoad singleton on first scene load if one wasn't placed manually.
        /// The Awake dup-guard makes this safe even if SaveSystem is later added to _Boot. Lets the
        /// economy/bounty payout use SaveSystem.Instance.Profile from anywhere.
        /// </summary>
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void EnsureExists()
        {
            if (Instance != null) return;
            var go = new GameObject(GoName);
            go.AddComponent<SaveSystem>();
            Debug.Log("ZIPTIDE: SAVE_BOOTSTRAP (auto-created live profile holder)");
        }

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Debug.Log("ZIPTIDE: DUP_SINGLETON name=" + GoName);
                Destroy(gameObject);
                return;
            }
            Instance = this;
            DontDestroyOnLoad(gameObject);
            Load();
        }

        /// <summary>Load the newest COMPLETE profile version: main file, else the .bak the atomic
        /// writer keeps (a mid-write battery death can no longer wipe progress), else fresh.</summary>
        public void Load()
        {
            string json = SaveFileStore.ReadBestVersion(SavePath,
                text => ProfileSerializer.TryDeserialize(text, out _), out bool fromBackup);

            if (fromBackup)
                Debug.LogWarning("ZIPTIDE: SAVE_RECOVERED_FROM_BACKUP — main profile was corrupt, " +
                                 "the previous good version was restored");
            else if (json == null && File.Exists(SavePath))
                Debug.LogWarning("ZIPTIDE: SAVE_CORRUPT — profile and backup both unreadable, starting fresh");

            Profile = ProfileSerializer.Deserialize(json);
            Debug.Log("ZIPTIDE: SAVE_LOAD playerId=" + Profile.playerId +
                      " resources=" + Profile.resources.Count + " flags=" + Profile.flags.Count);
        }

        /// <summary>
        /// Explicit player-facing New Game command. It replaces the live profile through the existing
        /// serializer/atomic writer and intentionally leaves device-level PlayerPrefs untouched.
        /// </summary>
        public PlayerProfile StartNewProfile()
        {
            Profile = ProfileSerializer.NewProfile();
            Save();
            Debug.Log("ZIPTIDE: SAVE_NEW_PROFILE playerId=" + Profile.playerId);
            return Profile;
        }

        /// <summary>Compatibility entry point for existing pause, quit and gameplay callers.</summary>
        public void Save() { TrySave(); }

        /// <summary>True only after the profile writer completes successfully. Failure keeps
        /// live progress available for retry and does not advance the last successful save time.</summary>
        public bool TrySave()
        {
            if (_saving) return false;
            _saving = true;
            try
            {
                if (Profile == null) Profile = ProfileSerializer.NewProfile();
                if (SaveFileStore.TryWriteProfile(SavePath, Profile,
                    System.DateTimeOffset.UtcNow.ToUnixTimeSeconds(), out string error,
                    () => BeforeSave?.Invoke()))
                {
                    Debug.Log("ZIPTIDE: SAVE_OK path=" + SavePath);
                    return true;
                }
                Debug.LogWarning("ZIPTIDE: SAVE_FAIL " + error);
                return false;
            }
            finally { _saving = false; }
        }

        private void OnApplicationPause(bool paused) { if (paused) Save(); }
        private void OnApplicationQuit() { Save(); }

        /// <summary>
        /// Guarded autosave for hot paths (scene travel). Never throws and no-ops without a live
        /// instance, so a save hiccup can never strand the caller (the boot-strand class of bug).
        /// </summary>
        public static void AutosaveNow(string reason) { TryAutosaveNow(reason); }

        /// <summary>Result-bearing autosave. False means no live saver or unsuccessful save;
        /// SAVE_AUTOSAVE is emitted only after a successful write.</summary>
        public static bool TryAutosaveNow(string reason)
        {
            if (Instance == null) return false;
            try
            {
                if (!Instance.TrySave()) return false;
                Debug.Log("ZIPTIDE: SAVE_AUTOSAVE reason=" + reason);
                return true;
            }
            catch (System.Exception e)
            {
                Debug.LogWarning("ZIPTIDE: SAVE_FAIL reason=" + reason + " " + e.Message);
                return false;
            }
        }
    }
}
