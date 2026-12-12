using System;
using System.IO;
using NUnit.Framework;
using Unity.Collections;
using UnityEngine;

namespace Ziptide.WorldForge.Tests
{
    public sealed class WorldTerrainTests
    {
        private WorldBiomeConfig config;
        [SetUp]
        public void Load() => config = JsonUtility.FromJson<WorldBiomeConfig>(
            File.ReadAllText(Path.Combine(Application.dataPath,"Ziptide/ForgeExamples/Schemas/WorldBiomeConfig.json")));

        [Test]
        public void NeighboursAgreeAcrossNegativeCoordinatesAndSchedulingOrder()
        {
            using var terrain = new TerrainChunks(config);
            using var a = new NativeArray<float>(289, Allocator.TempJob);
            using var b = new NativeArray<float>(289, Allocator.TempJob);
            using var c = new NativeArray<float>(289, Allocator.TempJob);
            var right = terrain.Schedule(0,-2,16,1.3f,b);
            var below = terrain.Schedule(-1,-3,16,1.3f,c);
            var left = terrain.Schedule(-1,-2,16,1.3f,a);
            left.Complete(); below.Complete(); right.Complete();
            for (int i=0; i<17; i++)
            {
                Assert.AreEqual(a[i*17+16],b[i*17]);
                Assert.AreEqual(c[272+i],a[i]);
            }
            terrain.Schedule(-1,-2,16,1.3f,c).Complete();
            CollectionAssert.AreEqual(a.ToArray(),c.ToArray());
            Assert.AreNotEqual(a[0],a[288]);
        }

        [Test]
        public void RaisedPadAndSmoothShoulderFollowGrid()
        {
            config.terrain.amplitude=0;
            using var terrain = new TerrainChunks(config);
            config.buildZones[1].gridY=10;
            using var heights = new NativeArray<float>(289,Allocator.TempJob);
            terrain.Schedule(4,-1,16,1.5f,heights).Complete();
            Assert.AreEqual(6,heights[17+1]);
            Assert.AreEqual(6,heights[17+9]);
            Assert.AreEqual(3,heights[17+11],.0001);
            Assert.AreEqual(0,heights[17+13]);
            Assert.AreEqual(6,terrain.Height(97.5f,-22.5f));
        }

        [Test]
        public void PadsAndSpacingSurviveFoliageGeneration()
        {
            config.terrain.amplitude=0;
            using var terrain = new TerrainChunks(config);
            var spots=terrain.Foliage(34,2);
            Assert.IsNotEmpty(spots);
            for(int i=0;i<spots.Count;i++)
            {
                var p=spots[i].Position;
                Assert.GreaterOrEqual(Vector2.Distance(p,new Vector2(1.5f,1.5f)),27);
                for(int j=0;j<i;j++) Assert.GreaterOrEqual(Vector2.Distance(p,spots[j].Position),2.4999f);
            }
        }

        [Test]
        public void StreamsAndConfigSnapshotsAreIndependent()
        {
            using var a = new TerrainChunks(config);
            config.foliage.minRadius *= 2;
            using var b = new TerrainChunks(config);
            config.worldSeed++;
            using var c = new TerrainChunks(config);
            Assert.AreEqual(a.Height(40,60),b.Height(40,60));
            Assert.AreNotEqual(a.Height(40,60),c.Height(40,60));
            Assert.AreNotEqual(TerrainChunks.StreamSeed(0,WorldStream.Foliage),TerrainChunks.StreamSeed(0,WorldStream.Terrain));
        }

        [Test]
        public void RejectBadOutputAndCompleteReadersOnDispose()
        {
            using var heights = new NativeArray<float>(81, Allocator.TempJob);
            using var terrain = new TerrainChunks(config);
            Assert.Throws<ArgumentException>(()=>terrain.Schedule(0,0,9,1,heights));
            terrain.Schedule(0,0,8,1,heights);
            terrain.Dispose();
            Assert.AreEqual(0,heights[0]);
            Assert.Throws<ObjectDisposedException>(()=>terrain.Height(1,1));
        }

        [Test]
        public void FixedBankNeverExpandsAndRejectsWrongReturns()
        {
            var item=new object();
            int resets=0;
            var pool=new Ziptide.Core.FixedBank<object>(new[]{item}, _=>resets++);
            Assert.IsTrue(pool.TryRent(out var first));
            Assert.IsFalse(pool.TryRent(out _));
            Assert.AreEqual(1,pool.Misses);
            Assert.IsFalse(pool.Return(new object()));
            Assert.IsTrue(pool.Return(first));
            Assert.IsFalse(pool.Return(first));
            Assert.AreEqual(1,resets);
            Assert.IsTrue(pool.TryRent(out var again));
            Assert.AreSame(first,again);
            Assert.Throws<ArgumentException>(()=>new Ziptide.Core.FixedBank<object>(new[]{item,item}));
        }
    }
}
