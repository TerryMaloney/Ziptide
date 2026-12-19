using UnityEngine;
using Ziptide.Content;
using Ziptide.Content.Automation;
using Ziptide.Core;

namespace Ziptide.Gameplay
{
    // Delivery tickets live in the same profile snapshot as the crop and payout.
    // Only one physical pod at a time. Removing a tile or reloading retries that ticket.
    public static class BloomDelivery
    {
        public const string Pod = "bloomworks_pod";
        const string Prefix = "bloomworks:pending:";
        public static int Pending(PlayerProfile p)
        {
            int count=0;
            foreach (var f in p.flags)
                if (f != null && f.StartsWith(Prefix, System.StringComparison.Ordinal)) count++;
            return count;
        }

        public static void Queue(PlayerProfile p)
        {
            p.SetFlag(Prefix + System.Guid.NewGuid().ToString("N"));
        }

        public static bool Pump(PlayerProfile p, BeltLattice line)
        {
            int received=line.DrainSunk(Pod);
            var ticket=p.flags.Find(f=>f != null && f.StartsWith(Prefix,System.StringComparison.Ordinal));
            if (ticket==null) return false;
            if (received>0)
            {
                if (RewardRouter.Grant(p,LedgerSource.Factory,"spore",1,"bloom_delivery","sandbox_bloom")<=0)
                    return false;
                p.ClearFlag(ticket);
                FieldRewards.Deliver(p);
                return true;
            }
            for(int i=0;i<line.Items.Count;i++)
                if(line.Items[i].ResourceId==Pod) return false;
            line.TryEmit(0,0,Pod);
            return false;
        }
    }

    public sealed class BloomWorks : MonoBehaviour
    {
        BeltFloorRuntime line;
        public BeltFloorRuntime Line => line;
        public GardenPlotRuntime Planter { get; private set; }
        public int Delivered { get; private set; }
        public BeltDispenserRuntime Dispenser { get; private set; }
        TextMesh status, routeHint;
        int lastGap = -1;
        float nextCheck, paidUntil, lastAdvance;
        int lastCell = -1;

        GameObject Child(string id,Vector3 local)
        {
            var go=new GameObject(id);
            go.transform.SetParent(transform,false);
            go.transform.localPosition=local;
            return go;
        }

        void Start()
        {
            var plot=Child("Dew bulb",new Vector3(0,0,0)).AddComponent<GardenPlotRuntime>();
            Planter=plot;
            plot.Init(new GardenSpawnDefinition {id="sandbox_bloom",plantId="dew_bulb"},gameObject.scene.name);
            plot.Harvested += BloomDelivery.Queue;
            var baseGo=GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            baseGo.name="Hydroponics";
            baseGo.transform.SetParent(transform,false);
            baseGo.transform.localPosition=new Vector3(0,-.37f,0);
            baseGo.transform.localScale=new Vector3(1.06f,.31f,1.06f);
            ItemFactory.ApplyURPColor(baseGo,new Color(.08f,.29f,.32f));
            // Shelf under the watering can, outside the belt grid.
            var shelf=GameObject.CreatePrimitive(PrimitiveType.Cube);
            shelf.transform.SetParent(transform,false);
            shelf.transform.localPosition=new Vector3(.78f,-.09f,0);
            shelf.transform.localScale=new Vector3(.55f,.1f,.54f);
            ItemFactory.ApplyURPColor(shelf,new Color(.13f,.33f,.37f));
            line=Child("Spore express",new Vector3(1.1f,0,-.9f)).AddComponent<BeltFloorRuntime>();
            line.floorId="sandbox_bloom_line";
            line.width=6; line.depth=3; line.cellSize=.6f;
            line.AuthorPort(0,0,BeltDir.East);
            for(int i=1;i<5;i++) line.AuthorBelt(i,0,BeltDir.East);
            // No generic payout: only BloomDelivery can redeem these pods.
            line.AuthorSink(5,0,"");
            Dispenser=Child("Spare tiles",new Vector3(4.95f,-.68f,.28f)).AddComponent<BeltDispenserRuntime>();
            status=Child("Dispatch",new Vector3(2.9f,1.03f,-.6f)).AddComponent<TextMesh>();
            routeHint=Child("Repair here",Vector3.zero).AddComponent<TextMesh>();
            routeHint.anchor=TextAnchor.MiddleCenter;
            routeHint.alignment=TextAlignment.Center;
            routeHint.characterSize=.006f;
            routeHint.fontSize=48;
            routeHint.color=new Color(1,.73f,.16f);
            status.anchor=TextAnchor.MiddleCenter;
            status.alignment=TextAlignment.Center;
            status.characterSize=.009f; status.fontSize=56;
            Debug.Log("ZIPTIDE: BLOOMWORKS_READY");
        }

        bool firstDelivery;
        void Update()
        {
            if (Time.time<nextCheck || line.Lattice==null) return;
            nextCheck=Time.time+.2f;
            var p=SaveSystem.Instance!=null ? SaveSystem.Instance.Profile : null;
            if (p==null) return;
            var grid=line.Lattice;
            int gap=FieldLesson.Gap(grid);
            if(gap>0 && FieldLesson.ReachesDepot(grid)) gap=0;
            if(lastGap!=gap)
            {
                lastGap=gap;
                routeHint.gameObject.SetActive(gap>0);
                Debug.Log("ZIPTIDE: BLOOM_ROUTE gap="+gap);
            }
            if(gap>0)
            {
                routeHint.transform.position=line.GridToWorld(gap,0)+Vector3.up*(.4f+.045f*Mathf.Sin(Time.time*4));
                routeHint.text="ARROW TO GOLD\n  v  ";
                if(Camera.main) routeHint.transform.rotation=Quaternion.LookRotation(routeHint.transform.position-Camera.main.transform.position);
            }
            bool newGrower=!p.HasFlag(FieldRewards.FirstDelivery);
            if (BloomDelivery.Pump(p,grid))
            {
                firstDelivery=newGrower;
                if(firstDelivery) Debug.Log("ZIPTIDE: FIELD_REWARD harvest_sense glass_reed");
                Delivered++;
                paidUntil=Time.time+4;
                Debug.Log("ZIPTIDE: BLOOM_DELIVERED spore=1");
            }
            int pending=BloomDelivery.Pending(p);
            int cell=grid.Items.Count==0 ? -1 : grid.Items[0].Z*line.width+grid.Items[0].X;
            if(cell!=lastCell || pending==0) lastAdvance=Time.time;
            lastCell=cell;
            bool jam=pending>0 && Time.time-lastAdvance>2;
            status.color=jam ? new Color(1,.6f,.18f) : new Color(.48f,1,.86f);
            status.text="BLOOMWORKS   /   "+p.GetResource("spore").ToString("0.##")+" SPORES\n"+
                (gap>0 ? "Grab tile  >  turn arrow to GOLD\nRelease over the marker" : jam ? "Pod waiting / check blue to gold" :
                 Time.time<paidUntil ? (firstDelivery ? "+1 spore   /   Glass Reed\nHarvest Sense unlocked" : "Delivered  +1 spore") :
                 pending>0 ? "In transit   /   "+pending+" left" :
                 "Plant  >  Water  >  Harvest\nDeliver a pod for +1 spore");
            var cam=Camera.main;
            if(cam!=null) status.transform.rotation=Quaternion.LookRotation(status.transform.position-cam.transform.position);
        }
    }
}
