"""Reference AI agent that plays the dino game over HTTP (stdlib only).

It creates a game, then polls GET /state and decides whether to POST /jump:
when the nearest un-passed obstacle's leading edge is one unit away and the dino
is grounded, jump. A 3-tick jump then clears obstacles up to width 3.

Usage:
    python agent_player.py --base http://localhost:8000 --interval 0.2 --seed 42
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.request


def threatens_next_tick(obstacle: dict) -> bool:
    """True if the obstacle will overlap the dino's x=0 cell after the next tick."""
    nx = obstacle["x"] - 1
    return nx < 1 and nx + obstacle["width"] > 0


def _request(url: str, method: str = "GET", payload: dict | None = None) -> dict:
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://localhost:8000")
    parser.add_argument("--interval", type=float, default=0.2, help="poll seconds")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--fixed", action="store_true")
    parser.add_argument("--refresh", type=float, default=None, help="per-game tick seconds")
    args = parser.parse_args()

    body: dict = {"fixed": args.fixed}
    if args.seed is not None:
        body["seed"] = args.seed
    if args.refresh is not None:
        body["refresh_interval"] = args.refresh
    created = _request(f"{args.base}/game", method="POST", payload=body)
    game_id = created["game_id"]
    print(f"playing game {game_id}")

    while True:
        state = _request(f"{args.base}/state?game_id={game_id}")
        if state["status"] != "playing":
            print(f"finished: {state['status']} | score={state['score']} "
                  f"| cleared={state['obstacles_passed']}")
            break

        dino = state["dinosaur"]
        upcoming = [o for o in state["obstacles"]
                    if not o["passed"] and o["x"] + o["width"] > 0]
        # Jump only when grounded and an obstacle is about to overlap next tick.
        # Stay airborne `width` ticks (clamped to jump_max_ticks) — just enough to
        # clear this obstacle, then land fast so we're ready for the next one.
        if dino["y"] == 0 and any(threatens_next_tick(o) for o in upcoming):
            nearest = min(upcoming, key=lambda o: o["x"])
            duration = min(nearest["width"], state["jump_max_ticks"])
            _request(f"{args.base}/jump?game_id={game_id}", method="POST",
                     payload={"duration": duration})
            print(f"jump(dur={duration}) @clock={state['clock']} "
                  f"obstacle(x={nearest['x']}, w={nearest['width']})")
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
