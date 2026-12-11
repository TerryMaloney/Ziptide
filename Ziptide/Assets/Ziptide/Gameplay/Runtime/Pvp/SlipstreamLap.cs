using UnityEngine;

namespace Ziptide.Gameplay
{
    public interface ICircuitRoom
    {
        bool Paired { get; }
        int PeerBest { get; }
        bool Publish(int milliseconds);
    }

    // The line segment between samples catches fast crossings without trigger colliders.
    public sealed class SlipstreamLap
    {
        public static readonly Vector3[] Route = {
            new(-13,0,0), new(-12,0,8), new(-6,0,12), new(1,0,8),
            new(8,0,12), new(13,0,6), new(10,0,0), new(13,0,-7),
            new(6,0,-12), new(-1,0,-8), new(-8,0,-12), new(-13,0,-7)
        };
        public int Next { get; private set; }
        public bool Running { get; private set; }
        public int Best { get; private set; }
        public int Last { get; private set; }
        private double _start;
        public double Elapsed(double now) => Running ? now - _start : 0;
        public void Cancel() { Running = false; Next = 0; }
        public static Vector3 Forward(int i) =>
            (Route[(i+1)%Route.Length] - Route[(i+Route.Length-1)%Route.Length]).normalized;

        public bool Step(Vector3 from, Vector3 to, double now)
        {
            if ((to-from).sqrMagnitude > 16 || to.y < 0 || to.y > 4)
            {
                Cancel();
                return false;
            }
            Vector3 gate = Route[Next], axis = Forward(Next);
            float a = Vector3.Dot(from-gate,axis), b = Vector3.Dot(to-gate,axis);
            if (a >= 0 || b < 0) return false;
            var hit = Vector3.Lerp(from,to,-a/(b-a)) - gate;
            hit.y = 0;
            if (hit.sqrMagnitude > 4) return false;
            if (!Running) { Running = true; _start = now; }
            else if (Next == 0)
            {
                Last = Mathf.Max(1, Mathf.RoundToInt((float)(now-_start)*1000));
                if (Best == 0 || Last < Best) Best = Last;
                _start = now; // rolling laps
            }
            Next = (Next+1)%Route.Length;
            return true;
        }
    }
}
