"""Player wizard — cursor-follow movement and stats."""

from __future__ import annotations

from dataclasses import dataclass, field

import pygame

from game import sprites
from game.constants import (
    PLAYER_BASE_HP,
    PLAYER_BASE_MAGNET,
    PLAYER_BASE_SPEED,
    PLAYER_DEADZONE,
    PLAYER_HOLD_SPEED_MULT,
    PLAYER_RADIUS,
    WORLD_H,
    WORLD_W,
)


RECOLOR_MAP = {
    "default": None,
    "crimson": (200, 60, 70),
    "azure": (70, 130, 220),
}


@dataclass
class Player:
    x: float
    y: float
    build_id: str
    color: tuple[int, int, int]
    max_hp: float = PLAYER_BASE_HP
    hp: float = PLAYER_BASE_HP
    speed: float = PLAYER_BASE_SPEED
    magnet: float = PLAYER_BASE_MAGNET
    xp: float = 0.0
    level: int = 1
    xp_mult: float = 1.0
    cdr: float = 0.0  # cooldown reduction 0-0.5
    armor: float = 0.0  # damage reduction 0-0.6
    luck: int = 0
    regen: float = 0.0
    radius: float = PLAYER_RADIUS
    invuln: float = 0.0
    facing: tuple[float, float] = (1.0, 0.0)
    spell_ids: list[str] = field(default_factory=list)
    spell_levels: dict[str, int] = field(default_factory=dict)
    mega_id: str = "meteor_storm"
    mega_level: int = 1
    mega_cd: float = 0.0
    mega_cd_max: float = 12.0
    kills: int = 0
    currency_earned: float = 0.0
    alive: bool = True
    recolor: str = "default"

    def apply_meta(self, bonuses: dict) -> None:
        self.max_hp += bonuses.get("max_hp", 0)
        self.hp = self.max_hp
        self.speed *= 1.0 + bonuses.get("speed", 0)
        self.magnet += bonuses.get("magnet", 0)
        self.xp_mult += bonuses.get("xp_mult", 0)
        self.cdr += bonuses.get("cdr", 0)
        self.armor += bonuses.get("armor", 0)
        self.luck += int(bonuses.get("luck", 0))

    def update_movement(self, mouse_world: tuple[float, float], hold_sprint: bool, dt: float) -> None:
        if not self.alive:
            return
        mx, my = mouse_world
        dx, dy = mx - self.x, my - self.y
        dist = (dx * dx + dy * dy) ** 0.5
        if dist > PLAYER_DEADZONE:
            nx, ny = dx / dist, dy / dist
            self.facing = (nx, ny)
            spd = self.speed * (PLAYER_HOLD_SPEED_MULT if hold_sprint else 1.0)
            self.x += nx * spd * dt
            self.y += ny * spd * dt
        self.x = max(self.radius, min(WORLD_W - self.radius, self.x))
        self.y = max(self.radius, min(WORLD_H - self.radius, self.y))

        if self.regen > 0 and self.hp < self.max_hp:
            self.hp = min(self.max_hp, self.hp + self.regen * dt)
        if self.invuln > 0:
            self.invuln -= dt
        if self.mega_cd > 0:
            self.mega_cd -= dt

    def take_damage(self, amount: float) -> float:
        if self.invuln > 0 or not self.alive:
            return 0.0
        dealt = amount * (1.0 - min(0.6, self.armor))
        self.hp -= dealt
        self.invuln = 0.35
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
        return dealt

    def heal(self, amount: float) -> None:
        self.hp = min(self.max_hp, self.hp + amount)

    def add_xp(self, amount: float) -> int:
        """Returns number of levels gained."""
        if not self.alive:
            return 0
        from game.constants import xp_to_next

        self.xp += amount * self.xp_mult
        gained = 0
        while self.xp >= xp_to_next(self.level):
            self.xp -= xp_to_next(self.level)
            self.level += 1
            gained += 1
        return gained

    def mega_ready(self) -> bool:
        return self.mega_cd <= 0 and self.alive

    def trigger_mega(self) -> None:
        # Cooldown reduced slightly by CDR and mega level
        base = max(6.0, 14.0 - self.mega_level * 0.8)
        self.mega_cd_max = base * (1.0 - min(0.45, self.cdr))
        self.mega_cd = self.mega_cd_max

    def draw(self, surface: pygame.Surface, cam_x: float, cam_y: float) -> None:
        color = RECOLOR_MAP.get(self.recolor) or self.color
        spr = sprites.wizard_sprite(color)
        sx = int(self.x - cam_x - spr.get_width() / 2)
        sy = int(self.y - cam_y - spr.get_height() / 2)
        if self.invuln > 0 and int(self.invuln * 20) % 2 == 0:
            # flash
            ghost = spr.copy()
            ghost.fill((255, 255, 255, 120), special_flags=pygame.BLEND_RGBA_ADD)
            surface.blit(ghost, (sx, sy))
        else:
            surface.blit(spr, (sx, sy))
