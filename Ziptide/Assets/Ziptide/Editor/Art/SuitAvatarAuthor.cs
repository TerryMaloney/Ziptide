#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Ziptide.Gameplay;

namespace Ziptide.Editor.Art
{
    /// <summary>
    /// Builds the two salvage-suit avatar prefabs (Resources/Avatars/SuitAvatar_goliath, _apex) from
    /// the Blender parts FBX (tools/art_pipeline/avatar/build_suit_avatar.py). Each FBX submesh carries
    /// a ROLE material name (Fabric, Plate, Accent, ...); this maps every role to the look's URP
    /// material, so the shared limbs, gloves and boots serve both looks and only the helmet, torso and
    /// shoulder pads change shape. Idempotent: re-running rewrites the materials and prefabs in place.
    /// Built in a preview scene, so the open scene is never touched or dirtied.
    /// </summary>
    public static class SuitAvatarAuthor
    {
        public const string FbxPath = "Assets/Ziptide/Avatars/Meshes/SuitAvatarParts.fbx";
        public const string MaterialFolder = "Assets/Ziptide/Avatars/Materials";
        public const string PrefabFolder = "Assets/Ziptide/Resources/Avatars";

        private struct Look
        {
            public Color baseColor, emission;
            public float metallic, smoothness;
            public Look(Color c, float metal, float smooth, Color emit = default)
            { baseColor = c; metallic = metal; smoothness = smooth; emission = emit; }
        }

        // Shared by both looks.
        private static readonly Dictionary<string, Look> Shared = new Dictionary<string, Look>
        {
            { "Pouch", new Look(new Color(0.30f, 0.31f, 0.20f), 0f, 0.25f) },
            { "Leather", new Look(new Color(0.32f, 0.19f, 0.11f), 0f, 0.38f) },
            { "Glove", new Look(new Color(0.20f, 0.20f, 0.21f), 0.1f, 0.35f) },
            { "Rubber", new Look(new Color(0.05f, 0.05f, 0.05f), 0f, 0.2f) },
            { "Lace", new Look(new Color(0.60f, 0.09f, 0.07f), 0f, 0.3f) },
            { "Screen", new Look(new Color(0.10f, 0.35f, 0.33f), 0f, 0.8f, new Color(0.25f, 0.85f, 0.80f) * 1.2f) },
        };

        // Per look: the roles that make the two players read apart across an arena.
        private static readonly Dictionary<string, Dictionary<string, Look>> PerLook = new Dictionary<string, Dictionary<string, Look>>
        {
            {
                SuitAvatar.LookGoliath, new Dictionary<string, Look>
                {
                    { "Fabric", new Look(new Color(0.33f, 0.36f, 0.40f), 0f, 0.3f) },
                    { "Plate", new Look(new Color(0.24f, 0.25f, 0.26f), 0.55f, 0.45f) },
                    { "Accent", new Look(new Color(0.95f, 0.52f, 0.12f), 0f, 0.35f, new Color(0.30f, 0.14f, 0.02f)) },
                    { "Visor", new Look(new Color(0.09f, 0.30f, 0.21f), 0.5f, 0.95f, new Color(0.04f, 0.20f, 0.11f)) },
                }
            },
            {
                SuitAvatar.LookApex, new Dictionary<string, Look>
                {
                    { "Fabric", new Look(new Color(0.44f, 0.49f, 0.57f), 0.15f, 0.5f) },
                    { "Plate", new Look(new Color(0.12f, 0.13f, 0.15f), 0.6f, 0.55f) },
                    { "Accent", new Look(new Color(0.20f, 0.85f, 1.00f), 0f, 0.6f, new Color(0.20f, 0.85f, 1.00f) * 2.2f) },
                    { "Visor", new Look(new Color(0.10f, 0.45f, 0.40f), 0.2f, 0.9f, new Color(0.20f, 0.95f, 0.75f) * 1.8f) },
                }
            },
        };

        [MenuItem("Ziptide/Avatars/Build Suit Avatar Prefabs")]
        public static void BuildFromMenu() => EnsureAuthored();

        /// <summary>Writes each look prefab that differs from what is on disk. Returns how many were
        /// written (0 on a build where nothing changed, so builds don't churn the prefab files).</summary>
        public static int EnsureAuthored()
        {
            ConfigureImporter();
            var meshes = AssetDatabase.LoadAllAssetsAtPath(FbxPath).OfType<Mesh>().ToDictionary(m => m.name);
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(FbxPath);
            if (model == null || meshes.Count == 0)
                throw new FileNotFoundException("ZIPTIDE: AVATAR_PARTS_MISSING " + FbxPath);

            Directory.CreateDirectory(MaterialFolder);
            Directory.CreateDirectory(PrefabFolder);
            int written = 0;
            foreach (string look in SuitAvatar.Looks)
            {
                if (BuildPrefab(look, meshes, model)) written++;
            }
            AssetDatabase.SaveAssets();
            Debug.Log("ZIPTIDE: AVATAR_PREFABS_BUILT written=" + written + " of " + SuitAvatar.Looks.Length);
            return written;
        }

        private static void ConfigureImporter()
        {
            var importer = AssetImporter.GetAtPath(FbxPath) as ModelImporter;
            if (importer == null) throw new FileNotFoundException("ZIPTIDE: AVATAR_PARTS_MISSING " + FbxPath);
            bool dirty = importer.globalScale != 1f || !importer.useFileScale || !importer.bakeAxisConversion
                         || importer.importAnimation
                         || importer.importCameras || importer.importLights || importer.isReadable
                         || importer.importBlendShapes || importer.meshCompression != ModelImporterMeshCompression.Off;
            if (!dirty) return;
            importer.globalScale = 1f;
            importer.useFileScale = true;
            importer.bakeAxisConversion = true;   // mesh data in Unity's frame, not on the node
            importer.importAnimation = false;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importBlendShapes = false;
            importer.isReadable = false;
            importer.meshCompression = ModelImporterMeshCompression.Off;
            importer.SaveAndReimport();
        }

        private static bool BuildPrefab(string look, Dictionary<string, Mesh> meshes, GameObject model)
        {
            Scene preview = EditorSceneManager.NewPreviewScene();
            try
            {
                var root = new GameObject("SuitAvatar_" + look);
                SceneManager.MoveGameObjectToScene(root, preview);
                var avatar = root.AddComponent<SuitAvatar>();
                avatar.lookId = look;

                avatar.helmet = Part(root, "Helmet", "Helmet_" + look, look, meshes, model);
                avatar.torso = Part(root, "Torso", "Torso_" + look, look, meshes, model);
                avatar.pelvis = Part(root, "Pelvis", "Pelvis", look, meshes, model);
                avatar.upperArmL = Part(root, "UpperArm_L", "UpperArm_" + look, look, meshes, model);
                avatar.upperArmR = Part(root, "UpperArm_R", "UpperArm_" + look, look, meshes, model);
                avatar.forearmL = Part(root, "Forearm_L", "Forearm", look, meshes, model);
                avatar.forearmR = Part(root, "Forearm_R", "Forearm", look, meshes, model);
                avatar.handL = Part(root, "Hand_L", "GloveL", look, meshes, model);
                avatar.handR = Part(root, "Hand_R", "GloveR", look, meshes, model);
                avatar.thighL = Part(root, "Thigh_L", "Thigh", look, meshes, model);
                avatar.thighR = Part(root, "Thigh_R", "Thigh", look, meshes, model);
                avatar.shinL = Part(root, "Shin_L", "Shin", look, meshes, model);
                avatar.shinR = Part(root, "Shin_R", "Shin", look, meshes, model);
                avatar.footL = Part(root, "Foot_L", "Boot", look, meshes, model);
                avatar.footR = Part(root, "Foot_R", "Boot", look, meshes, model);
                avatar.headRenderers = new[] { avatar.helmet.GetComponent<Renderer>() };

                // Stand the prefab in its rest pose so it previews (and spawns) as a person.
                LayerMask mask = avatar.floorMask;
                avatar.floorMask = 0;
                avatar.Tick(0f);
                avatar.floorMask = mask;

                string path = PrefabFolder + "/SuitAvatar_" + look + ".prefab";
                var existing = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (existing != null && SameAs(root, existing)) return false;
                PrefabUtility.SaveAsPrefabAsset(root, path);
                return true;
            }
            finally
            {
                EditorSceneManager.ClosePreviewScene(preview);
            }
        }

        /// <summary>Same parts, meshes, materials and rest pose: nothing to write.</summary>
        private static bool SameAs(GameObject built, GameObject existing)
        {
            var a = built.GetComponent<SuitAvatar>();
            var b = existing.GetComponent<SuitAvatar>();
            if (b == null || a.lookId != b.lookId || built.transform.childCount != existing.transform.childCount)
                return false;
            foreach (Transform child in built.transform)
            {
                Transform other = existing.transform.Find(child.name);
                if (other == null) return false;
                if ((child.localPosition - other.localPosition).sqrMagnitude > 1e-8f) return false;
                if (Quaternion.Angle(child.localRotation, other.localRotation) > 0.01f) return false;
                var meshA = child.GetComponent<MeshFilter>()?.sharedMesh;
                var meshB = other.GetComponent<MeshFilter>()?.sharedMesh;
                if (meshA != meshB) return false;
                var matsA = child.GetComponent<MeshRenderer>()?.sharedMaterials ?? new Material[0];
                var matsB = other.GetComponent<MeshRenderer>()?.sharedMaterials ?? new Material[0];
                if (!matsA.SequenceEqual(matsB)) return false;
            }
            return true;
        }

        private static Transform Part(GameObject root, string name, string meshName, string look,
            Dictionary<string, Mesh> meshes, GameObject model)
        {
            if (!meshes.TryGetValue(meshName, out Mesh mesh))
                throw new FileNotFoundException("ZIPTIDE: AVATAR_PART_MISSING mesh=" + meshName);
            var go = new GameObject(name);
            go.transform.SetParent(root.transform, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            renderer.receiveShadows = true;
            renderer.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
            renderer.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;

            // Submesh order = the FBX's material order on that object; the names are the roles.
            var source = model.GetComponentsInChildren<MeshRenderer>(true)
                .FirstOrDefault(r => r.GetComponent<MeshFilter>()?.sharedMesh == mesh);
            var roles = source != null ? source.sharedMaterials : new Material[0];
            var mats = new Material[mesh.subMeshCount];
            for (int i = 0; i < mats.Length; i++)
            {
                string role = i < roles.Length && roles[i] != null ? Role(roles[i].name) : "Fabric";
                mats[i] = MaterialFor(look, role);
            }
            renderer.sharedMaterials = mats;
            return go.transform;
        }

        private static string Role(string importedName)
        {
            int dot = importedName.IndexOf('.');
            return dot > 0 ? importedName.Substring(0, dot) : importedName;
        }

        private static Material MaterialFor(string look, string role)
        {
            bool perLook = PerLook[look].TryGetValue(role, out Look spec);
            if (!perLook && !Shared.TryGetValue(role, out spec))
                throw new KeyNotFoundException("ZIPTIDE: AVATAR_ROLE_UNKNOWN role=" + role);
            string path = MaterialFolder + "/Suit_" + (perLook ? look + "_" : "") + role + ".mat";

            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            bool created = material == null;
            if (created)
            {
                var shader = Shader.Find("Universal Render Pipeline/Lit");
                if (shader == null) throw new FileNotFoundException("ZIPTIDE: URP_LIT_MISSING");
                material = new Material(shader);
            }
            material.name = Path.GetFileNameWithoutExtension(path);
            material.SetColor("_BaseColor", spec.baseColor);
            material.SetFloat("_Metallic", spec.metallic);
            material.SetFloat("_Smoothness", spec.smoothness);
            if (spec.emission.maxColorComponent > 0f)
            {
                material.EnableKeyword("_EMISSION");
                material.SetColor("_EmissionColor", spec.emission);
                material.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            }
            else
            {
                material.DisableKeyword("_EMISSION");
                material.SetColor("_EmissionColor", Color.black);
            }
            material.enableInstancing = true;
            if (created) AssetDatabase.CreateAsset(material, path);
            else EditorUtility.SetDirty(material);
            return material;
        }
    }
}
#endif
