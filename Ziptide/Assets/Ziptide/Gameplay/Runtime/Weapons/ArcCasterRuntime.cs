using System.Collections.Generic;
using UnityEngine;
using UnityEngine.XR;
using UnityEngine.XR.Interaction.Toolkit;
using Ziptide.Content;
using Ziptide.Core;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// The Arc Caster: pull the trigger and a jagged bolt cracks from the muzzle to whatever you
    /// aimed at. If that was a drone or creature, the lightning jumps on to the nearest others
    /// (ArcChainCore decides who and in what order). Every target it touches is stunned, never
    /// hurt: drones get the same taser seize as a dart, creatures a timed shock. Non-lethal by
    /// design (docs/design/WEAPON_FEEL_AND_ARSENAL.md, "disable and salvage").
    /// Logs: ZIPTIDE: ARC_FIRE on every shot, ZIPTIDE: ARC_CHAIN when it jumps.
    /// </summary>
    [RequireComponent(typeof(UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable))]
    [RequireComponent(typeof(WeaponFeelRuntime))]
    public class ArcCasterRuntime : MonoBehaviour
    {
        private const float ProbeRadius = 0.12f;
        private const float HapticAmplitude = 0.65f;
        private const float HapticDuration = 0.12f;
        private const float RecoilKick = 0.015f;
        private const float TargetHitForce = 4f;

        private static readonly RaycastHit[] CastHits = new RaycastHit[16];
        private static readonly Collider[] Nearby = new Collider[64];

        private readonly List<Component> _targets = new List<Component>(16);
        private readonly List<Vector3> _targetPositions = new List<Vector3>(16);
        private readonly List<int> _chain = new List<int>(8);

        private UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable _grab;
        private WeaponFeelRuntime _feel;
        private AudioSource _audio;
        private Transform _muzzle;
        private float _nextFireTime;
        private bool _triggerWasDown;
        private bool _loggedReady;

        private ArenaWeaponDefinition Def
        {
            get
            {
                var item = GetComponent<ItemRuntime>();
                return item != null ? item.Definition as ArenaWeaponDefinition : null;
            }
        }

        private float Cooldown => Def != null && Def.fireCooldown > 0f ? Def.fireCooldown : 0.7f;
        private float Range => Def != null && Def.arcRange > 0f ? Def.arcRange : 18f;
        private int Jumps => Def != null ? Mathf.Max(0, Def.arcJumps) : ArcChainCore.DefaultMaxJumps;
        private float JumpRadius => Def != null && Def.arcJumpRadius > 0f ? Def.arcJumpRadius : ArcChainCore.DefaultJumpRadius;
        private float StunSeconds => Def != null && Def.arcStunSeconds > 0f ? Def.arcStunSeconds : 2.5f;

        private void Awake()
        {
            _grab = GetComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRGrabInteractable>();
            _muzzle = transform.Find("Muzzle");
            if (_muzzle == null)
            {
                var m = new GameObject("Muzzle");
                m.transform.SetParent(transform, false);
                m.transform.localPosition = new Vector3(0f, 0f, 0.2f);
                _muzzle = m.transform;
            }
            _audio = GetComponent<AudioSource>();
            if (_audio == null) _audio = gameObject.AddComponent<AudioSource>();
            _audio.spatialBlend = 1f;
            _audio.playOnAwake = false;
            _audio.minDistance = 0.25f;
            _audio.maxDistance = 10f;
            _feel = GetComponent<WeaponFeelRuntime>();
            if (_feel == null) _feel = gameObject.AddComponent<WeaponFeelRuntime>();
        }

        private void Start()
        {
            ConfigureFeel();
        }

        private void ConfigureFeel()
        {
            string id = Def != null ? Def.itemId : "arc_caster";
            _feel.Configure(id, WeaponFeelKind.Electric, HapticAmplitude, HapticDuration, RecoilKick, Cooldown);
            if (!_loggedReady)
            {
                _loggedReady = true;
                Debug.Log("ZIPTIDE: ARC_READY id=" + id + " range=" + Range.ToString("F1")
                    + " jumps=" + Jumps + " jumpRadius=" + JumpRadius.ToString("F1"));
            }
        }

        private void OnEnable()
        {
            if (_grab != null) _grab.activated.AddListener(OnActivated);
        }

        private void OnDisable()
        {
            if (_grab != null) _grab.activated.RemoveListener(OnActivated);
        }

        private void Update()
        {
            if (_grab == null || !_grab.isSelected) { _triggerWasDown = false; return; }
            bool down = IsAnyTriggerDown();
            if (down && !_triggerWasDown) Fire(GetSelectingControllerInteractor());
            _triggerWasDown = down;
        }

        private void OnActivated(ActivateEventArgs args)
        {
            Fire(args.interactorObject as UnityEngine.XR.Interaction.Toolkit.Interactors.XRBaseInputInteractor);
        }

        private void Fire(UnityEngine.XR.Interaction.Toolkit.Interactors.XRBaseInputInteractor hand)
        {
            if (Time.time < _nextFireTime) return;
            _nextFireTime = Time.time + Cooldown;

            Vector3 origin = _muzzle.position;
            Vector3 dir = _muzzle.forward;
            Vector3 end = origin + dir * Range;
            Vector3 normal = -dir;
            bool hitSomething = TryCast(origin, dir, out RaycastHit hit);
            Component first = null;
            TargetRuntime practiceTarget = null;
            if (hitSomething)
            {
                end = hit.point;
                normal = hit.normal;
                first = FindShockTarget(hit.collider);
                practiceTarget = hit.collider.GetComponentInParent<TargetRuntime>();
            }

            // Link 0: muzzle to whatever the bolt touched (or the end of its reach on a miss).
            ArcBoltFx.SpawnLink(origin, end, 0);
            ArcBoltFx.SpawnFlash(origin, 1.6f, 3f);

            int chained = 0;
            if (first != null)
            {
                BuildChainFrom(first);
                Vector3 previous = end;
                for (int link = 0; link < _chain.Count; link++)
                {
                    Component target = _targets[_chain[link]];
                    Vector3 point = link == 0 ? end : _targetPositions[_chain[link]];
                    if (link > 0) ArcBoltFx.SpawnLink(previous, point, link);
                    Stun(target, point);
                    WeaponImpactFx.Spawn(point, link == 0 ? normal : Vector3.up, true);
                    previous = point;
                }
                chained = _chain.Count;
                ArcBoltFx.SpawnFlash(end);
            }
            else if (hitSomething)
            {
                WeaponImpactFx.Spawn(end, normal, practiceTarget != null);
                ArcBoltFx.SpawnFlash(end, 1.8f, 4f);
            }

            if (practiceTarget != null) practiceTarget.Hit(TargetHitForce, end);

            ConfigureFeel();
            _feel.Fire(hand, _audio, null);
            if (chained > 0 || practiceTarget != null) _feel.ConfirmHit(hand);

            Debug.Log("ZIPTIDE: ARC_FIRE hit=" + (hitSomething ? hit.collider.name : "none")
                + " stunned=" + chained);
            if (chained > 1) Debug.Log("ZIPTIDE: ARC_CHAIN links=" + chained);
        }

        /// <summary>Nearest non-self hit along a fat ray (near misses still count for kids).</summary>
        private bool TryCast(Vector3 origin, Vector3 dir, out RaycastHit best)
        {
            best = default;
            int n = Physics.SphereCastNonAlloc(origin, ProbeRadius, dir, CastHits, Range, ~0, QueryTriggerInteraction.Ignore);
            float bestDist = float.MaxValue;
            bool found = false;
            for (int i = 0; i < n; i++)
            {
                var h = CastHits[i];
                if (h.collider == null || h.collider.transform.IsChildOf(transform)) continue;
                // distance 0 means the sphere started inside the collider (e.g. the holding hand).
                if (h.distance <= 0f) continue;
                if (h.distance < bestDist)
                {
                    bestDist = h.distance;
                    best = h;
                    found = true;
                }
            }
            return found;
        }

        /// <summary>The thing on this collider that lightning stuns: an active drone, a living
        /// creature, or any other IShockable (e.g. a sabotage pylon). Null otherwise.</summary>
        private static Component FindShockTarget(Collider col)
        {
            var drone = col.GetComponentInParent<DroneRuntime>();
            if (drone != null) return drone.IsActive ? drone : null;
            var creature = col.GetComponentInParent<CreatureRuntime>();
            if (creature != null) return creature.IsAlive ? creature : null;
            return col.GetComponentInParent<IShockable>() as Component;
        }

        /// <summary>Only enemies carry the chain on: drones and creatures near the first target.
        /// Mission objects can be the first hit but are never jumped to.</summary>
        private static Component FindChainTarget(Collider col)
        {
            var drone = col.GetComponentInParent<DroneRuntime>();
            if (drone != null) return drone.IsActive ? drone : null;
            var creature = col.GetComponentInParent<CreatureRuntime>();
            if (creature != null) return creature.IsAlive ? creature : null;
            return null;
        }

        private void BuildChainFrom(Component first)
        {
            _targets.Clear();
            _targetPositions.Clear();
            _targets.Add(first);
            _targetPositions.Add(first.transform.position);

            bool firstIsEnemy = first is DroneRuntime || first is CreatureRuntime;
            if (firstIsEnemy && Jumps > 0)
            {
                float reach = JumpRadius * Jumps;
                int n = Physics.OverlapSphereNonAlloc(first.transform.position, reach, Nearby, ~0, QueryTriggerInteraction.Collide);
                for (int i = 0; i < n; i++)
                {
                    if (Nearby[i] == null) continue;
                    Component c = FindChainTarget(Nearby[i]);
                    if (c == null || _targets.Contains(c)) continue;
                    _targets.Add(c);
                    _targetPositions.Add(c.transform.position);
                }
            }
            ArcChainCore.BuildChain(0, _targetPositions, firstIsEnemy ? Jumps : 0, JumpRadius, _chain);
        }

        private void Stun(Component target, Vector3 point)
        {
            if (target is DroneRuntime drone)
            {
                drone.RegisterHit(point, true);
                return;
            }
            if (target is IShockable shockable) shockable.Shock(StunSeconds);
        }

        private UnityEngine.XR.Interaction.Toolkit.Interactors.XRBaseInputInteractor GetSelectingControllerInteractor()
        {
            if (_grab == null) return null;
            var interactors = _grab.interactorsSelecting;
            if (interactors == null || interactors.Count == 0) return null;
            return (interactors[0] as Component)?.GetComponent<UnityEngine.XR.Interaction.Toolkit.Interactors.XRBaseInputInteractor>();
        }

        private static bool IsAnyTriggerDown()
        {
            bool down = false;
            var left = InputDevices.GetDeviceAtXRNode(XRNode.LeftHand);
            if (left.isValid && left.TryGetFeatureValue(CommonUsages.triggerButton, out var l) && l) down = true;
            var right = InputDevices.GetDeviceAtXRNode(XRNode.RightHand);
            if (right.isValid && right.TryGetFeatureValue(CommonUsages.triggerButton, out var r) && r) down = true;
            return down;
        }
    }
}
