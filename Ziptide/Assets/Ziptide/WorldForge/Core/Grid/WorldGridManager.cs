using System;
using System.Collections.Generic;
using UnityEngine;

namespace Ziptide.WorldForge
{
    internal static class SocketFaces
    {
        // Opposing faces are adjacent pairs: i ^ 1.
        internal static readonly Vector3Int[] Steps = {
            Vector3Int.forward, Vector3Int.back, Vector3Int.right,
            Vector3Int.left, Vector3Int.up, Vector3Int.down
        };
        private static readonly string[] Names = { "North", "South", "East", "West", "Top", "Bottom" };

        internal static int Parse(string[] tags)
        {
            if (tags == null) throw new ArgumentException("Missing socketTags.");
            int mask = 0;
            foreach (var tag in tags)
            {
                int i = Array.IndexOf(Names, tag);
                if (i < 0 || (mask & (1 << i)) != 0) throw new ArgumentException("Invalid or repeated socket: " + tag);
                mask |= 1 << i;
            }
            return mask;
        }
    }

    /// <summary>Immutable piece snapshot shared by every occupied voxel. Origin is the minimum corner index.</summary>
    public sealed class GridCell
    {
        public Vector3Int Origin { get; }
        public Vector3Int Size { get; }
        public string PieceId { get; }
        public bool Anchored { get; }
        public bool IsClimbable { get; }
        public int MaxHealth { get; }
        internal int Faces { get; }

        internal GridCell(Vector3Int origin, ModularPieceConfig piece, bool anchored)
        {
            Origin = origin;
            Size = new Vector3Int(piece.gridSize.x, piece.gridSize.y, piece.gridSize.z);
            PieceId = piece.pieceId;
            Anchored = anchored;
            IsClimbable = piece.isClimbable;
            MaxHealth = piece.maxHealth;
            Faces = SocketFaces.Parse(piece.socketTags);
        }
    }

    /// <summary>Shared placement rules for authored structures and player builds. Single simulation thread.</summary>
    public sealed class WorldGridManager
    {
        public const float CellSize = 3f;
        private readonly Dictionary<Vector3Int, GridCell> cells = new Dictionary<Vector3Int, GridCell>();
        private readonly List<GridCell> pieces = new List<GridCell>();
        private readonly HashSet<GridCell> reached = new HashSet<GridCell>();
        private readonly Queue<GridCell> frontier = new Queue<GridCell>();
        private readonly Func<Vector3Int, bool> terrainContact;
        private readonly Func<Vector3Int, bool> foundationAnchor;
        private bool dispatching;

        /// <summary>Ground defaults to Y=0. Extra anchors accept only foundation pieces. Callbacks must be pure.</summary>
        public WorldGridManager(Func<Vector3Int, bool> terrainContact = null, Func<Vector3Int, bool> foundationAnchor = null)
        {
            this.terrainContact = terrainContact ?? (p => p.y == 0);
            this.foundationAnchor = foundationAnchor;
        }

        public int PieceCount => pieces.Count;
        public int OccupiedCount => cells.Count;

        /// <summary>One notification per disconnected island after removal, excluding the deliberately removed piece.</summary>
        public event Action<IReadOnlyList<GridCell>> Collapsed;

        /// <summary>Half-open cells: -0.01 metres lies in cell -1, and 3 metres lies in cell 1.</summary>
        public static Vector3Int WorldToCell(Vector3 metres) => Vector3Int.FloorToInt(metres / CellSize);

        /// <summary>Centre of a single voxel. Building pads are located at the bottom of the cell.</summary>
        public static Vector3 CellCenter(Vector3Int index) => ((Vector3)index + Vector3.one * .5f) * CellSize;

        public bool TryGet(Vector3Int index, out GridCell cell) => cells.TryGetValue(index, out cell);

        /// <summary>Dry run. Invalid authoring data throws; blocked or unsupported positions return false.</summary>
        public bool CanPlace(Vector3Int origin, ModularPieceConfig piece) => Prepare(origin, piece) != null;

        /// <summary>Place the entire footprint or nothing. Existing pieces must expose reciprocal touching faces.</summary>
        public bool TryPlace(Vector3Int origin, ModularPieceConfig piece)
        {
            if (dispatching) throw new InvalidOperationException("Defer edits until collapse delivery completes.");
            var cell = Prepare(origin, piece);
            if (cell == null) return false;
            foreach (var pos in Voxels(cell)) cells.Add(pos, cell);
            pieces.Add(cell);
            return true;
        }

        private GridCell Prepare(Vector3Int origin, ModularPieceConfig piece)
        {
            if (piece == null) throw new ArgumentNullException(nameof(piece));
            piece.Validate();
            // Leave one cell at either limit so neighbour arithmetic cannot wrap.
            var s = piece.gridSize;
            if (origin.x == int.MinValue || origin.y == int.MinValue || origin.z == int.MinValue ||
                origin.x > int.MaxValue-s.x || origin.y > int.MaxValue-s.y || origin.z > int.MaxValue-s.z) return null;
            bool anchored = false;
            for (int x = 0; x < s.x && !anchored; x++)
                for (int z = 0; z < s.z && !anchored; z++)
                {
                    var bottom = origin + new Vector3Int(x, 0, z);
                    anchored = terrainContact(bottom) ||
                        (piece.isFoundation && foundationAnchor != null && foundationAnchor(bottom));
                }
            var cell = new GridCell(origin, piece, anchored);
            bool supported = anchored;
            foreach (var pos in Voxels(cell))
            {
                if (cells.ContainsKey(pos)) return null;
                for (int i = 0; i < 6; i++)
                {
                    if (!cells.TryGetValue(pos + SocketFaces.Steps[i], out var other)) continue;
                    if (!Connects(cell, other, i)) return null;
                    supported = true;
                }
            }
            return supported ? cell : null;
        }

        private static bool Connects(GridCell a, GridCell b, int i) =>
            (a.Faces & (1 << i)) != 0 && (b.Faces & (1 << (i ^ 1))) != 0;

        private static IEnumerable<Vector3Int> Voxels(GridCell piece)
        {
            for (int x = 0; x < piece.Size.x; x++)
                for (int y = 0; y < piece.Size.y; y++)
                    for (int z = 0; z < piece.Size.z; z++)
                        yield return piece.Origin + new Vector3Int(x, y, z);
        }

        private void Visit(GridCell cell)
        {
            if (reached.Add(cell)) frontier.Enqueue(cell);
        }

        // Traverse each piece once, regardless of the number of touching voxels.
        private void Flood(List<GridCell> island)
        {
            while (frontier.Count != 0)
            {
                var cell = frontier.Dequeue();
                island?.Add(cell);
                foreach (var pos in Voxels(cell))
                    for (int i = 0; i < 6; i++)
                        if (cells.TryGetValue(pos + SocketFaces.Steps[i], out var next) &&
                            next != cell && Connects(cell, next, i)) Visit(next);
            }
        }

        private void Release(GridCell cell)
        {
            foreach (var pos in Voxels(cell)) cells.Remove(pos);
        }

        /// <summary>Remove by any occupied voxel. Multi-source BFS preserves every alternate support path.</summary>
        public bool TryRemove(Vector3Int index)
        {
            if (dispatching) throw new InvalidOperationException("Defer edits until collapse delivery completes.");
            if (!cells.TryGetValue(index, out var removed)) return false;
            Release(removed);
            pieces.Remove(removed);
            reached.Clear();
            foreach (var cell in pieces) if (cell.Anchored) Visit(cell);
            Flood(null);
            if (reached.Count == pieces.Count) return true;

            var islands = new List<List<GridCell>>();
            foreach (var cell in pieces)
            {
                if (reached.Contains(cell)) continue;
                var island = new List<GridCell>();
                Visit(cell);
                Flood(island);
                islands.Add(island);
            }
            foreach (var island in islands)
                foreach (var cell in island) Release(cell);
            pieces.RemoveAll(cell => !cells.ContainsKey(cell.Origin));
            reached.Clear();
            dispatching = true;
            try
            {
                foreach (var island in islands) Collapsed?.Invoke(island.AsReadOnly());
            }
            finally { dispatching = false; }
            return true;
        }
    }
}
