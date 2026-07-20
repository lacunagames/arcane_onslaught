"""Spell definitions, projectiles, zones, and casting logic."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Callable

import pygame

from game import sprites

if TYPE_CHECKING:
    from game.enemies import Enemy
    from game.particles import ParticleSystem
    from game.player import Player


@dataclass
class SpellDef:
    id: str
    name: str
    desc: str
    max_level: int
    base_damage: float
    cooldown: float
    kind: str  # projectile | chain | nova | zone | vortex | familiar | mega_*
    color: tuple[int, int, int]
    is_mega: bool = False


SPELL_DEFS: dict[str, SpellDef] = {
    "firebolt": SpellDef("firebolt", "Firebolt", "Single-target bolt that burns", 8, 14, 0.55, "projectile", (255, 120, 40)),
    "frost_shard": SpellDef("frost_shard", "Frost Shard", "Shard that slows on hit", 8, 12, 0.5, "projectile", (120, 200, 255)),
    "chain_lightning": SpellDef("chain_lightning", "Chain Lightning", "Bounces between foes", 8, 11, 0.7, "chain", (240, 230, 80)),
    "bone_spray": SpellDef("bone_spray", "Bone Spray", "Fan of bone shards", 8, 8, 0.65, "projectile", (200, 220, 180)),
    "homing_orb": SpellDef("homing_orb", "Homing Orb", "Seeks nearest enemy", 7, 16, 0.9, "projectile", (180, 100, 255)),
    "arcane_nova": SpellDef("arcane_nova", "Arcane Nova", "Pulse AoE around you", 7, 18, 1.4, "nova", (160, 80, 255)),
    "poison_cloud": SpellDef("poison_cloud", "Poison Cloud", "Toxic cloud that follows", 7, 6, 2.0, "zone", (80, 200, 80)),
    "blade_vortex": SpellDef("blade_vortex", "Blade Vortex", "Spinning blades nearby", 7, 9, 0.2, "vortex", (200, 200, 220)),
    "summon_familiar": SpellDef("summon_familiar", "Summon Familiar", "Ally pet that attacks", 6, 10, 1.2, "familiar", (255, 180, 120)),
    "meteor_storm": SpellDef("meteor_storm", "Meteor Storm", "Meteors at cursor", 5, 45, 12.0, "mega_meteor", (255, 80, 40), True),
    "blizzard": SpellDef("blizzard", "Blizzard", "Slowing ice zone on you", 5, 22, 12.0, "mega_blizzard", (160, 220, 255), True),
    "thunderclap": SpellDef("thunderclap", "Thunderclap", "Instant pulse around you", 5, 55, 11.0, "mega_thunder", (255, 240, 100), True),
    "summon_wraiths": SpellDef("summon_wraiths", "Summon Wraiths", "Temp allied wraiths", 5, 12, 13.0, "mega_wraiths", (140, 200, 160), True),
}


@dataclass
class Projectile:
    x: float
    y: float
    vx: float
    vy: float
    damage: float
    radius: float
    color: tuple
    life: float
    spell_id: str
    pierce: int = 0
    homing: bool = False
    burn: float = 0.0
    slow: float = 0.0
    alive: bool = True
    hit_ids: set[int] = field(default_factory=set)

    def update(self, dt: float, enemies: list, nearest_fn: Callable | None = None) -> None:
        if not self.alive:
            return
        if self.homing and nearest_fn:
            target = nearest_fn(self.x, self.y)
            if target is not None:
                dx, dy = target.x - self.x, target.y - self.y
                dist = math.hypot(dx, dy) or 1.0
                speed = math.hypot(self.vx, self.vy)
                desired_vx, desired_vy = dx / dist * speed, dy / dist * speed
                self.vx += (desired_vx - self.vx) * 4 * dt
                self.vy += (desired_vy - self.vy) * 4 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        if self.life <= 0:
            self.alive = False


@dataclass
class DamageZone:
    x: float
    y: float
    radius: float
    damage_per_sec: float
    life: float
    color: tuple
    spell_id: str
    follow_player: bool = False
    slow: float = 0.0
    alive: bool = True
    tick: float = 0.0


@dataclass
class Ally:
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    damage: float = 10.0
    life: float = 8.0
    radius: float = 10.0
    color: tuple = (200, 220, 180)
    cd: float = 0.0
    alive: bool = True
    kind: str = "familiar"


@dataclass
class SpellRuntime:
    cooldowns: dict[str, float] = field(default_factory=dict)
    projectiles: list[Projectile] = field(default_factory=list)
    zones: list[DamageZone] = field(default_factory=list)
    allies: list[Ally] = field(default_factory=list)
    lightning_arcs: list[tuple[float, float, float, float, float]] = field(default_factory=list)  # x1,y1,x2,y2,life
    vortex_angle: float = 0.0


def _level_scale(base: float, level: int, per: float = 0.22) -> float:
    return base * (1.0 + (level - 1) * per)


def _cooldown(base: float, level: int, cdr: float) -> float:
    # Higher levels slightly reduce CD
    return max(0.12, base * (1.0 - (level - 1) * 0.04) * (1.0 - min(0.45, cdr)))


def nearest_enemy(enemies: list, x: float, y: float, max_range: float = 900.0) -> Any:
    best = None
    best_d2 = max_range * max_range
    for e in enemies:
        if not e.alive:
            continue
        dx, dy = e.x - x, e.y - y
        d2 = dx * dx + dy * dy
        if d2 < best_d2:
            best_d2 = d2
            best = e
    return best


class SpellSystem:
    def __init__(self) -> None:
        self.rt = SpellRuntime()

    def ensure_cds(self, player: Player) -> None:
        for sid in player.spell_ids:
            self.rt.cooldowns.setdefault(sid, 0.0)

    def update(
        self,
        player: Player,
        enemies: list,
        dt: float,
        mouse_world: tuple[float, float],
        particles: ParticleSystem,
        on_damage: Callable,
    ) -> None:
        self.ensure_cds(player)
        for sid in list(self.rt.cooldowns.keys()):
            if self.rt.cooldowns[sid] > 0:
                self.rt.cooldowns[sid] -= dt

        # Auto-cast each spell
        for sid in player.spell_ids:
            if self.rt.cooldowns.get(sid, 0) > 0:
                continue
            sdef = SPELL_DEFS.get(sid)
            if not sdef or sdef.is_mega:
                continue
            lvl = player.spell_levels.get(sid, 1)
            self._cast_auto(sid, sdef, lvl, player, enemies, particles)
            self.rt.cooldowns[sid] = _cooldown(sdef.cooldown, lvl, player.cdr)

        # Vortex continuous tick handled via short CD spell casts spawning brief hits
        self.rt.vortex_angle += dt * 6.0

        # Projectiles
        def near(px, py):
            return nearest_enemy(enemies, px, py, 500)

        for p in self.rt.projectiles:
            p.update(dt, enemies, near if p.homing else None)
        self.rt.projectiles = [p for p in self.rt.projectiles if p.alive]

        # Zones
        for z in self.rt.zones:
            z.life -= dt
            z.tick -= dt
            if z.follow_player:
                z.x, z.y = player.x, player.y
            if z.life <= 0:
                z.alive = False
            elif z.tick <= 0:
                z.tick = 0.25
                for e in enemies:
                    if not e.alive:
                        continue
                    if (e.x - z.x) ** 2 + (e.y - z.y) ** 2 <= (z.radius + e.radius) ** 2:
                        on_damage(e, z.damage_per_sec * 0.25, z.spell_id, burn=0, slow=z.slow)
        self.rt.zones = [z for z in self.rt.zones if z.alive]

        # Allies
        for a in self.rt.allies:
            a.life -= dt
            if a.life <= 0:
                a.alive = False
                continue
            target = nearest_enemy(enemies, a.x, a.y, 400)
            if target:
                dx, dy = target.x - a.x, target.y - a.y
                dist = math.hypot(dx, dy) or 1
                spd = 160 if a.kind == "familiar" else 200
                a.x += dx / dist * spd * dt
                a.y += dy / dist * spd * dt
                a.cd -= dt
                if a.cd <= 0 and dist < 40:
                    on_damage(target, a.damage, "ally", burn=0, slow=0)
                    a.cd = 0.4
                    particles.burst(target.x, target.y, a.color, 4, 60, 0.2, 2)
        self.rt.allies = [a for a in self.rt.allies if a.alive]

        # Lightning visual fade
        arcs = []
        for arc in self.rt.lightning_arcs:
            x1, y1, x2, y2, life = arc
            life -= dt
            if life > 0:
                arcs.append((x1, y1, x2, y2, life))
        self.rt.lightning_arcs = arcs

        # Projectile collisions (caller may pass a query fn via enemies list + optional grid)
        self._collide_projectiles(enemies, particles, on_damage, getattr(self, "_grid", None))

    def set_grid(self, grid) -> None:
        self._grid = grid

    def _collide_projectiles(self, enemies, particles, on_damage, grid=None) -> None:
        for p in self.rt.projectiles:
            if not p.alive:
                continue
            candidates = grid.query_radius(p.x, p.y, 48) if grid is not None else enemies
            for e in candidates:
                if not getattr(e, "alive", False) or id(e) in p.hit_ids:
                    continue
                if (e.x - p.x) ** 2 + (e.y - p.y) ** 2 <= (e.radius + p.radius) ** 2:
                    on_damage(e, p.damage, p.spell_id, burn=p.burn, slow=p.slow)
                    particles.burst(p.x, p.y, p.color, 5, 70, 0.25, 2.5)
                    p.hit_ids.add(id(e))
                    if p.pierce <= 0:
                        p.alive = False
                        break
                    p.pierce -= 1

    def _cast_auto(self, sid, sdef, lvl, player, enemies, particles) -> None:
        dmg = _level_scale(sdef.base_damage, lvl)
        target = nearest_enemy(enemies, player.x, player.y, 850)
        if sdef.kind == "nova":
            r = 70 + lvl * 12
            self.rt.zones.append(
                DamageZone(player.x, player.y, r, dmg * 2.2, 0.25, sdef.color, sid)
            )
            particles.ring(player.x, player.y, sdef.color, 0.3)
            return
        if sdef.kind == "zone":
            self.rt.zones.append(
                DamageZone(
                    player.x,
                    player.y,
                    55 + lvl * 8,
                    dmg,
                    2.5 + lvl * 0.3,
                    sdef.color,
                    sid,
                    follow_player=True,
                )
            )
            return
        if sdef.kind == "vortex":
            # Instant radial hits
            r = 50 + lvl * 6
            for e in enemies:
                if e.alive and (e.x - player.x) ** 2 + (e.y - player.y) ** 2 <= (r + e.radius) ** 2:
                    # damage applied by caller via fake projectile-less: use zone tick style
                    pass
            self.rt.zones.append(DamageZone(player.x, player.y, r, dmg * 3, 0.15, sdef.color, sid, follow_player=True))
            return
        if sdef.kind == "familiar":
            if sum(1 for a in self.rt.allies if a.kind == "familiar") < 1 + lvl // 2:
                self.rt.allies.append(
                    Ally(player.x + 20, player.y, damage=dmg, life=12 + lvl, color=sdef.color, kind="familiar")
                )
            return
        if sdef.kind == "chain":
            if not target:
                return
            hops = 2 + lvl // 2
            cur = target
            hit = set()
            prev = (player.x, player.y)
            for _ in range(hops):
                if cur is None or id(cur) in hit:
                    break
                hit.add(id(cur))
                # Direct damage via a tiny projectile at enemy
                self.rt.projectiles.append(
                    Projectile(cur.x, cur.y, 0, 0, dmg, 14, sdef.color, 0.05, sid)
                )
                self.rt.lightning_arcs.append((prev[0], prev[1], cur.x, cur.y, 0.15))
                prev = (cur.x, cur.y)
                # next hop
                nxt = None
                best = 180 ** 2
                for e in enemies:
                    if not e.alive or id(e) in hit:
                        continue
                    d2 = (e.x - cur.x) ** 2 + (e.y - cur.y) ** 2
                    if d2 < best:
                        best = d2
                        nxt = e
                cur = nxt
            return

        # Projectiles
        if not target and sid != "bone_spray":
            # Fire toward facing if nothing nearby for bone spray only when no target — skip
            fx, fy = player.facing
            aim_x, aim_y = player.x + fx * 100, player.y + fy * 100
        elif target:
            aim_x, aim_y = target.x, target.y
        else:
            return

        dx, dy = aim_x - player.x, aim_y - player.y
        dist = math.hypot(dx, dy) or 1
        nx, ny = dx / dist, dy / dist
        speed = 420 + lvl * 15
        count = 1
        spread = 0.0
        pierce = 0
        homing = sid == "homing_orb"
        burn = 4 + lvl if sid == "firebolt" else 0
        slow = 0.35 + lvl * 0.03 if sid == "frost_shard" else 0
        if sid == "bone_spray":
            count = 3 + lvl // 2
            spread = 0.35
        if sid == "homing_orb":
            pierce = lvl // 3
        if lvl >= 5 and sid in ("firebolt", "frost_shard"):
            pierce = 1

        for i in range(count):
            ang = math.atan2(ny, nx)
            if count > 1:
                ang += -spread / 2 + spread * (i / (count - 1))
            vx, vy = math.cos(ang) * speed, math.sin(ang) * speed
            self.rt.projectiles.append(
                Projectile(
                    player.x + nx * 16,
                    player.y + ny * 16,
                    vx,
                    vy,
                    dmg,
                    6,
                    sdef.color,
                    1.4,
                    sid,
                    pierce=pierce,
                    homing=homing,
                    burn=burn,
                    slow=slow,
                )
            )
        particles.burst(player.x + nx * 12, player.y + ny * 12, sdef.color, 3, 40, 0.15, 2)

    def cast_mega(self, player: Player, mouse_world: tuple[float, float], enemies: list, particles: ParticleSystem) -> None:
        sid = player.mega_id
        sdef = SPELL_DEFS[sid]
        lvl = player.mega_level
        dmg = _level_scale(sdef.base_damage, lvl, 0.28)
        mx, my = mouse_world
        if sid == "meteor_storm":
            for i in range(4 + lvl):
                ox = mx + random.uniform(-80, 80)
                oy = my + random.uniform(-80, 80)
                self.rt.zones.append(DamageZone(ox, oy, 55 + lvl * 5, dmg, 0.45, sdef.color, sid))
                particles.burst(ox, oy, sdef.color, 12, 100, 0.4, 4)
            particles.ring(mx, my, sdef.color, 0.4)
        elif sid == "blizzard":
            self.rt.zones.append(
                DamageZone(
                    player.x,
                    player.y,
                    140 + lvl * 20,
                    dmg,
                    3.5 + lvl * 0.4,
                    sdef.color,
                    sid,
                    follow_player=True,
                    slow=0.55,
                )
            )
            particles.ring(player.x, player.y, sdef.color, 0.5)
        elif sid == "thunderclap":
            r = 160 + lvl * 25
            self.rt.zones.append(DamageZone(player.x, player.y, r, dmg * 3, 0.2, sdef.color, sid))
            particles.ring(player.x, player.y, sdef.color, 0.45)
            for e in enemies:
                if e.alive and (e.x - player.x) ** 2 + (e.y - player.y) ** 2 <= (r + e.radius) ** 2:
                    e.apply_slow(0.4, 1.5)
        elif sid == "summon_wraiths":
            for i in range(2 + lvl):
                ang = i * math.tau / (2 + lvl)
                self.rt.allies.append(
                    Ally(
                        player.x + math.cos(ang) * 40,
                        player.y + math.sin(ang) * 40,
                        damage=dmg,
                        life=8 + lvl,
                        color=sdef.color,
                        kind="wraith",
                        radius=12,
                    )
                )
        player.trigger_mega()

    def draw(self, surface: pygame.Surface, cam_x: float, cam_y: float) -> None:
        for z in self.rt.zones:
            sx, sy = int(z.x - cam_x), int(z.y - cam_y)
            alpha_surf = pygame.Surface((int(z.radius * 2), int(z.radius * 2)), pygame.SRCALPHA)
            pygame.draw.circle(alpha_surf, (*z.color, 50), (int(z.radius), int(z.radius)), int(z.radius))
            pygame.draw.circle(alpha_surf, (*z.color, 120), (int(z.radius), int(z.radius)), int(z.radius), 2)
            surface.blit(alpha_surf, (sx - int(z.radius), sy - int(z.radius)))

        for arc in self.rt.lightning_arcs:
            x1, y1, x2, y2, life = arc
            col = (240, 230, 100)
            pygame.draw.line(
                surface,
                col,
                (int(x1 - cam_x), int(y1 - cam_y)),
                (int(x2 - cam_x), int(y2 - cam_y)),
                2,
            )

        for p in self.rt.projectiles:
            spr = sprites.projectile_sprite("orb" if p.homing else "bolt", 10, p.color)
            surface.blit(spr, (int(p.x - cam_x - 5), int(p.y - cam_y - 5)))

        for a in self.rt.allies:
            spr = sprites.enemy_sprite("wraith" if a.kind == "wraith" else "imp", 20, a.color)
            surface.blit(spr, (int(a.x - cam_x - 10), int(a.y - cam_y - 10)))
