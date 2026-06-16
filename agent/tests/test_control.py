from fastapi.testclient import TestClient

import app.control as control


class FakeRunner:
    def __init__(self):
        self.status = "idle"
        self.game_id = None
        self.stopped = False

    def run(self, **kwargs):
        self.status = "playing"
        self.game_id = "g-test"

    def stop(self):
        self.stopped = True
        self.status = "stopped"


def test_status_start_stop(monkeypatch):
    fake = FakeRunner()
    # Patch the factory so /start uses our fake runner and does not spawn a real thread.
    monkeypatch.setattr(control, "_build_runner", lambda: fake)
    monkeypatch.setattr(control, "_spawn", lambda runner, **kw: runner.run(**kw))

    client = TestClient(control.app)

    assert client.get("/agent/status").json()["status"] == "idle"

    r = client.post("/agent/start", json={"fixed": True})
    assert r.status_code == 200
    assert r.json()["game_id"] == "g-test"
    assert client.get("/agent/status").json()["status"] == "playing"

    client.post("/agent/stop")
    assert fake.stopped is True
    assert client.get("/agent/status").json()["status"] == "stopped"
