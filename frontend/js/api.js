// Thin wrapper over the backend HTTP/SSE API.
// Override the backend URL with ?api=http://host:port in the page URL.
const API_BASE =
  new URLSearchParams(location.search).get("api") || "http://localhost:8000";

async function createGame(opts = {}) {
  const res = await fetch(`${API_BASE}/game`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(opts),
  });
  if (!res.ok) throw new Error(`create game failed: ${res.status}`);
  return res.json();
}

// Human "press": no duration -> dino stays up while held, until postJumpRelease.
async function postJump(gameId) {
  const res = await fetch(`${API_BASE}/jump?game_id=${gameId}`, { method: "POST" });
  if (!res.ok) throw new Error(`jump failed: ${res.status}`);
  return res.json();
}

// Human "release" (key-up): dino comes down early.
async function postJumpRelease(gameId) {
  const res = await fetch(`${API_BASE}/jump/release?game_id=${gameId}`, { method: "POST" });
  if (!res.ok) throw new Error(`release failed: ${res.status}`);
  return res.json();
}

async function getState(gameId) {
  const res = await fetch(`${API_BASE}/state?game_id=${gameId}`);
  if (!res.ok) throw new Error(`state failed: ${res.status}`);
  return res.json();
}

// Opens an SSE stream; calls onState(stateDTO) for every "state" event.
function openStream(gameId, onState) {
  const es = new EventSource(`${API_BASE}/stream?game_id=${gameId}`);
  es.addEventListener("state", (e) => onState(JSON.parse(e.data)));
  return es;
}
