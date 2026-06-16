# Dino Game AI Agent

A standalone agent that plays the backend-orchestrated dinosaur game. It is a pure
HTTP client of the backend — it creates a game, watches `/stream`, decides jump-or-not
with a pluggable brain, posts `/jump`, and logs every move to JSONL.

## Setup
```bash
cd agent
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env   # edit if using the LLM brain
```

## Run (the backend must be running on BACKEND_URL)
```bash
# deterministic rule-based brain on the fixed course
python -m app.cli run --fixed

# random course
python -m app.cli run

# LLM brain
DECIDER=llm OPENAI_API_KEY=sk-... python -m app.cli run --fixed
```
The agent prints the `game_id`. **Spectate** by opening the existing frontend at
`?game_id=<id>` (requires the frontend's attach mode — see `docs/ai-agent-context.md` §6).

## Control server (start/stop/status)
```bash
python -m app.cli serve            # listens on :8100
curl -X POST localhost:8100/agent/start -H 'content-type: application/json' -d '{"fixed":true}'
curl localhost:8100/agent/status
curl -X POST localhost:8100/agent/stop
```

## Brains (pluggable via `DECIDER`)
- `rule` (default) — deterministic; jumps when the nearest unpassed obstacle's leading
  edge reaches `x=1`. Wins any valid course; used as ground truth.
- `llm` — OpenAI mini model decides each tick. For demos and training-data generation.

## Move logs
Every decision is appended to `LOG_PATH` (default `logs/moves.jsonl`) as
`{game_id, clock, status, model, decision:{jump,reason}, state}` — training data and
an eval source (compare any `llm` move to what `rule` would have done).

## Tests
```bash
python -m pytest -v
```
