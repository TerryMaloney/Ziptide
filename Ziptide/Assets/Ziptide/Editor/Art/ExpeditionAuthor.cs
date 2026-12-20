using System;
using System.Linq;
using UnityEngine;
using UnityEditor;
using Ziptide.Gameplay;

namespace Ziptide.Editor.Art
{
    public static class ExpeditionAuthor
    {
        const string Source="Assets/Ziptide/Art/Pilot25/";
        const string Out="Assets/Ziptide/Resources/Expedition/";
        [Serializable] class Box { public string name; public Vector3 center,half,up,forward; }
        [Serializable] class Boxes { public Box[] boxes; }
        static Material Map(string folder,string id)
        {
            string path=Source+folder+"/";
            var mat=AssetDatabase.LoadAssetAtPath<Material>(path+id+".mat");
            if(mat) return mat;
            mat=new Material(Shader.Find("Universal Render Pipeline/Lit"));
            mat.enableInstancing=true;
            void Set(string suffix,string slot,string keyword=null)
            {
                string file=path+"textures/"+id+"_"+suffix+".png";
                var tx=AssetDatabase.LoadAssetAtPath<Texture2D>(file);
                if(!tx) throw new Exception(file);
                var importer=(TextureImporter)AssetImporter.GetAtPath(file);
                importer.sRGBTexture=suffix=="Albedo" || suffix=="Emission";
                importer.textureType=suffix=="Normal"?TextureImporterType.NormalMap:TextureImporterType.Default;
                importer.maxTextureSize=1024;
                importer.mipmapEnabled=true;
                var android=importer.GetPlatformTextureSettings("Android");
                android.overridden=true; android.format=TextureImporterFormat.ASTC_6x6;
                android.maxTextureSize=1024;importer.SetPlatformTextureSettings(android);
                importer.SaveAndReimport();
                mat.SetTexture(slot,AssetDatabase.LoadAssetAtPath<Texture2D>(file));
                if(keyword!=null) mat.EnableKeyword(keyword);
            }
            Set("Albedo","_BaseMap");
            Set("Normal","_BumpMap","_NORMALMAP");
            Set("MetallicSmoothness","_MetallicGlossMap","_METALLICSPECGLOSSMAP");
            if(id=="K_Glow")
            {
                Set("Emission","_EmissionMap","_EMISSION");
                mat.SetColor("_EmissionColor",Color.white);
            }
            AssetDatabase.CreateAsset(mat,path+id+".mat");
            return mat;
        }

        static GameObject Model(string folder,string id)
        {
            var root=new GameObject(id);
            var file=Source+folder+"/"+id+".fbx";
            var go=UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(file),root.transform,false);
            foreach(var r in go.GetComponentsInChildren<Renderer>(true))
            {
                if(r.name.StartsWith("COL_") || r.sharedMaterials.Any(m=>m && m.name=="COLLIDER"))
                { r.enabled=false; continue; }
                r.sharedMaterials=r.sharedMaterials.Select(m=>Map(folder,m.name)).ToArray();
                r.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            }
            Debug.Log("EX_MODEL "+id+" "+string.Join(",",go.GetComponentsInChildren<Renderer>().Select(r=>r.name)));
            return root;
        }
        static void Save(GameObject go,string name)
        {
            if(!PrefabUtility.SaveAsPrefabAsset(go,Out+name+".prefab")) throw new Exception(name);
            UnityEngine.Object.DestroyImmediate(go);
        }
        static Transform Find(GameObject go,string id)=>go.GetComponentsInChildren<Transform>(true).Single(t=>t.name==id);
        public static void Bake()
        {
            if(!AssetDatabase.IsValidFolder(Out.TrimEnd('/'))) AssetDatabase.CreateFolder("Assets/Ziptide/Resources","Expedition");
            var wreck=Model("Flats","FlatsWreck_Kit");
            var boxes=JsonUtility.FromJson<Boxes>(System.IO.File.ReadAllText(Source+"Flats/Bounds.json"));
            foreach(var b in boxes.boxes)
            {
                var child=new GameObject(b.name);
                child.transform.SetParent(wreck.transform,false);
                child.transform.localPosition=b.center;
                child.transform.localRotation=Quaternion.LookRotation(b.forward,b.up);
                child.AddComponent<BoxCollider>().size=b.half*2;
            }
            Debug.Log("EX_ZIP "+Find(wreck,"SOCKET_ZipLand").position+" top "+Find(wreck,"SOCKET_ZipTop").position);
            Save(wreck,"Wreck");
            var pump=Model("Cistern","CisternPump_Hero_v02");
            Save(pump,"Pump");
            var modules=Model("Cistern","CisternModules_v02");
            foreach(var id in new[]{"Module_PipeBells","Module_ClimbWall_4x6","Module_GlyphWall_4m","Module_FloorChannel_4x4"})
            {
                var part=Find(modules,id);
                var container=new GameObject(id);
                part.SetParent(container.transform,true);
                part.localPosition=Vector3.zero;
                Save(container,id);
            }
            UnityEngine.Object.DestroyImmediate(modules);
            AssetDatabase.SaveAssets();
            Debug.Log("EX_READY");
            SpikeAuthor.BuildV04();
        }
    }
}