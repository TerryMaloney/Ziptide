using UnityEngine;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// The arena bot's body: the SpikeStalker v04 model (Terry, 2026-12-19: "replace the red blob orb bot
    /// with the spike guy we made"). Pure presentation. The bot keeps its own capsule collider, brain,
    /// telegraph law and bolt; this only hides the capsule mesh, shows Spike in its place and plays the
    /// matching clip for what the bot is doing.
    ///
    /// The Expedition prefab carries its own creature AI, colliders and hit routing. Those are stripped
    /// while the copy is still inactive (no Awake runs), so only the Animator, LODs and the heat/glow
    /// reaction survive. Missing prefab = no-op: the bot stays the old capsule and still plays.
    /// Logs ZIPTIDE: PVP_BOT_SPIKE attached=… once per bot.
    /// </summary>
    public sealed class PvpBotSpikeVisual : MonoBehaviour
    {
        private const string PrimaryPath = "Expedition/SpikeStalker_Bot";
        private const string FallbackPath = "Enemies/SpikeStalker_Bot";
        private const float RunSpeed = 2.6f;  // v04 Run clip ground speed
        private const float WalkSpeed = 0.85f; // v04 Walk clip ground speed

        private Animator _animator;
        private SpikeStalkerHitReactionRuntime _heat;
        private Transform _muzzle;
        private string _pose = "";
        private float _lockUntil;
        private Vector3 _lastPos;
        private float _speed;
        private bool _dead;

        /// <summary>Barrel tip in world space (bolt origin), or null when Spike has none.</summary>
        public Transform Muzzle => _muzzle;
        public string Pose => _pose;

        /// <summary>Put Spike on the bot. Returns null (bot keeps the capsule) if the prefab is missing.</summary>
        public static PvpBotSpikeVisual Attach(Transform bot, Renderer capsuleRenderer)
        {
            var prefab = Resources.Load<GameObject>(PrimaryPath);
            if (prefab == null) prefab = Resources.Load<GameObject>(FallbackPath);
            if (prefab == null)
            {
                Debug.Log("ZIPTIDE: PVP_BOT_SPIKE attached=false reason=no_prefab");
                return null;
            }

            // Inactive holder: the copy's Awake/OnEnable never run until gameplay parts are gone.
            var holder = new GameObject("__SpikeHolder");
            holder.SetActive(false);
            var body = Instantiate(prefab, holder.transform);
            body.name = "SpikeBody";
            StripGameplay(body);

            body.transform.SetParent(bot, false);
            body.transform.localRotation = Quaternion.identity;
            body.transform.localPosition = new Vector3(0f, FeetOffset(bot), 0f);
            Destroy(holder);

            if (capsuleRenderer != null) capsuleRenderer.enabled = false;
            var visual = body.AddComponent<PvpBotSpikeVisual>();
            visual.Bind();
            Debug.Log("ZIPTIDE: PVP_BOT_SPIKE attached=true bot=" + bot.name);
            return visual;
        }

        /// <summary>Spike's origin is at its feet; the bot transform is the capsule centre.</summary>
        private static float FeetOffset(Transform bot)
        {
            var capsule = bot.GetComponent<CapsuleCollider>();
            if (capsule == null) return -1f;
            return capsule.center.y - capsule.height * 0.5f;
        }

        private static void StripGameplay(GameObject body)
        {
            // Order matters: behaviours RequireComponent(CreatureRuntime), so remove them first.
            foreach (var behaviour in body.GetComponentsInChildren<CreatureBehaviorBase>(true))
                DestroyImmediate(behaviour);
            foreach (var runtime in body.GetComponentsInChildren<CreatureRuntime>(true))
                DestroyImmediate(runtime);
            foreach (var collider in body.GetComponentsInChildren<Collider>(true))
                DestroyImmediate(collider);
            foreach (var source in body.GetComponentsInChildren<AudioSource>(true))
                DestroyImmediate(source);
        }

        private void Bind()
        {
            _animator = GetComponent<Animator>();
            if (_animator != null && _animator.runtimeAnimatorController == null) _animator = null;
            if (_animator != null)
            {
                _animator.applyRootMotion = false;
                _animator.cullingMode = AnimatorCullingMode.CullUpdateTransforms;
            }
            _heat = GetComponent<SpikeStalkerHitReactionRuntime>();
            foreach (var t in GetComponentsInChildren<Transform>(true))
            {
                if (t.name == "BarrelTip") { _muzzle = t; break; }
                if (t.name == "ANCHOR_MuzzleRightHand") _muzzle = t;
            }
            _lastPos = transform.position;
            Play("Idle");
        }

        // ── What the bot tells us ─────────────────────────────────────────────────────────────────

        /// <summary>Telegraph started (the bot is aiming): wind-up pose + heat ramp.</summary>
        public void Telegraph()
        {
            if (_dead) return;
            Play("AimAnticipation");
            _lockUntil = Time.time + 0.5f;
        }

        /// <summary>Telegraph colour ramp 0..1 each frame while aiming (kid-readable glow).</summary>
        public void Charge(float level)
        {
            if (_heat != null) _heat.Charge(_dead ? 0f : Mathf.Clamp01(level));
        }

        public void Fired()
        {
            if (_dead) return;
            Play("Discharge");
            _lockUntil = Time.time + 0.3f;
            if (_heat != null) _heat.Charge(1f);
        }

        public void Hit()
        {
            if (_dead) return;
            if (_heat != null) _heat.Impact();
            Play("Hit");
            _lockUntil = Time.time + 0.5f;
        }

        public void Stunned()
        {
            if (_dead) return;
            Play("Stun");
            _lockUntil = Time.time + 0.8f;
        }

        public void Down()
        {
            _dead = true;
            if (_heat != null) _heat.Charge(0f);
            Play("Defeat");
        }

        public void Revived()
        {
            _dead = false;
            _lastPos = transform.position;
            Play("Alert");
            _lockUntil = Time.time + 0.8f;
        }

        // ── Locomotion follows real ground speed ────────────────────────────────────────────────────
        private void LateUpdate()
        {
            float dt = Time.deltaTime;
            if (dt > 0.0001f)
            {
                Vector3 delta = transform.position - _lastPos;
                delta.y = 0f;
                // Smooth so dodge bursts and wall slides don't flicker between clips.
                _speed = Mathf.Lerp(_speed, delta.magnitude / dt, 1f - Mathf.Exp(-dt * 8f));
            }
            _lastPos = transform.position;

            if (_dead || Time.time < _lockUntil) return;
            if (_pose == "Discharge") { Play("Settle"); _lockUntil = Time.time + 0.4f; return; }
            if (_pose == "AimAnticipation") return; // held until Fired() or the bot calms down

            if (_speed > 1.3f) Play("Run", _speed / RunSpeed);
            else if (_speed > 0.08f) Play("Walk", _speed / WalkSpeed);
            else Play("Idle");
        }

        /// <summary>The bot gave up the shot (lost sight): drop back to locomotion.</summary>
        public void CalmDown()
        {
            if (_pose == "AimAnticipation") { _lockUntil = 0f; Play("Idle"); }
            Charge(0f);
        }

        private void Play(string state, float speed = 1f)
        {
            if (_animator == null) { _pose = state; return; }
            _animator.speed = Mathf.Clamp(speed, 0.4f, 2.5f);
            if (_pose == state) return;
            int hash = Animator.StringToHash("Base Layer." + state);
            if (!_animator.HasState(0, hash)) return;
            _pose = state;
            _animator.CrossFadeInFixedTime(hash, 0.08f, 0, 0f);
        }
    }
}
