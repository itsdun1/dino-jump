"""CLI: run the agent directly (Ctrl+C to stop) or launch the control server."""
from __future__ import annotations

import argparse

from .client import BackendClient
from .config import get_settings
from .control import app as control_app
from .deciders import get_decider
from .logger import MoveLogger
from .runner import AgentRunner


def _run_once(args) -> None:
    s = get_settings()
    runner = AgentRunner(BackendClient(s.backend_url), get_decider(s), MoveLogger(s.log_path))
    print(f"[agent] creating game (fixed={args.fixed or s.fixed}) on {s.backend_url} ...")
    try:
        status = runner.run(
            fixed=args.fixed or s.fixed, seed=args.seed or s.seed,
            refresh_interval=s.refresh_interval,
        )
        print(f"[agent] game {runner.game_id} finished: {status}")
        print(f"[agent] spectate: open frontend?game_id={runner.game_id}")
    except KeyboardInterrupt:
        runner.stop()
        print("\n[agent] stopped")


def main() -> None:
    parser = argparse.ArgumentParser(prog="dino-agent")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run_p = sub.add_parser("run", help="create a game and play it to the end")
    run_p.add_argument("--fixed", action="store_true", help="use the fixed obstacle course")
    run_p.add_argument("--seed", type=int, default=None)
    run_p.set_defaults(func=_run_once)

    serve_p = sub.add_parser("serve", help="start the control server (start/stop/status)")
    serve_p.set_defaults(func=None)

    args = parser.parse_args()
    if args.cmd == "serve":
        import uvicorn

        uvicorn.run(control_app, host="0.0.0.0", port=8100)
    else:
        args.func(args)


if __name__ == "__main__":
    main()
