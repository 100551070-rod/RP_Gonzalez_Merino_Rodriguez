"""Window and Tkinter canvas management for the game."""

from __future__ import annotations

import tkinter as tk
from typing import Callable, Optional

from robot_info.sprites import GameConfig


class GameDisplay:
    """Encapsulates the Tkinter root window, canvas, and lifecycle state."""

    def __init__(
        self,
        width: int = GameConfig.WIDTH,
        height: int = GameConfig.HEIGHT,
        title: str = "Space Invaders - ROS1 + ROS2",
    ) -> None:
        self.width = width
        self.height = height
        self._closed = False
        self._click_handler: Optional[Callable[[int, int], None]] = None

        self.root = tk.Tk()
        self.root.title(title)
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.canvas = tk.Canvas(
            self.root,
            width=self.width,
            height=self.height,
            background=GameConfig.BACKGROUND_COLOR,
            highlightthickness=0,
        )
        self.canvas.pack()
        self.canvas.focus_set()
        self.canvas.bind("<Button-1>", self._handle_click)

    def set_click_handler(self, handler: Callable[[int, int], None]) -> None:
        """Register a callback invoked with (x, y) on canvas left-click."""
        self._click_handler = handler

    def _handle_click(self, event: tk.Event) -> None:
        if self._click_handler is not None:
            self._click_handler(int(event.x), int(event.y))

    def is_open(self) -> bool:
        """Return True while the display window remains open."""
        return not self._closed

    def update(self) -> None:
        """Process pending Tkinter events and redraw without blocking."""
        if self._closed:
            return
        try:
            self.root.update_idletasks()
            self.root.update()
        except tk.TclError:
            self._closed = True

    def close(self) -> None:
        """Safely close and destroy the Tkinter window."""
        if self._closed:
            return
        self._closed = True
        try:
            self.root.destroy()
        except tk.TclError:
            pass
