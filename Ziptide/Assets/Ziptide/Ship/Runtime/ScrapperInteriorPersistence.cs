using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit;
using Ziptide.Content;
using Ziptide.Core;
using Ziptide.Gameplay;

namespace Ziptide.Ship
{
    /// <summary>
    /// Wires the SLV-01 Scrapper's interior cargo/quarters <see cref="UnityEngine.XR.Interaction.Toolkit.Interactors.XRSocketInteractor"/>
    /// racks and onboard hydroponics growing bay to Ziptide's persistent profile &amp; garden systems
    /// across scene transitions.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class ScrapperInteriorPersistence : MonoBehaviour
    {
        public const string ShipWorldId = "slv01_scrapper";
        public const string RackFlagPrefix = "SLV01_RACK|";

        [Serializable]
        public sealed class RackSlot
        {
            public string slotId;
            public UnityEngine.XR.Interaction.Toolkit.Interactors.XRSocketInteractor socket;
        }

        [Header("Persistent Cargo & Quarters Racks")]
        [SerializeField] private List<RackSlot> rackSlots = new List<RackSlot>();

        [Header("Onboard Hydroponics Growing Bay")]
        [SerializeField] private Transform[] planterAnchors = Array.Empty<Transform>();
        [SerializeField] private string[] defaultPlantIds = { "glow_cap", "foam_berry", "fuel_gourd" };

        private readonly List<GardenPlotRuntime> _hydroPlots = new List<GardenPlotRuntime>();
        private XRInteractionManager _interactionManager;
        private bool _restoring;

        public IReadOnlyList<RackSlot> RackSlots => rackSlots;
        public IReadOnlyList<GardenPlotRuntime> HydroPlots => _hydroPlots;

        private void Awake()
        {
            ResolveAnchorsIfEmpty();
        }

        private void Start()
        {
            _interactionManager = FindObjectOfType<XRInteractionManager>();
            BindRackEvents();
            InitHydroponicsBay();
            StartCoroutine(RestoreAfterSceneSettle());
        }

        private void OnDestroy()
        {
            UnbindRackEvents();
        }

        private IEnumerator RestoreAfterSceneSettle()
        {
            yield return null;
            RestoreRacksFromProfile(SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null);
        }

        /// <summary>Initializes the 3 onboard hydroponics beds against the persistent ship world state.</summary>
        public void InitHydroponicsBay()
        {
            ResolveAnchorsIfEmpty();
            _hydroPlots.Clear();
            for (int i = 0; i < planterAnchors.Length; i++)
            {
                Transform anchor = planterAnchors[i];
                if (anchor == null) continue;

                GardenPlotRuntime plot = anchor.GetComponent<GardenPlotRuntime>();
                if (plot == null) plot = anchor.gameObject.AddComponent<GardenPlotRuntime>();

                string plantId = i < defaultPlantIds.Length && !string.IsNullOrEmpty(defaultPlantIds[i])
                    ? defaultPlantIds[i]
                    : "glow_cap";

                var def = new GardenSpawnDefinition
                {
                    id = "slv01_hydro_" + i,
                    plantId = plantId,
                    localPosition = anchor.localPosition,
                    hazardStrength01 = 0f,
                };
                plot.Init(def, ShipWorldId);
                _hydroPlots.Add(plot);
            }
            Debug.Log("ZIPTIDE: SCRAPPER_HYDROPONICS_READY beds=" + _hydroPlots.Count + " world=" + ShipWorldId);
        }

        /// <summary>Persists all currently socketed rack items onto the active <see cref="PlayerProfile"/>.</summary>
        public void SaveRacksToProfile(PlayerProfile profile)
        {
            if (profile == null) return;
            if (profile.flags == null) profile.flags = new List<string>();

            profile.flags.RemoveAll(f => !string.IsNullOrEmpty(f) && f.StartsWith(RackFlagPrefix, StringComparison.Ordinal));
            int count = 0;
            for (int i = 0; i < rackSlots.Count; i++)
            {
                RackSlot slot = rackSlots[i];
                if (slot == null || string.IsNullOrEmpty(slot.slotId) || slot.socket == null) continue;
                string itemId = ReadSocketItemId(slot.socket);
                if (string.IsNullOrEmpty(itemId)) continue;

                profile.flags.Add(RackFlagPrefix + slot.slotId + "|" + itemId);
                count++;
            }
            Debug.Log("ZIPTIDE: SCRAPPER_RACKS_SAVED count=" + count);
        }

        /// <summary>Restores socketed rack items from <see cref="PlayerProfile"/> via ItemFactory + XRI SelectEnter.</summary>
        public void RestoreRacksFromProfile(PlayerProfile profile)
        {
            if (profile == null || profile.flags == null) return;
            if (_interactionManager == null) _interactionManager = FindObjectOfType<XRInteractionManager>();
            if (_interactionManager == null) return;

            _restoring = true;
            try
            {
                int restored = 0;
                for (int i = 0; i < profile.flags.Count; i++)
                {
                    string flag = profile.flags[i];
                    if (string.IsNullOrEmpty(flag) || !flag.StartsWith(RackFlagPrefix, StringComparison.Ordinal))
                        continue;

                    string[] parts = flag.Split('|');
                    if (parts.Length != 3) continue;
                    string slotId = parts[1];
                    string itemId = parts[2];

                    RackSlot slot = FindSlot(slotId);
                    if (slot == null || slot.socket == null || slot.socket.hasSelection) continue;

                    Transform anchor = slot.socket.attachTransform != null ? slot.socket.attachTransform : slot.socket.transform;
                    GameObject itemGo = ItemFactory.Create(itemId, anchor.position);
                    if (itemGo == null) continue;

                    if (DockItemIntoSocket(itemGo, slot.socket)) restored++;
                }
                if (restored > 0)
                    Debug.Log("ZIPTIDE: SCRAPPER_RACKS_RESTORED count=" + restored);
            }
            finally
            {
                _restoring = false;
            }
        }

        /// <summary>Stores a world item (e.g. from the grabbing arm) into the first empty cargo rack socket.</summary>
        public bool TryStoreItemInCargo(GameObject itemGo)
        {
            if (itemGo == null) return false;
            if (_interactionManager == null) _interactionManager = FindObjectOfType<XRInteractionManager>();

            for (int i = 0; i < rackSlots.Count; i++)
            {
                RackSlot slot = rackSlots[i];
                if (slot == null || slot.socket == null || slot.socket.hasSelection) continue;
                if (DockItemIntoSocket(itemGo, slot.socket))
                {
                    SaveRacksToProfile(SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null);
                    Debug.Log("ZIPTIDE: SCRAPPER_CARGO_STORED slot=" + slot.slotId + " item=" + itemGo.name);
                    return true;
                }
            }
            return false;
        }

        private bool DockItemIntoSocket(GameObject itemGo,
            UnityEngine.XR.Interaction.Toolkit.Interactors.XRSocketInteractor socket)
        {
            if (itemGo == null || socket == null || _interactionManager == null) return false;
            var grab = itemGo.GetComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();
            if (grab == null) return false;

            Transform anchor = socket.attachTransform != null ? socket.attachTransform : socket.transform;
            itemGo.transform.SetPositionAndRotation(anchor.position, anchor.rotation);

            var body = itemGo.GetComponent<Rigidbody>();
            if (body != null)
            {
                body.linearVelocity = Vector3.zero;
                body.angularVelocity = Vector3.zero;
                body.useGravity = false;
                body.isKinematic = true;
            }

            socket.interactionManager = _interactionManager;
            grab.interactionManager = _interactionManager;
            Physics.SyncTransforms();

            var selectInteractor = (UnityEngine.XR.Interaction.Toolkit.Interactors.IXRSelectInteractor)socket;
            var selectInteractable = (UnityEngine.XR.Interaction.Toolkit.Interactables.IXRSelectInteractable)grab;
            if (!socket.CanSelect(selectInteractable)) return false;

            _interactionManager.SelectEnter(selectInteractor, selectInteractable);
            return socket.hasSelection;
        }

        private RackSlot FindSlot(string slotId)
        {
            for (int i = 0; i < rackSlots.Count; i++)
                if (rackSlots[i] != null && string.Equals(rackSlots[i].slotId, slotId, StringComparison.Ordinal))
                    return rackSlots[i];
            return null;
        }

        private static string ReadSocketItemId(UnityEngine.XR.Interaction.Toolkit.Interactors.XRSocketInteractor socket)
        {
            if (socket == null || !socket.hasSelection || socket.interactablesSelected.Count == 0)
                return null;
            var selected = socket.interactablesSelected[0] as Component;
            if (selected == null) return null;
            var item = selected.GetComponent<ItemRuntime>();
            return item != null && item.Definition != null ? item.Definition.itemId : null;
        }

        private void BindRackEvents()
        {
            for (int i = 0; i < rackSlots.Count; i++)
            {
                RackSlot slot = rackSlots[i];
                if (slot == null || slot.socket == null) continue;
                slot.socket.selectEntered.AddListener(OnRackChanged);
                slot.socket.selectExited.AddListener(OnRackExited);
            }
        }

        private void UnbindRackEvents()
        {
            for (int i = 0; i < rackSlots.Count; i++)
            {
                RackSlot slot = rackSlots[i];
                if (slot == null || slot.socket == null) continue;
                slot.socket.selectEntered.RemoveListener(OnRackChanged);
                slot.socket.selectExited.RemoveListener(OnRackExited);
            }
        }

        private void OnRackChanged(SelectEnterEventArgs _)
        {
            if (_restoring) return;
            SaveRacksToProfile(SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null);
        }

        private void OnRackExited(SelectExitEventArgs _)
        {
            if (_restoring) return;
            SaveRacksToProfile(SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null);
        }

        private void ResolveAnchorsIfEmpty()
        {
            if (rackSlots.Count == 0)
            {
                foreach (var socket in GetComponentsInChildren<UnityEngine.XR.Interaction.Toolkit.Interactors.XRSocketInteractor>(true))
                {
                    if (socket == null) continue;
                    string n = socket.gameObject.name;
                    if (n.StartsWith("CargoRack_") || n.StartsWith("QuartersRack_"))
                        rackSlots.Add(new RackSlot { slotId = n, socket = socket });
                }
            }

            if (planterAnchors == null || planterAnchors.Length == 0)
            {
                var found = new List<Transform>();
                for (int i = 0; i < 3; i++)
                {
                    Transform bed = FindChildRecursive(transform, "PlanterBed_" + i);
                    if (bed != null) found.Add(bed);
                }
                planterAnchors = found.ToArray();
            }
        }

        private static Transform FindChildRecursive(Transform root, string targetName)
        {
            if (root == null) return null;
            if (root.name == targetName) return root;
            for (int i = 0; i < root.childCount; i++)
            {
                Transform found = FindChildRecursive(root.GetChild(i), targetName);
                if (found != null) return found;
            }
            return null;
        }
    }
}
