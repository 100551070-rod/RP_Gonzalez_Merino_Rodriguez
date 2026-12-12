"""Canvas drawing routines for Welcome (phase1), Game (phase2), and Final (phase3)."""

from __future__ import annotations

import tkinter as tk
from typing import List, Tuple

from robot_info.sprites import Alien, Bullet, GameConfig, PlayerShip, SpriteManager


class GameRenderer:
    """Renders all game visuals onto a Tkinter canvas."""

    def __init__(self, canvas: tk.Canvas) -> None:
        self.canvas = canvas

    def _clear_and_draw_stars(self, stars: List[Tuple[int, int, int]]) -> None:
        self.canvas.delete("all")
        self.canvas.configure(background=GameConfig.BACKGROUND_COLOR)
        for x, y, size in stars:
            self.canvas.create_oval(
                x, y, x + size, y + size, fill="#777eaa", outline=""
            )

    def draw_button(
        self, x1: int, y1: int, x2: int, y2: int, label: str
    ) -> None:
        """Draw a styled interactive rectangle button centered with text."""
        self.canvas.create_rectangle(
            x1, y1, x2, y2, fill="#7138df", outline="#a78bfa", width=2
        )
        self.canvas.create_text(
            (x1 + x2) / 2,
            (y1 + y2) / 2,
            text=label,
            fill="white",
            font=("Segoe UI", 13, "bold"),
        )

    def draw_welcome_screen(
        self,
        stars: List[Tuple[int, int, int]],
        player_name: str,
        info_received: bool,
        difficulty: str,
        color_id: int,
    ) -> None:
        """Render Phase 1 (Welcome) screen."""
        self._clear_and_draw_stars(stars)
        cx = GameConfig.WIDTH / 2
        _, _, color_label = SpriteManager.player_palette(color_id)

        self.canvas.create_text(
            cx,
            170,
            text="SPACE INVADERS",
            fill="#c4b5fd",
            font=("Segoe UI", 38, "bold"),
        )

        if info_received:
            self.canvas.create_text(
                cx,
                238,
                text=f"Welcome, {player_name}!",
                fill="#f8fafc",
                font=("Segoe UI", 22, "bold"),
            )
            self.canvas.create_text(
                cx,
                282,
                text=f"Difficulty: {difficulty.upper()}   •   Ship Color: {color_label}",
                fill="#34d399",
                font=("Segoe UI", 13, "bold"),
            )
            self.canvas.create_text(
                cx,
                326,
                text="Move: ← → (control_node)   •   Shoot: SPACE",
                fill="#aab0ca",
                font=("Segoe UI", 12),
            )
            x1, y1, x2, y2 = GameConfig.WELCOME_BTN_BOUNDS
            self.draw_button(x1, y1, x2, y2, "START GAME")
            self.canvas.create_text(
                cx,
                472,
                text="Click START GAME or press SPACE   (Set /difficulty during Phase 1)",
                fill="#858ba9",
                font=("Segoe UI", 11),
            )
        else:
            self.canvas.create_text(
                cx,
                250,
                text="Waiting for player information...",
                fill="#fbbf24",
                font=("Segoe UI", 18, "bold"),
            )
            self.canvas.create_text(
                cx,
                292,
                text=f"Difficulty: {difficulty.upper()}   •   Ship Color: {color_label}",
                fill="#34d399",
                font=("Segoe UI", 12, "bold"),
            )
            self.canvas.create_text(
                cx,
                332,
                text="Enter your details in info_user_node (/user_information)",
                fill="#aab0ca",
                font=("Segoe UI", 12),
            )

    def _draw_alien(self, alien: Alien) -> None:
        color = SpriteManager.alien_color(alien.row)
        x, y = alien.x, alien.y
        w = GameConfig.ALIEN_WIDTH
        self.canvas.create_rectangle(x + 5, y, x + w - 5, y + 5, fill=color, outline="")
        self.canvas.create_rectangle(x, y + 5, x + w, y + 16, fill=color, outline="")
        self.canvas.create_rectangle(x + 4, y + 16, x + 9, y + 21, fill=color, outline="")
        self.canvas.create_rectangle(
            x + w - 9, y + 16, x + w - 4, y + 21, fill=color, outline=""
        )
        self.canvas.create_rectangle(
            x + 7, y + 8, x + 11, y + 12, fill=GameConfig.BACKGROUND_COLOR, outline=""
        )
        self.canvas.create_rectangle(
            x + w - 11,
            y + 8,
            x + w - 7,
            y + 12,
            fill=GameConfig.BACKGROUND_COLOR,
            outline="",
        )

    def _draw_player(self, player: PlayerShip, color_id: int) -> None:
        body_color, turret_color, _ = SpriteManager.player_palette(color_id)
        left = player.x - player.width / 2
        self.canvas.create_rectangle(
            left + 7,
            player.y + 8,
            left + player.width - 7,
            player.y + player.height,
            fill=body_color,
            outline="",
        )
        self.canvas.create_rectangle(
            player.x - 5,
            player.y,
            player.x + 5,
            player.y + 12,
            fill=turret_color,
            outline="",
        )

    def draw_game_screen(
        self,
        stars: List[Tuple[int, int, int]],
        player: PlayerShip,
        aliens: List[Alien],
        player_bullets: List[Bullet],
        alien_bullets: List[Bullet],
        score: int,
        wave: int,
        player_name: str,
        difficulty: str,
        color_id: int,
    ) -> None:
        """Render Phase 2 (Game) screen with HUD, aliens, ship, and bullets."""
        self._clear_and_draw_stars(stars)

        self.canvas.create_text(
            22,
            20,
            anchor="w",
            text=f"SCORE  {score}",
            fill="#eeeaff",
            font=("Segoe UI", 14, "bold"),
        )
        self.canvas.create_text(
            GameConfig.WIDTH / 2,
            20,
            text=f"PLAYER: {player_name}   [{difficulty.upper()}]",
            fill="#aab0ca",
            font=("Segoe UI", 12, "bold"),
        )
        self.canvas.create_text(
            GameConfig.WIDTH - 22,
            20,
            anchor="e",
            text=f"WAVE  {wave}",
            fill="#c4b5fd",
            font=("Segoe UI", 14, "bold"),
        )

        for alien in aliens:
            self._draw_alien(alien)

        self._draw_player(player, color_id)

        for bullet in player_bullets:
            self.canvas.create_rectangle(
                bullet.x - 2,
                bullet.y - 8,
                bullet.x + 2,
                bullet.y + 5,
                fill="#e9d5ff",
                outline="",
            )
        for bullet in alien_bullets:
            self.canvas.create_rectangle(
                bullet.x - 3,
                bullet.y - 7,
                bullet.x + 3,
                bullet.y + 7,
                fill="#fb7185",
                outline="",
            )

        self.canvas.create_text(
            GameConfig.WIDTH / 2,
            GameConfig.HEIGHT - 12,
            text="MOVE: ← →     SHOOT: SPACE",
            fill="#858ba9",
            font=("Segoe UI", 10),
        )

    def draw_final_screen(
        self,
        stars: List[Tuple[int, int, int]],
        score: int,
        percentage: int,
        wave: int,
        player_name: str,
        username: str,
        age: int,
    ) -> None:
        """Render Phase 3 (Final) screen with final score and percentage."""
        self._clear_and_draw_stars(stars)
        cx = GameConfig.WIDTH / 2

        self.canvas.create_text(
            cx,
            175,
            text="GAME OVER",
            fill="#fb7185",
            font=("Segoe UI", 36, "bold"),
        )
        self.canvas.create_text(
            cx,
            242,
            text=f"Final Score: {score}  ({percentage}%)",
            fill="#f8fafc",
            font=("Segoe UI", 24, "bold"),
        )
        self.canvas.create_text(
            cx,
            290,
            text=f"Player: {player_name} (@{username}) · Age: {age}",
            fill="#aab0ca",
            font=("Segoe UI", 13),
        )
        self.canvas.create_text(
            cx,
            328,
            text=f"Wave Reached: {wave}   •   /user_score & /result_information ready",
            fill="#c4b5fd",
            font=("Segoe UI", 12),
        )

        x1, y1, x2, y2 = GameConfig.FINAL_EXIT_BTN_BOUNDS
        self.draw_button(x1, y1, x2, y2, "CLOSE")
        self.canvas.create_text(
            cx,
            468,
            text="Check result_game_node terminal for the percentage score",
            fill="#858ba9",
            font=("Segoe UI", 11),
        )
