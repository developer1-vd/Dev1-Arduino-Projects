#!/usr/bin/env python3
"""Read a USB mouse on the UNO Q's Linux and send its clicks to the Mouse LEDs app.

    python3 mouse_to_leds.py            run (waits for a mouse to be plugged in)
    python3 mouse_to_leds.py --print    only print the events, send nothing

Left, middle and right clicks and the scroll wheel are sent to the App Lab
app at http://127.0.0.1:8770/event. Mice can be plugged in or out at any
time. Needs permission to read /dev/input: run it as a member of the
"input" group (install.sh sets that up), or with sudo.

Only Python's standard library is used.
"""

from __future__ import annotations

import argparse
import errno
import json
import os
import re
import select
import struct
import sys
import time
import urllib.error
import urllib.request

# Linux input event: struct timeval (two longs), __u16 type, __u16 code, __s32 value
EVENT = struct.Struct("llHHi")
EV_KEY, EV_REL = 0x01, 0x02
BTN_LEFT, BTN_RIGHT, BTN_MIDDLE = 0x110, 0x111, 0x112
REL_WHEEL = 0x08

BUTTONS = {BTN_LEFT: "left", BTN_MIDDLE: "middle", BTN_RIGHT: "right"}
SCROLL_EVERY_S = 0.1  # send at most 10 scroll events a second


def find_mice(devices_text: str) -> dict[str, str]:
    """From /proc/bus/input/devices, return {"/dev/input/eventN": "mouse name"}."""
    mice = {}
    for block in devices_text.strip().split("\n\n"):
        name = re.search(r'^N: Name="(.*)"$', block, re.M)
        handlers = re.search(r"^H: Handlers=(.*)$", block, re.M)
        if not handlers:
            continue
        parts = handlers.group(1).split()
        event = next((p for p in parts if re.fullmatch(r"event\d+", p)), None)
        if event and any(re.fullmatch(r"mouse\d+", p) for p in parts):
            mice[f"/dev/input/{event}"] = name.group(1) if name else event
    return mice


def decode(data: bytes, wheel_state: dict) -> list[str]:
    """Turn raw input events into "left"/"middle"/"right"/"scroll"."""
    out = []
    for i in range(0, len(data) - EVENT.size + 1, EVENT.size):
        _, _, etype, code, value = EVENT.unpack_from(data, i)
        if etype == EV_KEY and code in BUTTONS and value == 1:  # 1 = pressed
            out.append(BUTTONS[code])
        elif etype == EV_REL and code == REL_WHEEL and value != 0:
            now = time.monotonic()
            if now - wheel_state.get("last", 0) >= SCROLL_EVERY_S:
                wheel_state["last"] = now
                out.append("scroll")
    return out


class Sender:
    def __init__(self, url: str, dry_run: bool) -> None:
        self.url = url
        self.dry_run = dry_run
        self.last_error = 0.0

    def send(self, event: str) -> None:
        print(f"{time.strftime('%H:%M:%S')} {event}", flush=True)
        if self.dry_run:
            return
        req = urllib.request.Request(self.url, data=json.dumps({"event": event}).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req, timeout=2).read()
        except (urllib.error.URLError, OSError) as exc:
            if time.monotonic() - self.last_error > 10:  # don't flood the log
                self.last_error = time.monotonic()
                print(f"  Couldn't reach the Mouse LEDs app ({exc}). Is it running in App Lab?",
                      file=sys.stderr, flush=True)


def run(sender: Sender, devices_file: str, fixed_device: str | None) -> None:
    open_fds: dict[int, str] = {}
    wheel: dict = {}
    last_scan = 0.0
    warned_none = False
    while True:
        now = time.monotonic()
        if now - last_scan > 2:  # look for newly plugged mice
            last_scan = now
            if fixed_device:
                wanted = {fixed_device: fixed_device}
            else:
                try:
                    with open(devices_file) as f:
                        wanted = find_mice(f.read())
                except OSError:
                    wanted = {}
            current = set(open_fds.values())
            for path, name in wanted.items():
                if path in current:
                    continue
                try:
                    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
                except PermissionError:
                    sys.exit(f"No permission to read {path}. Run install.sh (adds the input "
                             "group), or run this with sudo.")
                except OSError:
                    continue
                open_fds[fd] = path
                warned_none = False
                print(f"Mouse connected: {name} ({path})", flush=True)
            if not open_fds and not warned_none:
                warned_none = True
                print("Waiting for a mouse to be plugged in…", flush=True)

        if not open_fds:
            time.sleep(0.5)
            continue
        ready, _, _ = select.select(list(open_fds), [], [], 0.5)
        for fd in ready:
            try:
                data = os.read(fd, EVENT.size * 64)
            except OSError as exc:
                if exc.errno in (errno.ENODEV, errno.EIO):  # unplugged
                    print(f"Mouse disconnected ({open_fds[fd]})", flush=True)
                    os.close(fd)
                    del open_fds[fd]
                    continue
                raise
            if not data:  # only a regular file (used in tests) reaches its end
                os.close(fd)
                del open_fds[fd]
                if fixed_device:
                    return
                continue
            for event in decode(data, wheel):
                sender.send(event)


def main() -> None:
    ap = argparse.ArgumentParser(description="Send USB mouse clicks to the Mouse LEDs app.")
    ap.add_argument("--url", default="http://127.0.0.1:8770/event", help="the app's event address")
    ap.add_argument("--print", dest="dry_run", action="store_true", help="only print events")
    ap.add_argument("--device", help="read this input device (e.g. /dev/input/event3) only")
    ap.add_argument("--devices-file", default="/proc/bus/input/devices", help=argparse.SUPPRESS)
    args = ap.parse_args()
    try:
        run(Sender(args.url, args.dry_run), args.devices_file, args.device)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
