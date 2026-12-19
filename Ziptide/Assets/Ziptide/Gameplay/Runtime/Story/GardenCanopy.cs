using System.Collections.Generic;
using UnityEngine;

namespace Ziptide.Gameplay
{
    // Single double-sided leaf mesh per plant. All geometry stays outside the XR hit surface.
    public sealed class GardenCanopy : MonoBehaviour
    {
        private Mesh mesh;
        private Material leaf, fruit;
        private Transform crown;
        private Color hue;

        public void Build(string id)
        {
            var shader = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
            if (!shader) return;
            bool reed = id == "glass_reed", fern = id == "rust_fern";
            hue = reed ? new Color(.19f,.84f,1f) : fern ? new Color(1,.4f,.09f) : new Color(.52f,1,.36f);
            leaf = new Material(shader) { color = reed ? new Color(.1f,.55f,.64f) :
                fern ? new Color(.68f,.26f,.12f) : new Color(.12f,.58f,.33f) };
            fruit = new Material(shader);
            fruit.EnableKeyword("_EMISSION");
            var verts = new List<Vector3>();
            var faces = new List<int>();
            int leaves = fern ? 14 : 9;
            for (int i = 0; i < leaves; i++)
            {
                float rank = (float)i/leaves;
                var rotation = Quaternion.Euler(0,137.5f*i,0);
                int start = verts.Count;
                for (int j=0; j<=6; j++)
                {
                    float t = j/6f;
                    float half = (.003f + .078f*Mathf.Sin(Mathf.PI*t)) * (reed ? .32f : fern ? .5f : 1);
                    float y = rank*.43f + t*(reed ? .39f : .24f) - t*t*(reed ? .12f : .19f);
                    float reach = t*(reed ? .19f : .38f)*(1-.5f*rank);
                    verts.Add(rotation*new Vector3(-half,y,reach));
                    verts.Add(rotation*new Vector3(0,y+half*.38f,reach));
                    verts.Add(rotation*new Vector3(half,y,reach));
                    if (j==0) continue;
                    for(int k=0;k<2;k++)
                    {
                        int a=start+3*(j-1)+k;
                        faces.AddRange(new[]{a,a+3,a+1,a+1,a+3,a+4,a+1,a+3,a,a+4,a+3,a+1});
                    }
                }
            }
            mesh = new Mesh {name="Rosette"};
            mesh.SetVertices(verts);
            mesh.SetTriangles(faces,0);
            // Opposing faces share vertices: use upward normals instead of cancelling them.
            var normals = new Vector3[verts.Count];
            for (int i=0;i<normals.Length;i++) normals[i]=(verts[i]+Vector3.up*.4f).normalized;
            mesh.normals=normals;
            gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;
            gameObject.AddComponent<MeshRenderer>().sharedMaterial=leaf;
            Part(PrimitiveType.Cylinder,leaf,.26f).localScale=new Vector3(.035f,.26f,.035f);
            crown=Part(PrimitiveType.Sphere,fruit,.55f);
        }

        private Transform Part(PrimitiveType type,Material mat,float height)
        {
            var go=GameObject.CreatePrimitive(type);
            var col = go.GetComponent<Collider>();
            col.enabled=false;
            if (Application.isPlaying) Destroy(col);
            else DestroyImmediate(col);
            go.transform.SetParent(transform,false);
            go.transform.localPosition=Vector3.up*height;
            go.GetComponent<Renderer>().sharedMaterial=mat;
            return go.transform;
        }

        public void Grow(float t,bool ready,float scale)
        {
            if (!crown) return;
            transform.localScale=Vector3.one*(Mathf.Lerp(.18f,1,t)*scale);
            crown.localScale=new Vector3(.18f,.24f,.18f)*Mathf.Lerp(.18f,1,Mathf.InverseLerp(.35f,1,t));
            fruit.color=ready ? hue : leaf.color;
            if (fruit.HasProperty("_EmissionColor")) fruit.SetColor("_EmissionColor",ready ? hue*1.25f : Color.black);
        }

        private void OnDestroy()
        {
            if(mesh) Destroy(mesh);
            if(leaf) Destroy(leaf);
            if(fruit) Destroy(fruit);
        }
    }
}
