"""Data models for the agent: the State DTO it reads, and a Decision it emits."""
from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, Field


class Dinosaur(BaseModel):
    x: int = 0
    y: int = 0


class Obstacle(BaseModel):
    id: int
    x: int
    width: int
    y: int = 0
    passed: bool = False


class State(BaseModel):
    game_id: str
    status: str
    dinosaur: Dinosaur
    obstacles: list[Obstacle] = Field(default_factory=list)
    clock: int = 0
    score: int = 0
    obstacles_passed: int = 0
    is_jumping: bool = False
    jump_max_ticks: int = 4  # hard cap on airborne ticks per jump
    refresh_interval: float = 1.0

    model_config = {"extra": "ignore"}

    @classmethod
    def from_dict(cls, data: dict) -> "State":
        return cls.model_validate(data)

    @property
    def grounded(self) -> bool:
        return not self.is_jumping and self.dinosaur.y == 0

    @property
    def is_terminal(self) -> bool:
        return self.status in ("game_over", "won")


@dataclass
class Decision:
    jump: bool
    reason: str
    duration: int | None = None  # agent jump: stay airborne exactly N ticks, then auto-land
