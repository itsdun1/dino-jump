# AI Agent — Shared Context

> **Purpose of this doc:** Coordinate between the two parallel sessions.
> - **Session A (other):** building the **Orchestrator** (backend game engine + APIs).
> - **Session B (this one):** building the **AI Agent** (the "jump or not" decision system).
>
> This doc records what the AI Agent is, and — most importantly — **what the Agent needs from the Orchestrator's API** so the contract is designed compatibly. It is a living document; update it as decisions are made.

---

## 1. System Overview

Two independent systems talk over HTTP:

```
            GET /state                       POST /jump
  ┌──────────────┐  ───────────────▶  ┌──────────────────┐
  │  AI Agent    │                     │   Orchestrator   │
  │ (this sess.) │  ◀───────────────   │  (other session) │
  └──────────────┘   state snapshot    └──────────────────┘
        │                                       │
        │ decides: jump or not                  │ owns game state, moves
        │ on upcoming obstacles                 │ obstacles, scores, collides
        ▼                                       ▼
   own UI (optional)                      HTML render + SSE for humans
```

- The **Orchestrator** is the single source of truth for game state. It runs the game loop (obstacles move right→left), processes jumps, detects collisions, and computes score.
- The **AI Agent** is a *client*. It polls/streams `/state`, decides whether to jump, and calls `POST /jump`. It holds **no authoritative game state** — only its own decision logic.
- Humans and AI agents are **interchangeable clients** of the same API. Multiple clients/agents may be supported (one game session each).

---

## 2. Game Rules (as understood — Orchestrator owns these)

These come from the original notes; the Orchestrator session confirms/finalizes them.

- **Plane:** 2D x–y grid. Dinosaur starts at `(0, 0)`.
- **Dinosaur:** 1×1. Stays at x=0; only its `y` changes (ground=0, airborne while jumping).
- **Obstacles:** height 1, width 1–3 units. Move right→left at **1 unit/second**.
- **Obstacle set:** 15 obstacles. Gap between consecutive obstacles ≤ 3 units. Mix of **fixed** (deterministic, for reproducible agent testing) and **randomly generated** sets.
- **Jump:** triggered by `POST /jump` (spacebar for humans). A jump lasts **up to 3 seconds** (up + airborne + down). Collision happens if dino `y=0` overlaps an obstacle's x-span.
- **Clock / tick:** game advances on a refresh tick, **default 1 second, configurable**. (Refresh-rate mechanism is an open item — see §6.)
- **Scoring:** based on **distance / obstacles cleared** (obstacle distance covered). Exact formula TBD by Orchestrator session.
- **End:** game ends on collision; `/state` reports ended vs playing.

---

## 3. What the AI Agent Does (this session's scope)

1. Read current game state from the Orchestrator.
2. Look at **upcoming obstacles** and decide, for the obstacle approaching the dino, whether/when to jump.
3. Issue `POST /jump` at the right moment.
4. (Optional) Expose its own small UI / status view (the second notes file says "separate system, ui").

The hard problem is **decision latency** — see §5.

---

## 4. ⚠️ What the Agent NEEDS from the Orchestrator (API contract requests)

This is the key coordination section. For the agent to decide well, `/state` should provide:

1. **Lookahead of upcoming obstacles**, not just the nearest one. Each obstacle should expose:
   - `x` (current leftmost position relative to dino at x=0),
   - `width` (1–3),
   - `y` (height level, currently always 0/ground).
   Example: `obstacles: [{ "x": 5, "width": 2, "y": 0 }, { "x": 9, "width": 1, "y": 0 }, ...]`
   *Why:* the agent (especially a precompute strategy) needs to plan jumps ahead, not react one tick late.

2. **Dinosaur state**: `position {x, y}` **and** jump status — e.g. `is_jumping`, and ideally `jump_remaining_ticks` or airborne-until time. *Why:* the agent must know if a jump is already in progress before issuing another.

3. **Clock / tick info**: current `clock` value, and the **tick interval / refresh rate** in effect. *Why:* the agent must align its decisions to the same time base the engine uses (1 unit/sec movement).

4. **Status**: `playing | ended` (and ideally a reason / final score on end). *Why:* the agent stops or restarts.

5. **Deterministic mode for testing**: ability to start a game with a **fixed** obstacle set (seed or preset id). *Why:* lets the agent's decision logic be unit-tested reproducibly without LLM/network flakiness.

6. **Streaming option (SSE) is helpful but not required.** If `/state` is available both as a pull (GET) and as an SSE stream, the agent can subscribe instead of polling — lower latency, fewer wasted calls. A plain `GET /state` is the minimum.

7. **Latency budget per tick**: the agent needs to know how long it has between a state update and the moment a jump must be committed. This is `tick_interval` minus engine processing. If ticks are configurable/slow, an LLM-in-the-loop becomes feasible; if fast, precompute is required (see §5).

### Proposed `/state` shape (request to Orchestrator session)
```json
{
  "status": "playing",
  "clock": 5,
  "tick_interval_ms": 1000,
  "dinosaur": { "x": 0, "y": 0, "is_jumping": false, "jump_remaining_ticks": 0 },
  "obstacles": [
    { "x": 5, "width": 2, "y": 0 },
    { "x": 9, "width": 1, "y": 0 }
  ],
  "score": 12
}
```
`POST /jump` — body optional; idempotent if a jump is already airborne (ignored or queued — Orchestrator decides; agent would like to know which).

---

## 5. Open Problem: Decision Latency (this session must solve)

The agent decides "jump or not" each tick. If decisions go through an LLM call, latency may exceed the tick budget. Two strategies under consideration:

- **(a) Small / fast model in the loop** — use a low-latency model to decide per tick. Feasible only if `tick_interval` is comfortably larger than model round-trip. Simple, but fragile to latency spikes and costs a call per tick.
- **(b) Precompute from upcoming obstacles** — given the lookahead obstacle list (§4.1), compute the full jump schedule ahead of time (the geometry is deterministic: obstacle x, width, dino jump arc, 1 unit/sec). Optionally use the LLM once at start (or periodically) to produce/verify a plan, then execute it with cheap local logic per tick. Robust and fast.
- **(c) Hybrid** — deterministic local planner does the real-time jump timing; LLM used only for higher-level reasoning, explanation, or when state is ambiguous.

**Leaning:** (b)/(c). The physics is fully determined by the state in §4, so a per-tick LLM call is mostly unnecessary overhead. The LLM's value is reasoning/explanation, not millisecond jump timing. **Decision deferred until the orchestrator plan fixes `tick_interval` and the lookahead contract.**

---

## 6. Open Items / Questions for Orchestrator Session

Most of these are now **confirmed by the delivered backend code** (`game_service.to_dto`, `config.py`):
1. ✅ Refresh-rate: per-game asyncio tick + SSE push; `refresh_interval` is in the DTO and env-configurable. 
2. ✅ `/state` includes **full multi-obstacle lookahead** (all obstacles with `x`, `width`, `y`, `passed`).
3. ✅ **Dino jump status** exposed (`is_jumping`, `jump_remaining`).
4. ✅ **Fixed/seeded obstacle set** via `POST /game {seed?, fixed?}`.
5. ✅ Scoring: distance (1/tick) + `obstacle_bonus` (10) per cleared obstacle; win at all 15 passed.
6. ✅ Storage local-memory behind a repository interface; Redis is future. Does not affect the agent.

### ⭐ NEW REQUEST — frontend "spectator / attach mode" (needed for the agent's render plan)
The AI agent plays as a "virtual keyboard" and **reuses the existing `frontend/`** for visuals (no separate game UI). For this, the frontend needs a small **attach mode** in `js/game.js`:
- If the page URL has `?game_id=<id>`, **skip `POST /game`** and just open `EventSource('/stream?game_id=<id>')` to render an existing game.
- In that mode, **disable the human jump** (spacebar + Jump button) so a spectator and the agent don't both `POST /jump` to the same game.

Flow: the **agent** creates the game (`POST /game`), exposes the `game_id`, and the spectator opens `frontend?game_id=<id>` to watch the agent play. ~15 lines in `game.js`. If this isn't added, the agent ships a thin read-only viewer as a fallback (duplicates a little of the frontend's render JS — we'd rather not).

---

## 7. Status

- [x] Scope split: this session = AI Agent; other session = Orchestrator.
- [x] Orchestrator plan finalized + backend implemented (other session).
- [x] API contract (§4) confirmed against delivered backend code.
- [x] Latency strategy chosen: rule-based precompute is the default brain; LLM is pluggable for demo/training (§5 option c). Per-tick LLM also viable at 1s ticks.
- [x] Agent design brainstormed (pure key-sender, reuse frontend in attach mode, pluggable Decider, JSONL move log, start/stop control).
- [ ] **Action for orchestrator session:** add frontend attach mode (§6 ⭐).
- [ ] Agent spec written + reviewed → implementation plan.
