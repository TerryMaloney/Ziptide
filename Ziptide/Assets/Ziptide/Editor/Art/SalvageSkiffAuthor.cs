#if UNITY_EDITOR
using System;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Ziptide.Editor.Art
{
    public static class SalvageSkiffAuthor
    {
        const string Dir="Assets/Ziptide/Ship/Art/SalvageSkiff/SalvageSkiff";
        const string Path="Assets/Ziptide/Resources/Vehicles/SalvageSkiffView.prefab";

        static Texture2D Map(string name,bool color=false,bool normal=false)
        {
            var path=Dir+"_"+name+".png";
            var t=(TextureImporter)AssetImporter.GetAtPath(path);
            t.textureType=normal?TextureImporterType.NormalMap:TextureImporterType.Default;
            t.sRGBTexture=color;
            t.maxTextureSize=2048;
            t.mipmapEnabled=true;
            t.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        [MenuItem("Ziptide/Art/Refresh pilot vessels")]
        public static void Refresh()
        {
            var model=(ModelImporter)AssetImporter.GetAtPath(Dir+".fbx");
            model.animationType=ModelImporterAnimationType.Legacy;
            model.importAnimation=true;
            model.addCollider=false;
            model.materialImportMode=ModelImporterMaterialImportMode.None;
            model.SaveAndReimport();
            var mat=AssetDatabase.LoadAssetAtPath<Material>(Dir+".mat");
            if (!mat)
            {
                mat=new Material(Shader.Find("Universal Render Pipeline/Lit"));
                AssetDatabase.CreateAsset(mat,Dir+".mat");
            }
            mat.enableInstancing=true;
            mat.SetTexture("_BaseMap",Map("Albedo",true));
            mat.SetTexture("_BumpMap",Map("Normal",false,true));
            mat.SetTexture("_MetallicGlossMap",Map("MetallicSmoothness"));
            mat.SetFloat("_Smoothness",1);
            mat.SetTexture("_EmissionMap",Map("Emission",true));
            mat.SetColor("_EmissionColor",new Color(3,3,3,1));
            foreach(var key in new[]{"_EMISSION","_NORMALMAP","_METALLICSPECGLOSSMAP"}) mat.EnableKeyword(key);
            mat.globalIlluminationFlags=MaterialGlobalIlluminationFlags.None;
            EditorUtility.SetDirty(mat);
            var root=new GameObject("SalvageSkiffView");
            try
            {
                var view=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Dir+".fbx"));
                view.transform.SetParent(root.transform,false);
                var renderers=view.GetComponentsInChildren<Renderer>(true);
                foreach(var r in renderers)
                {
                    r.sharedMaterials=Enumerable.Repeat(mat,Math.Max(1,r.sharedMaterials.Length)).ToArray();
                    r.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
                }
                var animation=view.GetComponentInChildren<Animation>();
                var clip=AssetDatabase.LoadAllAssetsAtPath(Dir+".fbx").OfType<AnimationClip>()
                    .First(c=>c.name.Contains("Crane_Work") && !c.name.StartsWith("__preview"));
                if (!animation) animation=view.AddComponent<Animation>();
                animation.playAutomatically=false;
                animation.clip=clip;
                animation.wrapMode=WrapMode.Once;
                if (!animation.GetClip(clip.name)) animation.AddClip(clip,clip.name);
                foreach(var t in view.GetComponentsInChildren<Transform>(true).Where(t=>t.name.StartsWith("SOCKET_")))
                    Debug.Log("SKIFF_SOCKET "+t.name+" "+t.position.ToString("F3"));
                Debug.Log("SKIFF_VIEW renderers="+renderers.Length+" clip="+clip.name+" duration="+clip.length);
                if(!PrefabUtility.SaveAsPrefabAsset(root,Path)) throw new Exception("Could not save skiff");
            }
            finally { UnityEngine.Object.DestroyImmediate(root); }
            ScrapperPrefabBuilder.BuildMenu();
        }
    }
}
#endif
