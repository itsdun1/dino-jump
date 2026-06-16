from app.config import AgentSettings


def test_defaults():
    s = AgentSettings(_env_file=None)
    assert s.backend_url == "http://localhost:8000"
    assert s.decider == "rule"
    assert s.jump_trigger_x == 1
    assert s.log_path == "logs/moves.jsonl"


def test_env_override(monkeypatch):
    monkeypatch.setenv("DECIDER", "llm")
    monkeypatch.setenv("JUMP_TRIGGER_X", "2")
    s = AgentSettings(_env_file=None)
    assert s.decider == "llm"
    assert s.jump_trigger_x == 2
