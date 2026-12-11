using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit;
using Ziptide.Content;
using Ziptide.Core;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// PORTAL SLICE steps 4–5 — the hub-and-strut brace beside a repairable machine (first use: the
    /// cracked coupler mount in W000). Fixed hubs glow where a strut is missing; a rack holds the
    /// struts; a strut released with both ends near hubs snaps in if its length fits that gap.
    /// Three struts brace the mount and open the machine's repair.
    ///
    /// Translator only: every rule is in Core (<see cref="StrutGraph"/>, <see cref="StrutBraceRules"/>)
    /// and the layout is Content data (<see cref="StrutFrameLibrary"/>). No Update loop: everything
    /// happens on grab and release.
    /// Logs: STRUT_BRACE_SPAWNED, STRUT_PLACED, STRUT_REMOVED, STRUT_REJECTED, FRAME_BRACED, REPAIR_WAITING.
    /// </summary>
    public class StrutBraceRuntime : MonoBehaviour
    {
        private static readonly Color HubMissing = new Color(1.0f, 0.55f, 0.12f);
        private static readonly Color HubDone = new Color(0.30f, 0.85f, 0.60f);
        private static readonly Color StrutColor = new Color(0.62f, 0.66f, 0.70f);
        private static readonly Color GhostColor = new Color(0.30f, 0.22f, 0.16f);
        private static readonly Color PlateShaking = new Color(0.22f, 0.16f, 0.14f);
        private static readonly Color PlateBraced = new Color(0.16f, 0.30f, 0.24f);
        private static readonly Color RackColor = new Color(0.20f, 0.21f, 0.24f);

        private StrutFrameSpec _spec;
        private StrutGraph _graph;
        private RepairableMachine _machine;
        private readonly List<StrutHub> _worldHubs = new List<StrutHub>();
        private readonly Dictionary<string, Vector3> _hubWorld = new Dictionary<string, Vector3>();
        private readonly Dictionary<string, Renderer> _hubRenderers = new Dictionary<string, Renderer>();
        private readonly Dictionary<string, GameObject> _ghosts = new Dictionary<string, GameObject>();
        private readonly List<StrutItem> _struts = new List<StrutItem>();
        private readonly List<Material> _ownedMaterials = new List<Material>();
        private Renderer _plateRenderer;
        private TextMesh _label;
        private Material _hubMissingMat, _hubDoneMat;
        private bool _bracedAnnounced;
        private int _misses;

        public string FrameId => _spec != null ? _spec.FrameId : null;
        public bool IsBraced => _graph != null && _graph.IsBraced;
        public int PlacedCount => _graph != null ? _graph.PlacedCount : 0;
        public IReadOnlyList<StrutItem> Struts => _struts;

        /// <summary>Hub world position by id (for tests and tools); Vector3.zero when unknown.</summary>
        public Vector3 HubWorldPosition(string hubId)
            => hubId != null && _hubWorld.TryGetValue(hubId, out var p) ? p : Vector3.zero;

        /// <summary>
        /// Give this machine its brace, if <see cref="StrutFrameLibrary"/> defines one. Call after the
        /// machine's checkpoint stage is restored, so a machine already past the panel comes back braced.
        /// </summary>
        public static StrutBraceRuntime AttachTo(RepairableMachine machine)
        {
            if (machine == null) return null;
            var spec = StrutFrameLibrary.ForMachine(machine.MachineId);
            if (spec == null) return null;
            var go = new GameObject("StrutBrace_" + spec.FrameId);
            go.transform.SetParent(machine.transform, false);
            var brace = go.AddComponent<StrutBraceRuntime>();
            brace.Init(spec, machine);
            return brace;
        }

        public void Init(StrutFrameSpec spec, RepairableMachine machine)
        {
            _spec = spec;
            _machine = machine;
            _graph = spec.BuildGraph();

            _hubMissingMat = MakeMaterial(HubMissing);
            _hubDoneMat = MakeMaterial(HubDone);
            var strutMat = MakeMaterial(StrutColor);
            var ghostMat = MakeMaterial(GhostColor);
            var rackMat = MakeMaterial(RackColor);

            BuildPlate();
            foreach (var hub in _graph.Hubs) BuildHub(hub);
            foreach (var edge in _graph.Edges) BuildGhost(edge, ghostMat);
            BuildRack(rackMat, strutMat);
            BuildLabel();

            if (_machine != null)
                _machine.SetRepairPrecondition(
                    () => StrutBraceRules.IsRepairOpen(true, this != null && enabled && gameObject.activeInHierarchy, IsBraced),
                    "brace the mount first");

            Debug.Log("ZIPTIDE: STRUT_BRACE_SPAWNED frame=" + _spec.FrameId + " machine=" + _spec.GatesMachineId
                + " hubs=" + _graph.HubCount + " edges=" + _graph.EdgeCount + " struts=" + _struts.Count);

            if (ShouldRestoreBraced()) PlaceAllFromSave();
            else if (_machine != null && _machine.CurrentStage == RepairStage.Panel)
                Debug.Log(StrutBraceRules.RepairWaitingLog(_spec.GatesMachineId, _spec.FrameId));
            RefreshVisuals();
            if (Application.isPlaying && !IsBraced) StartCoroutine(WatchForHesitation());
        }

        // RILL's intro waits for hesitation: the player standing at the mount with nothing placed.
        // Polled every half second from a coroutine, not Update, and stops once anything is placed.
        private IEnumerator WatchForHesitation()
        {
            const float step = 0.5f;
            var wait = new WaitForSeconds(step);
            float lingered = 0f;
            Vector3 mount = transform.TransformPoint(MountCentreLocal());
            while (_graph != null && _graph.PlacedCount == 0)
            {
                yield return wait;
                Camera cam = Camera.main;
                if (cam == null) continue;
                float distance = (cam.transform.position - mount).magnitude;
                lingered = StrutBraceRules.AccrueHesitation(lingered, step, distance, _graph.PlacedCount);
                if (lingered < StrutBraceRules.IntroHesitationSeconds) continue;
                SayRill(StrutBraceRules.MountIntroLineId);
                break;
            }
        }

        private static void SayRill(string lineId)
        {
            var rill = FindObjectOfType<RillCompanion>();
            if (rill != null) rill.SayById(lineId);
            Debug.Log("ZIPTIDE: STRUT_RILL_CUE id=" + lineId + " rill=" + (rill != null ? "yes" : "none"));
        }

        /// <summary>A strut was let go without seating (out of reach of two hubs, or the wrong length).</summary>
        public void NoteMiss()
        {
            _misses++;
            if (StrutBraceRules.ShouldHintAfterMiss(_misses) && !IsBraced) SayRill(StrutBraceRules.WrongGapLineId);
        }

        /// <summary>Is this point within reach of the mount (about a metre of its centre)?</summary>
        public bool IsNearMount(Vector3 world)
            => (world - transform.TransformPoint(MountCentreLocal())).sqrMagnitude <= 1.0f;

        private Vector3 MountCentreLocal()
        {
            Vector3 sum = Vector3.zero;
            foreach (var h in _spec.Hubs) sum += h.Value;
            return _spec.Hubs.Count > 0 ? sum / _spec.Hubs.Count : Vector3.zero;
        }

        private void OnDestroy()
        {
            for (int i = 0; i < _ownedMaterials.Count; i++)
                if (_ownedMaterials[i] != null) Destroy(_ownedMaterials[i]);
            _ownedMaterials.Clear();
        }

        /// <summary>Ask the graph to seat a released strut. True = it snapped in.</summary>
        public bool TrySnap(StrutItem strut,
            UnityEngine.XR.Interaction.Toolkit.Interactors.XRBaseInputInteractor hand)
        {
            if (strut == null || _graph == null) return false;
            Vector3 a = strut.EndA, b = strut.EndB;
            if (!StrutBraceRules.TryFindHubPair(a.x, a.y, a.z, b.x, b.y, b.z, _worldHubs,
                    StrutBraceRules.DefaultSnapRadius, out string hubA, out string hubB))
                return false; // not offered to any gap: it just goes home

            var result = _graph.TryPlace(strut.Length, hubA, hubB);
            if (result != StrutPlaceResult.Placed)
            {
                Debug.Log(StrutLog.Rejected(_spec.FrameId, hubA, hubB, result));
                if (hand != null) hand.SendHapticImpulse(0.15f, 0.04f);
                return false;
            }

            strut.SeatBetween(hubA, hubB, _hubWorld[hubA], _hubWorld[hubB]);
            Debug.Log(StrutLog.Placed(_spec.FrameId, hubA, hubB));
            if (hand != null) hand.SendHapticImpulse(0.45f, 0.06f);
            AfterChange(hand);
            return true;
        }

        /// <summary>A placed strut was grabbed: take it out of the frame.</summary>
        public void OnStrutLifted(StrutItem strut)
        {
            if (strut == null || !strut.IsPlaced || _graph == null) return;
            string a = strut.HubA, b = strut.HubB;
            if (_graph.Remove(a, b)) Debug.Log(StrutLog.Removed(_spec.FrameId, a, b));
            strut.ClearSeat();
            AfterChange(null);
        }

        private void AfterChange(UnityEngine.XR.Interaction.Toolkit.Interactors.XRBaseInputInteractor hand)
        {
            RefreshVisuals();
            if (_machine != null) _machine.RefreshRepairPrecondition();
            if (!_graph.IsBraced || _bracedAnnounced) return;

            _bracedAnnounced = true;
            Debug.Log(StrutLog.Braced(_spec.FrameId));
            if (hand != null) hand.SendHapticImpulse(0.7f, 0.15f);
            var profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            if (profile != null) profile.SetFlag(StrutBraceRules.BracedFlag(_spec.FrameId));
        }

        private bool ShouldRestoreBraced()
        {
            var profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            if (profile != null && profile.HasFlag(StrutBraceRules.BracedFlag(_spec.FrameId))) return true;
            // A machine restored past the panel was opened after the brace, whatever the flag says.
            return _machine != null && _machine.CurrentStage != RepairStage.Panel;
        }

        // Rebuild the finished brace on load: each edge takes the rack strut that fits it.
        private void PlaceAllFromSave()
        {
            var used = new HashSet<StrutItem>();
            foreach (var edge in _graph.Edges)
            {
                float need = _graph.RequiredLength(edge.HubA, edge.HubB);
                foreach (var strut in _struts)
                {
                    if (used.Contains(strut)) continue;
                    if (_graph.TryPlace(strut.Length, edge.HubA, edge.HubB) != StrutPlaceResult.Placed) continue;
                    strut.SeatBetween(edge.HubA, edge.HubB, _hubWorld[edge.HubA], _hubWorld[edge.HubB]);
                    used.Add(strut);
                    break;
                }
                if (!_graph.IsPlaced(edge.HubA, edge.HubB))
                    Debug.LogWarning("ZIPTIDE: STRUT_RESTORE_GAP frame=" + _spec.FrameId
                        + " hub_a=" + edge.HubA + " hub_b=" + edge.HubB + " need=" + need.ToString("F2"));
            }
            _bracedAnnounced = _graph.IsBraced;
            Debug.Log("ZIPTIDE: STRUT_RESTORED frame=" + _spec.FrameId + " placed=" + _graph.PlacedCount
                + " braced=" + _graph.IsBraced);
            if (_machine != null) _machine.RefreshRepairPrecondition();
        }

        private void RefreshVisuals()
        {
            foreach (var hub in _graph.Hubs)
            {
                bool done = true;
                foreach (var edge in _graph.Edges)
                {
                    if (!edge.Required) continue;
                    if (edge.HubA != hub.Id && edge.HubB != hub.Id) continue;
                    if (!_graph.IsPlaced(edge.HubA, edge.HubB)) { done = false; break; }
                }
                if (_hubRenderers.TryGetValue(hub.Id, out var r) && r != null)
                    r.sharedMaterial = done ? _hubDoneMat : _hubMissingMat;
            }
            foreach (var pair in _ghosts)
            {
                int bar = pair.Key.IndexOf('|');
                bool placed = _graph.IsPlaced(pair.Key.Substring(0, bar), pair.Key.Substring(bar + 1));
                if (pair.Value != null) pair.Value.SetActive(!placed);
            }
            bool braced = _graph.IsBraced;
            SetColor(_plateRenderer, braced ? PlateBraced : PlateShaking);
            if (_label != null)
                _label.text = braced
                    ? "COUPLER MOUNT\nBRACED"
                    : "COUPLER MOUNT\n< brace it: " + _graph.PlacedCount + " of " + _graph.RequiredCount + " struts >";
        }

        private void BuildPlate()
        {
            Vector3 min = Vector3.one * float.MaxValue, max = Vector3.one * float.MinValue;
            foreach (var h in _spec.Hubs)
            {
                min = Vector3.Min(min, h.Value);
                max = Vector3.Max(max, h.Value);
            }
            var plate = GameObject.CreatePrimitive(PrimitiveType.Cube);
            plate.name = "MountPlate";
            StripCollider(plate);
            plate.transform.SetParent(transform, false);
            plate.transform.localPosition = new Vector3((min.x + max.x) * 0.5f, (min.y + max.y) * 0.5f, max.z + 0.06f);
            plate.transform.localScale = new Vector3(max.x - min.x + 0.3f, max.y - min.y + 0.3f, 0.04f);
            _plateRenderer = plate.GetComponent<Renderer>();
            if (_plateRenderer != null)
            {
                _plateRenderer.sharedMaterial = MakeMaterial(PlateShaking);
                _plateRenderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }
        }

        private void BuildHub(StrutHub hub)
        {
            var local = new Vector3(hub.X, hub.Y, hub.Z);
            var go = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            go.name = "Hub_" + hub.Id;
            StripCollider(go);
            go.transform.SetParent(transform, false);
            go.transform.localPosition = local;
            go.transform.localScale = Vector3.one * 0.07f;
            var r = go.GetComponent<Renderer>();
            if (r != null)
            {
                r.sharedMaterial = _hubMissingMat;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                _hubRenderers[hub.Id] = r;
            }
            Vector3 world = transform.TransformPoint(local);
            _hubWorld[hub.Id] = world;
            _worldHubs.Add(new StrutHub(hub.Id, world.x, world.y, world.z));
        }

        // A dim bar where each strut belongs, so the empty gaps read at a glance.
        private void BuildGhost(StrutEdge edge, Material ghostMat)
        {
            Vector3 a = transform.TransformPoint(LocalHub(edge.HubA));
            Vector3 b = transform.TransformPoint(LocalHub(edge.HubB));
            var go = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            go.name = "Gap_" + edge.HubA + "_" + edge.HubB;
            StripCollider(go);
            go.transform.SetParent(transform, true);
            go.transform.position = (a + b) * 0.5f;
            go.transform.rotation = Quaternion.FromToRotation(Vector3.up, (a - b).normalized);
            float len = Vector3.Distance(a, b);
            go.transform.localScale = new Vector3(0.012f, len * 0.5f, 0.012f);
            var r = go.GetComponent<Renderer>();
            if (r != null)
            {
                r.sharedMaterial = ghostMat;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }
            _ghosts[StrutGraph.EdgeKey(edge.HubA, edge.HubB)] = go;
        }

        // A low shelf with the struts lying across it, longest at the back.
        private void BuildRack(Material rackMat, Material strutMat)
        {
            var manager = FindObjectOfType<XRInteractionManager>();
            int count = _spec.RackLengths.Count;
            float maxLen = 0f;
            foreach (var l in _spec.RackLengths) maxLen = Mathf.Max(maxLen, l);
            const float shelfHeight = 0.85f;
            const float spacing = 0.12f;

            var shelf = GameObject.CreatePrimitive(PrimitiveType.Cube);
            shelf.name = "StrutRack";
            shelf.transform.SetParent(transform, false);
            shelf.transform.localPosition = _spec.RackOffset + new Vector3(0f, shelfHeight * 0.5f, 0f);
            shelf.transform.localScale = new Vector3(maxLen + 0.2f, shelfHeight, spacing * count + 0.1f);
            var sr = shelf.GetComponent<Renderer>();
            if (sr != null)
            {
                sr.sharedMaterial = rackMat;
                sr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }

            for (int i = 0; i < count; i++)
            {
                float length = _spec.RackLengths[i];
                Vector3 local = _spec.RackOffset + new Vector3(0f, shelfHeight + 0.04f,
                    (i - (count - 1) * 0.5f) * spacing);
                Vector3 world = transform.TransformPoint(local);
                // Lying along the rack's x axis (the strut's own axis is its local Y).
                Quaternion rot = transform.rotation * Quaternion.Euler(0f, 0f, 90f);
                var go = new GameObject("Strut_" + Mathf.RoundToInt(length * 100f) + "cm");
                go.transform.SetParent(transform, true);
                var strut = go.AddComponent<StrutItem>();
                strut.Init(this, length, world, rot, strutMat, manager);
                _struts.Add(strut);
            }
        }

        private void BuildLabel()
        {
            var go = new GameObject("BraceLabel");
            go.transform.SetParent(transform, false);
            float top = 0f, x = 0f, z = 0f;
            foreach (var h in _spec.Hubs)
            {
                top = Mathf.Max(top, h.Value.y);
                x += h.Value.x;
                z += h.Value.z;
            }
            int n = Mathf.Max(1, _spec.Hubs.Count);
            go.transform.localPosition = new Vector3(x / n, top + 0.25f, z / n - 0.05f);
            _label = go.AddComponent<TextMesh>();
            _label.characterSize = 0.022f;
            _label.fontSize = 48;
            _label.anchor = TextAnchor.MiddleCenter;
            _label.alignment = TextAlignment.Center;
            _label.color = new Color(1f, 0.85f, 0.6f);
        }

        private Vector3 LocalHub(string id)
        {
            foreach (var h in _graph.Hubs)
                if (h.Id == id) return new Vector3(h.X, h.Y, h.Z);
            return Vector3.zero;
        }

        private Material MakeMaterial(Color color)
        {
            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) shader = Shader.Find("Standard");
            if (shader == null) return null;
            var m = new Material(shader);
            if (m.HasProperty("_BaseColor")) m.SetColor("_BaseColor", color);
            else if (m.HasProperty("_Color")) m.SetColor("_Color", color);
            _ownedMaterials.Add(m);
            return m;
        }

        private static void SetColor(Renderer r, Color color)
        {
            if (r == null || r.sharedMaterial == null) return;
            var m = r.sharedMaterial;
            if (m.HasProperty("_BaseColor")) m.SetColor("_BaseColor", color);
            else if (m.HasProperty("_Color")) m.SetColor("_Color", color);
        }

        private static void StripCollider(GameObject go)
        {
            var c = go.GetComponent<Collider>();
            if (c == null) return;
            if (Application.isPlaying) Destroy(c); else DestroyImmediate(c);
        }
    }
}
