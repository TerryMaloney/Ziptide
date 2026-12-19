#if UNITY_EDITOR
using UnityEngine;
using UnityEditor;
using System.Collections.Generic;

namespace Ziptide.Editor.Art
{
    public static class JetPackAuthor
    {
        const string D="Assets/Ziptide/Avatars/JetMk2/";
        static Texture2D Map(string id){
            var path=D+"textures/FoundryEquip_"+id+".png";
            var t=(TextureImporter)AssetImporter.GetAtPath(path);
            t.maxTextureSize=1024;
            t.sRGBTexture=id=="BaseColor"||id=="Emission";
            if(id=="Normal") t.textureType=TextureImporterType.NormalMap;
            t.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }
        public static void Bake(){
            var path=D+"JetKit_Mk2.fbx";
            var imp=(ModelImporter)AssetImporter.GetAtPath(path);
            imp.importAnimation=false;
            imp.materialImportMode=ModelImporterMaterialImportMode.None;
            imp.SaveAndReimport();
            var mat=AssetDatabase.LoadAssetAtPath<Material>(D+"FoundryEquip.mat");
            if(!mat) {mat=new Material(Shader.Find("Universal Render Pipeline/Lit")); AssetDatabase.CreateAsset(mat,D+"FoundryEquip.mat");}
            mat.SetTexture("_BaseMap",Map("BaseColor"));
            mat.SetTexture("_BumpMap",Map("Normal"));
            mat.SetTexture("_MetallicGlossMap",Map("MetallicSmoothness"));
            mat.SetTexture("_EmissionMap",Map("Emission"));
            mat.SetColor("_EmissionColor",Color.white);
            mat.SetFloat("_Smoothness",.8f);
            foreach(var k in new[]{"_NORMALMAP","_METALLICSPECGLOSSMAP","_EMISSION"})mat.EnableKeyword(k);
            mat.globalIlluminationFlags=MaterialGlobalIlluminationFlags.None;
            EditorUtility.SetDirty(mat);
            var root=new GameObject("JetKit");
            var model=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(path),root.transform,false);
            model.name="JetKit_Mk2";
            // Blender FBX has an extra basis rotation on grandchildren. Restore pod-local pivots.
            foreach(var t in model.GetComponentsInChildren<Transform>(true)){
                if(t.name.StartsWith("NozzleGlow_")){
                    t.localPosition=Vector3.down*.295f;
                    t.localRotation=Quaternion.identity;
                }
                if(t.name.StartsWith("SOCKET_Thrust_")){
                    t.localPosition=Vector3.down*.335f;
                    t.localRotation=Quaternion.Euler(90,0,0);
                }
            }
            Bounds b=new Bounds(Vector3.zero,Vector3.zero);
            int tris=0;
            foreach(var r in root.GetComponentsInChildren<MeshRenderer>()){
                r.sharedMaterial=mat;
                r.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
                b.Encapsulate(r.bounds);
                var m=r.GetComponent<MeshFilter>().sharedMesh;
                tris+=(int)m.GetIndexCount(0)/3;
                Debug.Log("JET_NODE "+r.name+" "+r.transform.position.ToString("F4")+" "+r.transform.eulerAngles);
            }
            Debug.Log("JET_BAKE "+tris+" "+b.min.ToString("F4")+" "+b.max.ToString("F4"));
            if(b.center.z>0)model.transform.Rotate(Vector3.up,180,Space.World);
            if(Mathf.Min(Mathf.Abs(b.min.z),Mathf.Abs(b.max.z))>.004f||tris!=7484||Mathf.Abs(b.size.y-.47f)>.04f||Mathf.Abs(b.size.x-.39f)>.04f||Mathf.Abs(b.size.z-.19f)>.04f)throw new System.Exception("Jet geometry");
            if(!PrefabUtility.SaveAsPrefabAsset(root,"Assets/Ziptide/Resources/Avatars/JetKit.prefab"))throw new System.Exception("Jet save");
            Object.DestroyImmediate(root);
            AssetDatabase.SaveAssets();
        }
    }
}
#endif
