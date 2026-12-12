using System;
using System.Collections.Generic;
using UnityEngine;
using Ziptide.Content;
using Ziptide.Visuals;

namespace Ziptide.Editor.Patching
{
    // Editor-only recipe. Never register a draft as an actual layout or gameplay definition.
    public sealed class ForgeDrop : ScriptableObject
    {
        public enum Edition { Sunwake, Kiln, Canopy }
        public ScriptableObject source;
        public Edition edition;
        public string district;
        public string sourceHash;
        public string variantId;
        public string unlockFlag;
        public enum EditionKind { lodge, story }
        public EditionKind editionKind;
        public string dispatchLine = "Lodge dispatch: a new pattern is ready for review.";
        /// <summary>Copies reviewed announcement fields only. No publishing or asset writes.</summary>
        public void CopyDispatchTo(LodgeDispatch destination)
        {
            if(!destination || !(source is CityLayoutDefinition) || sourceHash!=Fingerprint() ||
               string.IsNullOrWhiteSpace(unlockFlag) || !Enum.IsDefined(typeof(EditionKind),editionKind) ||
               string.IsNullOrWhiteSpace(dispatchLine) || dispatchLine.Length>120 ||
               dispatchLine.Contains("\n") || dispatchLine.Contains("\r"))
                throw new InvalidOperationException("Review district, dispatch and release flag first.");
            destination.editionKind=editionKind.ToString();
            destination.dispatchLine=dispatchLine;
            destination.unlockFlag=unlockFlag;
        }

        public static string Id(ScriptableObject s) => s switch {
            CityLayoutDefinition x => x.cityId,
            ArenaLayoutDefinition x => x.arenaId,
            ShipDefinition x => x.shipId,
            CosmeticDefinition x => x.cosmeticId,
            BuildingStyleDefinition x => x.styleId,
            ForgeRecipeDefinition x => x.recipeId,
            Definition x => x.id,
            _ => null
        };

        public string Describe() => source switch {
            CityLayoutDefinition _ => district+" / "+(RoofKit)((int)edition+1)+" roofs + district palette",
            ArenaLayoutDefinition _ => "Floor, walls, platforms and sky",
            CosmeticDefinition _ => "Body and accent only",
            BuildingStyleDefinition _ => "Walls, trim, windows and roof",
            ForgeRecipeDefinition _ => "Palette only / new proxy",
            BiomeDefinition _ => "Ambient tint",
            ShipDefinition _ => "Cruise / turn tradeoff",
            VehicleDefinition _ => "Cruise / boost tradeoff",
            PlantDefinition _ => "Growth time",
            MachineDefinition _ => "Rate / buffer tradeoff",
            ToolDefinition _ => "Tool power",
            CreatureDefinition _ => "Speed / health tradeoff",
            ResourceNodeDefinition _ => "Yield per harvest",
            _ => throw new InvalidOperationException("Unsupported template: "+source.name)
        };

        public string Fingerprint() => Hash128.Compute(UnityEditor.EditorJsonUtility.ToJson(source)).ToString();

        public static string Key(string id, string district, Edition style)
        {
            string slug=System.Text.RegularExpressions.Regex.Replace(
                (id+"_"+district+"_"+style).ToLowerInvariant(),"[^a-z0-9]+","_").Trim('_');
            if (string.IsNullOrWhiteSpace(id) || slug.Length>100) throw new ArgumentException("Check source ID and district.");
            return slug;
        }

        public void Bind(ScriptableObject template, Edition style, string area)
        {
            source=template;
            edition=style;
            district=source is CityLayoutDefinition ? area : "";
            variantId=Key(Id(source),district,edition);
            unlockFlag=source is CosmeticDefinition skin ? skin.ownedFlag : "";
            sourceHash=Fingerprint();
        }

        public ScriptableObject Resolve()
        {
            if(!source || sourceHash!=Fingerprint()) throw new InvalidOperationException("Missing or changed template: "+variantId);
            if(!Enum.IsDefined(typeof(Edition),edition) || variantId!=Key(Id(source),district,edition))
                throw new InvalidOperationException("Recipe identity changed. Create a new draft.");
            if(!Enum.IsDefined(typeof(EditionKind), editionKind) || string.IsNullOrWhiteSpace(dispatchLine) ||
                dispatchLine.Length>120 || dispatchLine.Contains("\n") || dispatchLine.Contains("\r"))
                throw new InvalidOperationException("Expected a one-line dispatch.");
            Describe();
            var copy=Instantiate(source);
            copy.name=variantId;
            try { Apply(copy); return copy; }
            catch { DestroyImmediate(copy); throw; }
        }

        static float Positive(float n)
        {
            if(!(n>0) || float.IsInfinity(n)) throw new InvalidOperationException("Invalid stat in template.");
            return n;
        }

        void Apply(ScriptableObject copy)
        {
            bool sun=edition==Edition.Sunwake, kiln=edition==Edition.Kiln;
            Color shell=sun ? new Color(.14f,.32f,.46f) : kiln ? new Color(.32f,.14f,.12f) : new Color(.08f,.29f,.25f);
            Color light=sun ? new Color(.34f,.92f,1) : kiln ? new Color(1,.47f,.12f) : new Color(.63f,.94f,.33f);
            float scale=sun ? 1.1f : kiln ? .9f : 1.05f;
            if(copy is Definition def) { def.id=variantId; def.displayName+=" / "+edition; }
            switch(copy)
            {
                case CityLayoutDefinition city:
                    var errors=city.Validate();
                    if(errors.Count!=0) throw new InvalidOperationException(string.Join("; ",errors));
                    var d=city.districts.Find(x=>x.id==district);
                    if(d==null || string.IsNullOrWhiteSpace(district)) throw new InvalidOperationException("Choose a district.");
                    var pal=d.useOverride && d.paletteOverride!=null ? d.paletteOverride : city.palette;
                    d.paletteOverride=JsonUtility.FromJson<GlobalPalette>(JsonUtility.ToJson(pal));
                    d.useOverride=true;
                    d.paletteOverride.building1=shell;
                    d.paletteOverride.building2=Color.Lerp(shell,light,.24f);
                    d.paletteOverride.facadeWindow=light;
                    d.paletteOverride.accent=light;
                    d.roofKit=(RoofKit)((int)edition+1);
                    break;
                case ArenaLayoutDefinition arena:
                    arena.floorColor=Color.Lerp(Color.black,shell,.65f);
                    arena.wallColor=shell; arena.platformColor=Color.Lerp(shell,light,.35f);
                    arena.skyHorizonColor=light; arena.skyTopColor=shell;
                    var problems=arena.Validate();
                    if(problems.Count!=0) throw new InvalidOperationException(string.Join("; ",problems));
                    break;
                case CosmeticDefinition skin:
                    skin.cosmeticId=variantId; skin.displayName+=" / "+edition;
                    skin.bodyColor=shell; skin.accentColor=light; if(skin.ownedFlag!=unlockFlag) throw new InvalidOperationException("Ownership gate changed.");
                    break;
                case BuildingStyleDefinition b:
                    b.styleId=variantId; b.wallColor=shell; b.trimColor=light;
                    b.windowColor=light; b.roofColor=Color.Lerp(shell,light,.2f); break;
                case ForgeRecipeDefinition f:
                    if(f.qualityState==ForgeQualityState.Locked || !string.IsNullOrEmpty(f.lockedContentHash)) throw new InvalidOperationException("Locked recipe: use a cosmetic instead.");
                    f.recipeId=variantId; f.qualityState=ForgeQualityState.Proxy;
                    if(f.palette==null || f.palette.Length==0) throw new InvalidOperationException("Missing palette.");
                    f.palette[0]=shell;
                    if(f.palette.Length>1) f.palette[1]=light;
                    var issues=f.Validate();
                    if(issues.Count!=0) throw new InvalidOperationException(string.Join("; ",issues));
                    break;
                case BiomeDefinition b: b.ambientTint=light; break;
                case ShipDefinition s:
                    s.shipId=variantId; s.displayName+=" / "+edition;
                    s.cruiseSpeed=Positive(s.cruiseSpeed*scale);
                    s.turnRateDegrees=Positive(s.turnRateDegrees/scale); break;
                case VehicleDefinition v:
                    v.cruiseSpeed=Positive(v.cruiseSpeed*scale);
                    v.boostMultiplier=Positive(v.boostMultiplier/scale);
                    if(v.boostMultiplier<1) throw new InvalidOperationException("Boost must not slow the vehicle.");
                    break;
                case PlantDefinition p:
                    p.growSeconds/=scale; Positive((float)p.growSeconds); break;
                case MachineDefinition m:
                    m.ratePerSecond*=scale; m.storageCap/=scale;
                    Positive((float)m.ratePerSecond); Positive((float)m.storageCap); break;
                case ToolDefinition t: t.power=Positive(t.power*scale); break;
                case CreatureDefinition c:
                    c.moveSpeed=Positive(c.moveSpeed*scale); c.maxHealth=Positive(c.maxHealth/scale); break;
                case ResourceNodeDefinition r:
                    r.yieldPerHarvest*=scale; Positive((float)r.yieldPerHarvest); break;
                default: throw new InvalidOperationException("No adapter.");
            }
        }
    }
}
