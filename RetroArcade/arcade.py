#!/usr/bin/env python3
"""Retro Arcade - a game launcher for the games installed on this machine.

    python3 arcade.py                 start, then open http://127.0.0.1:8090
    python3 arcade.py --kiosk         also open it full screen in a browser
    python3 arcade.py --list          just print the games it finds

Only Python's standard library is needed. It runs on the machine whose games
it launches (an Arduino UNO Q / VENTUNO Q in desktop mode, or a PC), and only
listens on 127.0.0.1 because it starts programs.

Settings: ~/.config/retro-arcade/config.json (created on first run).
Favourites and play history: ~/.config/retro-arcade/state.json.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import scanner

HERE = Path(__file__).resolve().parent
STATIC = HERE / "static"
CONFIG_DIR = Path(os.environ.get("RETRO_ARCADE_HOME", Path.home() / ".config/retro-arcade"))
CONFIG_FILE = CONFIG_DIR / "config.json"
STATE_FILE = CONFIG_DIR / "state.json"
GAMEMODE_SCRIPT = HERE.parent / "GameMode" / "board-setup" / "gamemode.sh"


# ---------------- config + state ----------------
def load_config() -> dict:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not CONFIG_FILE.exists():
        CONFIG_FILE.write_text(json.dumps(scanner.DEFAULT_CONFIG, indent=2))
    try:
        user = json.loads(CONFIG_FILE.read_text())
    except ValueError as exc:
        print(f"config.json is not valid JSON ({exc}); using defaults", file=sys.stderr)
        user = {}
    cfg = json.loads(json.dumps(scanner.DEFAULT_CONFIG))
    for key, value in user.items():
        if isinstance(value, dict) and isinstance(cfg.get(key), dict):
            cfg[key].update(value)
        else:
            cfg[key] = value
    return cfg


def load_state() -> dict:
    try:
        return json.loads(STATE_FILE.read_text())
    except (OSError, ValueError):
        return {"favorites": [], "played": {}}


def save_state(state: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2))


# ---------------- icons ----------------
ICON_DIRS = ["/usr/share/icons/hicolor", "/usr/local/share/icons/hicolor",
             str(Path.home() / ".local/share/icons/hicolor"),
             "/var/lib/flatpak/exports/share/icons/hicolor",
             str(Path.home() / ".local/share/flatpak/exports/share/icons/hicolor")]
ICON_SIZES = ["256x256", "128x128", "512x512", "96x96", "64x64", "48x48", "scalable"]


def find_icon(game: dict) -> Path | None:
    if game["source"] == "steam":
        for root in scanner.steam_roots():
            cache = root / "appcache" / "librarycache"
            for name in (f"{game['appid']}_library_600x900.jpg", f"{game['appid']}_header.jpg",
                         f"{game['appid']}/library_600x900.jpg", f"{game['appid']}/header.jpg"):
                if (cache / name).is_file():
                    return cache / name
        return None
    icon = game.get("icon") or ""
    if not icon:
        return None
    if os.path.isabs(icon):
        return Path(icon) if Path(icon).is_file() else None
    for base in ICON_DIRS:
        for size in ICON_SIZES:
            for ext in (".png", ".svg"):
                p = Path(base) / size / "apps" / f"{icon}{ext}"
                if p.is_file():
                    return p
    for ext in (".png", ".svg", ".xpm"):
        p = Path("/usr/share/pixmaps") / f"{icon}{ext}"
        if p.is_file():
            return p
    return None


# ---------------- launching ----------------
class Launcher:
    def __init__(self) -> None:
        self.proc: subprocess.Popen | None = None
        self.game: dict | None = None
        self.started = 0.0
        self.lock = threading.Lock()

    def wrap(self, command: list[str]) -> list[str]:
        """Run the game with game mode when it's available."""
        if sys.platform.startswith("linux") and GAMEMODE_SCRIPT.is_file():
            return ["bash", str(GAMEMODE_SCRIPT), "play", *command]
        if shutil.which("gamemoderun"):
            return ["gamemoderun", *command]
        return command

    def launch(self, game: dict, use_gamemode: bool) -> None:
        with self.lock:
            if self.running():
                raise RuntimeError(f"{self.game['name']} is already running")
            if not game["command"]:
                raise RuntimeError(game.get("problem") or "No way to start this game")
            command = self.wrap(game["command"]) if use_gamemode else game["command"]
            kwargs: dict = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL,
                            "stderr": subprocess.DEVNULL, "cwd": game.get("path") or None}
            if os.name == "posix":
                kwargs["start_new_session"] = True  # so Stop can end the whole game
            try:
                self.proc = subprocess.Popen(command, **kwargs)
            except FileNotFoundError:
                raise RuntimeError(f"Program not found: {command[0]}") from None
            self.game, self.started = game, time.time()

    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def status(self) -> dict:
        if self.running():
            return {"running": True, "id": self.game["id"], "name": self.game["name"],
                    "seconds": int(time.time() - self.started)}
        return {"running": False}

    def stop(self) -> None:
        with self.lock:
            if not self.running():
                return
            try:
                if os.name == "posix":
                    os.killpg(self.proc.pid, signal.SIGTERM)
                else:
                    self.proc.terminate()
                self.proc.wait(timeout=5)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                if self.running():
                    if os.name == "posix":
                        os.killpg(self.proc.pid, signal.SIGKILL)
                    else:
                        self.proc.kill()


# ---------------- web server ----------------
class Arcade:
    def __init__(self) -> None:
        self.cfg = load_config()
        self.state = load_state()
        self.games: list[dict] = []
        self.by_id: dict[str, dict] = {}
        self.launcher = Launcher()
        self.rescan()

    def rescan(self) -> None:
        self.cfg = load_config()
        self.games = scanner.scan_all(self.cfg)
        self.by_id = {g["id"]: g for g in self.games}

    def public_games(self) -> list[dict]:
        out = []
        favs = set(self.state.get("favorites", []))
        played = self.state.get("played", {})
        for g in self.games:
            out.append({k: g[k] for k in ("id", "name", "system", "source")} | {
                "favorite": g["id"] in favs,
                "last_played": played.get(g["id"], 0),
                "problem": g.get("problem"),
                "has_icon": find_icon(g) is not None,
            })
        return out


def make_handler(arcade: Arcade):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):  # quiet
            pass

        def send_json(self, data, status=HTTPStatus.OK):
            body = json.dumps(data).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def send_file(self, path: Path):
            data = path.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", mimetypes.guess_type(path.name)[0] or "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "max-age=3600")
            self.end_headers()
            self.wfile.write(data)

        def read_json(self) -> dict:
            length = int(self.headers.get("Content-Length") or 0)
            try:
                return json.loads(self.rfile.read(length) or b"{}")
            except ValueError:
                return {}

        def local_request(self) -> bool:
            # Only pages served by this arcade may launch games (blocks other websites)
            origin = self.headers.get("Origin")
            host = self.headers.get("Host", "")
            return origin is None or origin.endswith("//" + host)

        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/api/games":
                if parse_qs(url.query).get("rescan"):
                    arcade.rescan()
                return self.send_json({"games": arcade.public_games(),
                                       "status": arcade.launcher.status()})
            if url.path == "/api/status":
                return self.send_json(arcade.launcher.status())
            if url.path.startswith("/api/icon/"):
                game = arcade.by_id.get(url.path.rsplit("/", 1)[-1])
                icon = find_icon(game) if game else None
                if icon:
                    return self.send_file(icon)
                return self.send_json({"detail": "no icon"}, HTTPStatus.NOT_FOUND)
            name = "index.html" if url.path in ("/", "") else url.path.lstrip("/")
            path = (STATIC / name).resolve()
            if STATIC.resolve() in path.parents and path.is_file():
                return self.send_file(path)
            self.send_json({"detail": "not found"}, HTTPStatus.NOT_FOUND)

        def do_POST(self):
            if not self.local_request():
                return self.send_json({"detail": "forbidden"}, HTTPStatus.FORBIDDEN)
            url = urlparse(self.path)
            body = self.read_json()
            if url.path == "/api/launch":
                game = arcade.by_id.get(body.get("id", ""))
                if not game:
                    return self.send_json({"detail": "Unknown game"}, HTTPStatus.NOT_FOUND)
                try:
                    arcade.launcher.launch(game, body.get("gamemode", True))
                except RuntimeError as exc:
                    return self.send_json({"detail": str(exc)}, HTTPStatus.CONFLICT)
                arcade.state.setdefault("played", {})[game["id"]] = int(time.time())
                save_state(arcade.state)
                return self.send_json({"ok": True, "status": arcade.launcher.status()})
            if url.path == "/api/stop":
                arcade.launcher.stop()
                return self.send_json({"ok": True})
            if url.path == "/api/favorite":
                gid = body.get("id", "")
                favs = arcade.state.setdefault("favorites", [])
                if gid in favs:
                    favs.remove(gid)
                elif gid in arcade.by_id:
                    favs.append(gid)
                save_state(arcade.state)
                return self.send_json({"ok": True, "favorite": gid in favs})
            self.send_json({"detail": "not found"}, HTTPStatus.NOT_FOUND)

    return Handler


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8090)))
    ap.add_argument("--kiosk", action="store_true", help="open full screen in a browser")
    ap.add_argument("--list", action="store_true", help="print the games found and exit")
    args = ap.parse_args()

    arcade = Arcade()
    if args.list:
        for g in arcade.games:
            note = f"  ({g['problem']})" if g.get("problem") else ""
            print(f"[{g['system']}] {g['name']}  <{g['source']}>{note}")
        print(f"{len(arcade.games)} games. Settings: {CONFIG_FILE}")
        return

    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(arcade))
    url = f"http://127.0.0.1:{args.port}"
    print(f"Retro Arcade: {url}  ({len(arcade.games)} games found)")
    print(f"Settings: {CONFIG_FILE}")
    if args.kiosk:
        open_kiosk(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


def open_kiosk(url: str) -> None:
    for browser, flags in (("chromium", ["--kiosk"]), ("chromium-browser", ["--kiosk"]),
                           ("google-chrome", ["--kiosk"]), ("firefox", ["--kiosk"]),
                           ("firefox-esr", ["--kiosk"])):
        if shutil.which(browser):
            subprocess.Popen([browser, *flags, url], stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
            return
    webbrowser.open(url)


if __name__ == "__main__":
    main()
