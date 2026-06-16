"""AgentRunner: observe state -> decide -> (maybe) jump -> log. Stoppable."""
from __future__ import annotations

import threading
from collections.abc import Iterable

from .deciders.base import Decider
from .logger import MoveLogger
from .models import State


class AgentRunner:
    def __init__(self, client, decider: Decider, logger: MoveLogger):
        self.client = client
        self.decider = decider
        self.logger = logger
        self.game_id: str | None = None
        self.status = "idle"
        self._stop = threading.Event()

    def stop(self) -> None:
        self._stop.set()

    def play(self, states: Iterable[State]) -> str:
        self.status = "playing"
        for state in states:
            if self._stop.is_set():
                self.status = "stopped"
                break
            decision = self.decider.decide(state)
            if decision.jump and state.status == "playing":
                self.client.post_jump(self.game_id, duration=decision.duration)
            self.logger.log(state, decision, self.decider.name)
            if state.is_terminal:
                self.status = state.status
                break
        return self.status

    def run(self, seed=None, fixed=False, refresh_interval=None) -> str:
        self._stop.clear()
        self.game_id, _ = self.client.create_game(
            seed=seed, fixed=fixed, refresh_interval=refresh_interval
        )
        return self.play(self.client.stream_states(self.game_id))
