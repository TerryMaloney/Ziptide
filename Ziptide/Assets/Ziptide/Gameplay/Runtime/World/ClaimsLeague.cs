using System;
using Ziptide.Multiplayer.Conquest;

namespace Ziptide.Gameplay
{
    /// <summary>Local league rules. The first seats are human; other crews play on the same board.</summary>
    public static class ClaimsLeague
    {
        static readonly string[] Names={"Tide","Ember","Glass","Moss","Wake","Night","Pearl","Sun"};
        public static string Name(int id) => Names[id];
        public static ConquestState Create(int seats,int humans,bool teams,bool courier=false,bool grower=false)
        {
            var state=ClaimsMap.Create();
            state.ConfigureLeague(seats,humans,teams);
            foreach(var node in state.planets) node.ownerId=-1;
            for(int i=0;i<seats;i++)
            {
                int sector=i*10/seats;
                state.planets[sector*8].ownerId=i;
            }
            if(humans==1)
            {
                if(courier) state.players[0].flux+=2;
                if(grower) state.players[0].bloommatter++;
            }
            return state;
        }

        public static int Sectors(ConquestState s,int seat)
        {
            int total=0;
            for(int i=0;i<80;i+=8)
            {
                int j=0;
                while(j<8 && s.Allied(seat,s.planets[i+j].ownerId)) j++;
                if(j==8) total++;
            }
            return total;
        }

        public static int Winner(ConquestState s)
        {
            for(int i=0;i<s.players.Count;i++)
            {
                if(s.CountOwned(i)==0) continue;
                if(Sectors(s,i)>=(s.Teams?6:4) ||
                   !s.planets.Exists(n=>n.ownerId>=0 && !s.Allied(i,n.ownerId))) return i;
            }
            return -1;
        }

        public static bool HumanAlive(ConquestState s)
            => s.planets.Exists(n=>n.ownerId>=0 && n.ownerId<s.Humans);

        /// <summary>One turn of production management and expansion. No extra income for bots.</summary>
        public static void RunBot(ConquestState s,int seat)
        {
            var profile=seat%3==0 ? ConquestAiProfile.Cautious :
                seat%3==1 ? ConquestAiProfile.Aggressive : ConquestAiProfile.Balanced;
            int seed=unchecked(s.turn*7919+seat*137);
            foreach(var action in ConquestAI.PlanTurn(s,seat,profile,seed))
            {
                if(action.kind==ConquestAction.Kind.BuildDefense) s.BuildDefense(seat,action.planetId,action.catalogId);
                if(action.kind==ConquestAction.Kind.BuildVessel) s.BuildVessel(seat,action.catalogId);
            }
            for(int i=0;i<ConquestRules.MaxAttacksPerTurn;i++)
            {
                var action=ConquestAI.PlanTurn(s,seat,profile,seed).Find(x=>x.kind==ConquestAction.Kind.Attack);
                if(action==null) break;
                ConquestResolver.Resolve(s,action.attack,seed+i);
                if(Winner(s)>=0) return;
            }
            if(s.GetPlayer(seat).CanAfford(5,5,0))
            {
                var node=s.planets.Find(n=>n.ownerId==seat && !s.Works.Contains(n.planetId));
                if(node!=null) s.BuildWorks(seat,node.planetId);
            }
        }

        /// <summary>Turn boundary is atomic: never persist a partially played bot round.</summary>
        public static int Next(ConquestState s,int current)
        {
            if(!HumanAlive(s) || Winner(s)>=0) return current;
            for(int step=1;step<=s.players.Count;step++)
            {
                int seat=(current+step)%s.players.Count;
                if(seat==0) s.EndTurn();
                if(s.CountOwned(seat)==0) continue;
                if(seat<s.Humans) return seat;
                RunBot(s,seat);
                if(!HumanAlive(s) || Winner(s)>=0) break;
            }
            return current;
        }
    }
}
