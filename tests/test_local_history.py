"""Tests for local SQLite route-history persistence."""
import tempfile
import unittest
from pathlib import Path

from services.local_history_service import LocalHistoryService


class DummyResult:
    path = [(0, 0), (0, 1), (1, 1)]
    found = True
    cost = 2.0
    expanded_count = 3
    discovered_count = 4
    elapsed_ms = 0.25


class LocalHistoryServiceTests(unittest.TestCase):
    def test_save_and_retrieve_route(self):
        with tempfile.TemporaryDirectory() as folder:
            service = LocalHistoryService(Path(folder) / "history.db")
            route_id = service.save_route("2D Grid", "BFS", (0, 0), (1, 1), DummyResult())
            rows = service.recent_routes()
            self.assertEqual(route_id, 1)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["algorithm"], "BFS")
            self.assertEqual(rows[0]["start_node"], "(0, 0)")
            self.assertEqual(rows[0]["goal_node"], "(1, 1)")
            self.assertEqual(rows[0]["path_steps"], 2)
            self.assertEqual(rows[0]["route_found"], 1)

    def test_empty_history(self):
        with tempfile.TemporaryDirectory() as folder:
            service = LocalHistoryService(Path(folder) / "history.db")
            self.assertEqual(service.recent_routes(), [])


if __name__ == "__main__":
    unittest.main()
