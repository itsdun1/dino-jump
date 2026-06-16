"""HTTP client for the backend game API (request/response + SSE stream)."""
from __future__ import annotations

import json
from collections.abc import Iterator

import httpx
from httpx_sse import connect_sse

from .models import State


class BackendClient:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self._client = httpx.Client(base_url=self.base_url, timeout=10.0)

    def create_game(
        self,
        seed: int | None = None,
        refresh_interval: float | None = None,
        fixed: bool = False,
    ) -> tuple[str, State]:
        body: dict = {"fixed": fixed}
        if seed is not None:
            body["seed"] = seed
        if refresh_interval is not None:
            body["refresh_interval"] = refresh_interval
        resp = self._client.post("/game", json=body)
        resp.raise_for_status()
        data = resp.json()
        return data["game_id"], State.from_dict(data["state"])

    def get_state(self, game_id: str) -> State:
        resp = self._client.get("/state", params={"game_id": game_id})
        resp.raise_for_status()
        return State.from_dict(resp.json())

    def post_jump(self, game_id: str, duration: int | None = None) -> bool:
        """Trigger a jump. With `duration` (agent mode) the dino auto-lands after
        N ticks — no release needed. Without it, the backend treats it as a held
        jump (human mode) that must be ended with post_jump_release()."""
        body = {"duration": duration} if duration is not None else None
        resp = self._client.post("/jump", params={"game_id": game_id}, json=body)
        resp.raise_for_status()
        return bool(resp.json().get("ok", True))

    def post_jump_release(self, game_id: str) -> bool:
        resp = self._client.post("/jump/release", params={"game_id": game_id})
        resp.raise_for_status()
        return bool(resp.json().get("ok", True))

    def delete_game(self, game_id: str) -> None:
        self._client.delete("/game", params={"game_id": game_id})

    def stream_states(self, game_id: str) -> Iterator[State]:
        """Yield a State per SSE `state` event from /stream. Blocks until closed.

        The backend emits named events: `state` (a State DTO) and `ping`
        (a `{}` heartbeat). We only parse `state` events.
        """
        with httpx.Client(base_url=self.base_url, timeout=None) as stream_client:
            with connect_sse(
                stream_client, "GET", "/stream", params={"game_id": game_id}
            ) as event_source:
                for sse in event_source.iter_sse():
                    if sse.event != "state" or not sse.data:
                        continue
                    yield State.from_dict(json.loads(sse.data))

    def close(self) -> None:
        self._client.close()
