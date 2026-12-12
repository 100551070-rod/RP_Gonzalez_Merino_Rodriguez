"""Sprite models, configuration constants, and collision helpers."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import List, Tuple


class GameConfig:
    """Central configuration values for playfield dimensions, entities, and gameplay."""

    WIDTH: int = 800
    HEIGHT: int = 600
    BACKGROUND_COLOR: str = "#090b1a"

    PLAYER_WIDTH: int = 46
    PLAYER_HEIGHT: int = 26
    PLAYER_INITIAL_Y: int = HEIGHT - 58
    PLAYER_MIN_Y: int = 70
    PLAYER_MAX_Y: int = HEIGHT - PLAYER_HEIGHT - 28
    PLAYER_MIN_X: float = PLAYER_WIDTH / 2 + 10
    PLAYER_MAX_X: float = WIDTH - PLAYER_WIDTH / 2 - 10
    PLAYER_STEP: float = 18.0
    FIRE_COOLDOWN: float = 0.24
    PLAYER_BULLET_SPEED: float = 500.0

    ALIEN_WIDTH: int = 28
    ALIEN_HEIGHT: int = 22
    ALIEN_ROWS: int = 5
    ALIEN_COLS: int = 9
    ALIEN_COLORS: Tuple[str, ...] = (
        "#fb7185",
        "#fbbf24",
        "#a78bfa",
        "#34d399",
        "#60a5fa",
    )

    STAR_COUNT: int = 75
    STAR_SEED: int = 7

    WELCOME_BTN_BOUNDS: Tuple[int, int, int, int] = (310, 380, 490, 436)
    FINAL_EXIT_BTN_BOUNDS: Tuple[int, int, int, int] = (310, 380, 490, 436)


@dataclass
class Alien:
    """Represents a single alien invader on the canvas."""

    x: float
    y: float
    row: int


@dataclass
class Bullet:
    """Represents a projectile fired by the player or an alien."""

    x: float
    y: float


@dataclass
class PlayerShip:
    """Represents the player-controlled spaceship."""

    x: float
    y: float
    width: int = GameConfig.PLAYER_WIDTH
    height: int = GameConfig.PLAYER_HEIGHT


class SpriteManager:
    """Factory and geometry helper methods for game sprites."""

    @staticmethod
    def create_stars() -> List[Tuple[int, int, int]]:
        """Generate deterministic background star positions and sizes."""
        rng = random.Random(GameConfig.STAR_SEED)
        return [
            (
                rng.randrange(GameConfig.WIDTH),
                rng.randrange(GameConfig.HEIGHT),
                rng.choice((1, 1, 2)),
            )
            for _ in range(GameConfig.STAR_COUNT)
        ]

    @staticmethod
    def create_wave() -> List[Alien]:
        """Create the standard 5x9 formation of alien invaders."""
        return [
            Alien(150.0 + column * 58.0, 90.0 + row * 42.0, row)
            for row in range(GameConfig.ALIEN_ROWS)
            for column in range(GameConfig.ALIEN_COLS)
        ]

    @staticmethod
    def alien_color(row: int) -> str:
        """Return the display color associated with an alien's row."""
        return GameConfig.ALIEN_COLORS[row % len(GameConfig.ALIEN_COLORS)]

    @staticmethod
    def overlaps(
        x1: float,
        y1: float,
        width1: float,
        height1: float,
        x2: float,
        y2: float,
        width2: float,
        height2: float,
    ) -> bool:
        """Check axis-aligned bounding-box overlap between two rectangles."""
        return (
            x1 < x2 + width2
            and x1 + width1 > x2
            and y1 < y2 + height2
            and y1 + height1 > y2
        )
