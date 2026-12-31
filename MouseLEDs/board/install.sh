#!/usr/bin/env bash
# Run mouse_to_leds.py automatically on the UNO Q, from power-on.
#   ./install.sh            install and start the service
#   ./install.sh remove     stop and remove it
# Run it on the board as the "arduino" user; it asks for sudo.
set -euo pipefail

SERVICE=/etc/systemd/system/mouse-leds.service
SCRIPT="$(cd "$(dirname "$0")" && pwd)/mouse_to_leds.py"
USER_NAME="${SUDO_USER:-$(id -un)}"

if [ "${1:-}" = "remove" ]; then
  sudo systemctl disable --now mouse-leds.service 2>/dev/null || true
  sudo rm -f "$SERVICE"
  sudo systemctl daemon-reload
  echo "Removed the mouse-leds service."
  exit 0
fi

[ -f "$SCRIPT" ] || { echo "mouse_to_leds.py not found next to install.sh" >&2; exit 1; }
command -v python3 >/dev/null || { echo "python3 is needed" >&2; exit 1; }

echo "Allowing $USER_NAME to read mice (input group)…"
sudo usermod -aG input "$USER_NAME"

echo "Installing $SERVICE…"
sudo tee "$SERVICE" >/dev/null <<UNIT
[Unit]
Description=Send USB mouse clicks to the Mouse LEDs App Lab app
After=network.target

[Service]
User=$USER_NAME
SupplementaryGroups=input
ExecStart=/usr/bin/python3 $SCRIPT
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

sudo systemctl daemon-reload
sudo systemctl enable --now mouse-leds.service
echo
echo "Done. It starts at every power-on and waits for a mouse."
echo "Watch it:   journalctl -u mouse-leds -f"
echo "Remove it:  ./install.sh remove"
