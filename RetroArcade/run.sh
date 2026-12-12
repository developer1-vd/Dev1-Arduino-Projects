#!/usr/bin/env bash
# Start Retro Arcade. Add --kiosk to open it full screen, --list to just list games.
cd "$(dirname "$0")"
exec python3 arcade.py "$@"
