using System;
using System.Collections.Generic;

namespace Ziptide.Core.Verification
{
    /// <summary>
    /// Conservation check for payouts and crafting: snapshot a profile's balances, let the game do
    /// its thing, then compare what actually moved against what the rules say should have moved.
    /// Any difference is either a duplicate payout (too much in), a lost ingredient (too little out)
    /// or free crafting (too little out). The ledger is checked too, so a balance change with no
    /// ledger entry (a bypass of RewardRouter) is caught even when the totals happen to agree.
    /// </summary>
    public sealed class ResourceSnapshot
    {
        private readonly Dictionary<string, double> _balances = new Dictionary<string, double>(StringComparer.Ordinal);
        public int LedgerCount { get; private set; }

        public static ResourceSnapshot Of(PlayerProfile profile)
        {
            var snap = new ResourceSnapshot();
            if (profile == null) return snap;
            if (profile.resources != null)
                foreach (ResourceAmount r in profile.resources)
                {
                    if (r == null || string.IsNullOrEmpty(r.id)) continue;
                    snap._balances.TryGetValue(r.id, out double existing);
                    snap._balances[r.id] = existing + r.amount;
                }
            snap.LedgerCount = profile.ledger != null ? profile.ledger.Count : 0;
            return snap;
        }

        public double Get(string id) => _balances.TryGetValue(id, out double v) ? v : 0.0;

        public IEnumerable<string> Ids => _balances.Keys;
    }

    public sealed class ConservationResult
    {
        /// <summary>Resources whose balance moved differently from the expected net change.</summary>
        public int Discrepancies;
        /// <summary>Largest absolute gap between expected and actual movement.</summary>
        public double WorstGap;
        /// <summary>Sum of (actual − expected) where positive: value created from nothing.</summary>
        public double Surplus;
        /// <summary>Sum of (expected − actual) where positive: value that went missing or was not paid.</summary>
        public double Shortfall;
        /// <summary>Resources whose balance change was not matched by ledger entries written in between.</summary>
        public int UnledgeredChanges;
        public readonly List<string> Details = new List<string>();
    }

    public static class ResourceConservation
    {
        public const double Tolerance = 1e-9;

        /// <summary>Compare before → after against <paramref name="expectedNet"/> (resource → net change).
        /// Resources not listed are expected not to move.</summary>
        public static ConservationResult Check(ResourceSnapshot before, PlayerProfile after,
            IDictionary<string, double> expectedNet)
        {
            var result = new ConservationResult();
            ResourceSnapshot now = ResourceSnapshot.Of(after);
            var ids = new SortedSet<string>(StringComparer.Ordinal);
            foreach (string id in before.Ids) ids.Add(id);
            foreach (string id in now.Ids) ids.Add(id);
            if (expectedNet != null) foreach (string id in expectedNet.Keys) ids.Add(id);

            foreach (string id in ids)
            {
                double expected = 0;
                if (expectedNet != null) expectedNet.TryGetValue(id, out expected);
                double actual = now.Get(id) - before.Get(id);
                double gap = actual - expected;
                if (Math.Abs(gap) > Tolerance)
                {
                    result.Discrepancies++;
                    if (gap > 0) result.Surplus += gap; else result.Shortfall += -gap;
                    if (Math.Abs(gap) > result.WorstGap) result.WorstGap = Math.Abs(gap);
                    result.Details.Add(id + ": expected " + expected + " actual " + actual);
                }

                double ledgered = LedgerDelta(after, before.LedgerCount, id);
                if (Math.Abs(ledgered - actual) > Tolerance)
                {
                    result.UnledgeredChanges++;
                    result.Details.Add(id + ": balance moved " + actual + " but ledger shows " + ledgered);
                }
            }
            return result;
        }

        private static double LedgerDelta(PlayerProfile profile, int fromIndex, string id)
        {
            double sum = 0;
            if (profile?.ledger == null) return sum;
            for (int i = Math.Max(0, fromIndex); i < profile.ledger.Count; i++)
            {
                LedgerEntry e = profile.ledger[i];
                if (e != null && e.resourceId == id) sum += e.delta;
            }
            return sum;
        }
    }
}
