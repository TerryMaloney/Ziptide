"""
Single source for Story Bible v2's systems + world catalog.

    py -3 tools/story/story_v2_catalog.py

Writes docs/storyboard/v2/story_world_catalog_v2.json (machine-readable, for the World Forge and the
world packs) and docs/storyboard/v2/WORLD_CATALOG_V2.md (the human table). Edit HERE, never the
outputs: the two stay in step because they are generated together.

World ids are the existing W000-W068 ids, unchanged: code, flags, packs and RILL lines key on them.
"forgeBiome" uses GPT's World Forge WorldBiomeConfig field names (biomeId, terrain, skyboxHex, fogHex,
allowedStructureKitIds) so a system can seed a biome config directly.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "storyboard" / "v2"

PEOPLES = {
    "tideborn": ("Tideborn", "Canal salvagers of the Lantern moons. Stilt cities, haulage, dispatch boards, lanterns in every window. Practical, superstitious about the gates, proud of fixing things."),
    "kilnfolk": ("Kilnfolk", "Glass-and-fire tenders of the Ember Reach. They fire the crystal mesas the Foundry seeded and ring them like bells to read weather."),
    "choir": ("The Choir", "Listeners who live inside relay stations and archive the static. They believe the noise is a voice. They are right."),
    "growers": ("Canopy Growers", "Clans who farm the Bloom in the green worlds of Verdance. They prune it, eat it, live in it, and know it answers."),
    "sable": ("Sable", "Miners of the Sable Reach whose home districts were re-forged out from under them by an outside edit. Now breakers: they want the wall open to reach whoever did it."),
    "wake": ("Wake Guild", "Gate-runners and couriers who have seen the edge. Mara's people. They want out, and they quietly reprogrammed RILL to be their key."),
    "wardens": ("Wardens", "The Foundry's immune system: machines that hunt foreign writes. They erase outside edits and they hunt anything carrying a forge key. One of them, Aegis-Nine, learns to choose."),
    "lodge": ("The Lodge", "Every contract technician in the network: the player's people and every other player. Crews hold Claims, spar on the Proving Floors, race the tides."),
    "architects": ("The Architects", "The people who built the Foundry as an ark when their own stars failed. Gone from the worlds: only their halls, tombs and unfinished blueprints remain. Cal is one of them."),
    "trojan": ("The Trojan Project", "A small human research team at Jupiter's L4 point who found the Foundry's door and have been running editions on it for a decade, outside time. They think it is a very old machine. They are wrong about the people inside."),
}

# System: id, name, chapter span, star, giant/feature, people, sky/fog, terrain, kits, one-line identity
SYSTEMS = [
    dict(id="lantern", name="The Lantern System", chapters="0-1", star="Ember, a single warm K-type star (amber dusks)",
         feature="Lantern, a banded ringed giant filling a third of the sky; every Chapter 1 world is one of its moons",
         people=["tideborn", "choir"], sky="#2E4A3C", fog="#5C7A52", terrain=(4, 0.018, 8),
         kits=["salvage_row", "toxic_tenement"],
         identity="Home. Canals, lanterns, rust and green haze under a giant you can always see. In-system hops, no gate until the Tomb."),
    dict(id="ember_reach", name="The Ember Reach", chapters="2", star="Kiln, a white star; glass worlds",
         feature="A dust-ringed brown dwarf and salt flats that mirror the sky", people=["kilnfolk", "sable"],
         sky="#6B5A44", fog="#C9B48A", terrain=(5, 0.012, 22), kits=["salvage_row"],
         identity="Bright, dry, reflective. Mining and glasswork; Sable's homeland and its wound."),
    dict(id="verdance", name="Verdance", chapters="2", star="Twin green-white stars (the first binary)",
         feature="Jungle moons and a tidal ocean world under a shared green giant", people=["growers"],
         sky="#1F3D2A", fog="#7FA36A", terrain=(4, 0.02, 14), kits=["toxic_tenement"],
         identity="Alive. The Bloom is a crop here, not a threat; gardens, hives, tide power."),
    dict(id="the_rim", name="The Rim", chapters="2-3", star="None; the Shell itself glows",
         feature="The wall of the Foundry, a lattice of light across half the sky", people=["wake"],
         sky="#0B1622", fog="#2A4C66", terrain=(2, 0.01, 4), kits=["salvage_row"],
         identity="Where the cage becomes visible. Seams, jump points and the Wake Guild's hidden harbours."),
    dict(id="the_deep", name="The Deep", chapters="3", star="A dim red star behind permanent cloud",
         feature="An ocean world and its volcanic moon", people=["wake", "growers"],
         sky="#0E2230", fog="#2F5C64", terrain=(5, 0.016, 18), kits=["salvage_row"],
         identity="Pressure, dark water, memory. The Wake Guild's harbour city, Lowtide, and the first Pattern zone."),
    dict(id="copper_belt", name="The Copper Belt", chapters="4", star="An orange giant star",
         feature="An asteroid belt of half-forged worlds and copper coasts", people=["sable", "wardens"],
         sky="#4A2E1E", fog="#B07A4E", terrain=(5, 0.014, 20), kits=["salvage_row"],
         identity="War country. Sable's campaign, the Warden graveyard, scaffolds of worlds the Foundry never finished."),
    dict(id="the_loom", name="The Loom", chapters="5", star="A blue star whose light breaks into geometry",
         feature="Worlds where the Pattern shows through the ground and sky", people=["choir", "growers"],
         sky="#16263F", fog="#6E86B8", terrain=(4, 0.02, 12), kits=["toxic_tenement"],
         identity="The Foundry waking up. Beautiful and wrong: cities half-made, shores that rearrange."),
    dict(id="bastion", name="The Bastion", chapters="6", star="A white dwarf, hard light",
         feature="The Wardens' home worlds: parliament, listening posts, the Glass Bloom", people=["wardens", "wake"],
         sky="#1C1F26", fog="#8A93A3", terrain=(3, 0.012, 10), kits=["salvage_row"],
         identity="The cage's conscience. Ally or enemy Wardens; Mara's final offer; the Architect's chamber."),
    dict(id="old_core", name="The Old Core", chapters="7", star="Two dead stars and one dying one",
         feature="What is left of the Architects' first forged worlds", people=["architects"],
         sky="#20141E", fog="#6A4A5E", terrain=(5, 0.015, 16), kits=["salvage_row"],
         identity="RILL's memory and Cal's. Tombs, the memory sea, the first world RILL ever watched."),
    dict(id="the_door", name="The Door", chapters="8-12", star="The Sun (ours), seen from Jupiter's L4",
         feature="The Foundry's heart, the Trojan door, the cloaked Architect ship, Earth", people=["architects", "trojan"],
         sky="#05070C", fog="#1A2333", terrain=(2, 0.01, 4), kits=["salvage_row"],
         identity="The outside. The revelation, the Earth Approach and the four endings."),
]

# id, v2 name, system, people, verb (what the hands do), what is there / the beat
WORLDS = [
    ("W000", "The Drift In", "lantern", "lodge", "repair", "Cal's ship slots into the Lantern network. Prime the gate coupler. It reads a frequency with no sender: the first outside edit."),
    ("W001", "Toxic Venice", "lantern", "tideborn", "repair", "Tideborn canal city on the Moss, a drowned moon. First contract; RILL boots; the relay's signature matches nothing in the network, because a human edit wrote it."),
    ("W002", "The Dry Cistern", "lantern", "tideborn", "mine", "Cinder, the grey sibling moon. Restart the pumps beneath an older-than-anyone cistern: Architect works under Tideborn mines."),
    ("W003", "Glass Shelf", "lantern", "kilnfolk", "anchor", "A wind-glass moon where Kilnfolk ring the crystal mesas. The crystals ring at the relay's frequency."),
    ("W004", "The Broadcast Tomb", "lantern", "choir", "listen", "The Choir's relay station on Lantern's ring and the first gate out. First Transmission fragment: static addressed to someone."),
    ("W005", "Oxidized Canopy", "verdance", "growers", "harvest", "Grower clans farm the Bloom in rusted forest. Learn the Bloom answers when you tend it. First Grower contract."),
    ("W006", "The Mirror Flats", "ember_reach", "sable", "survey", "Salt flats that mirror the sky. Sable claims here were edited out overnight: whole districts gone, the flats perfectly smooth."),
    ("W007", "Sable Station", "ember_reach", "sable", "negotiate", "Sable's orbital hub. Their grievance is real: someone outside rewrote their homes. Branch seeds."),
    ("W008", "The Sealed Archive", "ember_reach", "choir", "decode", "A Choir archive that kept a copy of the erased Sable districts: proof of the edit."),
    ("W009", "Chitinwall", "verdance", "growers", "defend", "A city inside a living carapace wall; the swarm is the city's own immune response to an edit."),
    ("W010", "Tidal Array", "verdance", "growers", "build", "Tide-power arrays on Verdance's ocean world. First real conveyor build: power the Growers' season."),
    ("W011", "The Hum", "ember_reach", "kilnfolk", "tune", "A resonant mine under the Kiln. Tune the resonators; the Hum is the Foundry's heartbeat, audible."),
    ("W012", "Mara's Last Jump", "the_rim", "wake", "fly", "The Rim. The Shell at full intensity, the wall unmissable. Mara jumps for the edge and doesn't come back the way she left."),
    ("W013", "Memory Reef", "the_deep", "growers", "dive", "A reef that grows from remembered blueprints; RILL accesses memory for the first time."),
    ("W014", "Ashfield Relay", "the_deep", "wake", "repair", "A relay on the volcanic moon, kept running by Guild couriers. Repair it to spec or to need: the first real work-order choice."),
    ("W015", "The Soft Geometry", "the_loom", "choir", "observe", "First Pattern zone: ground that rearranges when you are not looking."),
    ("W016", "Sable Outpost B", "copper_belt", "sable", "infiltrate", "A Sable forward base building a wall-breaker from Architect scrap."),
    ("W017", "The Long Descent", "the_deep", "tideborn", "climb", "A Tideborn deep-mine elevator down to the ocean floor and an Architect pressure hall."),
    ("W018", "Lowtide", "the_deep", "wake", "talk", "The Wake Guild's harbour city (their HQ). Mara names the Architects. RILL refuses to break a seal."),
    ("W019", "The Unmade World", "the_rim", "lodge", "stabilise", "A world abandoned mid-forge: half blueprint lattice, half ground. Seam kit."),
    ("W020", "Copper Shore", "copper_belt", "sable", "salvage", "Acid copper coast; Sable's war arrives. Ally or oppose (C4 branch)."),
    ("W021", "The Lattice", "the_rim", "lodge", "route", "A Seam where blueprint lattice is walkable. Route power across raw Foundry structure."),
    ("W022", "Bloom Nursery", "verdance", "growers", "grow", "Where the Growers raise new Bloom strains. The Bloom is the Foundry repairing itself."),
    ("W023", "Sable Vault", "copper_belt", "sable", "open", "Sable's vault of stolen Warden parts. Branch payoff."),
    ("W024", "The Named Color", "the_rim", "lodge", "look", "A Seam lit by one color RILL has chased for forty thousand years. RILL names it."),
    ("W025", "Echoes of Nine", "copper_belt", "wardens", "listen", "A Warden relay full of recorded Warden voices; one of them is Nine's, from the future of its arc."),
    ("W026", "The Scaffold", "copper_belt", "lodge", "build", "A world still on its scaffold. Lodge crews finish what the Foundry started."),
    ("W027", "Warden Graveyard", "copper_belt", "wardens", "salvage", "Where Wardens go when Sable breaks them. The first Warden that looks at RILL and stops."),
    ("W028", "The World That Won't Complete", "the_rim", "lodge", "wait", "No job. A world stuck loading. RILL speaks unbidden."),
    ("W029", "Pattern Shore", "the_loom", "growers", "harvest", "A shore whose tides are geometry. The Pattern bleeds into the visor."),
    ("W030", "The Low City", "the_loom", "tideborn", "repair", "A flooded Tideborn colony city; the Pattern is rebuilding it in a shape nobody asked for."),
    ("W031", "Warden Watch", "bastion", "wardens", "evade", "A Warden watch-ring hunting foreign writes, which now includes Cal's key."),
    ("W032", "The Drowned Lab", "the_loom", "architects", "decode", "An Architect forge-lab under water: the first blueprint in Cal's own hand."),
    ("W033", "Bloom Cathedral", "the_loom", "growers", "tend", "The Growers' holiest place, where the Bloom has started to sing."),
    ("W034", "The Half-Built City", "the_loom", "lodge", "build", "A city the Pattern is building. Lodge crews and the Pattern build side by side."),
    ("W035", "Signal Crest", "the_loom", "choir", "boost", "The Choir's highest station. Boost the signal: it carries further than they meant it to."),
    ("W036", "The Last Relay", "the_loom", "lodge", "choose", "Repair the seal or destroy it. Accumulated-weight flag for the ending."),
    ("W037", "Warden Standoff", "bastion", "wardens", "stand", "Aegis-Nine recognises RILL. Ally or enemy (C6 branch)."),
    ("W038", "The Edge", "the_rim", "lodge", "look", "A Seam at the very edge, looking out through the glass. Something is looking back."),
    ("W039", "Pattern City", "the_loom", "choir", "navigate", "A city the Pattern finished. RILL: it is spreading toward your memories."),
    ("W040", "The Tendril Farm", "verdance", "growers", "harvest", "A Grower farm gone strange; the Bloom answers questions now."),
    ("W041", "Sable Last Stand", "copper_belt", "sable", "decide", "Sable's last stand. Payoff of the Sable branch."),
    ("W042", "The Listening Post", "bastion", "choir", "listen", "A Transmission fragment in which Cal recognises the voice as her own."),
    ("W043", "Warden Parliament", "bastion", "wardens", "argue", "The Wardens vote on what Cal is. Nine speaks."),
    ("W044", "The Glass Bloom", "bastion", "kilnfolk", "harvest", "Kilnfolk glass grown by the Bloom: the two crafts become one."),
    ("W045", "Signal Flood", "bastion", "choir", "contain", "The signal Cal boosted floods a coast. Consequence."),
    ("W046", "Mara's Final Offer", "bastion", "wake", "choose", "Mara returns from the edge with a way out, and a price."),
    ("W047", "The Architect's Chamber", "bastion", "architects", "decode", "The Architects' plan: the Foundry was an ark. They begged, at the end, to be let out."),
    ("W048", "Chitinwall Two", "verdance", "growers", "defend", "Chitinwall again, changed by everything Cal did since."),
    ("W049", "Warden Ally Base", "bastion", "wardens", "build", "Nine's base, if allied: Wardens learning to repair instead of erase."),
    ("W050", "The Convergence", "the_rim", "lodge", "hold", "Every hazard at once at a Seam: the Foundry straining against the outside edits."),
    ("W051", "RILL Names Itself", "the_rim", "lodge", "listen", "A Seam that holds still for RILL. It chooses a name."),
    ("W052", "The Memory Sea", "old_core", "architects", "dive", "RILL's forty thousand years, unsealed."),
    ("W053", "RILL's First World", "old_core", "architects", "remember", "The world RILL first watched. The near-confession."),
    ("W054", "The Broken Pattern", "old_core", "architects", "mend", "A Pattern torn by an outside edit. Mend it, or let it heal its own way."),
    ("W055", "Sable Peace", "copper_belt", "sable", "negotiate", "Sable at peace, if the branch allowed it."),
    ("W056", "The Wake Guild End", "the_rim", "wake", "farewell", "The Guild's end; Mara's last message depends on the flag."),
    ("W057", "Transit Void", "the_rim", "lodge", "transit", "Transit only. Silence."),
    ("W058", "The Second Cistern", "old_core", "architects", "mine", "The Architect original of the Dry Cistern. Everything rhymes."),
    ("W059", "Warden's Homeland", "bastion", "wardens", "witness", "Where the Wardens were forged. Payoff of the Warden branch."),
    ("W060", "The Architect's Tomb", "old_core", "architects", "listen", "The name moment: the Transmission says Cal's name, in her own voice."),
    ("W061", "RILL's Last Memory", "old_core", "architects", "remember", "The last sealed memory: RILL was built by Cal and her partner."),
    ("W062", "The Revelation Chamber", "the_door", "architects", "understand", "The Foundry's heart. It kept the unmaking out and the worlds alive; humans found the door and have been editing it. You built it, and went in on purpose."),
    ("W063", "The Branching", "the_door", "architects", "choose", "The choice. Ouroboros logs in Cal's own handwriting."),
    ("W064", "Ending A: The Steward", "the_door", "lodge", "reseal", "Reseal the door from inside. The worlds keep living; the partner is left outside."),
    ("W065", "Ending B: The Crossing", "the_door", "trojan", "cross", "The Earth Approach: the Trojan door, the cloaked ship, Earth, the lab, the partner."),
    ("W066", "Ending C: The Reset", "the_door", "architects", "forget", "Wipe again. The loop continues. You will do all this again."),
    ("W067", "Ending D: The Pattern", "the_door", "architects", "become", "Merge with the waking Foundry. The worlds author themselves; no edit can reach them."),
    ("W068", "The Final World", "the_door", "lodge", "resolve", "The ending's last image and RILL's last line."),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    systems = []
    for s in SYSTEMS:
        oct_, freq, amp = s["terrain"]
        systems.append({
            "id": s["id"], "name": s["name"], "chapters": s["chapters"], "star": s["star"],
            "feature": s["feature"], "peoples": s["people"], "identity": s["identity"],
            "forgeBiome": {
                "schemaVersion": 1, "biomeId": s["id"],
                "terrain": {"octaves": oct_, "frequency": freq, "amplitude": amp},
                "skyboxHex": s["sky"], "fogHex": s["fog"],
                "allowedStructureKitIds": s["kits"],
            },
        })
    worlds = [{"id": w[0], "name": w[1], "systemId": w[2], "peopleId": w[3], "verb": w[4], "beat": w[5]}
              for w in WORLDS]
    ids = {s["id"] for s in SYSTEMS}
    for w in worlds:
        assert w["systemId"] in ids, w
        assert w["peopleId"] in PEOPLES, w
    data = {
        "schemaVersion": 1, "status": "CANON v2 - Terry signed off 2026-12-12",
        "source": "tools/story/story_v2_catalog.py (generated; edit the script, not this file)",
        "bible": "docs/storyboard/STORY_BIBLE_V2.md",
        "peoples": [{"id": k, "name": v[0], "summary": v[1]} for k, v in PEOPLES.items()],
        "systems": systems, "worlds": worlds,
    }
    runtime = ROOT / "Ziptide/Assets/Ziptide/Resources/Story/story_world_catalog_v2.json"
    runtime.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    (OUT / "story_world_catalog_v2.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")

    md = ["# World catalog v2 (generated)", "",
          "Generated by `tools/story/story_v2_catalog.py`; edit the script, then re-run. Ids are unchanged from v1.",
          "Machine-readable twin: `story_world_catalog_v2.json`.", "", "## Peoples", "",
          "| People | Who they are |", "|---|---|"]
    md += ["| **%s** | %s |" % (v[0], v[1]) for v in PEOPLES.values()]
    md += ["", "## Systems", "", "| System | Chapters | Star | What you see | Peoples | Identity |", "|---|---|---|---|---|---|"]
    md += ["| **%s** | %s | %s | %s | %s | %s |" % (s["name"], s["chapters"], s["star"], s["feature"],
            ", ".join(PEOPLES[p][0] for p in s["people"]), s["identity"]) for s in SYSTEMS]
    names = {s["id"]: s["name"] for s in SYSTEMS}
    md += ["", "## Worlds", "", "| Id | World | System | People | Verb | What is there |", "|---|---|---|---|---|---|"]
    md += ["| %s | %s | %s | %s | %s | %s |" % (w[0], w[1], names[w[2]], PEOPLES[w[3]][0], w[4], w[5]) for w in WORLDS]
    (OUT / "WORLD_CATALOG_V2.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    print("systems=%d worlds=%d peoples=%d" % (len(systems), len(worlds), len(PEOPLES)))


if __name__ == "__main__":
    main()
