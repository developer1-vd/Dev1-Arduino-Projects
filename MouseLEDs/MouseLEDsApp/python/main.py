"""Mouse LEDs - Python side of the App Lab app.

App Lab apps can't open the mouse themselves, so board/mouse_to_leds.py runs
on the board's Linux, reads the mouse and sends each event here:

    POST http://127.0.0.1:8770/event   {"event": "left" | "middle" | "right" | "scroll"}

This passes it to the sketch through the Bridge. Opening
http://<board>:8770 in a browser also shows buttons to test the LEDs
without a mouse.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from arduino.app_utils import App, Bridge

PORT = 8770
EVENTS = {"left": 1, "middle": 2, "right": 3, "scroll": 4}

TEST_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mouse LEDs</title>
<style>
  body { font: 18px system-ui, sans-serif; background: #111; color: #eee; text-align: center; padding: 24px; }
  button { font: inherit; padding: 14px 20px; margin: 6px; border-radius: 10px; border: 0;
           background: #00979d; color: #fff; cursor: pointer; }
  p { color: #aaa; }
</style></head><body>
<h1>Mouse LEDs</h1>
<p>Test the LEDs without a mouse:</p>
<button data-e="left">Left click (LED 1)</button>
<button data-e="middle">Middle click (LED 2)</button>
<button data-e="right">Right click (LED 3)</button>
<button data-e="scroll">Scroll (flash LED 2)</button>
<p id="out"></p>
<script>
for (const b of document.querySelectorAll("button")) {
  b.onclick = async () => {
    const r = await fetch("/event", { method: "POST", headers: { "Content-Type": "application/json" },
                                      body: JSON.stringify({ event: b.dataset.e }) });
    document.getElementById("out").textContent = r.ok ? "Sent: " + b.dataset.e : "Error " + r.status;
  };
}
</script></body></html>"""


def send_to_sketch(name: str) -> None:
    print(f"mouse: {name}", flush=True)
    Bridge.call("mouse_event", EVENTS[name])


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def reply(self, status: int, body: bytes, ctype: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            return self.reply(200, TEST_PAGE.encode(), "text/html; charset=utf-8")
        self.reply(404, b'{"detail": "not found"}')

    def do_POST(self):
        if self.path != "/event":
            return self.reply(404, b'{"detail": "not found"}')
        try:
            length = int(self.headers.get("Content-Length") or 0)
            name = json.loads(self.rfile.read(length) or b"{}").get("event")
        except ValueError:
            name = None
        if name not in EVENTS:
            return self.reply(400, b'{"detail": "event must be left, middle, right or scroll"}')
        try:
            send_to_sketch(name)
        except Exception as exc:  # the sketch may still be starting
            return self.reply(503, json.dumps({"detail": str(exc)}).encode())
        self.reply(200, b'{"ok": true}')


def serve() -> None:
    # 0.0.0.0 inside the container; App Lab maps port 8770 to the board
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


threading.Thread(target=serve, daemon=True).start()
print(f"Mouse LEDs: waiting for mouse events on port {PORT}.")
print("Start board/mouse_to_leds.py on the board if it isn't running as a service.", flush=True)
App.run()
