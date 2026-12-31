"""Tests for board/mouse_to_leds.py. Run:  python3 -m unittest discover tests"""

import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "board"))
import mouse_to_leds as m  # noqa: E402

DEVICES = """\
I: Bus=0011 Vendor=0001 Product=0001 Version=ab41
N: Name="AT Translated Set 2 keyboard"
H: Handlers=sysrq kbd leds event0
B: EV=120013

I: Bus=0003 Vendor=046d Product=c077 Version=0111
N: Name="Logitech USB Optical Mouse"
H: Handlers=mouse0 event3
B: EV=17

I: Bus=0003 Vendor=1234 Product=5678 Version=0111
N: Name="Wireless Receiver Mouse"
H: Handlers=event5 mouse1
B: EV=17
"""


def ev(etype, code, value):
    return m.EVENT.pack(0, 0, etype, code, value)


SYN = ev(0, 0, 0)


class MouseTests(unittest.TestCase):
    def test_find_mice_ignores_keyboard(self):
        self.assertEqual(m.find_mice(DEVICES), {
            "/dev/input/event3": "Logitech USB Optical Mouse",
            "/dev/input/event5": "Wireless Receiver Mouse",
        })

    def test_buttons_on_press_only(self):
        data = (ev(m.EV_KEY, m.BTN_LEFT, 1) + SYN + ev(m.EV_KEY, m.BTN_LEFT, 0) + SYN +
                ev(m.EV_KEY, m.BTN_MIDDLE, 1) + ev(m.EV_KEY, m.BTN_RIGHT, 1) +
                ev(m.EV_KEY, m.BTN_RIGHT, 0))
        self.assertEqual(m.decode(data, {}), ["left", "middle", "right"])

    def test_scroll_is_rate_limited(self):
        wheel = {}
        burst = ev(m.EV_REL, m.REL_WHEEL, 1) * 5 + ev(m.EV_REL, m.REL_WHEEL, -1)
        self.assertEqual(m.decode(burst, wheel), ["scroll"])
        wheel["last"] = time.monotonic() - 1
        self.assertEqual(m.decode(ev(m.EV_REL, m.REL_WHEEL, -1), wheel), ["scroll"])

    def test_mouse_movement_is_ignored(self):
        data = ev(m.EV_REL, 0, 5) + ev(m.EV_REL, 1, -3) + SYN  # REL_X, REL_Y
        self.assertEqual(m.decode(data, {}), [])

    def test_run_reads_a_device_file(self):
        sent = []

        class FakeSender:
            def send(self, event):
                sent.append(event)

        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(ev(m.EV_KEY, m.BTN_RIGHT, 1) + ev(m.EV_REL, m.REL_WHEEL, 1) +
                    ev(m.EV_KEY, m.BTN_LEFT, 1))
        try:
            m.run(FakeSender(), "/nonexistent", f.name)
        finally:
            Path(f.name).unlink()
        self.assertEqual(sent, ["right", "scroll", "left"])


if __name__ == "__main__":
    unittest.main()
