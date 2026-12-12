using System.Collections.Generic;
using UnityEngine;

namespace Ziptide.Content
{
    /// <summary>A patch of ground the city infill must leave open (plan view, x/z in metres).</summary>
    public struct CityKeepClear
    {
        private enum Shape { Rect, Circle, Corridor }

        private Shape _shape;
        private Vector2 _a, _b;
        private float _r;
        public string Reason;

        /// <summary>An axis-aligned rectangle centred on <paramref name="centre"/>, grown by <paramref name="margin"/>.</summary>
        public static CityKeepClear Rect(Vector2 centre, Vector2 size, float margin, string reason) => new CityKeepClear
        { _shape = Shape.Rect, _a = centre, _b = size * 0.5f + Vector2.one * margin, Reason = reason };

        public static CityKeepClear Circle(Vector2 centre, float radius, string reason) => new CityKeepClear
        { _shape = Shape.Circle, _a = centre, _r = radius, Reason = reason };

        /// <summary>A straight strip from <paramref name="from"/> to <paramref name="to"/>, <paramref name="halfWidth"/> each side.</summary>
        public static CityKeepClear Corridor(Vector2 from, Vector2 to, float halfWidth, string reason) => new CityKeepClear
        { _shape = Shape.Corridor, _a = from, _b = to, _r = halfWidth, Reason = reason };

        /// <summary>Distance from <paramref name="p"/> to the zone (0 when inside).</summary>
        public float Distance(Vector2 p)
        {
            switch (_shape)
            {
                case Shape.Rect:
                {
                    Vector2 d = new Vector2(Mathf.Max(0f, Mathf.Abs(p.x - _a.x) - _b.x),
                        Mathf.Max(0f, Mathf.Abs(p.y - _a.y) - _b.y));
                    return d.magnitude;
                }
                case Shape.Circle:
                    return Mathf.Max(0f, Vector2.Distance(p, _a) - _r);
                default:
                {
                    Vector2 ab = _b - _a;
                    float t = ab.sqrMagnitude < 1e-6f ? 0f : Mathf.Clamp01(Vector2.Dot(p - _a, ab) / ab.sqrMagnitude);
                    return Mathf.Max(0f, Vector2.Distance(p, _a + ab * t) - _r);
                }
            }
        }
    }

    /// <summary>
    /// THE INNER-RING INFILL. K1 draws the band between the tower island and the canal ring as the
    /// densest stacks in the city, rising toward the tower; the ring city had left most of it bare.
    /// The same <see cref="ShantyWedgePlanner"/> that packs the outer wedges plans this band, and this
    /// planner removes every plot that would land on ground the level needs open:
    /// <list type="bullet">
    /// <item>every district (its whole rectangle plus a margin: plazas, hero buildings, the spawn);</item>
    /// <item>every street between districts (the job route and the arrival walk);</item>
    /// <item>the sightlines from the spawn plaza to every district and to the berth (the compass);</item>
    /// <item>creature zones, drone patrols, hazards and points of interest;</item>
    /// <item>the causeways, kept as radial streets from the tower out to the canal ring.</item>
    /// </list>
    /// A plot is treated as a circle around its centre that reaches its furthest storey corner.
    /// Pure and deterministic.
    /// </summary>
    public static class CityInfillPlanner
    {
        public const float DistrictMargin = 5f;
        public const float StreetMargin = 3f;
        public const float SightlineHalfWidth = 4f;
        public const float CreatureMargin = 4f;
        public const float DroneMargin = 3f;
        public const float HazardMargin = 2f;
        public const float PoiRadius = 6f;
        public const float CausewayHalfWidth = 4f;
        /// <summary>A roaming zone bigger than this keeps only its core open: a stalker hunting a
        /// 26 m patch prowls the alleys between stacks, it does not need a 60 m clearing.</summary>
        public const float RoamingCoreRadius = 12f;

        /// <summary>Inner-ring tuning: taller stacks than the outer wedges, rising toward the tower.</summary>
        public static ShantyWedgeSettings InnerRingSettings
        {
            get
            {
                var s = ShantyWedgeSettings.Default;
                s.MaxStoreysInner = 7;
                s.MaxStoreysOuter = 3;
                s.RowPitch = 7.2f;          // finer than the wedges: many small stacked shacks, as K1 draws the core
                s.RingAlley = 1.6f;
                s.MinPlotWidth = 3.4f;
                s.MaxPlotWidth = 6f;
                s.LaneEvery = 4;
                s.LaneWidth = 3f;
                s.TankChance = 0.4f;
                s.ShedChance = 0.25f;
                s.MaxPlots = 900;
                return s;
            }
        }

        public static Vector2 Centre(ShantyPlot p) => new Vector2(Mathf.Cos(p.Angle), Mathf.Sin(p.Angle)) * p.Radius;

        /// <summary>How far the plot reaches from its centre in plan (its widest storey's corner).</summary>
        public static float Reach(ShantyPlot p)
        {
            float reach = new Vector2(p.Width, p.Depth).magnitude * 0.5f;
            foreach (var s in p.Storeys)
                reach = Mathf.Max(reach, new Vector2(Mathf.Abs(s.OffsetX) + s.Width * 0.5f,
                    Mathf.Abs(s.OffsetZ) + s.Depth * 0.5f).magnitude);
            return reach;
        }

        /// <summary>True when the plot touches any zone. <paramref name="reason"/> names the first one.</summary>
        public static bool Blocked(ShantyPlot plot, IList<CityKeepClear> zones, out string reason)
        {
            reason = null;
            Vector2 c = Centre(plot);
            float reach = Reach(plot);
            foreach (var z in zones)
                if (z.Distance(c) < reach)
                {
                    reason = z.Reason;
                    return true;
                }
            return false;
        }

        /// <summary>The plots that keep clear of every zone, in their original order.</summary>
        public static List<ShantyPlot> Filter(IList<ShantyPlot> plots, IList<CityKeepClear> zones, out int dropped)
        {
            dropped = 0;
            var kept = new List<ShantyPlot>();
            if (plots == null) return kept;
            foreach (var p in plots)
            {
                if (Blocked(p, zones, out _)) { dropped++; continue; }
                kept.Add(p);
            }
            return kept;
        }

        /// <summary>Everything in <paramref name="kit"/> that the infill must leave open.</summary>
        public static List<CityKeepClear> KeepClearFor(CityLayoutDefinition kit)
        {
            var zones = new List<CityKeepClear>();
            if (kit == null) return zones;
            var anchors = new Dictionary<string, Vector2>();

            if (kit.districts != null)
                foreach (var d in kit.districts)
                {
                    if (d == null) continue;
                    var a = new Vector2(d.anchor.x, d.anchor.z);
                    anchors[d.id] = a;
                    zones.Add(CityKeepClear.Rect(a, d.bounds, DistrictMargin, "district " + d.id));
                }

            if (kit.connections != null)
                foreach (var c in kit.connections)
                    if (c != null && anchors.TryGetValue(c.fromDistrictId, out var from) && anchors.TryGetValue(c.toDistrictId, out var to))
                        zones.Add(CityKeepClear.Corridor(from, to, c.width * 0.5f + StreetMargin,
                            "street " + c.fromDistrictId + "-" + c.toDistrictId));

            if (!string.IsNullOrEmpty(kit.spawnDistrictId) && anchors.TryGetValue(kit.spawnDistrictId, out var spawn))
            {
                foreach (var kv in anchors)
                    if (kv.Key != kit.spawnDistrictId)
                        zones.Add(CityKeepClear.Corridor(spawn, kv.Value, SightlineHalfWidth, "sightline to " + kv.Key));
                if (kit.shipyard != null && kit.shipyard.enabled)
                    zones.Add(CityKeepClear.Corridor(spawn, new Vector2(kit.shipyard.berthCenter.x, kit.shipyard.berthCenter.z),
                        SightlineHalfWidth, "sightline to the berth"));
            }

            if (kit.creatureZones != null)
                foreach (var z in kit.creatureZones)
                    if (z != null) zones.Add(CityKeepClear.Circle(new Vector2(z.center.x, z.center.z),
                        Mathf.Min(z.radius, RoamingCoreRadius) + CreatureMargin, "creature zone"));
            if (kit.droneZones != null)
                foreach (var z in kit.droneZones)
                    if (z != null) zones.Add(CityKeepClear.Circle(new Vector2(z.center.x, z.center.z), z.radius + DroneMargin, "drone patrol"));
            if (kit.hazards != null)
                foreach (var h in kit.hazards)
                    if (h != null) zones.Add(CityKeepClear.Rect(new Vector2(h.center.x, h.center.z), new Vector2(h.size.x, h.size.z), HazardMargin, "hazard"));
            if (kit.pois != null)
                foreach (var p in kit.pois)
                    if (p != null) zones.Add(CityKeepClear.Circle(new Vector2(p.position.x, p.position.z), PoiRadius, "poi " + p.id));

            var r = kit.rings;
            if (r != null && r.enabled && r.causewayCount > 0)
                for (int i = 0; i < r.causewayCount; i++)
                {
                    float a = i / (float)r.causewayCount * Mathf.PI * 2f;
                    var dir = new Vector2(Mathf.Cos(a), Mathf.Sin(a));
                    zones.Add(CityKeepClear.Corridor(Vector2.zero, dir * (r.canalRingRadius + r.canalWidth), CausewayHalfWidth, "causeway " + i));
                }
            return zones;
        }
    }
}
