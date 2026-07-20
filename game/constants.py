"""Global constants and tunable balance values."""

from __future__ import annotations

# --- Display ---
SCREEN_W = 1280
SCREEN_H = 720
FPS = 60
TITLE = "Arcane Onslaught"

# Fixed timestep (seconds)
DT = 1.0 / FPS

# --- World ---
WORLD_W = 4800
WORLD_H = 4800
CAMERA_LERP = 0.18

# --- Player ---
PLAYER_RADIUS = 14
PLAYER_BASE_SPEED = 210.0
PLAYER_DEADZONE = 28.0
PLAYER_BASE_HP = 100.0
PLAYER_BASE_MAGNET = 70.0
PLAYER_HOLD_SPEED_MULT = 1.35  # left-click hold = sprint

# --- Run pacing ---
TARGET_RUN_SECONDS = 15 * 60  # 15 minutes to final boss
MINI_BOSS_INTERVAL = 3 * 60
FINAL_BOSS_TIME = TARGET_RUN_SECONDS

# --- Combat ---
MAX_ACTIVE_SPELLS = 6
INVULN_FLASH_TIME = 0.12
HIT_FLASH_TIME = 0.08

# --- Spatial grid ---
GRID_CELL = 96

# --- Colors (default palette) ---
class Colors:
    BG = (18, 16, 28)
    ARENA = (28, 26, 42)
    ARENA_EDGE = (48, 44, 72)
    GRID = (36, 34, 54)
    UI_BG = (22, 20, 34)
    UI_PANEL = (40, 36, 58)
    UI_BORDER = (90, 80, 130)
    TEXT = (235, 230, 245)
    TEXT_DIM = (160, 150, 180)
    HP = (210, 70, 90)
    HP_BG = (60, 30, 40)
    XP = (90, 180, 255)
    XP_BG = (30, 50, 80)
    CURRENCY = (255, 200, 60)
    ACCENT = (160, 110, 255)
    DANGER = (255, 80, 80)
    OK = (90, 220, 140)
    WHITE = (255, 255, 255)
    BLACK = (0, 0, 0)
    SHADE = (0, 0, 0, 160)


# Colorblind-friendly overrides (deuteranopia-leaning)
class ColorblindColors(Colors):
    HP = (0, 140, 220)
    HP_BG = (20, 50, 80)
    XP = (255, 180, 40)
    XP_BG = (80, 50, 20)
    ACCENT = (100, 200, 255)
    DANGER = (255, 140, 0)
    OK = (255, 220, 80)
    CURRENCY = (255, 255, 120)


# --- Builds ---
BUILDS = {
    "pyromancer": {
        "name": "Pyromancer",
        "desc": "Firebolt auto-attack with burn. Mega: Meteor Storm.",
        "spell": "firebolt",
        "mega": "meteor_storm",
        "color": (255, 120, 50),
        "passive": "Burn DoT on hit",
    },
    "frost_warden": {
        "name": "Frost Warden",
        "desc": "Frost Shard slows foes. Mega: Blizzard.",
        "spell": "frost_shard",
        "mega": "blizzard",
        "color": (120, 200, 255),
        "passive": "Slow on hit",
    },
    "stormcaller": {
        "name": "Stormcaller",
        "desc": "Chain Lightning bounces. Mega: Thunderclap.",
        "spell": "chain_lightning",
        "mega": "thunderclap",
        "color": (220, 210, 80),
        "passive": "Bounce arcs",
    },
    "necromancer": {
        "name": "Necromancer",
        "desc": "Bone Spray fans out. Mega: Summon Wraiths.",
        "spell": "bone_spray",
        "mega": "summon_wraiths",
        "color": (160, 220, 140),
        "passive": "Spread projectiles",
    },
}

# Unlock keys for builds (pyromancer always free)
BUILD_UNLOCK_COST = {
    "pyromancer": 0,
    "frost_warden": 150,
    "stormcaller": 150,
    "necromancer": 200,
}

# Meta shop nodes
META_NODES = [
    {"id": "hp1", "name": "+10 Starting HP", "cost": 50, "prereq": None, "effect": ("max_hp", 10)},
    {"id": "hp2", "name": "+15 Starting HP", "cost": 100, "prereq": "hp1", "effect": ("max_hp", 15)},
    {"id": "spd1", "name": "+8% Move Speed", "cost": 60, "prereq": None, "effect": ("speed", 0.08)},
    {"id": "spd2", "name": "+10% Move Speed", "cost": 120, "prereq": "spd1", "effect": ("speed", 0.10)},
    {"id": "magnet1", "name": "+20 Magnet Radius", "cost": 40, "prereq": None, "effect": ("magnet", 20)},
    {"id": "xp1", "name": "+10% XP Gain", "cost": 80, "prereq": None, "effect": ("xp_mult", 0.10)},
    {"id": "cdr1", "name": "+5% Cooldown Reduction", "cost": 100, "prereq": None, "effect": ("cdr", 0.05)},
    {"id": "armor1", "name": "+5% Damage Reduction", "cost": 90, "prereq": None, "effect": ("armor", 0.05)},
    {"id": "luck1", "name": "+Luck (better upgrades)", "cost": 120, "prereq": None, "effect": ("luck", 1)},
    {"id": "unlock_frost", "name": "Unlock Frost Warden", "cost": 150, "prereq": None, "effect": ("unlock_build", "frost_warden")},
    {"id": "unlock_storm", "name": "Unlock Stormcaller", "cost": 150, "prereq": None, "effect": ("unlock_build", "stormcaller")},
    {"id": "unlock_necro", "name": "Unlock Necromancer", "cost": 200, "prereq": "unlock_frost", "effect": ("unlock_build", "necromancer")},
    {"id": "recolor_crimson", "name": "Cosmetic: Crimson Robes", "cost": 75, "prereq": None, "effect": ("recolor", "crimson")},
    {"id": "recolor_azure", "name": "Cosmetic: Azure Robes", "cost": 75, "prereq": None, "effect": ("recolor", "azure")},
    {"id": "bonus_homing", "name": "Start with Homing Orb", "cost": 250, "prereq": "cdr1", "effect": ("bonus_spell", "homing_orb")},
]

# XP curve: XP needed to go from level L to L+1
def xp_to_next(level: int) -> float:
    return 12.0 + level * 8.0 + (level ** 1.35) * 2.5
