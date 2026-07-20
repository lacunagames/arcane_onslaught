"""Level-up upgrade pool and application."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import TYPE_CHECKING

from game.constants import MAX_ACTIVE_SPELLS
from game.spells import SPELL_DEFS

if TYPE_CHECKING:
    from game.player import Player


PASSIVES = [
    ("move_speed", "Swift Boots", "+12% move speed", "speed"),
    ("max_hp", "Vitality", "+20 max HP (heals for same)", "hp"),
    ("regen", "Regeneration", "+1.5 HP/sec", "regen"),
    ("magnet", "Magnet Aura", "+30 pickup radius", "magnet"),
    ("xp_gain", "Scholar", "+15% XP gain", "xp"),
    ("cdr", "Quick Mind", "+8% cooldown reduction", "cdr"),
    ("armor", "Arcane Shield", "+8% damage reduction", "armor"),
    ("luck", "Lucky Charm", "+1 luck (better rolls)", "luck"),
]

# Non-mega spells that can be newly acquired
ACQUIRABLE = [
    "firebolt",
    "frost_shard",
    "chain_lightning",
    "bone_spray",
    "homing_orb",
    "arcane_nova",
    "poison_cloud",
    "blade_vortex",
    "summon_familiar",
]


@dataclass
class UpgradeOffer:
    category: str  # new_spell | spell_up | passive | mega_up
    id: str
    name: str
    desc: str
    icon_spell: str | None = None


def _weighted_choice(luck: int) -> str:
    # Higher luck slightly favors new spells / spell ups
    weights = {
        "spell_up": 35 + luck,
        "new_spell": 25 + luck,
        "passive": 30,
        "mega_up": 10,
    }
    items = list(weights.items())
    total = sum(w for _, w in items)
    r = random.uniform(0, total)
    acc = 0
    for k, w in items:
        acc += w
        if r <= acc:
            return k
    return "passive"


def roll_upgrades(player: Player, count: int = 3) -> list[UpgradeOffer]:
    offers: list[UpgradeOffer] = []
    used = set()
    attempts = 0
    while len(offers) < count and attempts < 40:
        attempts += 1
        cat = _weighted_choice(player.luck)
        offer = None
        if cat == "spell_up" and player.spell_ids:
            sid = random.choice(player.spell_ids)
            lvl = player.spell_levels.get(sid, 1)
            sdef = SPELL_DEFS[sid]
            if lvl < sdef.max_level and f"up_{sid}" not in used:
                offer = UpgradeOffer(
                    "spell_up",
                    sid,
                    f"{sdef.name} Lv.{lvl + 1}",
                    f"Upgrade {sdef.name}: more power & effects",
                    sid,
                )
                used.add(f"up_{sid}")
        elif cat == "new_spell":
            owned = set(player.spell_ids)
            if len(owned) < MAX_ACTIVE_SPELLS:
                candidates = [s for s in ACQUIRABLE if s not in owned]
                if candidates:
                    sid = random.choice(candidates)
                    if f"new_{sid}" not in used:
                        sdef = SPELL_DEFS[sid]
                        offer = UpgradeOffer(
                            "new_spell",
                            sid,
                            sdef.name,
                            sdef.desc,
                            sid,
                        )
                        used.add(f"new_{sid}")
        elif cat == "mega_up":
            if player.mega_level < 5 and "mega" not in used:
                sdef = SPELL_DEFS[player.mega_id]
                offer = UpgradeOffer(
                    "mega_up",
                    player.mega_id,
                    f"{sdef.name} Mega +",
                    f"Stronger mega attack (Lv.{player.mega_level + 1})",
                    player.mega_id,
                )
                used.add("mega")
        else:
            pid, name, desc, _ = random.choice(PASSIVES)
            key = f"pas_{pid}"
            if key not in used:
                offer = UpgradeOffer("passive", pid, name, desc)
                used.add(key)

        if offer:
            offers.append(offer)

    # Fallback fill
    while len(offers) < count:
        pid, name, desc, _ = random.choice(PASSIVES)
        offers.append(UpgradeOffer("passive", pid + str(len(offers)), name, desc))
    return offers[:count]


def apply_upgrade(player: Player, offer: UpgradeOffer) -> None:
    if offer.category == "new_spell":
        if offer.id not in player.spell_ids and len(player.spell_ids) < MAX_ACTIVE_SPELLS:
            player.spell_ids.append(offer.id)
            player.spell_levels[offer.id] = 1
    elif offer.category == "spell_up":
        player.spell_levels[offer.id] = player.spell_levels.get(offer.id, 1) + 1
    elif offer.category == "mega_up":
        player.mega_level += 1
    elif offer.category == "passive":
        pid = offer.id.rstrip("0123456789") if offer.id[-1].isdigit() else offer.id
        # normalize
        for p in PASSIVES:
            if offer.id.startswith(p[0]) or offer.id == p[0]:
                pid = p[0]
                break
        if pid == "move_speed":
            player.speed *= 1.12
        elif pid == "max_hp":
            player.max_hp += 20
            player.hp += 20
        elif pid == "regen":
            player.regen += 1.5
        elif pid == "magnet":
            player.magnet += 30
        elif pid == "xp_gain":
            player.xp_mult += 0.15
        elif pid == "cdr":
            player.cdr = min(0.45, player.cdr + 0.08)
        elif pid == "armor":
            player.armor = min(0.6, player.armor + 0.08)
        elif pid == "luck":
            player.luck += 1
