"""Decider interface: given a game State, decide whether to jump now."""
from __future__ import annotations

from abc import ABC, abstractmethod

from ..models import Decision, State


class Decider(ABC):
    name: str = "base"

    @abstractmethod
    def decide(self, state: State) -> Decision:
        """Return a Decision for the current state."""
