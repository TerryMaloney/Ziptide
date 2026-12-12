using UnityEngine;
using UnityEngine.SceneManagement;
using Ziptide.Core;
using Ziptide.Multiplayer;
using Ziptide.Multiplayer.Conquest;

namespace Ziptide.Gameplay
{
    /// <summary>Activity selector on the existing field menu. All transfers use the travel coordinator.</summary>
    public sealed partial class PlayerMenuRuntime
    {
        readonly GameObject[] activities=new GameObject[6];
        static readonly string[] ActivityNames={"Race","Fly","Arena","Grow","Build","Claims"};
        static readonly int[] LessonIds={3,0,0,1,2,4};
        static readonly string[] Tasks={"Finish a lap","Clear five rings","Choose a game","Deliver a pod","Link the belts","End a turn"};
        static readonly string[] Stamps={"lodge:lap","flight:relay:qualified",null,FieldRewards.FirstDelivery,"lodge:line","lodge:turn"};
        ConquestTableRuntime tableGuide;
        int armed=-1;
        float expires;
        PlayerProfile menuOwner;
        static bool PlayEnabled => ReferenceEquals(RecoveryRuntimeGate.ActiveProfile,RecoveryExposureProfiles.FullDevelopment)
             && RecoveryRuntimeGate.Allows(RecoveryFeatureId.DevWarpBoard);
        static string Destination(int id) => id==1 ? ZiptideConstants.SceneSpaceLane :
            id==2 ? "Arena_Cistern" : ZiptideConstants.SceneSandbox;

        void BuildPlay()
        {
            for(int i=0;i<6;i++)
            {
                int id=i;
                var key=Key(ActivityNames[i],(i%3-1)*.31f,i<3?.094f:-.029f,.293f,()=>Pick(id));
                activities[i]=key;
                key.transform.Find("Caption").localPosition+=Vector3.right*.035f;
                var glyph=new GameObject("Icon").transform;
                glyph.SetParent(key.transform,false);
                glyph.localPosition=Vector3.left*.097f;
                if(i==0 || i==3 || i==4) Icon(glyph,i==0?4:i-2);
                else
                {
                    void Bar(float x,float y,float w,float h,float angle=0)
                    {
                        Block(glyph,"Mark",new Vector3(x,y,-.022f),new Vector3(w,h,.003f),Mint)
                            .transform.localRotation=Quaternion.Euler(0,0,angle);
                    }
                    if(i==1) { Bar(0,0,.009f,.065f); Bar(-.016f,0,.041f,.012f,36); Bar(.016f,0,.041f,.012f,-36); }
                    if(i==2) { Bar(-.018f,0,.012f,.055f,30); Bar(.018f,0,.012f,.055f,-30); Bar(0,.02f,.055f,.009f); }
                    if(i==5) { Bar(0,0,.065f,.006f,35); Bar(-.024f,-.016f,.02f,.02f); Bar(.024f,.016f,.02f,.02f); }
                }
            }
        }

        void PaintPlay()
        {
            if(Time.unscaledTime>=expires) armed=-1;
            int done=0;
            for(int i=0;i<6;i++)
            {
                bool earned=Stamps[i]!=null && Profile?.HasFlag(Stamps[i])==true;
                if(earned) done++;
                var color=armed==i ? new Color(.78f,.37f,.06f) : earned ? Teal : Ink;
                activities[i].transform.GetChild(0).GetComponent<Renderer>().sharedMaterial=Shade(color);
            }
            pageInfo.text=Time.unscaledTime<noticeUntil ? notice : armed>=0 ?
                Tasks[armed]+"   /   Tap again to go" : "LODGE   "+done+" / 5   +   Arena free play";
        }

        bool TripBlocked()
        {
            var table=FindFirstObjectByType<ConquestTableRuntime>();
            return ConquestSession.Pending!=null || PvpNetHub.IsOnline || (table && table.BusyForTravel);
        }

        void Pick(int id)
        {
            if(!PlayEnabled || page!=4 || TravelCoordinator.IsTravelling) return;
            string dest=Destination(id);
            string here=SceneManager.GetActiveScene().name;
            bool blocked=TripBlocked();
            if(blocked || !Application.CanStreamedLevelBeLoaded(dest) || !ReferenceEquals(menuOwner,Profile))
            {
                armed=-1;
                notice=blocked?"Finish mission or leave room first":"Unavailable / reopen menu";
                noticeUntil=Time.unscaledTime+3;
                PaintPlay();
                return;
            }
            noticeUntil=0;
            if(armed!=id || Time.unscaledTime>=expires)
            {
                armed=id; expires=Time.unscaledTime+6;
                PaintPlay(); return;
            }
            armed=-1;
            if(LessonIds[id]!=0)
            {
                if(!ProfileReady(id)) return;
                confirmLesson=LessonIds[id]; confirmUntil=Time.unscaledTime+1;
                Teach(LessonIds[id]); return;
            }
            StopLesson();
            ClearPending();
            CloseMenu("play");
            if(here!=dest)
            {
                FlightSignals.DockRequested?.Invoke();
                TravelCoordinator.TravelTo(dest);
            }
        }

        bool ProfileReady(int id)
        {
            if(Profile!=null && (!InLab || Ready(LessonIds[id]))) return true;
            notice="Station unavailable";
            noticeUntil=Time.unscaledTime+3;
            PaintPlay();
            return false;
        }
    }
}
