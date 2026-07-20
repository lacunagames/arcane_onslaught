"""Lightweight particle system (programmatic draw)."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

import pygame


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    color: tuple
    size: float
    kind: str = "dot"  # dot | ring | spark


@dataclass
class DamageNumber:
    x: float
    y: float
    text: str
    color: tuple
    life: float = 0.7
    max_life: float = 0.7
    vy: float = -40.0


@dataclass
class ParticleSystem:
    particles: list[Particle] = field(default_factory=list)
    numbers: list[DamageNumber] = field(default_factory=list)

    def burst(
        self,
        x: float,
        y: float,
        color: tuple,
        count: int = 8,
        speed: float = 80.0,
        life: float = 0.4,
        size: float = 3.0,
    ) -> None:
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(speed * 0.3, speed)
            self.particles.append(
                Particle(
                    x,
                    y,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd,
                    life,
                    life,
                    color,
                    size * random.uniform(0.6, 1.2),
                )
            )

    def ring(self, x: float, y: float, color: tuple, life: float = 0.35) -> None:
        self.particles.append(Particle(x, y, 0, 0, life, life, color, 8.0, kind="ring"))

    def damage_number(self, x: float, y: float, amount: float, crit: bool = False) -> None:
        color = (255, 220, 80) if crit else (255, 230, 230)
        text = f"{int(amount)}"
        self.numbers.append(DamageNumber(x + random.uniform(-6, 6), y, text, color))

    def update(self, dt: float) -> None:
        alive: list[Particle] = []
        for p in self.particles:
            p.life -= dt
            if p.life <= 0:
                continue
            if p.kind == "ring":
                p.size += 120 * dt
            else:
                p.x += p.vx * dt
                p.y += p.vy * dt
                p.vx *= 0.92
                p.vy *= 0.92
            alive.append(p)
        self.particles = alive

        nums: list[DamageNumber] = []
        for n in self.numbers:
            n.life -= dt
            if n.life <= 0:
                continue
            n.y += n.vy * dt
            nums.append(n)
        self.numbers = nums

    def draw(self, surface: pygame.Surface, cam_x: float, cam_y: float, font: pygame.font.Font) -> None:
        for p in self.particles:
            sx, sy = int(p.x - cam_x), int(p.y - cam_y)
            t = p.life / p.max_life
            if p.kind == "ring":
                a = max(0, min(255, int(180 * t)))
                col = (*p.color[:3], a) if len(p.color) == 3 else p.color
                pygame.draw.circle(surface, col[:3], (sx, sy), int(p.size), 2)
            else:
                pygame.draw.circle(surface, p.color[:3], (sx, sy), max(1, int(p.size * t)))

        for n in self.numbers:
            a = n.life / n.max_life
            img = font.render(n.text, True, n.color)
            img.set_alpha(int(255 * a))
            surface.blit(img, (int(n.x - cam_x), int(n.y - cam_y)))
