#!/usr/bin/env python3
"""Arcane Onslaught — entry point.

Run:  py -3 main.py
      (or python main.py after installing requirements)
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure package root is on path when launched as script
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> None:
    from game.engine import Game

    Game().run()


if __name__ == "__main__":
    main()
