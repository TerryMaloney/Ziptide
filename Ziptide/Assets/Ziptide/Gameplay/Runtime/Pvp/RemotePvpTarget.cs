using UnityEngine;
using Ziptide.Multiplayer;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// The hittable body of ANOTHER headset's player. Every PvP weapon already finds targets with
    /// GetComponentInParent&lt;IPvpDamageable&gt;(), so this one component makes remote players hittable by
    /// the taser, gravity gun, prism, thumper, net and blades with zero weapon edits.
    ///
    /// It never applies damage itself: the hit is sent to the owner's headset (target-authoritative:
    /// each headset owns its own health), which applies it and announces any kill to the room.
    /// PlayerIndex is the LOCAL index (1..3) so weapon "not me" filters keep working.
    /// </summary>
    public sealed class RemotePvpTarget : MonoBehaviour, IPvpDamageable, IScannable
    {
        public int Seat { get; private set; } = -1;
        public int PlayerIndex => NetSlots.LocalIndexOf(Seat, PvpNetHub.LocalSeat);
        public bool IsAlive => Time.time >= _downUntil;

        public Transform ScanTransform => _body != null ? _body.transform : transform;
        public ScanKind ScanKind => ScanKind.Enemy;
        public bool ScanActive => IsAlive;

        private CapsuleCollider _body;
        private Transform _head;

        /// <summary>The remote player's head (what a host-run Spike aims at in TEAM vs SPIKES).</summary>
        public Transform Head => _head;
        private float _downUntil;
        private float _flashUntil;
        private TextMesh _tag;
        private Color _seatColor = Color.white;

        public void Init(int seat)
        {
            Seat = seat;
            var rgb = NetSlots.SeatRgb[Mathf.Clamp(seat, 0, NetSlots.SeatRgb.Length - 1)];
            _seatColor = new Color(rgb[0], rgb[1], rgb[2]);

            var bodyGo = new GameObject("RemoteHitbox");
            bodyGo.transform.SetParent(transform, false);
            _body = bodyGo.AddComponent<CapsuleCollider>();
            _body.radius = 0.28f;
            _body.height = 1.7f;
            _body.direction = 1;

            _head = new GameObject("HeadPoint").transform;
            _head.SetParent(transform, false);

            var tagGo = new GameObject("SeatTag");
            tagGo.transform.SetParent(transform, false);
            _tag = tagGo.AddComponent<TextMesh>();
            _tag.text = NetSlots.Label(seat);
            _tag.characterSize = 0.02f;
            _tag.fontSize = 64;
            _tag.anchor = TextAnchor.MiddleCenter;
            _tag.alignment = TextAlignment.Center;
            _tag.color = _seatColor;
        }

        /// <summary>Called with each received pose: the hitbox hangs from the head (feet ~1.7 m below).</summary>
        public void FollowHead(Vector3 headPos)
        {
            if (_body == null) return;
            // Collider centre sits mid-torso; clamp so a crouching kid is still one solid body.
            _body.transform.position = headPos + Vector3.down * 0.75f;
            if (_head != null) _head.position = headPos;
            if (_tag != null) _tag.transform.position = headPos + Vector3.up * 0.32f;
        }

        private void LateUpdate()
        {
            if (_tag == null) return;
            var cam = Camera.main;
            if (cam != null) _tag.transform.rotation = Quaternion.LookRotation(_tag.transform.position - cam.transform.position);
            _tag.color = Time.time < _flashUntil ? Color.white : (IsAlive ? _seatColor : _seatColor * 0.35f);
            if (_body != null) _body.enabled = IsAlive;
        }

        public void ReceiveHit(PvpWeapon weapon, Vector3 point, Vector3 dir)
        {
            if (!IsAlive) return;
            _flashUntil = Time.time + 0.2f;
            if (PvpNetSession.CoopOnline) return; // TEAM vs SPIKES: no friendly fire
            PvpHitMarker.ShowIfMine(point, false);
            PvpNetSession.Instance?.SendHitTo(Seat, weapon);
        }

        /// <summary>The room announced this player went down: ignore hits until they respawn.</summary>
        public void MarkDown(float seconds)
        {
            _downUntil = Time.time + seconds;
        }
    }
}
