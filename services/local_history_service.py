"""Local SQLite persistence used when MySQL is not available."""
import json
import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager


class LocalHistoryService:
    """Stores route-search history locally without changing the MySQL database."""

    def __init__(self, db_path=None):
        default_dir = Path.home() / ".smart_route_finder"
        self.db_path = Path(
            db_path or os.getenv("SMARTROUTE_SQLITE_PATH", str(default_dir / "route_history.db"))
        )
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connection(self):
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def initialize(self):
        with self.connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS route_results (
                    route_result_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    map_mode TEXT NOT NULL,
                    algorithm TEXT NOT NULL,
                    start_node TEXT NOT NULL,
                    goal_node TEXT NOT NULL,
                    route_found INTEGER NOT NULL,
                    path_cost REAL,
                    path_steps INTEGER NOT NULL,
                    expanded_nodes INTEGER NOT NULL,
                    discovered_nodes INTEGER NOT NULL,
                    execution_time_ms REAL NOT NULL,
                    path_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()

    def save_route(self, mode, algorithm, start, goal, result):
        path = [self._node_to_json(node) for node in result.path]
        with self.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO route_results
                (map_mode, algorithm, start_node, goal_node, route_found, path_cost,
                 path_steps, expanded_nodes, discovered_nodes, execution_time_ms, path_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    mode, algorithm, str(start), str(goal), int(bool(result.found)),
                    float(result.cost) if result.cost is not None else None,
                    max(0, len(result.path) - 1), int(result.expanded_count),
                    int(result.discovered_count), float(result.elapsed_ms),
                    json.dumps(path, ensure_ascii=False),
                ),
            )
            conn.commit()
            return cur.lastrowid

    def recent_routes(self, limit=100):
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT route_result_id, map_mode, algorithm, start_node, goal_node,
                       route_found, path_cost, path_steps, expanded_nodes,
                       discovered_nodes, execution_time_ms, created_at
                FROM route_results
                ORDER BY created_at DESC, route_result_id DESC
                LIMIT ?
                """,
                (int(limit),),
            ).fetchall()
            return [dict(row) for row in rows]

    @staticmethod
    def _node_to_json(node):
        return list(node) if isinstance(node, tuple) else node
