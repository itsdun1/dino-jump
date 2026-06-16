"""Storage abstraction. Swap memory -> redis by implementing this interface."""
from __future__ import annotations

from abc import ABC, abstractmethod

from ..domain.models import Game


class GameRepository(ABC):
    @abstractmethod
    def create(self, game: Game) -> Game: ...

    @abstractmethod
    def get(self, game_id: str) -> Game | None: ...

    @abstractmethod
    def save(self, game: Game) -> Game: ...

    @abstractmethod
    def delete(self, game_id: str) -> None: ...

    @abstractmethod
    def list_ids(self) -> list[str]: ...
