"""Demo: create a game, open the browser to spectate it, then let the agent play.

Usage (backend on :8000, frontend served on :5500):
    python scripts/watch_demo.py
Env: REFRESH (tick seconds, default 0.6), FRONTEND (default http://localhost:5500),
     FIXED (default 1 -> fixed course).
"""
from __future__ import annotations

import os
import webbrowser

from app.client import BackendClient
from app.config import get_settings
from app.deciders import get_decider
from app.logger import MoveLogger
from app.runner import AgentRunner

s = get_settings()
# By default match HUMAN play: don't override the backend's native tick rate.
# Set REFRESH=<seconds> to deliberately slow the game down for easier watching.
refresh = float(os.environ["REFRESH"]) if os.environ.get("REFRESH") else None
frontend = os.environ.get("FRONTEND", "http://localhost:5500")
fixed = os.environ.get("FIXED", "1") not in ("0", "false", "")

client = BackendClient(s.backend_url)
game_id, created = client.create_game(fixed=fixed, refresh_interval=refresh)

url = f"{frontend}/?game_id={game_id}"
print(f"[demo] game {game_id} created (refresh={created.refresh_interval}s, backend default unless REFRESH set)")
print(f"[demo] opening browser to spectate: {url}")
webbrowser.open(url)

runner = AgentRunner(client, get_decider(s), MoveLogger(s.log_path))
runner.game_id = game_id
status = runner.play(client.stream_states(game_id))
print(f"[demo] finished: {status}")
