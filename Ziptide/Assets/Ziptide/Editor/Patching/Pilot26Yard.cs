using System;
using System.Linq;
using UnityEngine;
using UnityEditor;
using Object = UnityEngine.Object;
namespace Ziptide.Editor.Patching
{
    // Full scale, stationary inspection in the family QA sandbox only.
    internal static class Pilot26Yard
    {
        const string Folder = "Assets/Ziptide/Ship/Art/Pilot26Review/";
        [Serializable] class Shape { public string name; public float[] center, size, yaw_or_pitch; }
        [Serializable] class Shapes { public Shape[] boxes; }
        static Vector3 V(float[] p) => new Vector3(p[0],p[1],p[2]);
        static Transform Node(Transform parent,string label,Vector3 local)
        {
            var t=new GameObject(label).transform;
            t.SetParent(parent,false);t.localPosition=local;return t;
        }
        static Transform Floor(Transform parent,string id,Vector3 top,Vector3 size,Color color)
        {
            var go=GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name=id;
            go.transform.SetParent(parent,false);
            go.transform.localPosition=top-Vector3.up*size.y*.5f;
            go.transform.localScale=size;
            go.GetComponent<Renderer>().sharedMaterial=PatchMaterials.Get(color);
            return go.transform;
        }
        internal static Transform Model(Transform yard,string key,Vector3 at,float yaw)
        {
            string file=Folder+key+".fbx";
            var importer=(ModelImporter)AssetImporter.GetAtPath(file);
            if (!importer.bakeAxisConversion || importer.importAnimation)
            {
                importer.bakeAxisConversion=true;
                importer.importAnimation=false;
                importer.importCameras=false;
                importer.importLights=false;
                importer.SaveAndReimport();
            }
            var model=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(file),yard,false).transform;
            model.name="Walkthrough_"+key;
            model.localPosition=at; model.localRotation=Quaternion.Euler(0,yaw,0);
            var colors=new System.Collections.Generic.Dictionary<string,Material>();
            foreach(var r in model.GetComponentsInChildren<Renderer>(true))
            {
                var list=r.sharedMaterials;
                for(int i=0;i<list.Length;i++)
                {
                    var original=list[i];
                    string name=original ? original.name.ToLowerInvariant() : "steel";
                    if(!colors.TryGetValue(name,out var mat))
                    {
                        var tint=original && original.HasProperty("_Color") ? original.GetColor("_Color") : Color.gray;
                        bool glass=name.Contains("glass")||name.Contains("window");
                        if (glass) r.enabled=false;
                        mat=PatchMaterials.Get(tint);
                        colors[name]=mat;
                    }
                    if(name.Contains("glass")||name.Contains("window"))r.enabled=false;
                    list[i]=mat;
                }
                r.sharedMaterials=list;
                r.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
                // The FBX carries its collision proxy as a visible magenta mesh; the Contract boxes below are the real collision.
                if(r.name.StartsWith("COLLISION",StringComparison.Ordinal)) r.enabled=false;
            }
            var shapes=JsonUtility.FromJson<Shapes>(AssetDatabase.LoadAssetAtPath<TextAsset>(Folder+key+".json").text);
            var colliders=Node(model,"Contract",Vector3.zero);
            int index=0;
            foreach(var box in shapes.boxes)
            {
                var t=Node(colliders,box.name+"_"+index++,V(box.center));
                if(box.yaw_or_pitch!=null && box.yaw_or_pitch.Length==3)
                {
                    var angles=V(box.yaw_or_pitch)*Mathf.Rad2Deg;
                    t.localRotation=Quaternion.AngleAxis(angles.z,Vector3.forward)*Quaternion.AngleAxis(angles.y,Vector3.up)*Quaternion.AngleAxis(angles.x,Vector3.right);
                }
                t.gameObject.AddComponent<BoxCollider>().size=V(box.size);
            }
            if(index!=(key.StartsWith("Scrapper")?352:18)) throw new Exception("Unexpected inspection hull "+key);
            return model;
        }
        public static void Build()
        {
            const string label="__P26_FitYard";
            var old=GameObject.Find(label);
            if(old)Object.DestroyImmediate(old);
            if(Environment.GetEnvironmentVariable("ZIPTIDE_FAMILY_QA")!="1")return;
            var yard=Node(null,label,Vector3.zero);
            var steel=new Color(.18f,.24f,.28f);
            var gold=new Color(.95f,.62f,.13f);
            Floor(yard,"West apron",new Vector3(-32,0,0),new Vector3(34,.25f,30),steel);
            foreach(int side in new[]{-1,1})
            {
                Floor(yard,"Edge",new Vector3(-32,1,side*14.85f),new Vector3(34,1,.25f),steel);
                Floor(yard,"Approach",new Vector3(-16.5f,.008f,-2+side*1.45f),new Vector3(5,.008f,.11f),gold);
            }
            Floor(yard,"Edge",new Vector3(-48.85f,1,0),new Vector3(.25f,1,30),steel);
            var ship=Model(yard,"Scrapper04",new Vector3(-35f,1.20f,-2),-90);
            var ramp=ship.GetComponentsInChildren<Transform>().Single(t=>t.name=="BoardingRamp_Pivot");
            var toe=ramp.TransformPoint(new Vector3(0,0,-4.3f));
            if(Mathf.Abs(toe.y)>.025f)throw new Exception("Ramp missed ground "+toe);
            var rampSurface=ramp.gameObject.AddComponent<BoxCollider>();
            rampSurface.center=new Vector3(0,-.055f,-2.15f);
            rampSurface.size=new Vector3(3,.11f,4.3f);
            var boat=Model(yard,"Skiff",new Vector3(-21,0,7),0);
            Physics.SyncTransforms();
            Debug.Log("P26_YARD toe="+toe+" deck="+ship.position+" boat="+boat.position);
        }
    }
}