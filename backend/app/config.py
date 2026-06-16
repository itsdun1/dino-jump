"""Application configuration.

All tunables are env-overridable (case-insensitive), e.g. `REFRESH_INTERVAL_SECONDS=0.5`.
Values can also be placed in a `.env` file next to where the server is launched.
"""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- game tick / "refresh rate" ---
    refresh_interval_seconds: float = 0.25  # per-game overridable in POST /game

    # --- jump ---
    # The dino stays airborne long enough to clear the widest obstacle PLUS this
    # margin, so landing happens a little after the obstacle has passed (a width-W
    # obstacle sits under the dino for W ticks; airborne = W + ceil(margin/refresh)
    # ticks gives timing slack instead of a knife-edge landing).
    jump_margin_seconds: float = 0.2

    # --- obstacles ---
    obstacle_count: int = 15
    max_obstacle_width: int = 3
    # Empty units between consecutive obstacles. A larger minimum guarantees the
    # dino has time to land and react before the next obstacle arrives.
    min_gap: int = 4
    max_gap: int = 7
    initial_spawn_x: int = 10  # x of the first obstacle

    # --- scoring ---
    obstacle_bonus: int = 10  # score added per obstacle cleared

    # --- storage backend (memory now; redis is future, same repository interface) ---
    store_backend: str = "memory"  # "memory" | "redis"
    redis_url: str | None = None

    # --- frontend served separately -> allow cross-origin calls + SSE ---
    cors_origins: list[str] = ["*"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
