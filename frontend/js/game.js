// Human-playable client: renders server-pushed state and sends jumps.
// The server is the orchestrator — this file only renders and forwards input.

const VIEW_UNITS = 18; // how many game units are visible across the track

const root = document.documentElement;
const trackEl = document.getElementById("track");
const dinoEl = document.getElementById("dino");
const overlayEl = document.getElementById("overlay");
const hud = {
  score: document.getElementById("score"),
  clock: document.getElementById("clock"),
  passed: document.getElementById("passed"),
  status: document.getElementById("status"),
  gid: document.getElementById("gid"),
};

let gameId = null;
let stream = null;
let spectating = false; // attach mode: watch an agent's game, no human input
const obstacleEls = new Map(); // obstacle id -> element

// ?game_id=<id> => spectate an existing game (e.g. one an AI agent is playing)
const SPECTATE_ID = new URLSearchParams(location.search).get("game_id");

function px(unit) {
  const u = parseFloat(getComputedStyle(root).getPropertyValue("--unit"));
  const origin = parseFloat(getComputedStyle(root).getPropertyValue("--origin"));
  return origin + unit * u;
}

function render(state) {
  // keep CSS scroll animation in sync with the server's tick rate
  root.style.setProperty("--tick", `${state.refresh_interval}s`);

  hud.score.textContent = state.score;
  hud.clock.textContent = state.clock;
  hud.passed.textContent = `${state.obstacles_passed}/${state.obstacles.length}`;
  hud.status.textContent = state.status;
  hud.gid.textContent = state.game_id;

  dinoEl.classList.toggle("airborne", state.dinosaur.y > 0);

  const seen = new Set();
  const unit = parseFloat(getComputedStyle(root).getPropertyValue("--unit"));
  for (const o of state.obstacles) {
    if (o.x > VIEW_UNITS + 1 || o.x + o.width < -2) continue; // off-screen
    seen.add(o.id);
    let el = obstacleEls.get(o.id);
    if (!el) {
      el = document.createElement("div");
      el.className = "obstacle";
      trackEl.appendChild(el);
      obstacleEls.set(o.id, el);
    }
    el.style.left = `${px(o.x)}px`;
    el.style.width = `${o.width * unit - 6}px`;
    el.classList.toggle("passed", o.passed);
  }
  for (const [id, el] of [...obstacleEls]) {
    if (!seen.has(id)) {
      el.remove();
      obstacleEls.delete(id);
    }
  }

  if (state.status === "game_over") showOverlay("💥 Game Over", state);
  else if (state.status === "won") showOverlay("🏆 You Win!", state);
  else overlayEl.classList.remove("show");
}

function showOverlay(msg, state) {
  overlayEl.querySelector(".msg").textContent = msg;
  overlayEl.querySelector(".sub").textContent =
    `Score ${state.score} · Cleared ${state.obstacles_passed}/${state.obstacles.length}`;
  overlayEl.classList.add("show");
}

function clearTrack() {
  for (const el of obstacleEls.values()) el.remove();
  obstacleEls.clear();
}

async function start() {
  if (stream) { stream.close(); stream = null; }
  clearTrack();
  overlayEl.classList.remove("show");

  const opts = {};
  const seed = document.getElementById("seed").value;
  if (seed) opts.seed = parseInt(seed, 10);
  if (document.getElementById("fixed").checked) opts.fixed = true;

  try {
    const created = await createGame(opts);
    gameId = created.game_id;
    render(created.state);
    stream = openStream(gameId, render);
  } catch (err) {
    hud.status.textContent = "backend offline?";
    console.error(err);
  }
}

// Hold-to-jump: press starts the jump (dino rises and stays up while held),
// release brings it down early. Tap = short jump (lands fast), hold = clears
// wider obstacles. Held longer than jump_max_ticks auto-lands (no infinite float).
let holding = false;

async function press() {
  if (!gameId || spectating || holding) return; // spectators never send input
  holding = true;
  try { await postJump(gameId); } catch (err) { console.error(err); }
}

async function release() {
  if (!gameId || spectating || !holding) return;
  holding = false;
  try { await postJumpRelease(gameId); } catch (err) { console.error(err); }
}

// Attach to an existing game and render it live, without creating one or jumping.
async function attach(id) {
  spectating = true;
  gameId = id;
  clearTrack();
  overlayEl.classList.remove("show");
  try {
    render(await getState(id));
  } catch (err) {
    hud.status.textContent = "game not found";
    console.error(err);
    return;
  }
  stream = openStream(id, render);
}

document.getElementById("startBtn").addEventListener("click", start);
document.getElementById("restartBtn").addEventListener("click", start);

// Space: hold to stay airborne, release to come down.
window.addEventListener("keydown", (e) => {
  if (e.code === "Space" && !e.repeat) { e.preventDefault(); press(); }
});
window.addEventListener("keyup", (e) => {
  if (e.code === "Space") { e.preventDefault(); release(); }
});

// On-screen Jump button also supports press-and-hold (mouse + touch).
const jumpBtn = document.getElementById("jumpBtn");
jumpBtn.addEventListener("pointerdown", (e) => { e.preventDefault(); press(); });
jumpBtn.addEventListener("pointerup", release);
jumpBtn.addEventListener("pointerleave", release);
jumpBtn.addEventListener("pointercancel", release);

// auto-start a new game, OR attach to an existing one when ?game_id=<id> is present
if (SPECTATE_ID) {
  document.title = "🦖 Dino Jump — spectating";
  attach(SPECTATE_ID);
} else {
  start();
}
