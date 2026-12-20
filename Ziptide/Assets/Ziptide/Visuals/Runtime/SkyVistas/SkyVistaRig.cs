using System.Collections.Generic;
using UnityEngine;

namespace Ziptide.Visuals
{
    /// <summary>
    /// Runtime renderer for a <see cref="SkyVistaDefinition"/>: one inverted dome sphere carrying a
    /// single composited 1024×512 bake (gradient + stars + nebula + Shell grid + shimmer — the grid is
    /// a texture layer, never a second dome) plus up to three body spheres. URP/Unlit, no shadows, no
    /// colliders; ≤4 draw calls / ≤5 materials / ~3k tris — far inside the Quest budget. Textures bake
    /// on world entry (~tens of ms, inside the travel transition). Created and driven by
    /// <see cref="SkyPlanetRig"/> when the active theme carries a vista; Quest-safe like its sibling.
    /// </summary>
    public class SkyVistaRig : MonoBehaviour
    {
        private const string URPUnlitShaderName = "Universal Render Pipeline/Unlit";
        private const string ShaderBaseMap = "_BaseMap";
        private const int DomeTextureWidth = 1024;
        private const int DomeTextureHeight = 512;
        private const int BodyTextureWidth = 512;
        private const int BodyTextureHeight = 256;
        private const float DomeRadius = 500f;
        private const float BodyDistance = 420f; // inside the dome

        private GameObject _domeRoot;
        private Material _domeMaterial;
        private Texture2D _domeTexture;
        private readonly List<BodyInstance> _bodies = new List<BodyInstance>();
        private Transform _playerTransform;
        private SkyVistaDefinition _vista;

        private class BodyInstance
        {
            public GameObject go;
            public Material material;
            public Texture2D texture;
            public Mesh ringMesh;
            public Material ringMaterial;
            public SkyVistaDefinition.CelestialBodyDef def;
        }

        /// <summary>Build (or rebuild) the full skyscape from the vista. Idempotent per vista.</summary>
        public void ApplyVista(SkyVistaDefinition vista, Transform playerTransform)
        {
            if (vista == null) return;
            _playerTransform = playerTransform != null ? playerTransform : transform;

            bool sameVista = _vista == vista && _domeRoot != null;
            _vista = vista;

            EnsureDome();
            if (!sameVista)
            {
                bool painted = TryPaintMoss(vista);
                if (!painted) BakeDome(vista);
                RebuildBodies(vista, painted);
                ApplyAtmosphere(vista);
            }
            PositionAll();
            ApplySceneTieIns(vista);
            ApplyGrade(vista);
        }

        // ── FORGE III F3.2: the grade — a scene-local global Volume from derived values ──

        private GameObject _gradeVolume;
        private UnityEngine.Rendering.VolumeProfile _gradeProfile;

        private void ApplyGrade(SkyVistaDefinition vista)
        {
            var g = SkyGrade.Derive(vista);

            if (_gradeVolume == null)
            {
                _gradeVolume = new GameObject("SkyGradeVolume");
                _gradeVolume.transform.SetParent(transform, false);
            }
            if (_gradeProfile == null)
                _gradeProfile = ScriptableObject.CreateInstance<UnityEngine.Rendering.VolumeProfile>();

            var tone = GetOrAdd<UnityEngine.Rendering.Universal.Tonemapping>(_gradeProfile);
            tone.active = true;
            tone.mode.Override(UnityEngine.Rendering.Universal.TonemappingMode.ACES);

            var ca = GetOrAdd<UnityEngine.Rendering.Universal.ColorAdjustments>(_gradeProfile);
            ca.active = true;
            ca.postExposure.Override(g.postExposure);
            ca.saturation.Override(g.saturation);
            ca.colorFilter.Override(g.colorFilter);

            var wb = GetOrAdd<UnityEngine.Rendering.Universal.WhiteBalance>(_gradeProfile);
            wb.active = true;
            wb.temperature.Override(g.temperature);

            var vol = _gradeVolume.GetComponent<UnityEngine.Rendering.Volume>();
            if (vol == null) vol = _gradeVolume.AddComponent<UnityEngine.Rendering.Volume>();
            vol.isGlobal = true;
            vol.priority = 10f;
            vol.sharedProfile = _gradeProfile;

            // The volume only matters if the camera renders post. The rig camera persists in
            // _Boot; scenes without a vista simply have no volume (neutral pass-through).
            var cam = Camera.main;
            if (cam != null)
            {
                var camData = cam.GetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
                if (camData != null) camData.renderPostProcessing = true;
            }

            Debug.Log("ZIPTIDE: GRADE vista=" + vista.vistaId
                + " exposure=" + g.postExposure.ToString("F2")
                + " sat=" + g.saturation.ToString("F1")
                + " temp=" + g.temperature.ToString("F1"));
        }

        private static T GetOrAdd<T>(UnityEngine.Rendering.VolumeProfile profile)
            where T : UnityEngine.Rendering.VolumeComponent
        {
            if (profile.TryGet<T>(out var existing)) return existing;
            return profile.Add<T>(true);
        }

        /// <summary>SKYSCAPE layers (haze/motes/glow) ride a child rig; it drives itself per-frame.</summary>
        private SkyAtmosphereRig _atmosphere;

        private void ApplyAtmosphere(SkyVistaDefinition vista)
        {
            if (_atmosphere == null)
            {
                var go = new GameObject("SkyAtmosphere");
                go.transform.SetParent(transform, false);
                _atmosphere = go.AddComponent<SkyAtmosphereRig>();
            }
            _atmosphere.Apply(vista, _playerTransform);
        }

        private void Update()
        {
            if (_vista == null) return;
            PositionAll();
            foreach (var b in _bodies)
                if (b.go != null && b.def != null && b.def.rotationSpeedDeg != 0f)
                    b.go.transform.Rotate(Vector3.up, b.def.rotationSpeedDeg * Time.deltaTime);
        }

        // ── Dome ─────────────────────────────────────────────────────────────

        private void EnsureDome()
        {
            if (_domeRoot != null) return;

            _domeRoot = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            _domeRoot.name = "SkyVistaDome";
            _domeRoot.transform.SetParent(transform);
            _domeRoot.transform.localPosition = Vector3.zero;
            _domeRoot.transform.localRotation = Quaternion.identity;
            // Negative scale flips the sphere inside-out, same trick as SkyPlanetRig.
            // Unity compensates mirrored transforms when culling. Use positive scale
            // and explicitly render the inside faces on Quest.
            _domeRoot.transform.localScale = Vector3.one * (DomeRadius * 2f);
            // Spawn checks run in this same frame, before deferred destruction.
            var domeCollider = _domeRoot.GetComponent<Collider>();
            if (domeCollider != null)
            {
                domeCollider.enabled = false;
                Destroy(domeCollider);
            }

            Shader unlit = Shader.Find(URPUnlitShaderName);
            if (unlit == null) return;
            _domeMaterial = new Material(unlit)
            {
                name = "SkyVistaRig_Dome",
                hideFlags = HideFlags.HideAndDontSave,
                renderQueue = 1000
            };

            _domeMaterial.SetFloat("_Cull", (float)UnityEngine.Rendering.CullMode.Front);
            var r = _domeRoot.GetComponent<Renderer>();
            if (r != null)
            {
                r.sharedMaterial = _domeMaterial;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                r.receiveShadows = false;
            }
        }

        private static bool LoadBaked(Texture2D texture,string key)
        {
            var data=Resources.Load<TextAsset>("Orbit/"+key);
            if(!data) return false;
            var bytes=data.bytes;
            if(bytes.Length!=texture.width*texture.height*4) return false;
            texture.LoadRawTextureData(bytes);
            texture.Apply(false,false);
            Resources.UnloadAsset(data);
            Debug.Log("ZIPTIDE: ORBIT_BAKED "+key);
            return true;
        }

        private bool TryPaintMoss(SkyVistaDefinition vista)
        {
            if (!_domeMaterial) return false;
            if (vista.vistaId == "w001_toxic_venice")
            {
                var shader = Resources.Load<Shader>("MossPanorama");
                var sky = Resources.Load<Texture2D>("MossDusk");
                if (shader && shader.isSupported && sky)
                {
                    _domeMaterial.shader = shader;
                    // Draw after skybox, before transparent effects. Nearer opaque pixels still win.
                    _domeMaterial.renderQueue = 2501;
                    _domeMaterial.SetTexture(ShaderBaseMap, sky);
                    Debug.Log("ZIPTIDE: MOSS_DUSK active");
                    return true;
                }
            }
            _domeMaterial.shader = Shader.Find(URPUnlitShaderName);
            _domeMaterial.SetFloat("_Cull", (float)UnityEngine.Rendering.CullMode.Front);
            _domeMaterial.renderQueue = 1000;
            return false;
        }

        private void BakeDome(SkyVistaDefinition vista)
        {
            if (_domeMaterial == null) return;

            if (_domeTexture == null)
            {
                _domeTexture = new Texture2D(DomeTextureWidth, DomeTextureHeight, TextureFormat.RGBA32, false)
                {
                    wrapModeU = TextureWrapMode.Repeat,  // azimuth wraps
                    wrapModeV = TextureWrapMode.Clamp    // horizon→zenith clamps
                };
            }

            if(!LoadBaked(_domeTexture,vista.vistaId+"_sky")) {
            var pixels = new Color32[DomeTextureWidth * DomeTextureHeight];
            SkyVistaTexture.BakeDome(vista, DomeTextureWidth, DomeTextureHeight, pixels);
            _domeTexture.SetPixels32(pixels);
            _domeTexture.Apply(false, false);
            }

            if (_domeMaterial.HasProperty(Shader.PropertyToID(ShaderBaseMap)))
                _domeMaterial.SetTexture(ShaderBaseMap, _domeTexture);
        }

        // ── Bodies ───────────────────────────────────────────────────────────

        private void RebuildBodies(SkyVistaDefinition vista, bool painted)
        {
            foreach (var b in _bodies)
            {
                if (b.go != null) Destroy(b.go);
                if(b.ringMesh) Destroy(b.ringMesh);
                if(b.ringMaterial) Destroy(b.ringMaterial);
                if (b.material != null) Destroy(b.material);
                if (b.texture != null) Destroy(b.texture);
            }
            _bodies.Clear();

            if (painted || vista.bodies == null) return;
            Shader unlit = Shader.Find(URPUnlitShaderName);
            if (unlit == null) return;

            int count = Mathf.Min(vista.bodies.Count, SkyVistaDefinition.MaxBodies);
            for (int i = 0; i < count; i++)
            {
                var def = vista.bodies[i];
                if (def == null) continue;

                var inst = new BodyInstance { def = def };
                inst.go = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                inst.go.name = "SkyVistaBody_" + def.type + "_" + i;
                inst.go.transform.SetParent(transform);
                var bodyCol = inst.go.GetComponent<Collider>();
                if (bodyCol != null)
                {
                    bodyCol.enabled = false;
                    Destroy(bodyCol);
                }

                inst.texture = new Texture2D(BodyTextureWidth, BodyTextureHeight, TextureFormat.RGBA32, false)
                {
                    wrapModeU = TextureWrapMode.Repeat,
                    wrapModeV = TextureWrapMode.Clamp
                };
                if(!LoadBaked(inst.texture,vista.vistaId+"_"+i)) {
                var pixels = new Color32[BodyTextureWidth * BodyTextureHeight];
                SkyVistaTexture.BakeBody(def, BodyTextureWidth, BodyTextureHeight, pixels);
                inst.texture.SetPixels32(pixels);
                inst.texture.Apply(false, false);
                }

                inst.material = new Material(unlit)
                {
                    name = "SkyVistaRig_Body" + i,
                    hideFlags = HideFlags.HideAndDontSave,
                    renderQueue = 1001 // over the dome, under everything else
                };
                if (inst.material.HasProperty(Shader.PropertyToID(ShaderBaseMap)))
                    inst.material.SetTexture(ShaderBaseMap, inst.texture);

                var r = inst.go.GetComponent<Renderer>();
                if (r != null)
                {
                    r.sharedMaterial = inst.material;
                    r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                    r.receiveShadows = false;
                }

                if(def.type==SkyVistaDefinition.BodyType.BandedPlanet &&
                    (vista.vistaId=="space_moss_orbit" || vista.vistaId=="w001_toxic_venice"))
                    AddIceBands(inst,unlit);
                _bodies.Add(inst);
            }
        }

        // Thin opaque bands share a single draw and use planetary depth for occlusion.
        private static void AddIceBands(BodyInstance body, Shader shader)
        {
            var ring=new GameObject("Moss | ice bands");
            ring.transform.SetParent(body.go.transform,false);
            var v=new List<Vector3>();
            var indices=new List<int>();
            const int arcs=72;
            var edges=new[]{.59f,.611f,.619f,.672f,.678f,.692f,.726f,.741f};
            for(int b=0;b<edges.Length;b+=2)
            {
                for(int i=0;i<=arcs;i++)
                {
                    float angle=2*Mathf.PI*i/arcs;
                    Vector3 ray=new Vector3(Mathf.Cos(angle),0,Mathf.Sin(angle));
                    int k=v.Count;
                    v.Add(ray*edges[b]);v.Add(ray*edges[b+1]);
                    if(i==0) continue;
                    indices.Add(k-2);indices.Add(k);indices.Add(k+1);
                    indices.Add(k-2);indices.Add(k+1);indices.Add(k-1);
                }
            }
            var mesh=body.ringMesh=new Mesh{name="Moss ice"};
            mesh.SetVertices(v);
            mesh.SetTriangles(indices,0);
            mesh.UploadMeshData(true);
            var mat=body.ringMaterial=new Material(shader){color=new Color(.69f,.73f,.78f),renderQueue=1002};
            mat.SetFloat("_Cull",0);
            ring.AddComponent<MeshFilter>().sharedMesh=mesh;
            var renderer=ring.AddComponent<MeshRenderer>();
            renderer.sharedMaterial=mat;
            renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            renderer.receiveShadows=false;
            // The sky body rotates locally around its polar axis.
            body.go.transform.rotation=Quaternion.LookRotation(body.def.direction.normalized) * Quaternion.Euler(-18,0,19);
        }

        private void PositionAll()
        {
            Vector3 center = _playerTransform != null ? _playerTransform.position : transform.position;
            if (_domeRoot != null) _domeRoot.transform.position = center;

            foreach (var b in _bodies)
            {
                if (b.go == null || b.def == null) continue;
                Vector3 dir = b.def.direction.sqrMagnitude > 0.01f
                    ? b.def.direction.normalized
                    : new Vector3(0f, 0.45f, 0.89f);
                b.go.transform.position = center + dir * BodyDistance;
                // World diameter that subtends angularSizeDeg at BodyDistance.
                float diameter = Mathf.Tan(b.def.angularSizeDeg * Mathf.Deg2Rad * 0.5f) * BodyDistance * 2f;
                b.go.transform.localScale = Vector3.one * diameter;
            }
        }

        // ── Scene tie-ins (after the theme's base pass) ──────────────────────

        private void ApplySceneTieIns(SkyVistaDefinition vista)
        {
            // FORGE III F3.1 — the LIGHT SCRIPT: wherever the vista is silent, the atmosphere is
            // DERIVED from the sky itself (fog = horizon, ambient = the gradient, key light from
            // the brightest body) so scene and sky can never disagree. Authored tie-ins stay the
            // override; layout-baked fog is respected (derived fog only fills a fogless scene).
            var derived = SkyLightScript.Derive(vista);
            bool derivedSun = false, derivedFog = false;

            Light sun = FindDirectionalLight();
            if (vista.directionalLightIntensity > 0f)
            {
                if (sun != null)
                {
                    sun.color = vista.directionalLightColor;
                    sun.intensity = vista.directionalLightIntensity;
                }
            }
            else if (sun != null)
            {
                sun.color = derived.keyColor;
                sun.intensity = derived.keyIntensity;
                sun.transform.rotation = Quaternion.LookRotation(derived.keyDirection);
                derivedSun = true;
            }

            if (vista.overrideAmbient)
            {
                RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
                RenderSettings.ambientLight = vista.ambientColor;
            }
            else
            {
                RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight;
                RenderSettings.ambientSkyColor = derived.ambientSky;
                RenderSettings.ambientEquatorColor = derived.ambientEquator;
                RenderSettings.ambientGroundColor = derived.ambientGround;
            }

            if (vista.overrideFog)
            {
                RenderSettings.fog = true;
                RenderSettings.fogMode = FogMode.Exponential;
                RenderSettings.fogColor = vista.fogColor;
                RenderSettings.fogDensity = vista.fogDensity;
            }
            else if (!RenderSettings.fog)
            {
                RenderSettings.fog = true;
                RenderSettings.fogMode = FogMode.Exponential;
                RenderSettings.fogColor = derived.fogColor;
                RenderSettings.fogDensity = derived.fogDensity;
                derivedFog = true;
            }

            Debug.Log("ZIPTIDE: LIGHT_SCRIPT vista=" + vista.vistaId
                + " sun=" + (vista.directionalLightIntensity > 0f ? "authored" : derivedSun ? "derived" : "none")
                + " ambient=" + (vista.overrideAmbient ? "authored" : "derived")
                + " fog=" + (vista.overrideFog ? "authored" : derivedFog ? "derived" : "layout"));
        }

        private static Light FindDirectionalLight()
        {
            foreach (var l in FindObjectsOfType<Light>())
                if (l != null && l.type == LightType.Directional) return l;
            return null;
        }

        private void OnDestroy()
        {
            if (_gradeProfile != null) Destroy(_gradeProfile);
            if (_domeMaterial != null) Destroy(_domeMaterial);
            if (_domeTexture != null) Destroy(_domeTexture);
            foreach (var b in _bodies)
            {
                if(b.ringMesh) Destroy(b.ringMesh);
                if(b.ringMaterial) Destroy(b.ringMaterial);
                if (b.material != null) Destroy(b.material);
                if (b.texture != null) Destroy(b.texture);
            }
        }
    }
}
