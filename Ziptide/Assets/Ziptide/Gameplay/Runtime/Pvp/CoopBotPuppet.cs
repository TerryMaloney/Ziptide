using UnityEngine;
using Ziptide.Multiplayer;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// TEAM vs SPIKES on a non-host headset: a Spike that is really running on the host's headset. It
    /// glides to the host's snapshots, plays the host's pose and can be hit; hits go to the host
    /// (<see cref="CoopMsg"/> BotHit), which owns the bot's health. No AI, no firing of its own.
    /// </summary>
    public sealed class CoopBotPuppet : MonoBehaviour, IPvpDamageable, IScannable
    {
        public int BotId { get; private set; }
        public int PlayerIndex => 50; // never a combatant index; never registered with the director
        public bool IsAlive => _alive;
        public Transform ScanTransform => transform;
        public ScanKind ScanKind => ScanKind.Enemy;
        public bool ScanActive => _alive;
        public float LastHeard { get; private set; }

        private PvpBotSpikeVisual _visual;
        private Collider _collider;
        private Vector3 _goal;
        private float _goalYaw;
        private bool _alive = true;
        private string _pose = "Idle";

        public static CoopBotPuppet Spawn(int botId, Vector3 pos, float yaw)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            go.name = "SpikePuppet_" + botId;
            go.transform.SetPositionAndRotation(pos, Quaternion.Euler(0f, yaw, 0f));
            var puppet = go.AddComponent<CoopBotPuppet>();
            puppet.BotId = botId;
            puppet._goal = pos;
            puppet._goalYaw = yaw;
            puppet._collider = go.GetComponent<Collider>();
            puppet._visual = PvpBotSpikeVisual.Attach(go.transform, go.GetComponent<Renderer>());
            puppet.LastHeard = Time.time;
            return puppet;
        }

        /// <summary>A host snapshot arrived.</summary>
        public void Apply(Vector3 pos, float yaw, int poseCode, bool alive)
        {
            LastHeard = Time.time;
            _goal = pos;
            _goalYaw = yaw;
            if (alive != _alive)
            {
                _alive = alive;
                if (_collider != null) _collider.enabled = alive;
                if (_visual != null) { if (alive) _visual.Revived(); else _visual.Down(); }
            }
            string pose = CoopRules.PoseName(poseCode);
            if (pose == _pose || _visual == null || !alive) { _pose = pose; return; }
            _pose = pose;
            switch (pose)
            {
                case "AimAnticipation": _visual.Telegraph(); _visual.Charge(0.8f); break;
                case "Discharge": _visual.Fired(); break;
                case "Hit": _visual.Hit(); break;
                case "Stun": _visual.Stunned(); break;
                case "Alert": _visual.Revived(); break;
                default: _visual.CalmDown(); break; // locomotion follows the glide speed by itself
            }
        }

        private void Update()
        {
            // Snapshots come ~10 Hz: glide, never snap (the visual reads this speed for Walk/Run).
            float k = 1f - Mathf.Exp(-Time.deltaTime * 10f);
            transform.position = Vector3.Lerp(transform.position, _goal, k);
            transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.Euler(0f, _goalYaw, 0f), k);
        }

        public void ReceiveHit(PvpWeapon weapon, Vector3 point, Vector3 dir)
        {
            if (!_alive) return;
            PvpHitMarker.ShowIfMine(point, false);
            PvpNetSession.Instance?.SendBotHit(BotId, weapon);
            if (_visual != null) _visual.Hit(); // instant local feedback; the host decides the damage
        }
    }
}
