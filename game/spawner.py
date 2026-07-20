"""Time-windowed enemy spawner and boss timers."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from game.constants import (
    FINAL_BOSS_TIME,
    MINI_BOSS_INTERVAL,
    SCREEN_H,
    SCREEN_W,
    WORLD_H,
    WORLD_W,
)
from game.enemies import Enemy, make_enemy, make_final_boss, make_mini_boss


# Spawn tables: (weight, kind) per time window in minutes
SPAWN_TABLES: list[tuple[float, float, list[tuple[int, str]]]] = [
    # start, end (minutes), weights
    (0, 3, [(40, "imp"), (30, "bat"), (25, "husk"), (15, "plague_rat")]),
    (3, 5, [(30, "imp"), (25, "bat"), (25, "husk"), (20, "flame_imp"), (15, "plague_rat")]),
    (5, 8, [(20, "imp"), (20, "cultist"), (20, "hellhound"), (15, "wraith"), (15, "husk"), (10, "bone_knight")]),
    (8, 10, [(15, "cultist"), (20, "hellhound"), (20, "wraith"), (15, "bone_knight"), (15, "flame_imp"), (10, "dark_mage")]),
    (10, 13, [(15, "golem"), (20, "dark_mage"), (20, "shadow_reaper"), (15, "hellhound"), (15, "wraith"), (10, "cultist")]),
    (13, 99, [(20, "golem"), (20, "dark_mage"), (25, "shadow_reaper"), (15, "hellhound"), (10, "wraith"), (10, "bone_knight")]),
]


def _pick(table: list[tuple[int, str]]) -> str:
    total = sum(w for w, _ in table)
    r = random.uniform(0, total)
    acc = 0
    for w, kind in table:
        acc += w
        if r <= acc:
            return kind
    return table[-1][1]


def _table_for(minutes: float) -> list[tuple[int, str]]:
    for start, end, table in SPAWN_TABLES:
        if start <= minutes < end:
            return table
    return SPAWN_TABLES[-1][2]


@dataclass
class Spawner:
    spawn_acc: float = 0.0
    spawn_rate: float = 1.2  # enemies per second base
    mini_boss_index: int = 0
    next_mini_boss: float = MINI_BOSS_INTERVAL
    final_spawned: bool = False
    warning: str = ""
    warning_timer: float = 0.0
    pending_boss: str | None = None  # "mini" | "final"
    pending_timer: float = 0.0

    def update(self, dt: float, run_time: float, player, enemies: list[Enemy]) -> None:
        minutes = run_time / 60.0
        # Escalate spawn rate toward late game
        self.spawn_rate = 1.0 + minutes * 0.35 + (minutes ** 1.2) * 0.08
        # Cap concurrent enemies for performance soft-cap (still allow hundreds)
        soft_cap = 180 + int(minutes * 15)
        soft_cap = min(soft_cap, 320)

        self.spawn_acc += self.spawn_rate * dt
        table = _table_for(minutes)
        ts = minutes / 5.0
        while self.spawn_acc >= 1.0 and len([e for e in enemies if e.alive]) < soft_cap:
            self.spawn_acc -= 1.0
            kind = _pick(table)
            x, y = self._edge_pos(player.x, player.y)
            enemies.append(make_enemy(kind, x, y, ts))

        # Mini-boss schedule
        if run_time >= self.next_mini_boss and not self.final_spawned:
            self.warning = "A Presence Approaches..."
            self.warning_timer = 2.5
            self.pending_boss = "mini"
            self.pending_timer = 2.5
            self.next_mini_boss += MINI_BOSS_INTERVAL

        if run_time >= FINAL_BOSS_TIME and not self.final_spawned:
            self.warning = "THE ARCANE DEVOURER AWAKENS"
            self.warning_timer = 3.0
            self.pending_boss = "final"
            self.pending_timer = 3.0
            self.final_spawned = True

        if self.pending_boss and self.pending_timer > 0:
            self.pending_timer -= dt
            if self.pending_timer <= 0:
                x, y = self._edge_pos(player.x, player.y, dist=420)
                if self.pending_boss == "mini":
                    enemies.append(make_mini_boss(x, y, self.mini_boss_index, ts))
                    self.mini_boss_index += 1
                else:
                    enemies.append(make_final_boss(x, y))
                self.pending_boss = None

        if self.warning_timer > 0:
            self.warning_timer -= dt
            if self.warning_timer <= 0:
                self.warning = ""

    def _edge_pos(self, px: float, py: float, dist: float = 0.0) -> tuple[float, float]:
        # Spawn just outside camera view around player
        margin = 80
        side = random.randint(0, 3)
        half_w, half_h = SCREEN_W / 2 + margin, SCREEN_H / 2 + margin
        if dist:
            ang = random.uniform(0, math.tau)
            return (
                max(40, min(WORLD_W - 40, px + math.cos(ang) * dist)),
                max(40, min(WORLD_H - 40, py + math.sin(ang) * dist)),
            )
        if side == 0:
            return px + random.uniform(-half_w, half_w), py - half_h
        if side == 1:
            return px + random.uniform(-half_w, half_w), py + half_h
        if side == 2:
            return px - half_w, py + random.uniform(-half_h, half_h)
        return px + half_w, py + random.uniform(-half_h, half_h)
