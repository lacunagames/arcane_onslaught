# Arcane Onslaught

Mouse-only wizard arena survival game (Vampire Survivors–style), built with **Python 3.11+** and **pygame**.

## Setup

```bash
pip install -r requirements.txt
python main.py
```

On Windows, if `python` is not on your PATH:

```bash
py -3 -m pip install -r requirements.txt
py -3 main.py
```

## Controls (mouse only)

| Input | Action |
|--------|--------|
| **Move cursor** | Wizard continuously follows the cursor (small deadzone to stand still) |
| **Hold left-click** | Sprint (move faster) |
| **Auto** | Spells fire automatically at nearby enemies — no button needed |
| **Right-click** | Mega Attack (cooldown shown on HUD + cursor radial) |
| **Click UI** | Title, build select, upgrades, pause, settings, meta shop |

There is **no keyboard requirement for gameplay**. Menus and combat are fully usable with the mouse alone.

## Features

- Four starting builds: Pyromancer, Frost Warden, Stormcaller, Necromancer
- Open bounded arena with camera follow
- 12+ enemy types, mini-bosses every ~3 minutes, final boss at 15:00
- Level-up upgrade cards (new spells, spell upgrades, passives, mega upgrades)
- Health pickups + XP/currency gems
- Meta progression shop (JSON saves in `saves/`)
- Settings: volume, screen shake, damage numbers, colorblind palette
- Spatial grid for collision performance

## Project layout

```
arcane_onslaught/
  main.py
  requirements.txt
  game/
    engine.py, player.py, spells.py, enemies.py, spawner.py, ...
    ui/screens.py, hud.py, upgrade_panel.py
  saves/
```
