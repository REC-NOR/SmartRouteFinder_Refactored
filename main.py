"""Entry point for Smart Route Pathfinding Visualizer."""
import tkinter as tk
from ui.main_window import SmartRouteFinderApp


def main():
    root = tk.Tk()
    SmartRouteFinderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
