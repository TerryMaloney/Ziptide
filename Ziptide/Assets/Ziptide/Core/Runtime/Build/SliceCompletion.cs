namespace Ziptide.Core
{
    /// <summary>
    /// PORTAL SLICE step 9 — the slice's win condition as a pure rule: the player arrives in Toxic
    /// City through the Ziptide after bracing the W000 coupler mount. The Golden build profile
    /// (_Boot, W000, ToxicCity) is the slice's build; the full route logs the same tag when it gets there.
    /// </summary>
    public static class SliceCompletion
    {
        public const string CompleteFlag = "SLICE_COMPLETE";

        public static bool IsComplete(string arrivedScene, bool braced, bool alreadyLogged)
            => !alreadyLogged && braced && arrivedScene == ZiptideConstants.SceneToxicCity;

        public static string Log(string arrivedScene, string profileName) =>
            $"ZIPTIDE: SLICE_COMPLETE dest={arrivedScene} profile={profileName}";
    }
}
