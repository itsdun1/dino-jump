"""Decider factory: pick the brain from settings."""
from __future__ import annotations

from ..config import AgentSettings
from .base import Decider
from .llm import LLMDecider
from .rule_based import RuleBasedDecider


def get_decider(settings: AgentSettings) -> Decider:
    if settings.decider == "llm":
        return LLMDecider(model=settings.llm_model, api_key=settings.openai_api_key)
    return RuleBasedDecider(jump_trigger_x=settings.jump_trigger_x)
