"""Weighted graph model and schematic Connaught Place network."""
from dataclasses import dataclass
from typing import Hashable

Node = Hashable


@dataclass(frozen=True)
class Place:
    name: str
    x: int
    y: int
    description: str = ""


class WeightedGraph:
    def __init__(self):
        self.places: dict[Node, Place] = {}
        self.adjacency: dict[Node, list[tuple[Node, float]]] = {}

    def add_place(self, node: Node, place: Place) -> None:
        self.places[node] = place
        self.adjacency.setdefault(node, [])

    def add_edge(self, a: Node, b: Node, cost: float, bidirectional: bool = True) -> None:
        if cost <= 0:
            raise ValueError("Edge cost must be positive.")
        if a not in self.places or b not in self.places:
            raise KeyError("Both places must exist before adding an edge.")
        self.adjacency[a].append((b, float(cost)))
        if bidirectional:
            self.adjacency[b].append((a, float(cost)))

    def neighbors(self, node: Node) -> list[tuple[Node, float]]:
        return list(self.adjacency.get(node, []))

    def get_cost(self, a: Node, b: Node) -> float | None:
        return next((cost for neighbor, cost in self.adjacency.get(a, []) if neighbor == b), None)


def build_connaught_place_demo() -> WeightedGraph:
    """Build the schematic Connaught Place-style node map.

    Coordinates and edge weights reproduce the supplied diagram's layout conceptually.
    They are illustrative and should not be interpreted as surveyed geographic data.
    """
    graph = WeightedGraph()
    places = {
        "block_m": Place("Block M", 360, 55),
        "block_j": Place("Block J", 140, 175),
        "block_n": Place("Block N", 580, 175),
        "block_a": Place("Block A", 360, 225),
        "rajiv_metro": Place("Rajiv Chowk Metro", 420, 235),
        "palika": Place("Palika Bazaar", 360, 295),
        "block_k": Place("Block K", 230, 300),
        "block_b": Place("Block B", 490, 300),
        "central_park": Place("Central Park", 360, 375),
        "panchkuian": Place("Panchkuian Junction", 80, 375),
        "block_p": Place("Block P (Regal)", 640, 375),
        "block_h": Place("Block H", 230, 455),
        "block_d": Place("Block D", 490, 455),
        "block_f": Place("Block F", 360, 530),
        "block_l": Place("Block L", 140, 585),
        "block_g": Place("Block G", 580, 585),
        "janpath": Place("Janpath Junction", 360, 705),
    }
    for key, place in places.items():
        graph.add_place(key, place)

    # Weights are based on the labels visible in the supplied reference image where legible;
    # values remain illustrative, not verified road distances.
    edges = [
        ("block_m", "block_j", 350),
        ("block_m", "block_n", 320),
        ("block_m", "block_a", 190),
        ("block_j", "block_k", 200),
        ("block_j", "panchkuian", 375),
        ("block_j", "block_m", 350),
        ("block_n", "block_b", 210),
        ("block_n", "block_p", 310),
        ("block_n", "rajiv_metro", 180),
        ("block_a", "block_k", 185),
        ("block_a", "rajiv_metro", 70),
        ("block_a", "palika", 100),
        ("rajiv_metro", "block_b", 70),
        ("palika", "central_park", 60),
        ("block_k", "central_park", 180),
        ("block_k", "block_h", 160),
        ("block_k", "panchkuian", 195),
        ("block_k", "block_b", 180),
        ("block_b", "central_park", 180),
        ("block_b", "block_d", 165),
        ("central_park", "block_h", 180),
        ("central_park", "block_d", 150),
        ("central_park", "block_f", 150),
        ("block_h", "block_f", 165),
        ("block_h", "block_l", 180),
        ("block_d", "block_f", 180),
        ("block_d", "block_p", 205),
        ("block_f", "block_g", 195),
        ("block_f", "janpath", 200),
        ("block_l", "panchkuian", 310),
        ("block_l", "janpath", 350),
        ("block_g", "block_p", 375),
        ("block_g", "janpath", 325),
    ]
    # Avoid adding the same undirected edge twice.
    seen = set()
    for a, b, cost in edges:
        key = frozenset((a, b))
        if key in seen:
            continue
        seen.add(key)
        graph.add_edge(a, b, cost)
    return graph
