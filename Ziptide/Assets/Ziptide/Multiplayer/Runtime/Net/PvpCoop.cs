using System;
using UnityEngine;

namespace Ziptide.Multiplayer
{
    /// <summary>What a <see cref="CoopMsg"/> carries.</summary>
    public enum CoopKind : byte
    {
        /// <summary>Room rule: a = 1 team-vs-Spikes, 0 everyone-vs-everyone. Anyone may send; host re-sends on joins.</summary>
        Mode = 1,
        /// <summary>Host → all: one bot. a = bot id, b = pose code, c = 1 alive / 0 down, pos, f = yaw degrees.</summary>
        Bot = 2,
        /// <summary>Host → all: a bot fired. a = bot id, pos = origin, dir = velocity (m/s).</summary>
        BotFire = 3,
        /// <summary>Client → host: I hit a bot. a = bot id, b = (int)PvpWeapon, c = my seat.</summary>
        BotHit = 4,
        /// <summary>Host → all: wave status. a = wave, b = enemies left, c = team score, f = 1 between waves.</summary>
        Wave = 5,
    }

    /// <summary>One small co-op message (kept flat so the Photon adapter can send it as object[]).</summary>
    [Serializable]
    public struct CoopMsg
    {
        public CoopKind kind;
        public int a, b, c;
        public Vector3 pos, dir;
        public float f;
    }

    /// <summary>
    /// Optional co-op side channel. A transport that implements it can run TEAM vs SPIKES (host-run bots
    /// mirrored to every headset). Kept separate from <see cref="IPvpTransport"/> so existing transports
    /// and test doubles don't change.
    /// </summary>
    public interface IPvpCoopChannel
    {
        void SendCoop(CoopMsg msg);
        event Action<CoopMsg> OnCoop;
    }

    /// <summary>Pure co-op rules (team vs Spike waves).</summary>
    public static class CoopRules
    {
        /// <summary>HitMsg.attackerId used when a Spike bolt hits a player: never a real seat, never scored.</summary>
        public const int SpikeAttacker = 99;

        /// <summary>Spikes in wave w for a room of n humans: more players, more Spikes; capped at 3 (Quest perf:
        /// every Spike is a skinned 13k-triangle body on every headset).</summary>
        public static int WaveSpikes(int wave, int humans)
        {
            int n = 1 + (wave - 1) / 2 + (humans >= 3 ? 1 : 0);
            return n < 1 ? 1 : (n > 3 ? 3 : n);
        }

        /// <summary>Spike pose names in the order of their wire codes.</summary>
        public static readonly string[] Poses =
            { "Idle", "Walk", "Run", "AimAnticipation", "Discharge", "Settle", "Hit", "Stun", "Defeat", "Alert", "Turn" };

        public static int PoseCode(string pose)
        {
            int i = Array.IndexOf(Poses, pose);
            return i < 0 ? 0 : i;
        }

        public static string PoseName(int code) => code >= 0 && code < Poses.Length ? Poses[code] : "Idle";
    }
}
