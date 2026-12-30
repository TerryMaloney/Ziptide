"""Vocabulary tables for the world factory. Original, invented content; no protected names.

Every table is data so the Forge can grow it without code changes. Values marked [INF] are this
prototype's starting choices, not measured facts.
"""

from __future__ import annotations

# --- Archetypes: what a world is "for" before any seed is rolled. --------------------------------
# water: none | underground | canals | ocean | ice ; sky: open | none (underground) | dome
ARCHETYPES = {
    "flooded_city":     {"water": "canals", "geology": "sediment", "hazard": "toxic", "sky": "open",
                          "temp": 0.55, "moist": 0.85, "tech": 0.6,
                          "landmarks": ["glass_towers", "crane_line", "drowned_dome"]},
    "underground_works":{"water": "underground", "geology": "limestone", "hazard": "none", "sky": "none",
                          "temp": 0.35, "moist": 0.6, "tech": 0.4,
                          "landmarks": ["light_shaft", "pump_cathedral", "bore_scar"]},
    "glass_desert":     {"water": "none", "geology": "silica", "hazard": "heat", "sky": "open",
                          "temp": 0.9, "moist": 0.1, "tech": 0.3,
                          "landmarks": ["fulgurite_spires", "mirror_array", "half_buried_hull"]},
    "broadcast_ruin":   {"water": "none", "geology": "basalt", "hazard": "static", "sky": "open",
                          "temp": 0.4, "moist": 0.35, "tech": 0.7,
                          "landmarks": ["antenna_forest", "dish_crater", "signal_obelisk"]},
    "fungal_canopy":    {"water": "canals", "geology": "loam", "hazard": "spores", "sky": "dome",
                          "temp": 0.65, "moist": 0.9, "tech": 0.2,
                          "landmarks": ["cap_tower", "root_bridge", "spore_chimney"]},
    "ice_shelf":        {"water": "ice", "geology": "ice", "hazard": "cold", "sky": "open",
                          "temp": 0.05, "moist": 0.5, "tech": 0.35,
                          "landmarks": ["ice_cathedral", "frozen_wave", "crevasse_bridge"]},
    "ocean_platforms":  {"water": "ocean", "geology": "basalt", "hazard": "tide", "sky": "open",
                          "temp": 0.6, "moist": 0.95, "tech": 0.5,
                          "landmarks": ["lantern_rig", "sunken_spire", "kelp_lift"]},
    "volcanic_foundry": {"water": "none", "geology": "basalt", "hazard": "heat", "sky": "open",
                          "temp": 0.85, "moist": 0.25, "tech": 0.75,
                          "landmarks": ["slag_falls", "caldera_forge", "vent_chimneys"]},
    "orbital_station":  {"water": "none", "geology": "metal", "hazard": "vacuum", "sky": "dome",
                          "temp": 0.5, "moist": 0.2, "tech": 0.9,
                          "landmarks": ["spin_ring", "observation_blister", "cargo_spine"]},
    "storm_steppe":     {"water": "none", "geology": "loess", "hazard": "wind", "sky": "open",
                          "temp": 0.45, "moist": 0.4, "tech": 0.3,
                          "landmarks": ["lightning_rods", "kite_towers", "wind_carved_arch"]},
    "crystal_caves":    {"water": "underground", "geology": "quartz", "hazard": "resonance", "sky": "none",
                          "temp": 0.3, "moist": 0.55, "tech": 0.25,
                          "landmarks": ["singing_geode", "prism_lake", "crystal_lattice"]},
    "toxic_marsh":      {"water": "canals", "geology": "peat", "hazard": "toxic", "sky": "open",
                          "temp": 0.6, "moist": 0.8, "tech": 0.35,
                          "landmarks": ["stilt_village", "bloom_mound", "rusted_dredger"]},
}

# --- Biomes, chosen per region by nearest ideal point (Minecraft 1.18-style multi-noise idea). ----
# (id, elevation, moisture, temperature, underground_only)
BIOMES = [
    ("canal_flats", 0.25, 0.85, 0.55, False),
    ("rust_slums", 0.45, 0.6, 0.55, False),
    ("glass_dunes", 0.4, 0.1, 0.9, False),
    ("basalt_ridge", 0.8, 0.3, 0.5, False),
    ("fungal_forest", 0.45, 0.9, 0.65, False),
    ("salt_flat", 0.3, 0.15, 0.6, False),
    ("ice_field", 0.5, 0.5, 0.05, False),
    ("magma_field", 0.55, 0.2, 0.9, False),
    ("reef_shallows", 0.15, 0.95, 0.6, False),
    ("storm_plain", 0.5, 0.4, 0.45, False),
    ("cavern", 0.5, 0.6, 0.35, True),
    ("crystal_grotto", 0.6, 0.55, 0.3, True),
    ("flooded_gallery", 0.2, 0.85, 0.35, True),
]

# --- Resources by geology. (resource, regenPerDay, capacity) [INF] --------------------------------
RESOURCES_BY_GEOLOGY = {
    "sediment": [("scrap", 2.0, 40), ("silt_glass", 1.0, 20)],
    "limestone": [("mineral", 1.5, 50), ("scrap", 0.5, 15)],
    "silica": [("silica", 2.0, 60), ("scrap", 0.5, 10)],
    "basalt": [("ore", 1.2, 50), ("scrap", 1.0, 20)],
    "loam": [("fiber", 2.5, 50), ("spore_meal", 2.0, 40)],
    "ice": [("ice_core", 2.0, 60), ("ore", 0.4, 10)],
    "metal": [("scrap", 3.0, 60), ("parts", 0.8, 20)],
    "loess": [("fiber", 1.5, 40), ("ore", 0.6, 20)],
    "quartz": [("crystal", 1.0, 40), ("mineral", 1.0, 30)],
    "peat": [("peat", 2.0, 50), ("scrap", 1.0, 20)],
}

# --- Occupations: the livelihood graph. --------------------------------------------------------
# extract: takes a resource node; process: turns goods into goods (needs a machine, maybe a utility).
OCCUPATIONS = {
    "scavenger":     {"kind": "extract", "resource": "scrap", "output": "scrap", "rate": 1.0},
    "miner":         {"kind": "extract", "resource": "mineral", "output": "mineral", "rate": 1.0},
    "ore_digger":    {"kind": "extract", "resource": "ore", "output": "ore", "rate": 1.0},
    "sand_sifter":   {"kind": "extract", "resource": "silica", "output": "silica", "rate": 1.0},
    "fiber_picker":  {"kind": "extract", "resource": "fiber", "output": "fiber", "rate": 1.0},
    "spore_farmer":  {"kind": "extract", "resource": "spore_meal", "output": "food", "rate": 1.4},
    "ice_cutter":    {"kind": "extract", "resource": "ice_core", "output": "water", "rate": 1.6},
    "peat_cutter":   {"kind": "extract", "resource": "peat", "output": "fuel", "rate": 1.2},
    "crystal_tuner": {"kind": "extract", "resource": "crystal", "output": "crystal", "rate": 0.8},
    "silt_glazier":  {"kind": "extract", "resource": "silt_glass", "output": "glass", "rate": 0.8},
    "parts_salvor":  {"kind": "extract", "resource": "parts", "output": "parts", "rate": 0.8},
    "smelter":       {"kind": "process", "inputs": {"ore": 1.0}, "output": "metal", "rate": 0.8,
                      "machine": "furnace", "utility": "power"},
    "fabricator":    {"kind": "process", "inputs": {"scrap": 1.0}, "output": "parts", "rate": 0.7,
                      "machine": "workbench", "utility": "power"},
    "glassblower":   {"kind": "process", "inputs": {"silica": 1.0}, "output": "glass", "rate": 0.8,
                      "machine": "kiln", "utility": "power"},
    "weaver":        {"kind": "process", "inputs": {"fiber": 1.0}, "output": "cloth", "rate": 0.9,
                      "machine": "loom", "utility": None},
    "hydro_grower":  {"kind": "process", "inputs": {"water": 0.5}, "output": "food", "rate": 1.5,
                      "machine": "grow_rack", "utility": "power"},
    "condenser_hand":{"kind": "process", "inputs": {}, "output": "water", "rate": 1.2,
                      "machine": "condenser", "utility": "power"},
    "pump_keeper":   {"kind": "process", "inputs": {}, "output": "water", "rate": 2.0,
                      "machine": "pump", "utility": "water"},
    "dock_hand":     {"kind": "process", "inputs": {}, "output": "trade_capacity", "rate": 1.0,
                      "machine": "crane", "utility": "signal"},
    "lamp_tender":   {"kind": "service", "inputs": {"fuel": 0.3}, "output": "safety", "rate": 1.0,
                      "machine": None, "utility": None},
}

ESSENTIALS = ("food", "water")  # every settlement consumes these per person per day
CONSUMPTION_PER_100 = {"food": 1.0, "water": 1.0}

# Utilities and what restores them. "needs" makes realistic dependency chains; cycles are possible
# on purpose (a pump needs power, a steam plant needs water) and are caught by validate.py.
UTILITIES = {
    "power": {"source": "power_plant", "repairPart": "parts", "needs": []},
    "water": {"source": "pump_station", "repairPart": "parts", "needs": ["power"]},
    "signal": {"source": "relay_mast", "repairPart": "parts", "needs": ["power"]},
}
STEAM_POWER_NEEDS_WATER_CHANCE = 0.25  # [INF] creates power<->water cycles in some worlds

# --- History: events first, causes rationalised afterwards (Caves of Qud's method [LU5]). --------
# requires: world state tags this event needs; if absent the event CREATES its cause (Qud: "the
# effect causes the cause"). leaves: trace kinds placed in the world for the player to find.
HISTORY_EVENTS = {
    "founding":   {"domains": ["settlement"], "requires": [], "sets": ["settled"], "leaves": ["foundation_stone"]},
    "boom":       {"domains": ["industry"], "requires": ["settled"], "sets": ["prosperous"], "leaves": ["old_billboard", "abandoned_rig"]},
    "flood":      {"domains": ["water"], "requires": [], "sets": ["flooded_once"], "leaves": ["high_water_mark", "silted_street"]},
    "outage":     {"domains": ["power"], "requires": ["prosperous"], "sets": ["utility_broken"], "leaves": ["dead_switchboard"]},
    "migration":  {"domains": ["people"], "requires": ["settled"], "sets": ["mixed_customs"], "leaves": ["shrine_of_two_styles", "boarded_quarter"]},
    "feud":       {"domains": ["people"], "requires": ["settled"], "sets": ["divided"], "leaves": ["painted_border", "broken_bridge"]},
    "blight":     {"domains": ["ecology"], "requires": [], "sets": ["fields_failed"], "leaves": ["dead_orchard", "quarantine_sign"]},
    "expedition": {"domains": ["discovery"], "requires": ["settled"], "sets": ["mapped_far"], "leaves": ["survey_cairn", "lost_camp"]},
    "reconcile":  {"domains": ["people"], "requires": ["divided"], "sets": ["festival"], "leaves": ["mended_bridge", "festival_masks"]},
    "salvage_rush": {"domains": ["industry"], "requires": [], "sets": ["scrapped"], "leaves": ["stripped_hulk"]},
}

# Generated history never touches campaign threads. Canon guard (validate.py) refuses these tags in
# any generated record. Taken from Story Bible v2 truths the campaign owns (names only, no spoilers).
FORBIDDEN_THEMES = [
    "relay_true_nature", "architect_reveal", "vex", "trojan_project", "foundry", "cal_identity",
    "quarantine_truth", "transmission_fragment", "rill_origin",
]

# --- Species: alien body plans (Terry, Dec 29: no Earth animals; different on every planet). -----
BODY_PLANS = {
    "hexapod":   {"radius": 0.6, "habitats": ["rust_slums", "storm_plain", "basalt_ridge", "salt_flat"]},
    "drifter":   {"radius": 0.4, "habitats": ["reef_shallows", "canal_flats", "flooded_gallery", "fungal_forest"]},
    "burrower":  {"radius": 0.5, "habitats": ["glass_dunes", "salt_flat", "cavern", "magma_field"]},
    "swarm":     {"radius": 0.3, "habitats": ["cavern", "fungal_forest", "canal_flats", "crystal_grotto"]},
    "shellback": {"radius": 0.9, "habitats": ["ice_field", "reef_shallows", "basalt_ridge", "magma_field"]},
    "tendril":   {"radius": 0.5, "habitats": ["fungal_forest", "canal_flats", "crystal_grotto", "flooded_gallery"]},
    "glider":    {"radius": 0.5, "habitats": ["storm_plain", "ice_field", "glass_dunes", "rust_slums"]},
}
SYLLABLES_A = ["ka", "vo", "shi", "ur", "tel", "mor", "qi", "zan", "ree", "oth", "pel", "yu", "dra", "fen"]
SYLLABLES_B = ["lith", "ven", "dar", "ix", "mok", "sul", "tra", "nee", "gor", "phi", "zel", "orn", "ka", "vey"]

# --- Identity vocabulary (the "three-second read"). -------------------------------------------
SKIES = ["sodium_haze", "banded_giant", "twin_suns", "aurora_sheet", "starless_black", "storm_wall",
         "ring_arc", "green_dawn", "ash_red", "cavern_glow", "dome_lattice", "eclipse_halo"]
PALETTES = ["rust_green", "bone_white", "ink_blue", "ember_orange", "violet_teal", "sand_gold",
            "frost_cyan", "moss_black", "coral_pink", "slate_amber", "chrome_red", "jade_grey"]
SOUND_BEDS = ["industrial_drip", "wind_chimes", "deep_hum", "surf_wash", "crackling_static",
              "glass_tinkle", "cave_echo", "thunder_roll", "insect_choir", "geothermal_hiss",
              "ice_groan", "station_whirr"]
SIGNATURE_VERBS = ["reseat_relay", "restart_pumps", "tune_crystals", "ride_thermals", "cut_ice",
                   "steer_tides", "light_beacons", "reroute_power", "ferry_cargo", "map_echoes",
                   "graft_spores", "calm_storms"]

DISCOVERY_PAYOFFS = ["mural_reveal", "hidden_room", "machine_wakes", "view_opens", "creature_ritual",
                     "song_plays", "map_fragment", "keepsake", "light_show", "garden_blooms"]
CLUE_SOURCES = ["trace", "rumor", "scanner", "view"]

# --- Agents for the spatial (swept volume) checks. Radii in metres. [INF] ------------------------
AGENT_CLASSES = {"player": 0.25, "npc": 0.3, "cart": 0.9, "creature_small": 0.3, "creature_large": 0.9}
ROUTE_MIN_CLEAR_M = 0.3  # clearance kept on both sides of the widest agent that uses a route [INF]
