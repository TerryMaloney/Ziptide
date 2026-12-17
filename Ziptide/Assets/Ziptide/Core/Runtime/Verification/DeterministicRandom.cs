using System;

namespace Ziptide.Core.Verification
{
    /// <summary>
    /// SplitMix64: a tiny seeded generator for verification fixtures. The same seed gives the same
    /// sequence on every machine and every Unity version (System.Random's sequence is not promised to
    /// stay the same across runtimes, and UnityEngine.Random is global state). No clock is read.
    /// </summary>
    public sealed class DeterministicRandom
    {
        private ulong _state;

        public ulong Seed { get; }

        public DeterministicRandom(ulong seed)
        {
            Seed = seed;
            _state = seed;
        }

        public ulong NextULong()
        {
            unchecked
            {
                _state += 0x9E3779B97F4A7C15UL;
                ulong z = _state;
                z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9UL;
                z = (z ^ (z >> 27)) * 0x94D049BB133111EBUL;
                return z ^ (z >> 31);
            }
        }

        /// <summary>Uniform int in [minInclusive, maxExclusive).</summary>
        public int Range(int minInclusive, int maxExclusive)
        {
            if (maxExclusive <= minInclusive) throw new ArgumentException("empty range");
            ulong span = (ulong)((long)maxExclusive - minInclusive);
            return (int)((long)minInclusive + (long)(NextULong() % span));
        }

        /// <summary>Uniform double in [0, 1).</summary>
        public double NextDouble() => (NextULong() >> 11) * (1.0 / 9007199254740992.0);

        public double Range(double minInclusive, double maxExclusive)
            => minInclusive + (maxExclusive - minInclusive) * NextDouble();

        public bool Chance(double p) => NextDouble() < p;
    }
}
