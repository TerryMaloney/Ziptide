using Ziptide.Core;

namespace Ziptide.Content
{
    /// <summary>
    /// Pure helper for spending a <see cref="RecipeDefinition"/>'s costs against a
    /// <see cref="PlayerProfile"/> inventory — the shared primitive behind build / repair / craft.
    /// No Unity scene refs; fully EditMode-testable. All-or-nothing: a failed spend deducts nothing.
    /// </summary>
    public static class RecipeService
    {
        /// <summary>True if the profile can pay every cost in the recipe. A null / empty recipe is free.</summary>
        public static bool CanAfford(PlayerProfile profile, RecipeDefinition recipe)
        {
            if (recipe == null || recipe.costs == null || recipe.costs.Count == 0) return true;
            if (profile == null) return false;
            for (int i = 0; i < recipe.costs.Count; i++)
            {
                var c = recipe.costs[i];
                if (c == null || string.IsNullOrEmpty(c.resourceId) || c.amount <= 0) continue;
                double balance = profile.GetResource(c.resourceId);
                double total = Total(recipe, i);
                if (double.IsNaN(balance) || double.IsInfinity(balance) ||
                    double.IsNaN(total) || double.IsInfinity(total) || balance < total) return false;
            }
            return true;
        }

        // Small ingredient lists: aggregate without allocating per factory tick.
        // Only the first valid row for an id owns its ledger entry.
        private static double Total(RecipeDefinition recipe, int row)
        {
            double total = 0;
            for (int j = 0; j < recipe.costs.Count; j++)
            {
                var cost = recipe.costs[j];
                if (cost == null || cost.resourceId != recipe.costs[row].resourceId || cost.amount <= 0) continue;
                if (j < row) return 0;
                total += cost.amount;
            }
            return total;
        }

        /// <summary>Deduct the recipe's costs from the profile if (and only if) affordable.
        /// Returns true on success; on failure nothing is deducted.</summary>
        public static bool TrySpend(PlayerProfile profile, RecipeDefinition recipe)
        {
            if (!CanAfford(profile, recipe)) return false;
            if (recipe == null || recipe.costs == null) return true;
            for (int i = 0; i < recipe.costs.Count; i++)
            {
                var c = recipe.costs[i];
                if (c == null || string.IsNullOrEmpty(c.resourceId) || c.amount <= 0) continue;
                double total = Total(recipe, i);
                if (total > 0 && !RewardRouter.TrySpend(profile, LedgerSource.RecipeCost,
                    c.resourceId, total, reason: recipe.id)) return false;
            }
            return true;
        }
    }
}
