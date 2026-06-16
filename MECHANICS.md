# Dino Jump — Game Mechanics & Agent Contract

Authoritative reference for the dinosaur game. The **backend is the orchestrator**:
it owns the world, the tick loop, collision, and scoring. Clients (a human browser
or an AI agent) only **send a jump** and **read state**. This doc is the contract an
agent needs to play.

---

## 1. Coordinate system

- 2D grid. The **dinosaur is fixed at `x = 0`**, size 1×1.
  - `y = 0` → on the ground. `y = 1` → airborne.
- **Obstacles** spawn at positive `x` and move **left by 1 unit every tick**.
  - Each obstacle: `{ id, x (left edge), width (1..3), y: 0, height: 1, passed }`.
  - Height is **always 1**; only **width** varies (1, 2, or 3).
- An obstacle **overlaps the dino** (is "on top of" `x=0`) when:
  ```
  obstacle.x < 1  AND  obstacle.x + obstacle.width > 0
  ```
  i.e. its left edge is in `{0, -1, ..., -(width-1)}`. So a width-`W` obstacle sits
  over the dino for **exactly `W` consecutive ticks**.

## 2. The tick (server-driven)

Every `refresh_interval` seconds (default **0.25s**, configurable / per-game) the server:

1. moves every obstacle left by 1 (`obstacle.x -= 1`)
2. `clock += 1`, `score += 1` (distance)
3. marks obstacles fully past the dino (`x + width <= 0`) as `passed` → `score += obstacle_bonus` (default 10)
4. **collision check**: if any obstacle overlaps `x=0` **while the dino is grounded (`y == 0`)** → `status = "game_over"`
5. advances the jump (see below)
6. if all obstacles passed → `status = "won"`

The dino is **safe while airborne** (`y == 1`) — obstacles are height 1, so any jump clears them *if you're up at the right ticks*.

## 3. Jump model (variable duration)

A jump keeps the dino airborne and is **variable length**:

- **Human (press/hold):** `POST /jump` with **no body** starts the jump; the dino
  stays up **while the key is held**, then comes down when you call `POST /jump/release`.
- **Agent (explicit duration):** `POST /jump` with `{ "duration": N }` keeps the dino
  airborne for **exactly `N` ticks** (clamped to `1..jump_max_ticks`), then it lands
  automatically — **no release call needed**.

Rules:
- A jump is **only accepted when grounded** (`y == 0` and not already jumping). You
  must land before jumping again. Re-pressing mid-air is ignored.
- **`jump_max_ticks`** (in every state payload) is the hard cap on airborne ticks per
  jump. It is sized to clear the widest obstacle plus a small margin
  (`max_obstacle_width + ceil(jump_margin_seconds / refresh_interval)`, typically **4**).
  Even a held jump auto-lands at this cap (no infinite floating).
- A short jump (`duration: 1`) lands the dino immediately next tick → ready for the
  next obstacle fast. A longer jump covers a wider obstacle.

### How long should a jump be?
A width-`W` obstacle overlaps the dino for `W` ticks. To clear it you must be airborne
for those `W` ticks. So: **`duration = obstacle.width`** is the minimum; use it and
**jump on the tick just before the obstacle reaches `x=0`** (i.e. when `obstacle.x == 1`,
or more generally when it "threatens next tick", see §5).

## 4. Scoring

`score = distance covered (1 per tick) + obstacle_bonus (default 10) per obstacle cleared`.
`status` goes `playing → game_over` (hit something) or `playing → won` (all 15 cleared).

## 5. Agent algorithm (reference)

```
create game -> get game_id
loop:
  state = GET /state?game_id=...
  if state.status != "playing": stop
  grounded = state.dinosaur.y == 0
  upcoming = obstacles where not passed and x + width > 0
  # an obstacle "threatens next tick" if it will overlap x=0 after the next move:
  #   (x - 1) < 1 and (x - 1) + width > 0
  if grounded and any(threatens_next_tick(o) for o in upcoming):
     nearest = min(upcoming by x)
     duration = min(nearest.width, state.jump_max_ticks)
     POST /jump?game_id=...  body {duration}
  sleep(poll_interval)   # poll a few times per tick; e.g. refresh/4
```

Notes:
- Poll **faster than the tick** (e.g. 3–5× per `refresh_interval`) so you don't miss
  the jump window.
- Because each jump uses `duration = width` and lands fast, tightly-trailing obstacles
  are handled by an immediate next jump after landing.
- Gaps between obstacles are guaranteed `>= min_gap` (default 4) empty units, so there
  is always time to land and react before the next obstacle.

A complete, working implementation is in `backend/examples/agent_player.py`.

## 6. HTTP API

Base URL default `http://localhost:8000`. CORS is open (frontend served separately).

| Method | Path | Body | Purpose |
|---|---|---|---|
| `POST` | `/game` | `{seed?, refresh_interval?, fixed?}` | Create a game; returns `{game_id, state}`. Starts the tick loop. |
| `POST` | `/jump?game_id=` | `{duration?}` (optional) | Jump. With `duration`: N airborne ticks then auto-land. Without: hold until release. Returns `{ok, state}` (`ok=false` if ignored, e.g. already airborne). |
| `POST` | `/jump/release?game_id=` | — | Human key-up: come down early. |
| `GET`  | `/state?game_id=` | — | One-shot current state (poll this as an agent). |
| `GET`  | `/stream?game_id=` | — | SSE stream; one `state` event per tick (spectate / live render). |
| `DELETE` | `/game?game_id=` | — | End and clean up a game. |

### State payload (`GET /state` and each SSE `state` event)
```json
{
  "game_id": "abc123",
  "status": "playing",                       // playing | game_over | won
  "dinosaur": { "x": 0, "y": 0 },            // y: 0 grounded, 1 airborne
  "obstacles": [ { "id": 1, "x": 7, "width": 3, "y": 0, "passed": false } ],
  "clock": 5,
  "score": 25,
  "obstacles_passed": 1,
  "is_jumping": false,
  "jump_max_ticks": 4,                        // hard cap on airborne ticks per jump
  "refresh_interval": 0.25                    // seconds per tick
}
```

## 7. Spectating (human watches an agent)

State is keyed by `game_id` and `/stream` is read-only and multi-subscriber. So an
agent creates a game and shares its `game_id`; a human opens the frontend at
`/?game_id=<id>` to watch the same SSE feed live without sending input.

## 8. Tunable config (backend env vars)

| Env var | Default | Meaning |
|---|---|---|
| `REFRESH_INTERVAL_SECONDS` | `0.25` | tick rate |
| `JUMP_MARGIN_SECONDS` | `0.2` | extra airtime above the widest obstacle (sets `jump_max_ticks`) |
| `OBSTACLE_COUNT` | `15` | obstacles per game |
| `MAX_OBSTACLE_WIDTH` | `3` | |
| `MIN_GAP` / `MAX_GAP` | `4` / `7` | empty units between obstacles |
| `OBSTACLE_BONUS` | `10` | score per obstacle cleared |
| `INITIAL_SPAWN_X` | `10` | x of the first obstacle |
| `STORE_BACKEND` | `memory` | `memory` (Redis is future, same repo interface) |
