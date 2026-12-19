using UnityEngine;
using Ziptide.Core;
using Ziptide.Multiplayer.Conquest;

namespace Ziptide.Gameplay
{
    /// <summary>Online table adapter. Never stores a duel in the solo/hotseat session.</summary>
    public partial class ConquestTableRuntime
    {
        IClaimsLink link;
        ClaimsMatch match;
        PlayerProfile owner;
        ConquestState localBoard;
        bool hosting, live, waiting, localHotseat, localOver, overwrite, unsaved;
        int localSide, localSector;
        float retry;
        string digits="";
        Transform keypad;
        TextMesh roomText, duelStatus;
        bool Online => link!=null;
        public bool BusyForTravel => Online || (_aiTurnRunning && !_gameOver) || _offerPanel || (_handoff && _handoff.gameObject.activeSelf);
        PlayerProfile CurrentProfile => SaveSystem.Instance!=null ? SaveSystem.Instance.Profile : null;
        string SavedDuel => CurrentProfile?.flags.Find(x=>x!=null && x.StartsWith(ClaimsMatch.Prefix,System.StringComparison.Ordinal));

        void MakeNetworkControls()
        {
            var color=new Color(.16f,.48f,.52f);
            if(Online)
            {
                Tile("LEAVE",new Vector3(.95f,1.4f,-.48f),LeaveDuel,color);
                duelStatus=NewText("",new Vector3(0,1.72f,-.16f),.006f);
                return;
            }
            Tile("ONLINE\n2 HEADSETS",new Vector3(.95f,1.4f,-.48f),OpenPanel,color);
            keypad=new GameObject("ClaimsInvite").transform;
            keypad.SetParent(transform,false);
            roomText=NewText("",new Vector3(0,1.8f,-.3f),.009f,keypad);
            for(int i=0;i<10;i++)
            {
                int digit=i;
                Tile(i.ToString(),new Vector3((i%5-2)*.33f,1.52f-i/5*.19f,-.3f),()=>{
                    if(!Online && digits.Length<6) { digits+=digit; Prompt(); }
                },color,keypad);
            }
            Tile("CLEAR",new Vector3(-.66f,1.1f,-.3f),()=>{ if(!Online) { digits=""; Prompt(); } },color,keypad);
            Tile("JOIN",new Vector3(-.33f,1.1f,-.3f),()=>ConnectDuel(false,false),PlayerColor,keypad);
            Tile("HOST",new Vector3(0,1.1f,-.3f),()=>ConnectDuel(true,false),color,keypad);
            Tile("RESUME",new Vector3(.33f,1.1f,-.3f),()=>ConnectDuel(true,true),color,keypad);
            Tile("BACK",new Vector3(.66f,1.1f,-.3f),LeaveDuel,RivalColor,keypad);
            keypad.gameObject.SetActive(false);
        }

        void OpenPanel()
        {
            if(Online || (_aiTurnRunning && !_gameOver) || _offerPanel) return;
            _newWarArmed=false;
            _pendingTarget=null;
            _board.gameObject.SetActive(false);
            keypad.gameObject.SetActive(true);
            digits="";
            Prompt();
        }
        void Prompt()
        {
            overwrite=false;
            roomText.text="1   HOST  >  share code\n2   Enter code  >  JOIN\n"+digits.PadRight(6,'_')+
                (SavedDuel==null ? "" : "    RESUME saved duel");
        }
        void ConnectDuel(bool host,bool resume)
        {
            if(Online || !keypad.gameObject.activeInHierarchy) return;
            if(!host && digits.Length!=6) { roomText.text="Enter six digits"; return; }
            if(ClaimsMatch.Connect==null) { roomText.text="Network disabled in this build"; return; }
            var save=SavedDuel;
            if(host && !resume && save!=null && !overwrite)
            {
                overwrite=true;
                roomText.text="HOST again replaces saved duel on pairing\nRESUME keeps it";
                return;
            }
            overwrite=false;
            match=resume ? ClaimsMatch.Read(save?.Substring(ClaimsMatch.Prefix.Length)) : new ClaimsMatch();
            if(match==null || match.Winner>=0) { roomText.text="No unfinished duel"; return; }
            owner=CurrentProfile;
            if(host && owner==null) { roomText.text="Load a profile to host"; return; }
            if(host)
            {
                using var rng=System.Security.Cryptography.RandomNumberGenerator.Create();
                var bytes=new byte[4];
                rng.GetBytes(bytes);
                digits=(System.BitConverter.ToUInt32(bytes,0)%1000000).ToString("D6");
            }
            link=ClaimsMatch.Connect(digits,host);
            if(!Online) { roomText.text="Network busy. Leave other rooms and retry"; return; }
            hosting=host;
            link.Received+=ReceiveDuel;
            retry=0;
            waiting=unsaved=false;
            roomText.text="Connecting";
        }

        void Update()
        {
            if(!Online) return;
            if(!ReferenceEquals(owner,CurrentProfile)) { LeaveDuel(); return; }
            if(!link.Paired)
            {
                if(live) duelStatus.text=link.Status+" / LEAVE";
                else roomText.text=link.Status+"\n"+digits+"    BACK cancels";
                return;
            }
            if(!live && hosting) { BeginDuel(); SaveDuel(); Publish(); }
            if(!hosting && (!live || waiting) && Time.unscaledTime>=retry)
            {
                retry=Time.unscaledTime+3;
                link.Send("sync");
            }
        }

        void BeginDuel()
        {
            localBoard=_state;
            localHotseat=_hotseat;
            localOver=_gameOver;
            localSide=_activeSide;
            localSector=_sector;
            live=true;
            _hotseat=_gameOver=_aiTurnRunning=false;
            _activeSide=hosting ? 0 : 1;
            _state=match.Board;
            ReplaceSurface();
            DisplayDuel();
        }

        void ReplaceSurface()
        {
            foreach(var t in new[]{_board,_handoff,keypad,leagueMenu})
                if(t) { t.gameObject.SetActive(false); Destroy(t.gameObject); }
            keypad=leagueMenu=null;
            _orbs.Clear(); _stamps.Clear(); _heldBack.Clear();
            _rackRoot=null; _rackSignature=null;
            _selected=_pendingTarget=null;
            BuildTable();
        }
        void LeaveDuel()
        {
            if(Online)
            {
                link.Received-=ReceiveDuel;
                link.Close();
                link=null;
            }
            if(!live)
            {
                keypad.gameObject.SetActive(false);
                _board.gameObject.SetActive(true);
                return;
            }
            live=false;
            _state=localBoard;
            _hotseat=localHotseat;
            _gameOver=_aiTurnRunning=localOver;
            _activeSide=localSide;
            ReplaceSurface();
            _sector=localSector;
            Refresh();
            if(_gameOver) _card.text="Local game finished / NEW WAR";
            else if(_hotseat) ShowHandoff();
        }
        void OnDestroy()
        {
            if(!Online) return;
            link.Received-=ReceiveDuel;
            link.Close();
            link=null;
        }

        void SaveDuel()
        {
            if(!hosting || owner==null || !ReferenceEquals(owner,CurrentProfile)) return;
            owner.flags.RemoveAll(x=>x!=null && x.StartsWith(ClaimsMatch.Prefix,System.StringComparison.Ordinal));
            if(match.Winner<0) owner.SetFlag(ClaimsMatch.Prefix+match.Snapshot());
            unsaved=!SaveSystem.Instance.TrySave();
            if(unsaved) duelStatus.text="Save failed / keep session open";
        }

        void Publish()
        {
            if(!link.Send(match.Snapshot(true))) duelStatus.text="Send failed / waiting for sync";
        }

        void ReceiveDuel(string packet)
        {
            if(!Online || !link.Paired || !ReferenceEquals(owner,CurrentProfile)) return;
            if(hosting)
            {
                if(!live) return;
                if(packet!="sync" && match.Apply(1,packet)) { SaveDuel(); DisplayDuel(); }
                Publish();
                return;
            }
            var next=ClaimsMatch.Read(packet,true);
            if(next==null || (live && next.Revision<match.Revision)) return;
            bool rejected=live && waiting && next.Revision==match.Revision;
            waiting=false;
            match=next;
            if(!live) BeginDuel();
            else DisplayDuel();
            if(rejected) _card.text="Order declined / check cost and selection";
        }

        void SendDuel(string action,string first="",string second="")
        {
            if(!live || !link.Paired || waiting || match.Side!=_activeSide || match.Winner>=0 ||
               !ReferenceEquals(owner,CurrentProfile)) { _card.text="Wait for your turn"; return; }
            int held=0;
            foreach(int i in _heldBack) held|=1<<i;
            var packet=match.Order(action,first,second,held);
            if(hosting)
            {
                if(!match.Apply(0,packet)) { _card.text="Order declined / check cost and selection"; return; }
                SaveDuel(); DisplayDuel(); Publish();
            }
            else if(link.Send(packet))
            {
                waiting=true;
                retry=Time.unscaledTime+3;
                _card.text="Waiting for host";
            }
        }

        void DisplayDuel()
        {
            _state=match.Board;
            _pendingTarget=null;
            if(_selected!=null && _state.GetPlanet(_selected).ownerId!=_activeSide) _selected=null;
            _ticker.text="";
            _card.text=match.Notice;
            duelStatus.text=match.Winner>=0 ? SideName(match.Winner)+" WINS" :
                (hosting ? "CYAN" : "RED")+(match.Side==_activeSide ? " / YOUR TURN" : " / THEIR TURN");
            if(unsaved) duelStatus.text+=" / SAVE FAILED";
            Refresh();
        }
    }
}
