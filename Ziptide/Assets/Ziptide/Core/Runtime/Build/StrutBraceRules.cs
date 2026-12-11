using System.Collections.Generic;

namespace Ziptide.Core
{
    /// <summary>
    /// PORTAL SLICE step 5 — the pure rules around a strut brace that gates a repair. Kept beside
    /// <see cref="StrutGraph"/> so the scene translators (StrutBraceRuntime, StrutItem) hold no rules.
    /// </summary>
    public static class StrutBraceRules
    {
        /// <summary>Default snap reach: each strut end must land this close to a hub (metres).</summary>
        public const float DefaultSnapRadius = 0.08f;

        /// <summary>RILL's hesitation line at a cracked mount nobody has started bracing.</summary>
        public const string MountIntroLineId = "STRUT_MOUNT_INTRO";
        /// <summary>RILL's hint after the second strut that wouldn't seat.</summary>
        public const string WrongGapLineId = "STRUT_WRONG_GAP";
        /// <summary>How close the player stands before the mount counts as "looked at" (metres).</summary>
        public const float IntroRadius = 3.0f;
        /// <summary>How long the player lingers there, with nothing placed, before RILL speaks (seconds).</summary>
        public const float IntroHesitationSeconds = 12f;
        /// <summary>Failed releases before the length hint.</summary>
        public const int WrongGapMisses = 2;

        /// <summary>Should RILL give the length hint after this many misses? Once, on the threshold.</summary>
        public static bool ShouldHintAfterMiss(int misses) => misses == WrongGapMisses;

        /// <summary>
        /// The intro's hesitation clock: time near the mount accrues only while nothing is placed;
        /// stepping away resets it. Returns the new lingering time; speak when it reaches the threshold.
        /// </summary>
        public static float AccrueHesitation(float lingered, float dt, float distance, int placed)
        {
            if (placed > 0 || distance > IntroRadius) return 0f;
            return lingered + (dt > 0f ? dt : 0f);
        }

        /// <summary>
        /// May the gated machine's repair start? Same forgiveness law as the cast-off coupler gate:
        /// no brace defined for the machine → open; brace defined but not in the scene (dev warp,
        /// layout drift) → open, so a missing brace can never strand the route; otherwise only once braced.
        /// </summary>
        public static bool IsRepairOpen(bool braceDefined, bool braceFound, bool braced)
            => !braceDefined || !braceFound || braced;

        /// <summary>The profile flag written once a frame is braced. RILL's braced line keys off it, and
        /// a reload rebuilds the finished brace from it.</summary>
        public static string BracedFlag(string frameId) => "STRUT_BRACED_" + (frameId ?? string.Empty).ToUpperInvariant();

        /// <summary>The waiting line a gated repair logs. Deliberately not a BLOCKED/FAIL tag: a player
        /// trying the panel early is normal play, and the session problems filter must stay clean.</summary>
        public static string RepairWaitingLog(string machineId, string frameId) =>
            $"ZIPTIDE: REPAIR_WAITING id={machineId} reason=unbraced frame={frameId}";

        /// <summary>
        /// The hub nearest to a point, if one is within <paramref name="radius"/>; null otherwise.
        /// Hub positions must be in the same space as the point (the translator passes world space).
        /// </summary>
        public static string NearestHub(float x, float y, float z, IReadOnlyList<StrutHub> hubs, float radius)
        {
            if (hubs == null || radius <= 0f) return null;
            string best = null;
            float bestSq = radius * radius;
            for (int i = 0; i < hubs.Count; i++)
            {
                float dx = hubs[i].X - x, dy = hubs[i].Y - y, dz = hubs[i].Z - z;
                float sq = dx * dx + dy * dy + dz * dz;
                if (sq <= bestSq)
                {
                    bestSq = sq;
                    best = hubs[i].Id;
                }
            }
            return best;
        }

        /// <summary>
        /// Which hub pair a released strut is offering, from its two end points. Null when either end
        /// is out of reach of every hub, or both ends found the same hub.
        /// </summary>
        public static bool TryFindHubPair(float ax, float ay, float az, float bx, float by, float bz,
            IReadOnlyList<StrutHub> hubs, float radius, out string hubA, out string hubB)
        {
            hubA = NearestHub(ax, ay, az, hubs, radius);
            hubB = NearestHub(bx, by, bz, hubs, radius);
            if (hubA == null || hubB == null || hubA == hubB)
            {
                hubA = hubB = null;
                return false;
            }
            return true;
        }
    }
}
