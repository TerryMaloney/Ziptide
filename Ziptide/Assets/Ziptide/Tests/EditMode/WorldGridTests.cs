using System;
using System.Collections.Generic;
using System.IO;
using NUnit.Framework;
using UnityEngine;

namespace Ziptide.WorldForge.Tests
{
    public sealed class WorldGridTests
    {
        private static readonly Vector3Int Ground = Vector3Int.zero;
        private static readonly Vector3Int Up = Vector3Int.up;
        private static readonly Vector3Int East = Vector3Int.right;
        private WorldGridManager grid;
        private ModularPieceConfig piece;

        private static T Read<T>() where T : Blueprint
        {
            string path = Path.Combine(Application.dataPath, "Ziptide", "ForgeExamples", "Schemas", typeof(T).Name + ".json");
            var data = JsonUtility.FromJson<T>(File.ReadAllText(path));
            data.Validate();
            return data;
        }

        [SetUp]
        public void Reset()
        {
            grid = new WorldGridManager();
            piece = Read<ModularPieceConfig>();
        }

        private void Place(Vector3Int p) => Assert.IsTrue(grid.TryPlace(p, piece), p.ToString());

        [Test]
        public void SamplePadsAreValidButConflictingElevationsFail()
        {
            var world = Read<WorldBiomeConfig>();
            Assert.AreEqual(731942, world.worldSeed);
            world.buildZones[1].gridX = 0;
            world.buildZones[1].gridZ = 0;
            Assert.Throws<ArgumentException>(world.Validate);
        }

        [Test]
        public void HardpointNamesAreUniqueAndCaseSensitive()
        {
            var entity = Read<ModularEntityConfig>();
            Assert.AreEqual("socket_limb_R", entity.hardpoints[3].socket);
            entity.hardpoints[1].socket = entity.hardpoints[0].socket;
            Assert.Throws<ArgumentException>(entity.Validate);
        }

        [Test]
        public void BadBlueprintCannotPartiallyPlace()
        {
            piece.socketTags = new[] { "Top", "top" };
            Assert.Throws<ArgumentException>(() => grid.TryPlace(Ground, piece));
            piece.socketTags = new[] { "Top", "Top" };
            Assert.Throws<ArgumentException>(piece.Validate);
            piece.socketTags = Array.Empty<string>();
            piece.gridSize.x = int.MaxValue;
            Assert.Throws<ArgumentException>(piece.Validate);
            Assert.AreEqual(0, grid.OccupiedCount);
        }

        [Test]
        public void SnappingUsesFloorAcrossZero()
        {
            var p = new Vector3Int(-1, 0, 1);
            Assert.AreEqual(p, WorldGridManager.WorldToCell(new Vector3(-.001f, 2.999f, 3)));
            Assert.AreEqual(p, WorldGridManager.WorldToCell(WorldGridManager.CellCenter(p)));
        }

        [Test]
        public void AnchorsMustBePhysicalAndGroundCanBeElevated()
        {
            piece.isFoundation = true;
            Assert.IsFalse(grid.TryPlace(Up, piece));
            grid = new WorldGridManager(p => p.y == 5, p => p == Up);
            Assert.IsFalse(grid.TryPlace(Ground, piece));
            piece.isFoundation = false;
            Assert.IsFalse(grid.CanPlace(Up, piece));
            Place(5 * Up);
            piece.isFoundation = true;
            Place(Up);
            Assert.AreEqual(2, grid.PieceCount);
        }

        [Test]
        public void SocketsMustMatchAndConfigEditsDoNotChangePlacedPieces()
        {
            piece.socketTags = new[] { "Top" };
            Place(Ground);
            Assert.IsFalse(grid.TryPlace(Up, piece));
            piece.socketTags = new[] { "Bottom" };
            Assert.IsTrue(grid.CanPlace(Up, piece));
            Assert.AreEqual(1, grid.OccupiedCount);
            Place(Up);
            Assert.IsFalse(grid.TryPlace(East, piece));
        }

        [Test]
        public void BridgeSurvivesLossOfEitherSupportUntilLastRootFalls()
        {
            Place(Ground);
            Place(2 * East);
            Place(Up);
            Place(Up + East);
            Place(Up + 2 * East);
            var sizes = new List<int>();
            grid.Collapsed += island => sizes.Add(island.Count);
            Assert.IsTrue(grid.TryRemove(Ground));
            Assert.IsEmpty(sizes);
            Assert.AreEqual(4, grid.PieceCount);
            Assert.IsTrue(grid.TryRemove(2 * East));
            CollectionAssert.AreEqual(new[] { 3 }, sizes);
            Assert.AreEqual(0, grid.OccupiedCount);
            Assert.IsFalse(grid.TryRemove(Up));
        }

        [Test]
        public void DistinctIslandsNotifyOnlyAfterAllAreRemoved()
        {
            Place(Ground);
            Place(Up);
            Place(Up - East);
            Place(Up + East);
            Place(Up + 2 * East);
            var sizes = new List<int>();
            grid.Collapsed += island =>
            {
                Assert.AreEqual(1, grid.PieceCount);
                Assert.Throws<InvalidOperationException>(() => grid.TryRemove(Ground));
                sizes.Add(island.Count);
            };
            grid.TryRemove(Up);
            CollectionAssert.AreEquivalent(new[] { 1, 2 }, sizes);
            Assert.IsTrue(grid.TryRemove(Ground));
        }

        [Test]
        public void MultiCellFootprintIsAtomicAndCanUseAnyBottomContact()
        {
            grid = new WorldGridManager(p => p == East);
            Place(East);
            piece.gridSize.x = 2;
            Assert.IsFalse(grid.TryPlace(Ground, piece));
            Assert.IsFalse(grid.TryGet(Ground, out _));
            grid.TryRemove(East);
            Place(Ground);
            Place(Up);
            Assert.AreEqual(4, grid.OccupiedCount);
            Assert.IsTrue(grid.TryGet(East, out var deck));
            Assert.AreEqual(Ground, deck.Origin);
            int count = 0;
            grid.Collapsed += island => count += island.Count;
            grid.TryRemove(East);
            Assert.AreEqual(1, count);
            Assert.AreEqual(0, grid.OccupiedCount);
        }

        [Test]
        public void UnsupportedCycleCannotSupportItself()
        {
            Place(Ground);
            Place(Up);
            Place(Up + East);
            Place(Up + Vector3Int.forward);
            Place(Up + East + Vector3Int.forward);
            grid.TryRemove(Ground);
            Assert.AreEqual(0, grid.PieceCount);
        }
    }
}
