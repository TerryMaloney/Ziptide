using System.Collections.Generic;
using UnityEngine;

namespace Ziptide.Gameplay
{
    /// <summary>One locally owned shell, grouped by finish. No gameplay colliders.</summary>
    public sealed class FoundryShell : MonoBehaviour
    {
        readonly List<Vector3> points = new List<Vector3>();
        readonly List<int>[] groups = { new List<int>(), new List<int>(), new List<int>() };
        Mesh mesh;
        static Material[] palette;
        static int users;

        public static FoundryShell At(Transform parent, Vector3 local, float size = 1)
        {
            var root = new GameObject("Foundry | casing").transform;
            root.SetParent(parent,false);
            root.localPosition=local;
            root.localScale=Vector3.one*size;
            return root.gameObject.AddComponent<FoundryShell>();
        }

        // Each pair is (radius, height), ordered bottom to top.
        public void Lathe(int finish, Vector3 origin, Quaternion rotation, params float[] profile)
        {
            const int count=20;
            var indices=groups[finish];
            for(int row=0;row<profile.Length;row+=2)
            {
                int start=points.Count;
                for(int i=0;i<count;i++)
                {
                    float angle=i*Mathf.PI*2/count;
                    float radius=profile[row];
                    points.Add(origin+rotation*new Vector3(radius*Mathf.Cos(angle),profile[row+1],radius*Mathf.Sin(angle)));
                    if(row==0) continue;
                    int a=start+i,b=start+(i+1)%count;
                    indices.Add(a-count); indices.Add(a); indices.Add(b);
                    indices.Add(a-count); indices.Add(b); indices.Add(b-count);
                }
            }
        }

        public void Drum(int finish,Vector3 a,Vector3 b,float radius)
        {
            float h=Vector3.Distance(a,b);
            Lathe(finish,a,Quaternion.FromToRotation(Vector3.up,b-a),0,0,radius*.85f,0,radius,h*.12f,radius,h*.88f,radius*.85f,h,0,h);
        }

        /// <summary>Elliptical hull stations: half-width, half-height, forward distance.
        /// Order aft to bow, closing each end with a zero radius station.</summary>
        public void Loft(int finish, Vector3 centre, params Vector3[] stations)
        {
            const int sides = 12;
            var triangles = groups[finish];
            for (int row = 0; row < stations.Length; ++row)
            {
                var section = stations[row];
                int start = points.Count;
                for (int i = 0; i < sides; ++i)
                {
                    float a = i * (2 * Mathf.PI / sides);
                    points.Add(centre + new Vector3(Mathf.Cos(a) * section.x,
                        Mathf.Sin(a) * section.y, section.z));
                    if (row == 0) continue;
                    int l = start + i, r = start + (i + 1) % sides;
                    if (stations[row - 1].x > 0)
                    {
                        triangles.Add(l - sides); triangles.Add(r - sides); triangles.Add(l);
                    }
                    if (section.x > 0)
                    {
                        triangles.Add(l); triangles.Add(r - sides); triangles.Add(r);
                    }
                }
            }
        }

        public void Seal()
        {
            if (points.Count==0 || mesh) return;
            var lit=Shader.Find("Universal Render Pipeline/Lit");
            var glow=Shader.Find("Universal Render Pipeline/Unlit");
            if(!lit || !glow) return;
            if(palette==null || !palette[0])
            {
                palette=new [] { new Material(lit){color=new Color(.115f,.18f,.23f)},
                    new Material(lit){color=new Color(.95f,.46f,.115f)},
                    new Material(glow){color=new Color(.21f,1f,.91f)} };
                for(int i=0;i<2;i++) {palette[i].SetFloat("_Metallic",.32f);palette[i].SetFloat("_Smoothness",.46f);}
            }
            users++;
            mesh=new Mesh{name="Foundry turned shell"};
            mesh.SetVertices(points);
            var mats=new List<Material>();
            for(int i=0;i<3;i++) if(groups[i].Count>0)
            {
                mats.Add(palette[i]);
                mesh.subMeshCount=mats.Count;
                mesh.SetTriangles(groups[i],mats.Count-1);
                groups[i].Clear();
            }
            points.Clear();
            mesh.RecalculateNormals();
            mesh.UploadMeshData(true);
            gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;
            var renderer=gameObject.AddComponent<MeshRenderer>();
            renderer.sharedMaterials=mats.ToArray();
            renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
        }

        void OnDestroy()
        {
            if(!mesh) return;
            Destroy(mesh);
            if(--users==0){foreach(var material in palette) Destroy(material);palette=null;}
        }
    }
}
