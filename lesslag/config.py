"""LessLag configuration: block sets and scoring weights.

Researched from public DonutSMP base-finder write-ups (ChunkFinder /
ClusterFinder / StorageESP style scoring): a base is not one block, it is
*several* player-made things together in one chunk -- storage, workstations,
farms, signs/markers, shaft blocks and unnatural building blocks.  Single
categories (e.g. torches in a cave) score low; combinations score high.

Weights are deliberately simple integers so the score is explainable in
the report ("+25 sign, +10 chest, +8 furnace ...").
"""

from __future__ import annotations

# --- Block sets (names without the "minecraft:" prefix) ---------------------

SIGNS = {
    "oak_sign", "spruce_sign", "birch_sign", "jungle_sign", "acacia_sign",
    "dark_oak_sign", "mangrove_sign", "cherry_sign", "pale_oak_sign",
    "bamboo_sign", "crimson_sign", "warped_sign",
    "oak_wall_sign", "spruce_wall_sign", "birch_wall_sign", "jungle_wall_sign",
    "acacia_wall_sign", "dark_oak_wall_sign", "mangrove_wall_sign",
    "cherry_wall_sign", "pale_oak_wall_sign", "bamboo_wall_sign",
    "crimson_wall_sign", "warped_wall_sign",
    "oak_hanging_sign", "spruce_hanging_sign", "birch_hanging_sign",
    "jungle_hanging_sign", "acacia_hanging_sign", "dark_oak_hanging_sign",
    "mangrove_hanging_sign", "cherry_hanging_sign", "pale_oak_hanging_sign",
    "bamboo_hanging_sign", "crimson_hanging_sign", "warped_hanging_sign",
    "oak_wall_hanging_sign", "spruce_wall_hanging_sign",
    "birch_wall_hanging_sign", "jungle_wall_hanging_sign",
    "acacia_wall_hanging_sign", "dark_oak_wall_hanging_sign",
    "mangrove_wall_hanging_sign", "cherry_wall_hanging_sign",
    "pale_oak_wall_hanging_sign", "bamboo_wall_hanging_sign",
    "crimson_wall_hanging_sign", "warped_wall_hanging_sign",
    "sign", "wall_sign", "hanging_sign", "wall_hanging_sign",
}

CONTAINERS = {
    "chest", "trapped_chest", "barrel", "shulker_box", "ender_chest",
    "hopper", "dispenser", "dropper", "furnace_minecart",
}

WORKSTATIONS = {
    "furnace", "blast_furnace", "smoker", "crafting_table",
    "enchanting_table", "anvil", "chipped_anvil", "damaged_anvil",
    "brewing_stand", "smithing_table", "loom", "stonecutter", "grindstone",
    "cartography_table", "fletching_table", "lectern", "composter",
    "cauldron", "beacon", "jukebox", "note_block", "bell",
}

FARM_BLOCKS = {
    "farmland", "wheat", "carrots", "potatoes", "beetroots",
    "sugar_cane", "nether_wart", "melon_stem", "pumpkin_stem",
    "sweet_berry_bush", "hay_block", "amethyst_cluster",
    "budding_amethyst", "cactus", "cocoa", "glow_berries",
    "kelp", "kelp_plant", "seagrass", "tall_seagrass",
}

LIGHT_BLOCKS = {
    "torch", "wall_torch", "soul_torch", "soul_wall_torch", "lantern",
    "soul_lantern", "glowstone", "sea_lantern", "jack_o_lantern",
    "end_rod", "frog_light", "glow_lichen", "campfire", "soul_campfire",
    "redstone_torch", "redstone_wall_torch", "redstone_lamp",
    "copper_bulb", "ochre_copper_bulb", "pearlescent_copper_bulb",
    "verdigris_copper_bulb",
}

UNNATURAL_BUILDING = {
    # planks / logs / wood
    "oak_planks", "spruce_planks", "birch_planks", "jungle_planks",
    "acacia_planks", "dark_oak_planks", "mangrove_planks", "cherry_planks",
    "pale_oak_planks", "bamboo_planks", "crimson_planks", "warped_planks",
    "oak_log", "spruce_log", "birch_log", "jungle_log", "acacia_log",
    "dark_oak_log", "mangrove_log", "cherry_log", "pale_oak_log",
    "bamboo_block", "crimson_stem", "warped_stem",
    "stripped_oak_log", "stripped_spruce_log", "stripped_birch_log",
    "stripped_jungle_log", "stripped_acacia_log", "stripped_dark_oak_log",
    "stripped_mangrove_log", "stripped_cherry_log", "stripped_pale_oak_log",
    "stripped_bamboo_block", "stripped_crimson_stem", "stripped_warped_stem",
    # glass / bricks / stone variants that rarely occur naturally in bulk
    "glass", "white_stained_glass", "black_stained_glass", "tinted_glass",
    "bricks", "stone_bricks", "mossy_stone_bricks", "cracked_stone_bricks",
    "chiseled_stone_bricks", "deepslate_bricks", "deepslate_tiles",
    "nether_bricks", "red_nether_bricks", "purpur_block", "purpur_pillar",
    "quartz_block", "smooth_quartz", "chiseled_quartz_block",
    "obsidian", "crying_obsidian", "nether_portal",
    "wool", "white_wool", "black_wool", "red_wool", "blue_wool",
    "white_concrete", "black_concrete", "gray_concrete", "light_gray_concrete",
    "white_terracotta", "black_terracotta", "red_terracotta",
    "cobblestone", "mossy_cobblestone", "sandstone", "smooth_sandstone",
    "red_sandstone", "prismarine", "prismarine_bricks", "dark_prismarine",
    "end_stone_bricks", "polished_deepslate", "polished_blackstone",
    "blackstone", "polished_blackstone_bricks",
    # slabs / stairs / doors / fences / walls (handled by suffix too)
    "oak_slab", "spruce_slab", "birch_slab", "jungle_slab", "acacia_slab",
    "dark_oak_slab", "mangrove_slab", "cherry_slab", "pale_oak_slab",
    "bamboo_slab", "crimson_slab", "warped_slab", "stone_slab",
    "cobblestone_slab", "oak_stairs", "spruce_stairs", "birch_stairs",
    "jungle_stairs", "acacia_stairs", "dark_oak_stairs", "mangrove_stairs",
    "cherry_stairs", "pale_oak_stairs", "bamboo_stairs", "crimson_stairs",
    "warped_stairs", "stone_stairs", "cobblestone_stairs",
    "oak_door", "spruce_door", "birch_door", "jungle_door", "acacia_door",
    "dark_oak_door", "mangrove_door", "cherry_door", "pale_oak_door",
    "bamboo_door", "crimson_door", "warped_door", "iron_door",
    "oak_fence", "spruce_fence", "birch_fence", "jungle_fence",
    "acacia_fence", "dark_oak_fence", "mangrove_fence", "cherry_fence",
    "pale_oak_fence", "bamboo_fence", "crimson_fence", "warped_fence",
    "cobblestone_wall", "stone_brick_wall", "nether_brick_wall",
    "oak_trapdoor", "spruce_trapdoor", "birch_trapdoor", "jungle_trapdoor",
    "acacia_trapdoor", "dark_oak_trapdoor", "mangrove_trapdoor",
    "cherry_trapdoor", "pale_oak_trapdoor", "bamboo_trapdoor",
    "crimson_trapdoor", "warped_trapdoor", "iron_trapdoor",
}

SHAFT_BLOCKS = {
    "ladder", "scaffolding", "vine", "weeping_vines", "twisting_vines",
    "water", "lava", "obsidian", "crying_obsidian", "iron_bars", "chain",
    "honey_block", "slime_block", "hopper", "soul_sand", "soul_soil",
    "magma_block", "bubble_column", "powder_snow", "pointed_dripstone",
}

MARKERS = {
    "item_frame", "glow_item_frame", "painting", "bed", "white_bed",
    "black_bed", "red_bed", "blue_bed", "banner", "white_banner",
    "black_banner", "flower_pot", "armor_stand", "lectern",
    "end_crystal", "dragon_egg", "conduit",
}

ORES = {
    "diamond_ore", "deepslate_diamond_ore", "ancient_debris",
    "gold_ore", "deepslate_gold_ore", "nether_gold_ore",
    "iron_ore", "deepslate_iron_ore", "coal_ore", "deepslate_coal_ore",
    "lapis_ore", "deepslate_lapis_ore", "redstone_ore", "deepslate_redstone_ore",
    "emerald_ore", "deepslate_emerald_ore", "copper_ore", "deepslate_copper_ore",
    "nether_quartz_ore", "glowstone", "netherite_block",
    "diamond_block", "gold_block", "iron_block", "emerald_block",
    "netherite_block", "raw_gold_block", "raw_iron_block",
}

# Suffix rules catch slabs/stairs/etc. for wood types we did not list.
BUILDING_SUFFIXES = ("_slab", "_stairs", "_door", "_fence", "_wall",
                     "_trapdoor", "_planks", "_log", "_stem")

# --- Weights ----------------------------------------------------------------
WEIGHTS = {
    "sign": 25,
    "container": 10,
    "workstation": 8,
    "marker": 7,
    "farm": 6,
    "shaft": 5,
    "building": 3,
    "light": 2,
    "ore": 1,
}

# Caps so one category alone cannot fake a base (e.g. a torch cave).
CAPS = {
    "sign": 75,
    "container": 60,
    "workstation": 48,
    "marker": 35,
    "farm": 48,
    "shaft": 30,
    "building": 45,
    "light": 20,
    "ore": 20,
}

FARM_CLUSTER_BONUS = 15      # >=10 farm blocks in one chunk
FARM_CLUSTER_MIN = 10
HIDDEN_BEDROCK_BONUS = 20    # evidence at y <= -40 (near bedrock layer)
HIDDEN_BEDROCK_Y = -40
STASH_MIN_CONTAINERS = 3
STASH_MAX_BUILDING = 5

# Evidence tiers: cave noise (torches, water, exposed ore) can pile up points
# but is never proof a player built anything. A "possible base" needs at
# least one *player-made* block; a "likely base" needs real craftsmanship.
STRONG_CATEGORIES = ("sign", "container", "workstation")
CRAFTED_CATEGORIES = ("building", "farm", "marker")
# Occur naturally too: useful signal, never proof of a player.
NATURAL_CATEGORIES = ("shaft", "light", "ore")
POSSIBLE_MIN_PLAYER = 1    # 1+ player-made block -> possible base
LIKELY_MIN_PLAYER = 4      # 4+ player-made blocks -> likely base (with score)

# Score bands (same idea as public finders: hint, not guarantee).
LIKELY_BASE = 50
POSSIBLE_BASE = 25

# --fast only knows a block type *exists* in a chunk, not how many there are.
# Give each present category a notional count so a chunk with many distinct
# player-made block types still outranks plain cave noise.
FAST_PRESENCE_COUNT = {
    "sign": 1, "container": 3, "workstation": 2, "marker": 2,
    "farm": 3, "shaft": 1, "building": 4, "light": 1, "ore": 1,
}
FAST_PRESENCE_CAP = 3      # distinct block types per category that count
