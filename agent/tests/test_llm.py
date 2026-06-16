import json

from app.deciders import get_decider
from app.deciders.llm import LLMDecider
from app.deciders.rule_based import RuleBasedDecider
from app.config import AgentSettings
from app.models import State


def _state(x):
    return State.from_dict({
        "game_id": "g", "status": "playing", "dinosaur": {"x": 0, "y": 0},
        "obstacles": [{"id": 1, "x": x, "width": 2, "passed": False}],
        "clock": 0, "score": 0, "obstacles_passed": 0,
        "is_jumping": False, "jump_max_ticks": 4})


class _Resp:
    """Mimics the shape of an OpenAI chat completion response."""
    def __init__(self, content):
        message = type("Msg", (), {"content": content})()
        choice = type("Choice", (), {"message": message})()
        self.choices = [choice]


class _Completions:
    def __init__(self, content):
        self._content = content

    def create(self, **kwargs):
        return _Resp(self._content)


class FakeOpenAI:
    """Stand-in for openai.OpenAI exposing .chat.completions.create(...)."""
    def __init__(self, content):
        self.chat = type("Chat", (), {"completions": _Completions(content)})()


def test_llm_decider_parses_jump_json():
    fake = FakeOpenAI(json.dumps({"jump": True, "duration": 2, "reason": "obstacle close"}))
    d = LLMDecider(model="gpt-4o-mini", client=fake)
    decision = d.decide(_state(1))
    assert decision.jump is True
    assert decision.duration == 2
    assert "obstacle" in decision.reason


def test_llm_decider_handles_no_jump():
    fake = FakeOpenAI(json.dumps({"jump": False, "reason": "far"}))
    d = LLMDecider(model="gpt-4o-mini", client=fake)
    assert d.decide(_state(8)).jump is False


def test_factory_returns_rule_by_default():
    assert isinstance(get_decider(AgentSettings(_env_file=None)), RuleBasedDecider)


def test_factory_returns_llm_when_configured():
    s = AgentSettings(_env_file=None, decider="llm", openai_api_key="sk-test")
    assert isinstance(get_decider(s), LLMDecider)
