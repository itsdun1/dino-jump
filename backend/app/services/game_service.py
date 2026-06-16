"""Pure game logic: create games, apply jumps, advance ticks, build the state DTO.

This module is storage-agnostic and framework-agnostic. It never imports FastAPI
or a repository — callers wire those in.
"""
from __future__ import annotations

import math
import uuid

from ..config import Settings
from ..domain.models import Game, GameStatus
from ..domain.obstacle_generator import generate_fixed_obstacles, generate_obstacles


class GameService:
    def __init__(self, settings: Settings):
        self.settings = settings

    def create_game(
        self,
        seed: int | None = None,
        refresh_interval: float | None = None,
        fixed: bool = False,
    ) -> Game:
        s = self.settings
        if fixed:
            obstacles = generate_fixed_obstacles(s.obstacle_count, s.initial_spawn_x)
        else:
            obstacles = generate_obstacles(
                count=s.obstacle_count,
                max_width=s.max_obstacle_width,
                min_gap=s.min_gap,
                max_gap=s.max_gap,
                initial_x=s.initial_spawn_x,
                seed=seed,
            )
        refresh = refresh_interval or s.refresh_interval_seconds
        # Max airborne ticks per jump: enough to clear the widest obstacle (W ticks
        # under the dino) plus a small margin so a full hold isn't knife-edge.
        margin_ticks = max(1, math.ceil(s.jump_margin_seconds / refresh))
        jump_max_ticks = s.max_obstacle_width + margin_ticks
        return Game(
            id=uuid.uuid4().hex[:12],
            obstacles=obstacles,
            refresh_interval=refresh,
            jump_max_ticks=jump_max_ticks,
            obstacle_bonus=s.obstacle_bonus,
            obstacle_count=s.obstacle_count,
        )

    def apply_jump(self, game: Game, duration: int | None = None) -> bool:
        """Begin a jump (key press / agent action). Returns True if accepted.

        Only accepted when playing and grounded (must land before re-jumping —
        prevents staying airborne forever). The dino then rises and stays up:
          * human press (duration=None): WHILE the key is held, up to jump_max_ticks
            — call apply_release() on key-up to come down early.
          * agent (duration=N): stays up exactly N ticks (clamped 1..jump_max_ticks),
            then lands automatically — no release needed.
        """
        if game.status != GameStatus.PLAYING:
            return False
        if game.jumping or game.dinosaur.y != 0:
            return False
        game.jumping = True
        game.air_used = 0
        game.jump_held = True
        game.dinosaur.y = 1
        if duration is None:
            game.jump_cap = None
        else:
            game.jump_cap = max(1, min(duration, game.jump_max_ticks))
        return True

    def apply_release(self, game: Game) -> None:
        """Key released (human key-up): stop holding so the dino lands next tick."""
        game.jump_held = False

    def advance_tick(self, game: Game) -> Game:
        """Advance the world by one tick (one unit of distance)."""
        if game.status != GameStatus.PLAYING:
            return game

        # Airborne for THIS tick is whether the dino is currently up.
        airborne = game.dinosaur.y > 0

        # 1. obstacles move one unit left
        for obs in game.obstacles:
            obs.x -= 1

        # 2. clock + distance score
        game.clock += 1
        game.score += 1

        # 3. obstacles that have fully passed the dino
        for obs in game.obstacles:
            if not obs.passed and obs.x + obs.width <= 0:
                obs.passed = True
                game.obstacles_passed += 1
                game.score += game.obstacle_bonus

        # 4. collision: any obstacle overlapping x=0 while grounded ends the game
        for obs in game.obstacles:
            overlaps = obs.x < 1 and obs.x + obs.width > 0
            if overlaps and not airborne:
                game.status = GameStatus.GAME_OVER
                return game

        # 5. advance the jump: stay up while held & under the cap, else land
        if game.jumping:
            game.air_used += 1
            cap = game.jump_cap if game.jump_cap is not None else game.jump_max_ticks
            keep_up = game.jump_held and game.air_used < cap
            if not keep_up:
                game.jumping = False
                game.jump_held = False
                game.jump_cap = None
                game.dinosaur.y = 0

        # 6. win when every obstacle has been cleared
        if game.obstacles_passed >= game.obstacle_count:
            game.status = GameStatus.WON

        return game

    def to_dto(self, game: Game) -> dict:
        return {
            "game_id": game.id,
            "status": game.status.value,
            "dinosaur": {"x": game.dinosaur.x, "y": game.dinosaur.y},
            "obstacles": [
                {"id": o.id, "x": o.x, "width": o.width, "y": o.y, "passed": o.passed}
                for o in game.obstacles
            ],
            "clock": game.clock,
            "score": game.score,
            "obstacles_passed": game.obstacles_passed,
            "is_jumping": game.is_jumping,
            "jump_max_ticks": game.jump_max_ticks,
            "refresh_interval": game.refresh_interval,
        }
