#if UNITY_EDITOR
using System;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Ziptide.Editor.Art
{
    /// <summary>
    /// The SLV-01 "Scrapper" HERO HULL — the Tier-C mesh SHIP_SCAVENGER_VISUAL_SPEC §4 waits for.
    /// Fulfils <see cref="ScrapperHullId"/> through the ART REGISTRY seam, so ShipHullBuilder never
    /// knows how the look was made and an unregistered/missing prefab simply leaves the primitive hull.
    ///
    /// Provenance (2026-12-11): generated locally with Tencent Hunyuan3D-2mv from the four panels of
    /// Terry's ortho sheet (concepts/ship_scavenger_mk1/ship_scavenger_ortho_sheet_v1.png, front/back
    /// mirrored so the claw stays on PORT), reduced to 14k triangles in Blender, xatlas UVs, normal + AO
    /// baked from the 942k-triangle generation (tools/art_pipeline/hunyuan3d). Shape only so far: the
    /// material is the spec §3 steel; painted albedo is the next pass.
    ///
    /// LICENSING GATE: the Tencent Hunyuan 3D 2.0 Community License excludes the EU, UK and South Korea
    /// for the model AND its outputs. The hull therefore only reaches a build when its entry in
    /// docs/licensing/third_party_manifest.json (<see cref="LedgerEntryId"/>) is "approved" — Terry's
    /// call. Until then every build keeps the primitive hull and the ledger can truthfully say so.
    /// </summary>
    public static class ShipHullKitLibrary
    {
        public const string ScrapperHullId = "shipHull:scrapper";
        public const string ScrapperHullPrefabPath = "Assets/Ziptide/Ship/Art/Scrapper/ScrapperHull.prefab";
        public const string LedgerEntryId = "hunyuan3d-scrapper-hull";
        public const string LedgerPath = "docs/licensing/third_party_manifest.json"; // repo-relative

        [InitializeOnLoadMethod]
        private static void RegisterOnLoad() => EnsureRegistered();

        /// <summary>Idempotent; ShipHullBuilder calls it before asking, because InitializeOnLoad
        /// order is not guaranteed and tests may have cleared the registry. The licence is re-read on
        /// every build request, so flipping the ledger needs no editor restart.</summary>
        public static void EnsureRegistered()
        {
            ArtModuleRegistry.Register(ScrapperHullId, () =>
            {
                if (!IsApprovedForBuilds()) return null;   // registry treats null as "not fulfilled"
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(ScrapperHullPrefabPath);
                return prefab != null ? (GameObject)PrefabUtility.InstantiatePrefab(prefab) : null;
            });
        }

        /// <summary>True only when the ledger entry exists and its distributionStatus is "approved".
        /// A missing or unreadable ledger counts as NOT approved.</summary>
        public static bool IsApprovedForBuilds()
        {
            try
            {
                string path = Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", LedgerPath));
                if (!File.Exists(path)) return false;
                var ledger = JsonUtility.FromJson<Ledger>(File.ReadAllText(path));
                if (ledger?.entries == null) return false;
                foreach (var entry in ledger.entries)
                    if (entry != null && entry.id == LedgerEntryId)
                        return entry.distributionStatus == "approved";
                return false;
            }
            catch (Exception ex)
            {
                Debug.LogWarning("ZIPTIDE: SHIP_HULL_LEDGER_UNREADABLE " + ex.Message);
                return false;
            }
        }

        [Serializable] private class Ledger { public LedgerEntry[] entries; }
        [Serializable] private class LedgerEntry { public string id; public string distributionStatus; }
    }
}
#endif
