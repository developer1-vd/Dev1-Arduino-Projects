# Retro Arcade

A retro-style game launcher for the games **installed on the machine it runs
on**: the Arduino UNO Q / VENTUNO Q in desktop mode, or a Linux, Windows or
macOS PC. It finds the games, shows them as a neon arcade menu, and starts
them. Use a game controller, the keyboard or the mouse.


## What it finds

| Source | What | Notes |
|---|---|---|
| **App menu** (Linux) | Every installed program in the "Game" category: apt packages, Flatpak and Snap games, Prism Launcher (Minecraft), cloud-gaming shortcuts from [GameMode](../GameMode/board-setup/) | Uses the programs' own icons |
| **Steam** | Installed Steam games on Linux, Windows and macOS, including extra library folders | Starts them through Steam; uses Steam's cover art |
| **ROMs** | Files in `~/ROMs/<system>/` (also `~/roms`, `~/RetroPie/roms`) | Played with RetroArch; see below |
| **Windows Start Menu** | Shortcuts in a Start Menu folder with "Games" in its name | Windows only |
| **Your own** | Anything you list in the settings | Any command |

It only starts programs that are already installed; it doesn't download
games.

## Run it

Only Python 3 is needed (no packages to install):

```bash
./run.sh
```

Then open <http://127.0.0.1:8090>. Or open it full screen, like an arcade
cabinet:

```bash
./run.sh --kiosk
```

To see what it found without opening the menu:

```bash
./run.sh --list
```

On Windows, run `python arcade.py` (or `python arcade.py --kiosk`).

## Controls

| Action | Keyboard | Controller |
|---|---|---|
| Move | Arrow keys | D-pad / left stick |
| Play | Enter / Space / click | A or Start |
| Favourite | F | Y |
| Change system (All, Favourites, Recent, NES, ...) | Tab / Shift+Tab | LB / RB |
| Search | / | — |
| Look for games again | R or **⟳ RESCAN** | — |

While a game runs, the menu shows **NOW PLAYING** with a **STOP GAME** button.
Quitting the game normally brings you back.

## Retro games (ROMs) with RetroArch

1. Install RetroArch: `sudo apt install retroarch`, or the Flatpak
   `org.libretro.RetroArch`. On the UNO Q / VENTUNO Q use the ARM64 version
   (both of those are).
2. Install the cores (emulators) you need from RetroArch's **Online Updater →
   Core Downloader**.
3. Put your ROMs in folders named after the system:

   | Folder | System | Core |
   |---|---|---|
   | `~/ROMs/nes` | NES | fceumm |
   | `~/ROMs/snes` | Super Nintendo | snes9x |
   | `~/ROMs/gb`, `gbc`, `gba` | Game Boy / Color / Advance | gambatte, mgba |
   | `~/ROMs/n64` | Nintendo 64 | mupen64plus_next |
   | `~/ROMs/genesis` (or `megadrive`), `mastersystem`, `gamegear` | Sega | genesis_plus_gx |
   | `~/ROMs/atari2600` | Atari 2600 | stella |
   | `~/ROMs/pce` | PC Engine | mednafen_pce_fast |
   | `~/ROMs/psx` | PlayStation | pcsx_rearmed |
   | `~/ROMs/arcade` | Arcade | fbneo |
   | `~/ROMs/dos` | DOS | dosbox_pure |

4. Press **⟳ RESCAN**. A game whose core is missing is greyed out and says
   which core to install.

Only use ROMs of games you own.

## Settings

`~/.config/retro-arcade/config.json` (created on first run):

```json
{
  "sources": {"desktop": true, "steam": true, "roms": true, "windows": true, "custom": true},
  "rom_dirs": ["~/ROMs", "~/roms", "~/RetroPie/roms"],
  "retroarch": "",
  "retroarch_cores_dir": "",
  "emulators": {"nes": ["fceux", "{rom}"]},
  "custom_games": [
    {"name": "My Game", "command": ["~/games/mygame/start.sh"], "system": "PC"}
  ],
  "hide": ["steamworks", "proton", "steam linux runtime"]
}
```

- `retroarch`: leave empty to find it automatically, or give the command,
  e.g. `"flatpak run org.libretro.RetroArch"`.
- `emulators`: use another emulator for a system; `{rom}` is the ROM file.
- `custom_games`: add anything; `command` is a list (or one string).
- `hide`: hide games whose name contains any of these words.

Favourites and the Recent list are kept in `~/.config/retro-arcade/state.json`.

## On the UNO Q / VENTUNO Q

- Run it on the board's desktop (single-board-computer mode: monitor,
  keyboard/mouse or a USB/Bluetooth controller). It runs on the board's own
  Linux, not as an App Lab app: App Lab apps can't start desktop programs.
- If [GameMode](../GameMode/board-setup/) is in this repository next to it,
  every game starts with game mode on (`gamemode.sh play`), and turns it off
  when the game ends. Otherwise it uses `gamemoderun` if installed.
- The board is ARM64: x86_64 PC games (and Windows games) don't run on it.
  Retro games through RetroArch, ARM64 Linux games, Minecraft Java through
  Prism Launcher and the cloud-gaming shortcuts from GameMode do.
- Start it automatically when the desktop starts: add a
  `~/.config/autostart/retro-arcade.desktop` file with
  `Exec=/full/path/to/RetroArcade/run.sh --kiosk`.

## Safety

- The menu only listens on `127.0.0.1` (this machine), and refuses launch
  requests from other websites.
- It only starts games it found or that you listed in the settings; commands
  never go through a shell.

## Files

| File | Role |
|---|---|
| `arcade.py` | Web server, launching and stopping games, favourites |
| `scanner.py` | Finds the installed games |
| `static/` | The arcade menu (page, styles, controller support) |
| `tests/` | Scanner tests: `python3 -m unittest discover tests` |
