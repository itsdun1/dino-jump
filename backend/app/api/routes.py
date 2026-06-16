"""HTTP controllers. These translate requests to service calls — no game logic here."""
from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException, Request
from sse_starlette.sse import EventSourceResponse

from ..domain.models import Game
from ..services.game_loop import GameLoopManager
from ..services.game_service import GameService
from ..store.repository import GameRepository
from .schemas import (
    CreateGameRequest,
    CreateGameResponse,
    JumpRequest,
    JumpResponse,
    StateDTO,
)

router = APIRouter()

# SSE: idle heartbeat so proxies don't drop the connection between ticks.
_SSE_HEARTBEAT_SECONDS = 15


def get_repo(request: Request) -> GameRepository:
    return request.app.state.repo


def get_service(request: Request) -> GameService:
    return request.app.state.service


def get_loop(request: Request) -> GameLoopManager:
    return request.app.state.loop


def _require_game(repo: GameRepository, game_id: str) -> Game:
    game = repo.get(game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="game not found")
    return game


@router.post("/game", response_model=CreateGameResponse)
async def create_game(
    body: CreateGameRequest | None = None,
    service: GameService = Depends(get_service),
    repo: GameRepository = Depends(get_repo),
    loop: GameLoopManager = Depends(get_loop),
):
    body = body or CreateGameRequest()
    game = service.create_game(
        seed=body.seed, refresh_interval=body.refresh_interval, fixed=body.fixed
    )
    repo.create(game)
    loop.start(game)
    return {"game_id": game.id, "state": service.to_dto(game)}


@router.post("/jump", response_model=JumpResponse)
async def jump(
    game_id: str,
    body: JumpRequest | None = None,
    service: GameService = Depends(get_service),
    repo: GameRepository = Depends(get_repo),
    loop: GameLoopManager = Depends(get_loop),
):
    game = _require_game(repo, game_id)
    duration = body.duration if body else None
    accepted = service.apply_jump(game, duration=duration)
    repo.save(game)
    if accepted:
        await loop.publish(game)
    return {"ok": accepted, "state": service.to_dto(game)}


@router.post("/jump/release", response_model=JumpResponse)
async def jump_release(
    game_id: str,
    service: GameService = Depends(get_service),
    repo: GameRepository = Depends(get_repo),
    loop: GameLoopManager = Depends(get_loop),
):
    """Human key-up: stop holding so the dino comes down early."""
    game = _require_game(repo, game_id)
    service.apply_release(game)
    repo.save(game)
    return {"ok": True, "state": service.to_dto(game)}


@router.get("/state", response_model=StateDTO)
async def state(
    game_id: str,
    service: GameService = Depends(get_service),
    repo: GameRepository = Depends(get_repo),
):
    game = _require_game(repo, game_id)
    return service.to_dto(game)


@router.get("/stream")
async def stream(
    game_id: str,
    request: Request,
    service: GameService = Depends(get_service),
    repo: GameRepository = Depends(get_repo),
    loop: GameLoopManager = Depends(get_loop),
):
    game = _require_game(repo, game_id)
    queue = loop.subscribe(game_id)

    async def event_generator():
        try:
            # Send the current snapshot immediately so new subscribers render at once.
            yield {"event": "state", "data": json.dumps(service.to_dto(game))}
            while True:
                if await request.is_disconnected():
                    break
                try:
                    dto = await asyncio.wait_for(
                        queue.get(), timeout=_SSE_HEARTBEAT_SECONDS
                    )
                except asyncio.TimeoutError:
                    yield {"event": "ping", "data": "{}"}
                    continue
                yield {"event": "state", "data": json.dumps(dto)}
                if dto["status"] != "playing":
                    break
        finally:
            loop.unsubscribe(game_id, queue)

    return EventSourceResponse(event_generator())


@router.delete("/game")
async def delete_game(
    game_id: str,
    repo: GameRepository = Depends(get_repo),
    loop: GameLoopManager = Depends(get_loop),
):
    _require_game(repo, game_id)
    await loop.stop(game_id)
    repo.delete(game_id)
    return {"ok": True}
