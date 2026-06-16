"""FastAPI control surface: start / stop / status for the agent runner.

The runner plays in a background thread so the HTTP server stays responsive.
"""
from __future__ import annotations

import threading

from fastapi import FastAPI
from pydantic import BaseModel

from .client import BackendClient
from .config import get_settings
from .deciders import get_decider
from .logger import MoveLogger
from .runner import AgentRunner

app = FastAPI(title="dino-agent-control")

_runner: AgentRunner | None = None
_thread: threading.Thread | None = None


class StartRequest(BaseModel):
    fixed: bool | None = None
    seed: int | None = None
    refresh_interval: float | None = None


def _build_runner() -> AgentRunner:
    s = get_settings()
    return AgentRunner(BackendClient(s.backend_url), get_decider(s), MoveLogger(s.log_path))


def _spawn(runner: AgentRunner, **kwargs) -> None:
    global _thread
    _thread = threading.Thread(target=runner.run, kwargs=kwargs, daemon=True)
    _thread.start()


@app.post("/agent/start")
def start(req: StartRequest):
    global _runner
    s = get_settings()
    _runner = _build_runner()
    _spawn(
        _runner,
        fixed=req.fixed if req.fixed is not None else s.fixed,
        seed=req.seed if req.seed is not None else s.seed,
        refresh_interval=req.refresh_interval if req.refresh_interval is not None else s.refresh_interval,
    )
    return {"started": True, "game_id": _runner.game_id, "status": _runner.status}


@app.post("/agent/stop")
def stop():
    if _runner is not None:
        _runner.stop()
    return {"stopped": True, "status": _runner.status if _runner else "idle"}


@app.get("/agent/status")
def status():
    if _runner is None:
        return {"status": "idle", "game_id": None}
    return {"status": _runner.status, "game_id": _runner.game_id}
