# Mouse LEDs (App Lab app)

Part of [Mouse LEDs](../README.md): left click → LED 1 (D2), middle click →
LED 2 (D3), right click → LED 3 (D4), scroll → LED 2 flashes.

The mouse is read by `board/mouse_to_leds.py` on the board, which sends
events to this app on port 8770. See the main README for wiring, the power
warning and setup. Open `http://<board IP>:8770` for test buttons.
