"""XP gems, currency gems, and health pickups."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

import pygame

from game import sprites


@dataclass
class Pickup:
    kind: str  # xp | currency | health
    x: float
    y: float
    value: float
    radius: float = 8.0
    alive: bool = True
    magnetized: bool = False


class PickupManager:
    def __init__(self) -> None:
        self.pickups: list[Pickup] = []
        self.health_spawn_timer: float = 25.0

    def spawn_from_enemy(self, x: float, y: float, xp: float, currency: float, force_health: bool = False) -> None:
        self.pickups.append(Pickup("xp", x + random.uniform(-6, 6), y + random.uniform(-6, 6), xp))
        if currency > 0 and (currency >= 1 or random.random() < currency):
            self.pickups.append(
                Pickup("currency", x + random.uniform(-8, 8), y + random.uniform(-8, 8), max(1, int(currency)))
            )
        if force_health or random.random() < 0.04:
            self.pickups.append(Pickup("health", x, y, 25))

    def update(self, dt: float, player, run_time: float) -> tuple[float, float, float]:
        """Returns (xp_gained, currency_gained, heal_amount)."""
        self.health_spawn_timer -= dt
        if self.health_spawn_timer <= 0:
            self.health_spawn_timer = random.uniform(20, 35)
            ang = random.uniform(0, math.tau)
            dist = random.uniform(120, 400)
            self.pickups.append(
                Pickup("health", player.x + math.cos(ang) * dist, player.y + math.sin(ang) * dist, 30)
            )

        xp_g = cur_g = heal = 0.0
        magnet = player.magnet
        for p in self.pickups:
            if not p.alive:
                continue
            dx, dy = player.x - p.x, player.y - p.y
            dist = math.hypot(dx, dy)
            if dist < magnet or p.magnetized:
                p.magnetized = True
                if dist > 1:
                    p.x += dx / dist * 420 * dt
                    p.y += dy / dist * 420 * dt
            if dist < player.radius + p.radius:
                p.alive = False
                if p.kind == "xp":
                    xp_g += p.value
                elif p.kind == "currency":
                    cur_g += p.value
                elif p.kind == "health":
                    heal += p.value
        self.pickups = [p for p in self.pickups if p.alive]
        return xp_g, cur_g, heal

    def draw(self, surface: pygame.Surface, cam_x: float, cam_y: float) -> None:
        for p in self.pickups:
            spr = sprites.gem_sprite(p.kind)
            surface.blit(spr, (int(p.x - cam_x - 6), int(p.y - cam_y - 6)))
