using UnityEngine;
using Ziptide.Content;

namespace Ziptide.Ship
{
    /// <summary>
    /// P4b — PURE ring-course progress for the tutorial flight hop (CONTROLS_AND_FLIGHT: "fly
    /// through a few guided rings"). Rings are passed IN ORDER: only the next ring's forward plane crossing
    /// counts, so skipping ahead can't scramble progress, and a passed ring stays passed. No scene
    /// types — the runtime feeds it FlightState.position. Pinned by FlightCourseCoreTests.
    /// </summary>
    public class FlightCourseCore
    {
        private readonly Vector3[] _rings;
        private readonly float _radiusSqr;
        private readonly Vector3[] _path;
        private Vector3 _previous;

        public FlightCourseCore(Vector3[] rings, float ringRadius, Vector3 origin = default)
        {
            _rings = rings ?? new Vector3[0];
            float r = Mathf.Max(0.01f, ringRadius);
            _radiusSqr = r * r;
            _path = new Vector3[_rings.Length + 1];
            _path[0] = _previous = origin;
            _rings.CopyTo(_path, 1);
        }

        public int RingCount => _rings.Length;
        public int NextRing { get; private set; }
        public bool IsComplete => NextRing >= _rings.Length;

        /// <summary>Advance against the ship's current position. Returns true the frame a ring is
        /// newly passed (the runtime logs / dings on true).</summary>
        public bool Advance(Vector3 shipPosition) {
            var start = _previous;
            _previous = shipPosition;
            return Advance(start, shipPosition);
        }

        /// <summary>Closest point on this frame's path prevents tunneling at boost speed.</summary>
        public bool Advance(Vector3 previous,Vector3 shipPosition)
        {
            if (IsComplete) return false;
            Vector3 center = _rings[NextRing];
            Vector3 normal = FlightBoundsCore.PathAxis(_path, NextRing + 1);
            float before = Vector3.Dot(previous - center, normal);
            float after = Vector3.Dot(shipPosition - center, normal);
            if (!(before < 0f && after >= 0f)) return false;
            var crossing = previous + (shipPosition - previous) * (-before / (after - before));
            if ((crossing - center).sqrMagnitude >= _radiusSqr) return false;
            NextRing++;
            return true;
        }
    }
}
