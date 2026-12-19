#if UNITY_EDITOR
using System.IO;
using UnityEditor;
using UnityEngine;
using Ziptide.Ship;

namespace Ziptide.Editor.Art
{
    /// <summary>
    /// Builds the 3 GPU-instanced URP materials and assembles the playable
    /// <c>Assets/Ziptide/Ship/Prefabs/SLV01_Scrapper.prefab</c> from the Blender-generated
    /// <c>SLV01_Scrapper.fbx</c> and atlas textures.
    /// </summary>
    public static class ScrapperPrefabBuilder
    {
        public const string ArtFolder = "Assets/Ziptide/Ship/Art/Scrapper";
        public const string FbxPath = ArtFolder + "/SLV01_Scrapper.fbx";
        public const string AlbedoPath = ArtFolder + "/SLV01_Scrapper_Albedo.png";
        public const string EmissionPath = ArtFolder + "/SLV01_Scrapper_Emission.png";

        public const string MatHullPath = ArtFolder + "/Scrapper_Hull_Primary.mat";
        public const string MatMetalPath = ArtFolder + "/Scrapper_Trim_Metal.mat";
        public const string MatEmitPath = ArtFolder + "/Scrapper_Emissive_Accent.mat";

        public const string PrefabFolder = "Assets/Ziptide/Ship/Prefabs";
        public const string PrefabPath = PrefabFolder + "/SLV01_Scrapper.prefab";

        [MenuItem("Ziptide/Ship/Build SLV-01 Scrapper Prefab")]
        public static void BuildMenu()
        {
            GameObject prefab = BuildAll();
            Debug.Log("ZIPTIDE: SLV01_SCRAPPER_PREFAB_BUILT path=" + PrefabPath + " ok=" + (prefab != null));
        }

        public static GameObject BuildAll()
        {
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

            ConfigureTextureImport(AlbedoPath, srgb: true);
            ConfigureTextureImport(EmissionPath, srgb: true);

            Texture2D albedo = AssetDatabase.LoadAssetAtPath<Texture2D>(AlbedoPath);
            Texture2D emission = AssetDatabase.LoadAssetAtPath<Texture2D>(EmissionPath);

            Material matHull = EnsureMaterial(MatHullPath, "Universal Render Pipeline/Lit", albedo, null, 0.22f, 0.38f, false);
            Material matMetal = EnsureMaterial(MatMetalPath, "Universal Render Pipeline/Lit", albedo, null, 0.78f, 0.62f, false);
            Material matEmit = EnsureMaterial(MatEmitPath, "Universal Render Pipeline/Lit", albedo, emission, 0.05f, 0.75f, true);

            ConfigureModelMaterials(matHull, matMetal, matEmit);

            GameObject modelAsset = AssetDatabase.LoadAssetAtPath<GameObject>(FbxPath);
            if (modelAsset == null)
                throw new FileNotFoundException("SLV-01 FBX missing at " + FbxPath + ". Run Tools/build_slv01_scrapper.py first.");

            Directory.CreateDirectory(PrefabFolder);

            GameObject root = new GameObject("SLV01_Scrapper");
            try
            {
                GameObject model = (GameObject)PrefabUtility.InstantiatePrefab(modelAsset);
                model.name = "VesselModel";
                model.transform.SetParent(root.transform, false);
                model.transform.localRotation=Quaternion.Euler(0,180,0);

                AssignRendererDefaults(model, matHull, matMetal, matEmit);
                BuildStructuralColliders(root.transform);
                SetupInteractiveControls(root.transform, model.transform);
                SetupSocketsAndHydroponics(root.transform);

                root.AddComponent<ScrapperGrabbingArmRuntime>();
                root.AddComponent<ScrapperBoardingAndHelmRuntime>();
                root.AddComponent<ScrapperInteriorPersistence>();

                GameObject saved = PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
                AssetDatabase.SaveAssets();
                return saved;
            }
            finally
            {
                Object.DestroyImmediate(root);
            }
        }

        private static void ConfigureTextureImport(string path, bool srgb)
        {
            var importer = AssetImporter.GetAtPath(path) as TextureImporter;
            if (importer == null) return;
            bool dirty = false;
            if (importer.sRGBTexture != srgb) { importer.sRGBTexture = srgb; dirty = true; }
            if (importer.filterMode != FilterMode.Bilinear) { importer.filterMode = FilterMode.Bilinear; dirty = true; }
            if (importer.mipmapEnabled) { importer.mipmapEnabled = false; dirty = true; }
            if (dirty) importer.SaveAndReimport();
        }

        private static Material EnsureMaterial(string path, string shaderName, Texture2D albedo,
            Texture2D emission, float metallic, float smoothness, bool emissive)
        {
            Material mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            Shader shader = Shader.Find(shaderName) ?? Shader.Find("Standard");
            if (mat == null)
            {
                mat = new Material(shader);
                AssetDatabase.CreateAsset(mat, path);
            }
            else if (shader != null && mat.shader != shader)
            {
                mat.shader = shader;
            }

            mat.enableInstancing = true;
            if (mat.HasProperty("_BaseMap")) mat.SetTexture("_BaseMap", albedo);
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", Color.white);
            if (mat.HasProperty("_Metallic")) mat.SetFloat("_Metallic", metallic);
            if (mat.HasProperty("_Smoothness")) mat.SetFloat("_Smoothness", smoothness);
            if (emissive && mat.HasProperty("_EmissionMap"))
            {
                mat.EnableKeyword("_EMISSION");
                mat.SetTexture("_EmissionMap", emission);
                mat.SetColor("_EmissionColor", Color.white * 2.0f);
            }
            else
            {
                mat.DisableKeyword("_EMISSION");
            }
            EditorUtility.SetDirty(mat);
            return mat;
        }

        private static void ConfigureModelMaterials(Material matHull, Material matMetal, Material matEmit)
        {
            var importer = AssetImporter.GetAtPath(FbxPath) as ModelImporter;
            if (importer == null) return;

            importer.globalScale = 1f;
            importer.addCollider = false;
            importer.importAnimation = false;
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;

            importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), "Scrapper_Hull_Primary"), matHull);
            importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), "Scrapper_Trim_Metal"), matMetal);
            importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), "Scrapper_Emissive_Accent"), matEmit);
            importer.SaveAndReimport();
        }

        private static void AssignRendererDefaults(GameObject model, Material matHull, Material matMetal, Material matEmit)
        {
            Material[] shared = { matHull, matMetal, matEmit };
            foreach (Renderer r in model.GetComponentsInChildren<Renderer>(true))
            {
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                r.receiveShadows = true;
                Material[] current = r.sharedMaterials;
                if (current == null || current.Length == 0) continue;
                Material[] mapped = new Material[current.Length];
                for (int i = 0; i < current.Length; i++)
                {
                    string matName = current[i] != null ? current[i].name : "";
                    if (matName.Contains("Trim_Metal")) mapped[i] = matMetal;
                    else if (matName.Contains("Emissive")) mapped[i] = matEmit;
                    else if (i < shared.Length && current.Length == 3) mapped[i] = shared[i];
                    else mapped[i] = matHull;
                }
                r.sharedMaterials = mapped;
            }
        }

        private static void BuildStructuralColliders(Transform root)
        {
            var colRoot = new GameObject("Colliders").transform;
            colRoot.SetParent(root, false);

            // Continuous walkable interior decks (main deck, cockpit floor + window sills, stairs)
            AddBoxCollider(colRoot, "Col_MainDeckFloor", new Vector3(0f, -0.05f, 1.0f), new Vector3(4.5f, 0.18f, 7.2f));
            AddBoxCollider(colRoot, "Col_BellyKeel", new Vector3(0f, -0.58f, 0.4f), new Vector3(3.7f, 0.90f, 6.2f));
            AddBoxCollider(colRoot, "Col_CockpitDeckFloor", new Vector3(0f, 2.42f, 3.60f), new Vector3(3.05f, 0.14f, 2.40f));
            AddBoxCollider(colRoot, "Col_CockpitRoof", new Vector3(0f, 4.82f, 3.60f), new Vector3(3.12f, 0.18f, 2.48f));
            AddBoxCollider(colRoot, "Col_CockpitDash", new Vector3(0f, 3.04f, 4.46f), new Vector3(2.40f, 0.42f, 0.54f));

            // Hull side walls + aft bulkhead flanking the open doorway + bow wall
            AddBoxCollider(colRoot, "Col_WallPort", new Vector3(-2.22f, 1.20f, 0.9f), new Vector3(0.18f, 2.35f, 7.0f));
            AddBoxCollider(colRoot, "Col_WallStarboard", new Vector3(2.22f, 1.20f, 0.9f), new Vector3(0.18f, 2.35f, 7.0f));
            AddBoxCollider(colRoot, "Col_WallBow", new Vector3(0f, 1.25f, 4.48f), new Vector3(4.40f, 2.35f, 0.24f));
            AddBoxCollider(colRoot, "Col_AftBulkheadL", new Vector3(-1.50f, 1.15f, -2.60f), new Vector3(1.50f, 2.35f, 0.22f));
            AddBoxCollider(colRoot, "Col_AftBulkheadR", new Vector3(1.50f, 1.15f, -2.60f), new Vector3(1.50f, 2.35f, 0.22f));
            AddBoxCollider(colRoot, "Col_AftHeader", new Vector3(0f, 2.18f, -2.60f), new Vector3(1.60f, 0.36f, 0.22f));

            // Cockpit side walls below window rails + rear bulkhead pillars so VR player never clips out
            AddBoxCollider(colRoot, "Col_CabSillL", new Vector3(-1.46f, 2.82f, 3.60f), new Vector3(0.16f, 0.80f, 2.30f));
            AddBoxCollider(colRoot, "Col_CabSillR", new Vector3(1.46f, 2.82f, 3.60f), new Vector3(0.16f, 0.80f, 2.30f));
            AddBoxCollider(colRoot, "Col_CabNoseLip", new Vector3(0f, 2.68f, 4.72f), new Vector3(2.96f, 0.56f, 0.20f));
            AddBoxCollider(colRoot, "Col_CabRearL", new Vector3(-1.05f, 3.36f, 2.44f), new Vector3(0.90f, 1.88f, 0.16f));
            AddBoxCollider(colRoot, "Col_CabRearR", new Vector3(1.05f, 3.36f, 2.44f), new Vector3(0.90f, 1.88f, 0.16f));

            // Ramp top surface connects deck tops at z=-0.65 and z=2.40, below 45 degrees.
            var stairGo = new GameObject("Col_CockpitStairRamp");
            stairGo.transform.SetParent(colRoot, false);
            stairGo.transform.localPosition = new Vector3(0f, 1.202630f, 0.925100f);
            stairGo.transform.localRotation = Quaternion.Euler(-38.774171f, 0f, 0f);
            var stairBox = stairGo.AddComponent<BoxCollider>();
            stairBox.size = new Vector3(1.10f, 0.16f, 3.912161f);

            // 4 landing leg skids
            foreach (float lz in new[] { 2.35f, -1.65f })
                foreach (float sx in new[] { -3.35f, 3.35f })
                    AddBoxCollider(colRoot, "Col_Skid", new Vector3(sx, -1.62f, lz), new Vector3(0.85f, 0.18f, 1.55f));
        }

        private static void SetupInteractiveControls(Transform root, Transform model)
        {
            // Boarding ramp walkable collider + door collider on their FBX pivots
            Transform rampPivot = FindChild(model, "BoardingRamp_Pivot");
            if (rampPivot != null)
            {
                var rampBox = rampPivot.gameObject.AddComponent<BoxCollider>();
                rampBox.center = new Vector3(0f, 0f, 1.25f);
                rampBox.size = new Vector3(1.60f, 0.14f, 2.50f);
            }

            Transform doorPivot = FindChild(model, "BoardingHatch_Door");
            if (doorPivot != null)
            {
                var doorBox = doorPivot.gameObject.AddComponent<BoxCollider>();
                doorBox.center = new Vector3(-0.75f, 0.98f, 0f);
                doorBox.size = new Vector3(1.42f, 1.94f, 0.16f);
                var wheelBtn = doorPivot.gameObject.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>();
                var helmRt = root.GetComponent<ScrapperBoardingAndHelmRuntime>();
                if (helmRt != null)
                    wheelBtn.selectEntered.AddListener(_ => helmRt.ToggleHatch());
            }

            // Cockpit grab levers & yoke
            // Place the imported visual pivots and their XR colliders in ship space.
            void Reach(string name, float x, float z)
            {
                var part=FindChild(model,name);
                if (!part) throw new InvalidDataException("Missing helm pivot: "+name);
                part.position=root.TransformPoint(new Vector3(x,3.22f,z));
            }
            Reach("ThrottleLever_Pivot",-.34f,4.04f);
            Reach("ArmSwingLever_Pivot",-.53f,3.88f);
            Reach("ArmExtendLever_Pivot",.40f,4.02f);
            ConfigureLeverGrab(FindChild(model, "FlightYoke_Pivot"));
            ConfigureLeverGrab(FindChild(model, "ThrottleLever_Pivot"));
            ConfigureLeverGrab(FindChild(model, "ArmSwingLever_Pivot"));
            ConfigureLeverGrab(FindChild(model, "ArmExtendLever_Pivot"));

            // Cockpit interactive switches (Launch + Claw Toggle)
            var controls = new GameObject("CockpitControls").transform;
            controls.SetParent(root, false);

            var launchBtn = CreateSwitchBox(controls, "LaunchSwitch",
                new Vector3(0.45f, 3.16f, 4.18f), new Vector3(0.18f, 0.06f, 0.14f));
            launchBtn.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>();

            var clawBtn = CreateSwitchBox(controls, "ClawToggle_Button",
                new Vector3(-0.45f, 3.16f, 4.18f), new Vector3(0.18f, 0.06f, 0.14f));
            clawBtn.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>();

            var cockpitStand = new GameObject("CockpitStandAnchor").transform;
            cockpitStand.SetParent(root, false);
            cockpitStand.localPosition = new Vector3(0f, 2.52f, 3.80f);

            var deckStand = new GameObject("MainDeckStandAnchor").transform;
            deckStand.SetParent(root, false);
            deckStand.localPosition = new Vector3(0f, 0.10f, -1.20f);
        }

        private static void SetupSocketsAndHydroponics(Transform root)
        {
            var racks = new GameObject("InteriorRacks").transform;
            racks.SetParent(root, false);

            CreateRackSocket(racks, "CargoRack_0", new Vector3(-0.75f, 0.90f, -2.35f));
            CreateRackSocket(racks, "CargoRack_1", new Vector3(0.75f, 0.90f, -2.35f));
            CreateRackSocket(racks, "CargoRack_2", new Vector3(0f, 0.65f, 3.42f));
            CreateRackSocket(racks, "QuartersRack_0", new Vector3(-1.45f, 0.60f, -0.68f));
            CreateRackSocket(racks, "QuartersRack_1", new Vector3(-1.45f, 1.56f, 0.50f));

            var hydro = new GameObject("HydroponicsBay").transform;
            hydro.SetParent(root, false);
            float[] bedZ = { -1.25f, -0.15f, 0.95f };
            for (int i = 0; i < bedZ.Length; i++)
            {
                var bed = new GameObject("PlanterBed_" + i).transform;
                bed.SetParent(hydro, false);
                bed.localPosition = new Vector3(1.48f, 0.66f, bedZ[i]);
            }
        }

        private static void ConfigureLeverGrab(Transform pivot)
        {
            if (pivot == null) return;
            var box = pivot.gameObject.AddComponent<BoxCollider>();
            box.center = new Vector3(0f, 0.18f, 0f);
            box.size = new Vector3(0.16f, 0.34f, 0.16f);

            // A mounted control is never picked up. XRGrabInteractable detaches the pivot.
            pivot.gameObject.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>();
        }

        private static GameObject CreateSwitchBox(Transform parent, string name, Vector3 localPos, Vector3 size)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            var box = go.AddComponent<BoxCollider>();
            box.size = size;
            return go;
        }

        private static void CreateRackSocket(Transform parent, string name, Vector3 localPos)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            var col = go.AddComponent<SphereCollider>();
            col.isTrigger = true;
            col.radius = 0.24f;
            var socket = go.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactors.XRSocketInteractor>();
            socket.socketActive = true;
        }

        private static void AddBoxCollider(Transform parent, string name, Vector3 localPos, Vector3 size)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            var box = go.AddComponent<BoxCollider>();
            box.size = size;
        }

        private static Transform FindChild(Transform root, string name)
        {
            if (root == null) return null;
            if (root.name == name) return root;
            for (int i = 0; i < root.childCount; i++)
            {
                Transform f = FindChild(root.GetChild(i), name);
                if (f != null) return f;
            }
            return null;
        }
    }
}
#endif
