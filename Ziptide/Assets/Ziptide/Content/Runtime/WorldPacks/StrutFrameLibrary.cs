using System.Collections.Generic;
using UnityEngine;
using Ziptide.Core;

namespace Ziptide.Content
{
    /// <summary>One authored strut brace: where its hubs sit, which gaps take a strut, and the rack.</summary>
    public sealed class StrutFrameSpec
    {
        public string FrameId;
        /// <summary>The repairable machine whose repair waits for this brace.</summary>
        public string GatesMachineId;
        /// <summary>Hub ids with positions in the gated machine's local space (metres).</summary>
        public List<KeyValuePair<string, Vector3>> Hubs = new List<KeyValuePair<string, Vector3>>();
        public List<StrutEdge> Edges = new List<StrutEdge>();
        /// <summary>Rack centre in the machine's local space; struts lie on it side by side.</summary>
        public Vector3 RackOffset;
        /// <summary>The struts on the rack, by length (metres). Extra lengths are decoys that fit nothing.</summary>
        public List<float> RackLengths = new List<float>();

        /// <summary>A fresh graph for this frame, hubs in machine-local space.</summary>
        public StrutGraph BuildGraph()
        {
            var hubs = new List<StrutHub>(Hubs.Count);
            foreach (var h in Hubs) hubs.Add(new StrutHub(h.Key, h.Value.x, h.Value.y, h.Value.z));
            return new StrutGraph(FrameId, hubs, Edges);
        }
    }

    /// <summary>
    /// PORTAL SLICE step 3 — the authored strut braces, keyed by the machine they gate. Kept as code
    /// data (the WorldJobLibrary / RillLineAuthor idiom) so the slice adds no pack field, asset or
    /// scene edit; JobDirector asks for a brace as it materializes each machine. A later pass can
    /// move frames into WorldSpec once the verb has proven itself on the headset.
    /// </summary>
    public static class StrutFrameLibrary
    {
        public const string W000CouplerFrameId = "w000_coupler_mount";

        /// <summary>The brace gating this machine's repair, or null when its repair is ungated.</summary>
        public static StrutFrameSpec ForMachine(string machineId)
        {
            switch (machineId)
            {
                case "gate_coupler": return W000CouplerMount();
                default: return null;
            }
        }

        // The cracked coupler mount on the W000 berth: a 3-4-5 triangle on the machine's right flank,
        // facing the player's approach (−z). Hubs sit about 0.75 m and 1.35 m above the deck, in reach
        // standing or seated. Three struts brace it (0.6, 0.8, 1.0 m); the 1.2 m bar is a decoy that
        // teaches the length rule by bouncing back to the rack.
        private static StrutFrameSpec W000CouplerMount()
        {
            var spec = new StrutFrameSpec
            {
                FrameId = W000CouplerFrameId,
                GatesMachineId = "gate_coupler",
                RackOffset = new Vector3(1.25f, 0f, -0.95f),
            };
            spec.Hubs.Add(new KeyValuePair<string, Vector3>("hub_low_in", new Vector3(0.75f, 0.65f, -0.25f)));
            spec.Hubs.Add(new KeyValuePair<string, Vector3>("hub_low_out", new Vector3(1.55f, 0.65f, -0.25f)));
            spec.Hubs.Add(new KeyValuePair<string, Vector3>("hub_top", new Vector3(0.75f, 1.25f, -0.25f)));
            spec.Edges.Add(new StrutEdge("hub_low_in", "hub_low_out")); // 0.8 m, the deck tie
            spec.Edges.Add(new StrutEdge("hub_low_in", "hub_top"));     // 0.6 m, the upright
            spec.Edges.Add(new StrutEdge("hub_low_out", "hub_top"));    // 1.0 m, the diagonal brace
            spec.RackLengths.Add(0.6f);
            spec.RackLengths.Add(0.8f);
            spec.RackLengths.Add(1.0f);
            spec.RackLengths.Add(1.2f);
            return spec;
        }
    }
}
