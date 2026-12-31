// Retro Arcade - browser side. Keyboard, mouse and game controller (Gamepad API).
"use strict";

const $ = (id) => document.getElementById(id);
const state = { games: [], filter: "ALL", query: "", selected: 0, visible: [], running: null };

async function api(method, url, body) {
  const res = await fetch(url, {
    method,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || res.statusText);
  return data;
}

function toast(text) {
  const t = $("toast");
  t.textContent = text;
  t.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { t.hidden = true; }, 4000);
}

// ---------------- data ----------------
async function load(rescan = false) {
  const data = await api("GET", "/api/games" + (rescan ? "?rescan=1" : ""));
  state.games = data.games;
  showStatus(data.status);
  renderFilters();
  render();
}

function filters() {
  const systems = [...new Set(state.games.map((g) => g.system))].sort();
  return ["ALL", "FAVOURITES", "RECENT", ...systems];
}

function visibleGames() {
  let games = state.games;
  if (state.filter === "FAVOURITES") games = games.filter((g) => g.favorite);
  else if (state.filter === "RECENT") games = games.filter((g) => g.last_played)
    .sort((a, b) => b.last_played - a.last_played).slice(0, 30);
  else if (state.filter !== "ALL") games = games.filter((g) => g.system === state.filter);
  const q = state.query.trim().toLowerCase();
  if (q) games = games.filter((g) => g.name.toLowerCase().includes(q));
  return games;
}

// ---------------- rendering ----------------
function renderFilters() {
  const nav = $("filters");
  nav.innerHTML = "";
  for (const f of filters()) {
    const b = document.createElement("button");
    b.textContent = f.toUpperCase();
    b.classList.toggle("active", f === state.filter);
    b.onclick = () => setFilter(f);
    nav.appendChild(b);
  }
}

function render() {
  state.visible = visibleGames();
  state.selected = Math.min(state.selected, Math.max(0, state.visible.length - 1));
  const grid = $("grid");
  grid.innerHTML = "";
  state.visible.forEach((g, i) => {
    const tile = document.createElement("div");
    tile.className = "tile" + (g.problem ? " problem" : "") + (i === state.selected ? " selected" : "");
    tile.title = g.problem || g.name;
    const art = document.createElement("div");
    art.className = "art";
    if (g.has_icon) {
      const img = document.createElement("img");
      img.loading = "lazy";
      img.src = "/api/icon/" + g.id;
      img.alt = "";
      art.appendChild(img);
    } else {
      const letter = document.createElement("span");
      letter.className = "letter";
      letter.textContent = (g.name.match(/[A-Za-z0-9]/) || ["?"])[0].toUpperCase();
      art.appendChild(letter);
    }
    const name = document.createElement("div");
    name.className = "name";
    name.textContent = g.name;
    const sys = document.createElement("div");
    sys.className = "sys";
    sys.textContent = g.system.toUpperCase();
    tile.append(art, name, sys);
    if (g.favorite) {
      const fav = document.createElement("span");
      fav.className = "fav";
      fav.textContent = "★";
      tile.appendChild(fav);
    }
    tile.onclick = () => { state.selected = i; highlight(); launch(); };
    grid.appendChild(tile);
  });
  const empty = $("empty");
  empty.hidden = state.visible.length > 0;
  empty.textContent = state.games.length
    ? "NO GAMES HERE" : "NO GAMES FOUND — see the README to add ROMs, Steam games or your own.";
  $("count").textContent = `${state.visible.length}/${state.games.length} GAMES`;
}

function highlight() {
  const tiles = $("grid").children;
  for (let i = 0; i < tiles.length; i++) tiles[i].classList.toggle("selected", i === state.selected);
  tiles[state.selected]?.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

function setFilter(f) {
  state.filter = f;
  state.selected = 0;
  renderFilters();
  render();
}

function cycleFilter(step) {
  const list = filters();
  const i = (list.indexOf(state.filter) + step + list.length) % list.length;
  setFilter(list[i]);
}

function columns() {
  const tiles = $("grid").children;
  if (tiles.length < 2) return 1;
  const top = tiles[0].offsetTop;
  let n = 0;
  while (n < tiles.length && tiles[n].offsetTop === top) n++;
  return n;
}

function move(dx, dy) {
  if (!state.visible.length) return;
  const cols = columns();
  let i = state.selected + dx + dy * cols;
  i = Math.max(0, Math.min(state.visible.length - 1, i));
  state.selected = i;
  highlight();
}

// ---------------- actions ----------------
async function launch() {
  const g = state.visible[state.selected];
  if (!g || state.running) return;
  if (g.problem) return toast(g.problem);
  try {
    actionSeq++;
    const res = await api("POST", "/api/launch", { id: g.id });
    actionSeq++;
    showStatus(res.status);
    g.last_played = Date.now() / 1000;
  } catch (e) { toast(e.message); }
}

async function toggleFavorite() {
  const g = state.visible[state.selected];
  if (!g) return;
  const res = await api("POST", "/api/favorite", { id: g.id });
  g.favorite = res.favorite;
  render();
}

function showStatus(s) {
  state.running = s && s.running ? s : null;
  $("playing").hidden = !state.running;
  if (state.running) {
    $("playing-name").textContent = s.name;
    const m = Math.floor(s.seconds / 60), sec = s.seconds % 60;
    $("playing-time").textContent = `${m}:${String(sec).padStart(2, "0")}`;
  }
}

// Status polls that started before a launch/stop are ignored, so a stale
// "running" answer can't bring the overlay back after Stop.
let actionSeq = 0;
async function refreshStatus() {
  const seq = actionSeq;
  const s = await api("GET", "/api/status");
  if (seq === actionSeq) showStatus(s);
}
$("stop").onclick = async () => {
  actionSeq++;
  await api("POST", "/api/stop");
  actionSeq++;
  await refreshStatus();
};
$("rescan").onclick = () => load(true).then(() => toast("Rescanned")).catch((e) => toast(e.message));
$("search").oninput = (e) => { state.query = e.target.value; state.selected = 0; render(); };

setInterval(() => { refreshStatus().catch(() => { /* server restarting */ }); }, 2000);

// ---------------- keyboard ----------------
document.addEventListener("keydown", (e) => {
  if (state.running) return;
  if (document.activeElement === $("search")) {
    if (e.key === "Escape" || e.key === "Enter" || e.key === "ArrowDown") { $("search").blur(); e.preventDefault(); }
    return;
  }
  const keys = {
    ArrowLeft: () => move(-1, 0), ArrowRight: () => move(1, 0),
    ArrowUp: () => move(0, -1), ArrowDown: () => move(0, 1),
    Enter: launch, " ": launch, f: toggleFavorite, F: toggleFavorite,
    Tab: () => cycleFilter(e.shiftKey ? -1 : 1), r: () => $("rescan").click(),
    "/": () => $("search").focus(),
  };
  if (keys[e.key]) { e.preventDefault(); keys[e.key](); }
});

// ---------------- game controller ----------------
// Standard mapping: 0=A 1=B 2=X 3=Y 4=LB 5=RB 9=Start 12-15=D-pad; axes 0/1 = left stick
const pad = { prev: {}, repeatAt: {} };
function pollGamepad() {
  const gp = [...(navigator.getGamepads ? navigator.getGamepads() : [])].find(Boolean);
  $("pad").textContent = gp ? "CONTROLLER READY" : "NO CONTROLLER";
  $("pad").classList.toggle("on", !!gp);
  if (gp && !state.running && document.hasFocus()) {
    const now = performance.now();
    const ax = gp.axes[0] || 0, ay = gp.axes[1] || 0;
    const held = {
      left: gp.buttons[14]?.pressed || ax < -0.5, right: gp.buttons[15]?.pressed || ax > 0.5,
      up: gp.buttons[12]?.pressed || ay < -0.5, down: gp.buttons[13]?.pressed || ay > 0.5,
      a: gp.buttons[0]?.pressed || gp.buttons[9]?.pressed, y: gp.buttons[3]?.pressed,
      lb: gp.buttons[4]?.pressed, rb: gp.buttons[5]?.pressed,
    };
    const actions = {
      left: () => move(-1, 0), right: () => move(1, 0), up: () => move(0, -1), down: () => move(0, 1),
      a: launch, y: toggleFavorite, lb: () => cycleFilter(-1), rb: () => cycleFilter(1),
    };
    const repeats = new Set(["left", "right", "up", "down"]);
    for (const [k, down] of Object.entries(held)) {
      if (down && !pad.prev[k]) { actions[k](); pad.repeatAt[k] = now + 400; }
      else if (down && repeats.has(k) && now >= pad.repeatAt[k]) { actions[k](); pad.repeatAt[k] = now + 120; }
      pad.prev[k] = down;
    }
  }
  requestAnimationFrame(pollGamepad);
}
requestAnimationFrame(pollGamepad);

load().catch((e) => toast(e.message));
