"""Request/response models for the HTTP API."""
from __future__ import annotations

from pydantic import BaseModel, Field


class CreateGameRequest(BaseModel):
    seed: int | None = None
    refresh_interval: float | None = Field(default=None, gt=0)
    fixed: bool = False


class JumpRequest(BaseModel):
    # Agents: how many ticks to stay airborne (1..jump_max_ticks). Omit for a
    # human-style "press" that stays up while held until POST /jump/release.
    duration: int | None = Field(default=None, ge=1)


class DinosaurDTO(BaseModel):
    x: int
    y: int


class ObstacleDTO(BaseModel):
    id: int
    x: int
    width: int
    y: int
    passed: bool


class StateDTO(BaseModel):
    game_id: str
    status: str
    dinosaur: DinosaurDTO
    obstacles: list[ObstacleDTO]
    clock: int
    score: int
    obstacles_passed: int
    is_jumping: bool
    jump_max_ticks: int
    refresh_interval: float


class CreateGameResponse(BaseModel):
    game_id: str
    state: StateDTO


class JumpResponse(BaseModel):
    ok: bool  # False if the jump was ignored (already airborne or game ended)
    state: StateDTO
