using System.IO;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using Ziptide.Content;
using Ziptide.Core;

namespace Ziptide.Tests.EditMode
{
    public class FoundryTests
    {
        [Test] public void RuntimeCatalogMatchesCanonAndEveryAuthoredPackBinds()
        {
            var data=FoundryCatalog.Current;
            var source=Path.Combine(Application.dataPath,"../../docs/storyboard/v2/story_world_catalog_v2.json");
            Assert.AreEqual(File.ReadAllText(source).Replace("\r",""),Resources.Load<TextAsset>("Story/story_world_catalog_v2").text.Replace("\r",""));
            foreach(var s in data.systems)
                foreach(var kit in s.forgeBiome.allowedStructureKitIds)
                    Assert.AreEqual(kit,Resources.Load<BuildingStyleDefinition>("BuildingStyles/"+kit).styleId);
            var found=new System.Collections.Generic.HashSet<string>();
            foreach(var guid in AssetDatabase.FindAssets("t:WorldPackDefinition",new[]{"Assets/Ziptide/Content/Worlds/Packs"}))
            {
                string path=AssetDatabase.GUIDToAssetPath(guid);
                if(path.Contains("Exit")) continue;
                var pack=AssetDatabase.LoadAssetAtPath<WorldPackDefinition>(path);
                var w=data.ForScene(pack.sceneName);
                if(w==null) continue;
                Assert.AreEqual(w.systemId,data.ForPack(pack).id);
                found.Add(w.id);
            }
            for(int i=0;i<13;i++) Assert.Contains("W"+i.ToString("000"),new System.Collections.Generic.List<string>(found));
            Debug.Log("FOUNDRY: packs="+found.Count+" catalogOnly="+(69-found.Count));
        }

        [Test] public void PatternAccessAndDispatchFollowTheProfile()
        {
            var p=new PlayerProfile();
            var line=ScriptableObject.CreateInstance<LodgeDispatch>();
            try
            {
                line.editionKind="lodge";
                line.dispatchLine="Canal lights";
                line.unlockFlag="canal";
                Assert.IsFalse(line.Visible(p));
                p.SetFlag("canal");
                Assert.IsFalse(line.Visible(p));
                p.SetFlag(ZiptideFlags.FRAGMENT_T3_FOUND);
                Assert.IsTrue(WorkOrders.CanWrite(p,WorkOrders.Pattern.Ship));
                Assert.IsFalse(line.Visible(p));
                p.SetFlag(ZiptideFlags.FRAGMENT_T4_FOUND);
                Assert.IsTrue(line.Visible(p));
                line.editionKind="story";
                Assert.IsTrue(line.Caption.StartsWith("Disturbance"));
                line.dispatchLine="bad\nline";
                Assert.IsFalse(line.Visible(p));
                Assert.IsTrue(WorkOrders.SuggestNeed("ToxicCity/abc"));
                Assert.IsFalse(WorkOrders.SuggestNeed("W002_DryCistern/abc"));
            }
            finally { Object.DestroyImmediate(line); }
        }

        [Test] public void OrderIsOneDecisionPerJobPerSceneAndDoesNotPayTwice()
        {
            var job=ScriptableObject.CreateInstance<JobDefinition>();
            var step=ScriptableObject.CreateInstance<RepairMachineCountStepDefinition>();
            try
            {
                job.steps.Add(step);
                var p=new PlayerProfile();
                WorkOrders.Offer(p,job,"ToxicCity");
                var id=WorkOrders.Next(p);
                Assert.IsTrue(WorkOrders.Close(p,id,WorkOrders.SuggestNeed(id)));
                Assert.IsTrue(p.HasFlag(ZiptideFlags.PLAYER_TRUSTED_RILL));
                WorkOrders.Offer(p,job,"ToxicCity");
                Assert.IsNull(WorkOrders.Next(p));
                WorkOrders.Offer(p,job,"W002_DryCistern");
                Assert.IsFalse(WorkOrders.Close(p,id,false));
                id=WorkOrders.Next(p);
                Assert.IsTrue(WorkOrders.Close(p,id,!WorkOrders.SuggestNeed(id)));
                Assert.IsTrue(p.HasFlag(ZiptideFlags.PLAYER_IGNORED_RILL));
                Assert.AreEqual(2,WorkOrders.Count(p,true)+WorkOrders.Count(p,false));
                Assert.IsEmpty(p.ledger);
                p.SetFlag(ZiptideFlags.FRAGMENT_T4_FOUND);
                Assert.AreEqual(4,WorkOrders.PatternTier(p));
            }
            finally { Object.DestroyImmediate(job); Object.DestroyImmediate(step); }
        }
    }
}
