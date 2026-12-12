using UnityEngine;
using Ziptide.Content;

namespace Ziptide.Ship
{
    /// <summary>Seat-fixed flight director. One mesh, one material; no runtime colliders.</summary>
    public sealed class ApproachGauge : MonoBehaviour
    {
        readonly Vector3[] vertices=new Vector3[36];
        readonly Color[] colors=new Color[36];
        Mesh mesh;
        Material paint;
        MeshRenderer display;

        void Awake()
        {
            var shader=Resources.Load<Shader>("FlightGauge");
            if(!shader) return;
            paint=new Material(shader);
            mesh=new Mesh { name="ApproachGauge" };
            mesh.MarkDynamic();
            mesh.vertices=vertices;
            var indices=new int[54];
            for(int i=0;i<9;i++)
            {
                int t=i*6,n=i*4;
                indices[t]=indices[t+3]=n;
                indices[t+1]=n+1;
                indices[t+2]=indices[t+4]=n+2;
                indices[t+5]=n+3;
            }
            mesh.triangles=indices;
            mesh.bounds=new Bounds(Vector3.zero,Vector3.one);
            gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;
            display=gameObject.AddComponent<MeshRenderer>();
            display.sharedMaterial=paint;
            display.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            display.receiveShadows=false;
            Hide();
        }
        void Bar(int i,float x,float y,float w,float h,Color color)
        {
            int n=i*4;
            float depth=-i*.001f;
            vertices[n]=new Vector3(x-w,y-h,depth);
            vertices[n+1]=new Vector3(x-w,y+h,depth);
            vertices[n+2]=new Vector3(x+w,y+h,depth);
            vertices[n+3]=new Vector3(x+w,y-h,depth);
            for(int k=0;k<4;k++) colors[n+k]=color;
        }

        public void Show(FlightState ship,FlightParams p,Vector3 gate,bool caution)
        {
            if(!display) return;
            display.enabled=true;
            var d=Quaternion.Inverse(FlightModel.Orientation(ship))*(gate-ship.position);
            float x=Mathf.Clamp(d.x/Mathf.Max(6,d.z),-.5f,.5f)*.36f;
            float y=Mathf.Clamp(d.y/Mathf.Max(6,d.z),-.3f,.3f)*.36f;
            var amber=new Color(1,.55f,.09f);
            var c=caution || d.z<0 ? amber : d.x*d.x+d.y*d.y<9 ? Color.green : Color.cyan;
            Bar(0,-.04f,0,.02f,.002f,Color.white);
            Bar(1,.04f,0,.02f,.002f,Color.white);
            Bar(2,0,.026f,.002f,.01f,Color.white);
            Bar(3,0,-.026f,.002f,.01f,Color.white);
            Bar(4,x,y,.015f,.004f,c);
            Bar(5,x,y,.004f,.015f,c);
            Bar(6,0,-.145f,.18f,.005f,new Color(.14f,.22f,.28f));
            float fill=.18f*Mathf.Clamp01(Mathf.Abs(ship.speed)/Mathf.Max(1,p.maxSpeed*p.boostMultiplier));
            Bar(7,fill-.18f,-.145f,fill,.005f,ship.speed<0 ? amber : Color.cyan);
            Bar(8,.36f/Mathf.Max(1,p.boostMultiplier)-.18f,-.145f,.003f,.012f,Color.white);
            mesh.vertices=vertices;
            mesh.colors=colors;
        }
        public void Hide() { if(display) display.enabled=false; }
        void OnDestroy()
        {
            if(mesh) Destroy(mesh);
            if(paint) Destroy(paint);
        }
    }
}
