using UnityEngine;
using Ziptide.Multiplayer.Augments;

namespace Ziptide.Gameplay
{
    public sealed class JetPackView : MonoBehaviour
    {
        readonly Transform[] bars=new Transform[5], vents=new Transform[2], pods=new Transform[2];
        readonly Renderer[] glow=new Renderer[2];
        readonly Quaternion[] shut=new Quaternion[2], idle=new Quaternion[2];
        Renderer ring;
        MaterialPropertyBlock block;
        static readonly int Emission=Shader.PropertyToID("_EmissionColor");
        void Bind()
        {
            block=new MaterialPropertyBlock();
            foreach(var t in GetComponentsInChildren<Transform>(true))
            {
                string n=t.name;
                int i=n.EndsWith("_R")?1:0;
                if(n.StartsWith("Gauge_") && int.TryParse(n.Substring(6),out int j) && j>=0 && j<5) bars[j]=t;
                if(n.StartsWith("Vent_")) {vents[i]=t; shut[i]=t.localRotation;}
                if(n.StartsWith("Turbine_")) {pods[i]=t; idle[i]=t.localRotation;}
                if(n.StartsWith("NozzleGlow_")) glow[i]=t.GetComponent<Renderer>();
                if(n=="StatusRing") ring=t.GetComponent<Renderer>();
            }
        }
        public static void Apply(GameObject obj,JetBurn jet)
        {
            if(!obj.TryGetComponent<JetPackView>(out var view)) view=obj.AddComponent<JetPackView>();
            if(view.block==null) view.Bind();
            view.Draw(jet);
        }
        void Draw(JetBurn jet)
        {
            int count=Mathf.CeilToInt((1-jet.Heat)*5);
            for(int i=0;i<5;i++) if(bars[i] && bars[i].gameObject.activeSelf!=(i<count)) bars[i].gameObject.SetActive(i<count);
            block.SetColor(Emission,Color.white*(.1f+jet.Heat*2f));
            for(int i=0;i<2;i++)
            {
                if(glow[i]) glow[i].SetPropertyBlock(block);
                if(vents[i]) vents[i].localRotation=shut[i]*Quaternion.Euler(jet.Locked?70:0,0,0);
                if(pods[i]) pods[i].localRotation=idle[i]*Quaternion.Euler(jet.Burning?8:0,0,0);
            }
            if(ring){
                block.SetColor(Emission,jet.Locked?Color.black:Color.white*(jet.Heat>=.72f?1+.9f*Mathf.Sin(Time.time*12):1));
                ring.SetPropertyBlock(block);
            }
        }
    }
}
