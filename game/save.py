"""JSON save/load for meta progression and settings."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SAVE_DIR = Path(__file__).resolve().parent.parent / "saves"
SAVE_PATH = SAVE_DIR / "progress.json"
SETTINGS_PATH = SAVE_DIR / "settings.json"

DEFAULT_SAVE: dict[str, Any] = {
    "currency": 0,
    "unlocked_builds": ["pyromancer"],
    "purchased": [],
    "best_time": 0.0,
    "best_level": 1,
    "best_kills": 0,
    "recolor": "default",
    "bonus_spells": [],
    "meta_bonuses": {
        "max_hp": 0.0,
        "speed": 0.0,
        "magnet": 0.0,
        "xp_mult": 0.0,
        "cdr": 0.0,
        "armor": 0.0,
        "luck": 0,
    },
}

DEFAULT_SETTINGS: dict[str, Any] = {
    "music_volume": 0.5,
    "sfx_volume": 0.7,
    "screen_shake": True,
    "damage_numbers": True,
    "colorblind": False,
}


def _ensure_dir() -> None:
    SAVE_DIR.mkdir(parents=True, exist_ok=True)


def load_save() -> dict[str, Any]:
    _ensure_dir()
    if not SAVE_PATH.exists():
        return json.loads(json.dumps(DEFAULT_SAVE))
    try:
        with SAVE_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
        merged = json.loads(json.dumps(DEFAULT_SAVE))
        merged.update(data)
        if "meta_bonuses" in data:
            merged["meta_bonuses"] = {**DEFAULT_SAVE["meta_bonuses"], **data["meta_bonuses"]}
        return merged
    except (json.JSONDecodeError, OSError):
        return json.loads(json.dumps(DEFAULT_SAVE))


def write_save(data: dict[str, Any]) -> None:
    _ensure_dir()
    with SAVE_PATH.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_settings() -> dict[str, Any]:
    _ensure_dir()
    if not SETTINGS_PATH.exists():
        return dict(DEFAULT_SETTINGS)
    try:
        with SETTINGS_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
        out = dict(DEFAULT_SETTINGS)
        out.update(data)
        return out
    except (json.JSONDecodeError, OSError):
        return dict(DEFAULT_SETTINGS)


def write_settings(data: dict[str, Any]) -> None:
    _ensure_dir()
    with SETTINGS_PATH.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
