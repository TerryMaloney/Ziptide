using System;
using System.Collections.Generic;
using UnityEngine;

namespace Ziptide.Content
{
    /// <summary>Catalog identity is independent of scene availability. Never expose beat text to the map.</summary>
    [Serializable] public sealed class FoundryCatalog
    {
        [Serializable] public sealed class People { public string id, name; }
        [Serializable] public sealed class Noise { public int octaves; public float frequency, amplitude; }
        [Serializable] public sealed class Biome
        {
            public string biomeId, skyboxHex, fogHex;
            public Noise terrain;
            public string[] allowedStructureKitIds;
        }
        [Serializable] public sealed class SystemRow
        {
            public string id, name, star, feature;
            public string[] peoples;
            public Biome forgeBiome;
        }
        [Serializable] public sealed class World { public string id, name, systemId, peopleId, verb; }
        public int schemaVersion;
        public People[] peoples;
        public SystemRow[] systems;
        public World[] worlds;
        static FoundryCatalog cached;
        public static FoundryCatalog Current => cached ??= Load();
        static FoundryCatalog Load()
        {
            var asset=Resources.Load<TextAsset>("Story/story_world_catalog_v2");
            if (!asset) throw new InvalidOperationException("Missing Foundry catalog");
            var catalog=JsonUtility.FromJson<FoundryCatalog>(asset.text);
            catalog.Validate();
            return catalog;
        }

        public void Validate()
        {
            var groups=new HashSet<string>();
            var stars=new HashSet<string>();
            if(schemaVersion!=1 || systems?.Length!=10 || worlds?.Length!=69 || peoples==null)
                throw new FormatException("Invalid v2 catalog shape.");
            foreach(var p in peoples)
                if(p==null || string.IsNullOrEmpty(p.id) || !groups.Add(p.id)) throw new FormatException("People id");
            foreach(var s in systems)
            {
                if(s==null || string.IsNullOrEmpty(s.id) || !stars.Add(s.id) ||
                    s.forgeBiome?.biomeId!=s.id || s.forgeBiome.terrain==null ||
                    s.forgeBiome.allowedStructureKitIds==null || s.forgeBiome.allowedStructureKitIds.Length==0)
                    throw new FormatException("System or biome");
                foreach(var id in s.peoples) if(!groups.Contains(id)) throw new FormatException(id);
            }
            for(int i=0;i<worlds.Length;i++)
            {
                var w=worlds[i];
                if(w==null || w.id!="W"+i.ToString("000") || !stars.Contains(w.systemId) ||
                    !groups.Contains(w.peopleId)) throw new FormatException("World "+i);
            }
        }

        public World ForScene(string scene)
        {
            if(scene=="ToxicCity") return worlds[1];
            if(string.IsNullOrEmpty(scene) || scene.Length<5 || scene[4]!='_') return null;
            return Array.Find(worlds,w=>scene.StartsWith(w.id+"_",StringComparison.Ordinal));
        }
        public SystemRow ForPack(WorldPackDefinition pack)
        {
            var world=pack ? ForScene(pack.sceneName) : null;
            return world==null ? null : Array.Find(systems,s=>s.id==world.systemId);
        }
    }
}
