using UnityEngine;
using UnityEngine.SceneManagement;


namespace Ziptide.Gameplay
{
    /// <summary>Finds data-spawned repair parts after JobDirector builds them and attaches the safety rail.</summary>
    public sealed class RepairPartSafetyInstallerRuntime : MonoBehaviour
    {
        private const float InitialScanDelay = 0.2f;
        private const float MaxBackoffSeconds = 10f;

        private static RepairPartSafetyInstallerRuntime _instance;
        private float _nextScan;
        private float _scanInterval = 0.5f;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics()
        {
            _instance = null;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void EnsureInstaller()
        {
            if (_instance != null) return;
            GameObject go = new GameObject("__RepairPartSafetyInstaller");
            Object.DontDestroyOnLoad(go);
            _instance = go.AddComponent<RepairPartSafetyInstallerRuntime>();
        }

        private void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            ScheduleBurstScan();
        }

        private void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            ScheduleBurstScan();
        }

        private void ScheduleBurstScan()
        {
            _scanInterval = 0.5f;
            _nextScan = Time.unscaledTime + InitialScanDelay;
        }

        private void Update()
        {
            if (Time.unscaledTime < _nextScan) return;

            bool attachedAny = false;
            RepairableMachine[] machines = Object.FindObjectsOfType<RepairableMachine>(true);
            if (machines.Length > 0)
            {
                UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable[] grabs =
                    Object.FindObjectsOfType<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>(true);
                for (int i = 0; i < grabs.Length; i++)
                {
                    UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable grab = grabs[i];
                    if (grab == null || !grab.gameObject.name.StartsWith("Part_")) continue;
                    if (grab.GetComponent<RepairPartSafetyRuntime>() != null) continue;

                    RepairableMachine nearest = null;
                    float best = float.MaxValue;
                    for (int j = 0; j < machines.Length; j++)
                    {
                        RepairableMachine machine = machines[j];
                        if (machine == null) continue;
                        float d = Vector3.SqrMagnitude(grab.transform.position - machine.transform.position);
                        if (d < best) { best = d; nearest = machine; }
                    }
                    if (nearest == null || best > 36f) continue;

                    RepairPartSafetyRuntime safety = grab.gameObject.AddComponent<RepairPartSafetyRuntime>();
                    safety.Configure(nearest);
                    attachedAny = true;
                }
            }

            // Back off cleanly when idle so scenes without new parts avoid continuous FindObjectsOfType scans.
            _scanInterval = attachedAny ? 0.5f : Mathf.Min(MaxBackoffSeconds, _scanInterval * 2f);
            _nextScan = Time.unscaledTime + _scanInterval;
        }
    }
}
