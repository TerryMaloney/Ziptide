using System;
using UnityEngine;
using Ziptide.Core;

namespace Ziptide.Content
{
    /// <summary>Only reviewed district releases enter Resources/Story/Editions. Drafts stay editor-only.</summary>
    [CreateAssetMenu(menuName="Ziptide/Story/Published district dispatch")]
    public sealed class LodgeDispatch : ScriptableObject
    {
        public string editionKind,dispatchLine,unlockFlag;
        static LodgeDispatch[] releases;
        public static LodgeDispatch[] Published => releases ??= Resources.LoadAll<LodgeDispatch>("Story/Editions");
        public string Caption => (editionKind=="story"?"Disturbance: ":"Lodge: ")+dispatchLine;
        public bool Visible(PlayerProfile p) =>
            p!=null && !string.IsNullOrWhiteSpace(unlockFlag) && p.HasFlag(unlockFlag) &&
            !string.IsNullOrWhiteSpace(dispatchLine) && dispatchLine.Length<=120 &&
            !dispatchLine.Contains("\n") && !dispatchLine.Contains("\r") &&
            (editionKind=="story" || (editionKind=="lodge" && WorkOrders.CanWrite(p,WorkOrders.Pattern.District)));
    }
}
