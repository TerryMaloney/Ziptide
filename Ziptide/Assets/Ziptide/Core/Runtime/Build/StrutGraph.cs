using System;
using System.Collections.Generic;
using System.Text;

namespace Ziptide.Core
{
    /// <summary>One fixed hub a strut can snap to. Position is in metres, in the frame's local space.</summary>
    public readonly struct StrutHub
    {
        public readonly string Id;
        public readonly float X;
        public readonly float Y;
        public readonly float Z;

        public StrutHub(string id, float x, float y, float z)
        {
            Id = id;
            X = x;
            Y = y;
            Z = z;
        }

        public float DistanceTo(StrutHub other)
        {
            float dx = X - other.X, dy = Y - other.Y, dz = Z - other.Z;
            return (float)Math.Sqrt(dx * dx + dy * dy + dz * dz);
        }
    }

    /// <summary>One gap a strut may fill. Required edges must all be filled for the frame to count as braced.</summary>
    public readonly struct StrutEdge
    {
        public readonly string HubA;
        public readonly string HubB;
        public readonly bool Required;

        public StrutEdge(string hubA, string hubB, bool required = true)
        {
            HubA = hubA;
            HubB = hubB;
            Required = required;
        }
    }

    public enum StrutPlaceResult
    {
        Placed,
        UnknownHub,
        SameHub,
        NotAnEdge,
        WrongLength,
        AlreadyPlaced
    }

    /// <summary>
    /// PORTAL SLICE step 1 — the pure hub-and-strut brain (no UnityEngine). A frame is a fixed set of
    /// hubs and the edges between them that a strut may fill. Gameplay (HubSocket / StrutItem) only
    /// asks this graph whether a snap is legal and tells it what happened; everything testable lives here.
    ///
    /// Behaviour contract (what the EditMode tests pin):
    ///  - A strut fits an edge when |strut length − hub distance| ≤ tolerance. Edges are unordered.
    ///  - One strut per edge. Hubs that share no declared edge can't be joined (fixed-hub building).
    ///  - IsBraced is true once every required edge holds a strut; a frame with no required edges never braces.
    ///  - Serialize writes the placed edges in a stable, sorted form; Restore re-places them and skips
    ///    anything that no longer matches the frame, so an old save can't corrupt a changed frame.
    /// </summary>
    public sealed class StrutGraph
    {
        public const float DefaultLengthTolerance = 0.05f;

        private readonly Dictionary<string, StrutHub> _hubs = new Dictionary<string, StrutHub>(StringComparer.Ordinal);
        private readonly Dictionary<string, StrutEdge> _edges = new Dictionary<string, StrutEdge>(StringComparer.Ordinal);
        private readonly Dictionary<string, float> _placed = new Dictionary<string, float>(StringComparer.Ordinal);
        private readonly List<StrutHub> _hubList = new List<StrutHub>();
        private readonly List<StrutEdge> _edgeList = new List<StrutEdge>();
        private readonly int _requiredCount;

        public string FrameId { get; }
        public float LengthTolerance { get; }
        public int HubCount => _hubs.Count;
        public int EdgeCount => _edges.Count;
        public int PlacedCount => _placed.Count;
        public int RequiredCount => _requiredCount;
        /// <summary>Hubs in declaration order (frame-local positions).</summary>
        public IReadOnlyList<StrutHub> Hubs => _hubList;
        /// <summary>Edges in declaration order.</summary>
        public IReadOnlyList<StrutEdge> Edges => _edgeList;

        public StrutGraph(string frameId, IEnumerable<StrutHub> hubs, IEnumerable<StrutEdge> edges,
            float lengthTolerance = DefaultLengthTolerance)
        {
            if (string.IsNullOrEmpty(frameId)) throw new ArgumentException("frameId is required", nameof(frameId));
            if (hubs == null) throw new ArgumentNullException(nameof(hubs));
            if (edges == null) throw new ArgumentNullException(nameof(edges));

            FrameId = frameId;
            LengthTolerance = lengthTolerance < 0f ? 0f : lengthTolerance;

            foreach (var hub in hubs)
            {
                if (string.IsNullOrEmpty(hub.Id)) throw new ArgumentException("every hub needs an id", nameof(hubs));
                if (hub.Id.IndexOf(';') >= 0 || hub.Id.IndexOf('|') >= 0)
                    throw new ArgumentException($"hub id '{hub.Id}' may not contain ';' or '|'", nameof(hubs));
                if (_hubs.ContainsKey(hub.Id)) throw new ArgumentException($"duplicate hub '{hub.Id}'", nameof(hubs));
                _hubs.Add(hub.Id, hub);
                _hubList.Add(hub);
            }

            foreach (var edge in edges)
            {
                if (!_hubs.ContainsKey(edge.HubA ?? string.Empty) || !_hubs.ContainsKey(edge.HubB ?? string.Empty))
                    throw new ArgumentException($"edge {edge.HubA}-{edge.HubB} names an unknown hub", nameof(edges));
                if (string.Equals(edge.HubA, edge.HubB, StringComparison.Ordinal))
                    throw new ArgumentException($"edge {edge.HubA}-{edge.HubB} joins a hub to itself", nameof(edges));
                string key = EdgeKey(edge.HubA, edge.HubB);
                if (_edges.ContainsKey(key)) throw new ArgumentException($"duplicate edge {key}", nameof(edges));
                _edges.Add(key, edge);
                _edgeList.Add(edge);
                if (edge.Required) _requiredCount++;
            }
        }

        /// <summary>Canonical, order-independent key for the edge between two hubs.</summary>
        public static string EdgeKey(string hubA, string hubB)
        {
            return string.CompareOrdinal(hubA, hubB) <= 0 ? hubA + "|" + hubB : hubB + "|" + hubA;
        }

        public bool HasHub(string hubId) => hubId != null && _hubs.ContainsKey(hubId);

        public bool IsPlaced(string hubA, string hubB)
        {
            return hubA != null && hubB != null && _placed.ContainsKey(EdgeKey(hubA, hubB));
        }

        /// <summary>The length a strut must have (within tolerance) to fill this edge; −1 if it isn't an edge.</summary>
        public float RequiredLength(string hubA, string hubB)
        {
            if (hubA == null || hubB == null || !_edges.ContainsKey(EdgeKey(hubA, hubB))) return -1f;
            return _hubs[hubA].DistanceTo(_hubs[hubB]);
        }

        /// <summary>Would a strut of this length be accepted between these hubs right now? Changes nothing.</summary>
        public StrutPlaceResult Check(float strutLength, string hubA, string hubB)
        {
            if (!HasHub(hubA) || !HasHub(hubB)) return StrutPlaceResult.UnknownHub;
            if (string.Equals(hubA, hubB, StringComparison.Ordinal)) return StrutPlaceResult.SameHub;
            string key = EdgeKey(hubA, hubB);
            if (!_edges.ContainsKey(key)) return StrutPlaceResult.NotAnEdge;
            if (_placed.ContainsKey(key)) return StrutPlaceResult.AlreadyPlaced;
            float need = _hubs[hubA].DistanceTo(_hubs[hubB]);
            if (Math.Abs(strutLength - need) > LengthTolerance) return StrutPlaceResult.WrongLength;
            return StrutPlaceResult.Placed;
        }

        public StrutPlaceResult TryPlace(float strutLength, string hubA, string hubB)
        {
            var result = Check(strutLength, hubA, hubB);
            if (result == StrutPlaceResult.Placed) _placed[EdgeKey(hubA, hubB)] = strutLength;
            return result;
        }

        /// <summary>Take a strut out. Returns false when that edge held no strut.</summary>
        public bool Remove(string hubA, string hubB)
        {
            if (hubA == null || hubB == null) return false;
            return _placed.Remove(EdgeKey(hubA, hubB));
        }

        public void Clear() => _placed.Clear();

        public bool IsBraced
        {
            get
            {
                if (_requiredCount == 0) return false;
                foreach (var pair in _edges)
                    if (pair.Value.Required && !_placed.ContainsKey(pair.Key)) return false;
                return true;
            }
        }

        /// <summary>Placed edges as "a|b;c|d", sorted, so the same frame state always writes the same string.</summary>
        public string Serialize()
        {
            if (_placed.Count == 0) return string.Empty;
            var keys = new List<string>(_placed.Keys);
            keys.Sort(StringComparer.Ordinal);
            var sb = new StringBuilder();
            for (int i = 0; i < keys.Count; i++)
            {
                if (i > 0) sb.Append(';');
                sb.Append(keys[i]);
            }
            return sb.ToString();
        }

        /// <summary>
        /// Replace the placed set from a <see cref="Serialize"/> string. Each edge is re-placed with the
        /// strut length that exactly fits it; tokens naming unknown hubs or non-edges are skipped.
        /// Returns how many edges were restored.
        /// </summary>
        public int Restore(string saved)
        {
            _placed.Clear();
            if (string.IsNullOrEmpty(saved)) return 0;
            int restored = 0;
            foreach (var token in saved.Split(';'))
            {
                int bar = token.IndexOf('|');
                if (bar <= 0 || bar >= token.Length - 1) continue;
                string a = token.Substring(0, bar);
                string b = token.Substring(bar + 1);
                float fit = RequiredLength(a, b);
                if (fit < 0f) continue;
                if (TryPlace(fit, a, b) == StrutPlaceResult.Placed) restored++;
            }
            return restored;
        }
    }

    /// <summary>The ZIPTIDE: log lines the strut systems write, kept here so tests can pin their shape.</summary>
    public static class StrutLog
    {
        public static string Placed(string frameId, string hubA, string hubB) =>
            $"ZIPTIDE: STRUT_PLACED frame={frameId} hub_a={hubA} hub_b={hubB}";

        public static string Removed(string frameId, string hubA, string hubB) =>
            $"ZIPTIDE: STRUT_REMOVED frame={frameId} hub_a={hubA} hub_b={hubB}";

        public static string Rejected(string frameId, string hubA, string hubB, StrutPlaceResult reason) =>
            $"ZIPTIDE: STRUT_REJECTED frame={frameId} hub_a={hubA} hub_b={hubB} reason={ReasonToken(reason)}";

        public static string Braced(string frameId) => $"ZIPTIDE: FRAME_BRACED frame={frameId}";

        public static string ReasonToken(StrutPlaceResult reason)
        {
            switch (reason)
            {
                case StrutPlaceResult.Placed: return "placed";
                case StrutPlaceResult.UnknownHub: return "unknown_hub";
                case StrutPlaceResult.SameHub: return "same_hub";
                case StrutPlaceResult.NotAnEdge: return "not_an_edge";
                case StrutPlaceResult.WrongLength: return "length";
                case StrutPlaceResult.AlreadyPlaced: return "occupied";
                default: return "unknown";
            }
        }
    }
}
