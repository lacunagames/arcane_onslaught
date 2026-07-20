"""Level-up upgrade card panel."""

from __future__ import annotations

import pygame

from game import sprites
from game.constants import SCREEN_H, SCREEN_W
from game.upgrades import UpgradeOffer


class UpgradePanel:
    def __init__(self, fonts: dict) -> None:
        self.fonts = fonts
        self.offers: list[UpgradeOffer] = []
        self.card_rects: list[pygame.Rect] = []
        self.hover = -1

    def set_offers(self, offers: list[UpgradeOffer]) -> None:
        self.offers = offers
        self.card_rects = []
        card_w, card_h = 280, 160
        gap = 24
        total = len(offers) * card_w + (len(offers) - 1) * gap
        x0 = SCREEN_W // 2 - total // 2
        y = SCREEN_H // 2 - card_h // 2
        for i in range(len(offers)):
            self.card_rects.append(pygame.Rect(x0 + i * (card_w + gap), y, card_w, card_h))

    def handle_click(self, pos: tuple[int, int]) -> UpgradeOffer | None:
        for i, r in enumerate(self.card_rects):
            if r.collidepoint(pos):
                return self.offers[i]
        return None

    def update_hover(self, pos: tuple[int, int]) -> None:
        self.hover = -1
        for i, r in enumerate(self.card_rects):
            if r.collidepoint(pos):
                self.hover = i
                break

    def draw(self, surface: pygame.Surface, colors) -> None:
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        surface.blit(overlay, (0, 0))

        title = self.fonts["lg"].render("Level Up! Choose an Upgrade", True, colors.TEXT)
        surface.blit(title, (SCREEN_W // 2 - title.get_width() // 2, SCREEN_H // 2 - 140))

        for i, (offer, rect) in enumerate(zip(self.offers, self.card_rects)):
            bg = colors.ACCENT if i == self.hover else colors.UI_PANEL
            pygame.draw.rect(surface, bg, rect, border_radius=10)
            pygame.draw.rect(surface, colors.UI_BORDER, rect, 2, border_radius=10)
            if offer.icon_spell:
                icon = sprites.spell_icon(offer.icon_spell, 40)
                surface.blit(icon, (rect.x + 16, rect.y + 20))
            else:
                pygame.draw.circle(surface, colors.OK, (rect.x + 36, rect.y + 40), 18)

            name = self.fonts["md"].render(offer.name, True, colors.TEXT)
            surface.blit(name, (rect.x + 70, rect.y + 24))
            # wrap desc
            desc = offer.desc
            words = desc.split()
            lines, cur = [], ""
            for w in words:
                test = (cur + " " + w).strip()
                if self.fonts["sm"].size(test)[0] > rect.width - 32:
                    lines.append(cur)
                    cur = w
                else:
                    cur = test
            if cur:
                lines.append(cur)
            yy = rect.y + 70
            for line in lines[:3]:
                img = self.fonts["sm"].render(line, True, colors.TEXT_DIM)
                surface.blit(img, (rect.x + 16, yy))
                yy += 18
            cat = self.fonts["tiny"].render(offer.category.replace("_", " ").upper(), True, colors.CURRENCY)
            surface.blit(cat, (rect.x + 16, rect.bottom - 24))
