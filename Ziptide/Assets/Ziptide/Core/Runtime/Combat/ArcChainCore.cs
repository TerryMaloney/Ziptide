using System.Collections.Generic;
using UnityEngine;

namespace Ziptide.Core
{
    /// <summary>
    /// Pure rules for the Arc Caster's chain lightning (arsenal roadmap "Arc Rifle: chain to a 2nd
    /// target"). Two jobs, both deterministic so EditMode tests pin them:
    /// 1. <see cref="BuildChain"/>: which targets the bolt visits. Greedy nearest-first from the last
    ///    link, never the same target twice, at most <c>maxJumps</c> hops of at most <c>jumpRadius</c>
    ///    metres. Ties go to the lower candidate index, so the same scene always chains the same way.
    /// 2. <see cref="BuildBolt"/>: the jagged points of one bolt segment. Endpoints are exact (the
    ///    bolt always touches muzzle and target); interior points wander sideways by up to
    ///    <c>jitter</c>, tapered to zero at both ends so the bolt looks anchored, seeded so a flicker
    ///    frame can be reproduced.
    /// No MonoBehaviour, no physics, no allocation beyond the caller's buffers.
    /// </summary>
    public static class ArcChainCore
    {
        public const int DefaultMaxJumps = 3;
        public const float DefaultJumpRadius = 6f;
        public const float DefaultJitter = 0.18f;
        public const float DefaultSegmentLength = 0.45f;
        public const int MinSegments = 3;
        public const int MaxSegments = 24;
        public const float LinkWidthFalloff = 0.75f;

        /// <summary>
        /// Ordered target indices for one shot: <paramref name="firstIndex"/> first, then each next
        /// link is the nearest unvisited candidate within <paramref name="jumpRadius"/> of the previous
        /// link. Returns an empty chain when <paramref name="firstIndex"/> is not a valid candidate
        /// (a miss does not chain). Writes into <paramref name="result"/> when given (cleared first).
        /// </summary>
        public static List<int> BuildChain(int firstIndex, IReadOnlyList<Vector3> candidates,
            int maxJumps, float jumpRadius, List<int> result = null)
        {
            if (result == null) result = new List<int>();
            result.Clear();
            if (candidates == null || firstIndex < 0 || firstIndex >= candidates.Count) return result;

            result.Add(firstIndex);
            if (maxJumps <= 0 || jumpRadius <= 0f) return result;

            float maxSqr = jumpRadius * jumpRadius;
            int current = firstIndex;
            for (int jump = 0; jump < maxJumps; jump++)
            {
                int best = -1;
                float bestSqr = float.MaxValue;
                Vector3 from = candidates[current];
                for (int i = 0; i < candidates.Count; i++)
                {
                    if (result.Contains(i)) continue;
                    float sqr = (candidates[i] - from).sqrMagnitude;
                    if (sqr > maxSqr) continue;
                    // Strictly-less keeps the lower index on a tie: deterministic.
                    if (sqr < bestSqr)
                    {
                        bestSqr = sqr;
                        best = i;
                    }
                }
                if (best < 0) break;
                result.Add(best);
                current = best;
            }
            return result;
        }

        /// <summary>How many segments a bolt of <paramref name="length"/> metres gets: about one per
        /// <paramref name="segmentLength"/>, clamped to [MinSegments, MaxSegments] so a point-blank
        /// shot still zig-zags and a long one stays cheap.</summary>
        public static int SegmentsFor(float length, float segmentLength = DefaultSegmentLength)
        {
            if (segmentLength <= 0f) segmentLength = DefaultSegmentLength;
            int n = Mathf.CeilToInt(Mathf.Max(0f, length) / segmentLength);
            return Mathf.Clamp(n, MinSegments, MaxSegments);
        }

        /// <summary>
        /// Fill <paramref name="output"/>[0..segments] with a jagged path from <paramref name="from"/> to
        /// <paramref name="to"/>. output[0] == from and output[segments] == to exactly. Interior points
        /// sit on the straight line plus a sideways offset of at most <c>jitter * sin(pi * t)</c>.
        /// Same inputs and seed always give the same points. Returns the number of points written
        /// (segments + 1), or 0 when the buffer is too small.
        /// </summary>
        public static int BuildBolt(Vector3 from, Vector3 to, int seed, float jitter, int segments, Vector3[] output)
        {
            if (segments < 1) segments = 1;
            if (output == null || output.Length < segments + 1) return 0;

            Vector3 delta = to - from;
            Vector3 dir = delta.sqrMagnitude > 1e-8f ? delta.normalized : Vector3.forward;
            Vector3 side = Vector3.Cross(dir, Mathf.Abs(dir.y) < 0.95f ? Vector3.up : Vector3.right).normalized;
            Vector3 up = Vector3.Cross(side, dir).normalized;

            var rng = new ArcRng(seed);
            output[0] = from;
            for (int i = 1; i < segments; i++)
            {
                float t = (float)i / segments;
                float taper = Mathf.Sin(Mathf.PI * t);
                float a = rng.NextSigned();
                float b = rng.NextSigned();
                // Keep the offset inside a circle of radius jitter*taper (not a square).
                float len = Mathf.Sqrt(a * a + b * b);
                if (len > 1f) { a /= len; b /= len; }
                output[i] = from + delta * t + (side * a + up * b) * (Mathf.Max(0f, jitter) * taper);
            }
            output[segments] = to;
            return segments + 1;
        }

        /// <summary>Visual width of link <paramref name="linkIndex"/> (0 = muzzle to first target):
        /// each hop is thinner, so the eye reads the chain's direction.</summary>
        public static float LinkWidth(float baseWidth, int linkIndex)
        {
            if (linkIndex <= 0) return baseWidth;
            return baseWidth * Mathf.Pow(LinkWidthFalloff, linkIndex);
        }
    }

    /// <summary>Tiny xorshift PRNG: deterministic per seed, no UnityEngine.Random global state, so a
    /// test or a replay sees the same bolt.</summary>
    public struct ArcRng
    {
        private uint _state;

        public ArcRng(int seed)
        {
            _state = (uint)seed ^ 0x9E3779B9u;
            if (_state == 0) _state = 0x6D2B79F5u;
        }

        public uint NextUInt()
        {
            uint x = _state;
            x ^= x << 13;
            x ^= x >> 17;
            x ^= x << 5;
            _state = x;
            return x;
        }

        /// <summary>Uniform in [0, 1).</summary>
        public float Next01() => (NextUInt() >> 8) * (1f / 16777216f);

        /// <summary>Uniform in [-1, 1).</summary>
        public float NextSigned() => Next01() * 2f - 1f;
    }
}
