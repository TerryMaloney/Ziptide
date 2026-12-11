using System.Collections.Generic;
using UnityEngine;

namespace Ziptide.Content
{
    /// <summary>One floor of a stacked shanty, in its plot's local frame: X runs along the arc,
    /// Z points radially outward, Y is up from the walkway.</summary>
    public struct ShantyStorey
    {
        public float Bottom;
        public float Height;
        public float OffsetX;
        public float OffsetZ;
        public float Width;
        public float Depth;
    }

    public enum ShantyRoof { None, WaterTank, Shed }

    /// <summary>One packed plot: a footprint on a wedge row and the shacks stacked on it.</summary>
    public class ShantyPlot
    {
        public int Wedge;
        public int Row;
        /// <summary>Polar position of the plot centre (radians, metres from the city centre).</summary>
        public float Angle;
        public float Radius;
        /// <summary>Footprint: Width along the arc, Depth along the radius (metres).</summary>
        public float Width;
        public float Depth;
        /// <summary>Extra yaw in degrees on top of facing the tower. Small: accreted, not random.</summary>
        public float YawJitter;
        public ShantyRoof Roof;
        public readonly List<ShantyStorey> Storeys = new List<ShantyStorey>();

        public float TopHeight
        {
            get
            {
                if (Storeys.Count == 0) return 0f;
                ShantyStorey top = Storeys[Storeys.Count - 1];
                return top.Bottom + top.Height;
            }
        }
    }

    /// <summary>Pure tuning for <see cref="ShantyWedgePlanner"/>. Defaults are measured off K1/K7:
    /// plots packed nearly shoulder to shoulder, a walkable lane every few plots, the tallest stacks
    /// on the rows facing the tower, and low shacks along the sea wall.</summary>
    public struct ShantyWedgeSettings
    {
        public float RowPitch;          // target radial spacing between plot rows, metres
        public float RingAlley;         // walkway between rows, metres
        public float WedgeFill;         // share of each wedge's angular slot that is built on
        public float MinPlotWidth, MaxPlotWidth;
        public float MinGap, MaxGap;    // between neighbouring plots
        public float GapChance;         // chance of a wider-than-minimum gap
        public int LaneEvery;           // a walkable lane after this many plots
        public float LaneWidth;
        public float BaseStoreyMin, BaseStoreyMax;
        public float UpperStoreyMin, UpperStoreyMax;
        public int MaxStoreysInner, MaxStoreysOuter;
        public float Overhang;          // how far an upper shack may cantilever past the one below
        public float TankChance, ShedChance;
        public float CanalClearance;    // kept clear on each side of a radial canal
        public int MaxPlots;            // hard budget guard

        public static ShantyWedgeSettings Default => new ShantyWedgeSettings
        {
            RowPitch = 9.5f,
            RingAlley = 1.8f,
            WedgeFill = 0.88f,
            MinPlotWidth = 4.5f,
            MaxPlotWidth = 8f,
            MinGap = 0.25f,
            MaxGap = 1.4f,
            GapChance = 0.3f,
            LaneEvery = 5,
            LaneWidth = 2.6f,
            BaseStoreyMin = 3.2f,
            BaseStoreyMax = 4.4f,
            UpperStoreyMin = 2.7f,
            UpperStoreyMax = 3.3f,
            MaxStoreysInner = 5,
            MaxStoreysOuter = 2,
            Overhang = 0.7f,
            TankChance = 0.35f,
            ShedChance = 0.2f,
            CanalClearance = 1f,
            MaxPlots = 1500,
        };
    }

    /// <summary>
    /// THE SHANTY WEDGES, packed. Pure and seeded: plans the stacked tenement plots that fill each
    /// wedge of the ring city between the canal ring and the sea wall, the way K1 and K7 draw them —
    /// dense habitation blocks with narrow alleys and a lane every few plots, not a scatter of
    /// single boxes (the 2026-12-11 capture showed the old 4-row scatter covering about half the
    /// ground). Radial canals are kept clear.
    ///
    /// This is the AERIAL mass of the city, so it is planned as stacked volumes rather than through
    /// <see cref="BuildingGrammar"/>: the grammar's per-module walls are right for walkable street
    /// fronts but would cost a renderer per wall here. The editor mesher combines each wedge into one
    /// mesh, so density costs vertices, not draw calls.
    ///
    /// Deterministic: the same inputs and seed always give the same plan.
    /// </summary>
    public static class ShantyWedgePlanner
    {
        /// <summary>Angle (radians) of radial canal <paramref name="index"/>, matching
        /// RingCityBuilder.BuildRadialCanals.</summary>
        public static float RadialCanalAngle(int index, int count, float phase)
        {
            return (index / (float)Mathf.Max(1, count)) * Mathf.PI * 2f + phase;
        }

        /// <summary>Centre angle (radians) of wedge <paramref name="wedge"/>, rotated by
        /// <paramref name="phaseRadians"/> (RingCityDef.wedgePhaseDegrees).</summary>
        public static float WedgeCentre(int wedge, int wedgeCount, float phaseRadians = 0f)
        {
            return (wedge / (float)Mathf.Max(1, wedgeCount)) * Mathf.PI * 2f + phaseRadians;
        }

        /// <summary>Signed smallest difference a - b, wrapped into (-PI, PI].</summary>
        public static float AngleDelta(float a, float b)
        {
            float d = Mathf.Repeat(a - b + Mathf.PI, Mathf.PI * 2f) - Mathf.PI;
            return d <= -Mathf.PI ? d + Mathf.PI * 2f : d;
        }

        public static List<ShantyPlot> Plan(float innerRadius, float outerRadius, int wedgeCount,
            int radialCanalCount, float radialCanalWidth, float radialCanalPhase, int seed,
            ShantyWedgeSettings s)
        {
            return Plan(innerRadius, outerRadius, wedgeCount, 0f, radialCanalCount, radialCanalWidth,
                radialCanalPhase, seed, s);
        }

        /// <summary>As above, with the wedges rotated by <paramref name="wedgePhaseRadians"/>.</summary>
        public static List<ShantyPlot> Plan(float innerRadius, float outerRadius, int wedgeCount,
            float wedgePhaseRadians, int radialCanalCount, float radialCanalWidth, float radialCanalPhase,
            int seed, ShantyWedgeSettings s)
        {
            var plots = new List<ShantyPlot>();
            if (wedgeCount < 1 || outerRadius <= innerRadius) return plots;

            var rng = new System.Random(seed);
            float band = outerRadius - innerRadius;
            int rows = Mathf.Max(1, Mathf.FloorToInt((band + s.RingAlley) / Mathf.Max(1f, s.RowPitch)));
            float pitch = (band + s.RingAlley) / rows;
            float slot = Mathf.PI * 2f / wedgeCount;
            float span = slot * Mathf.Clamp01(s.WedgeFill);

            for (int w = 0; w < wedgeCount; w++)
            {
                float centre = WedgeCentre(w, wedgeCount, wedgePhaseRadians);
                for (int row = 0; row < rows; row++)
                {
                    float rowInner = innerRadius + row * pitch;
                    float rowOuter = rowInner + pitch - s.RingAlley;
                    float rowMid = (rowInner + rowOuter) * 0.5f;
                    float rowDepth = rowOuter - rowInner;
                    float arcLength = span * rowMid;
                    float startAngle = centre - span * 0.5f;
                    float t = row / (float)Mathf.Max(1, rows - 1);
                    int maxStoreys = Mathf.Max(1, Mathf.RoundToInt(Mathf.Lerp(s.MaxStoreysInner, s.MaxStoreysOuter, t)));

                    float cursor = Range(rng, 0f, s.MinGap * 2f);
                    int sinceLane = 0;
                    while (true)
                    {
                        if (plots.Count >= s.MaxPlots) return plots;

                        float width = Range(rng, s.MinPlotWidth, s.MaxPlotWidth);
                        if (cursor + width > arcLength) break;

                        float a0 = startAngle + cursor / rowMid;
                        float a1 = startAngle + (cursor + width) / rowMid;
                        float blockedUntil = CanalBlock(a0, a1, rowMid, radialCanalCount, radialCanalWidth,
                            radialCanalPhase, s.CanalClearance, startAngle);
                        if (blockedUntil > cursor)
                        {
                            cursor = blockedUntil;
                            sinceLane = 0;
                            continue;
                        }

                        float depth = Mathf.Max(2.5f, rowDepth - Range(rng, 0f, 0.8f));
                        var plot = new ShantyPlot
                        {
                            Wedge = w,
                            Row = row,
                            Angle = startAngle + (cursor + width * 0.5f) / rowMid,
                            Radius = rowMid + Range(rng, -0.5f, 0.5f) * (rowDepth - depth),
                            Width = width,
                            Depth = depth,
                            YawJitter = Range(rng, -6f, 6f),
                        };
                        StackStoreys(plot, maxStoreys, rng, s);
                        double roof = rng.NextDouble();
                        plot.Roof = roof < s.TankChance ? ShantyRoof.WaterTank
                            : roof < s.TankChance + s.ShedChance ? ShantyRoof.Shed : ShantyRoof.None;
                        plots.Add(plot);

                        cursor += width;
                        sinceLane++;
                        if (s.LaneEvery > 0 && sinceLane >= s.LaneEvery)
                        {
                            cursor += s.LaneWidth;
                            sinceLane = 0;
                        }
                        else
                        {
                            cursor += rng.NextDouble() < s.GapChance ? Range(rng, s.MinGap, s.MaxGap) : s.MinGap;
                        }
                    }
                }
            }
            return plots;
        }

        private static void StackStoreys(ShantyPlot plot, int maxStoreys, System.Random rng, ShantyWedgeSettings s)
        {
            int count = rng.Next(1, maxStoreys + 1);
            float bottom = 0f;
            float width = plot.Width, depth = plot.Depth, offsetX = 0f, offsetZ = 0f;
            for (int i = 0; i < count; i++)
            {
                float height = i == 0 ? Range(rng, s.BaseStoreyMin, s.BaseStoreyMax)
                    : Range(rng, s.UpperStoreyMin, s.UpperStoreyMax);
                if (i > 0)
                {
                    // Each shack sits on the one below, a little smaller and pushed off-centre, and may
                    // cantilever past it by up to Overhang — the stacked, propped silhouette of K1/K3.
                    width = Mathf.Clamp(width * Range(rng, 0.72f, 1.04f), 2.4f, plot.Width + s.Overhang * 2f);
                    depth = Mathf.Clamp(depth * Range(rng, 0.7f, 1.0f), 2.2f, plot.Depth + s.Overhang * 2f);
                    offsetX = Mathf.Clamp(offsetX + Range(rng, -0.6f, 0.6f), -s.Overhang, s.Overhang);
                    offsetZ = Mathf.Clamp(offsetZ + Range(rng, -0.5f, 0.5f), -s.Overhang, s.Overhang);
                }
                plot.Storeys.Add(new ShantyStorey
                {
                    Bottom = bottom,
                    Height = height,
                    OffsetX = offsetX,
                    OffsetZ = offsetZ,
                    Width = width,
                    Depth = depth,
                });
                bottom += height;
            }
        }

        /// <summary>If the arc [a0, a1] at <paramref name="radius"/> crosses a radial canal (plus
        /// clearance), returns the arc-length cursor just past that canal; otherwise -1.</summary>
        private static float CanalBlock(float a0, float a1, float radius, int canalCount, float canalWidth,
            float phase, float clearance, float startAngle)
        {
            if (canalCount <= 0) return -1f;
            float halfAngle = (canalWidth * 0.5f + clearance) / radius;
            float mid = (a0 + a1) * 0.5f;
            float halfSpan = (a1 - a0) * 0.5f;
            for (int c = 0; c < canalCount; c++)
            {
                float canal = RadialCanalAngle(c, canalCount, phase);
                float d = AngleDelta(canal, mid);
                if (Mathf.Abs(d) < halfSpan + halfAngle)
                {
                    float clearAngle = mid + d + halfAngle;          // the far edge of the canal strip
                    return (clearAngle - startAngle) * radius + 0.01f;
                }
            }
            return -1f;
        }

        private static float Range(System.Random rng, float min, float max)
        {
            return min + (float)rng.NextDouble() * (max - min);
        }
    }
}
