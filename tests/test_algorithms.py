import unittest
from core.grid import GridModel
from core.algorithms import bfs, uniform_cost_search, a_star
from core.graph import build_connaught_place_demo


class AlgorithmTests(unittest.TestCase):
    def test_all_algorithms_find_open_grid_path(self):
        grid = GridModel(5, 5)
        for fn in (bfs, uniform_cost_search, a_star):
            result = fn((0, 0), (4, 4), grid.neighbors)
            self.assertTrue(result.found)
            self.assertEqual(result.cost, 8)
            self.assertEqual(len(result.path), 9)

    def test_unreachable_goal(self):
        grid = GridModel(3, 3, {(0, 1), (1, 0)})
        for fn in (bfs, uniform_cost_search, a_star):
            result = fn((0, 0), (2, 2), grid.neighbors)
            self.assertFalse(result.found)
            self.assertEqual(result.path, [])
            self.assertIsNone(result.cost)

    def test_weighted_graph_cost(self):
        graph = build_connaught_place_demo()
        result = uniform_cost_search("central_park", "block_p", graph.neighbors)
        self.assertTrue(result.found)
        self.assertGreater(result.cost, 0)

    def test_start_equals_goal(self):
        grid = GridModel(3, 3)
        result = a_star((1, 1), (1, 1), grid.neighbors)
        self.assertTrue(result.found)
        self.assertEqual(result.path, [(1, 1)])
        self.assertEqual(result.cost, 0)


if __name__ == "__main__":
    unittest.main()
