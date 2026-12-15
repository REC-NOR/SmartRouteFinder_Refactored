"""Optional MySQL persistence for Smart Route Pathfinding Visualizer."""
import json
import os
from contextlib import contextmanager

import mysql.connector
from mysql.connector import Error


class DatabaseService:
    """Owns MySQL connections and persistence. Credentials come from environment variables."""

    def __init__(self):
        self.config = {
            "host": os.getenv("SMARTROUTE_DB_HOST", "localhost"),
            "port": int(os.getenv("SMARTROUTE_DB_PORT", "3306")),
            "user": os.getenv("SMARTROUTE_DB_USER", "route_app"),
            "password": os.getenv("SMARTROUTE_DB_PASSWORD", ""),
            "database": os.getenv("SMARTROUTE_DB_NAME", "smart_route_finder"),
            "connection_timeout": 4,
        }

    @property
    def configured(self):
        return bool(self.config["password"])

    @contextmanager
    def connection(self):
        if not self.configured:
            raise RuntimeError(
                "MySQL password is not configured. Set SMARTROUTE_DB_PASSWORD before launching the app."
            )
        conn = mysql.connector.connect(**self.config)
        try:
            yield conn
        finally:
            conn.close()

    def test_connection(self):
        with self.connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT DATABASE()")
            row = cursor.fetchone()
            cursor.close()
            return row[0] if row else None

    def sync_graph(self, graph):
        """Synchronize the schematic graph's locations and undirected edges."""
        with self.connection() as conn:
            cur = conn.cursor()
            for node, place in graph.places.items():
                cur.execute(
                    """INSERT INTO locations
                       (location_id, display_name, x_coordinate, y_coordinate, description)
                       VALUES (%s, %s, %s, %s, %s)
                       ON DUPLICATE KEY UPDATE display_name=VALUES(display_name),
                       x_coordinate=VALUES(x_coordinate), y_coordinate=VALUES(y_coordinate),
                       description=VALUES(description)""",
                    (str(node), place.name, int(place.x), int(place.y), place.description or None),
                )
            # Replace edge set for the known graph to avoid stale edges after graph edits.
            cur.execute("DELETE FROM edges")
            seen = set()
            for source, neighbors in graph.adjacency.items():
                for target, cost in neighbors:
                    pair = (str(source), str(target))
                    if pair in seen or (str(target), str(source)) in seen:
                        continue
                    seen.add(pair)
                    cur.execute(
                        "INSERT INTO edges (from_location, to_location, cost) VALUES (%s, %s, %s)",
                        (str(source), str(target), float(cost)),
                    )
            conn.commit()
            cur.close()

    def save_route(self, mode, algorithm, start, goal, result):
        path = [self._node_to_json(node) for node in result.path]
        with self.connection() as conn:
            cur = conn.cursor()
            cur.execute(
                """INSERT INTO route_results
                   (map_mode, algorithm, start_node, goal_node, route_found, path_cost,
                    path_steps, expanded_nodes, discovered_nodes, execution_time_ms, path_json)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (
                    mode, algorithm, str(start), str(goal), bool(result.found),
                    float(result.cost) if result.cost is not None else None,
                    max(0, len(result.path) - 1), int(result.expanded_count),
                    int(result.discovered_count), float(result.elapsed_ms),
                    json.dumps(path, ensure_ascii=False),
                ),
            )
            conn.commit()
            cur.close()

    def recent_routes(self, limit=100):
        with self.connection() as conn:
            cur = conn.cursor(dictionary=True)
            cur.execute(
                """SELECT route_result_id, map_mode, algorithm, start_node, goal_node,
                          route_found, path_cost, path_steps, expanded_nodes,
                          discovered_nodes, execution_time_ms, created_at
                   FROM route_results ORDER BY created_at DESC, route_result_id DESC
                   LIMIT %s""",
                (int(limit),),
            )
            rows = cur.fetchall()
            cur.close()
            return rows

    @staticmethod
    def _node_to_json(node):
        if isinstance(node, tuple):
            return list(node)
        return node
