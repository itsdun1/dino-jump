from app.models import State, Decision


SAMPLE = {
    "game_id": "abc123",
    "status": "playing",
    "dinosaur": {"x": 0, "y": 0},
    "obstacles": [
        {"id": 1, "x": 7, "width": 3, "y": 0, "passed": False},
        {"id": 2, "x": 12, "width": 1, "y": 0, "passed": False},
    ],
    "clock": 5,
    "score": 25,
    "obstacles_passed": 1,
    "is_jumping": False,
    "jump_max_ticks": 4,
}


def test_parse_state():
    s = State.from_dict(SAMPLE)
    assert s.game_id == "abc123"
    assert s.status == "playing"
    assert s.dinosaur.y == 0
    assert len(s.obstacles) == 2
    assert s.obstacles[0].width == 3
    assert s.jump_max_ticks == 4
    assert s.refresh_interval == 1.0  # default when absent


def test_grounded_helper():
    s = State.from_dict(SAMPLE)
    assert s.grounded is True
    airborne = State.from_dict({**SAMPLE, "is_jumping": True, "dinosaur": {"x": 0, "y": 1}})
    assert airborne.grounded is False


def test_decision():
    d = Decision(jump=True, reason="x==1", duration=2)
    assert d.jump is True
    assert d.reason == "x==1"
    assert d.duration == 2
