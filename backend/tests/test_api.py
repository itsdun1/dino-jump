import time

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client():
    with TestClient(create_app()) as c:
        yield c


def test_create_game_returns_id_and_state(client):
    resp = client.post("/game", json={"fixed": True})
    assert resp.status_code == 200
    data = resp.json()
    assert data["game_id"]
    state = data["state"]
    assert state["status"] == "playing"
    assert len(state["obstacles"]) == 15
    assert state["dinosaur"] == {"x": 0, "y": 0}


def test_jump_sets_airborne(client):
    game_id = client.post("/game", json={"fixed": True}).json()["game_id"]
    resp = client.post(f"/jump?game_id={game_id}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["ok"] is True
    assert body["state"]["is_jumping"] is True
    assert body["state"]["dinosaur"]["y"] == 1
    # second jump while airborne is ignored
    assert client.post(f"/jump?game_id={game_id}").json()["ok"] is False


def test_state_round_trips(client):
    game_id = client.post("/game", json={"fixed": True}).json()["game_id"]
    resp = client.get(f"/state?game_id={game_id}")
    assert resp.status_code == 200
    assert resp.json()["game_id"] == game_id


def test_unknown_game_id_404(client):
    assert client.get("/state?game_id=nope").status_code == 404
    assert client.post("/jump?game_id=nope").status_code == 404


def test_game_over_flow_via_background_loop(client):
    # fast ticks; never jump -> dino collides with the first obstacle
    game_id = client.post(
        "/game", json={"fixed": True, "refresh_interval": 0.02}
    ).json()["game_id"]

    deadline = time.time() + 5
    status = "playing"
    while time.time() < deadline:
        status = client.get(f"/state?game_id={game_id}").json()["status"]
        if status != "playing":
            break
        time.sleep(0.02)
    assert status == "game_over"


def test_delete_game(client):
    game_id = client.post("/game", json={"fixed": True}).json()["game_id"]
    assert client.delete(f"/game?game_id={game_id}").status_code == 200
    assert client.get(f"/state?game_id={game_id}").status_code == 404
