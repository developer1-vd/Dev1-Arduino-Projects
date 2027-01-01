# Mouse LEDs (Arduino UNO Q)

Three LEDs on a breadboard, controlled by a USB mouse plugged into the
Arduino UNO Q, with the UNO Q powered from an ELEGOO Power MB V2.

| Mouse | LEDs |
|---|---|
| **Left click** | LED 1 (pin D2) turns on; click again to turn it off |
| **Middle click** (press the wheel) | LED 2 (pin D3) turns on / off |
| **Right click** | LED 3 (pin D4) turns on / off |
| **Scroll** (either way) | LED 2 flashes while you scroll, and for 1.5 s after; then it goes back to on or off as before |

## Parts

- Arduino UNO Q
- ELEGOO Power MB V2 (breadboard power module) + its power adapter (7–9 V DC barrel plug, e.g. 9 V 1 A)
- ELEGOO breadboard (830 points)
- 3 LEDs and 3 × 220 Ω resistors (red-red-brown)
- Jumper wires (male-to-male)
- USB mouse + a **USB-C OTG adapter** (USB-C plug → USB-A socket), or a USB-C hub

## ⚠️ Read first: power

The UNO Q's specification asks for **5 V, 3 A**. The ELEGOO Power MB V2 gives
at most about **0.7 A**. Powering the UNO Q from it works only while the board
uses little power, and **it may not boot, or may restart** when it gets busy
(starting an App Lab app, the mouse plugged in, Wi-Fi). That isn't a fault in
your wiring, it's the module's limit.

- **If the UNO Q keeps restarting or won't start:** power it with a 5 V 3 A
  USB-C supply through a USB-C hub that has a power-input port (USB-C PD),
  and plug the mouse into the hub. Keep the Power MB V2 for the breadboard
  only (or leave it out: the LEDs are powered by the UNO Q's pins anyway),
  and keep the **GND** wire between the boards.
- **Never** power the UNO Q from the Power MB V2 and a USB-C power supply at
  the same time.
- Set the Power MB V2 jumpers to **5 V**, not 3.3 V, on the rail that feeds
  the UNO Q, and check with a multimeter before connecting the board if you
  have one.

## Wiring

![Wiring diagram: UNO Q 5V and GND to the breadboard rails from the Power MB V2; D2, D3 and D4 through 220 Ω resistors to three LEDs whose short legs go to the – rail; mouse on the UNO Q's USB-C through an OTG adapter](wiring.svg)

[Full-size PNG](wiring.png). The UNO Q is drawn from Arduino's official
pinout, top view with the USB-C port at the top: **5V** and **GND** are on the
left edge (power header), **D2, D3, D4** near the bottom of the right edge
(digital header). Where the LEDs sit on the breadboard doesn't matter, only
which pin goes to which LED (D2 → LED 1, D3 → LED 2, D4 → LED 3).

<details>
<summary>Text version of the diagram</summary>

```
                     ELEGOO BREADBOARD
   ┌──────────────────────────────────────────────────────────────┐
   │ + rail (red)  ════════════════════════════════════════  5V   │◄── Power MB V2
   │ – rail (blue) ════════════════════════════════════════  GND  │    (jumpers on 5V,
   │                                                              │     9 V adapter
   │   D2 ──[220Ω]──►|── LED 1 ──┐                                │     in its barrel jack)
   │   D3 ──[220Ω]──►|── LED 2 ──┤                                │
   │   D4 ──[220Ω]──►|── LED 3 ──┴──── – rail (GND)               │
   │            long leg (+) │ short leg (–)                      │
   └──────────────────────────────────────────────────────────────┘

   UNO Q 5V pin  ── red wire ──►  + rail (5V)
   UNO Q GND pin ── black wire ─►  – rail (GND)
   UNO Q USB-C   ── OTG adapter ─► USB mouse
```

</details>

Step by step:

1. **Power module.** Push the Power MB V2 onto one end of the breadboard so
   its pins go into the power rails (red **+** to the red rail). Set its
   jumpers to **5V**. Leave its switch **off** for now.
2. **LEDs.** For each LED, put it across the breadboard's middle gap. The
   **long leg (+)** goes towards the resistor, the **short leg (–)** to the
   blue **–** rail (with a short wire if it doesn't reach).
3. **Resistors.** One 220 Ω resistor per LED, from the LED's long leg to an
   empty row.
4. **Signal wires.** From the UNO Q's **D2** to LED 1's resistor row, **D3**
   to LED 2's, **D4** to LED 3's.
5. **Power wires.** UNO Q **GND** pin → blue **–** rail. UNO Q **5V** pin →
   red **+** rail.
6. **Mouse.** Plug the OTG adapter into the UNO Q's USB-C port and the mouse
   into the adapter (you can do this later, after it starts).
7. Plug the 9 V adapter into the Power MB V2 and switch it **on**. The UNO Q
   starts (give it about a minute).

The LEDs blink once each, 1 → 2 → 3, every time the app starts, which also
tests the wiring.

## Software (once)

The UNO Q reads the mouse on its Linux side and the sketch drives the LEDs.
App Lab apps can't read a mouse directly (App Lab doesn't let apps open input
devices), so there are two parts:

| Part | Where | Does |
|---|---|---|
| [`MouseLEDsApp/`](MouseLEDsApp/) | App Lab app | The sketch drives the LEDs; its Python receives the mouse events |
| [`board/mouse_to_leds.py`](board/mouse_to_leds.py) | The board's Linux, as a service | Reads the mouse and sends each click and scroll to the app |

1. **App.** Import [`MouseLEDsApp.zip`](MouseLEDsApp.zip) into App Lab
   (GitHub's **Download raw file**, then **Import app**). Press **Run**, then
   turn on **Run at startup** (▼ next to the app name), so it starts at every
   power-on.
2. **Mouse reader.** Open a terminal on the board (`adb shell` over USB,
   `ssh arduino@<board IP>`, or the board's desktop) and run:
   ```bash
   git clone https://github.com/developer1-vd/Dev1-Arduino-Projects.git
   ```
   ```bash
   cd Dev1-Arduino-Projects/MouseLEDs/board && ./install.sh
   ```
   It installs a small service that starts at every power-on and waits for a
   mouse, so you can plug the mouse in any time after the board is on.

Check it works:

- `journalctl -u mouse-leds -f` shows `Mouse connected: …` and each click.
- Without a mouse: open `http://<board IP>:8770` in a browser for test
  buttons that do the same as the mouse.
- `python3 mouse_to_leds.py --print` (in `board/`) prints the mouse events
  without sending them.

## Changing it

In `MouseLEDsApp/sketch/sketch.ino`:

- `LED_PINS` — which pins the LEDs use.
- Clicks toggle (click again to turn off). To keep a LED on until you press
  something else, change `ledOn[i] = !ledOn[i];` to `ledOn[i] = true;`.
- `FLASH_EVERY_MS` (blink speed) and `FLASH_FOR_MS` (how long it keeps
  flashing after you stop scrolling).

After changing the sketch, press **Run** in App Lab again.

## Troubleshooting

| Problem | Fix |
|---|---|
| UNO Q doesn't start, or restarts | The Power MB V2 can't give enough current: see **Read first: power** above. |
| LEDs never light, not even the start-up blink | Check each LED's direction (long leg towards the resistor), and that the short legs reach the **–** rail connected to the UNO Q's GND. |
| Start-up blink works, mouse does nothing | `journalctl -u mouse-leds -f`: if it says "Waiting for a mouse", try the mouse in another adapter/hub; if it says it can't reach the app, check the app is running in App Lab. |
| "No permission to read /dev/input/…" | Run `./install.sh` again (it adds the input group), or reboot the board once. |
| Scroll flashes the LED for too long or too short | Change `FLASH_FOR_MS`. |

The test page on port 8770 has no password, so anyone on your network can
press its buttons; it only controls these LEDs.

## Files

| File | Role |
|---|---|
| `MouseLEDsApp/sketch/sketch.ino` | LEDs: toggles on clicks, flashing on scroll |
| `MouseLEDsApp/python/main.py` | Receives mouse events on port 8770, passes them to the sketch; test page |
| `board/mouse_to_leds.py` | Reads the mouse on the board's Linux (no extra packages needed) |
| `board/install.sh` | Starts the mouse reader automatically at power-on |
| `wiring.svg`, `wiring.png` | Wiring diagram (`tools/make_wiring.py` regenerates the SVG) |
| `tests/` | Mouse reader tests: `python3 -m unittest discover tests` |
