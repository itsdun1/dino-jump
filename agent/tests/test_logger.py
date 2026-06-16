import json

from app.logger import MoveLogger
from app.models import Decision, State

SAMPLE = {
    "game_id": "abc", "status": "playing",
    "dinosaur": {"x": 0, "y": 0}, "obstacles": [{"id": 1, "x": 1, "width": 2, "passed": False}],
    "clock": 3, "score": 3, "obstacles_passed": 0, "is_jumping": False, "jump_max_ticks": 4,
}


def test_logs_one_jsonl_line_per_move(tmp_path):
    path = tmp_path / "moves.jsonl"
    logger = MoveLogger(str(path))
    state = State.from_dict(SAMPLE)
    logger.log(state, Decision(jump=True, reason="x==1"), model="rule")

    lines = path.read_text().strip().splitlines()
    assert len(lines) == 1
    rec = json.loads(lines[0])
    assert rec["game_id"] == "abc"
    assert rec["clock"] == 3
    assert rec["decision"]["jump"] is True
    assert rec["decision"]["reason"] == "x==1"
    assert rec["model"] == "rule"
    assert rec["status"] == "playing"
    assert rec["state"]["obstacles"][0]["x"] == 1


def test_appends(tmp_path):
    path = tmp_path / "moves.jsonl"
    logger = MoveLogger(str(path))
    state = State.from_dict(SAMPLE)
    logger.log(state, Decision(jump=False, reason="a"), model="rule")
    logger.log(state, Decision(jump=True, reason="b"), model="rule")
    assert len(path.read_text().strip().splitlines()) == 2
