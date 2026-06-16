"""Agent configuration — all env-overridable via .env / environment."""
from __future__ import annotations

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AgentSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    backend_url: str = "http://localhost:8000"
    decider: str = "rule"  # "rule" | "llm"

    openai_api_key: str | None = None
    llm_model: str = "gpt-4o-mini"

    jump_trigger_x: int = 1  # jump when nearest unpassed obstacle x <= this

    fixed: bool = False
    seed: int | None = None
    refresh_interval: float | None = None

    log_path: str = "logs/moves.jsonl"

    # Treat empty env values (e.g. `SEED=` left blank in .env) as "unset".
    @field_validator("seed", "refresh_interval", "openai_api_key", mode="before")
    @classmethod
    def _empty_str_to_none(cls, v):
        if isinstance(v, str) and v.strip() == "":
            return None
        return v


@lru_cache
def get_settings() -> AgentSettings:
    return AgentSettings()
