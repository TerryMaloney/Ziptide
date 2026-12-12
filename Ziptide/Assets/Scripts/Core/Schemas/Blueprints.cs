using System;
using System.Collections.Generic;
using System.Text.RegularExpressions;

namespace Ziptide.WorldForge
{
    /// <summary>Versioned Unity JsonUtility payload. Validate after deserialization, before use.</summary>
    [Serializable]
    public abstract class Blueprint
    {
        public int schemaVersion;

        /// <summary>Reject unsupported versions and invalid fields without mutating the blueprint.</summary>
        public void Validate()
        {
            Require(schemaVersion == 1, "schemaVersion");
            ValidateFields();
        }

        protected abstract void ValidateFields();
        protected static void Require(bool ok, string field)
        {
            if (!ok) throw new ArgumentException("Invalid blueprint field: " + field);
        }

        protected static bool Id(string id) => id != null && Regex.IsMatch(id, @"\A[a-z][a-z0-9_]{0,63}\z");
        protected static bool Color(string s) => s != null && Regex.IsMatch(s, @"\A#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?\z");
        protected static bool Positive(float n) => n > 0 && !float.IsInfinity(n);
        protected static void Ids(string[] ids, string field)
        {
            Require(ids != null && ids.Length > 0, field);
            var seen = new HashSet<string>(StringComparer.Ordinal);
            foreach (var id in ids) Require(Id(id) && seen.Add(id), field);
        }
    }

    /// <summary>Frequency in inverse metres, amplitude in metres.</summary>
    [Serializable] public sealed class TerrainNoise
    {
        public int octaves;
        public float frequency, amplitude;
    }

    /// <summary>World grid anchor; height = gridY times cell size. Radii in metres.</summary>
    [Serializable] public sealed class BuildZone
    {
        public int gridX, gridY, gridZ;
        public float flattenRadius, blendWidth;
    }

    /// <summary>Minimum Poisson spacing in metres and slope limit in degrees.</summary>
    [Serializable] public sealed class FoliageRules
    {
        public float minRadius, maxSlopeAngle;
    }

    /// <summary>Seed, terrain, level pads and permitted structure families for one biome.</summary>
    [Serializable] public sealed class WorldBiomeConfig : Blueprint
    {
        public string biomeId;
        public int worldSeed;
        public TerrainNoise terrain;
        public BuildZone[] buildZones;
        public string skyboxHex, fogHex;
        public FoliageRules foliage;
        public string[] allowedStructureKitIds;

        protected override void ValidateFields()
        {
            Require(Id(biomeId), nameof(biomeId));
            Require(terrain != null && terrain.octaves >= 1 && terrain.octaves <= 12 &&
                Positive(terrain.frequency) && terrain.amplitude >= 0 && !float.IsInfinity(terrain.amplitude), nameof(terrain));
            Require(Color(skyboxHex) && Color(fogHex), "skyboxHex/fogHex");
            Require(foliage != null && Positive(foliage.minRadius) &&
                foliage.maxSlopeAngle >= 0 && foliage.maxSlopeAngle <= 90, nameof(foliage));
            Ids(allowedStructureKitIds, nameof(allowedStructureKitIds));
            Require(buildZones != null, nameof(buildZones));
            for (int i = 0; i < buildZones.Length; i++)
            {
                var zone = buildZones[i];
                Require(zone != null && Positive(zone.flattenRadius) && Positive(zone.blendWidth), "buildZones[" + i + "]");
                for (int j = 0; j < i; j++)
                {
                    var other = buildZones[j];
                    if (other.gridY == zone.gridY) continue;
                    double dx = ((double)zone.gridX - other.gridX) * WorldGridManager.CellSize;
                    double dz = ((double)zone.gridZ - other.gridZ) * WorldGridManager.CellSize;
                    double range = (double)zone.flattenRadius + zone.blendWidth + other.flattenRadius + other.blendWidth;
                    Require(dx * dx + dz * dz >= range * range, "overlapping build zones at different elevations");
                }
            }
        }
    }

    /// <summary>Positive local footprint measured in complete grid cells.</summary>
    [Serializable] public sealed class GridSize
    {
        public int x, y, z;
    }

    /// <summary>Channels for the shared mask; wear controls surface roughness.</summary>
    [Serializable] public sealed class MaskPalette
    {
        public string primaryHex, trimHex, emissionHex;
        public float wear;
    }

    /// <summary>Socket names apply to the entire corresponding outer face.</summary>
    [Serializable] public sealed class ModularPieceConfig : Blueprint
    {
        public string pieceId, materialId;
        public GridSize gridSize;
        public string[] socketTags;
        public bool isFoundation, isClimbable;
        public int maxHealth;
        public MaskPalette palette;

        protected override void ValidateFields()
        {
            Require(Id(pieceId) && Id(materialId), "pieceId/materialId");
            Require(gridSize != null && gridSize.x > 0 && gridSize.y > 0 && gridSize.z > 0 &&
                gridSize.x <= 64 && gridSize.y <= 64 && gridSize.z <= 64 &&
                gridSize.x * gridSize.y * gridSize.z <= 512, nameof(gridSize));
            Require(maxHealth > 0, nameof(maxHealth));
            Require(palette != null && Color(palette.primaryHex) && Color(palette.trimHex) &&
                Color(palette.emissionHex) && palette.wear >= 0 && palette.wear <= 1, nameof(palette));
            SocketFaces.Parse(socketTags);
        }
    }

    /// <summary>Named rig attachment and compatible sub-mesh catalog IDs.</summary>
    [Serializable] public sealed class Hardpoint
    {
        public string socket;
        public string[] allowedMeshIds;
    }

    /// <summary>Rig-compatible entity parts, independent of scene references.</summary>
    [Serializable] public sealed class ModularEntityConfig : Blueprint
    {
        public string entityId, baseRigId;
        public Hardpoint[] hardpoints;
        public MaskPalette palette;

        protected override void ValidateFields()
        {
            Require(Id(entityId) && Id(baseRigId), "entityId/baseRigId");
            Require(palette != null && Color(palette.primaryHex) && Color(palette.trimHex) &&
                Color(palette.emissionHex) && palette.wear >= 0 && palette.wear <= 1, nameof(palette));
            Require(hardpoints != null && hardpoints.Length > 0, nameof(hardpoints));
            var names = new HashSet<string>(StringComparer.Ordinal);
            foreach (var h in hardpoints)
            {
                Require(h != null && h.socket != null && Regex.IsMatch(h.socket, @"\Asocket_[a-zA-Z0-9_]+\z") &&
                    names.Add(h.socket), "hardpoints.socket");
                Ids(h.allowedMeshIds, "hardpoints.allowedMeshIds");
            }
        }
    }
}
