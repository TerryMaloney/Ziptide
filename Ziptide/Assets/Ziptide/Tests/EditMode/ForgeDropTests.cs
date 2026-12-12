using NUnit.Framework;
using UnityEngine;
using Ziptide.Content;
using Ziptide.Editor.Patching;
using Ziptide.Core;
using Ziptide.Gameplay;

namespace Ziptide.Tests.EditMode
{
    public class ForgeDropTests
    {
        [Test]
        public void MarketDraftShowsOnlyIntentionalChanges()
        {
            var city=UnityEditor.AssetDatabase.LoadAssetAtPath<CityLayoutDefinition>(
                "Assets/Ziptide/Content/City/ToxicCityLayout.asset");
            Assert.IsNotNull(city);
            var draft=ScriptableObject.CreateInstance<ForgeDrop>();
            try
            {
                draft.Bind(city,ForgeDrop.Edition.Canopy,"Market");
                var copy=(CityLayoutDefinition)draft.Resolve();
                try
                {
                    string changes=ForgeDropStudio.Diff(city,copy);
                    StringAssert.Contains("roofKit",changes);
                    StringAssert.DoesNotContain("anchor",changes);
                    StringAssert.DoesNotContain("connections",changes);
                    StringAssert.DoesNotContain("seed",changes);
                }
                finally { Object.DestroyImmediate(copy); }
            }
            finally { Object.DestroyImmediate(draft); }
        }

        [Test]
        public void EditionsPreserveRoutesAndOtherDistricts()
        {
            var city=ScriptableObject.CreateInstance<CityLayoutDefinition>();
            var recipe=ScriptableObject.CreateInstance<ForgeDrop>();
            try
            {
                city.districts.Add(new DistrictDef { id="dock" });
                city.districts.Add(new DistrictDef { id="market",anchor=new Vector3(34,0,0) });
                city.connections.Add(new ConnectionDef { fromDistrictId="dock",toDistrictId="market" });
                var before=JsonUtility.ToJson(city);
                foreach(ForgeDrop.Edition style in System.Enum.GetValues(typeof(ForgeDrop.Edition)))
                {
                    recipe.Bind(city,style,"dock");
                    var copy=(CityLayoutDefinition)recipe.Resolve();
                    try
                    {
                        Assert.AreNotEqual(RoofKit.Original,copy.districts[0].roofKit);
                        copy.districts[0]=city.districts[0];
                        copy.name=city.name;
                        Assert.AreEqual(before,JsonUtility.ToJson(copy));
                        Assert.AreEqual(before,JsonUtility.ToJson(city));
                    }
                    finally { Object.DestroyImmediate(copy); }
                }
                city.seed++;
                Assert.Throws<System.InvalidOperationException>(()=>recipe.Resolve());
            }
            finally { Object.DestroyImmediate(city); Object.DestroyImmediate(recipe); }
        }

        [Test]
        public void RebuildingCrownsAddsNoCollidersOrExtraChildren()
        {
            var root=new GameObject("District");
            try
            {
                for(int i=0;i<12;i++) new GameObject("Facade_"+i).transform.SetParent(root.transform);
                Assert.AreEqual(8,CityBuilder.DressRoofs(root.transform,RoofKit.Foundry,new GlobalPalette()));
                Assert.AreEqual(0,CityBuilder.DressRoofs(root.transform,RoofKit.Foundry,new GlobalPalette()));
                Assert.AreEqual(20,root.transform.childCount);
                Assert.IsEmpty(root.GetComponentsInChildren<Collider>());
            }
            finally { Object.DestroyImmediate(root); }
        }

        [Test]
        public void SkinKeepsTargetAndOwnership()
        {
            var skin=ScriptableObject.CreateInstance<CosmeticDefinition>();
            var drop=ScriptableObject.CreateInstance<ForgeDrop>();
            skin.kind=CosmeticKind.ShipLivery;
            skin.ownedFlag="earned:dock";
            skin.targetItemId="ship";
            try
            {
                drop.Bind(skin,ForgeDrop.Edition.Kiln,"");
                var copy=(CosmeticDefinition)drop.Resolve();
                try
                {
                    Assert.AreEqual(skin.targetItemId,copy.targetItemId);
                    Assert.AreEqual(skin.ownedFlag,copy.ownedFlag);
                    Assert.AreNotEqual(skin.bodyColor,copy.bodyColor);
                    Assert.AreNotEqual(skin.cosmeticId,copy.cosmeticId);
                }
                finally { Object.DestroyImmediate(copy); }
            }
            finally { Object.DestroyImmediate(skin); Object.DestroyImmediate(drop); }
        }

        [Test]
        public void HarvestSenseSurvivesSaveRoundTrip()
        {
            var p=ProfileSerializer.NewProfile();
            FieldRewards.Deliver(p);
            var restored=ProfileSerializer.Deserialize(ProfileSerializer.Serialize(p));
            Assert.IsFalse(FieldRewards.Deliver(restored));
            Assert.IsTrue(SeedJournal.Known(restored,"glass_reed"));
            Assert.IsTrue(restored.HasFlag(FieldRewards.HarvestSense));
        }
    }
}