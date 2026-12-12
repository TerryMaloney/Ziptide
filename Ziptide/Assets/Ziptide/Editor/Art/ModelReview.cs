#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace Ziptide.Editor.Art
{
    // Render only existing mesh data. Never instantiate gameplay scripts or change the active scene.
    public static class ModelReview
    {
        const int Size = 640;
        struct Part
        {
            public Mesh mesh;
            public Matrix4x4 matrix;
            public Material[] materials;
        }

        [Serializable]
        class Report
        {
            public string source;
            public Vector3 metres;
            public int renderers, triangles, submeshes, materials, missingSlots, lodGroups, skinned;
            public string scope = "Active enabled meshes, LOD0, world orientation; not measured GPU draw calls.";
        }

        [MenuItem("Ziptide/Art/Review selected models")]
        public static void Review()
        {
            var roots = Selection.gameObjects;
            if (roots.Length == 0)
            {
                Debug.LogWarning("Select model assets, prefabs or scene objects to review.");
                return;
            }
            var folder = Path.GetFullPath(Path.Combine(Application.dataPath,"../Builds/ModelReview",
                DateTime.UtcNow.ToString("yyyyMMdd-HHmmss-fff")));
            Directory.CreateDirectory(folder);
            int i=0;
            foreach(var root in roots)
            {
                string name = System.Text.RegularExpressions.Regex.Replace(root.name,@"[^a-zA-Z0-9_-]", "_");
                try { Capture(root,Path.Combine(folder,(++i).ToString("D2")+"-"+name)); }
                catch(Exception ex) { Debug.LogError("Model review failed for "+root.name+": "+ex); }
            }
            Debug.Log("ZIPTIDE: MODEL_REVIEW "+folder);
            if (!Application.isBatchMode) EditorUtility.RevealInFinder(folder);
        }

        static void Capture(GameObject root,string path)
        {
            var report = new Report { source = AssetDatabase.GetAssetPath(root) };
            if(string.IsNullOrEmpty(report.source)) report.source=root.scene.path+" / "+root.name;
            var skip = new HashSet<Renderer>();
            var first = new HashSet<Renderer>();
            foreach(var group in root.GetComponentsInChildren<LODGroup>(true))
            {
                report.lodGroups++;
                var levels=group.GetLODs();
                for(int i=0;i<levels.Length;i++)
                    foreach(var r in levels[i].renderers) (i==0 ? first : skip).Add(r);
            }
            skip.ExceptWith(first);
            var parts=new List<Part>();
            var materials=new HashSet<Material>();
            var baked=new List<Mesh>();
            var bounds=new Bounds();
            try
            {
                foreach(var r in root.GetComponentsInChildren<Renderer>())
                {
                    if(!r.enabled || skip.Contains(r)) continue;
                    Mesh mesh;
                    if(r is SkinnedMeshRenderer skin && skin.sharedMesh)
                    {
                        mesh=new Mesh();
                        baked.Add(mesh);
                        skin.BakeMesh(mesh,false);
                        report.skinned++;
                    }
                    else if(r is MeshRenderer && r.TryGetComponent<MeshFilter>(out var filter)) mesh=filter.sharedMesh;
                    else continue;
                    if(!mesh || mesh.vertexCount==0) continue;
                    var mat=r.sharedMaterials;
                    var matrix=r.transform.localToWorldMatrix;
                    var b=mesh.bounds;
                    for(int i=0;i<8;i++)
                    {
                        var point=matrix.MultiplyPoint3x4(b.center+Vector3.Scale(b.extents,
                            new Vector3((i&1)==0?-1:1,(i&2)==0?-1:1,(i&4)==0?-1:1)));
                        if(parts.Count==0 && i==0) bounds=new Bounds(point,Vector3.zero);
                        else bounds.Encapsulate(point);
                    }
                    for(int i=0;i<mesh.subMeshCount;i++)
                    {
                        report.submeshes++;
                        if(mesh.GetTopology(i)==MeshTopology.Triangles)
                            report.triangles+=(int)(mesh.GetIndexCount(i)/3);
                        if(i>=mat.Length || !mat[i] || !mat[i].shader) report.missingSlots++;
                        else materials.Add(mat[i]);
                    }
                    parts.Add(new Part{mesh=mesh,matrix=matrix,materials=mat});
                }
                if(parts.Count==0) throw new InvalidOperationException("No visible mesh found.");
                report.renderers=parts.Count;
                report.metres=bounds.size;
                report.materials=materials.Count;
                File.WriteAllText(path+".json",JsonUtility.ToJson(report,true));
                if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Null) Sheet(path,parts,bounds);
            }
            finally { foreach(var m in baked) Object.DestroyImmediate(m); }
        }

        static void Sheet(string path,List<Part> parts,Bounds bounds)
        {
            var preview=new PreviewRenderUtility();
            var old=RenderTexture.active;
            Texture2D sheet=null;
            Material fallback=null;
            try
            {
                sheet=new Texture2D(Size*2,Size*2,TextureFormat.RGB24,false);
                fallback=new Material(Shader.Find("Hidden/InternalErrorShader"));
                var cam=preview.camera;
                cam.clearFlags=CameraClearFlags.Color;
                cam.backgroundColor=new Color(.06f,.085f,.12f);
                cam.orthographic=true;
                float radius=Mathf.Max(.05f,bounds.extents.magnitude);
                cam.nearClipPlane=.01f;
                cam.farClipPlane=radius*8+1;
                preview.ambientColor=new Color(.34f,.36f,.4f);
                preview.lights[0].intensity=1.6f;
                preview.lights[1].intensity=.85f;
                // Front (+Z), right (+X), back, elevated three-quarter. Identical scale per sheet.
                Vector3[] views={Vector3.forward,Vector3.right,Vector3.back,new Vector3(.85f,.5f,1).normalized};
                var thumb=RenderTexture.GetTemporary(Size,Size,0);
                try
                {
                    for(int i=0;i<4;i++)
                    {
                        Texture image=null;
                        preview.BeginPreview(new Rect(0,0,Size,Size),GUIStyle.none);
                        try
                        {
                            cam.orthographicSize=radius*1.07f;
                            cam.transform.SetPositionAndRotation(bounds.center+views[i]*radius*3,
                                Quaternion.LookRotation(-views[i],Vector3.up));
                            preview.lights[0].transform.rotation=cam.transform.rotation*Quaternion.Euler(32,-32,0);
                            preview.lights[1].transform.rotation=cam.transform.rotation*Quaternion.Euler(-12,122,0);
                            foreach(var p in parts)
                                for(int j=0;j<p.mesh.subMeshCount;j++)
                                    preview.DrawMesh(p.mesh,p.matrix,j<p.materials.Length && p.materials[j] ?
                                        p.materials[j] : fallback,j);
                            preview.Render(true);
                        }
                        finally { image=preview.EndPreview(); }
                        if (!image) throw new InvalidOperationException("No preview image.");
                        Graphics.Blit(image,thumb);
                        RenderTexture.active=thumb;
                        sheet.ReadPixels(new Rect(0,0,Size,Size),i%2*Size,(1-i/2)*Size,false);
                        RenderTexture.active=old;
                    }
                }
                finally { RenderTexture.active=old; RenderTexture.ReleaseTemporary(thumb); }
                sheet.Apply(false);
                File.WriteAllBytes(path+".png",sheet.EncodeToPNG());
            }
            finally
            {
                RenderTexture.active=old;
                preview.Cleanup();
                if(fallback) Object.DestroyImmediate(fallback);
                if(sheet) Object.DestroyImmediate(sheet);
            }
        }
    }
}
#endif
