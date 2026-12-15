"""Grid data model and grid-to-graph helpers."""
from dataclasses import dataclass, field
from typing import Iterable

EMPTY = 0
OBSTACLE = 1
Cell = tuple[int, int]


@dataclass
class GridModel:
    rows: int = 20
    cols: int = 20
    obstacles: set[Cell] = field(default_factory=set)

    def in_bounds(self, cell: Cell) -> bool:
        r, c = cell
        return 0 <= r < self.rows and 0 <= c < self.cols

    def is_walkable(self, cell: Cell) -> bool:
        return self.in_bounds(cell) and cell not in self.obstacles

    def toggle_obstacle(self, cell: Cell, protected: Iterable[Cell] = ()) -> None:
        if not self.in_bounds(cell) or cell in set(protected):
            return
        if cell in self.obstacles:
            self.obstacles.remove(cell)
        else:
            self.obstacles.add(cell)

    def clear_obstacles(self) -> None:
        self.obstacles.clear()

    def neighbors(self, cell: Cell) -> list[tuple[Cell, float]]:
        r, c = cell
        candidates = [(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]
        return [(n, 1.0) for n in candidates if self.is_walkable(n)]
