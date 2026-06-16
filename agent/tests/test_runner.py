from app.deciders.rule_based import RuleBasedDecider
from app.logger import MoveLogger
from app.models import State
from app.runner import AgentRunner


def _state(x, status="playing", is_jumping=False, dino_y=0):
    return State.from_dict({
        "game_id": "g", "status": status, "dinosaur": {"x": 0, "y": dino_y},
        "obstacles": [{"id": 1, "x": x, "width": 1, "passed": False}],
        "clock": 0, "score": 0, "obstacles_passed": 0,
        "is_jumping": is_jumping, "jump_max_ticks": 4})


class FakeClient:
    def __init__(self):
        self.jumps = 0
        self.durations = []

    def post_jump(self, game_id, duration=None):
        self.jumps += 1
        self.durations.append(duration)
        return True


def test_jumps_when_decider_says_jump(tmp_path):
    client = FakeClient()
    runner = AgentRunner(client, RuleBasedDecider(1), MoveLogger(str(tmp_path / "m.jsonl")))
    runner.game_id = "g"
    states = [_state(5), _state(1), _state(0, is_jumping=True, dino_y=1)]
    runner.play(iter(states))
    assert client.jumps == 1  # only the x==1 grounded state triggers a jump
    assert client.durations == [2]  # width-1 at x=1 -> hold width+1=2 ticks (land clear)


def test_stops_on_terminal(tmp_path):
    client = FakeClient()
    runner = AgentRunner(client, RuleBasedDecider(1), MoveLogger(str(tmp_path / "m.jsonl")))
    runner.game_id = "g"
    consumed = []

    def gen():
        for s in [_state(9), _state(9, status="game_over"), _state(1)]:
            consumed.append(s.clock)
            yield s

    runner.play(gen())
    assert runner.status == "game_over"
    assert len(consumed) == 2  # never consumed the state after game_over


def test_stop_event_breaks_loop(tmp_path):
    client = FakeClient()
    runner = AgentRunner(client, RuleBasedDecider(1), MoveLogger(str(tmp_path / "m.jsonl")))
    runner.game_id = "g"

    def gen():
        yield _state(9)
        runner.stop()
        yield _state(1)

    runner.play(gen())
    assert runner.status == "stopped"
    assert client.jumps == 0


def test_logs_every_decision(tmp_path):
    path = tmp_path / "m.jsonl"
    client = FakeClient()
    runner = AgentRunner(client, RuleBasedDecider(1), MoveLogger(str(path)))
    runner.game_id = "g"
    runner.play(iter([_state(5), _state(1)]))
    assert len(path.read_text().strip().splitlines()) == 2
