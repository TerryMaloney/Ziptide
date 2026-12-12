using UnityEngine;
using Ziptide.Multiplayer.Conquest;

namespace Ziptide.Gameplay
{
    public partial class ConquestTableRuntime
    {
        int seats=4, people=1;
        bool teams,confirmLeague;
        Transform leagueMenu;
        TextMesh setupText;
        static readonly Color[] CrewColors={
            new Color(.3f,.85f,.95f),new Color(.95f,.35f,.3f),new Color(.65f,.44f,1),new Color(.25f,.85f,.4f),
            new Color(1,.72f,.22f),new Color(.38f,.42f,1),Color.white,new Color(1,.42f,.8f)
        };

        void LeagueControls()
        {
            if(Online) return;
            Tile("LEAGUE",new Vector3(.95f,1.4f,.05f),()=>{
                if((_aiTurnRunning && !_gameOver) || _offerPanel) return;
                _newWarArmed=false;
                _board.gameObject.SetActive(false);
                leagueMenu.gameObject.SetActive(true);
                SetupCaption();
            },PlayerColor);
            if(_state.League)
            {
                Tile("WORKS\n3F 3A",new Vector3(.95f,1.17f,-.1f),()=>{
                    if(_gameOver || _aiTurnRunning || _offerPanel) return;
                    bool ok=_selected!=null && _state.BuildWorks(_activeSide,_selected);
                    if(ok) { Autosave(); _ticker.text=""; Refresh(); }
                    _card.text=ok?"Output +1 each round":"Select your world / 3 flux + 3 alloy / one per world";
                },new Color(.24f,.6f,.3f));
            }
            leagueMenu=new GameObject("LeagueSetup").transform;
            leagueMenu.SetParent(transform,false);
            leagueMenu.gameObject.SetActive(false);
            setupText=NewText("",new Vector3(0,1.62f,-.25f),.008f,leagueMenu);
            Tile("CREWS",new Vector3(-.36f,1.24f,-.3f),()=>{
                seats=seats==8?4:seats+1;
                people=Mathf.Min(people,seats);
                if(seats%2!=0) teams=false;
                SetupCaption();
            },PlayerColor,leagueMenu);
            Tile("HUMANS",new Vector3(0,1.24f,-.3f),()=>{
                people=people%seats+1; SetupCaption();
            },PlayerColor,leagueMenu);
            Tile("ALLIANCE",new Vector3(.36f,1.24f,-.3f),()=>{
                if(seats%2!=0) seats++;
                teams=!teams; SetupCaption();
            },PlayerColor,leagueMenu);
            Tile("START",new Vector3(-.19f,.98f,-.3f),StartLeague,PlayerColor,leagueMenu);
            Tile("BACK",new Vector3(.19f,.98f,-.3f),()=>{
                leagueMenu.gameObject.SetActive(false); _board.gameObject.SetActive(true);
            },RivalColor,leagueMenu);
        }

        void SetupCaption()
        {
            confirmLeague=false;
            setupText.text="LOCAL LEAGUE / "+seats+" CREWS\n"+people+" HUMAN   "+(seats-people)+" AI\n"+
                (teams?"ODD vs EVEN / hold 6 sectors":"FREE FOR ALL / hold 4 sectors")+
                "\nLast crew or team standing also wins";
        }

        void StartLeague()
        {
            if(!leagueMenu.gameObject.activeInHierarchy) return;
            if(_protectSave) { setupText.text="Protected save / check local campaign"; return; }
            if(!confirmLeague) { confirmLeague=true; setupText.text="Replace LOCAL campaign?\nPress START again"; return; }
            var profile=CurrentProfile;
            _state=ClaimsLeague.Create(seats,people,teams,profile?.HasFlag("flight:relay:qualified")==true,
                profile?.HasFlag(FieldRewards.FirstDelivery)==true);
            ConquestSession.Clear();
            ConquestSession.State=_state;
            _activeSide=0;
            _hotseat=ConquestSession.Hotseat=people>1;
            _gameOver=_aiTurnRunning=_newWarArmed=false;
            ReplaceSurface();
            Autosave();
            Refresh();
            _card.text="Select your home / build WORKS for +1 output";
            if(_hotseat) ShowHandoff();
        }

        void LeagueTurn()
        {
            _activeSide=ClaimsLeague.Next(_state,_activeSide);
            ConquestSession.ActiveSide=_activeSide;
            _selected=_pendingTarget=null;
            _heldBack.Clear(); _rackSignature=null;
            _ticker.text="";
            foreach(var stamp in _stamps.Values) stamp.text="";
            Home();
            Refresh();
            _card.text=SideName(_activeSide)+" / your turn";
            Autosave();
            CheckEnd();
            if(!_gameOver && _hotseat) ShowHandoff();
        }

        string Standings()
        {
            var line="SECTOR "+(_sector+1)+" / "+SideName(_activeSide)+"   ";
            if(_state.Teams) return line+"ODD "+ClaimsLeague.Sectors(_state,0)+" / EVEN "+ClaimsLeague.Sectors(_state,1)+"   GOAL 6";
            line+="GOAL 4\n";
            foreach(var p in _state.players) line+=(p.playerId+1)+":"+ClaimsMap.Held(_state,p.playerId)+"  ";
            return line;
        }
    }
}
