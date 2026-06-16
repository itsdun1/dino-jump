"""LLM-backed decider (OpenAI). Small/mini model is sufficient — basic geometry."""
from __future__ import annotations

import json

from ..models import Decision, State
from .base import Decider

SYSTEM_PROMPT = (
    "You control a dinosaur at x=0. Obstacles move toward it 1 unit per tick. Each has a "
    "leading-edge position `x` (ticks until it reaches the dino) and a `width`; it sits over "
    "the dino (x=0) for `width` consecutive ticks. A jump makes the dino airborne for "
    "`duration` ticks then auto-lands. You are safe from an obstacle ONLY while airborne, and "
    "you may only jump when grounded.\n"
    "FOLLOW THIS RULE EXACTLY for the nearest un-passed obstacle (the one with the smallest x):\n"
    "1. If its x <= 2  -> JUMP with duration = min(x + width, jump_max_ticks).\n"
    "2. If its x  > 2  -> DO NOT jump (jump=false); jumping now would land before it arrives "
    "and you'd be hit.\n"
    "Jumping when x is 1 or 2 (slightly early) and holding for x+width ticks keeps you airborne "
    "from now until the obstacle has fully passed, so you land on clear ground — this also "
    "absorbs reaction lag. Do NOT do tiny early hops at x=3+.\n"
    'Respond ONLY with compact JSON: {"jump": <true|false>, "duration": <int 1..jump_max_ticks>, "reason": "<short>"}.'
)


class LLMDecider(Decider):
    name = "llm"

    # Only consult the LLM when the nearest obstacle is within this many ticks.
    # Farther than this we answer "don't jump" instantly (no API call), so the
    # agent stays in lockstep with the live game instead of burning ~1s per tick
    # on obstacles that are nowhere near — that lag is what makes it land late.
    DECISION_WINDOW = 2

    def __init__(self, model: str, client=None, api_key: str | None = None):
        self.model = model
        if client is not None:
            self.client = client
        else:
            from openai import OpenAI

            self.client = OpenAI(api_key=api_key)

    @staticmethod
    def _nearest(state: State):
        upcoming = [o for o in state.obstacles if not o.passed and o.x >= 0]
        return min(upcoming, key=lambda o: o.x) if upcoming else None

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
        # Cheap pre-filter: no LLM call unless an obstacle is in the decision window.
        nearest = self._nearest(state)
        if nearest is None or nearest.x > self.DECISION_WINDOW:
            x = nearest.x if nearest else None
            return Decision(jump=False, reason=f"no obstacle in window (nearest x={x})")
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
