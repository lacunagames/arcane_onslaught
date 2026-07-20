"""All mouse-driven UI screens."""

from __future__ import annotations

from dataclasses import dataclass, field

import pygame

from game.constants import BUILDS, META_NODES, SCREEN_H, SCREEN_W


@dataclass
class Button:
    rect: pygame.Rect
    label: str
    action: str
    enabled: bool = True


@dataclass
class Slider:
    rect: pygame.Rect
    label: str
    key: str
    value: float  # 0-1
    dragging: bool = False


@dataclass
class Toggle:
    rect: pygame.Rect
    label: str
    key: str
    value: bool


class ScreenBase:
    def __init__(self, fonts: dict) -> None:
        self.fonts = fonts
        self.buttons: list[Button] = []
        self.sliders: list[Slider] = []
        self.toggles: list[Toggle] = []
        self.hover: str | None = None

    def layout(self) -> None:
        pass

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.MOUSEMOTION:
            self.hover = None
            for b in self.buttons:
                if b.enabled and b.rect.collidepoint(event.pos):
                    self.hover = b.action
            for s in self.sliders:
                if s.dragging:
                    self._set_slider(s, event.pos[0])
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for b in self.buttons:
                if b.enabled and b.rect.collidepoint(event.pos):
                    return b.action
            for s in self.sliders:
                if s.rect.collidepoint(event.pos):
                    s.dragging = True
                    self._set_slider(s, event.pos[0])
                    return f"slider:{s.key}"
            for t in self.toggles:
                if t.rect.collidepoint(event.pos):
                    t.value = not t.value
                    return f"toggle:{t.key}"
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            for s in self.sliders:
                s.dragging = False
        return None

    def _set_slider(self, s: Slider, mx: int) -> None:
        s.value = max(0.0, min(1.0, (mx - s.rect.x) / max(1, s.rect.w)))

    def draw_buttons(self, surface: pygame.Surface, colors) -> None:
        for b in self.buttons:
            bg = colors.ACCENT if self.hover == b.action else colors.UI_PANEL
            if not b.enabled:
                bg = (50, 48, 60)
            pygame.draw.rect(surface, bg, b.rect, border_radius=8)
            pygame.draw.rect(surface, colors.UI_BORDER, b.rect, 2, border_radius=8)
            col = colors.TEXT if b.enabled else colors.TEXT_DIM
            img = self.fonts["md"].render(b.label, True, col)
            surface.blit(img, (b.rect.centerx - img.get_width() // 2, b.rect.centery - img.get_height() // 2))

    def draw_sliders(self, surface: pygame.Surface, colors) -> None:
        for s in self.sliders:
            lab = self.fonts["sm"].render(f"{s.label}: {int(s.value * 100)}%", True, colors.TEXT)
            surface.blit(lab, (s.rect.x, s.rect.y - 22))
            pygame.draw.rect(surface, colors.UI_PANEL, s.rect, border_radius=4)
            fill = pygame.Rect(s.rect.x, s.rect.y, int(s.rect.w * s.value), s.rect.h)
            pygame.draw.rect(surface, colors.ACCENT, fill, border_radius=4)
            pygame.draw.rect(surface, colors.UI_BORDER, s.rect, 2, border_radius=4)

    def draw_toggles(self, surface: pygame.Surface, colors) -> None:
        for t in self.toggles:
            pygame.draw.rect(surface, colors.UI_PANEL, t.rect, border_radius=6)
            pygame.draw.rect(surface, colors.OK if t.value else colors.DANGER, t.rect, 2, border_radius=6)
            state = "ON" if t.value else "OFF"
            img = self.fonts["sm"].render(f"{t.label}: {state}", True, colors.TEXT)
            surface.blit(img, (t.rect.x + 12, t.rect.centery - img.get_height() // 2))


class TitleScreen(ScreenBase):
    def __init__(self, fonts, save_data: dict) -> None:
        super().__init__(fonts)
        self.save_data = save_data
        self.layout()

    def layout(self) -> None:
        cx = SCREEN_W // 2
        self.buttons = [
            Button(pygame.Rect(cx - 120, 280, 240, 48), "Play", "play"),
            Button(pygame.Rect(cx - 120, 340, 240, 48), "Meta Upgrades", "meta"),
            Button(pygame.Rect(cx - 120, 400, 240, 48), "Settings", "settings"),
            Button(pygame.Rect(cx - 120, 460, 240, 48), "Quit", "quit"),
        ]

    def draw(self, surface: pygame.Surface, colors) -> None:
        surface.fill(colors.BG)
        # atmosphere
        for i in range(6):
            pygame.draw.circle(
                surface,
                (40 + i * 8, 30 + i * 5, 70 + i * 10),
                (SCREEN_W // 2, SCREEN_H // 2 - 40),
                200 - i * 25,
                1,
            )
        title = self.fonts["title"].render("ARCANE ONSLAUGHT", True, colors.ACCENT)
        surface.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 120))
        sub = self.fonts["sm"].render("Mouse-only wizard survival", True, colors.TEXT_DIM)
        surface.blit(sub, (SCREEN_W // 2 - sub.get_width() // 2, 190))

        best_t = int(self.save_data.get("best_time", 0))
        bm, bs = divmod(best_t, 60)
        best = self.fonts["sm"].render(
            f"Best: {bm:02d}:{bs:02d}  |  Lv {self.save_data.get('best_level', 1)}  |  "
            f"Kills {self.save_data.get('best_kills', 0)}  |  Arcana {int(self.save_data.get('currency', 0))}",
            True,
            colors.CURRENCY,
        )
        surface.blit(best, (SCREEN_W // 2 - best.get_width() // 2, 230))
        self.draw_buttons(surface, colors)


class BuildSelectScreen(ScreenBase):
    def __init__(self, fonts, save_data: dict) -> None:
        super().__init__(fonts)
        self.save_data = save_data
        self.selected = "pyromancer"
        self.card_rects: dict[str, pygame.Rect] = {}
        self.layout()

    def layout(self) -> None:
        unlocked = set(self.save_data.get("unlocked_builds", ["pyromancer"]))
        ids = list(BUILDS.keys())
        self.card_rects = {}
        w, h = 240, 200
        gap = 20
        total = 4 * w + 3 * gap
        x0 = SCREEN_W // 2 - total // 2
        y = 200
        self.buttons = []
        for i, bid in enumerate(ids):
            r = pygame.Rect(x0 + i * (w + gap), y, w, h)
            self.card_rects[bid] = r
            locked = bid not in unlocked
            # click on card selects
        self.buttons = [
            Button(pygame.Rect(SCREEN_W // 2 - 100, 460, 200, 48), "Confirm", "confirm"),
            Button(pygame.Rect(40, 40, 120, 40), "Back", "back"),
        ]
        # disable confirm if somehow invalid
        if self.selected not in unlocked:
            self.selected = "pyromancer"

    def handle_event(self, event: pygame.event.Event) -> str | None:
        unlocked = set(self.save_data.get("unlocked_builds", ["pyromancer"]))
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for bid, r in self.card_rects.items():
                if r.collidepoint(event.pos) and bid in unlocked:
                    self.selected = bid
                    return "select"
        return super().handle_event(event)

    def draw(self, surface: pygame.Surface, colors) -> None:
        surface.fill(colors.BG)
        title = self.fonts["lg"].render("Choose Your Wizard", True, colors.TEXT)
        surface.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 80))
        unlocked = set(self.save_data.get("unlocked_builds", ["pyromancer"]))
        for bid, r in self.card_rects.items():
            info = BUILDS[bid]
            locked = bid not in unlocked
            border = colors.ACCENT if bid == self.selected else colors.UI_BORDER
            bg = colors.UI_PANEL if not locked else (35, 32, 45)
            pygame.draw.rect(surface, bg, r, border_radius=10)
            pygame.draw.rect(surface, border, r, 3 if bid == self.selected else 2, border_radius=10)
            pygame.draw.circle(surface, info["color"], (r.centerx, r.y + 40), 22)
            name = self.fonts["md"].render(info["name"], True, colors.TEXT if not locked else colors.TEXT_DIM)
            surface.blit(name, (r.centerx - name.get_width() // 2, r.y + 70))
            # wrap desc
            words = (info["desc"] if not locked else "LOCKED — buy in Meta Shop").split()
            lines, cur = [], ""
            for w in words:
                test = (cur + " " + w).strip()
                if self.fonts["tiny"].size(test)[0] > r.w - 20:
                    lines.append(cur)
                    cur = w
                else:
                    cur = test
            if cur:
                lines.append(cur)
            yy = r.y + 105
            for line in lines[:4]:
                img = self.fonts["tiny"].render(line, True, colors.TEXT_DIM)
                surface.blit(img, (r.centerx - img.get_width() // 2, yy))
                yy += 14
        self.draw_buttons(surface, colors)


class PauseScreen(ScreenBase):
    def layout(self) -> None:
        cx = SCREEN_W // 2
        self.buttons = [
            Button(pygame.Rect(cx - 120, 260, 240, 48), "Resume", "resume"),
            Button(pygame.Rect(cx - 120, 320, 240, 48), "Settings", "settings"),
            Button(pygame.Rect(cx - 120, 380, 240, 48), "Quit to Title", "title"),
        ]

    def draw(self, surface: pygame.Surface, colors) -> None:
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        surface.blit(overlay, (0, 0))
        title = self.fonts["lg"].render("Paused", True, colors.TEXT)
        surface.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 180))
        self.draw_buttons(surface, colors)


class SettingsScreen(ScreenBase):
    def __init__(self, fonts, settings: dict, back_action: str = "back") -> None:
        super().__init__(fonts)
        self.settings = settings
        self.back_action = back_action
        self.layout()

    def layout(self) -> None:
        cx = SCREEN_W // 2
        self.sliders = [
            Slider(pygame.Rect(cx - 160, 220, 320, 18), "Music", "music_volume", float(self.settings.get("music_volume", 0.5))),
            Slider(pygame.Rect(cx - 160, 280, 320, 18), "SFX", "sfx_volume", float(self.settings.get("sfx_volume", 0.7))),
        ]
        self.toggles = [
            Toggle(pygame.Rect(cx - 160, 340, 320, 40), "Screen Shake", "screen_shake", bool(self.settings.get("screen_shake", True))),
            Toggle(pygame.Rect(cx - 160, 390, 320, 40), "Damage Numbers", "damage_numbers", bool(self.settings.get("damage_numbers", True))),
            Toggle(pygame.Rect(cx - 160, 440, 320, 40), "Colorblind Palette", "colorblind", bool(self.settings.get("colorblind", False))),
        ]
        self.buttons = [Button(pygame.Rect(cx - 100, 520, 200, 48), "Back", self.back_action)]

    def apply_to_settings(self) -> dict:
        for s in self.sliders:
            self.settings[s.key] = s.value
        for t in self.toggles:
            self.settings[t.key] = t.value
        return self.settings

    def draw(self, surface: pygame.Surface, colors) -> None:
        surface.fill(colors.BG)
        title = self.fonts["lg"].render("Settings", True, colors.TEXT)
        surface.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 100))
        note = self.fonts["sm"].render("All controls are mouse-only — drag sliders, click toggles.", True, colors.TEXT_DIM)
        surface.blit(note, (SCREEN_W // 2 - note.get_width() // 2, 150))
        self.draw_sliders(surface, colors)
        self.draw_toggles(surface, colors)
        self.draw_buttons(surface, colors)


class GameOverScreen(ScreenBase):
    def __init__(self, fonts, stats: dict, victory: bool = False) -> None:
        super().__init__(fonts)
        self.stats = stats
        self.victory = victory
        self.layout()

    def layout(self) -> None:
        cx = SCREEN_W // 2
        self.buttons = [
            Button(pygame.Rect(cx - 120, 440, 240, 48), "Retry", "retry"),
            Button(pygame.Rect(cx - 120, 500, 240, 48), "Back to Title", "title"),
        ]

    def draw(self, surface: pygame.Surface, colors) -> None:
        surface.fill(colors.BG)
        title_txt = "Victory!" if self.victory else "Game Over"
        title = self.fonts["title"].render(title_txt, True, colors.OK if self.victory else colors.DANGER)
        surface.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 100))
        t = int(self.stats.get("time", 0))
        m, s = divmod(t, 60)
        lines = [
            f"Time Survived: {m:02d}:{s:02d}",
            f"Level Reached: {self.stats.get('level', 1)}",
            f"Kills: {self.stats.get('kills', 0)}",
            f"Arcana Earned: {int(self.stats.get('currency', 0))}",
        ]
        if self.victory:
            lines.append(f"Victory Bonus: +{int(self.stats.get('bonus', 0))} Arcana")
        y = 220
        for line in lines:
            img = self.fonts["md"].render(line, True, colors.TEXT)
            surface.blit(img, (SCREEN_W // 2 - img.get_width() // 2, y))
            y += 40
        self.draw_buttons(surface, colors)


class MetaShopScreen(ScreenBase):
    def __init__(self, fonts, save_data: dict) -> None:
        super().__init__(fonts)
        self.save_data = save_data
        self.message = ""
        self.node_rects: list[tuple[dict, pygame.Rect]] = []
        self.layout()

    def layout(self) -> None:
        self.buttons = [Button(pygame.Rect(40, 40, 120, 40), "Back", "back")]
        self.node_rects = []
        cols = 3
        w, h = 280, 70
        gap_x, gap_y = 24, 16
        x0 = SCREEN_W // 2 - (cols * w + (cols - 1) * gap_x) // 2
        y0 = 160
        for i, node in enumerate(META_NODES):
            col, row = i % cols, i // cols
            r = pygame.Rect(x0 + col * (w + gap_x), y0 + row * (h + gap_y), w, h)
            self.node_rects.append((node, r))

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for node, r in self.node_rects:
                if r.collidepoint(event.pos):
                    return f"buy:{node['id']}"
        return super().handle_event(event)

    def can_buy(self, node: dict) -> bool:
        purchased = set(self.save_data.get("purchased", []))
        if node["id"] in purchased:
            return False
        if node["prereq"] and node["prereq"] not in purchased:
            return False
        if self.save_data.get("currency", 0) < node["cost"]:
            return False
        return True

    def draw(self, surface: pygame.Surface, colors) -> None:
        surface.fill(colors.BG)
        title = self.fonts["lg"].render("Meta Upgrades", True, colors.TEXT)
        surface.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 70))
        cur = self.fonts["md"].render(f"Arcana: {int(self.save_data.get('currency', 0))}", True, colors.CURRENCY)
        surface.blit(cur, (SCREEN_W // 2 - cur.get_width() // 2, 115))
        purchased = set(self.save_data.get("purchased", []))
        for node, r in self.node_rects:
            owned = node["id"] in purchased
            can = self.can_buy(node)
            if owned:
                bg = (40, 70, 50)
            elif can:
                bg = colors.UI_PANEL
            else:
                bg = (45, 42, 50)
            pygame.draw.rect(surface, bg, r, border_radius=8)
            pygame.draw.rect(surface, colors.UI_BORDER, r, 2, border_radius=8)
            name = self.fonts["sm"].render(node["name"], True, colors.TEXT if (can or owned) else colors.TEXT_DIM)
            surface.blit(name, (r.x + 12, r.y + 12))
            status = "OWNED" if owned else f"{node['cost']} Arcana"
            st = self.fonts["tiny"].render(status, True, colors.OK if owned else colors.CURRENCY)
            surface.blit(st, (r.x + 12, r.y + 40))
            if node["prereq"] and node["prereq"] not in purchased and not owned:
                lock = self.fonts["tiny"].render("Requires prior node", True, colors.DANGER)
                surface.blit(lock, (r.right - lock.get_width() - 10, r.y + 40))
        if self.message:
            msg = self.fonts["sm"].render(self.message, True, colors.TEXT)
            surface.blit(msg, (SCREEN_W // 2 - msg.get_width() // 2, SCREEN_H - 60))
        self.draw_buttons(surface, colors)
