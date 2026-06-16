"""Per-game background tick loop + SSE fan-out.

A `GameLoopManager` owns one asyncio task per active game that advances the
world every `refresh_interval` seconds, persists it, and pushes the new state to
all SSE subscribers of that game via per-connection queues.
"""
from __future__ import annotations

import asyncio

from ..domain.models import Game, GameStatus
from ..store.repository import GameRepository
from .game_service import GameService


class GameLoopManager:
    def __init__(self, repo: GameRepository, service: GameService):
        self.repo = repo
        self.service = service
        self._tasks: dict[str, asyncio.Task] = {}
        self._subscribers: dict[str, set[asyncio.Queue]] = {}

    def start(self, game: Game) -> None:
        if game.id in self._tasks:
            return
        self._tasks[game.id] = asyncio.create_task(self._run(game.id))

    async def _run(self, game_id: str) -> None:
        try:
            while True:
                game = self.repo.get(game_id)
                if game is None or game.status != GameStatus.PLAYING:
                    break
                await asyncio.sleep(game.refresh_interval)
                game = self.repo.get(game_id)
                if game is None or game.status != GameStatus.PLAYING:
                    break
                self.service.advance_tick(game)
                self.repo.save(game)
                await self.publish(game)
                if game.status != GameStatus.PLAYING:
                    break
        except asyncio.CancelledError:
            raise
        finally:
            self._tasks.pop(game_id, None)

    async def publish(self, game: Game) -> None:
        dto = self.service.to_dto(game)
        for queue in list(self._subscribers.get(game.id, set())):
            await queue.put(dto)

    def subscribe(self, game_id: str) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue()
        self._subscribers.setdefault(game_id, set()).add(queue)
        return queue

    def unsubscribe(self, game_id: str, queue: asyncio.Queue) -> None:
        subs = self._subscribers.get(game_id)
        if not subs:
            return
        subs.discard(queue)
        if not subs:
            self._subscribers.pop(game_id, None)

    async def stop(self, game_id: str) -> None:
        task = self._tasks.pop(game_id, None)
        if task is None:
            return
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
