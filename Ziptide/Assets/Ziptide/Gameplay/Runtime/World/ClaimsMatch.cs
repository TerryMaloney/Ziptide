using System;
using System.Collections.Generic;
using System.Globalization;
using Ziptide.Multiplayer.Conquest;

namespace Ziptide.Gameplay
{
    /// <summary>Private room transport. No room migration: only the creator can restore a match.</summary>
    public interface IClaimsLink
    {
        bool Paired { get; }
        string Status { get; }
        event Action<string> Received;
        bool Send(string packet);
        void Close();
    }

    /// <summary>Two seats, one host writer. A revision identifies exactly one accepted action.</summary>
    public sealed class ClaimsMatch
    {
        public static Func<string,bool,IClaimsLink> Connect;
        public const string Prefix="CLAIMS_DUEL1:";
        public ConquestState Board { get; private set; }
        public int Revision { get; private set; }
        public int Side { get; private set; }
        public int Winner { get; private set; }=-1;
        public string Notice { get; private set; }="Cyan opens";
        public int Cyan { get; private set; }
        public int Red { get; private set; }

        public ClaimsMatch() { Board=ClaimsMap.Create(); }
        static string N(int n) => n.ToString(CultureInfo.InvariantCulture);
        static bool Number(string s,out int value) =>
            int.TryParse(s,NumberStyles.None,CultureInfo.InvariantCulture,out value);

        public string Order(string action,string first="",string second="",int held=0) =>
            string.Join("~","C1",N(Revision),action,first,second,N(held));

        /// <summary>Sender comes from the room seat, never from the message.</summary>
        public bool Apply(int sender,string wire)
        {
            if(sender!=Side || Winner>=0 || string.IsNullOrEmpty(wire) || wire.Length>180) return false;
            var f=wire.Split('~');
            if(f.Length!=6 || f[0]!="C1" || !Number(f[1],out int rev) || rev!=Revision ||
                !Number(f[5],out int held) || held>=4096) return false;
            var fleet=Board.GetPlayer(sender).fleetVesselIds;
            string who=sender==0 ? "Cyan" : "Red";
            switch(f[2])
            {
                case "pass":
                    if(Side==1) Board.EndTurn();
                    Side=1-Side;
                    Notice=who+" ended turn";
                    break;
                case "fleet":
                    if(fleet.Count>=12 || !Board.BuildVessel(sender,f[3])) return false;
                    Notice=who+" expanded fleet";
                    break;
                case "build":
                    if(!Board.BuildDefense(sender,f[3],f[4])) return false;
                    Notice=who+" reinforced";
                    break;
                case "claim":
                    if(!Board.CanAttack(sender,f[3],f[4]) || (held>>fleet.Count)!=0) return false;
                    var wave=new List<string>();
                    for(int i=0;i<fleet.Count;i++) if((held & (1<<i))==0) wave.Add(fleet[i]);
                    if(wave.Count==0) return false;
                    var order=new AttackOrder { attackerId=sender,fromPlanetId=f[3],targetPlanetId=f[4],vesselIds=wave };
                    int before=Board.GetPlayer(sender).attacksThisTurn;
                    var report=ConquestResolver.Resolve(Board,order,unchecked(Revision*8191+ClaimsMap.StableSeed(f[4])));
                    if(Board.GetPlayer(sender).attacksThisTurn==before) return false;
                    Notice=who+" / "+report.outcome+" / sector "+N(1+Board.planets.IndexOf(Board.GetPlanet(f[4]))/8);
                    break;
                default: return false;
            }
            Revision++;
            Cyan=ClaimsMap.Held(Board,0);
            Red=ClaimsMap.Held(Board,1);
            if(Cyan>=6 || Board.CountOwned(1)==0) Winner=0;
            else if(Red>=6 || Board.CountOwned(0)==0) Winner=1;
            return true;
        }

        /// <summary>Save full state locally. Guest receives only their stock, fleet and scouted territory.</summary>
        public string Snapshot(bool guest=false)
        {
            var view=Board;
            if(guest)
            {
                view=ClaimsMap.Create(ConquestSave.Serialize(Board));
                var hidden=view.GetPlayer(0);
                hidden.flux=hidden.alloy=hidden.bloommatter=hidden.attacksThisTurn=0;
                hidden.fleetVesselIds.Clear();
                foreach(var p in view.planets)
                {
                    if(p.ownerId==1 || p.adjacentPlanetIds.Exists(id=>Board.GetPlanet(id).ownerId==1)) continue;
                    p.ownerId=-1;
                    p.defenseLevel=p.orbitalShieldLevel=p.stationedDefenseUnits=0;
                    p.instabilityLevel=p.bloomContaminationLevel=0;
                    p.conflictState=default;
                    p.builtDefenseIds.Clear();
                }
            }
            return string.Join("~",guest?"G1":"S1",N(Revision),N(Side),N(Winner+1),N(Cyan),N(Red),Notice,ConquestSave.Serialize(view));
        }

        public static ClaimsMatch Read(string data,bool guest=false)
        {
            if(string.IsNullOrEmpty(data) || data.Length>48000) return null;
            var f=data.Split('~');
            if(f.Length!=8 || f[0]!=(guest?"G1":"S1") || !Number(f[1],out int rev) ||
                !Number(f[2],out int side) || side>1 || !Number(f[3],out int win) || win>2 ||
                !Number(f[4],out int cyan) || !Number(f[5],out int red) || cyan>10 || red>10 || cyan+red>10 ||
                f[6].Length>100 || !f[7].Contains(ClaimsMap.Marker)) return null;
            var board=ClaimsMap.Create(f[7]);
            if(board==null || board.League || board.turn<1 || board.players.Exists(p=>p.fleetVesselIds.Count>12)) return null;
            return new ClaimsMatch { Board=board,Revision=rev,Side=side,Winner=win-1,Cyan=cyan,Red=red,Notice=f[6] };
        }
    }
}
