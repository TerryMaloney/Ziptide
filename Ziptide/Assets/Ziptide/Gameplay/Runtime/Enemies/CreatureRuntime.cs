using System.Collections;
using UnityEngine;
using Ziptide.Content;
using Ziptide.Core;
using Ziptide.Multiplayer;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// The generalized creature body (GAME_PLAN M3, spec CREATURE_DESIGN.md) — what DroneRuntime is to
    /// drones, for everything else. Loads its <see cref="CreatureDefinition"/> by SERIALIZED id (edit-time
    /// spawn, gotcha #7), owns health + the NON-LETHAL disable, and is hittable by the existing weapons
    /// with zero weapon edits: it implements <see cref="IPvpDamageable"/> (taser dart + gravity gun both
    /// route through it) and <see cref="IShockable"/> (any other stun source). A sibling
    /// <see cref="CreatureBehaviorBase"/> owns motion; this class pauses it while stunned and kills it on
    /// disable. Loot pays the profile on disable. Logs ZIPTIDE: CREATURE_DOWN id=… / CREATURE_RESPAWN.
    /// </summary>
    public class CreatureRuntime : MonoBehaviour, IShockable, IPvpDamageable
    {
        [Tooltip("CreatureDefinition asset name in Resources/Enemies (authored by CreatureVariantAuthor).")]
        public string creatureId = "swarm_bug";

        [Tooltip("Seconds before it re-forms after a disable (0 = stays down).")]
        public float respawnDelay = 0f;

        [Tooltip("World difficulty tier (0 early / 1 mid / 2 capstone), set by the spawner from the " +
                 "world's tier. 0 = no scaling. Scales max health via DifficultyScale so the SAME creature " +
                 "id is a pushover on an easy planet and a threat on a hard one (COMBAT_HEALTH_PLAN C).")]
        public int difficultyTier = 0;

        private const float TaserStunSeconds = 1.5f;

        private CreatureDefinition _def;
        private CreatureBehaviorBase _behavior;
        private Renderer[] _renderers;
        private float _health = 1f;
        private float _stunnedUntil;
        private bool _down;
        private float _reaction;
        private Vector3 _reactionStart;
        private void React(float duration)
        {
            _reactionStart=transform.localScale;
            _reaction=duration;
        }

        private void AnimateReaction()
        {
            if(_reaction<=0f) return;
            _reaction=Mathf.Max(0,_reaction-Time.deltaTime);
            float t=1f-_reaction/(_down?.48f:.23f);
            float flex=Mathf.Sin(Mathf.PI*t)*(1-t);
            var goal=_down?Vector3.Scale(_homeScale,new Vector3(1.08f,.46f,1.08f)):_homeScale;
            var size=Vector3.Lerp(_reactionStart,goal,Mathf.SmoothStep(0,1,t));
            transform.localScale=Vector3.Scale(size,new Vector3(1+.16f*flex,1-.25f*flex,1+.16f*flex));
        }
        private Vector3 _homePos;
        private Vector3 _homeScale;

        private static readonly Color StunTint = new Color(0.35f, 0.85f, 1f);
        private static readonly Color DownTint = new Color(0.18f, 0.18f, 0.20f);

        /// <summary>The creature's data (null until Awake; defaults applied if the asset is missing).</summary>
        public CreatureDefinition Definition => _def;
        /// <summary>Alive and not currently stunned — behaviors gate their motion on this.</summary>
        public bool IsActive => !_down && Time.time >= _stunnedUntil;
        public Vector3 HomePos => _homePos;

        /// <summary>
        /// FH-S05. The creature has been resolved non-lethally and is crumpled. This is a READ of the
        /// existing <c>_down</c> state — the disable rules, loot, ecology and respawn are untouched.
        /// </summary>
        public bool IsDisabled => _down;

        /// <summary>
        /// FH-S05. Raised exactly once per down cycle, after the disable has fully applied. Carries the
        /// runtime so a listener can filter by <see cref="creatureId"/> and instance — the first-hour
        /// orchestrator must react to THE signature creature, not to any swarm bug that happens to fall
        /// over nearby. A respawn permits a later event; damage taken while already down does not.
        /// Subscribers must unsubscribe; this owner never assumes there is one.
        /// </summary>
        public static event System.Action<CreatureRuntime> CreatureDisabled;

        // IPvpDamageable — index -1 marks "not a combatant" (PvpMatchDirector only registers players/bots).
        public int PlayerIndex => -1;
        public bool IsAlive => !_down;

        private SpikeStalkerCombatRuntime _spike;
        private SpikeStalkerHitReactionRuntime _heat;
        private void Awake()
        {
            _homePos = transform.position;
            _homeScale = transform.localScale;
            _def = Resources.Load<CreatureDefinition>("Enemies/" + creatureId);
            if (_def == null)
                Debug.LogWarning("ZIPTIDE: CREATURE_DEF_MISSING id=" + creatureId);
            _health = DifficultyScale.ScaledHealth(_def != null ? _def.maxHealth : CreatureBaselines.DefaultHealth, difficultyTier);
            _behavior = GetComponent<CreatureBehaviorBase>();
            _spike = _behavior as SpikeStalkerCombatRuntime;
            if (_spike) _heat = GetComponent<SpikeStalkerHitReactionRuntime>();
            _renderers = GetComponentsInChildren<Renderer>(true);
        }

        private void Update()
        {
            // Un-stun visual restore (behaviors read IsActive themselves).
            AnimateReaction();
            if (!_down && _stunnedUntil > 0f && Time.time >= _stunnedUntil)
            {
                _stunnedUntil = 0f;
                Tint(Color.white, restore: true);
            }
        }

        // ── Hit entry points (existing weapon plumbing) ─────────────────────

        public void Shock(float seconds)
        {
            if (_down || (_def != null && !_def.shockable)) return;
            _stunnedUntil = Mathf.Max(_stunnedUntil, Time.time + seconds);
            Tint(StunTint);
            _behavior?.OnStunned(seconds);
        }

        public void ReceiveHit(PvpWeapon weapon, Vector3 point, Vector3 dir)
        {
            if (_down) return;

            // ONE damage scale (COMBAT_HEALTH_PLAN A3): every weapon deals its PvpRules value via
            // DamageFor, so a creature, a PvP player, and (Phase B) the campaign player all take damage
            // on the same integer scale. This retires the old hardcoded taser=10/gravity=8 that put
            // creatures on a separate economy AND silently gave the whole arsenal (net/thumper/prism)
            // gravity's number because they fell through to the `else`.
            if (_heat) _heat.Impact();
            _health -= PvpCombatant.DamageFor(weapon) * (_spike ? (int)_spike.HitScale(point) : 1);

            // Per-weapon FEEL (independent of the number): taser stuns; melee/gravity shove the body
            // along the hit (collision-clean — behaviors re-clamp next frame, never through walls).
            Vector3 flat = new Vector3(dir.x, 0f, dir.z);
            flat = flat.sqrMagnitude > 1e-4f ? flat.normalized : Vector3.zero;
            switch (weapon)
            {
                case PvpWeapon.Taser: Shock(TaserStunSeconds); break;
                case PvpWeapon.TidePike: transform.position += flat * 0.75f; break;   // committed thrust
                case PvpWeapon.BreakerBlade: transform.position += flat * 0.3f; break; // light stagger
                default: transform.position += flat * 0.5f; break;                     // gravity/net/etc kick
            }

            if (_health <= 0f) Disable(); else React(.23f);
        }

        // ── Non-lethal disable / respawn ─────────────────────────────────────

        private void Disable()
        {
            if (_down) return; // one disable per down cycle, whatever the caller does
            _down = true;
            if (_behavior != null) _behavior.enabled = false;
            Tint(DownTint);
            // Crumple, don't ragdoll — readable and cheap — with a burst of discharge arcs so the
            // disable reads as an EVENT, not a texture swap (the drone shock-arc pattern).
            React(.48f);
            (_behavior as SpikeStalkerCombatRuntime)?.Defeat();
            if (!_spike) for (int i = 0; i < 6; i++) SpawnArc();

            var profile = SaveSystem.Instance != null ? SaveSystem.Instance.Profile : null;
            if (profile != null && _def != null && _def.loot != null)
                foreach (var l in _def.loot)
                    if (l != null && !string.IsNullOrEmpty(l.resourceId))
                        RewardRouter.Grant(profile, LedgerSource.Campaign, l.resourceId, l.amount,
                            reason: "creature_" + creatureId, worldId: gameObject.scene.name);

            // ECOLOGY 4.3c: the disturbance persists — a hunted zone stays thin until the wild heals.
            if (profile != null)
                EcologyPressureLedger.Record(
                    profile.GetWorld(gameObject.scene.name, createIfMissing: true).ecologyPressures,
                    creatureId, System.DateTimeOffset.UtcNow.ToUnixTimeSeconds());

            Debug.Log("ZIPTIDE: CREATURE_DOWN id=" + creatureId + " name=" + gameObject.name);

            // FH-S05: published LAST, so every listener observes a fully-applied disable (loot paid,
            // ecology recorded, behavior stopped). A throwing listener must not corrupt this creature's
            // state or block the respawn below.
            PublishDisabled();

            if (respawnDelay > 0f) StartCoroutine(RespawnAfter());
        }

        private void PublishDisabled()
        {
            Debug.Log("ZIPTIDE: FIRST_HOUR_CREATURE id=" + creatureId
                + " name=" + gameObject.name + " state=disabled");

            var handler = CreatureDisabled;
            if (handler == null) return;

            // Invoked one subscriber at a time: a single throwing listener must not swallow the
            // others, and must never leave this creature half-disabled.
            var subscribers = handler.GetInvocationList();
            for (int i = 0; i < subscribers.Length; i++)
            {
                try
                {
                    ((System.Action<CreatureRuntime>)subscribers[i])(this);
                }
                catch (System.Exception ex)
                {
                    Debug.LogWarning("ZIPTIDE: FIRST_HOUR_CREATURE_LISTENER_FAIL id=" + creatureId
                        + " error=" + ex.Message);
                }
            }
        }

        private IEnumerator RespawnAfter()
        {
            yield return new WaitForSeconds(respawnDelay);
            _reaction=0;
            _down = false;
            _stunnedUntil = 0f;
            _health = DifficultyScale.ScaledHealth(_def != null ? _def.maxHealth : CreatureBaselines.DefaultHealth, difficultyTier);
            transform.position = _homePos;
            transform.localScale = _homeScale;
            Tint(Color.white, restore: true);
            if (_behavior != null) _behavior.enabled = true;
            Debug.Log("ZIPTIDE: CREATURE_RESPAWN id=" + creatureId);
        }

        // A short emissive discharge arc flicked out from the body (the DroneRuntime spark pattern).
        private void SpawnArc()
        {
            var arc = GameObject.CreatePrimitive(PrimitiveType.Cube);
            arc.name = "Arc";
            // Parented to the creature's own root (the world's Creatures node when there is one), so a
            // discharge burst can never orphan itself into the scene. Unparented arcs used to leak
            // collider-bearing cubes at the world origin whenever the deferred Destroy did not run —
            // enough to make a route-continuity raycast believe there was solid ground there.
            arc.transform.SetParent(transform.parent != null ? transform.parent : transform, false);
            DestroySafely(arc.GetComponent<Collider>());
            Vector3 dir = Random.onUnitSphere;
            float len = 0.12f + Random.value * 0.22f;
            arc.transform.position = transform.position + dir * (len * 0.5f);
            arc.transform.rotation = Quaternion.LookRotation(dir);
            arc.transform.localScale = new Vector3(0.012f, 0.012f, len);
            var r = arc.GetComponent<Renderer>();
            if (r != null)
            {
                var shader = Shader.Find("Universal Render Pipeline/Unlit");
                if (shader == null) shader = Shader.Find("Universal Render Pipeline/Lit");
                if (shader != null)
                {
                    var mat = new Material(shader);
                    mat.color = StunTint;
                    if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", StunTint);
                    r.material = mat;
                    r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                }
            }
            DestroySafely(arc, 0.08f);
        }

        /// <summary>
        /// Unity's deferred <c>Destroy</c> is illegal outside play mode: it logs an error and leaves
        /// the object alive. The disable path runs in EditMode tests, so use the immediate form there
        /// rather than leaking objects and a red log into every suite that follows.
        /// </summary>
        private static void DestroySafely(UnityEngine.Object target, float delay = 0f)
        {
            if (target == null) return;
            if (Application.isPlaying) Destroy(target, delay);
            else DestroyImmediate(target);
        }

        private void Tint(Color c, bool restore = false)
        {
            if (_spike || _renderers == null) return;
            foreach (var r in _renderers)
            {
                if (r == null || r.material == null) continue;
                Color target = restore ? Color.white : c;
                if (r.material.HasProperty("_BaseColor"))
                {
                    if (restore) continue; // behaviors own their base colors; only overlay tints apply
                    r.material.SetColor("_BaseColor", c);
                }
                else if (r.material.HasProperty("_Color"))
                {
                    if (restore) continue;
                    r.material.color = target;
                }
            }
            if (restore && _behavior != null) _behavior.RestoreVisuals();
        }
    }
}
