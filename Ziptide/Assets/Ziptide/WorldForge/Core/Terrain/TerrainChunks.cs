using System;
using System.Collections.Generic;
using Unity.Burst;
using Unity.Collections;
using Unity.Jobs;
using UnityEngine;
using Ziptide.Content;

namespace Ziptide.WorldForge
{
    /// <summary>Stable streams. Never derive seeds from GetHashCode, collection order or global Random.</summary>
    public enum WorldStream { Terrain = 1, Foliage = 2, Buildings = 3, Decoration = 4 }

    /// <summary>Validated, immutable world snapshot. Owns native pad data; dispose on world exit.</summary>
    public sealed class TerrainChunks : IDisposable
    {
        private struct Pad
        {
            public float X, Z, Y, Radius, Blend;
        }

        private struct Field
        {
            public int Seed, Octaves;
            public float Amplitude, Wavelength;

            public float Height(float x, float z, NativeArray<Pad> pads)
            {
                float weight = 0, target = 0;
                for (int i = 0; i < pads.Length; i++)
                {
                    var p = pads[i];
                    float dx = x - p.X, dz = z - p.Z;
                    float outside = Mathf.Sqrt(dx * dx + dz * dz) - p.Radius;
                    if (outside <= 0) return p.Y;
                    if (outside >= p.Blend) continue;
                    float t = 1f - outside / p.Blend;
                    float w = t * t * (3f - 2f * t);
                    if (w > weight) { weight = w; target = p.Y; }
                }
                float raw = TerrainField.Fbm(x, z, Seed, Octaves, Wavelength) * Amplitude;
                return raw + weight * (target - raw);
            }
        }

        [BurstCompile(FloatMode = FloatMode.Strict, CompileSynchronously = true)]
        private struct HeightJob : IJobParallelFor
        {
            public int StartX, StartZ, Side;
            public float Step;
            public Field Noise;
            [ReadOnly] public NativeArray<Pad> Pads;
            [WriteOnly] public NativeArray<float> Heights;

            public void Execute(int index)
            {
                // Integer lattice first: adjacent chunks compute exactly the same border coordinates.
                float x = (StartX + index % Side) * Step;
                float z = (StartZ + index / Side) * Step;
                Heights[index] = Noise.Height(x, z, Pads);
            }
        }

        private NativeArray<Pad> pads;
        private readonly Field field;
        private readonly int seed;
        private readonly float spacing, slope;
        private JobHandle readers;
        private bool disposed;

        public static int StreamSeed(int worldSeed, WorldStream stream)
        {
            unchecked
            {
                uint n = (uint)worldSeed ^ ((uint)stream * 0x9e3779b9u);
                n = (n ^ (n >> 16)) * 0x7feb352du;
                n = (n ^ (n >> 15)) * 0x846ca68bu;
                return (int)(n ^ (n >> 16));
            }
        }

        public TerrainChunks(WorldBiomeConfig config)
        {
            if (config == null) throw new ArgumentNullException(nameof(config));
            config.Validate();
            seed = config.worldSeed;
            spacing = config.foliage.minRadius;
            slope = config.foliage.maxSlopeAngle;
            var t = config.terrain;
            if (t.frequency > 1 || float.IsInfinity(1f/t.frequency) || spacing <= .1f)
                throw new ArgumentException("Frequency must be <= 1/m; scatter spacing must exceed 0.1 m.");
            field = new Field { Seed = StreamSeed(seed, WorldStream.Terrain), Octaves = t.octaves,
                Amplitude = t.amplitude, Wavelength = 1f/t.frequency };
            pads = new NativeArray<Pad>(config.buildZones.Length, Allocator.Persistent);
            for (int i = 0; i < pads.Length; i++)
            {
                var zone = config.buildZones[i];
                pads[i] = new Pad {
                    X = (zone.gridX + .5f) * WorldGridManager.CellSize,
                    Z = (zone.gridZ + .5f) * WorldGridManager.CellSize,
                    Y = zone.gridY * WorldGridManager.CellSize,
                    Radius = zone.flattenRadius, Blend = zone.blendWidth
                };
            }
        }

        private void Check()
        {
            if (disposed) throw new ObjectDisposedException(nameof(TerrainChunks));
        }

        /// <summary>Caller owns (cells+1)^2 samples, X fastest. Complete before reading or reusing.</summary>
        public JobHandle Schedule(int chunkX, int chunkZ, int cells, float step,
            NativeArray<float> output, JobHandle dependency = default)
        {
            Check();
            if (cells < 1 || cells > 512 || !(step > 0) || step > 64 ||
                !output.IsCreated || output.Length != (cells+1)*(cells+1))
                throw new ArgumentException("Invalid chunk dimensions or buffer.");
            long x = (long)chunkX * cells, z = (long)chunkZ * cells;
            if (Math.Abs(x) + cells > 16777216 || Math.Abs(z) + cells > 16777216)
                throw new ArgumentOutOfRangeException(nameof(chunkX), "Rebase before losing sample precision.");
            var job = new HeightJob { StartX = (int)x, StartZ = (int)z, Side = cells + 1,
                Step = step, Noise = field, Pads = pads, Heights = output };
            var handle = job.Schedule(output.Length, 64, dependency);
            readers = JobHandle.CombineDependencies(readers, handle);
            return handle;
        }

        /// <summary>Same field for queries and tests. Coordinates in world metres.</summary>
        public float Height(float x, float z)
        {
            Check();
            return field.Height(x, z, pads);
        }

        /// <summary>Generate once per bounded world disc, then partition by chunk. Never scatter each
        /// chunk independently: that breaks minimum spacing at borders. Intended for loading time.</summary>
        public List<ScatterPoint> Foliage(float radius, int kinds, List<ScatterMask> exclusions = null)
        {
            Check();
            if (!(radius > 0) || radius / spacing > 256 || kinds < 1)
                throw new ArgumentOutOfRangeException(nameof(radius), "Check radius, spacing and kinds.");
            var masks = exclusions == null ? new List<ScatterMask>() : new List<ScatterMask>(exclusions);
            foreach (var pad in pads)
                masks.Add(ScatterMask.Disc(new Vector2(pad.X, pad.Z), pad.Radius + pad.Blend));
            var result = ScatterField.Generate(radius, spacing, kinds, StreamSeed(seed, WorldStream.Foliage), masks, null);
            float limit = Mathf.Tan(Mathf.Min(89.99f, slope) * Mathf.Deg2Rad);
            if (slope < 90) result.RemoveAll(p => {
                var v = p.Position;
                float dx = Height(v.x+.5f,v.y) - Height(v.x-.5f,v.y);
                float dz = Height(v.x,v.y+.5f) - Height(v.x,v.y-.5f);
                return dx*dx + dz*dz > limit*limit;
            });
            return result;
        }

        /// <summary>Wait for all scheduled readers before freeing the world snapshot.</summary>
        public void Dispose()
        {
            if (disposed) return;
            readers.Complete();
            pads.Dispose();
            disposed = true;
        }
    }
}
