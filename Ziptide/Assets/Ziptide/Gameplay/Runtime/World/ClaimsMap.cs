using System;
using System.Collections.Generic;
using Ziptide.Content;
using Ziptide.Multiplayer.Conquest;

namespace Ziptide.Gameplay
{
    /// <summary>Versioned strategic board. These sectors are not new campaign chapters or scene IDs.</summary>
    public static class ClaimsMap
    {
        public const int Size=80, Span=8;
        public const string Marker="|map=claims80v1|";

        public static List<WorldSeed> Seeds()
        {
            var old=ConquestGalaxy.ChapterOneTwoSeeds();
            var worlds=FoundryCatalog.Current.worlds;
            var seeds=new List<WorldSeed>(Size);
            for(int i=0;i<Size;i++)
            {
                if(i>0 && i<=old.Count) {
                    var seed=old[i-1];
                    if(i==2) seed.DisplayName="Cinder";
                    seeds.Add(seed);
                    continue;
                }
                bool relay=i>=worlds.Length;
                string name=relay ? "Relay "+(i-worlds.Length+1) :
                    i>=52 ? "Signal "+i : worlds[i].name;
                seeds.Add(new WorldSeed {
                    WorldId=relay ? "relay_"+i : worlds[i].id.ToLowerInvariant(),
                    DisplayName=name, Biome=relay ? "relay" : worlds[i].systemId,
                    Resource=(ConquestResource)(i%3), ProductionRate=2
                });
            }
            return seeds;
        }

        public static ConquestState Create(string save=null)
        {
            if(save!=null && save.Contains("|map=") && !save.Contains(Marker)) return null;
            if(save!=null && !save.Contains(Marker))
                return ConquestSave.Deserialize(save,ConquestGalaxy.ChapterOneTwoSeeds());
            var seeds=Seeds();
            var state=save==null ? ConquestGalaxy.BuildTwoPlayer(seeds) : ConquestSave.Deserialize(save,seeds);
            if(state==null) return null;
            state.IsClaims=true;
            var nodes=state.planets;
            if(save!=null)
            {
                var keys=new HashSet<string>();
                foreach(string record in save.Split('|'))
                    if(!keys.Add(record.Split('=')[0])) return null;
                if(!keys.Contains("P0") || !keys.Contains("P1") || !keys.Contains("t")) return null;
                for(int i=0;i<state.players.Count;i++) if(!keys.Contains("P"+i)) return null;
                ConquestSave.ReadMode(save,out _,out int active);
                if(state.League && active>=state.Humans) return null;
                foreach(var node in nodes)
                    if(!keys.Contains("W"+node.planetId) || node.ownerId < -1 || node.ownerId>=state.players.Count) return null;
            }
            // Ten sectors, each a ring with two shortcuts and distinct outward gates.
            void Link(int a,int b)
            {
                nodes[a].adjacentPlanetIds.Add(nodes[b].planetId);
                nodes[b].adjacentPlanetIds.Add(nodes[a].planetId);
            }
            for(int i=0;i<Size;i++)
            {
                var node=nodes[i];
                node.adjacentPlanetIds.Clear();
                node.resourceType=(ConquestResource)((i%Span)%3);
                node.resourceProductionRate=2;
                if(save!=null) continue;
                node.ownerId=i==0 ? 0 : i==40 ? 1 : -1;
                node.defenseLevel=1+(i%Span)%3;
                node.stationedDefenseUnits=i%Span==0 ? 2 : i%2;
            }
            for(int start=0;start<Size;start+=Span)
            {
                for(int n=0;n<Span;n++) Link(start+n,start+(n+1)%Span);
                Link(start+1,start+5);
                Link(start+3,start+7);
                Link(start+4,(start+Span)%Size+2);
            }
            return state;
        }

        public static int Sector(int index) => index/Span;
        public static int StableSeed(string id)
        {
            unchecked { int h=17; foreach(char c in id) h=h*31+c; return h; }
        }

        /// <summary>Existing 12-node saves keep the original rules. Six whole sectors wins the long game.</summary>
        public static int Held(ConquestState state,int side)
        {
            if(!state.IsClaims) return 0;
            int held=0;
            for(int start=0;start<Size;start+=Span)
                if(state.SectorCount(start,side)==Span) held++;
            return held;
        }
    }
}
