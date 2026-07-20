"""Main game controller — state machine and combat loop."""

from __future__ import annotations

import math
import random
from enum import Enum, auto

import pygame

from game.audio import Audio
from game.constants import (
    BUILDS,
    ColorblindColors,
    Colors,
    DT,
    FINAL_BOSS_TIME,
    FPS,
    META_NODES,
    SCREEN_H,
    SCREEN_W,
    TITLE,
    WORLD_H,
    WORLD_W,
)
from game.enemies import EnemyProjectile
from game.particles import ParticleSystem
from game.pickups import PickupManager
from game.player import Player
from game.save import load_save, load_settings, write_save, write_settings
from game.spatial import SpatialGrid
from game.spawner import Spawner
from game.spells import SpellSystem
from game.ui.hud import HUD
from game.ui.screens import (
    BuildSelectScreen,
    GameOverScreen,
    MetaShopScreen,
    PauseScreen,
    SettingsScreen,
    TitleScreen,
)
from game.ui.upgrade_panel import UpgradePanel
from game.upgrades import apply_upgrade, roll_upgrades


class State(Enum):
    TITLE = auto()
    BUILD = auto()
    PLAY = auto()
    LEVELUP = auto()
    PAUSE = auto()
    SETTINGS = auto()
    META = auto()
    GAMEOVER = auto()
    VICTORY = auto()


class Game:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        self.clock = pygame.time.Clock()
        self.fonts = {
            "title": pygame.font.SysFont("georgia", 54, bold=True),
            "lg": pygame.font.SysFont("georgia", 36, bold=True),
            "md": pygame.font.SysFont("segoeui", 22),
            "sm": pygame.font.SysFont("segoeui", 16),
            "tiny": pygame.font.SysFont("segoeui", 13),
        }
        self.audio = Audio()
        self.save = load_save()
        self.settings = load_settings()
        self.audio.set_volumes(self.settings["music_volume"], self.settings["sfx_volume"])
        self.state = State.TITLE
        self.settings_return = State.TITLE
        self.running = True

        self.title = TitleScreen(self.fonts, self.save)
        self.build_screen = BuildSelectScreen(self.fonts, self.save)
        self.pause_screen = PauseScreen(self.fonts)
        self.pause_screen.layout()
        self.settings_screen = SettingsScreen(self.fonts, self.settings)
        self.meta_screen = MetaShopScreen(self.fonts, self.save)
        self.gameover_screen: GameOverScreen | None = None

        self.hud = HUD(self.fonts)
        self.upgrade_panel = UpgradePanel(self.fonts)
        self.particles = ParticleSystem()
        self.spells = SpellSystem()
        self.pickups = PickupManager()
        self.spawner = Spawner()
        self.grid = SpatialGrid()

        self.player: Player | None = None
        self.enemies: list = []
        self.enemy_projectiles: list[EnemyProjectile] = []
        self.run_time = 0.0
        self.cam_x = 0.0
        self.cam_y = 0.0
        self.shake = 0.0
        self.levelup_flash = 0.0
        self.pending_levelups = 0
        self.victory_pending = False
        self.selected_build = "pyromancer"
        self.accum = 0.0

    @property
    def colors(self):
        return ColorblindColors if self.settings.get("colorblind") else Colors

    def start_run(self, build_id: str) -> None:
        info = BUILDS[build_id]
        self.selected_build = build_id
        px, py = WORLD_W / 2, WORLD_H / 2
        self.player = Player(
            x=px,
            y=py,
            build_id=build_id,
            color=info["color"],
            mega_id=info["mega"],
            recolor=self.save.get("recolor", "default"),
        )
        self.player.spell_ids = [info["spell"]]
        self.player.spell_levels = {info["spell"]: 1}
        for sid in self.save.get("bonus_spells", []):
            if sid not in self.player.spell_ids:
                self.player.spell_ids.append(sid)
                self.player.spell_levels[sid] = 1
        self.player.apply_meta(self.save.get("meta_bonuses", {}))

        self.enemies = []
        self.enemy_projectiles = []
        self.pickups = PickupManager()
        self.spawner = Spawner()
        self.spells = SpellSystem()
        self.particles = ParticleSystem()
        self.run_time = 0.0
        self.cam_x = px - SCREEN_W / 2
        self.cam_y = py - SCREEN_H / 2
        self.shake = 0.0
        self.pending_levelups = 0
        self.victory_pending = False
        self.state = State.PLAY

    def end_run(self, victory: bool) -> None:
        assert self.player
        bonus = 40 if victory else 0
        earned = int(self.player.currency_earned) + bonus
        self.save["currency"] = self.save.get("currency", 0) + earned
        self.save["best_time"] = max(self.save.get("best_time", 0), self.run_time)
        self.save["best_level"] = max(self.save.get("best_level", 1), self.player.level)
        self.save["best_kills"] = max(self.save.get("best_kills", 0), self.player.kills)
        write_save(self.save)
        stats = {
            "time": self.run_time,
            "level": self.player.level,
            "kills": self.player.kills,
            "currency": self.player.currency_earned,
            "bonus": bonus,
        }
        self.gameover_screen = GameOverScreen(self.fonts, stats, victory=victory)
        self.state = State.VICTORY if victory else State.GAMEOVER
        self.audio.play("death" if not victory else "levelup")
        self.title = TitleScreen(self.fonts, self.save)

    def buy_meta(self, node_id: str) -> None:
        node = next((n for n in META_NODES if n["id"] == node_id), None)
        if not node:
            return
        if not self.meta_screen.can_buy(node):
            self.meta_screen.message = "Cannot purchase"
            return
        self.save["currency"] -= node["cost"]
        purchased = list(self.save.get("purchased", []))
        purchased.append(node_id)
        self.save["purchased"] = purchased
        kind, val = node["effect"]
        bonuses = self.save.setdefault("meta_bonuses", {})
        if kind in ("max_hp", "magnet"):
            bonuses[kind] = bonuses.get(kind, 0) + val
        elif kind in ("speed", "xp_mult", "cdr", "armor"):
            bonuses[kind] = bonuses.get(kind, 0) + val
        elif kind == "luck":
            bonuses["luck"] = bonuses.get("luck", 0) + val
        elif kind == "unlock_build":
            unlocked = list(self.save.get("unlocked_builds", ["pyromancer"]))
            if val not in unlocked:
                unlocked.append(val)
            self.save["unlocked_builds"] = unlocked
        elif kind == "recolor":
            self.save["recolor"] = val
        elif kind == "bonus_spell":
            bonus = list(self.save.get("bonus_spells", []))
            if val not in bonus:
                bonus.append(val)
            self.save["bonus_spells"] = bonus
        write_save(self.save)
        self.meta_screen.save_data = self.save
        self.meta_screen.message = f"Purchased {node['name']}!"
        self.audio.play("ui")
        self.build_screen = BuildSelectScreen(self.fonts, self.save)
        self.title = TitleScreen(self.fonts, self.save)

    def world_mouse(self) -> tuple[float, float]:
        mx, my = pygame.mouse.get_pos()
        return mx + self.cam_x, my + self.cam_y

    def damage_enemy(self, enemy, amount: float, spell_id: str, burn: float = 0, slow: float = 0) -> None:
        if not enemy.alive:
            return
        dealt = enemy.take_damage(amount)
        if burn:
            enemy.apply_burn(burn)
        if slow:
            enemy.apply_slow(slow, 1.2)
        if self.settings.get("damage_numbers", True):
            self.particles.damage_number(enemy.x, enemy.y - 10, dealt)
        if not enemy.alive:
            assert self.player
            self.player.kills += 1
            self.pickups.spawn_from_enemy(enemy.x, enemy.y, enemy.xp, enemy.currency, force_health=enemy.is_boss)
            self.particles.burst(enemy.x, enemy.y, enemy.color, 14 if enemy.is_boss else 8, 100, 0.4, 3)
            self.audio.play("hit", 0.1)
            if enemy.is_final:
                self.victory_pending = True

    def update_play(self, dt: float) -> None:
        player = self.player
        assert player
        if not player.alive:
            self.end_run(False)
            return

        hold = pygame.mouse.get_pressed(num_buttons=3)[0]
        mouse_w = self.world_mouse()
        player.update_movement(mouse_w, hold, dt)

        # Camera
        target_cx = player.x - SCREEN_W / 2
        target_cy = player.y - SCREEN_H / 2
        self.cam_x += (target_cx - self.cam_x) * 0.18
        self.cam_y += (target_cy - self.cam_y) * 0.18
        self.cam_x = max(0, min(WORLD_W - SCREEN_W, self.cam_x))
        self.cam_y = max(0, min(WORLD_H - SCREEN_H, self.cam_y))

        self.run_time += dt
        self.spawner.update(dt, self.run_time, player, self.enemies)
        if self.spawner.warning_timer > 2.4:
            self.audio.play("boss")

        # Spatial grid for projectile broad-phase
        self.grid.rebuild(self.enemies, lambda e: (e.x, e.y))
        self.spells.set_grid(self.grid)

        # Spells
        self.spells.update(
            player,
            self.enemies,
            dt,
            mouse_w,
            self.particles,
            self.damage_enemy,
        )

        # Enemies
        for e in self.enemies:
            e.update(dt, player, self.enemy_projectiles)
            # contact damage
            if e.alive and (e.x - player.x) ** 2 + (e.y - player.y) ** 2 <= (e.radius + player.radius) ** 2:
                dmg = player.take_damage(e.contact_damage)
                if dmg > 0:
                    self.shake = max(self.shake, 6)
                    self.audio.play("hit")
            # boss aoes
            for a in list(e.aoes):
                if a["life"] <= 0:
                    if (player.x - a["x"]) ** 2 + (player.y - a["y"]) ** 2 <= (a["r"] + player.radius) ** 2:
                        player.take_damage(a["dmg"])
                        self.shake = max(self.shake, 10)
                    e.aoes.remove(a)

        self.enemies = [e for e in self.enemies if e.alive]

        # Enemy projectiles
        for p in self.enemy_projectiles:
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.life -= dt
            if p.life <= 0:
                p.alive = False
                continue
            if (p.x - player.x) ** 2 + (p.y - player.y) ** 2 <= (p.radius + player.radius) ** 2:
                player.take_damage(p.damage)
                p.alive = False
                self.shake = max(self.shake, 4)
        self.enemy_projectiles = [p for p in self.enemy_projectiles if p.alive]

        # Pickups
        xp_g, cur_g, heal = self.pickups.update(dt, player, self.run_time)
        if xp_g or cur_g or heal:
            self.audio.play("pickup")
        if heal:
            player.heal(heal)
            self.particles.burst(player.x, player.y, (220, 60, 80), 10, 60, 0.3, 3)
            self.audio.play("heal")
        player.currency_earned += cur_g
        levels = player.add_xp(xp_g)
        if levels:
            self.pending_levelups += levels
            self.levelup_flash = 0.25
            self.audio.play("levelup")
            self.particles.ring(player.x, player.y, (255, 220, 100), 0.4)

        if self.pending_levelups > 0:
            offers = roll_upgrades(player)
            self.upgrade_panel.set_offers(offers)
            self.state = State.LEVELUP
            return

        self.particles.update(dt)
        if self.shake > 0:
            self.shake = max(0, self.shake - 40 * dt)

        if self.victory_pending:
            # brief delay feel — end immediately for clarity
            self.end_run(True)
            return

        # Soft victory if survived past final boss time with boss dead / not present long enough
        if self.run_time >= FINAL_BOSS_TIME + 1 and self.spawner.final_spawned:
            if not any(e.is_final and e.alive for e in self.enemies) and self.spawner.pending_boss != "final":
                # If final was killed victory_pending handles it; if somehow skipped, allow survive-win after 30s past
                if self.run_time >= FINAL_BOSS_TIME + 90:
                    self.end_run(True)

    def draw_arena(self) -> None:
        colors = self.colors
        self.screen.fill(colors.BG)
        ox = int(self.cam_x) % 64
        oy = int(self.cam_y) % 64
        for x in range(-64, SCREEN_W + 64, 64):
            pygame.draw.line(self.screen, colors.GRID, (x - ox, 0), (x - ox, SCREEN_H), 1)
        for y in range(-64, SCREEN_H + 64, 64):
            pygame.draw.line(self.screen, colors.GRID, (0, y - oy), (SCREEN_W, y - oy), 1)

        # World border hint
        # Arena floor tint
        floor = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        floor.fill((*colors.ARENA, 40))
        self.screen.blit(floor, (0, 0))

        shake_x = shake_y = 0
        if self.shake > 0 and self.settings.get("screen_shake", True):
            shake_x = random.uniform(-self.shake, self.shake)
            shake_y = random.uniform(-self.shake, self.shake)
        cam_x = self.cam_x + shake_x
        cam_y = self.cam_y + shake_y

        self.pickups.draw(self.screen, cam_x, cam_y)
        self.spells.draw(self.screen, cam_x, cam_y)
        for e in self.enemies:
            e.draw(self.screen, cam_x, cam_y)
        for p in self.enemy_projectiles:
            pygame.draw.circle(
                self.screen,
                p.color,
                (int(p.x - cam_x), int(p.y - cam_y)),
                int(p.radius),
            )
        if self.player:
            self.player.draw(self.screen, cam_x, cam_y)
        self.particles.draw(self.screen, cam_x, cam_y, self.fonts["sm"])

        if self.levelup_flash > 0:
            flash = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            flash.fill((255, 240, 180, int(120 * (self.levelup_flash / 0.25))))
            self.screen.blit(flash, (0, 0))
            self.levelup_flash = max(0, self.levelup_flash - DT)

        if self.player:
            self.hud.draw(self.screen, self.player, self.run_time, colors, pygame.mouse.get_pos())

        if self.spawner.warning:
            banner = self.fonts["lg"].render(self.spawner.warning, True, colors.DANGER)
            bg = pygame.Rect(0, SCREEN_H // 2 - 40, SCREEN_W, 80)
            overlay = pygame.Surface((SCREEN_W, 80), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 160))
            self.screen.blit(overlay, (0, SCREEN_H // 2 - 40))
            self.screen.blit(banner, (SCREEN_W // 2 - banner.get_width() // 2, SCREEN_H // 2 - 20))

    def handle_play_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.hud.pause_clicked(event.pos):
                self.state = State.PAUSE
                self.audio.play("ui")
            elif event.button == 3 and self.player and self.player.mega_ready():
                self.spells.cast_mega(self.player, self.world_mouse(), self.enemies, self.particles)
                self.shake = 14
                self.audio.play("mega")
                if self.settings.get("screen_shake", True):
                    self.shake = 16

    def run(self) -> None:
        while self.running:
            dt_frame = self.clock.tick(FPS) / 1000.0
            self.accum += min(0.1, dt_frame)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    break
                self._dispatch_event(event)

            # Fixed updates only during play
            while self.accum >= DT:
                if self.state == State.PLAY:
                    self.update_play(DT)
                self.accum -= DT

            self._draw()
            pygame.display.flip()

        write_settings(self.settings)
        write_save(self.save)
        pygame.quit()

    def _dispatch_event(self, event: pygame.event.Event) -> None:
        colors = self.colors
        if self.state == State.TITLE:
            action = self.title.handle_event(event)
            if action == "play":
                self.build_screen = BuildSelectScreen(self.fonts, self.save)
                self.state = State.BUILD
                self.audio.play("ui")
            elif action == "meta":
                self.meta_screen = MetaShopScreen(self.fonts, self.save)
                self.state = State.META
                self.audio.play("ui")
            elif action == "settings":
                self.settings_return = State.TITLE
                self.settings_screen = SettingsScreen(self.fonts, self.settings, "back")
                self.state = State.SETTINGS
                self.audio.play("ui")
            elif action == "quit":
                self.running = False
        elif self.state == State.BUILD:
            action = self.build_screen.handle_event(event)
            if action == "back":
                self.state = State.TITLE
            elif action == "confirm":
                self.start_run(self.build_screen.selected)
                self.audio.play("ui")
        elif self.state == State.PLAY:
            self.handle_play_event(event)
        elif self.state == State.LEVELUP:
            if event.type == pygame.MOUSEMOTION:
                self.upgrade_panel.update_hover(event.pos)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                offer = self.upgrade_panel.handle_click(event.pos)
                if offer and self.player:
                    apply_upgrade(self.player, offer)
                    self.audio.play("ui")
                    self.pending_levelups -= 1
                    if self.pending_levelups > 0:
                        self.upgrade_panel.set_offers(roll_upgrades(self.player))
                    else:
                        self.state = State.PLAY
        elif self.state == State.PAUSE:
            action = self.pause_screen.handle_event(event)
            if action == "resume":
                self.state = State.PLAY
            elif action == "settings":
                self.settings_return = State.PAUSE
                self.settings_screen = SettingsScreen(self.fonts, self.settings, "back")
                self.state = State.SETTINGS
            elif action == "title":
                # bank currency even on quit-to-title mid-run
                if self.player:
                    self.save["currency"] = self.save.get("currency", 0) + int(self.player.currency_earned)
                    write_save(self.save)
                    self.title = TitleScreen(self.fonts, self.save)
                self.state = State.TITLE
        elif self.state == State.SETTINGS:
            action = self.settings_screen.handle_event(event)
            if action and action.startswith("slider:"):
                self.settings_screen.apply_to_settings()
                self.audio.set_volumes(self.settings["music_volume"], self.settings["sfx_volume"])
            elif action and action.startswith("toggle:"):
                self.settings_screen.apply_to_settings()
                write_settings(self.settings)
            elif action == "back":
                self.settings_screen.apply_to_settings()
                write_settings(self.settings)
                self.audio.set_volumes(self.settings["music_volume"], self.settings["sfx_volume"])
                self.state = self.settings_return
        elif self.state == State.META:
            action = self.meta_screen.handle_event(event)
            if action == "back":
                self.state = State.TITLE
            elif action and action.startswith("buy:"):
                self.buy_meta(action.split(":", 1)[1])
        elif self.state in (State.GAMEOVER, State.VICTORY):
            if self.gameover_screen:
                action = self.gameover_screen.handle_event(event)
                if action == "retry":
                    self.start_run(self.selected_build)
                elif action == "title":
                    self.state = State.TITLE

    def _draw(self) -> None:
        colors = self.colors
        if self.state == State.TITLE:
            self.title.draw(self.screen, colors)
        elif self.state == State.BUILD:
            self.build_screen.draw(self.screen, colors)
        elif self.state == State.PLAY:
            self.draw_arena()
        elif self.state == State.LEVELUP:
            self.draw_arena()
            self.upgrade_panel.draw(self.screen, colors)
        elif self.state == State.PAUSE:
            self.draw_arena()
            self.pause_screen.draw(self.screen, colors)
        elif self.state == State.SETTINGS:
            self.settings_screen.draw(self.screen, colors)
        elif self.state == State.META:
            self.meta_screen.draw(self.screen, colors)
        elif self.state in (State.GAMEOVER, State.VICTORY):
            if self.gameover_screen:
                self.gameover_screen.draw(self.screen, colors)
