"""Appends one JSON line per decision: training data + auto-eval source."""
from __future__ import annotations

import json
import os

from .models import Decision, State


class MoveLogger:
    def __init__(self, path: str):
        self.path = path
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)

    def log(self, state: State, decision: Decision, model: str) -> None:
        record = {
            "game_id": state.game_id,
            "clock": state.clock,
            "status": state.status,
            "model": model,
            "decision": {
                "jump": decision.jump,
                "duration": decision.duration,
                "reason": decision.reason,
            },
            "state": state.model_dump(),
        }
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
