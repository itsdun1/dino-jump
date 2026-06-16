import pytest

from app.deciders.rule_based import RuleBasedDecider
from app.models import State
from tests.sim import Sim, build_fixed_obstacles, compute_jump_max_ticks, play_to_end


def _state(obstacles, is_jumping=False, dino_y=0, status="playing"):
    return State.from_dict({
        "game_id": "g", "status": status,
        "dinosaur": {"x": 0, "y": dino_y},
        "obstacles": obstacles,
        "clock": 0, "score": 0, "obstacles_passed": 0,
        "is_jumping": is_jumping, "jump_max_ticks": 4,
    })


def test_jumps_when_nearest_obstacle_at_x1():
    d = RuleBasedDecider(jump_trigger_x=1)
    s = _state([{"id": 1, "x": 1, "width": 3, "passed": False}])
    decision = d.decide(s)
    assert decision.jump is True
    # width-3 at x=1: hold width+1=4 ticks so it lands clear of the block (capped at 4)
    assert decision.duration == 4


def test_jump_duration_clears_then_lands_after():
    d = RuleBasedDecider(jump_trigger_x=1)
    # hold = leading_x + width  (one tick past full-pass, so landing is on clear ground)
    assert d.decide(_state([{"id": 1, "x": 1, "width": 1, "passed": False}])).duration == 2
    assert d.decide(_state([{"id": 1, "x": 1, "width": 2, "passed": False}])).duration == 3


def test_no_jump_when_obstacle_far():
    d = RuleBasedDecider(jump_trigger_x=1)
    s = _state([{"id": 1, "x": 5, "width": 2, "passed": False}])
    assert d.decide(s).jump is False


def test_no_jump_when_airborne():
    d = RuleBasedDecider(jump_trigger_x=1)
    s = _state([{"id": 1, "x": 1, "width": 1, "passed": False}], is_jumping=True, dino_y=1)
    assert d.decide(s).jump is False


def test_ignores_passed_obstacles():
    d = RuleBasedDecider(jump_trigger_x=1)
    s = _state([{"id": 1, "x": 1, "width": 1, "passed": True},
                {"id": 2, "x": 9, "width": 1, "passed": False}])
    assert d.decide(s).jump is False


def test_reason_describes_obstacle():
    d = RuleBasedDecider(jump_trigger_x=1)
    s = _state([{"id": 7, "x": 1, "width": 2, "passed": False}])
    assert "7" in d.decide(s).reason


def test_rule_based_wins_fixed_course(fixed_sim):
    decider = RuleBasedDecider(jump_trigger_x=1)
    final = play_to_end(fixed_sim, decider)
    assert final.status == "won", f"expected win, got {final.status} at clock={final.clock}"
    assert final.obstacles_passed == 15


@pytest.mark.parametrize("jump_max_ticks", [3, 4, 5, 6, 8])
def test_rule_based_wins_for_any_jump_cap(jump_max_ticks):
    """The decider picks duration per-obstacle; it must win for any cap >= max width."""
    sim = Sim(build_fixed_obstacles(), jump_max_ticks=jump_max_ticks)
    final = play_to_end(sim, RuleBasedDecider(jump_trigger_x=1))
    assert final.status == "won", f"lost with jump_max_ticks={jump_max_ticks} at clock={final.clock}"


@pytest.mark.parametrize("refresh", [1.0, 0.5, 0.25, 0.1])
def test_rule_based_wins_at_backend_computed_caps(refresh):
    """Mirror the backend's refresh->jump_max_ticks formula and confirm a win."""
    sim = Sim(build_fixed_obstacles(), jump_max_ticks=compute_jump_max_ticks(refresh))
    final = play_to_end(sim, RuleBasedDecider(jump_trigger_x=1))
    assert final.status == "won", f"lost at refresh={refresh} at clock={final.clock}"
