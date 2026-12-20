using System;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Ziptide.Gameplay;

namespace Ziptide.Editor.Art
{
    public static class SpikeAuthor
    {
        const string Live="Assets/Ziptide/Art/Generated/SpikeStalker_Bot/";
        const string OldReview="Assets/Ziptide/Editor/SpikeReview/v02/";
        const string V04="Assets/Ziptide/Art/Pilot25/Spike/";
        public static void BuildV04()
        {
            Dir=V04;
            try { BuildAt("Assets/Ziptide/Resources/Expedition/"); }
            finally { Dir=Live; }
        }
        static string Dir=Live;
        static string Review=>Dir;
        [MenuItem("Ziptide/Art/Review SpikeStalker v03")]
        public static void ReviewV03()
        {
            Dir="Assets/Ziptide/Editor/SpikeReview/v03/";
            try { BuildAt(Dir); }
            finally { Dir=Live; }
        }
        [MenuItem("Ziptide/Art/Review SpikeStalker v02")]
        public static void ReviewV02()
        {
            Dir=OldReview;
            try { BuildAt(Review); }
            finally { Dir=Live; }
        }
        static void BindClips(GameObject go,string f)
        {
            var clips=AssetDatabase.LoadAllAssetsAtPath(f).OfType<AnimationClip>()
                .Where(c=>!c.name.StartsWith("__preview__")).ToArray();
            Debug.Log("SPIKE_TAKES "+string.Join(",",clips.Select(c=>c.name+":"+c.length)));
            var path=Review+"Spike.controller";
            var controller=AssetDatabase.LoadAssetAtPath<UnityEditor.Animations.AnimatorController>(path);
            if(!controller) controller=UnityEditor.Animations.AnimatorController.CreateAnimatorControllerAtPath(path);
            if(controller.layers.Length==0) controller.AddLayer("Base Layer");
            EditorUtility.SetDirty(controller);
            var machine=controller.layers[0].stateMachine;
            foreach(var id in ("Idle Walk Turn AimAnticipation Discharge Settle Hit"+(Dir==V04?" Alert Run Stun Defeat":"")).Split(' '))
            {
                var clip=clips.Single(c=>c.name.Split('|').Last()==id);
                var state=machine.states.Select(x=>x.state).FirstOrDefault(x=>x.name==id);
                if(!state) state=machine.AddState(id);
                state.motion=clip;
                if(id=="Idle") machine.defaultState=state;
                EditorUtility.SetDirty(state);
            }
            EditorUtility.SetDirty(machine);
            var animator=go.GetComponent<Animator>();
            if(!animator) animator=go.AddComponent<Animator>();
            animator.runtimeAnimatorController=controller;
            animator.applyRootMotion=false;
            animator.enabled=true;
            animator.cullingMode=AnimatorCullingMode.AlwaysAnimate;
            AssetDatabase.SaveAssets();
        }
        static Texture2D Map(string key,bool srgb)
        {
            var path=Dir+"SpikeStalker_Bot_"+key+".png";
            var t=(TextureImporter)AssetImporter.GetAtPath(path);
            t.textureType=key=="Normal"?TextureImporterType.NormalMap:TextureImporterType.Default;
            t.sRGBTexture=srgb;
            t.maxTextureSize=2048;
            t.mipmapEnabled=true;
            t.isReadable=false;
            t.alphaSource=TextureImporterAlphaSource.FromInput;
            t.alphaIsTransparency=false;
            var a=t.GetPlatformTextureSettings("Android");
            a.overridden=true; a.maxTextureSize=2048; a.format=TextureImporterFormat.ASTC_6x6;
            t.SetPlatformTextureSettings(a);
            t.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        [MenuItem("Ziptide/Art/Build SpikeStalker")]
        public static void Build()=>BuildAt("Assets/Ziptide/Resources/Enemies/");
        static void BuildAt(string Out)
        {
            var path=Dir+"Mat_SpikeStalker_Bot.mat";
            var m=AssetDatabase.LoadAssetAtPath<Material>(path);
            if(!m){m=new Material(Shader.Find("Universal Render Pipeline/Lit"));AssetDatabase.CreateAsset(m,path);}
            m.enableInstancing=true;
            m.SetTexture("_BaseMap",Map("BaseColor",true));
            var hot=Map("BaseColor_Overheated",true);
            m.SetTexture("_BumpMap",Map("Normal",false));
            m.SetTexture("_MetallicGlossMap",Map("MetallicSmoothness",false));
            m.SetTexture("_OcclusionMap",Map("Occlusion",false));
            m.SetTexture("_EmissionMap",Map("Emission",true));
            m.SetFloat("_SmoothnessTextureChannel",0);
            m.SetFloat("_Smoothness",1);
            m.SetFloat("_Metallic",1);
            m.SetFloat("_WorkflowMode",1);
            m.SetColor("_EmissionColor",new Color(1.1f,.45f,.1f));
            foreach(string key in new[]{"_NORMALMAP","_METALLICSPECGLOSSMAP","_OCCLUSIONMAP","_EMISSION"}) m.EnableKeyword(key);
            m.globalIlluminationFlags=MaterialGlobalIlluminationFlags.None;
            EditorUtility.SetDirty(m);
            AssetDatabase.SaveAssets();
            GameObject projectile=null;
            foreach(string name in new[]{"SpikeProjectile","SpikeStalker_Bot"})
            {
                bool bot=name=="SpikeStalker_Bot";
                var f=Dir+name+".fbx";
                var importer=(ModelImporter)AssetImporter.GetAtPath(f);
                importer.animationType=bot?ModelImporterAnimationType.Generic:ModelImporterAnimationType.None;
                importer.optimizeGameObjects=false;
                importer.preserveHierarchy=true;
                importer.materialImportMode=ModelImporterMaterialImportMode.ImportStandard;
                importer.SaveAndReimport();
                if(bot && Dir!=Live)
                {
                    var takes=importer.defaultClipAnimations;
                    foreach(var take in takes)
                    {
                        string id=take.name.Split('|').Last();
                        take.loopTime=id=="Walk" || id=="Idle" || id=="Turn" || id=="Run" || id=="Stun";
                    }
                    importer.clipAnimations=takes;
                }
                foreach(var mat in AssetDatabase.LoadAllAssetsAtPath(f).OfType<Material>())
                    importer.AddRemap(new AssetImporter.SourceAssetIdentifier(mat),m);
                importer.SaveAndReimport();
                var go=UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(f));
                go.name=name;
                try
                {
                    var tree=go.GetComponentsInChildren<Transform>(true);
                    var renderers=go.GetComponentsInChildren<Renderer>(true);
                    Debug.Log("SPIKE_IMPORT "+name+" renderers="+renderers.Length+" "+string.Join(",",tree.Select(t=>t.name)));
                    foreach(var r in renderers)
                    {
                        r.sharedMaterials=Enumerable.Repeat(m,r.sharedMaterials.Length).ToArray();
                        r.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
                        Debug.Log("SPIKE_SIZE "+r.name+" "+r.bounds.size.ToString("F3"));
                    }
                    if(bot)
                    {
                        if(Dir!=Live) BindClips(go,f);
                        else { var anim=go.GetComponent<Animator>(); if(anim) anim.enabled=false; }
                        Transform Find(string n)=>tree.Single(t=>t.name==n);
                        // FBX empties include Blender bone-tail offsets. Apply the signed rest-space
                        // contract on the prefab only, retaining each marker's bone parent.
                        void Rest(string id,Vector3 pos,Vector3 axis)
                        {
                            var t=Find(id);
                            t.position=go.transform.TransformPoint(pos);
                            t.rotation=go.transform.rotation*Quaternion.LookRotation(axis);
                        }
                        Rest("COL_BodyCapsule",new Vector3(0,1.12f,.02f),Vector3.forward);
                        Rest("COL_Hitbox_Chest",new Vector3(0,1.66f,.04f),Vector3.forward);
                        Rest("COL_Hitbox_DorsalSpike",new Vector3(0,2.24f,-.44f),new Vector3(0,.77f,-.64f));
                        Rest("ANCHOR_WeakpointDorsal",new Vector3(0,1.92f,-.16f),new Vector3(0,.77f,-.64f));
                        Rest("ANCHOR_HeadLook",new Vector3(0,1.995f,.275f),Vector3.forward);
                        var tip=Find("ANCHOR_MuzzleRightHand");
                        Debug.Log("SPIKE_HAND "+tip.position+" arm="+Find("UpperArm_R").position);
                        Rest(tip.name,new Vector3(Mathf.Sign(tip.position.x)*.648f,1.205f,.595f),
                            new Vector3(Mathf.Sign(tip.position.x)*.08f,-.18f,.98f));
                        if(Dir!=Live)
                        {
                            // v02 generator: barrel centre (.667,1.168,.559), muzzle cap ends at +.012.
                            // Bind directly to the hand; animated FBX empties can overwrite rest offsets.
                            float sign=Mathf.Sign(tip.position.x);
                            var axis=new Vector3(sign*.08f,-.18f,.98f).normalized;
                            var socket=new GameObject("BarrelTip").transform;
                            socket.SetParent(Find("Hand_R"),false);
                            var skin=go.GetComponentInChildren<SkinnedMeshRenderer>();
                            int index=Array.IndexOf(skin.bones,socket.parent);
                            if(index<0) throw new InvalidOperationException("Launcher hand missing from skin");
                            var bind=skin.sharedMesh.bindposes[index]*skin.transform.worldToLocalMatrix*go.transform.localToWorldMatrix;
                            socket.localPosition=bind.MultiplyPoint3x4(new Vector3(sign*.667f,1.168f,.559f)+axis*.04f);
                            socket.localRotation=Quaternion.LookRotation(bind.MultiplyVector(axis),bind.MultiplyVector(Vector3.up));
                            Debug.Log("SPIKE_SOCKET "+socket.localPosition.ToString("F4"));
                            tip=socket;
                        }
                        if(Dir==V04)
                        {
                            var levels=go.GetComponentsInChildren<SkinnedMeshRenderer>().OrderByDescending(r=>r.sharedMesh.vertexCount).ToArray();
                            if(levels.Length!=3) throw new Exception("Expected three spike LODs");
                            var group=go.AddComponent<LODGroup>();
                            group.SetLODs(new[]{new LOD(.35f,new Renderer[]{levels[0]}),new LOD(.14f,new Renderer[]{levels[1]}),new LOD(.03f,new Renderer[]{levels[2]})});
                            group.RecalculateBounds();
                        }
                        var body=go.AddComponent<CapsuleCollider>();
                        body.center=go.transform.InverseTransformPoint(Find("COL_BodyCapsule").position);
                        body.radius=.42f;body.height=2.15f;
                        var chest=new GameObject("ChestArmor").transform;
                        chest.SetParent(Find("Chest"),false);
                        chest.position=Find("COL_Hitbox_Chest").position;
                        chest.rotation=go.transform.rotation;
                        var box=chest.gameObject.AddComponent<BoxCollider>();
                        box.size=Divide(new Vector3(.78f,.54f,.56f),chest.lossyScale);
                        var weak=new GameObject("DorsalCritical").transform;
                        weak.SetParent(Find("ANCHOR_WeakpointDorsal"),false);
                        weak.position=Find("COL_Hitbox_DorsalSpike").position;
                        weak.up=(weak.position-weak.parent.position).normalized;
                        var cap=weak.gameObject.AddComponent<CapsuleCollider>();
                        cap.radius=.16f/Mathf.Abs(weak.lossyScale.x);
                        cap.height=.96f/Mathf.Abs(weak.lossyScale.y);
                        var runtime=go.AddComponent<CreatureRuntime>();
                        runtime.creatureId="spike_stalker";runtime.respawnDelay=12;
                        var fx=go.AddComponent<SpikeStalkerHitReactionRuntime>();
                        if(Dir!=Live)
                        {
                            fx.overheated=hot;
                            var glow=AssetDatabase.LoadAssetAtPath<Material>(Review+"Beacon.mat");
                            if(!glow)
                            {
                                glow=new Material(Shader.Find("Universal Render Pipeline/Unlit"));
                                glow.SetColor("_BaseColor",new Color(1,.62f,.09f,1));
                                AssetDatabase.CreateAsset(glow,Review+"Beacon.mat");
                            }
                            var beam=tip.gameObject.AddComponent<LineRenderer>();
                            beam.sharedMaterial=glow;
                            beam.useWorldSpace=false;
                            beam.positionCount=2;
                            beam.numCapVertices=5;
                            beam.SetPosition(0,Vector3.left*.018f);
                            beam.SetPosition(1,Vector3.right*.018f);
                            beam.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
                            beam.receiveShadows=false;
                            beam.enabled=false;
                            fx.beacon=beam;
                        }
                        var ai=go.AddComponent<SpikeStalkerCombatRuntime>();
                        ai.body=body;ai.weak=cap;ai.head=Find("ANCHOR_HeadLook");
                        ai.muzzle=tip;ai.upper=Find("UpperArm_R");ai.lower=Find("Forearm_R");
                        ai.projectile=projectile;ai.touchRadius=0;ai.detectRange=10;
                        Debug.Log("SPIKE_BOUNDS "+body.center+" chest="+chest.position+" dorsal="+weak.position);
                    }
                    var saved=PrefabUtility.SaveAsPrefabAsset(go,Out+name+".prefab");
                    if(!saved) throw new Exception("Spike prefab save failed");
                    if(!bot) projectile=saved;
                }
                finally { UnityEngine.Object.DestroyImmediate(go); }
            }
            Debug.Log("SPIKE_READY");
        }
        static Vector3 Divide(Vector3 v,Vector3 s)=>new Vector3(v.x/Mathf.Abs(s.x),v.y/Mathf.Abs(s.y),v.z/Mathf.Abs(s.z));
    }
}
