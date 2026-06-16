"""Domain models for the dinosaur game.

Plain dataclasses with no framework dependencies so the game logic stays
independent of FastAPI and of the storage backend.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class GameStatus(str, Enum):
    PLAYING = "playing"
    GAME_OVER = "game_over"
    WON = "won"


@dataclass
class Dinosaur:
    """Fixed at x=0. y=0 on the ground, y=1 while airborne. Size 1x1."""

    x: int = 0
    y: int = 0


@dataclass
class Obstacle:
    """Moves right->left. Height is always 1; width varies 1..3."""

    id: int
    x: int  # left edge
    width: int
    y: int = 0
    height: int = 1
    passed: bool = False


@dataclass
class Game:
    id: str
    obstacles: list[Obstacle]
    dinosaur: Dinosaur = field(default_factory=Dinosaur)
    status: GameStatus = GameStatus.PLAYING
    clock: int = 0
    score: int = 0
    obstacles_passed: int = 0

    # --- variable-duration jump state ---
    # A jump keeps the dino airborne WHILE the key is held (or for an explicit
    # `jump_cap` ticks for agents), up to `jump_max_ticks`. Releasing early lands
    # the dino sooner -> short tap = quick down, long hold = clears wide obstacles.
    jumping: bool = False
    air_used: int = 0          # airborne ticks consumed in the current jump
    jump_held: bool = False    # key currently held (extend) / agent jump active
    jump_cap: int | None = None  # explicit tick cap for agent `duration` jumps

    # per-game config snapshot (so a game keeps its rules even if settings change)
    refresh_interval: float = 1.0
    jump_max_ticks: int = 4    # hard cap on airborne ticks per jump
    obstacle_bonus: int = 10
    obstacle_count: int = 15

    @property
    def is_jumping(self) -> bool:
        return self.jumping
