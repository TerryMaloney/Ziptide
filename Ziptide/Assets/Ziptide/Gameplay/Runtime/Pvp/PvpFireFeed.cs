using System;
using UnityEngine;
using Ziptide.Multiplayer;

namespace Ziptide.Gameplay
{
    /// <summary>
    /// "The local player just fired." Each held weapon reports one line here at its fire site; the
    /// online session forwards it as a <see cref="FireMsg"/> so the other headsets see the shot from
    /// your hand. Offline nobody listens and this costs nothing. Same static-channel idiom as
    /// <see cref="PvpNoise"/> and <see cref="PvpHitSource"/>.
    /// </summary>
    public static class PvpFireFeed
    {
        public static event Action<PvpWeapon, Vector3, Vector3> Fired;

        public static void Report(PvpWeapon weapon, Vector3 origin, Vector3 direction)
        {
            Fired?.Invoke(weapon, origin, direction);
        }

        /// <summary>Shot colour per weapon, shared by local feedback and remote tracers.</summary>
        public static Color ColorOf(PvpWeapon weapon)
        {
            switch (weapon)
            {
                case PvpWeapon.Taser: return new Color(0.1f, 0.9f, 1f);
                case PvpWeapon.Gravity: return new Color(0.6f, 0.4f, 1f);
                case PvpWeapon.StaticNet: return new Color(0.35f, 0.95f, 0.55f);
                case PvpWeapon.SonicThumper: return new Color(1f, 0.9f, 0.4f);
                case PvpWeapon.PrismBeam: return new Color(1f, 0.45f, 0.9f);
                default: return Color.white;
            }
        }
    }
}
