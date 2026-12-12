using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;
using UnityEngine;
using Ziptide.Core;

namespace Ziptide.WorldForge
{
    /// <summary>Scene-owned, hard-cap adapter over PoolCore. One per prebuilt prefab or buffer type.
    /// Supply distinct inactive instances at load. No factory calls, spawning or destruction during play.</summary>
    public sealed class ObjectPoolManager<T> where T : class
    {
        private sealed class Identity : IEqualityComparer<T>
        {
            public bool Equals(T a, T b) => ReferenceEquals(a,b);
            public int GetHashCode(T item) => RuntimeHelpers.GetHashCode(item);
        }

        private readonly PoolCore<T> pool;
        private readonly HashSet<T> live;
        private readonly Action<T> reset;
        public int Free => pool.Free;
        public int InUse => live.Count;
        public int Misses { get; private set; }

        public ObjectPoolManager(IReadOnlyList<T> initial, Action<T> onReturn = null)
        {
            if (initial == null || initial.Count == 0) throw new ArgumentException("Empty pool.");
            live = new HashSet<T>(new Identity());
            foreach (var item in initial)
                if (item == null || !live.Add(item)) throw new ArgumentException("Null or duplicate pool entry.");
            live.Clear(); // retains allocated capacity
            reset = onReturn;
            pool = new PoolCore<T>(() => throw new InvalidOperationException("Pool growth forbidden."));
            foreach (var item in initial) pool.Release(item);
        }

        /// <summary>False means defer the request or reduce detail. Never steal a live object.</summary>
        public bool TryRent(out T item)
        {
            if (pool.Free == 0) { Misses++; item = null; return false; }
            item = pool.Acquire();
            live.Add(item);
            return true;
        }

        /// <summary>Reject foreign and duplicate returns. If reset fails the item remains checked out.</summary>
        public bool Return(T item)
        {
            if (item == null || !live.Remove(item)) return false;
            try { reset?.Invoke(item); }
            catch { live.Add(item); throw; }
            return pool.Release(item);
        }
    }

    /// <summary>Use separate inactive banks for chunks, pieces, foliage and entities.
    /// Acquire inactive, configure pose and appearance, then activate. Never share banks across scenes.</summary>
    public static class ScenePool
    {
        public static ObjectPoolManager<GameObject> Bind(IReadOnlyList<GameObject> objects, Action<GameObject> reset = null)
        {
            if (objects == null) throw new ArgumentNullException(nameof(objects));
            foreach (var obj in objects)
                if (!obj || obj.activeSelf || !obj.scene.isLoaded)
                    throw new ArgumentException("Expected an inactive instance in a loaded scene.");
            return new ObjectPoolManager<GameObject>(objects, obj => {
                obj.SetActive(false);
                reset?.Invoke(obj);
            });
        }
    }
}
