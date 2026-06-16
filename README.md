# 🦖 Dino Jump — backend-orchestrated dinosaur game

A Chrome-dinosaur-style jumping game where the **server is the orchestrator**: it owns
the world, the tick loop, collision, and scoring. Humans and AI agents both play over
HTTP — a human in the browser, an agent via the REST/SSE API.

```
bi-ai/
  backend/    FastAPI orchestrator — REST + SSE, game loop, in-memory store
  frontend/   standalone static web UI (HTML/CSS/JS) — human play + spectate
  agent/      AI agent that plays the game over the API (rule-based + LLM deciders)
  MECHANICS.md  game rules + agent contract (the spec both sides build against)
```

## Quick start

**Backend** (Python 3.12 venv):
```bash
cd backend
python3.12 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/uvicorn app.main:app --port 8000
```

**Frontend** (separate static server):
```bash
cd frontend
python3 -m http.server 5500
# open http://localhost:5500/   (hold Space to jump)
# point at a non-default backend: http://localhost:5500/?api=http://localhost:8123
```

**Agent**:
```bash
cd agent
python3.12 -m venv .venv && .venv/bin/pip install -e ".[dev]"
cp .env.example .env   # set OPENAI_API_KEY only if using DECIDER=llm
.venv/bin/python -m app.cli
```

## How it works
- Dino is fixed at `x=0`; obstacles (height 1, width 1–3) scroll right→left one unit per tick.
- **Variable-duration jump**: tap = short hop (lands fast), hold = clears a wide obstacle;
  hard cap prevents infinite floating. Agents send `POST /jump {duration:N}`.
- **Spectating**: state is keyed by `game_id`; open the frontend at `/?game_id=<id>` to
  watch an agent's game live over the same read-only SSE feed.
- Scoring = distance covered + bonus per obstacle cleared.

See **[MECHANICS.md](./MECHANICS.md)** for the full rules and the agent API contract.

> Config is env-driven (refresh rate, gaps, jump margin, store backend). Storage is
> in-memory behind a repository interface — swappable for Redis later. **Never commit
> `.env`** (it holds secrets); copy from `.env.example`.
