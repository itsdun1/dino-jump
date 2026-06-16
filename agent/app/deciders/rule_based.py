"""Deterministic decider. Wins any valid course; used as ground truth."""
from __future__ import annotations

from ..models import Decision, State
from .base import Decider


class RuleBasedDecider(Decider):
    name = "rule"

    def __init__(self, jump_trigger_x: int = 1):
        # Horizon (in ticks) at which we commit a jump. 1 = jump on the last safe
        # tick before collision; the proven-safe value for all widths 1..3.
        self.jump_trigger_x = jump_trigger_x

    def _is_threat(self, o) -> bool:
        """True if obstacle `o` would overlap the grounded dino within the horizon.

        After `jump_trigger_x` ticks its leading edge is at `o.x - jump_trigger_x`;
        it overlaps x=0 when that edge is < 1 and its right edge is still > 0.
        Including the `o.x <= 0` case is what handles "just landed, must re-jump
        immediately for a closely-following obstacle".
        """
        future_x = o.x - self.jump_trigger_x
        return future_x < 1 and future_x + o.width > 0

    def decide(self, state: State) -> Decision:
        if not state.grounded:
            return Decision(jump=False, reason="airborne")
        threats = [o for o in state.obstacles if not o.passed and self._is_threat(o)]
        if threats:
            nearest = min(threats, key=lambda o: o.x)
            # Hold until the obstacle has FULLY passed, then one extra tick so the
            # dino lands clearly behind it (not on its trailing edge). Jumping at
            # leading edge x0, the obstacle is passed at tick x0+w; landing then
            # touches down on clear ground. Clamp to the airborne cap.
            duration = max(1, nearest.x + nearest.width)
            duration = min(duration, state.jump_max_ticks)
            return Decision(
                jump=True,
                duration=duration,
                reason=f"obstacle id={nearest.id} w={nearest.width} at x={nearest.x} (hold {duration})",
            )
        upcoming = [o.x for o in state.obstacles if not o.passed]
        if not upcoming:
            return Decision(jump=False, reason="no obstacle ahead")
        return Decision(jump=False, reason=f"nearest at x={min(upcoming)}, waiting")
