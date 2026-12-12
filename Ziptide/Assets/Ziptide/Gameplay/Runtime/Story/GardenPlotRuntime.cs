using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit;
using Ziptide.Content;
using Ziptide.Core;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// GROW-A-GARDEN, the world-object layer (Quality Bar P3 — the Roblox-or-better bar starts here).
    /// Binds a <see cref="PlotState"/> in this world's <see cref="WorldState"/> through the pure,
    /// CI-tested <see cref="GardenService"/> backend:
    ///
    ///   EMPTY   — select the soil to plant this planter's seed (GARDEN_PLANT)
    ///   GROWING — the plant VISIBLY grows (scale + color follow GrowthProgress; offline time counts —
    ///             ProfileEconomy resolves idle growth on world entry)
    ///   READY   — glow + readout flips; select to harvest: yield credits the profile (GARDEN_HARVEST)
    ///             and the plot resets to EMPTY for replanting.
    ///
    /// Spawned by JobDirector from <see cref="GardenSpawnDefinition"/> pack data at the HarvestGrove
    /// POI's planter pads (the pads themselves are WorldPoiBuilder geometry). v1 harvests with the
    /// implicit field-gloves tool (Resources/Garden/field_gloves); dedicated tend/harvest tools arrive
    /// with the tool-chest system and slot straight into GardenService.Tend — no changes here.
    /// </summary>
    public class GardenPlotRuntime : MonoBehaviour
    {
        private static readonly Color SoilColor = new Color(0.30f, 0.22f, 0.16f);
        private static readonly Color TextColor = new Color(0.75f, 0.92f, 0.75f);

        private GardenSpawnDefinition _def;
        private string _worldId;
        private PlantDefinition _plant;
        private ToolDefinition _gloves;
        private GameObject _plantVisual;
        private GardenCanopy _canopy;
        private Material _soilMaterial;
        public event System.Action<PlayerProfile> Harvested;
        private TextMesh _readout;
        private float _refreshTimer;

        /// <summary>Build + bind. Called by JobDirector right after AddComponent (runtime only).</summary>
        public void Init(GardenSpawnDefinition def, string worldId)
        {
            _def = def ?? new GardenSpawnDefinition();
            _worldId = worldId;
            _plant = Resources.Load<PlantDefinition>("Garden/" + _def.plantId);
            _gloves = Resources.Load<ToolDefinition>("Garden/field_gloves");
            if (_plant == null)
                Debug.LogWarning("ZIPTIDE: GARDEN_PLANT_DEF_MISSING id=" + _def.plantId);
            Build();
            WateringCanRuntime.EnsureNear(transform.position); // 4.2c: one can per garden scene
        }

        private void Build()
        {
            // The interactive soil bed — selects drive the whole loop.
            var soil = GameObject.CreatePrimitive(PrimitiveType.Cube);
            soil.name = "Soil";
            soil.transform.SetParent(transform, false);
            soil.transform.localPosition = new Vector3(0f, 0.0f, 0f);
            soil.transform.localScale = new Vector3(1.0f, 0.12f, 0.8f);
            _soilMaterial = Paint(soil, SoilColor);
            var interactable = soil.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>();
            var mgr = Object.FindObjectOfType<XRInteractionManager>();
            if (mgr != null) interactable.interactionManager = mgr;
            interactable.selectEntered.AddListener(_ => OnSelected());

            RebuildCanopy();

            var readoutGo = new GameObject("Readout");
            _readout = readoutGo.AddComponent<TextMesh>();
            _readout.characterSize = 0.010f;
            _readout.fontSize = 48;
            _readout.anchor = TextAnchor.MiddleCenter;
            _readout.alignment = TextAlignment.Center;
            _readout.color = TextColor;
            readoutGo.transform.SetParent(transform, false);
            readoutGo.transform.localPosition = new Vector3(0f, 0.9f, 0f);
        }

        private void RebuildCanopy()
        {
            if (_plantVisual) { _plantVisual.SetActive(false); Destroy(_plantVisual); }
            _plantVisual = new GameObject("Plant");
            _plantVisual.transform.SetParent(transform, false);
            _plantVisual.transform.localPosition = Vector3.up * 0.06f;
            _canopy = _plantVisual.AddComponent<GardenCanopy>();
            _canopy.Build(_plant != null ? _plant.id : _def.plantId);
            _plantVisual.SetActive(false);

        }

        private bool SelectVariety(string id)
        {
            if (_plant != null && _plant.id == id) return true;
            var next = Resources.Load<PlantDefinition>("Garden/" + id);
            if (next == null) return false;
            _plant = next;
            RebuildCanopy();
            _refreshTimer = 0;
            return true;
        }

        public bool CycleSeed(PlayerProfile profile)
        {
            if (profile == null || _def.id != "sandbox_bloom" || Plot() != null) return false;
            var seeds = SeedJournal.List(profile);
            int start = seeds.IndexOf(_plant != null ? _plant.id : "");
            for (int i=1; i<seeds.Count; i++)
                if (SelectVariety(seeds[(start+i)%seeds.Count])) return true;
            return false;
        }

        private PlotState Plot()
        {
            var profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            if (profile == null) return null;
            var world = profile.GetWorld(_worldId, createIfMissing: true);
            if (world.plots == null) return null;
            var saved = world.plots.Find(p => p != null && p.plotId == _def.id && !p.harvested);
            if (_def.id == "sandbox_bloom")
            {
                var variety = SeedJournal.Variety(profile, saved, _plant != null ? _plant.id : _def.plantId);
                if (!SelectVariety(variety)) _plant = null;
            }
            return saved;
        }

        private static long Now() => System.DateTimeOffset.UtcNow.ToUnixTimeSeconds();

        /// <summary>4.2c hands layer: a physical tool (watering can, prune snips) tends this plot.
        /// Wraps GardenService.Tend (once per tool, gated by the plant's tendToolIds) and refreshes
        /// the readout. Logs GARDEN_TEND / GARDEN_TEND_BLOCKED.</summary>
        public TendStatus TryTend(ToolDefinition tool)
        {
            var plot = Plot();
            if (plot == null || _plant == null) return TendStatus.InvalidArgs;
            var status = GardenService.Tend(plot, _plant, tool, Now());
            if (status == TendStatus.Success)
            {
                Debug.Log("ZIPTIDE: GARDEN_TEND plot=" + _def.id + " tool=" + (tool != null ? tool.id : "?") +
                          " yieldMult=" + plot.yieldMultiplier.ToString("F2"));
                _refreshTimer = 0f; // readout updates next frame
            }
            else if (status != TendStatus.AlreadyTended)
            {
                Debug.Log("ZIPTIDE: GARDEN_TEND_BLOCKED plot=" + _def.id + " reason=" + status);
            }
            return status;
        }

        private void OnSelected()
        {
            var profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            if (profile == null) return;
            var world = profile.GetWorld(_worldId, createIfMissing: true);
            var plot = Plot();
            if (_plant == null) return;

            if (plot == null)
            {
                // 4.2d: hazard gardens mutation-kick every seed at plant time. The seed is stable
                // per plot-per-planting (plot id + timestamp), so a save replays the same genes.
                var genes = PlantGenes.Baseline;
                if (_def.hazardStrength01 > 0f)
                {
                    int kickSeed = (_def.id + "|" + _worldId).GetHashCode() ^ (int)Now();
                    genes = PlantGenetics.HazardKick(genes, _def.hazardStrength01, kickSeed);
                }
                var planted = GardenService.Plant(world, _plant, genes, Now());
                if (planted != null)
                {
                    planted.plotId = _def.id;
                    _refreshTimer = 0;
                    Debug.Log("ZIPTIDE: GARDEN_PLANT plot=" + _def.id + " plant=" + _plant.id +
                              " grow=" + planted.growSeconds.ToString("F0") + "s" +
                              (_def.hazardStrength01 > 0f
                                  ? " hazard=" + _def.hazardStrength01.ToString("F2") +
                                    " rarity=" + PlantGenetics.Rarity(genes)
                                  : ""));
                    if (PlantGenetics.IsGiant(genes))
                        Debug.Log("ZIPTIDE: GARDEN_GIANT plot=" + _def.id + " plant=" + _plant.id);
                }
                return;
            }

            if (plot.IsReady(Now()))
            {
                var result = GardenService.Harvest(profile, plot, _plant, _gloves, Now());
                if (result.Success)
                {
                    // Keep the save lean: the harvested plot entry is done — remove it so replanting
                    // doesn't accumulate dead entries across sessions.
                    world.plots.Remove(plot);
                    _refreshTimer = 0;
                    SeedJournal.Record(profile,_plant.id);
                    Harvested?.Invoke(profile);
                    Debug.Log("ZIPTIDE: GARDEN_HARVEST plot=" + _def.id + " plant=" + _plant.id +
                              " mult=" + result.yieldMultiplier.ToString("F2") + " entries=" + result.yieldEntries +
                              (result.giant ? " GIANT" : ""));
                }
                else
                {
                    Debug.Log("ZIPTIDE: GARDEN_HARVEST_BLOCKED plot=" + _def.id + " reason=" + result.status +
                              (_gloves == null ? " (field_gloves asset missing)" : ""));
                }
            }
            // Growing: selection is a no-op for now — tend tools land with the tool chest.
        }

        private void Update()
        {
            _refreshTimer -= Time.deltaTime;
            if (_refreshTimer > 0f) return;
            _refreshTimer = 0.5f; // readout + growth visuals tick at 2Hz — plenty for a plant

            var plot = Plot();
            long now = Now();
            _readout.transform.localPosition = Vector3.up * (plot == null ? 0.34f :
                0.3f + 0.74f * GiantScale(plot) * Mathf.Lerp(0.18f, 1f, (float)plot.GrowthProgress(now)));
            string plantName = _plant != null ? _plant.DisplayName.Replace('_', ' ') : _def.plantId;

            if (plot == null)
            {
                if (_plantVisual != null) _plantVisual.SetActive(false);
                SetReadout("[ " + plantName + " ]\n< select soil to plant >");
            }
            else if (!plot.IsReady(now))
            {
                float t = (float)plot.GrowthProgress(now);
                ShowPlant(t, false, GiantScale(plot));
                long remain = (long)plot.growSeconds - (now - plot.plantedAtUnix);
                if (remain < 0) remain = 0;
                SetReadout(plantName + "  " + Mathf.RoundToInt(t * 100f) + "%\n" + FormatTime(remain) + " to harvest" +
                    (plot.appliedTendToolIds != null && plot.appliedTendToolIds.Contains("watering_can")
                        ? "  /  WATERED" : _plant != null && _plant.tendToolIds != null &&
                        _plant.tendToolIds.Contains("watering_can") ? "  /  Water to boost" : ""));
            }
            else
            {
                bool giant = PlantGenetics.IsGiant(plot.genes);
                ShowPlant(1f, true, GiantScale(plot));
                SetReadout((giant ? "★ GIANT " : "") + plantName + "  READY\n< select soil to harvest >");
            }

            var cam = Camera.main;
            if (cam != null && _readout != null)
                _readout.transform.rotation = Quaternion.LookRotation(_readout.transform.position - cam.transform.position);
        }

        /// <summary>4.2d: giants grow toward 2.2× as their size gene passes the threshold — the
        /// prize should read from across the garden.</summary>
        private static float GiantScale(PlotState plot)
            => PlantGenetics.IsGiant(plot.genes)
                ? Mathf.Lerp(1.6f, 2.2f, Mathf.InverseLerp(PlantGenetics.GiantThreshold, 1f, plot.genes.size))
                : 1f;

        private void ShowPlant(float growth, bool ready, float giantScale = 1f)
        {
            if (_plantVisual == null) return;
            _plantVisual.SetActive(true);
            _canopy.Grow(growth, ready, giantScale);
        }

        private void OnDestroy()
        {
            if (_soilMaterial != null) Destroy(_soilMaterial);
        }

        private void SetReadout(string text)
        {
            if (_readout != null) _readout.text = text;
        }

        private static string FormatTime(long seconds)
        {
            if (seconds >= 3600) return (seconds / 3600) + "h " + ((seconds % 3600) / 60) + "m";
            if (seconds >= 60) return (seconds / 60) + "m " + (seconds % 60) + "s";
            return seconds + "s";
        }

        private static Material Paint(GameObject go, Color color)
        {
            var r = go.GetComponent<Renderer>();
            if (r == null) return null;
            var shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) shader = Shader.Find("Standard");
            if (shader == null) return null;
            var mat = new Material(shader);
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", color);
            else if (mat.HasProperty("_Color")) mat.SetColor("_Color", color);
            r.sharedMaterial = mat;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            return mat;
        }
    }
}
