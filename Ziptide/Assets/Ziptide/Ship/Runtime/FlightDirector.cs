using UnityEngine;
using Ziptide.Content;
using Ziptide.Core;

namespace Ziptide.Ship
{
    /// <summary>Lane-space guidance. No camera movement or automatic yaw. Player input always wins.</summary>
    public static class FlightDirector
    {
        public const string Certificate="flight:relay:qualified";
        public static void Assist(FlightState ship,FlightParams p,Vector3 gate,ref FlightInputFrame frame)
        {
            if(frame.Throttle<=0 || frame.YawSnap!=0 || ship.rollDirection!=0) return;
            var delta=Quaternion.Euler(0,-ship.yawDeg,0)*(gate-ship.position);
            if(delta.z<=1 || delta.z>160) return;
            float speed=Mathf.Max(6,ship.speed);
            float eta=Mathf.Max(.45f,delta.z/speed);
            if(Mathf.Abs(frame.Strafe)<.01f)
                frame.Strafe=Mathf.Clamp(delta.x/(eta*Mathf.Max(1,p.maxSpeed*p.strafeFraction)),-.9f,.9f);
            float pitch=Mathf.Atan2(delta.y,delta.z)*Mathf.Rad2Deg;
            if(Mathf.Abs(frame.Pitch)<.01f)
                frame.Pitch=Mathf.Clamp((pitch-ship.pitchDeg)*3/Mathf.Max(1,p.pitchRateDeg),-.65f,.65f);
        }

        /// <summary>Signed cross-track cue and predicted distance needed to coast to rest.</summary>
        public static string Cue(FlightState ship,FlightParams p,Vector3 gate)
        {
            var d=Quaternion.Inverse(FlightModel.Orientation(ship))*(gate-ship.position);
            if(d.z<0) return "GATE BEHIND / REVERSE";
            string horizontal=Mathf.Abs(d.x)<2 ? "" : d.x>0 ? "RIGHT " : "LEFT ";
            string vertical=Mathf.Abs(d.y)<2 ? "" : d.y>0 ? "UP" : "DOWN";
            string aim=horizontal.Length+vertical.Length==0 ? "ON LINE" : horizontal+vertical;
            float stop=ship.speed*ship.speed/(2*Mathf.Max(1,p.accel));
            return aim+"   "+Mathf.RoundToInt(d.magnitude)+"m  /  STOP "+Mathf.RoundToInt(stop)+"m";
        }

        public static int Best(PlayerProfile p,string lane,bool assisted)
        {
            string prefix="flight:best2:"+lane+(assisted?":guide:":":manual:");
            var flag=p?.flags.Find(f=>f!=null && f.StartsWith(prefix,System.StringComparison.Ordinal));
            return flag!=null && int.TryParse(flag.Substring(prefix.Length),out int ms) ? ms : 0;
        }

        public static bool Record(PlayerProfile p,string lane,bool assisted,int ms)
        {
            if(p==null || ms<=0) return false;
            p.SetFlag(Certificate);
            int old=Best(p,lane,assisted);
            if(old>0 && old<=ms) return false;
            string prefix="flight:best2:"+lane+(assisted?":guide:":":manual:");
            p.flags.RemoveAll(f=>f!=null && f.StartsWith(prefix,System.StringComparison.Ordinal));
            p.SetFlag(prefix+ms);
            return true;
        }
    }
}
