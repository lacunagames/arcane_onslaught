"""HUD overlay for gameplay."""

from __future__ import annotations

import math

import pygame

from game import sprites
from game.constants import SCREEN_H, SCREEN_W, TARGET_RUN_SECONDS, xp_to_next
from game.spells import SPELL_DEFS


class HUD:
    def __init__(self, fonts: dict) -> None:
        self.fonts = fonts
        self.pause_rect = pygame.Rect(SCREEN_W - 52, 12, 40, 40)

    def draw(
        self,
        surface: pygame.Surface,
        player,
        run_time: float,
        colors,
        mouse_pos: tuple[int, int],
        show_mega_cursor: bool = True,
    ) -> None:
        # HP bar
        pygame.draw.rect(surface, colors.HP_BG, (20, 16, 260, 18), border_radius=4)
        hp_w = int(260 * (player.hp / max(1, player.max_hp)))
        pygame.draw.rect(surface, colors.HP, (20, 16, hp_w, 18), border_radius=4)
        hp_txt = self.fonts["sm"].render(f"HP {int(player.hp)}/{int(player.max_hp)}", True, colors.TEXT)
        surface.blit(hp_txt, (24, 16))

        # XP bar
        need = xp_to_next(player.level)
        pygame.draw.rect(surface, colors.XP_BG, (20, 40, 260, 12), border_radius=3)
        xp_w = int(260 * min(1.0, player.xp / max(1, need)))
        pygame.draw.rect(surface, colors.XP, (20, 40, xp_w, 12), border_radius=3)
        lv = self.fonts["sm"].render(f"Lv {player.level}", True, colors.TEXT)
        surface.blit(lv, (290, 36))

        # Timer
        m, s = divmod(int(run_time), 60)
        tgt_m = TARGET_RUN_SECONDS // 60
        timer = self.fonts["md"].render(f"{m:02d}:{s:02d} / {tgt_m}:00", True, colors.TEXT)
        surface.blit(timer, (SCREEN_W // 2 - timer.get_width() // 2, 14))

        # Kills + currency
        stats = self.fonts["sm"].render(
            f"Kills {player.kills}   Arcana {int(player.currency_earned)}",
            True,
            colors.TEXT_DIM,
        )
        surface.blit(stats, (SCREEN_W // 2 - stats.get_width() // 2, 42))

        # Spell icons
        x = 20
        y = SCREEN_H - 48
        for sid in player.spell_ids:
            icon = sprites.spell_icon(sid)
            surface.blit(icon, (x, y))
            lvl = player.spell_levels.get(sid, 1)
            name = SPELL_DEFS[sid].name
            label = self.fonts["tiny"].render(f"{name} {lvl}", True, colors.TEXT)
            surface.blit(label, (x, y - 14))
            x += 36

        # Mega HUD icon (corner)
        mega_rect = pygame.Rect(SCREEN_W - 100, SCREEN_H - 100, 70, 70)
        pygame.draw.circle(surface, colors.UI_PANEL, mega_rect.center, 34)
        pygame.draw.circle(surface, colors.UI_BORDER, mega_rect.center, 34, 2)
        icon = sprites.spell_icon(player.mega_id, 36)
        surface.blit(icon, (mega_rect.centerx - 18, mega_rect.centery - 18))
        if player.mega_cd > 0:
            # radial cooldown
            self._radial_cd(surface, mega_rect.center, 34, player.mega_cd / max(0.01, player.mega_cd_max), (0, 0, 0, 160))
        else:
            ready = self.fonts["tiny"].render("RMB", True, colors.OK)
            surface.blit(ready, (mega_rect.centerx - ready.get_width() // 2, mega_rect.bottom - 2))

        # Cursor radial CD
        if show_mega_cursor and player.mega_cd > 0:
            self._radial_cd(surface, mouse_pos, 18, player.mega_cd / max(0.01, player.mega_cd_max), (80, 60, 120, 140))

        # Pause button
        pygame.draw.rect(surface, colors.UI_PANEL, self.pause_rect, border_radius=6)
        pygame.draw.rect(surface, colors.UI_BORDER, self.pause_rect, 2, border_radius=6)
        pygame.draw.rect(surface, colors.TEXT, (self.pause_rect.x + 12, self.pause_rect.y + 10, 5, 20))
        pygame.draw.rect(surface, colors.TEXT, (self.pause_rect.x + 22, self.pause_rect.y + 10, 5, 20))

    def _radial_cd(self, surface, center, radius, fraction, color) -> None:
        # Draw dark arc covering remaining cooldown
        if fraction <= 0:
            return
        surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        cx, cy = radius, radius
        points = [(cx, cy)]
        start = -math.pi / 2
        steps = max(3, int(32 * fraction))
        for i in range(steps + 1):
            ang = start + (math.tau * fraction) * (i / steps)
            points.append((cx + math.cos(ang) * radius, cy + math.sin(ang) * radius))
        if len(points) >= 3:
            pygame.draw.polygon(surf, color[:3] + (color[3] if len(color) > 3 else 160,), points)
        surface.blit(surf, (center[0] - radius, center[1] - radius))

    def pause_clicked(self, pos: tuple[int, int]) -> bool:
        return self.pause_rect.collidepoint(pos)
