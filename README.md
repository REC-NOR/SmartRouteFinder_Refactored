# Smart Route Pathfinding Visualizer

A modular Python/Tkinter desktop application for exploring BFS, Uniform Cost Search (UCS/Dijkstra), and A*.

## Features
- 2D grid mode with obstacle drawing, movable start and destination cells.
- Schematic Connaught Place graph mode with selectable named locations.
- BFS, UCS and A* search through a shared route service.
- Search metrics, animated grid exploration, zoom, themes, and Fit Map.
- Optional MySQL persistence for graph locations, graph edges, and route-search history.
- The visualizer continues to work if MySQL is unavailable; route history is then saved locally in SQLite.

## Install dependencies

Use Python 3.10+:

```bash
python -m pip install -r requirements.txt
```

## Configure the database password securely (Windows PowerShell)

The app reads these environment variables:

- `SMARTROUTE_DB_HOST` (default `localhost`)
- `SMARTROUTE_DB_PORT` (default `3306`)
- `SMARTROUTE_DB_USER` (default `route_app`)
- `SMARTROUTE_DB_PASSWORD` (required for persistence)
- `SMARTROUTE_DB_NAME` (default `smart_route_finder`)

For a single PowerShell session, set the password before launching:

```powershell
$env:SMARTROUTE_DB_PASSWORD = Read-Host "Enter the route_app MySQL password"
python main.py
```

Input is visible with `Read-Host`. For a password prompt that hides typing, use this instead:

```powershell
$secure = Read-Host "Enter the route_app MySQL password" -AsSecureString
$env:SMARTROUTE_DB_PASSWORD = [System.Net.NetworkCredential]::new("", $secure).Password
python main.py
```

This sets the variable only for that PowerShell session; close the window to clear it. Do not put the database password directly in Python source or commit it to version control.

If your SQL tables have not been created yet, execute the provided `database/schema.sql` in MySQL Workbench. This schema is intended to match the application's database service.

## Run

```bash
python main.py
```

On startup, the app attempts to connect to MySQL and synchronize the schematic Connaught Place graph into `locations` and `edges`. Use **Find Route** to run a search; when MySQL is configured and reachable, the result is saved to `route_results`. Otherwise, the result is saved to a local SQLite database at `~/.smart_route_finder/route_history.db`. Click **Route History** to view records from MySQL when connected, or from SQLite when MySQL is unavailable. Set `SMARTROUTE_SQLITE_PATH` to override the local database file location.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Important notes
- SQLite history is a fallback store only; records saved separately in SQLite are not automatically copied to MySQL, or vice versa.\n- Connaught Place mode is a schematic demonstration graph and is not geographically accurate or to scale.
- Edge weights are illustrative demo costs, not verified road distances or live travel times.
- BFS minimizes the number of edges, not necessarily total weighted cost. A* currently uses a zero heuristic on the schematic graph, equivalent to UCS, to preserve correctness.


## Local SQLite history

When MySQL is not connected, route-search results are stored in a local SQLite file. The default location is:

`~/.smart_route_finder/route_history.db`

You can choose another file location by setting `SMARTROUTE_SQLITE_PATH`. SQLite is a local fallback only. It does not synchronize or merge its records with MySQL.

The ZIP's previously built Windows executable is retained as supplied and has not been rebuilt with this addition. Run the updated source with `python main.py`, or rebuild the executable using the supplied PyInstaller specification in an environment with PyInstaller installed.
