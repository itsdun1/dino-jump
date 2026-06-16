"""FastAPI application wiring: settings, store, service, loop manager, routes, CORS."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routes import router
from .config import Settings, get_settings
from .services.game_loop import GameLoopManager
from .services.game_service import GameService
from .store.memory_store import MemoryGameRepository
from .store.repository import GameRepository


def build_repo(settings: Settings) -> GameRepository:
    if settings.store_backend == "redis":
        raise NotImplementedError(
            "Redis backend not implemented yet — set STORE_BACKEND=memory."
        )
    return MemoryGameRepository()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    repo = build_repo(settings)
    service = GameService(settings)
    loop = GameLoopManager(repo, service)
    app.state.settings = settings
    app.state.repo = repo
    app.state.service = service
    app.state.loop = loop
    try:
        yield
    finally:
        for game_id in repo.list_ids():
            await loop.stop(game_id)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Dinosaur Jumping Game", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    return app


app = create_app()
