"""Tkinter UI for grid and schematic Connaught Place graph modes."""
import tkinter as tk
from tkinter import ttk, messagebox

from config import APP_TITLE, GRID_ROWS, GRID_COLS, CELL_SIZE, ANIMATION_DELAY_MS
from core.grid import GridModel
from core.graph import build_connaught_place_demo
from services.route_service import RouteService
from services.database_service import DatabaseService
from services.local_history_service import LocalHistoryService


class SmartRouteFinderApp:
    COLORS = {
        "empty": "#F8FAFC", "grid": "#CBD5E1", "obstacle": "#334155",
        "start": "#16A34A", "goal": "#DC2626", "visited": "#BFDBFE",
        "path": "#FACC15", "place": "#E2E8F0", "edge": "#94A3B8",
        "route_edge": "#F59E0B", "selected": "#7C3AED",
    }

    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.minsize(850, 650)
        self.root.configure(bg="#F1F5F9")

        self.grid_model = GridModel(GRID_ROWS, GRID_COLS)
        self.grid_start = (0, 0)
        self.grid_goal = (GRID_ROWS - 1, GRID_COLS - 1)
        self.grid_tool = tk.StringVar(value="Obstacle")
        self.algorithm = tk.StringVar(value="A*")
        self.mode = tk.StringVar(value="2D Grid")
        self.cell_size_var = tk.IntVar(value=CELL_SIZE)
        self.zoom_var = tk.IntVar(value=100)
        self.theme = tk.StringVar(value="Light")
        self.status = tk.StringVar(value="Ready. Select obstacles, start, and destination.")
        self.metric_text = tk.StringVar(value="No search run yet.")
        self.service = RouteService()
        self.database = DatabaseService()
        self.local_history = LocalHistoryService()
        self.database_ready = False
        self.graph = build_connaught_place_demo()
        self.graph_start = "central_park"
        self.graph_goal = "block_p"
        self.graph_tool = tk.StringVar(value="Select start")
        self.rects = {}
        self.cell_states = {}
        self.graph_items = {}
        self.animation_job = None
        self.run_token = 0

        self._build_ui()
        self.root.bind("<Configure>", self._on_window_resize)
        self._resize_job = None
        self._apply_theme()
        self._draw_current_mode()
        self._initialize_database()

    def _build_ui(self):
        header = tk.Frame(self.root, bg="#0F172A", padx=18, pady=14)
        header.pack(fill="x")
        tk.Label(header, text="Smart Route Pathfinding Visualizer",
                 font=("Segoe UI", 18, "bold"), fg="white", bg="#0F172A").pack(anchor="w")
        tk.Label(header, text="Explore BFS, Uniform Cost Search and A* on grids and a schematic Connaught Place network",
                 font=("Segoe UI", 9), fg="#CBD5E1", bg="#0F172A").pack(anchor="w", pady=(3, 0))

        controls = ttk.Frame(self.root, padding=(14, 12))
        controls.pack(fill="x")
        ttk.Label(controls, text="Map mode").grid(row=0, column=0, padx=(0, 6), sticky="w")
        mode_box = ttk.Combobox(controls, textvariable=self.mode, values=("2D Grid", "Connaught Place"),
                                state="readonly", width=18)
        mode_box.grid(row=0, column=1, padx=(0, 14), sticky="w")
        mode_box.bind("<<ComboboxSelected>>", lambda _e: self._change_mode())

        ttk.Label(controls, text="Algorithm").grid(row=0, column=2, padx=(0, 6), sticky="w")
        ttk.Combobox(controls, textvariable=self.algorithm, values=("BFS", "UCS", "A*"),
                     state="readonly", width=10).grid(row=0, column=3, padx=(0, 14), sticky="w")

        self.grid_tool_label = ttk.Label(controls, text="Grid tool")
        self.grid_tool_label.grid(row=0, column=4, padx=(0, 6), sticky="w")
        self.grid_tool_box = ttk.Combobox(controls, textvariable=self.grid_tool,
                    values=("Obstacle", "Set start", "Set destination", "Erase obstacle"),
                    state="readonly", width=17)
        self.grid_tool_box.grid(row=0, column=5, padx=(0, 14), sticky="w")
        self.graph_tool_box = ttk.Combobox(controls, textvariable=self.graph_tool,
                    values=("Select start", "Select destination"),
                    state="readonly", width=17)

        ttk.Button(controls, text="Find Route", command=self.run_search).grid(row=0, column=6, padx=3)
        ttk.Button(controls, text="Clear Search", command=self.clear_search).grid(row=0, column=7, padx=3)
        ttk.Button(controls, text="Reset Map", command=self.reset_map).grid(row=0, column=8, padx=3)
        ttk.Button(controls, text="Route History", command=self.show_route_history).grid(row=0, column=9, padx=3)

        view_controls = ttk.Frame(self.root, padding=(14, 0, 14, 8))
        view_controls.pack(fill="x")
        ttk.Label(view_controls, text="Grid cell size").pack(side="left")
        self.cell_size_box = ttk.Combobox(
            view_controls, textvariable=self.cell_size_var,
            values=(18, 22, 26, 30, 34, 38), state="readonly", width=6)
        self.cell_size_box.pack(side="left", padx=(6, 14))
        self.cell_size_box.bind("<<ComboboxSelected>>", lambda _e: self._change_cell_size())
        ttk.Label(view_controls, text="Map zoom").pack(side="left")
        self.zoom_scale = ttk.Scale(view_controls, from_=60, to=150, orient="horizontal",
                                    command=self._on_zoom_changed, length=150)
        self.zoom_scale.set(100)
        self.zoom_scale.pack(side="left", padx=6)
        self.zoom_label = ttk.Label(view_controls, text="100%")
        self.zoom_label.pack(side="left", padx=(0, 12))
        ttk.Button(view_controls, text="Fit Map", command=self._fit_map).pack(side="left", padx=(0, 14))
        ttk.Label(view_controls, text="Theme").pack(side="left")
        self.theme_box = ttk.Combobox(view_controls, textvariable=self.theme,
                                      values=("Light", "Grey", "Dark"),
                                      state="readonly", width=9)
        self.theme_box.pack(side="left", padx=6)
        self.theme_box.bind("<<ComboboxSelected>>", lambda _e: self._apply_theme())

        body = ttk.Frame(self.root, padding=(14, 0, 14, 8))
        body.pack(fill="both", expand=True)
        self.body = body
        self.canvas = tk.Canvas(body, bg="white", highlightthickness=1, highlightbackground="#CBD5E1")
        self.canvas.pack(side="left", fill="both", expand=True)
        side = ttk.Frame(body, width=225, padding=(14, 10))
        side.pack(side="right", fill="y")
        side.pack_propagate(False)
        ttk.Label(side, text="Search results", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        ttk.Label(side, textvariable=self.metric_text, wraplength=195, justify="left").pack(anchor="w", pady=(10, 18))
        ttk.Label(side, text="Legend", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        for color, label in [
            (self.COLORS["start"], "Start"), (self.COLORS["goal"], "Destination"),
            (self.COLORS["obstacle"], "Obstacle / blocked"), (self.COLORS["visited"], "Expanded / explored"),
            (self.COLORS["path"], "Final route"),
        ]:
            line = ttk.Frame(side)
            line.pack(fill="x", pady=3)
            tk.Label(line, bg=color, width=3, relief="solid", bd=1).pack(side="left", padx=(0, 8))
            ttk.Label(line, text=label).pack(side="left")
        ttk.Separator(side).pack(fill="x", pady=14)
        ttk.Label(side, text="How to use", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.help_label = ttk.Label(side, text="", wraplength=195, justify="left")
        self.help_label.pack(anchor="w", pady=(5, 0))

        footer = tk.Label(self.root, textvariable=self.status, anchor="w",
                          bg="#E2E8F0", fg="#334155", padx=14, pady=7)
        footer.pack(fill="x")
        self._update_help()

    def _initialize_database(self):
        """Try to connect and synchronize the graph without blocking offline use."""
        if not self.database.configured:
            self.status.set("MySQL not configured; local SQLite route history is enabled.")
            return
        try:
            db_name = self.database.test_connection()
            self.database.sync_graph(self.graph)
            self.database_ready = True
            self.status.set(f"MySQL connected to '{db_name}'. Graph locations and edges synchronized.")
        except Exception as exc:
            self.database_ready = False
            self.status.set(
                f"MySQL unavailable; local SQLite history is enabled. Details: {exc}"
            )

    def show_route_history(self):
        """Show MySQL history when connected, otherwise use local SQLite history."""
        source = "MySQL"
        try:
            if not self.database_ready:
                raise RuntimeError("MySQL is not connected.")
            rows = self.database.recent_routes()
        except Exception:
            source = "SQLite (local)"
            try:
                rows = self.local_history.recent_routes()
            except Exception as exc:
                messagebox.showerror("Route History", f"Could not load route history:\\n{exc}")
                return

        window = tk.Toplevel(self.root)
        window.title(f"Recent Route History — {source}")
        window.geometry("1050x420")
        frame = ttk.Frame(window, padding=10)
        frame.pack(fill="both", expand=True)
        columns = ("created", "mode", "algorithm", "start", "goal", "status",
                   "cost", "steps", "expanded", "ms")
        tree = ttk.Treeview(frame, columns=columns, show="headings")
        labels = {
            "created": "Created", "mode": "Mode", "algorithm": "Algorithm",
            "start": "Start", "goal": "Destination", "status": "Result",
            "cost": "Path cost", "steps": "Steps", "expanded": "Expanded", "ms": "Time (ms)"
        }
        widths = {"created": 145, "mode": 110, "algorithm": 85, "start": 115, "goal": 115,
                  "status": 80, "cost": 80, "steps": 55, "expanded": 75, "ms": 85}
        for col in columns:
            tree.heading(col, text=labels[col])
            tree.column(col, width=widths[col], anchor="w")
        yscroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        xscroll = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        for row in rows:
            cost = "—" if row["path_cost"] is None else f'{row["path_cost"]:g}'
            created_value = row["created_at"]
            created = (
                created_value.strftime("%Y-%m-%d %H:%M:%S")
                if hasattr(created_value, "strftime")
                else str(created_value or "")
            )
            tree.insert("", "end", values=(
                created, row["map_mode"], row["algorithm"], row["start_node"],
                row["goal_node"], "Found" if row["route_found"] else "No route",
                cost, row["path_steps"], row["expanded_nodes"],
                f'{row["execution_time_ms"]:.3f}'
            ))
        if not rows:
            ttk.Label(frame, text="No saved route searches yet. Run Find Route first.").grid(
                row=2, column=0, sticky="w", pady=(8, 0)
            )

    def _update_help(self):
        if self.mode.get() == "2D Grid":
            self.help_label.configure(text="Choose a grid tool, then click cells. Start and destination can be moved. Obstacle cells block movement. Moves are four-directional.")
        else:
            self.help_label.configure(text="Choose Select start or Select destination, then click a named place. Edge weights are illustrative demo costs, not surveyed distances or live travel times.")

    def _change_mode(self):
        self.cancel_animation()
        self.clear_search()
        self._update_help()
        self._draw_current_mode()

    def _draw_current_mode(self):
        self.canvas.delete("all")
        self.rects.clear()
        self.graph_items.clear()
        if self.mode.get() == "2D Grid":
            self.grid_tool_box.grid()
            self.grid_tool_label.grid()
            self.graph_tool_box.grid_remove()
            self._draw_grid()
        else:
            self.grid_tool_box.grid_remove()
            self.grid_tool_label.grid_remove()
            self.graph_tool_box.grid(row=0, column=4, columnspan=2, padx=(0, 14), sticky="w")
            self._draw_graph()

    def _effective_cell_size(self):
        """Return the actual rendered cell size after applying the zoom slider."""
        return max(8, int(int(self.cell_size_var.get()) * float(self.zoom_scale.get()) / 100))

    def _draw_grid(self):
        # Resize events call this method repeatedly. Clear previous canvas items
        # first so every redraw replaces the old grid instead of stacking cells.
        self.canvas.delete("all")
        self.rects.clear()
        size = self._effective_cell_size()
        width, height = GRID_COLS * size, GRID_ROWS * size
        palette = self._theme_colors()
        # Center the map in the visible canvas when it fits. If it is larger than
        # the viewport, start at zero so rendered and clickable coordinates agree.
        self.canvas.update_idletasks()
        view_w = max(1, self.canvas.winfo_width())
        view_h = max(1, self.canvas.winfo_height())
        origin_x = max(0, (view_w - width) // 2)
        origin_y = max(0, (view_h - height) // 2)
        self.canvas.configure(
            bg=palette["canvas"],
            scrollregion=(0, 0, max(view_w, width + origin_x), max(view_h, height + origin_y))
        )
        self.grid_origin = (origin_x, origin_y)
        for r in range(GRID_ROWS):
            for c in range(GRID_COLS):
                cell = (r, c)
                x1, y1 = origin_x + c * size, origin_y + r * size
                color = self._grid_cell_color(cell)
                self.rects[cell] = self.canvas.create_rectangle(
                    x1, y1, x1 + size, y1 + size,
                    fill=color, outline=palette["grid"], width=1)
        self.canvas.bind("<Button-1>", self._on_grid_click)

    def _grid_cell_color(self, cell):
        if cell == self.grid_start: return self.COLORS["start"]
        if cell == self.grid_goal: return self.COLORS["goal"]
        if cell in self.grid_model.obstacles: return self.COLORS["obstacle"]
        return self.cell_states.get(cell, self._theme_colors()["canvas_cell"])

    def _draw_graph(self):
        # Redraw from a clean canvas and scale the graph to the available viewport.
        self.canvas.delete("all")
        self.graph_items.clear()
        palette = self._theme_colors()
        self.canvas.configure(bg=palette["canvas"])
        self.canvas.update_idletasks()
        base_w, base_h = 720, 755
        view_w = max(1, self.canvas.winfo_width())
        view_h = max(1, self.canvas.winfo_height())
        fit_scale = min(view_w / base_w, view_h / base_h, 1.0)
        scale = fit_scale * (self.zoom_scale.get() / 100 if hasattr(self, "zoom_scale") else 1.0)
        # Preserve the map's aspect ratio. Do not force a minimum scale: on a
        # small canvas that would make Fit Map overflow the visible area.
        scale = max(0.1, scale)
        self.graph_scale = scale
        self.graph_offset_x = max(0, (view_w - base_w * scale) / 2)
        self.graph_offset_y = max(0, (view_h - base_h * scale) / 2)
        self.canvas.configure(scrollregion=(0, 0, max(view_w, base_w * scale), max(view_h, base_h * scale)))
        self.canvas.bind("<Button-1>", self._on_graph_click)
        # Draw connections first so nodes appear on top.
        for a, neighbors in self.graph.adjacency.items():
            for b, cost in neighbors:
                if str(a) < str(b):
                    pa, pb = self.graph.places[a], self.graph.places[b]
                    ax, ay = self._graph_xy(pa.x, pa.y)
                    bx, by = self._graph_xy(pb.x, pb.y)
                    item = self.canvas.create_line(ax, ay, bx, by,
                                                   fill=palette["edge"], width=max(1, 2 * scale))
                    self.graph_items[("edge", a, b)] = item
                    mx, my = self._graph_xy((pa.x + pb.x) / 2, (pa.y + pb.y) / 2 - 8)
                    self.canvas.create_text(mx, my,
                                            text=str(int(cost) if cost.is_integer() else cost),
                                            fill=palette["text_muted"], font=("Segoe UI", max(6, int(7 * scale))))
        for node, place in self.graph.places.items():
            px, py = self._graph_xy(place.x, place.y)
            radius = max(6, 10 * scale)
            # Only the currently selected endpoints receive start/goal colors.
            # Previous defaults (Central Park and Block P) must return to the
            # normal place color when the user selects different endpoints.
            if node == self.graph_start:
                fill = self.COLORS["start"]
            elif node == self.graph_goal:
                fill = self.COLORS["goal"]
            else:
                fill = palette["place"]
            item = self.canvas.create_oval(px-radius, py-radius, px+radius, py+radius,
                                           fill=fill, outline="#334155", width=max(1, 2 * scale))
            self.graph_items[("node", node)] = item
            self.canvas.create_text(px, py + 25 * scale, text=place.name,
                                    fill=palette["text"], font=("Segoe UI", max(7, int(8 * scale))), width=150 * scale)
        title_x, title_y = self._graph_xy(360, 18)
        self.canvas.create_text(title_x, title_y, text="Connaught Place — schematic weighted graph",
                                fill=palette["text_muted"], font=("Segoe UI", max(7, int(9 * scale)), "italic"))

    def _graph_xy(self, x, y):
        scale = getattr(self, "graph_scale", 1.0)
        ox = getattr(self, "graph_offset_x", 0)
        oy = getattr(self, "graph_offset_y", 0)
        return ox + x * scale, oy + y * scale

    def _change_cell_size(self):
        self.clear_search()
        self._draw_current_mode()

    def _on_zoom_changed(self, value):
        # ttk.Scale may invoke its callback during initialization, before the label exists.
        if hasattr(self, "zoom_label"):
            self.zoom_label.configure(text=f"{int(float(value))}%")
        if self.mode.get() == "Connaught Place":
            self._draw_graph()
        else:
            self._draw_grid()

    def _theme_colors(self):
        theme = self.theme.get()
        if theme == "Dark":
            return {"root": "#111827", "panel": "#1F2937", "canvas": "#111827",
                    "canvas_cell": "#1F2937", "grid": "#4B5563", "edge": "#6B7280",
                    "place": "#64748B", "text": "#F9FAFB", "text_muted": "#D1D5DB",
                    "footer": "#1F2937", "footer_text": "#F9FAFB"}
        if theme == "Grey":
            return {"root": "#D1D5DB", "panel": "#E5E7EB", "canvas": "#E5E7EB",
                    "canvas_cell": "#F3F4F6", "grid": "#9CA3AF", "edge": "#9CA3AF",
                    "place": "#9CA3AF", "text": "#1F2937", "text_muted": "#4B5563",
                    "footer": "#D1D5DB", "footer_text": "#1F2937"}
        return {"root": "#F1F5F9", "panel": "#FFFFFF", "canvas": "#FFFFFF",
                "canvas_cell": "#F8FAFC", "grid": "#CBD5E1", "edge": "#94A3B8",
                "place": "#DCE6F1", "text": "#0F172A", "text_muted": "#64748B",
                "footer": "#E2E8F0", "footer_text": "#334155"}

    def _apply_theme(self):
        palette = self._theme_colors()
        self.root.configure(bg=palette["root"])
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", background=palette["panel"], foreground=palette["text"])
        style.configure("TFrame", background=palette["panel"])
        style.configure("TLabel", background=palette["panel"], foreground=palette["text"])
        style.configure("TButton", background=palette["panel"], foreground=palette["text"])
        style.configure("TCombobox", fieldbackground=palette["panel"], foreground=palette["text"])
        style.configure("TSeparator", background=palette["grid"])
        # Header and footer have their own styling; update the footer label and status area.
        for child in self.root.winfo_children():
            if isinstance(child, tk.Frame) and child.winfo_children():
                first = child.winfo_children()[0]
                if isinstance(first, tk.Label) and first.cget("text") == "Smart Route Pathfinding Visualizer":
                    child.configure(bg="#0F172A")
                    for label in child.winfo_children():
                        label.configure(bg="#0F172A", fg="white" if label == first else "#CBD5E1")
            if isinstance(child, tk.Label) and str(child.cget("textvariable")) == str(self.status):
                child.configure(bg=palette["footer"], fg=palette["footer_text"])
        if hasattr(self, "canvas"):
            if self.mode.get() == "2D Grid":
                self._draw_grid()
            else:
                self._draw_graph()

    def _fit_map(self):
        """Fit the active map to the current canvas viewport as closely as possible."""
        self.canvas.update_idletasks()
        view_w = max(1, self.canvas.winfo_width() - 24)
        view_h = max(1, self.canvas.winfo_height() - 24)

        if self.mode.get() == "Connaught Place":
            # Graph drawing computes a base fit scale and then applies this
            # percentage. 100% therefore means the whole graph fits the view.
            self.zoom_scale.set(100)
            self.zoom_label.configure(text="100%")
            self._draw_graph()
            self.status.set("Fit Map: Connaught Place graph fitted to the visible canvas.")
            return

        # For the grid, choose the largest zoom that keeps all rows and columns
        # visible. The slider's supported range is 60–150%, so clamp to it.
        base_cell = int(self.cell_size_var.get())
        fit_percent = min(
            150.0,
            (view_w / max(1, GRID_COLS * base_cell)) * 100,
            (view_h / max(1, GRID_ROWS * base_cell)) * 100,
        )
        fit_percent = max(60.0, fit_percent)
        self.zoom_scale.set(fit_percent)
        self.zoom_label.configure(text=f"{int(fit_percent)}%")
        self._draw_grid()
        size = self._effective_cell_size()
        if GRID_COLS * size > view_w or GRID_ROWS * size > view_h:
            self.status.set("Fit Map: grid set to the smallest supported zoom; enlarge the window or reduce cell size to show the whole grid.")
        else:
            self.status.set("Fit Map: entire 2D grid fitted to the visible canvas.")

    def _on_window_resize(self, event):
        if event.widget is not self.root:
            return
        if getattr(self, "_resize_job", None) is not None:
            try:
                self.root.after_cancel(self._resize_job)
            except tk.TclError:
                pass
        self._resize_job = self.root.after(120, self._redraw_after_resize)

    def _redraw_after_resize(self):
        self._resize_job = None
        if not self.root.winfo_exists():
            return
        if self.mode.get() == "2D Grid":
            self._draw_grid()
        else:
            self._draw_graph()

    def _on_grid_click(self, event):
        if self.animation_job is not None:
            return
        size = self._effective_cell_size()
        origin_x, origin_y = getattr(self, "grid_origin", (0, 0))
        # Convert screen-relative pointer coordinates to canvas coordinates so
        # cell selection remains correct if the canvas is ever scrolled.
        pointer_x = self.canvas.canvasx(event.x)
        pointer_y = self.canvas.canvasy(event.y)
        col, row = int((pointer_x - origin_x) // size), int((pointer_y - origin_y) // size)
        cell = (row, col)
        if not self.grid_model.in_bounds(cell):
            return
        tool = self.grid_tool.get()
        if tool == "Set start":
            if cell != self.grid_goal and cell not in self.grid_model.obstacles:
                self.grid_start = cell
        elif tool == "Set destination":
            if cell != self.grid_start and cell not in self.grid_model.obstacles:
                self.grid_goal = cell
        elif tool == "Obstacle":
            self.grid_model.toggle_obstacle(cell, protected=(self.grid_start, self.grid_goal))
        elif tool == "Erase obstacle":
            self.grid_model.obstacles.discard(cell)
        self.clear_search()
        self._refresh_grid()

    def _on_graph_click(self, event):
        if self.animation_job is not None:
            return
        pointer_x = self.canvas.canvasx(event.x)
        pointer_y = self.canvas.canvasy(event.y)
        for node, place in self.graph.places.items():
            px, py = self._graph_xy(place.x, place.y)
            radius = max(8, 18 * getattr(self, "graph_scale", 1.0))
            if (pointer_x-px)**2 + (pointer_y-py)**2 <= radius**2:
                if self.graph_tool.get() == "Select start":
                    if node != self.graph_goal:
                        self.graph_start = node
                else:
                    if node != self.graph_start:
                        self.graph_goal = node
                self.clear_search()
                self._draw_graph()
                return

    def _refresh_grid(self):
        for cell, item in self.rects.items():
            self.canvas.itemconfig(item, fill=self._grid_cell_color(cell))

    def run_search(self):
        self.cancel_animation()
        self.clear_search()
        try:
            if self.mode.get() == "2D Grid":
                if self.grid_start in self.grid_model.obstacles or self.grid_goal in self.grid_model.obstacles:
                    raise ValueError("Start and destination must be walkable.")
                neighbors = self.grid_model.neighbors
                start, goal = self.grid_start, self.grid_goal
                heuristic = None
            else:
                neighbors = self.graph.neighbors
                start, goal = self.graph_start, self.graph_goal
                # Weighted graph has arbitrary edge costs; zero heuristic keeps A* admissible.
                heuristic = (lambda _a, _b: 0.0)
            result = self.service.run(self.algorithm.get(), start, goal, neighbors, heuristic)
            self._show_result(result)
            if self.database_ready:
                try:
                    self.database.save_route(self.mode.get(), self.algorithm.get(), start, goal, result)
                    self.status.set(self.status.get() + " Saved to MySQL.")
                except Exception as db_exc:
                    try:
                        self.local_history.save_route(
                            self.mode.get(), self.algorithm.get(), start, goal, result
                        )
                        self.status.set(
                            self.status.get() + f" MySQL save failed; saved locally in SQLite. ({db_exc})"
                        )
                    except Exception as local_exc:
                        self.status.set(
                            self.status.get() + f" Database save failed: MySQL: {db_exc}; SQLite: {local_exc}"
                        )
            else:
                try:
                    self.local_history.save_route(
                        self.mode.get(), self.algorithm.get(), start, goal, result
                    )
                    self.status.set(self.status.get() + " Saved to local SQLite history.")
                except Exception as local_exc:
                    self.status.set(self.status.get() + f" Local history save failed: {local_exc}")
        except Exception as exc:
            messagebox.showerror("Route search error", str(exc))

    def _show_result(self, result):
        self.status.set(f"{result.algorithm} completed: {'route found' if result.found else 'no route exists'}.")
        cost = "—" if result.cost is None else f"{result.cost:g}"
        self.metric_text.set(
            f"Algorithm: {result.algorithm}\n"
            f"Status: {'Route found' if result.found else 'No route'}\n"
            f"Path cost: {cost}\n"
            f"Path steps: {max(0, len(result.path)-1) if result.path else 0}\n"
            f"Expanded nodes: {result.expanded_count}\n"
            f"Discovered nodes: {result.discovered_count}\n"
            f"Execution time: {result.elapsed_ms:.3f} ms"
        )
        self._animate_result(result)

    def _animate_result(self, result):
        token = self.run_token
        if self.mode.get() == "2D Grid":
            expanded = [n for n in result.expanded_nodes if n not in (self.grid_start, self.grid_goal)]
            path = [n for n in result.path if n not in (self.grid_start, self.grid_goal)]
            sequence = [(n, self.COLORS["visited"]) for n in expanded] + [(n, self.COLORS["path"]) for n in path]
            def apply(index=0):
                if token != self.run_token or index >= len(sequence):
                    self.animation_job = None
                    return
                cell, color = sequence[index]
                self.cell_states[cell] = color
                item = self.rects.get(cell)
                if item:
                    self.canvas.itemconfig(item, fill=color)
                self.animation_job = self.root.after(ANIMATION_DELAY_MS, lambda: apply(index + 1))
            apply()
        else:
            # Color the actual route edges after briefly highlighting expanded nodes.
            for node in result.path:
                item = self.graph_items.get(("node", node))
                if item and node not in (self.graph_start, self.graph_goal):
                    self.canvas.itemconfig(item, fill=self.COLORS["path"])
            for a, b in zip(result.path, result.path[1:]):
                edge_key = ("edge", a, b) if ("edge", a, b) in self.graph_items else ("edge", b, a)
                item = self.graph_items.get(edge_key)
                if item:
                    self.canvas.itemconfig(item, fill=self.COLORS["route_edge"], width=5)

    def clear_search(self):
        self.cancel_animation()
        self.cell_states.clear()
        if self.mode.get() == "2D Grid":
            self._refresh_grid()
        else:
            self._draw_graph()
        self.metric_text.set("No search run yet.")
        self.status.set("Search cleared. Map and endpoints are unchanged.")

    def cancel_animation(self):
        self.run_token += 1
        if self.animation_job is not None:
            try:
                self.root.after_cancel(self.animation_job)
            except tk.TclError:
                pass
            self.animation_job = None

    def reset_map(self):
        self.cancel_animation()
        if self.mode.get() == "2D Grid":
            self.grid_model.clear_obstacles()
            self.grid_start, self.grid_goal = (0, 0), (GRID_ROWS-1, GRID_COLS-1)
            self.cell_states.clear()
            self._refresh_grid()
        else:
            self.graph_start, self.graph_goal = "central_park", "block_p"
            self._draw_graph()
        self.metric_text.set("No search run yet.")
        self.status.set("Map reset to its default state.")


if __name__ == "__main__":
    root = tk.Tk()
    SmartRouteFinderApp(root)
    root.mainloop()
