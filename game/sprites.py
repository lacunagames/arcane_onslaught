"""Programmatic placeholder sprites — swap Surfaces later for real art."""

from __future__ import annotations

import math
from functools import lru_cache

import pygame


def _circle(size: int, color: tuple, outline: tuple | None = None) -> pygame.Surface:
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    r = size // 2
    if outline:
        pygame.draw.circle(s, outline, (r, r), r)
        pygame.draw.circle(s, color, (r, r), max(1, r - 2))
    else:
        pygame.draw.circle(s, color, (r, r), r)
    return s


def _diamond(size: int, color: tuple) -> pygame.Surface:
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size // 2
    pts = [(c, 1), (size - 2, c), (c, size - 2), (1, c)]
    pygame.draw.polygon(s, color, pts)
    pygame.draw.polygon(s, (255, 255, 255, 80), pts, 1)
    return s


@lru_cache(maxsize=64)
def wizard_sprite(color: tuple[int, int, int], size: int = 32) -> pygame.Surface:
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    cx, cy = size // 2, size // 2
    # Robe
    pygame.draw.ellipse(s, color, (4, 10, size - 8, size - 12))
    # Hood
    hood = tuple(min(255, c + 30) for c in color)
    pygame.draw.circle(s, hood, (cx, cy - 4), size // 3)
    # Face
    pygame.draw.circle(s, (240, 220, 200), (cx, cy - 2), size // 6)
    # Staff
    pygame.draw.line(s, (180, 150, 90), (cx + 8, cy - 10), (cx + 10, cy + 12), 2)
    pygame.draw.circle(s, (200, 160, 255), (cx + 8, cy - 12), 4)
    return s


@lru_cache(maxsize=128)
def enemy_sprite(kind: str, size: int, color: tuple[int, int, int]) -> pygame.Surface:
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    cx, cy = size // 2, size // 2
    if kind in ("imp", "bat"):
        pygame.draw.circle(s, color, (cx, cy), size // 2 - 1)
        # Wings / horns
        pygame.draw.polygon(s, color, [(2, cy), (cx - 4, cy - 6), (cx - 2, cy)])
        pygame.draw.polygon(s, color, [(size - 2, cy), (cx + 4, cy - 6), (cx + 2, cy)])
        pygame.draw.circle(s, (255, 80, 80), (cx - 3, cy - 1), 2)
        pygame.draw.circle(s, (255, 80, 80), (cx + 3, cy - 1), 2)
    elif kind in ("husk", "golem"):
        pygame.draw.rect(s, color, (3, 3, size - 6, size - 6), border_radius=4)
        pygame.draw.rect(s, (40, 40, 50), (cx - 4, cy - 2, 8, 6))
    elif kind == "cultist":
        pygame.draw.polygon(s, color, [(cx, 2), (size - 3, size - 3), (3, size - 3)])
        pygame.draw.circle(s, (220, 200, 180), (cx, cy - 2), 4)
    elif kind == "hellhound":
        pygame.draw.ellipse(s, color, (2, size // 3, size - 4, size // 2))
        pygame.draw.circle(s, color, (size - 8, size // 2), size // 4)
        pygame.draw.circle(s, (255, 120, 40), (size - 5, size // 2 - 2), 2)
    elif kind in ("wraith", "shadow_reaper"):
        for i in range(3):
            a = 80 - i * 20
            pygame.draw.ellipse(s, (*color, a), (4 + i, 2 + i * 2, size - 8 - i * 2, size - 4 - i))
        pygame.draw.circle(s, (255, 255, 255), (cx - 3, cy - 2), 2)
        pygame.draw.circle(s, (255, 255, 255), (cx + 3, cy - 2), 2)
    elif kind == "dark_mage":
        pygame.draw.circle(s, color, (cx, cy + 2), size // 2 - 2)
        pygame.draw.polygon(s, (80, 40, 120), [(cx, 1), (cx + 8, cy), (cx - 8, cy)])
        pygame.draw.circle(s, (180, 80, 255), (cx, cy), 4)
    elif kind == "mini_boss":
        pygame.draw.circle(s, color, (cx, cy), size // 2 - 1)
        pygame.draw.circle(s, (255, 220, 80), (cx, cy), size // 2 - 1, 2)
        pygame.draw.circle(s, (255, 255, 255), (cx - 5, cy - 3), 3)
        pygame.draw.circle(s, (255, 255, 255), (cx + 5, cy - 3), 3)
    elif kind == "final_boss":
        pygame.draw.circle(s, color, (cx, cy), size // 2 - 2)
        pygame.draw.arc(s, (255, 80, 120), (2, 2, size - 4, size - 4), 0, math.pi * 1.5, 3)
        for ang in range(0, 360, 60):
            rad = math.radians(ang)
            px = cx + int(math.cos(rad) * (size // 2 - 4))
            py = cy + int(math.sin(rad) * (size // 2 - 4))
            pygame.draw.circle(s, (255, 200, 80), (px, py), 3)
    else:
        pygame.draw.circle(s, color, (cx, cy), size // 2 - 1)
    return s


@lru_cache(maxsize=64)
def projectile_sprite(kind: str, size: int, color: tuple[int, int, int]) -> pygame.Surface:
    if kind in ("bolt", "shard", "bone", "orb"):
        return _diamond(size, color) if kind != "orb" else _circle(size, color, (255, 255, 255))
    if kind == "aoe":
        s = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(s, (*color, 60), (size // 2, size // 2), size // 2)
        pygame.draw.circle(s, (*color, 140), (size // 2, size // 2), size // 2, 2)
        return s
    return _circle(size, color)


@lru_cache(maxsize=32)
def gem_sprite(kind: str, size: int = 12) -> pygame.Surface:
    if kind == "xp":
        return _diamond(size, (90, 180, 255))
    if kind == "currency":
        return _diamond(size, (255, 200, 60))
    if kind == "health":
        s = pygame.Surface((size, size), pygame.SRCALPHA)
        c = size // 2
        pygame.draw.circle(s, (220, 60, 80), (c - 2, c - 1), size // 3)
        pygame.draw.circle(s, (220, 60, 80), (c + 2, c - 1), size // 3)
        pygame.draw.polygon(s, (220, 60, 80), [(1, c), (c, size - 1), (size - 1, c)])
        return s
    return _circle(size, (200, 200, 200))


@lru_cache(maxsize=32)
def spell_icon(spell_id: str, size: int = 28) -> pygame.Surface:
    colors = {
        "firebolt": (255, 120, 40),
        "frost_shard": (120, 200, 255),
        "chain_lightning": (240, 230, 80),
        "bone_spray": (200, 220, 180),
        "homing_orb": (180, 100, 255),
        "arcane_nova": (160, 80, 255),
        "poison_cloud": (80, 200, 80),
        "blade_vortex": (200, 200, 220),
        "summon_familiar": (255, 180, 120),
        "meteor_storm": (255, 80, 40),
        "blizzard": (160, 220, 255),
        "thunderclap": (255, 240, 100),
        "summon_wraiths": (140, 200, 160),
    }
    color = colors.get(spell_id, (180, 160, 220))
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.rect(s, (30, 28, 45), (0, 0, size, size), border_radius=4)
    pygame.draw.rect(s, color, (2, 2, size - 4, size - 4), border_radius=3)
    pygame.draw.circle(s, (255, 255, 255, 120), (size // 2, size // 2), size // 5)
    return s
