"""Procedural placeholder SFX via pygame.mixer Sound arrays."""

from __future__ import annotations

import array
import math
import random

import pygame


def _tone(freq: float, ms: int, volume: float = 0.3, sample_rate: int = 22050) -> pygame.mixer.Sound:
    n = int(sample_rate * ms / 1000)
    buf = array.array("h")
    for i in range(n):
        t = i / sample_rate
        # Soft envelope
        env = 1.0
        attack = 0.01
        release = ms / 1000 * 0.35
        if t < attack:
            env = t / attack
        elif t > (ms / 1000 - release):
            env = max(0.0, (ms / 1000 - t) / max(0.001, release))
        sample = int(volume * 32767 * env * math.sin(2 * math.pi * freq * t))
        buf.append(sample)
    return pygame.mixer.Sound(buffer=buf)


class Audio:
    def __init__(self) -> None:
        self.enabled = True
        self.music_vol = 0.5
        self.sfx_vol = 0.7
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self._build()
        except pygame.error:
            self.enabled = False

    def _build(self) -> None:
        self._sounds = {
            "cast": _tone(520, 60, 0.25),
            "hit": _tone(180, 40, 0.3),
            "levelup": _tone(660, 180, 0.28),
            "pickup": _tone(880, 50, 0.22),
            "boss": _tone(110, 400, 0.35),
            "mega": _tone(300, 200, 0.32),
            "death": _tone(90, 350, 0.3),
            "ui": _tone(440, 40, 0.18),
            "heal": _tone(700, 90, 0.25),
        }

    def set_volumes(self, music: float, sfx: float) -> None:
        self.music_vol = max(0.0, min(1.0, music))
        self.sfx_vol = max(0.0, min(1.0, sfx))

    def play(self, name: str, pitch_jitter: float = 0.0) -> None:
        if not self.enabled or name not in self._sounds:
            return
        snd = self._sounds[name]
        vol = self.sfx_vol
        if pitch_jitter:
            # Approximate pitch by slight volume variance (real pitch needs resample)
            vol *= random.uniform(0.85, 1.0)
        snd.set_volume(vol)
        snd.play()
