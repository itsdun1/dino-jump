"""Pure-Python game simulator mirroring backend tick physics, for offline tests.

Kept intentionally identical to backend/app/services/game_service.advance_tick /
apply_jump and obstacle_generator.FIXED_LAYOUT. If the backend physics change,
update this to match.
"""
from __future__ import annotations

import math

from app.models import Decision, State


def compute_jump_max_ticks(refresh: float, max_width: int = 3, margin_seconds: float = 0.2) -> int:
    """Mirror of backend GameService: jump_max_ticks = widest obstacle + margin.

    backend defaults: refresh=0.25, margin=0.2 -> 3 + ceil(0.2/0.25)=1 -> 4 ticks.
    """
    margin_ticks = max(1, math.ceil(margin_seconds / refresh))
    return max_width + margin_ticks


# (width, gap_after) — mirrors backend obstacle_generator.FIXED_LAYOUT (gaps >= 4).
FIXED_LAYOUT = [
    (1, 5), (2, 4), (3, 6), (1, 4), (2, 5),
    (3, 4), (1, 6), (2, 4), (1, 5), (3, 5),
    (2, 6), (1, 4), (3, 5), (2, 4), (1, 6),
]


def build_fixed_obstacles(count=15, initial_x=10):
    obstacles, x = [], initial_x
    for i in range(count):
        width, gap = FIXED_LAYOUT[i % len(FIXED_LAYOUT)]
        obstacles.append({"id": i + 1, "x": x, "width": width, "y": 0, "passed": False})
        x += width + gap
    return obstacles


class Sim:
    """Drives a game offline with the variable-duration jump mechanic.

    Agents call jump(duration): the dino stays airborne exactly `duration` ticks
    (clamped to jump_max_ticks), then auto-lands. Mirrors the backend exactly.
    """

    def __init__(self, obstacles, jump_max_ticks=4, obstacle_bonus=10):
        self.obstacles = [dict(o) for o in obstacles]
        self.jump_max_ticks = jump_max_ticks
        self.obstacle_bonus = obstacle_bonus
        self.dino_y = 0
        self.jumping = False
        self.air_used = 0
        self.jump_held = False
        self.jump_cap = None
        self.status = "playing"
        self.clock = 0
        self.score = 0
        self.obstacles_passed = 0
        self.count = len(self.obstacles)

    def state(self) -> State:
        return State.from_dict({
            "game_id": "sim", "status": self.status,
            "dinosaur": {"x": 0, "y": self.dino_y},
            "obstacles": self.obstacles,
            "clock": self.clock, "score": self.score,
            "obstacles_passed": self.obstacles_passed,
            "is_jumping": self.jumping,
            "jump_max_ticks": self.jump_max_ticks,
        })

    def jump(self, duration: int | None = None) -> bool:
        if self.status != "playing" or self.jumping or self.dino_y != 0:
            return False
        self.jumping = True
        self.air_used = 0
        self.jump_held = True
        self.dino_y = 1
        self.jump_cap = None if duration is None else max(1, min(duration, self.jump_max_ticks))
        return True

    def advance_tick(self):
        if self.status != "playing":
            return
        airborne = self.dino_y > 0
        for o in self.obstacles:
            o["x"] -= 1
        self.clock += 1
        self.score += 1
        for o in self.obstacles:
            if not o["passed"] and o["x"] + o["width"] <= 0:
                o["passed"] = True
                self.obstacles_passed += 1
                self.score += self.obstacle_bonus
        for o in self.obstacles:
            if o["x"] < 1 and o["x"] + o["width"] > 0 and not airborne:
                self.status = "game_over"
                return
        if self.jumping:
            self.air_used += 1
            cap = self.jump_cap if self.jump_cap is not None else self.jump_max_ticks
            keep_up = self.jump_held and self.air_used < cap
            if not keep_up:
                self.jumping = False
                self.jump_held = False
                self.jump_cap = None
                self.dino_y = 0
        if self.obstacles_passed >= self.count:
            self.status = "won"


def play_to_end(sim: Sim, decider, max_ticks=2000):
    """Agent loop against the sim: observe -> decide -> jump(duration) -> tick."""
    ticks = 0
    while sim.status == "playing" and ticks < max_ticks:
        decision: Decision = decider.decide(sim.state())
        if decision.jump:
            sim.jump(duration=decision.duration)
        sim.advance_tick()
        ticks += 1
    return sim.state()
