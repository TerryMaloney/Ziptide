using System;
using Ziptide.Core;

namespace Ziptide.Content
{
    /// <summary>Only successful repairs queue a decision. Existing reward receipts remain authoritative.</summary>
    public static class WorkOrders
    {
        const string Pending="order:open:", Spec="order:spec:", Need="order:need:";
        public static void Offer(PlayerProfile profile, JobDefinition job, string scene)
        {
            if(profile==null || !job || string.IsNullOrEmpty(job.jobId) || string.IsNullOrEmpty(scene) ||
               job.steps==null || !job.steps.Exists(step=>step is RepairMachineCountStepDefinition)) return;
            string id=scene+"/"+job.jobId;
            if(!profile.HasFlag(Spec+id) && !profile.HasFlag(Need+id)) profile.SetFlag(Pending+id);
        }
        public static string Next(PlayerProfile profile)
        {
            var flag=profile?.flags.Find(x=>x!=null && x.StartsWith(Pending,StringComparison.Ordinal));
            return flag?.Substring(Pending.Length);
        }
        public static bool SuggestNeed(string id)
        {
            return id!=null && (id.StartsWith("ToxicCity/",StringComparison.Ordinal) ||
                id.StartsWith("W005_",StringComparison.Ordinal) || id.StartsWith("W009_",StringComparison.Ordinal));
        }
        /// <summary>Ambient advice, separate from the authored arc beats. Neither choice changes pay.</summary>
        public static string Advice(string id)
        {
            if(SuggestNeed(id)) return id.StartsWith("ToxicCity/",StringComparison.Ordinal)
                ? "RILL: Canals change. Keep their fix?" : "RILL: They live here. Keep their fix?";
            if(id!=null && id.StartsWith("W002_",StringComparison.Ordinal))
                return "RILL: Dry enough. Seal it to spec?";
            return "RILL: Spare parts fit the blueprint.";
        }

        public static bool Close(PlayerProfile p,string id,bool need)
        {
            if(string.IsNullOrEmpty(id) || Next(p)!=id || p.HasFlag(Spec+id) || p.HasFlag(Need+id)) return false;
            p.ClearFlag(Pending+id);
            p.SetFlag((need?Need:Spec)+id);
            bool agreed=need==SuggestNeed(id);
            p.SetFlag((agreed?"order:trusted:":"order:ignored:")+id);
            p.SetFlag(agreed?ZiptideFlags.PLAYER_TRUSTED_RILL:ZiptideFlags.PLAYER_IGNORED_RILL);
            return true;
        }
        public static int Count(PlayerProfile p,bool need) =>
            p.flags.FindAll(x=>x!=null && x.StartsWith(need?Need:Spec,StringComparison.Ordinal)).Count;

        public static int PatternTier(PlayerProfile p)
        {
            if(p==null) return 0;
            if(p.HasFlag(ZiptideFlags.FRAGMENT_T4_FOUND)) return 4;
            if(p.HasFlag(ZiptideFlags.FRAGMENT_T3_FOUND)) return 3;
            if(p.HasFlag(ZiptideFlags.FRAGMENT_T2_FOUND)) return 2;
            return p.HasFlag(ZiptideFlags.FRAGMENT_T1_FOUND)?1:0;
        }
        public enum Pattern { Livery=1, Gear=2, Ship=3, District=4 }
        public static bool CanWrite(PlayerProfile p,Pattern pattern) =>
            (int)pattern>=1 && (int)pattern<=PatternTier(p);

        public static string PatternLabel(PlayerProfile p) => PatternTier(p) switch {
            4=>"District editions", 3=>"Ship parts", 2=>"Gear variants", 1=>"Liveries", _=>"Find a fragment"
        };
    }
}
