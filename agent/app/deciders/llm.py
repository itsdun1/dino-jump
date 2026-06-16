"""LLM-backed decider (OpenAI). Small/mini model is sufficient — basic geometry."""
from __future__ import annotations

import json

from ..models import Decision, State
from .base import Decider

SYSTEM_PROMPT = (
    "You control a dinosaur that can JUMP to clear obstacles. The dino is at x=0. "
    "Obstacles move toward it 1 unit/tick and you must be airborne while an obstacle "
    "overlaps x=0. A jump stays airborne for `duration` ticks then auto-lands; pick "
    "duration roughly equal to the obstacle width so you land right after it passes. "
    "Jump when the nearest obstacle's leading edge is about to reach the dino. "
    'Respond ONLY with JSON: {"jump": <true|false>, "duration": <int 1..max>, "reason": "<short>"}.'
)


class LLMDecider(Decider):
    name = "llm"

    def __init__(self, model: str, client=None, api_key: str | None = None):
        self.model = model
        if client is not None:
            self.client = client
        else:
            from openai import OpenAI

            self.client = OpenAI(api_key=api_key)

    def _user_prompt(self, state: State) -> str:
        upcoming = [o for o in state.obstacles if not o.passed and o.x >= 0][:3]
        obs = [{"x": o.x, "width": o.width} for o in upcoming]
        return json.dumps({
            "grounded": state.grounded,
            "jump_max_ticks": state.jump_max_ticks,
            "upcoming_obstacles": obs,
        })

    def _clamp_duration(self, value, state: State) -> int:
        try:
            d = int(value)
        except (TypeError, ValueError):
            d = state.jump_max_ticks
        return max(1, min(d, state.jump_max_ticks))

    def decide(self, state: State) -> Decision:
        if not state.grounded:
            return Decision(jump=False, reason="airborne")
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": self._user_prompt(state)},
            ],
            temperature=0,
        )
        content = resp.choices[0].message.content or "{}"
        try:
            parsed = json.loads(content)
            jump = bool(parsed.get("jump", False))
            duration = self._clamp_duration(parsed.get("duration"), state) if jump else None
            return Decision(jump=jump, duration=duration, reason=str(parsed.get("reason", "llm")))
        except (json.JSONDecodeError, TypeError):
            jump = "true" in content.lower()
            return Decision(jump=jump,
                            duration=state.jump_max_ticks if jump else None,
                            reason="unparsed llm output")
