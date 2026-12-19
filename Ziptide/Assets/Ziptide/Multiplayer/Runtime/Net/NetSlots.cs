using System.Collections.Generic;

namespace Ziptide.Multiplayer
{
    /// <summary>
    /// Seats for an online room (family play: up to <see cref="MaxSeats"/> headsets). Pure, so the
    /// claim/conflict rules and the seat ↔ local-index mapping are EditMode-testable.
    ///
    /// Seats are network identities (shown to players as P1..P4). Locally every headset is still
    /// combatant index 0 — every weapon reports its firer as 0 and filters "not me" with index != 0 —
    /// so remote seats map onto local indices 1..3 and the mapping is applied only at the network edge.
    /// </summary>
    public static class NetSlots
    {
        public const int MaxSeats = 4;

        /// <summary>The lowest seat no OTHER actor has claimed. -1 when the room is full.</summary>
        public static int Pick(IReadOnlyDictionary<int, int> claimsByActor, int myActor)
        {
            for (int seat = 0; seat < MaxSeats; seat++)
            {
                bool taken = false;
                foreach (var kv in claimsByActor)
                    if (kv.Key != myActor && kv.Value == seat) { taken = true; break; }
                if (!taken) return seat;
            }
            return -1;
        }

        /// <summary>Two headsets joined at once and claimed the same seat: the LATER actor (higher
        /// actor number) gives way and picks again. Deterministic on every client.</summary>
        public static bool MustRepick(IReadOnlyDictionary<int, int> claimsByActor, int myActor, int mySeat)
        {
            if (mySeat < 0) return true;
            foreach (var kv in claimsByActor)
                if (kv.Key != myActor && kv.Value == mySeat && kv.Key < myActor) return true;
            return false;
        }

        /// <summary>Local combatant index for a network seat: me = 0, the others fill 1..3 in seat order.</summary>
        public static int LocalIndexOf(int seat, int mySeat)
        {
            if (seat < 0 || mySeat < 0) return -1;
            if (seat == mySeat) return 0;
            return seat < mySeat ? seat + 1 : seat;
        }

        /// <summary>Inverse of <see cref="LocalIndexOf"/>.</summary>
        public static int SeatOf(int localIndex, int mySeat)
        {
            if (localIndex < 0 || mySeat < 0) return -1;
            if (localIndex == 0) return mySeat;
            return localIndex <= mySeat ? localIndex - 1 : localIndex;
        }

        /// <summary>"P1".."P4" — what kids see on nameplates and the scoreboard.</summary>
        public static string Label(int seat) => seat >= 0 ? "P" + (seat + 1) : "P?";

        /// <summary>Distinct, colour-blind-friendly seat colours (teal, amber, green, magenta) as RGB.</summary>
        public static readonly float[][] SeatRgb =
        {
            new[] { 0.30f, 0.80f, 0.95f },
            new[] { 0.95f, 0.55f, 0.20f },
            new[] { 0.45f, 0.90f, 0.35f },
            new[] { 0.90f, 0.35f, 0.85f },
        };

        /// <summary>Sorted seats from a claims map (ignores unclaimed -1 and out-of-range seats).</summary>
        public static List<int> Roster(IReadOnlyDictionary<int, int> claimsByActor)
        {
            var seats = new List<int>();
            foreach (var kv in claimsByActor)
                if (kv.Value >= 0 && kv.Value < MaxSeats && !seats.Contains(kv.Value)) seats.Add(kv.Value);
            seats.Sort();
            return seats;
        }
    }
}
