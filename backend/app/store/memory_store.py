"""In-memory game store. Single-process only; replace with Redis for scale-out."""
from __future__ import annotations

from ..domain.models import Game
from .repository import GameRepository


class MemoryGameRepository(GameRepository):
    def __init__(self) -> None:
        self._games: dict[str, Game] = {}

    def create(self, game: Game) -> Game:
        self._games[game.id] = game
        return game

    def get(self, game_id: str) -> Game | None:
        return self._games.get(game_id)

    def save(self, game: Game) -> Game:
        self._games[game.id] = game
        return game

    def delete(self, game_id: str) -> None:
        self._games.pop(game_id, None)

    def list_ids(self) -> list[str]:
        return list(self._games.keys())
