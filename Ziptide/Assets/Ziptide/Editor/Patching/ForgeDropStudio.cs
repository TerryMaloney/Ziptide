using System;
using System.Collections.Generic;
using System.Linq;
using System.IO;
using UnityEditor;
using UnityEngine;
using Ziptide.Content;

namespace Ziptide.Editor.Patching
{
    public sealed class ForgeDropStudio : EditorWindow
    {
        const string Folder="Assets/Ziptide/Editor/ForgeDrafts";
        readonly List<ForgeDrop> plan=new List<ForgeDrop>();
        string district="", report="Select templates in Project. Use a single city to pick a district.";
        Vector2 scroll;
        ScriptableObject preview;
        UnityEditor.Editor inspector;
        int selected;
        bool writable;
        string changes;

        [MenuItem("Ziptide/Forge/Drop Studio")]
        public static void Open() => GetWindow<ForgeDropStudio>("Drop Studio");

        void OnDisable() => Clear();
        void Clear()
        {
            writable=false;
            if(inspector) DestroyImmediate(inspector);
            if(preview) DestroyImmediate(preview);
            foreach(var d in plan) if(d && !EditorUtility.IsPersistent(d)) DestroyImmediate(d);
            plan.Clear();
            selected=0;
        }

        void OnGUI()
        {
            EditorGUILayout.LabelField("FORGE   /   DROP STUDIO",EditorStyles.boldLabel);
            var sources=Selection.objects.OfType<ScriptableObject>().OrderBy(x=>AssetDatabase.GetAssetPath(x)).ToArray();
            var city=sources.OfType<CityLayoutDefinition>().FirstOrDefault();
            if(city)
            {
                var ids=city.districts.Where(d=>d!=null).Select(d=>d.id).ToArray();
                if(ids.Length>0) district=ids[EditorGUILayout.Popup("District",Math.Max(0,Array.IndexOf(ids,district)),ids)];
            }
            if(GUILayout.Button("Preview selection  ("+sources.Length+")")) Run(()=>Plan(sources));
            EditorGUILayout.HelpBox(report,MessageType.Info);
            if(plan.Count==0) return;
            if(writable && GUILayout.Button("Save reviewed batch as editor drafts")) Run(Save);
            int choice=EditorGUILayout.Popup("Inspect",selected,plan.Select(x=>x.variantId).ToArray());
            if(choice!=selected) Run(()=>Inspect(choice));
            if(!inspector || plan.Count==0) return;
            if(preview is CityLayoutDefinition && GUILayout.Button("Compare districts in new unsaved scene"))
                Run(()=>Compare(plan[selected]));
            if(plan.Count==0) return;
            if(preview is CityLayoutDefinition && EditorUtility.IsPersistent(plan[selected]) &&
                GUILayout.Button("Apply saved district look to source (Undo available)"))
                Run(()=>ApplyDistrict(plan[selected]));
            if(plan.Count==0) return;
            EditorGUILayout.LabelField(plan[selected].Describe());
            EditorGUILayout.ObjectField("Original",plan[selected].source,typeof(ScriptableObject),false);
            scroll=EditorGUILayout.BeginScrollView(scroll);
            using(new EditorGUI.DisabledScope(true))
            {
                EditorGUILayout.TextArea(changes);
                inspector.OnInspectorGUI();
            }
            EditorGUILayout.EndScrollView();
        }

        void Run(Action action)
        {
            try { action(); }
            catch(Exception ex) { Clear(); report=ex.Message; }
        }

        static string PathFor(ForgeDrop d) => Folder+"/"+d.source.GetType().Name+"_"+d.variantId+"_"+d.sourceHash+".asset";

        void Plan(ScriptableObject[] sources)
        {
            Clear();
            if(sources.Length==0) throw new InvalidOperationException("Select one or more definition assets.");
            var paths=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach(var s in sources)
            {
                if(s is ForgeDrop existing) { plan.Add(existing); continue; }
                if(!EditorUtility.IsPersistent(s)) throw new InvalidOperationException("Save templates first.");
                foreach(ForgeDrop.Edition style in Enum.GetValues(typeof(ForgeDrop.Edition)))
                {
                    var d=CreateInstance<ForgeDrop>();
                    plan.Add(d);
                    d.Bind(s,style,district);
                    if(!paths.Add(PathFor(d))) throw new InvalidOperationException("Duplicate output: "+d.variantId);
                }
            }
            foreach(var d in plan) DestroyImmediate(d.Resolve());
            writable=plan.All(x=>!EditorUtility.IsPersistent(x));
            report=plan.Count+" checked. "+(writable ? "Review each alternative below. No runtime changes." : "Saved draft review only.");
            Inspect(0);
        }

        void Inspect(int i)
        {
            selected=i;
            if(inspector) DestroyImmediate(inspector);
            if(preview) DestroyImmediate(preview);
            preview=plan[i].Resolve();
            changes=Diff(plan[i].source,preview);
            inspector=UnityEditor.Editor.CreateEditor(preview);
            scroll=Vector2.zero;
        }

        public static string Diff(ScriptableObject a, ScriptableObject b)
        {
            using var from=new SerializedObject(a);
            using var to=new SerializedObject(b);
            var lines=new List<string>();
            var p=from.GetIterator();
            while(p.NextVisible(true))
            {
                if(p.propertyType==SerializedPropertyType.Generic || p.propertyPath=="m_Script") continue;
                var q=to.FindProperty(p.propertyPath);
                if(q==null || SerializedProperty.DataEquals(p,q)) continue;
                lines.Add(p.propertyPath+" : "+p.boxedValue+" -> "+q.boxedValue);
            }
            return string.Join("\n",lines);
        }

        void ApplyDistrict(ForgeDrop draft)
        {
            if(EditorApplication.isPlayingOrWillChangePlaymode) throw new InvalidOperationException("Exit Play Mode first.");
            var city=(CityLayoutDefinition)draft.source;
            if(!AssetDatabase.IsOpenForEdit(city)) throw new InvalidOperationException("Layout is read-only.");
            if(!EditorUtility.DisplayDialog("Apply "+draft.edition+" to "+draft.district+"?",
                AssetDatabase.GetAssetPath(city)+"\nOnly the district palette and roof kit will change. Rebuild the scene separately. Reconcile any authored world spec before compiling it.",
                "Apply to layout","Cancel")) return;
            var copy=(CityLayoutDefinition)draft.Resolve();
            try
            {
                var src=copy.districts.Find(x=>x.id==draft.district);
                var dest=city.districts.Find(x=>x.id==draft.district);
                Undo.RecordObject(city,"Apply Forge district look");
                dest.useOverride=true;
                dest.paletteOverride=src.paletteOverride;
                dest.roofKit=src.roofKit;
                EditorUtility.SetDirty(city);
                report="Applied to "+city.name+". Undo or save the layout, then rebuild. Previous drafts now require the original layout.";
                Clear();
            }
            finally { DestroyImmediate(copy); }
        }

        // Isolated sample, not the full world bake. Same seed on both sides.
        static void Compare(ForgeDrop draft)
        {
            if(EditorApplication.isPlayingOrWillChangePlaymode) throw new InvalidOperationException("Exit Play Mode first.");
            var before=(CityLayoutDefinition)draft.source;
            var after=(CityLayoutDefinition)draft.Resolve();
            var old=UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            var rng=UnityEngine.Random.state;
            var scene=UnityEditor.SceneManagement.EditorSceneManager.NewScene(
                UnityEditor.SceneManagement.NewSceneSetup.EmptyScene,UnityEditor.SceneManagement.NewSceneMode.Additive);
            try
            {
                if(!UnityEngine.SceneManagement.SceneManager.SetActiveScene(scene))
                    throw new InvalidOperationException("Could not activate comparison scene.");
                var pair=new GameObject("Forge sample - left original, right "+draft.edition);
                var sun=new GameObject("Sample light").AddComponent<Light>();
                sun.type=LightType.Directional;
                sun.transform.rotation=Quaternion.Euler(48,-35,0);
                int side=-1;
                foreach(var kit in new[]{before,after})
                {
                    var d=kit.districts.Find(x=>x.id==draft.district);
                    var obj=new GameObject(side<0 ? "Original" : draft.variantId);
                    obj.transform.SetParent(pair.transform,false);
                    obj.transform.position=Vector3.right*(side*(d.bounds.x*.5f+4))-d.anchor;
                    UnityEngine.Random.InitState(kit.seed);
                    CityBuilder.BuildDistrict(obj.transform,kit,d);
                    side=1;
                }
                Selection.activeObject=pair;
                if(SceneView.lastActiveSceneView) SceneView.lastActiveSceneView.FrameSelected();
            }
            catch
            {
                UnityEditor.SceneManagement.EditorSceneManager.CloseScene(scene,true);
                throw;
            }
            finally
            {
                UnityEngine.Random.state=rng;
                if(old.isLoaded) UnityEngine.SceneManagement.SceneManager.SetActiveScene(old);
                DestroyImmediate(after);
            }
        }

        void Save()
        {
            if(!writable || plan.Count==0) return;
            var pending=new List<ForgeDrop>();
            foreach(var d in plan)
            {
                DestroyImmediate(d.Resolve());
                string path=PathFor(d);
                var old=AssetDatabase.LoadAssetAtPath<ForgeDrop>(path);
                if(old && old.source==d.source && old.variantId==d.variantId && old.edition==d.edition &&
                    old.sourceHash==d.sourceHash && old.district==d.district && old.unlockFlag==d.unlockFlag) continue;
                if(old || File.Exists(path) || File.Exists(path+".meta") || AssetDatabase.LoadMainAssetAtPath(path))
                    throw new IOException("Existing asset protected: "+path);
                pending.Add(d);
            }
            if(!AssetDatabase.IsValidFolder(Folder))
                AssetDatabase.CreateFolder("Assets/Ziptide/Editor","ForgeDrafts");
            var created=new List<string>();
            try
            {
                foreach(var d in pending)
                {
                    string path=PathFor(d);
                    if(File.Exists(path)) throw new IOException("Path occupied: "+path);
                    AssetDatabase.CreateAsset(d,path);
                    if(AssetDatabase.GetAssetPath(d)!=path) throw new IOException("Could not create "+path);
                    created.Add(path);
                }
            }
            catch
            {
                foreach(var path in created) AssetDatabase.DeleteAsset(path);
                throw;
            }
            writable=false;
            report=created.Count+" created, "+(plan.Count-created.Count)+" unchanged. "+Folder;
        }
    }
}
