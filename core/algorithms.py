"""Search algorithms with a shared result format and no UI dependencies."""
from dataclasses import dataclass
from heapq import heappop, heappush
from collections import deque
from time import perf_counter
from typing import Callable, Hashable, Iterable

Node = Hashable
NeighborFn = Callable[[Node], Iterable[tuple[Node, float]]]


@dataclass
class SearchResult:
    algorithm: str
    path: list[Node]
    cost: float | None
    expanded_nodes: list[Node]
    discovered_count: int
    elapsed_ms: float
    found: bool

    @property
    def expanded_count(self) -> int:
        return len(self.expanded_nodes)


def _reconstruct(came_from: dict[Node, Node], start: Node, goal: Node) -> list[Node]:
    if start == goal:
        return [start]
    if goal not in came_from:
        return []
    path = [goal]
    current = goal
    while current != start:
        current = came_from[current]
        path.append(current)
    path.reverse()
    return path


def _result(name, path, cost, expanded, discovered, started):
    return SearchResult(
        algorithm=name,
        path=path,
        cost=cost,
        expanded_nodes=expanded,
        discovered_count=discovered,
        elapsed_ms=(perf_counter() - started) * 1000,
        found=bool(path),
    )


def bfs(start: Node, goal: Node, neighbors: NeighborFn) -> SearchResult:
    """Breadth-first search; optimal only when all edges have equal cost."""
    started = perf_counter()
    queue = deque([start])
    came_from: dict[Node, Node] = {}
    seen = {start}
    expanded = []
    while queue:
        current = queue.popleft()
        expanded.append(current)
        if current == goal:
            break
        for nxt, _cost in neighbors(current):
            if nxt not in seen:
                seen.add(nxt)
                came_from[nxt] = current
                queue.append(nxt)
    path = _reconstruct(came_from, start, goal)
    # BFS minimizes edge count; calculate actual path weight for reporting.
    cost = _path_cost(path, neighbors) if path else None
    return _result("BFS", path, cost, expanded, len(seen), started)


def uniform_cost_search(start: Node, goal: Node, neighbors: NeighborFn) -> SearchResult:
    """Uniform Cost Search (Dijkstra for non-negative edge weights)."""
    started = perf_counter()
    frontier = [(0.0, 0, start)]
    counter = 1
    came_from: dict[Node, Node] = {}
    best_cost = {start: 0.0}
    expanded = []
    closed = set()
    while frontier:
        cost_so_far, _order, current = heappop(frontier)
        if current in closed or cost_so_far > best_cost.get(current, float("inf")):
            continue
        closed.add(current)
        expanded.append(current)
        if current == goal:
            break
        for nxt, edge_cost in neighbors(current):
            if edge_cost < 0:
                raise ValueError("UCS requires non-negative edge costs.")
            new_cost = cost_so_far + edge_cost
            if new_cost < best_cost.get(nxt, float("inf")):
                best_cost[nxt] = new_cost
                came_from[nxt] = current
                heappush(frontier, (new_cost, counter, nxt))
                counter += 1
    path = _reconstruct(came_from, start, goal)
    return _result("UCS", path, best_cost.get(goal) if path else None, expanded,
                   len(best_cost), started)


def manhattan(a, b) -> float:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def a_star(start: Node, goal: Node, neighbors: NeighborFn,
           heuristic: Callable[[Node, Node], float] | None = None) -> SearchResult:
    """A* search. Defaults to Manhattan distance for coordinate-tuple grid nodes."""
    started = perf_counter()
    if heuristic is None:
        if not (isinstance(start, tuple) and isinstance(goal, tuple)
                and len(start) == 2 and len(goal) == 2):
            heuristic = lambda _a, _b: 0.0
        else:
            heuristic = manhattan
    frontier = [(heuristic(start, goal), 0.0, 0, start)]
    counter = 1
    came_from: dict[Node, Node] = {}
    g_score = {start: 0.0}
    expanded = []
    closed = set()
    while frontier:
        _f, queued_g, _order, current = heappop(frontier)
        if current in closed or queued_g > g_score.get(current, float("inf")):
            continue
        expanded.append(current)
        if current == goal:
            break
        closed.add(current)
        for nxt, edge_cost in neighbors(current):
            if edge_cost < 0:
                raise ValueError("A* requires non-negative edge costs.")
            tentative = g_score[current] + edge_cost
            if tentative < g_score.get(nxt, float("inf")):
                came_from[nxt] = current
                g_score[nxt] = tentative
                score = tentative + heuristic(nxt, goal)
                heappush(frontier, (score, tentative, counter, nxt))
                counter += 1
    path = _reconstruct(came_from, start, goal)
    return _result("A*", path, g_score.get(goal) if path else None, expanded,
                   len(g_score), started)


def _path_cost(path: list[Node], neighbors: NeighborFn) -> float:
    total = 0.0
    for a, b in zip(path, path[1:]):
        edge_cost = next((cost for node, cost in neighbors(a) if node == b), None)
        if edge_cost is None:
            return float("inf")
        total += edge_cost
    return total


ALGORITHMS = {
    "BFS": bfs,
    "UCS": uniform_cost_search,
    "A*": a_star,
}
