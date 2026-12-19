using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit;
using Ziptide.Content;
using Ziptide.Core;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// A placed extractor made VISIBLE (GAME_PLAN M2): binds a <see cref="MineState"/> in this world's
    /// <see cref="WorldState"/> — the existing idle backend (`ProfileEconomy` already resolves offline
    /// accrual on entry, ECON_RESOLVE) — accrues live while you watch, shows the stored amount, and
    /// pays out to the profile when you select the hopper (the credits/resources HUD moves in front of
    /// you). Spawned by JobDirector from <see cref="MineSpawnDefinition"/> pack data.
    /// Logs ZIPTIDE: MINE_COLLECT id=… amt=…
    /// </summary>
    public class MiningRigRuntime : MonoBehaviour
    {
        private Transform _rotor;
        private double _displayed = -1;
        private static readonly Color HopperColor = new Color(0.30f, 0.55f, 0.45f);
        private static readonly Color HopperFlash = new Color(0.55f, 0.95f, 0.75f);

        private MineSpawnDefinition _def;
        private string _worldId;
        private MineState _mine;
        private TextMesh _readout;
        private Material _hopperPaint;
        private float _flashUntil;

        /// <summary>Build + bind. Called by the spawner right after AddComponent (runtime only).</summary>
        public void Init(MineSpawnDefinition def, string worldId)
        {
            _def = def ?? new MineSpawnDefinition();
            _worldId = worldId;
            Build();
            BindMineState();
        }

        private void BindMineState()
        {
            var profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            if (profile == null) return;
            var world = profile.GetWorld(_worldId, createIfMissing: true);
            _mine = world.mines.Find(m => m != null && m.machineId == _def.id);
            if (_mine == null)
            {
                _mine = new MineState
                {
                    machineId = _def.id,
                    resourceId = _def.resourceId,
                    ratePerSecond = _def.ratePerSecond,
                    storageCap = _def.storageCap,
                    stored = 0,
                    lastResolvedAtUnix = System.DateTimeOffset.UtcNow.ToUnixTimeSeconds()
                };
                world.mines.Add(_mine);
            }
            else
            {
                // The definition is the source of truth for TUNING; the save keeps only progress.
                _mine.resourceId = _def.resourceId;
                _mine.ratePerSecond = _def.ratePerSecond;
                _mine.storageCap = _def.storageCap;
            }
        }

        private void Build()
        {
            var casing = FoundryShell.At(transform, Vector3.zero);
            var c = Vector3.zero;
            var q = Quaternion.identity;
            casing.Lathe(0,c,q,0,0,.42f,0,.46f,.08f,.41f,.19f,.22f,.26f,.22f,.9f,.36f,1f,.37f,1.17f,0,1.2f);
            casing.Lathe(1,c,q,.23f,.79f,.3f,.84f,.31f,.93f,.23f,.97f);
            casing.Lathe(2,c,q,.36f,1.03f,.375f,1.04f,.375f,1.07f,.36f,1.08f);
            for (int i=0;i<4;i++)
            {
                var v=Quaternion.Euler(0,45+90*i,0)*Vector3.forward;
                casing.Drum(1,v*.39f+Vector3.up*.14f,v*.29f+Vector3.up*.98f,.043f);
            }
            casing.Seal();
            var body = gameObject.AddComponent<CapsuleCollider>();
            body.center = Vector3.up*.59f;
            body.height = 1.18f;
            body.radius = .35f;
            var rotor = FoundryShell.At(transform,Vector3.up*.51f);
            rotor.Lathe(1,c,q,.22f,-.17f,.29f,-.15f,.29f,.16f,.22f,.18f);
            for (int n=0;n<6;n++)
            {
                var v=Quaternion.Euler(0,60*n,0)*Vector3.forward*.29f;
                rotor.Drum(0,v-Vector3.up*.14f,Quaternion.Euler(0,24,0)*v+Vector3.up*.15f,.031f);
            }
            rotor.Seal();
            _rotor = rotor.transform;

            var hopper = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            hopper.name = "Hopper";
            hopper.transform.SetParent(transform, false);
            hopper.transform.localPosition = new Vector3(0f, 1.35f, 0f);
            hopper.transform.localScale = new Vector3(0.56f, 0.15f, 0.56f);
            Paint(hopper, HopperColor);
            var interactable = hopper.AddComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>();
            var mgr = Object.FindObjectOfType<XRInteractionManager>();
            if (mgr != null) interactable.interactionManager = mgr;
            interactable.selectEntered.AddListener(_ => Collect());

            var readoutGo = new GameObject("Readout");
            _readout = readoutGo.AddComponent<TextMesh>();
            _readout.characterSize = 0.0038f;
            _readout.fontSize = 48;
            _readout.anchor = TextAnchor.MiddleCenter;
            _readout.alignment = TextAlignment.Center;
            _readout.color = HopperFlash;
            readoutGo.transform.SetParent(transform, false);
            readoutGo.transform.localPosition = new Vector3(0f, 1.8f, 0f);
        }

        private void Update()
        {
            // Live accrual while present (idle accrual across sessions is ProfileEconomy's job).
            if (_mine == null) BindMineState();
            if (_mine != null)
            {
                _mine.stored += _mine.ratePerSecond * Time.deltaTime;
                if (_mine.storageCap > 0 && _mine.stored > _mine.storageCap) _mine.stored = _mine.storageCap;
                _mine.lastResolvedAtUnix = System.DateTimeOffset.UtcNow.ToUnixTimeSeconds();

                bool full = _mine.storageCap > 0 && _mine.stored >= _mine.storageCap;
                if (!full && _rotor && _mine.ratePerSecond > 0)
                    _rotor.Rotate(0,60*Time.deltaTime,0,Space.Self);
                double count = System.Math.Floor(_mine.stored);
                if (_readout != null && count != _displayed)
                {
                    _displayed = count;
                    _readout.text = _def.resourceId.Replace('_',' ') + "  " + count
                        + (_mine.storageCap > 0 ? " / " + _mine.storageCap : "")
                        + (count > 0 ? "\nTap green cap" : "");
                }
            }

            var cam = Camera.main;
            if (cam != null && _readout != null)
                _readout.transform.rotation = Quaternion.LookRotation(_readout.transform.position - cam.transform.position);

            if (_hopperPaint != null && _flashUntil > 0f && Time.time > _flashUntil)
            {
                _flashUntil = 0f;
                Tint(HopperColor);
            }
        }

        private void Collect()
        {
            var profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            if (profile == null || _mine == null) return;
            double amt = ProfileEconomy.CollectMine(profile, _mine);
            if (amt <= 0) return;
            if (_hopperPaint != null) { Tint(HopperFlash); _flashUntil = Time.time + 0.4f; }
            Debug.Log("ZIPTIDE: MINE_COLLECT id=" + _def.id + " amt=" + System.Math.Floor(amt) +
                      " resource=" + _def.resourceId);
        }

        private void Paint(GameObject go, Color color)
        {
            var r = go.GetComponent<Renderer>();
            if (r == null) return;
            var shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) shader = Shader.Find("Standard");
            if (shader == null) return;
            var mat = _hopperPaint = new Material(shader);
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", color);
            else if (mat.HasProperty("_Color")) mat.SetColor("_Color", color);
            r.sharedMaterial = mat;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }

        private void Tint(Color color)
        {
            if (!_hopperPaint) return;
            if (_hopperPaint.HasProperty("_BaseColor")) _hopperPaint.SetColor("_BaseColor", color);
            else if (_hopperPaint.HasProperty("_Color")) _hopperPaint.color = color;
        }

        private void OnDestroy()
        {
            if (_hopperPaint) Destroy(_hopperPaint);
        }
    }
}
