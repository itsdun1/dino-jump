import httpx

from app.client import BackendClient
from app.models import State


def _client_with(handler):
    transport = httpx.MockTransport(handler)
    bc = BackendClient("http://test")
    bc._client = httpx.Client(base_url="http://test", transport=transport)
    return bc


def test_create_game_returns_id_and_state():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/game"
        return httpx.Response(200, json={
            "game_id": "g1",
            "state": {"game_id": "g1", "status": "playing",
                      "dinosaur": {"x": 0, "y": 0}, "obstacles": [],
                      "clock": 0, "score": 0, "obstacles_passed": 0,
                      "is_jumping": False, "jump_max_ticks": 4},
        })

    bc = _client_with(handler)
    game_id, state = bc.create_game(fixed=True)
    assert game_id == "g1"
    assert isinstance(state, State)
    assert state.status == "playing"


def test_get_state():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/state"
        assert request.url.params["game_id"] == "g1"
        return httpx.Response(200, json={
            "game_id": "g1", "status": "playing", "dinosaur": {"x": 0, "y": 0},
            "obstacles": [], "clock": 2, "score": 2, "obstacles_passed": 0,
            "is_jumping": False, "jump_max_ticks": 4})

    bc = _client_with(handler)
    s = bc.get_state("g1")
    assert s.clock == 2


def test_post_jump_sends_duration():
    import json as _json
    calls = {}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["path"] = request.url.path
        calls["game_id"] = request.url.params["game_id"]
        calls["body"] = _json.loads(request.content) if request.content else None
        return httpx.Response(200, json={"ok": True, "state": {
            "game_id": "g1", "status": "playing", "dinosaur": {"x": 0, "y": 1},
            "obstacles": [], "clock": 2, "score": 2, "obstacles_passed": 0,
            "is_jumping": True, "jump_max_ticks": 4}})

    bc = _client_with(handler)
    ok = bc.post_jump("g1", duration=2)
    assert ok is True
    assert calls["path"] == "/jump"
    assert calls["game_id"] == "g1"
    assert calls["body"] == {"duration": 2}
