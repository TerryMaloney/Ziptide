using System;
using System.Collections.Generic;

namespace Ziptide.Core.Verification
{
    /// <summary>
    /// A level's route as a graph the verifier can search exhaustively: places (nodes), the ways
    /// between them (edges, optionally one-way, optionally locked behind a key), pickups that grant
    /// keys, locks that eat keys and stay open once paid, goals, and optional branches that must lead
    /// back to their hub. Fill it from a PlayMode scene probe, a world pack, or a route card; the
    /// analyzer does not care where it came from, and the evidence record says which.
    /// </summary>
    public sealed class RouteGraph
    {
        internal readonly List<string> Nodes = new List<string>();
        internal readonly Dictionary<string, int> NodeIndex = new Dictionary<string, int>(StringComparer.Ordinal);
        internal readonly HashSet<int> Goals = new HashSet<int>();
        internal readonly List<RouteEdge> Edges = new List<RouteEdge>();
        internal readonly List<RoutePickup> Pickups = new List<RoutePickup>();
        internal readonly List<RouteBranch> Branches = new List<RouteBranch>();
        internal readonly List<string> Keys = new List<string>();

        public string Start { get; private set; }
        public int NodeCount => Nodes.Count;
        public int EdgeCount => Edges.Count;
        public int PickupCount => Pickups.Count;

        public RouteGraph Node(string id, bool goal = false)
        {
            int index = IndexOf(id, true);
            if (goal) Goals.Add(index);
            return this;
        }

        public RouteGraph StartAt(string id)
        {
            IndexOf(id, true);
            Start = id;
            return this;
        }

        /// <summary>A way from <paramref name="from"/> to <paramref name="to"/>. Two-way unless
        /// <paramref name="oneWay"/>. A <paramref name="requiresKey"/> edge needs that many of the key held;
        /// with <paramref name="consumes"/> the keys are spent the first time and the edge stays open.</summary>
        public RouteGraph Edge(string from, string to, bool oneWay = false, string requiresKey = null,
            int keyCount = 1, bool consumes = false, string label = null)
        {
            int key = -1;
            if (!string.IsNullOrEmpty(requiresKey)) key = KeyIndex(requiresKey);
            if (key >= 0 && keyCount < 1) throw new ArgumentException("keyCount must be at least 1");
            if (consumes && key < 0) throw new ArgumentException("a consuming edge needs a key");
            Edges.Add(new RouteEdge
            {
                From = IndexOf(from, true), To = IndexOf(to, true), OneWay = oneWay, Key = key,
                KeyCount = key >= 0 ? keyCount : 0, Consumes = consumes, Label = label ?? (from + "->" + to),
            });
            return this;
        }

        /// <summary>A one-time pickup at <paramref name="node"/> that grants one of <paramref name="key"/>.</summary>
        public RouteGraph Pickup(string node, string key, string label = null)
        {
            Pickups.Add(new RoutePickup { Node = IndexOf(node, true), Key = KeyIndex(key), Label = label ?? (key + "@" + node) });
            return this;
        }

        /// <summary>An optional branch: every state inside <paramref name="branchNodes"/> must still be
        /// able to reach <paramref name="hub"/>.</summary>
        public RouteGraph Branch(string branchId, string hub, params string[] branchNodes)
        {
            var b = new RouteBranch { Id = branchId, Hub = IndexOf(hub, true) };
            if (branchNodes != null)
                foreach (string n in branchNodes) b.Nodes.Add(IndexOf(n, true));
            Branches.Add(b);
            return this;
        }

        internal int IndexOf(string id, bool create)
        {
            if (string.IsNullOrWhiteSpace(id)) throw new ArgumentException("node id is required");
            if (NodeIndex.TryGetValue(id, out int index)) return index;
            if (!create) return -1;
            index = Nodes.Count;
            Nodes.Add(id);
            NodeIndex[id] = index;
            return index;
        }

        private int KeyIndex(string key)
        {
            if (string.IsNullOrWhiteSpace(key)) throw new ArgumentException("key id is required");
            int i = Keys.IndexOf(key);
            if (i >= 0) return i;
            Keys.Add(key);
            return Keys.Count - 1;
        }
    }

    internal struct RouteEdge
    {
        public int From, To, Key, KeyCount;
        public bool OneWay, Consumes;
        public string Label;
    }

    internal struct RoutePickup
    {
        public int Node, Key;
        public string Label;
    }

    internal sealed class RouteBranch
    {
        public string Id;
        public int Hub;
        public readonly List<int> Nodes = new List<int>();
    }

    /// <summary>What an exhaustive search of a <see cref="RouteGraph"/> found.</summary>
    public sealed class RouteAnalysis
    {
        public bool Valid;
        public string InvalidReason = "";
        /// <summary>True when the state cap was hit: every number below is then a lower bound and the
        /// measurement must be reported incomplete.</summary>
        public bool Truncated;
        public int ReachableStates;
        public bool GoalReachable;
        /// <summary>Reachable states from which no goal can be reached any more.</summary>
        public int SoftlockStates;
        /// <summary>Reachable states inside an optional branch that cannot get back to its hub.</summary>
        public int BranchStatesWithoutReturn;
        public int UnreachableNodes;
        public readonly List<string> SoftlockExamples = new List<string>();
        public readonly List<string> BranchExamples = new List<string>();
        public readonly List<string> UnreachableNodeIds = new List<string>();
    }

    /// <summary>
    /// Breadth-first search over (place, pickups taken, locks opened). Deterministic: the graph's
    /// insertion order fixes the visiting order, so the same graph always gives the same answer and
    /// the same examples.
    /// </summary>
    public static class RouteSoftlockAnalyzer
    {
        public const int DefaultMaxStates = 200000;
        public const int MaxExamples = 8;

        private struct State : IEquatable<State>
        {
            public int Node;
            public ulong Taken;
            public ulong Opened;

            public bool Equals(State other) => Node == other.Node && Taken == other.Taken && Opened == other.Opened;
            public override bool Equals(object obj) => obj is State s && Equals(s);
            public override int GetHashCode()
            {
                unchecked
                {
                    int h = Node * 397;
                    h ^= Taken.GetHashCode() * 31;
                    h ^= Opened.GetHashCode() * 17;
                    return h;
                }
            }
        }

        public static RouteAnalysis Analyze(RouteGraph graph, int maxStates = DefaultMaxStates)
        {
            var result = new RouteAnalysis();
            if (graph == null) { result.InvalidReason = "no graph"; return result; }
            if (string.IsNullOrEmpty(graph.Start)) { result.InvalidReason = "no start node"; return result; }
            if (graph.Goals.Count == 0) { result.InvalidReason = "no goal node"; return result; }
            if (graph.Pickups.Count > 64) { result.InvalidReason = "more than 64 pickups"; return result; }
            int consuming = 0;
            foreach (var e in graph.Edges) if (e.Consumes) consuming++;
            if (consuming > 64) { result.InvalidReason = "more than 64 consuming locks"; return result; }
            result.Valid = true;

            // Bit position of each consuming edge.
            var lockBit = new int[graph.Edges.Count];
            int bit = 0;
            for (int i = 0; i < graph.Edges.Count; i++) lockBit[i] = graph.Edges[i].Consumes ? bit++ : -1;

            var states = new List<State>();
            var index = new Dictionary<State, int>();
            var successors = new List<List<int>>();
            var queue = new Queue<int>();

            int Visit(State s)
            {
                if (index.TryGetValue(s, out int existing)) return existing;
                if (states.Count >= maxStates) { result.Truncated = true; return -1; }
                int id = states.Count;
                states.Add(s);
                successors.Add(new List<int>());
                index[s] = id;
                queue.Enqueue(id);
                return id;
            }

            Visit(new State { Node = graph.NodeIndex[graph.Start] });
            while (queue.Count > 0)
            {
                int current = queue.Dequeue();
                State s = states[current];

                for (int p = 0; p < graph.Pickups.Count; p++)
                {
                    ulong mask = 1UL << p;
                    if (graph.Pickups[p].Node != s.Node || (s.Taken & mask) != 0) continue;
                    Link(current, Visit(new State { Node = s.Node, Taken = s.Taken | mask, Opened = s.Opened }));
                }

                for (int i = 0; i < graph.Edges.Count; i++)
                {
                    RouteEdge e = graph.Edges[i];
                    bool forward = e.From == s.Node;
                    bool backward = !e.OneWay && e.To == s.Node;
                    if (!forward && !backward) continue;
                    ulong opened = s.Opened;
                    if (e.Key >= 0)
                    {
                        bool alreadyOpen = e.Consumes && (opened & (1UL << lockBit[i])) != 0;
                        if (!alreadyOpen)
                        {
                            if (Held(graph, s.Taken, opened, lockBit, e.Key) < e.KeyCount) continue;
                            if (e.Consumes) opened |= 1UL << lockBit[i];
                        }
                    }
                    if (forward) Link(current, Visit(new State { Node = e.To, Taken = s.Taken, Opened = opened }));
                    if (backward) Link(current, Visit(new State { Node = e.From, Taken = s.Taken, Opened = opened }));
                }
            }

            void Link(int from, int to)
            {
                if (to < 0) return;
                List<int> list = successors[from];
                if (!list.Contains(to)) list.Add(to);
            }

            result.ReachableStates = states.Count;

            // Which states can still reach a goal: backwards flood over the recorded transitions.
            var predecessors = new List<List<int>>(states.Count);
            for (int i = 0; i < states.Count; i++) predecessors.Add(new List<int>());
            for (int i = 0; i < states.Count; i++)
                foreach (int to in successors[i]) predecessors[to].Add(i);

            bool[] canFinish = BackFlood(states.Count, predecessors, i => graph.Goals.Contains(states[i].Node));
            result.GoalReachable = false;
            for (int i = 0; i < states.Count; i++)
            {
                if (graph.Goals.Contains(states[i].Node)) result.GoalReachable = true;
                if (canFinish[i]) continue;
                result.SoftlockStates++;
                if (result.SoftlockExamples.Count < MaxExamples)
                    result.SoftlockExamples.Add(Describe(graph, states[i]));
            }

            foreach (RouteBranch branch in graph.Branches)
            {
                RouteBranch b = branch;
                bool[] canReturn = BackFlood(states.Count, predecessors, i => states[i].Node == b.Hub);
                for (int i = 0; i < states.Count; i++)
                {
                    if (!b.Nodes.Contains(states[i].Node) || canReturn[i]) continue;
                    result.BranchStatesWithoutReturn++;
                    if (result.BranchExamples.Count < MaxExamples)
                        result.BranchExamples.Add(b.Id + ": " + Describe(graph, states[i]));
                }
            }

            var seenNodes = new bool[graph.NodeCount];
            foreach (State s in states) seenNodes[s.Node] = true;
            for (int n = 0; n < graph.NodeCount; n++)
            {
                if (seenNodes[n]) continue;
                result.UnreachableNodes++;
                result.UnreachableNodeIds.Add(graph.Nodes[n]);
            }
            return result;
        }

        private static int Held(RouteGraph graph, ulong taken, ulong opened, int[] lockBit, int key)
        {
            int held = 0;
            for (int p = 0; p < graph.Pickups.Count; p++)
                if ((taken & (1UL << p)) != 0 && graph.Pickups[p].Key == key) held++;
            for (int i = 0; i < graph.Edges.Count; i++)
                if (lockBit[i] >= 0 && (opened & (1UL << lockBit[i])) != 0 && graph.Edges[i].Key == key)
                    held -= graph.Edges[i].KeyCount;
            return held;
        }

        private static bool[] BackFlood(int count, List<List<int>> predecessors, Func<int, bool> isTarget)
        {
            var marked = new bool[count];
            var queue = new Queue<int>();
            for (int i = 0; i < count; i++)
                if (isTarget(i)) { marked[i] = true; queue.Enqueue(i); }
            while (queue.Count > 0)
            {
                int cur = queue.Dequeue();
                foreach (int prev in predecessors[cur])
                {
                    if (marked[prev]) continue;
                    marked[prev] = true;
                    queue.Enqueue(prev);
                }
            }
            return marked;
        }

        private static string Describe(RouteGraph graph, State s)
        {
            var taken = new List<string>();
            for (int p = 0; p < graph.Pickups.Count; p++)
                if ((s.Taken & (1UL << p)) != 0) taken.Add(graph.Pickups[p].Label);
            var opened = new List<string>();
            int bit = 0;
            for (int i = 0; i < graph.Edges.Count; i++)
            {
                if (!graph.Edges[i].Consumes) continue;
                if ((s.Opened & (1UL << bit)) != 0) opened.Add(graph.Edges[i].Label);
                bit++;
            }
            return "at " + graph.Nodes[s.Node]
                + " taken=[" + string.Join(",", taken.ToArray()) + "]"
                + " opened=[" + string.Join(",", opened.ToArray()) + "]";
        }
    }
}
