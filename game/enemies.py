"""Enemy types, behaviors, and telegraphed attacks."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

import pygame

from game import sprites
from game.constants import WORLD_H, WORLD_W


@dataclass
class EnemyProjectile:
    x: float
    y: float
    vx: float
    vy: float
    damage: float
    radius: float = 6.0
    life: float = 2.5
    color: tuple = (200, 80, 200)
    alive: bool = True


@dataclass
class Enemy:
    kind: str
    x: float
    y: float
    hp: float
    max_hp: float
    speed: float
    contact_damage: float
    radius: float
    xp: float
    currency: float
    color: tuple
    size: int
    behavior: str  # chase | erratic | charge | ranged | caster | boss_orbit | final
    attack_cd: float = 0.0
    attack_period: float = 1.5
    telegraph: float = 0.0
    telegraph_max: float = 0.0
    charge_vx: float = 0.0
    charge_vy: float = 0.0
    charge_time: float = 0.0
    slow_mult: float = 1.0
    slow_timer: float = 0.0
    burn: float = 0.0
    burn_tick: float = 0.0
    hit_flash: float = 0.0
    alive: bool = True
    is_boss: bool = False
    is_final: bool = False
    name: str = ""
    phase: int = 1
    err_timer: float = 0.0
    err_dir: tuple[float, float] = (1.0, 0.0)
    aoes: list = field(default_factory=list)  # pending slam markers

    def apply_slow(self, amount: float, duration: float) -> None:
        self.slow_mult = min(self.slow_mult, 1.0 - amount)
        self.slow_timer = max(self.slow_timer, duration)

    def apply_burn(self, dps: float, duration: float = 2.0) -> None:
        self.burn = max(self.burn, dps)
        # extend via burn_tick reuse: store remaining in telegraph? use aoes hack — keep simple
        self.burn_tick = max(getattr(self, "_burn_life", 0), duration)
        self._burn_life = self.burn_tick

    def take_damage(self, amount: float) -> float:
        if not self.alive:
            return 0.0
        self.hp -= amount
        self.hit_flash = 0.08
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
        return amount

    def update(self, dt: float, player, enemy_projectiles: list) -> None:
        if not self.alive:
            return
        if self.hit_flash > 0:
            self.hit_flash -= dt
        if self.slow_timer > 0:
            self.slow_timer -= dt
            if self.slow_timer <= 0:
                self.slow_mult = 1.0
        if self.burn > 0:
            self._burn_life = getattr(self, "_burn_life", 0) - dt
            self.burn_tick -= dt
            if self.burn_tick <= 0:
                self.take_damage(self.burn * 0.5)
                self.burn_tick = 0.5
            if self._burn_life <= 0:
                self.burn = 0

        spd = self.speed * self.slow_mult
        dx, dy = player.x - self.x, player.y - self.y
        dist = math.hypot(dx, dy) or 1.0
        nx, ny = dx / dist, dy / dist

        if self.behavior == "chase":
            self.x += nx * spd * dt
            self.y += ny * spd * dt
        elif self.behavior == "erratic":
            self.err_timer -= dt
            if self.err_timer <= 0:
                ang = random.uniform(0, math.tau)
                self.err_dir = (math.cos(ang), math.sin(ang))
                self.err_timer = random.uniform(0.3, 0.8)
            # blend toward player
            ex, ey = self.err_dir
            bx, by = (nx * 0.5 + ex * 0.5), (ny * 0.5 + ey * 0.5)
            bl = math.hypot(bx, by) or 1
            self.x += bx / bl * spd * dt
            self.y += by / bl * spd * dt
        elif self.behavior == "charge":
            self.attack_cd -= dt
            if self.charge_time > 0:
                self.x += self.charge_vx * dt
                self.y += self.charge_vy * dt
                self.charge_time -= dt
            elif self.telegraph > 0:
                self.telegraph -= dt
                if self.telegraph <= 0:
                    self.charge_vx = nx * spd * 3.5
                    self.charge_vy = ny * spd * 3.5
                    self.charge_time = 0.45
                    self.attack_cd = self.attack_period
            elif self.attack_cd <= 0 and dist < 320:
                self.telegraph = 0.55
                self.telegraph_max = 0.55
            else:
                self.x += nx * spd * 0.7 * dt
                self.y += ny * spd * 0.7 * dt
        elif self.behavior == "ranged":
            self.attack_cd -= dt
            ideal = 260
            if dist < ideal - 40:
                self.x -= nx * spd * dt
                self.y -= ny * spd * dt
            elif dist > ideal + 40:
                self.x += nx * spd * dt
                self.y += ny * spd * dt
            if self.attack_cd <= 0:
                enemy_projectiles.append(
                    EnemyProjectile(
                        self.x,
                        self.y,
                        nx * 280,
                        ny * 280,
                        self.contact_damage * 0.85,
                        color=self.color,
                    )
                )
                self.attack_cd = self.attack_period
        elif self.behavior == "caster":
            self.attack_cd -= dt
            if dist > 200:
                self.x += nx * spd * 0.5 * dt
                self.y += ny * spd * 0.5 * dt
            if self.telegraph > 0:
                self.telegraph -= dt
                if self.telegraph <= 0:
                    # slam AoE at player feet
                    self.aoes.append({"x": player.x, "y": player.y, "r": 70, "life": 0.15, "dmg": self.contact_damage * 1.4})
                    self.attack_cd = self.attack_period
            elif self.attack_cd <= 0:
                self.telegraph = 0.9
                self.telegraph_max = 0.9
        elif self.behavior in ("boss_orbit", "final"):
            self._update_boss(dt, player, enemy_projectiles, nx, ny, dist, spd)

        # Clamp world
        self.x = max(self.radius, min(WORLD_W - self.radius, self.x))
        self.y = max(self.radius, min(WORLD_H - self.radius, self.y))

        # Resolve pending aoes lifetimes (damage handled externally)
        for a in self.aoes:
            a["life"] -= dt

    def _update_boss(self, dt, player, enemy_projectiles, nx, ny, dist, spd) -> None:
        self.attack_cd -= dt
        # Orbit / approach
        if dist > 180:
            self.x += nx * spd * dt
            self.y += ny * spd * dt
        else:
            # circle
            tx, ty = -ny, nx
            self.x += tx * spd * 0.8 * dt
            self.y += ty * spd * 0.8 * dt

        if self.is_final and self.hp < self.max_hp * 0.5:
            self.phase = 2

        if self.telegraph > 0:
            self.telegraph -= dt
            if self.telegraph <= 0:
                if self.phase >= 2 or self.behavior == "final":
                    # ring of projectiles
                    n = 10 if self.phase == 1 else 16
                    for i in range(n):
                        ang = i * math.tau / n
                        enemy_projectiles.append(
                            EnemyProjectile(
                                self.x,
                                self.y,
                                math.cos(ang) * 220,
                                math.sin(ang) * 220,
                                self.contact_damage,
                                radius=8,
                                color=(255, 80, 120),
                            )
                        )
                    self.aoes.append({"x": player.x, "y": player.y, "r": 90, "life": 0.2, "dmg": self.contact_damage * 1.5})
                else:
                    self.aoes.append({"x": player.x, "y": player.y, "r": 100, "life": 0.2, "dmg": self.contact_damage * 1.6})
                    for i in range(5):
                        ang = random.uniform(0, math.tau)
                        enemy_projectiles.append(
                            EnemyProjectile(
                                self.x,
                                self.y,
                                math.cos(ang) * 200,
                                math.sin(ang) * 200,
                                self.contact_damage * 0.7,
                                color=self.color,
                            )
                        )
                self.attack_cd = self.attack_period * (0.7 if self.phase == 2 else 1.0)
        elif self.attack_cd <= 0:
            self.telegraph = 1.1
            self.telegraph_max = 1.1

    def draw(self, surface: pygame.Surface, cam_x: float, cam_y: float) -> None:
        spr = sprites.enemy_sprite(
            "mini_boss" if self.is_boss and not self.is_final else ("final_boss" if self.is_final else self.kind),
            self.size,
            self.color,
        )
        if self.hit_flash > 0:
            spr = spr.copy()
            spr.fill((255, 255, 255, 160), special_flags=pygame.BLEND_RGBA_ADD)
        sx = int(self.x - cam_x - self.size / 2)
        sy = int(self.y - cam_y - self.size / 2)
        surface.blit(spr, (sx, sy))

        # Telegraph ring
        if self.telegraph > 0 and self.telegraph_max > 0:
            t = 1.0 - self.telegraph / self.telegraph_max
            r = int(40 + t * 50)
            pygame.draw.circle(
                surface,
                (255, 80, 80),
                (int(self.x - cam_x), int(self.y - cam_y)),
                r,
                2,
            )

        for a in self.aoes:
            if a["life"] > 0:
                pygame.draw.circle(
                    surface,
                    (255, 60, 60),
                    (int(a["x"] - cam_x), int(a["y"] - cam_y)),
                    int(a["r"]),
                    2,
                )

        if self.is_boss or self.is_final:
            # HP bar
            bw = max(40, self.size)
            ratio = self.hp / self.max_hp
            bx = int(self.x - cam_x - bw / 2)
            by = int(self.y - cam_y - self.size / 2 - 10)
            pygame.draw.rect(surface, (40, 20, 20), (bx, by, bw, 5))
            pygame.draw.rect(surface, (220, 60, 80), (bx, by, int(bw * ratio), 5))


# --- Archetype factory ---

def make_enemy(kind: str, x: float, y: float, time_scale: float = 1.0) -> Enemy:
    """time_scale increases HP/damage as run progresses."""
    ts = 1.0 + time_scale * 0.35
    table = {
        "imp": dict(hp=18, speed=145, dmg=6, r=10, xp=3, cur=0.2, color=(220, 80, 60), size=22, behavior="chase", period=1.0),
        "husk": dict(hp=55, speed=70, dmg=10, r=14, xp=6, cur=0.4, color=(160, 160, 150), size=28, behavior="chase", period=1.0),
        "bat": dict(hp=14, speed=170, dmg=5, r=9, xp=3, cur=0.15, color=(100, 70, 140), size=20, behavior="erratic", period=1.0),
        "cultist": dict(hp=40, speed=95, dmg=8, r=12, xp=8, cur=0.5, color=(120, 60, 140), size=26, behavior="ranged", period=1.6),
        "hellhound": dict(hp=45, speed=160, dmg=12, r=13, xp=9, cur=0.6, color=(200, 90, 40), size=28, behavior="charge", period=2.2),
        "wraith": dict(hp=30, speed=130, dmg=9, r=11, xp=7, cur=0.45, color=(140, 180, 200), size=24, behavior="erratic", period=1.0),
        "golem": dict(hp=160, speed=55, dmg=18, r=20, xp=18, cur=1.2, color=(110, 100, 90), size=40, behavior="caster", period=2.8),
        "dark_mage": dict(hp=70, speed=85, dmg=14, r=13, xp=14, cur=1.0, color=(90, 40, 140), size=28, behavior="caster", period=2.4),
        "shadow_reaper": dict(hp=90, speed=175, dmg=20, r=14, xp=16, cur=1.3, color=(40, 30, 50), size=30, behavior="chase", period=1.0),
        "bone_knight": dict(hp=100, speed=90, dmg=15, r=16, xp=12, cur=0.9, color=(200, 200, 190), size=32, behavior="chase", period=1.0),
        "plague_rat": dict(hp=22, speed=155, dmg=7, r=10, xp=4, cur=0.25, color=(100, 140, 70), size=20, behavior="erratic", period=1.0),
        "flame_imp": dict(hp=28, speed=150, dmg=8, r=11, xp=5, cur=0.35, color=(255, 140, 40), size=22, behavior="chase", period=1.0),
    }
    t = table.get(kind, table["imp"])
    sprite_kind = {
        "imp": "imp",
        "flame_imp": "imp",
        "husk": "husk",
        "bone_knight": "husk",
        "bat": "bat",
        "plague_rat": "bat",
        "cultist": "cultist",
        "hellhound": "hellhound",
        "wraith": "wraith",
        "golem": "golem",
        "dark_mage": "dark_mage",
        "shadow_reaper": "shadow_reaper",
    }.get(kind, "imp")
    return Enemy(
        kind=sprite_kind,
        x=x,
        y=y,
        hp=t["hp"] * ts,
        max_hp=t["hp"] * ts,
        speed=t["speed"],
        contact_damage=t["dmg"] * (1.0 + time_scale * 0.15),
        radius=t["r"],
        xp=t["xp"],
        currency=t["cur"],
        color=t["color"],
        size=t["size"],
        behavior=t["behavior"],
        attack_period=t["period"],
        attack_cd=random.uniform(0.2, t["period"]),
        name=kind.replace("_", " ").title(),
    )


def make_mini_boss(x: float, y: float, index: int, time_scale: float) -> Enemy:
    names = ["Ashen Herald", "Frost Lich", "Storm Tyrant", "Bone Colossus", "Void Stalker"]
    colors = [(255, 100, 60), (140, 200, 255), (240, 220, 80), (200, 200, 180), (160, 80, 200)]
    i = index % len(names)
    hp = (280 + index * 80) * (1.0 + time_scale * 0.2)
    return Enemy(
        kind="mini_boss",
        x=x,
        y=y,
        hp=hp,
        max_hp=hp,
        speed=110,
        contact_damage=18 + index * 2,
        radius=22,
        xp=80 + index * 20,
        currency=12 + index * 4,
        color=colors[i],
        size=52,
        behavior="boss_orbit",
        attack_period=2.4,
        attack_cd=1.0,
        is_boss=True,
        name=names[i],
    )


def make_final_boss(x: float, y: float) -> Enemy:
    return Enemy(
        kind="final_boss",
        x=x,
        y=y,
        hp=2200,
        max_hp=2200,
        speed=120,
        contact_damage=28,
        radius=28,
        xp=500,
        currency=80,
        color=(80, 20, 60),
        size=72,
        behavior="final",
        attack_period=2.0,
        attack_cd=1.5,
        is_boss=True,
        is_final=True,
        name="The Arcane Devourer",
    )
