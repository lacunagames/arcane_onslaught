"""Grid-based broad-phase spatial partitioning."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Iterable

from game.constants import GRID_CELL


class SpatialGrid:
    def __init__(self, cell: int = GRID_CELL) -> None:
        self.cell = cell
        self._buckets: dict[tuple[int, int], list[Any]] = defaultdict(list)

    def clear(self) -> None:
        self._buckets.clear()

    def _key(self, x: float, y: float) -> tuple[int, int]:
        return (int(x // self.cell), int(y // self.cell))

    def insert(self, obj: Any, x: float, y: float) -> None:
        self._buckets[self._key(x, y)].append(obj)

    def query_radius(self, x: float, y: float, radius: float) -> list[Any]:
        r = radius
        c = self.cell
        min_cx = int((x - r) // c)
        max_cx = int((x + r) // c)
        min_cy = int((y - r) // c)
        max_cy = int((y + r) // c)
        out: list[Any] = []
        buckets = self._buckets
        for cx in range(min_cx, max_cx + 1):
            for cy in range(min_cy, max_cy + 1):
                out.extend(buckets.get((cx, cy), ()))
        return out

    def rebuild(self, objects: Iterable[Any], get_pos) -> None:
        self.clear()
        for obj in objects:
            if getattr(obj, "alive", True):
                px, py = get_pos(obj)
                self.insert(obj, px, py)
