using UnityEngine;

using Ziptide.Content;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// A4.5 — an augment gem in the world: select it (ray or touch) and it equips into your loadout
    /// via <see cref="AugmentController"/> (1 active + 1 passive; equipping over a full slot swaps —
    /// the displaced id is logged; respawning the displaced gem is a queued nicety). The gem then
    /// vanishes — augments are equipment, not carriables, so they never fight the holster/belt.
    /// </summary>
    [RequireComponent(typeof(UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable))]
    public class AugmentPickupRuntime : MonoBehaviour
    {
        private AugmentDefinition _def;   // held directly — ItemRuntime force-requires a grab body,
                                          // and a gem is selected, never carried.

        public void Init(AugmentDefinition def) => _def = def;

        private void Start()
        {
            GetComponent<UnityEngine.XR.Interaction.Toolkit.Interactables.XRSimpleInteractable>().selectEntered.AddListener(_ => Take());
        }

        private void Take()
        {
            if (_def == null) return;
            if (Ziptide.Multiplayer.Augments.FieldLoan.Known(_def.effectId))
            {
                if (!Ziptide.Multiplayer.Augments.FieldLoan.Supported(gameObject.scene.name)) return;
                var rig=Object.FindFirstObjectByType<PlayerRigPersistence>();
                var dash=rig ? rig.GetComponent<DashLocomotion>() : null;
                if (!dash || !dash.isActiveAndEnabled ||
                    !dash.Loan.Start(_def.effectId,_def.magnitude,_def.durationSeconds,_def.cooldownSeconds,Time.timeAsDouble)) return;
            }
            else AugmentController.Ensure().Equip(_def);
            Destroy(gameObject);
        }
    }
}
