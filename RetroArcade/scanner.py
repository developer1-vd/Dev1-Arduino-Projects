"""Find the games installed on this machine.

Sources (each can be turned off in config.json):
- desktop:  Linux app-menu entries in the "Game" category (apt, Flatpak and
            Snap games all register one), e.g. Prism Launcher, SuperTuxKart.
- steam:    installed Steam games (Linux, Windows, macOS), launched through Steam.
- roms:     ROM files in your ROM folders, played with RetroArch or another
            emulator you configure (NES, SNES, Game Boy, Mega Drive, ...).
- windows:  Windows Start Menu shortcuts in a "Games" folder.
- custom:   games you list yourself in config.json.

Every game becomes a dict with an id, name, system, source and a launch
command (an argument list, never run through a shell).
"""

from __future__ import annotations

import configparser
import hashlib
import os
import re
import shlex
import shutil
import sys
from pathlib import Path
from typing import Any

HOME = Path.home()

# ROM folder name -> (display name, file extensions, RetroArch core)
SYSTEMS: dict[str, tuple[str, tuple[str, ...], str]] = {
    "nes":       ("NES", (".nes", ".fds"), "fceumm"),
    "snes":      ("Super Nintendo", (".sfc", ".smc"), "snes9x"),
    "gb":        ("Game Boy", (".gb",), "gambatte"),
    "gbc":       ("Game Boy Color", (".gbc",), "gambatte"),
    "gba":       ("Game Boy Advance", (".gba",), "mgba"),
    "n64":       ("Nintendo 64", (".n64", ".z64", ".v64"), "mupen64plus_next"),
    "genesis":   ("Mega Drive / Genesis", (".md", ".gen", ".smd", ".bin"), "genesis_plus_gx"),
    "megadrive": ("Mega Drive / Genesis", (".md", ".gen", ".smd", ".bin"), "genesis_plus_gx"),
    "mastersystem": ("Master System", (".sms",), "genesis_plus_gx"),
    "gamegear":  ("Game Gear", (".gg",), "genesis_plus_gx"),
    "atari2600": ("Atari 2600", (".a26", ".bin"), "stella"),
    "pce":       ("PC Engine", (".pce",), "mednafen_pce_fast"),
    "psx":       ("PlayStation", (".cue", ".chd", ".pbp"), "pcsx_rearmed"),
    "arcade":    ("Arcade", (".zip",), "fbneo"),
    "dos":       ("DOS", (".exe", ".com", ".bat", ".conf"), "dosbox_pure"),
}

DEFAULT_CONFIG: dict[str, Any] = {
    "sources": {"desktop": True, "steam": True, "roms": True, "windows": True, "custom": True},
    "rom_dirs": ["~/ROMs", "~/roms", "~/RetroPie/roms"],
    # Leave empty to auto-detect RetroArch (native or Flatpak)
    "retroarch": "",
    "retroarch_cores_dir": "",
    # Per-system emulator override: {"nes": ["fceux", "{rom}"]}
    "emulators": {},
    # Games you add yourself: [{"name": "...", "command": ["..."], "system": "PC"}]
    "custom_games": [],
    # Hide games whose name contains any of these (case-insensitive)
    "hide": ["steamworks", "proton", "steam linux runtime"],
}


def game_id(source: str, key: str) -> str:
    return hashlib.sha1(f"{source}:{key}".encode()).hexdigest()[:12]


def _game(source: str, key: str, name: str, system: str, command: list[str], **extra) -> dict:
    return {"id": game_id(source, key), "name": name, "system": system,
            "source": source, "command": command, **extra}


# ---------------- Linux desktop entries ----------------
FIELD_CODE = re.compile(r"%[fFuUdDnNickvm]")


def desktop_dirs() -> list[Path]:
    data_home = Path(os.environ.get("XDG_DATA_HOME", HOME / ".local/share"))
    data_dirs = os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")
    dirs = [data_home / "applications"]
    dirs += [Path(d) / "applications" for d in data_dirs if d]
    dirs += [HOME / ".local/share/flatpak/exports/share/applications",
             Path("/var/lib/flatpak/exports/share/applications"),
             Path("/var/lib/snapd/desktop/applications")]
    seen, out = set(), []
    for d in dirs:
        if d not in seen:
            seen.add(d)
            out.append(d)
    return out


def scan_desktop(own_dirs: list[Path] | None = None) -> list[dict]:
    games: dict[str, dict] = {}
    for folder in own_dirs or desktop_dirs():
        if not folder.is_dir():
            continue
        for f in sorted(folder.glob("*.desktop")):
            if f.name in games:  # earlier dirs win, like the desktop does
                continue
            cp = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                cp.read(f, encoding="utf-8")
            except (configparser.Error, UnicodeDecodeError):
                continue
            if "Desktop Entry" not in cp:
                continue
            e = cp["Desktop Entry"]
            categories = e.get("Categories", "").split(";")
            if "Game" not in categories or e.get("Type", "Application") != "Application":
                continue
            if e.getboolean("NoDisplay", fallback=False) or e.getboolean("Hidden", fallback=False):
                continue
            exec_line = e.get("Exec", "").strip()
            if not exec_line:
                continue
            try:
                command = shlex.split(FIELD_CODE.sub("", exec_line).replace("%%", "%"))
            except ValueError:
                continue
            if not command:
                continue
            games[f.name] = _game("desktop", f.name, e.get("Name", f.stem), "PC", command,
                                  icon=e.get("Icon", ""), path=e.get("Path", "") or None)
    return list(games.values())


# ---------------- Steam ----------------
def steam_roots() -> list[Path]:
    roots = [HOME / ".steam/steam", HOME / ".local/share/Steam",
             HOME / ".var/app/com.valvesoftware.Steam/.local/share/Steam",
             HOME / "Library/Application Support/Steam"]
    if sys.platform == "win32":
        for env in ("PROGRAMFILES(X86)", "PROGRAMFILES"):
            if os.environ.get(env):
                roots.append(Path(os.environ[env]) / "Steam")
    return [r for r in roots if (r / "steamapps").is_dir()]


VDF_PAIR = re.compile(r'"([^"]+)"\s+"([^"]*)"')


def steam_library_dirs(root: Path) -> list[Path]:
    libs = [root / "steamapps"]
    vdf = root / "steamapps" / "libraryfolders.vdf"
    if vdf.is_file():
        for key, value in VDF_PAIR.findall(vdf.read_text(errors="replace")):
            if key == "path":
                p = Path(value.replace("\\\\", "\\")) / "steamapps"
                if p.is_dir() and p not in libs:
                    libs.append(p)
    return libs


def scan_steam(roots: list[Path] | None = None) -> list[dict]:
    games: dict[str, dict] = {}
    for root in roots if roots is not None else steam_roots():
        for lib in steam_library_dirs(root):
            for acf in lib.glob("appmanifest_*.acf"):
                fields = dict(VDF_PAIR.findall(acf.read_text(errors="replace")))
                appid, name = fields.get("appid"), fields.get("name")
                if not appid or not name or appid in games:
                    continue
                games[appid] = _game("steam", appid, name, "Steam",
                                     steam_command(appid), appid=appid)
    return list(games.values())


def steam_command(appid: str) -> list[str]:
    url = f"steam://rungameid/{appid}"
    if sys.platform == "win32":
        return ["cmd", "/c", "start", "", url]
    if sys.platform == "darwin":
        return ["open", url]
    return ["steam", url] if shutil.which("steam") else ["xdg-open", url]


# ---------------- ROMs + RetroArch ----------------
def find_retroarch(configured: str) -> list[str] | None:
    if configured:
        return shlex.split(configured)
    if shutil.which("retroarch"):
        return ["retroarch"]
    if shutil.which("flatpak") and (
            Path("/var/lib/flatpak/app/org.libretro.RetroArch").exists()
            or (HOME / ".local/share/flatpak/app/org.libretro.RetroArch").exists()):
        return ["flatpak", "run", "org.libretro.RetroArch"]
    return None


def core_dirs(configured: str) -> list[Path]:
    dirs = [Path(configured).expanduser()] if configured else []
    dirs += [HOME / ".config/retroarch/cores",
             HOME / ".var/app/org.libretro.RetroArch/config/retroarch/cores",
             Path("/usr/lib/libretro"), Path("/usr/lib/aarch64-linux-gnu/libretro"),
             Path("/usr/lib/x86_64-linux-gnu/libretro"), Path("/usr/local/lib/libretro")]
    return [d for d in dirs if d.is_dir()]


def find_core(core: str, dirs: list[Path]) -> Path | None:
    for d in dirs:
        for ext in (".so", ".dll", ".dylib"):
            p = d / f"{core}_libretro{ext}"
            if p.is_file():
                return p
    return None


def scan_roms(cfg: dict) -> list[dict]:
    retroarch = find_retroarch(cfg.get("retroarch", ""))
    cores = core_dirs(cfg.get("retroarch_cores_dir", ""))
    emulators: dict[str, list[str]] = cfg.get("emulators", {})
    games = []
    for rom_dir in cfg.get("rom_dirs", []):
        base = Path(rom_dir).expanduser()
        if not base.is_dir():
            continue
        for sys_dir in sorted(p for p in base.iterdir() if p.is_dir()):
            key = sys_dir.name.lower()
            if key not in SYSTEMS:
                continue
            label, exts, core = SYSTEMS[key]
            for rom in sorted(sys_dir.rglob("*")):
                if not rom.is_file() or rom.suffix.lower() not in exts:
                    continue
                command, problem = None, None
                if key in emulators:
                    command = [a.replace("{rom}", str(rom)) for a in emulators[key]]
                elif retroarch:
                    core_path = find_core(core, cores)
                    if core_path:
                        command = [*retroarch, "-L", str(core_path), str(rom)]
                    else:
                        problem = (f"RetroArch core '{core}' not installed "
                                   f"(install it from RetroArch's Online Updater)")
                else:
                    problem = "RetroArch not installed (or set an emulator in config.json)"
                games.append(_game("roms", str(rom), _rom_title(rom), label, command or [],
                                   problem=problem))
    return games


def _rom_title(rom: Path) -> str:
    # "Super Game (USA) [!].sfc" -> "Super Game"
    title = re.sub(r"\s*[\(\[].*?[\)\]]", "", rom.stem).strip()
    return title or rom.stem


# ---------------- Windows Start Menu ----------------
def scan_windows() -> list[dict]:
    if sys.platform != "win32":
        return []
    games = []
    for env in ("APPDATA", "PROGRAMDATA"):
        base = os.environ.get(env)
        if not base:
            continue
        menu = Path(base) / "Microsoft/Windows/Start Menu/Programs"
        for lnk in menu.rglob("*.lnk"):
            if "game" in str(lnk.parent).lower():
                games.append(_game("windows", str(lnk), lnk.stem, "PC",
                                   ["cmd", "/c", "start", "", str(lnk)]))
    return games


# ---------------- custom ----------------
def scan_custom(cfg: dict) -> list[dict]:
    games = []
    for i, g in enumerate(cfg.get("custom_games", [])):
        cmd = g.get("command")
        if isinstance(cmd, str):
            cmd = shlex.split(cmd)
        if not g.get("name") or not cmd:
            continue
        games.append(_game("custom", f"{i}:{g['name']}", g["name"], g.get("system", "PC"),
                           [os.path.expanduser(a) for a in cmd], path=g.get("cwd")))
    return games


# ---------------- all ----------------
def scan_all(cfg: dict) -> list[dict]:
    src = cfg.get("sources", {})
    games: list[dict] = []
    if src.get("desktop", True):
        games += scan_desktop()
    if src.get("steam", True):
        games += scan_steam()
    if src.get("roms", True):
        games += scan_roms(cfg)
    if src.get("windows", True):
        games += scan_windows()
    if src.get("custom", True):
        games += scan_custom(cfg)
    hide = [h.lower() for h in cfg.get("hide", [])]
    games = [g for g in games if not any(h in g["name"].lower() for h in hide)]
    games.sort(key=lambda g: (g["system"] != "PC", g["system"], g["name"].lower()))
    return games
