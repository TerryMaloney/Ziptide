using System.Collections.Generic;
using UnityEngine;

namespace Ziptide.Core
{
    /// <summary>One authored stretch of navigable water: an axis-aligned rectangle on the XZ plane.</summary>
    public struct CanalRect
    {
        public Vector2 Center;
        public Vector2 HalfSize;

        public CanalRect(Vector3 center, Vector2 size)
        {
            Center = new Vector2(center.x, center.z);
            HalfSize = size * 0.5f;
        }
    }

    /// <summary>
    /// THE WATERWAY (⚖ Terry: "the lizard creature interacts with the player's BOAT in the canals").
    /// The canals were decoration — sludge rectangles you walked past. This is the rule that makes
    /// them a route: where the skiff may go, and where it gets pushed back to when it tries to
    /// leave. The city's ring canal is the real highway (a full circuit at canalRingRadius), with
    /// the authored canal rectangles hanging off it.
    ///
    /// Pure, because "can the boat be here" has to be answerable in a test rather than discovered
    /// on a headset by a boat sitting on a plaza. The correction is a PUSH toward water, never a
    /// teleport or a hard stop — a boat that snaps or freezes is a comfort problem, and being
    /// nudged back into the channel reads as the hull grounding out.
    /// </summary>
    public static class CanalWaterCore
    {
        /// <summary>How far outside the water the hull may drift before it is pushed back (m).</summary>
        public const float ShoreTolerance = 1.2f;

        /// <summary>Metres per second the correction pushes at full commitment.</summary>
        public const float CorrectionSpeed = 3.5f;

        /// <summary>Inside the ring canal's channel? ringWidth is the full width of the water.</summary>
        public static bool InRingCanal(Vector3 position, float ringRadius, float ringWidth)
        {
            if (ringRadius <= 0f || ringWidth <= 0f) return false;
            float r = new Vector2(position.x, position.z).magnitude;
            return Mathf.Abs(r - ringRadius) <= ringWidth * 0.5f + ShoreTolerance;
        }

        public static bool InRect(Vector3 position, CanalRect rect)
        {
            float dx = Mathf.Abs(position.x - rect.Center.x);
            float dz = Mathf.Abs(position.z - rect.Center.y);
            return dx <= rect.HalfSize.x + ShoreTolerance && dz <= rect.HalfSize.y + ShoreTolerance;
        }

        public static bool IsNavigable(Vector3 position, IList<CanalRect> rects, float ringRadius, float ringWidth)
        {
            if (InRingCanal(position, ringRadius, ringWidth)) return true;
            if (rects == null) return false;
            for (int i = 0; i < rects.Count; i++)
                if (InRect(position, rects[i])) return true;
            return false;
        }

        /// <summary>
        /// Direction (XZ, normalized; zero when already navigable) to nudge a hull back toward the
        /// nearest water. Prefers the ring canal because it is the through-route: a boat pushed
        /// into a dead-end rectangle would be "rescued" into a trap.
        /// </summary>
        public static Vector3 CorrectionDirection(Vector3 position, IList<CanalRect> rects,
            float ringRadius, float ringWidth)
        {
            if (IsNavigable(position, rects, ringRadius, ringWidth)) return Vector3.zero;

            Vector3 best = Vector3.zero;
            float bestDistance = float.MaxValue;

            if (ringRadius > 0f && ringWidth > 0f)
            {
                Vector2 flat = new Vector2(position.x, position.z);
                float r = flat.magnitude;
                if (r > 0.001f)
                {
                    float d = Mathf.Abs(r - ringRadius);
                    if (d < bestDistance)
                    {
                        bestDistance = d;
                        Vector2 toward = flat.normalized * (r > ringRadius ? -1f : 1f);
                        best = new Vector3(toward.x, 0f, toward.y);
                    }
                }
            }

            if (rects != null)
            {
                for (int i = 0; i < rects.Count; i++)
                {
                    Vector2 c = rects[i].Center;
                    Vector2 delta = c - new Vector2(position.x, position.z);
                    float d = delta.magnitude;
                    if (d < bestDistance && d > 0.001f)
                    {
                        bestDistance = d;
                        best = new Vector3(delta.normalized.x, 0f, delta.normalized.y);
                    }
                }
            }

            return best;
        }
    }

    /// <summary>Optional local challenge. A miss leaves the same arch available for recovery.</summary>
    public sealed class QuayRun
    {
        public const int Count=6;
        public int Cleared {get; private set;}
        public bool Finished => Cleared==Count;
        public Vector3 Target {get; private set;}
        /// <summary>Recon demonstrates at gate two. Two later crossings put the inside or
        /// outside lane under fire. Never lock onto a rider or change their steering.</summary>
        public bool Recon => Started && Cleared==1;
        public bool Guarded => Started && (Cleared==2 || Cleared==4);
        public int Dodges {get; private set;}
        public int Tags {get; private set;}
        public float Charge {get; private set;}
        public float Flight => Charge>=1.55f ? 1f : Mathf.Clamp01((Charge-1.1f)/.45f);
        public Vector3 Strike => Target.normalized*(Target.magnitude+_pattern*(Cleared==2?1:-1)*.65f);
        public void Advance(float dt,bool visible)
        {
            Charge=visible && Guarded ? Mathf.Min(1.55f,Charge+Mathf.Clamp(dt,0,.1f)) : 0;
        }
        private Vector3 _start, _previous;
        private float _radius, _lane, _sign;
        private int _pattern;
        public bool Begin(Vector3 origin,float radius,float width,int trip)
        {
            Cleared=Dodges=Tags=0;
            Charge=0;
            _radius=0;
            if(radius<30 || width<6 || !CanalWaterCore.InRingCanal(origin,radius,width)) return false;
            _previous=new Vector3(origin.x,0,origin.z);
            _radius=radius;
            _start=new Vector3(origin.x,0,origin.z).normalized;
            _lane=Mathf.Min(1.35f,width*.5f-2.7f);
            _pattern=trip%2==0?-1:1;
            _sign=0;
            return true;
        }
        public bool Started => _sign!=0 && _radius>0;
        private void Next()
        {
            float offset=Cleared==0 || Cleared==Count-1 ? 0 : _lane*_pattern*(Cleared%2==0?1:-1);
            Target=Quaternion.AngleAxis(_sign*(Cleared+1)*14f/_radius*Mathf.Rad2Deg,Vector3.up)*_start*(_radius+offset);
        }
        public bool Visit(Vector3 point)
        {
            if(_radius<=0 || Finished) return false;
            point.y=0;
            if(!Started)
            {
                float distance=Vector3.Dot(point,Vector3.Cross(Vector3.up,_start));
                if(Mathf.Abs(distance)<1.5f) return false;
                _sign=Mathf.Sign(distance);
                Next();
            }
            // Score the swept hull centre at the arch, not at the edge of a proximity sphere.
            Vector3 previous=_previous;
            _previous=point;
            Vector3 normal=Vector3.Cross(Vector3.up,Target.normalized);
            float before=Vector3.Dot(previous-Target,normal);
            float after=Vector3.Dot(point-Target,normal);
            if(Mathf.Abs(after)>.08f)
            {
                if(before*after>=0 || (point-previous).sqrMagnitude>36f) return false;
                point=Vector3.Lerp(previous,point,before/(before-after));
            }
            if((point-Target).sqrMagnitude>2.4f*2.4f) return false;
            if(Guarded)
            {
                // The impact leaves a charged patch until the hull passes through the arch.
                if(Charge>=1.55f && (point-Strike).sqrMagnitude<1.45f*1.45f) Tags++;
                else Dodges++;
            }
            Charge=0;
            Cleared++;
            if(!Finished) Next();
            return true;
        }
    }
}
