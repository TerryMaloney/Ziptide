using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using UnityEngine.XR.Interaction.Toolkit;
using Ziptide.Core;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// Persistent, in-headset player escape surface. Y toggles a compact diegetic field menu in
    /// every content world. Return to Ship uses TravelCoordinator from other worlds and becomes a
    /// deterministic recenter/unstuck operation when the player is already in W000.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed partial class PlayerMenuRuntime : MonoBehaviour
    {
        private const float MenuDistance = 0.85f;
        private const float MenuDrop = 0.12f;

        private readonly List<Behaviour> _suspended = new List<Behaviour>();
        private InputAction _toggleAction;
        private GameObject _menuRoot;
        private bool _open;

        public bool IsOpen => _open;

        private void OnEnable()
        {
            if (_toggleAction == null)
            {
                _toggleAction = new InputAction("ZiptidePlayerMenu", InputActionType.Button);
                _toggleAction.AddBinding("<XRController>{LeftHand}/secondaryButton");
            }
            _toggleAction.Enable();
            SceneManager.activeSceneChanged += ClearLoan;
            SceneManager.sceneLoaded += OnSceneLoaded;
        }

        private void OnDisable()
        {
            SceneManager.activeSceneChanged -= ClearLoan;
            GetComponent<DashLocomotion>()?.Loan.Clear();
            SceneManager.sceneLoaded -= OnSceneLoaded;
            _toggleAction?.Disable();
            ClearPending();
            ResetGuide();
            if (_open) CloseMenu("component_disabled");
        }

        private void OnDestroy()
        {
            DisposeFieldKit();
            _toggleAction?.Dispose();
            if (_menuRoot != null) Destroy(_menuRoot);
        }

        private void Update()
        {
            TickFieldKit();
            if (_toggleAction == null || !_toggleAction.WasPressedThisFrame()) return;
            if (TravelCoordinator.IsTravelling)
            {
                Debug.Log("ZIPTIDE: PLAYER_MENU_BLOCKED reason=travel_in_progress");
                return;
            }

            if (_open) CloseMenu("y_toggle");
            else OpenMenu();
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if(scene.name!=ZiptideConstants.SceneSandbox && mode==LoadSceneMode.Single) ClearPending();
            ResetGuide();
            if (_open) CloseMenu("scene_loaded");
        }

        private void OpenMenu()
        {
            Camera cam = GetComponentInChildren<Camera>(true);
            if (cam == null) cam = Camera.main;
            if (cam == null)
            {
                Debug.LogWarning("ZIPTIDE: PLAYER_MENU_BLOCKED reason=no_camera");
                return;
            }

            BuildMenuIfNeeded();
            if (_menuRoot == null) return;
            RebindInteractables();

            Vector3 flat = cam.transform.forward;
            flat.y = 0f;
            if (flat.sqrMagnitude < 0.0001f) flat = transform.forward;
            if (flat.sqrMagnitude < 0.0001f) flat = Vector3.forward;
            flat.Normalize();

            _menuRoot.transform.SetPositionAndRotation(
                cam.transform.position + flat * MenuDistance + Vector3.down * MenuDrop,
                Quaternion.LookRotation(flat, Vector3.up));
            HideWrist();
            _menuRoot.SetActive(true);
            ShowPage(PlayEnabled ? 4 : 0);
            SuspendPlayerMotion();
            _open = true;
            Debug.Log("ZIPTIDE: PLAYER_MENU open scene=" + SceneManager.GetActiveScene().name);
        }

        private void CloseMenu(string reason)
        {
            _open = false;
            if (_menuRoot != null) _menuRoot.SetActive(false);
            ResumePlayerMotion();
            Debug.Log("ZIPTIDE: PLAYER_MENU close reason=" + reason);
        }

        private void ReturnToShip()
        {
            string current = SceneManager.GetActiveScene().name;
            CloseMenu("return_to_ship");
            if (current == ZiptideConstants.SceneW000)
            {
                // Return to Ship must remain an escape even when the player is already in the ship scene.
                // The former no-op left Terry stranded after the coupler part/weapon conflict.
                Debug.Log("ZIPTIDE: PLAYER_MENU_RETURN already_at_ship=true action=recover_spawn");
                PlayerSafetyRuntime.RecoverNow("field_menu_same_scene");
                return;
            }

            Debug.Log("ZIPTIDE: PLAYER_MENU_RETURN dest=" + ZiptideConstants.SceneW000);
            TravelCoordinator.TravelTo(ZiptideConstants.SceneW000);
        }

        private void SuspendPlayerMotion()
        {
            _suspended.Clear();
            Collect(GetComponentsInChildren<ActionBasedContinuousMoveProvider>(true));
            Collect(GetComponentsInChildren<ActionBasedContinuousTurnProvider>(true));
            Collect(GetComponentsInChildren<ActionBasedSnapTurnProvider>(true));

            DashLocomotion dash = GetComponent<DashLocomotion>();
            if (dash != null && dash.enabled)
            {
                dash.enabled = false;
                _suspended.Add(dash);
            }
        }

        private void Collect(Behaviour[] behaviours)
        {
            if (behaviours == null) return;
            for (int i = 0; i < behaviours.Length; i++)
            {
                Behaviour behaviour = behaviours[i];
                if (behaviour == null || !behaviour.enabled) continue;
                behaviour.enabled = false;
                _suspended.Add(behaviour);
            }
        }

        private void ResumePlayerMotion()
        {
            for (int i = 0; i < _suspended.Count; i++)
            {
                Behaviour behaviour = _suspended[i];
                if (behaviour != null && !(behaviour is ActionBasedSnapTurnProvider)) behaviour.enabled = true;
            }
            _suspended.Clear();
        }

        private void BuildMenuIfNeeded()
        {
            if (_menuRoot != null) return;

            _menuRoot = new GameObject("__PLAYER_FIELD_MENU");
            DontDestroyOnLoad(_menuRoot);

            GameObject board = GameObject.CreatePrimitive(PrimitiveType.Cube);
            board.name = "FieldMenuBoard";
            board.transform.SetParent(_menuRoot.transform, false);
            board.transform.localScale = new Vector3(1.05f, 0.62f, 0.05f);
            Paint(board, new Color(0.045f, 0.07f, 0.10f));
            StripCollider(board);

            BuildFieldKit();
            AddTile("RESUME", new Vector3(-0.22f, -0.235f, -0.06f),
                new Color(0.12f, 0.46f, 0.36f), () => CloseMenu("resume_tile"));
            AddTile("RETURN TO SHIP", new Vector3(0.22f, -0.235f, -0.06f),
                new Color(0.54f, 0.30f, 0.09f), ReturnToShip);

            _menuRoot.SetActive(false);
        }

        private void AddTile(string text, Vector3 localPosition, Color color, System.Action selected)
        {
            GameObject tile = GameObject.CreatePrimitive(PrimitiveType.Cube);
            tile.name = "Tile_" + text.Replace(' ', '_');
            tile.transform.SetParent(_menuRoot.transform, false);
            tile.transform.localPosition = localPosition;
            tile.transform.localScale = new Vector3(0.36f, 0.095f, 0.04f);
            Paint(tile, color);

            UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable interactable = tile.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>();
            XRInteractionManager manager = FindObjectOfType<XRInteractionManager>();
            if (manager != null) interactable.interactionManager = manager;
            interactable.selectEntered.AddListener(_ => selected());

            Caption(_menuRoot.transform, text, localPosition - Vector3.forward * .024f, .0056f);
        }

        private void RebindInteractables()
        {
            if (_menuRoot == null) return;
            XRInteractionManager manager = FindObjectOfType<XRInteractionManager>();
            if (manager == null)
            {
                Debug.LogWarning("ZIPTIDE: PLAYER_MENU_BIND_FAIL reason=no_xri_manager");
                return;
            }

            UnityEngine.XR.Interaction.Toolkit.Interactables.XRBaseInteractable[] interactables = _menuRoot.GetComponentsInChildren<UnityEngine.XR.Interaction.Toolkit.Interactables.XRBaseInteractable>(true);
            for (int i = 0; i < interactables.Length; i++)
            {
                UnityEngine.XR.Interaction.Toolkit.Interactables.XRBaseInteractable interactable = interactables[i];
                if (interactable != null && interactable.interactionManager != manager)
                    interactable.interactionManager = manager;
            }
            Debug.Log("ZIPTIDE: PLAYER_MENU_BOUND count=" + interactables.Length + " manager=" + manager.name);
        }

        private static void AddLabel(Transform parent, string text, Vector3 localPosition, float characterSize)
        {
            GameObject label = new GameObject("Label");
            label.transform.SetParent(parent, false);
            label.transform.localPosition = localPosition;
            TextMesh mesh = label.AddComponent<TextMesh>();
            mesh.text = text;
            mesh.characterSize = characterSize;
            mesh.fontSize = 64;
            mesh.anchor = TextAnchor.MiddleCenter;
            mesh.alignment = TextAlignment.Center;
            mesh.color = new Color(0.94f, 0.96f, 1f);
        }

        private static void StripCollider(GameObject go)
        {
            Collider collider = go.GetComponent<Collider>();
            if (collider != null) Destroy(collider);
        }

        private static void Paint(GameObject go, Color color)
        {
            Renderer renderer = go.GetComponent<Renderer>();
            if (renderer == null) return;
            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) shader = Shader.Find("Standard");
            if (shader == null) return;
            Material material = new Material(shader);
            if (material.HasProperty("_BaseColor")) material.SetColor("_BaseColor", color);
            else if (material.HasProperty("_Color")) material.SetColor("_Color", color);
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }
    }
}
