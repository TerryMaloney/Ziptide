using UnityEngine;
using Ziptide.Content;
using Ziptide.Core;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// PORTAL SLICE step 9 — logs SLICE_COMPLETE once per save when a travel lands in Toxic City with
    /// the W000 coupler mount braced (rule: <see cref="SliceCompletion"/>). A static boot hook, so no
    /// scene or _Boot edit; it unsubscribes before subscribing so a domain reload can't double it.
    /// </summary>
    public static class SliceCompletionHook
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Install()
        {
            TravelCoordinator.TravelCompleted -= OnTravelCompleted;
            TravelCoordinator.TravelCompleted += OnTravelCompleted;
        }

        private static void OnTravelCompleted(string destination)
        {
            var profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            if (profile == null) return;
            bool braced = profile.HasFlag(StrutBraceRules.BracedFlag(StrutFrameLibrary.W000CouplerFrameId));
            if (!SliceCompletion.IsComplete(destination, braced, profile.HasFlag(SliceCompletion.CompleteFlag))) return;
            profile.SetFlag(SliceCompletion.CompleteFlag);
            Debug.Log(SliceCompletion.Log(destination, RecoveryBuildProfile.CompiledProfile.Name));
        }
    }
}
