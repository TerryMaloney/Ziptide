# 08 · Quest 3S cost hypotheses

**Nothing here was measured on a Quest.** Numbers labelled [DEMO] are hardware-independent counts from the
prototype or CPython timings on a cloud server. Numbers labelled [HYP] are hypotheses to measure. Capture rules
from PR #133 apply: disable the USB charging boost before tethered captures and take GPU time from OVR Metrics or
Perfetto, not Unity's frame timing in XR (#133 Z21, Z31, Z32).

| Item | Count from the prototype | Hypothesis on Quest 3S | How to measure |
|---|---|---|---|
| Far-tier simulation per world per simulated day | median 42, max 76 rule evaluations [DEMO] | well under 0.1 ms of CPU per day simulated in C# with no allocation [HYP] | EditMode benchmark of the C# port, then on-device timing with the profiler during a travel fade |
| Catch-up after a 400-day absence | median about 2,900 evaluations (macro steps) [DEMO] | under 1 ms, run during the travel fade, zero frames dropped [HYP] | OVR Metrics frame times across 20 travels with long absences |
| Python timing for reference | median about 7 ms for 430 simulated days; 0.2 s generate + validate + repair per world (CPython, server) [DEMO] | not predictive of C# on Quest | — |
| Memory per world state | 2–5 settlements × (6 numbers + stock map + 8-entry memory) + 64-event ring [DEMO] | a few KB per world; about 80 worlds well under 1 MB [HYP] | serialized save size per world |
| Save size | seed + spec hash + deltas + sim state, no generated geometry [DEMO] | under 10 KB per visited world [HYP] | write all 80 states and measure |
| Generation at runtime | not needed: worlds are authored scenes; the factory runs offline in the Forge | zero runtime cost [INF] | — |
| Ambient agents near the player | 7 per world median in the prototype [DEMO] | follow PR #137's ambient-life budgets; agents exist only in the near tier [INF] | #137 capture plan |
| Visible state changes (three prosperity bands) | 3 states per kit | same draw calls as one state if done by toggling baked variants; no extra realtime lights [HYP] | GPU ms and draw calls per band in a capture (#132 MP-1) |

**Risks:** C# GC allocations in a naive port (pre-allocate arrays, no LINQ in the step), float vs double drift
between Python and C# in the economy (the RNG is integer-only and portable; the economy uses doubles in Python —
use `double` in C# and test against `results/batch_100.json` sim outputs), and catch-up running on the main thread
during a frame (run it inside the existing travel sequence).
