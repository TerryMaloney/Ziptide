using UnityEngine;

namespace Ziptide.Gameplay
{
    /// <summary>One private property block; never edit the atlas material.</summary>
    public sealed class SpikeStalkerHitReactionRuntime : MonoBehaviour
    {
        static readonly int Base=Shader.PropertyToID("_BaseColor"), Glow=Shader.PropertyToID("_EmissionColor");
        MaterialPropertyBlock block;
        SkinnedMeshRenderer skin;
        SkinnedMeshRenderer[] skins;
        public Texture2D overheated;
        public LineRenderer beacon;
        static readonly int Map=Shader.PropertyToID("_BaseMap");
        float remaining,charge;
        public void Charge(float level)
        {
            if(Mathf.Approximately(level,charge)) return;
            charge=Mathf.Clamp01(level);
            if(beacon)
            {
                beacon.enabled=charge>.03f;
                beacon.startWidth=.035f+.18f*charge*charge;
                beacon.endWidth=beacon.startWidth;
            }
            if(!skin) skin=GetComponentInChildren<SkinnedMeshRenderer>(true);
            if(!skin) return;
            block ??= new MaterialPropertyBlock();
            skin.GetPropertyBlock(block);
            Paint(Mathf.SmoothStep(0,1,remaining/.42f));
        }
        public void Impact()
        {
            if(!skin) skin=GetComponentInChildren<SkinnedMeshRenderer>(true);
            if(!skin) return;
            block ??= new MaterialPropertyBlock();
            skin.GetPropertyBlock(block);
            if(TryGetComponent<SpikeStalkerCombatRuntime>(out var bot)) bot.ImpactPose();
            remaining=.42f;
            Paint(1);
        }
        void Update()=>Cool(Time.deltaTime);
        public void Cool(float dt)
        {
            if(remaining<=0 || !skin) return;
            remaining=Mathf.Max(0,remaining-dt);
            Paint(Mathf.SmoothStep(0,1,remaining/.42f));
        }
        void Paint(float heat)
        {
            if(overheated)
            {
                block.SetTexture(Map,heat>.26f ? overheated : skin.sharedMaterial.GetTexture(Map));
                block.SetColor(Base,Color.white);
            }
            else block.SetColor(Base,Color.Lerp(Color.white,new Color(1.85f,.42f,.12f),heat));
            block.SetColor(Glow,new Color(3.4f,1.35f,.15f,0)*charge*(1-heat)+Color.Lerp(new Color(1.1f,.45f,.10f),new Color(4.5f,.95f,.18f),heat));
            if(skins==null) skins=GetComponentsInChildren<SkinnedMeshRenderer>(true);
            foreach(var target in skins) if(target) target.SetPropertyBlock(block);
        }
        void OnDisable(){if(beacon) beacon.enabled=false;charge=0;if(skin && block!=null) Paint(0); remaining=0;}
    }
}
