"""Application-level orchestration for pathfinding."""
from core.algorithms import ALGORITHMS, SearchResult


class RouteService:
    def run(self, algorithm_name, start, goal, neighbor_function, heuristic=None) -> SearchResult:
        if start is None or goal is None:
            raise ValueError("Select both a start and a destination.")
        if algorithm_name not in ALGORITHMS:
            raise ValueError(f"Unsupported algorithm: {algorithm_name}")
        algorithm = ALGORITHMS[algorithm_name]
        if algorithm_name == "A*":
            return algorithm(start, goal, neighbor_function, heuristic=heuristic)
        return algorithm(start, goal, neighbor_function)
