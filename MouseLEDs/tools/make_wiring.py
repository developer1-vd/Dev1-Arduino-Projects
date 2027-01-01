"""Generate wiring.svg for Mouse LEDs.  Run: python3 tools/make_wiring.py wiring.svg"""
import sys

W, H = 1200, 860
out = []
A = out.append

def rect(x, y, w, h, fill, stroke="none", sw=0, rx=0, extra=""):
    A(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

def text(x, y, s, size=15, fill="#222", anchor="start", weight="normal", extra=""):
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    A(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}" {extra}>{s}</text>')

def wire(points, color, width=5):
    d = " ".join(f"{x},{y}" for x, y in points)
    A(f'<polyline points="{d}" fill="none" stroke="#222" stroke-width="{width+2}" stroke-linecap="round" stroke-linejoin="round" opacity=".35"/>')
    A(f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>')
    for x, y in (points[0], points[-1]):
        A(f'<circle cx="{x}" cy="{y}" r="4.5" fill="#333"/>')

A(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Helvetica, Arial, sans-serif">')
rect(0, 0, W, H, "#f7f7f4")
text(W/2, 38, "Mouse LEDs — wiring", 26, anchor="middle", weight="bold")
text(W/2, 62, "Arduino UNO Q · ELEGOO Power MB V2 · breadboard · 3 LEDs · USB mouse", 15, "#555", "middle")

# ---------------- breadboard ----------------
BX, BY, BW, BH = 60, 440, 1090, 350
rect(BX, BY, BW, BH, "#fdfdfb", "#c9c7bd", 2, 10)
TOP_P, TOP_N = 465, 487          # top rails (+ red, – blue)
BOT_P, BOT_N = 745, 767          # bottom rails
ROWS_UP = [525, 545, 565, 585, 605]      # a-e
ROWS_LO = [655, 675, 695, 715, 735 - 10] # f-j (last nudged above bottom rail)
ROWS_LO = [645, 665, 685, 705, 725]
GAP_Y = 625
COLS = list(range(220, 1131, 20))
for y, c in ((TOP_P, "#d33"), (TOP_N, "#2a5bd7"), (BOT_P, "#d33"), (BOT_N, "#2a5bd7")):
    A(f'<line x1="{BX+150}" y1="{y-11 if c=="#d33" else y+11}" x2="{BX+BW-15}" y2="{y-11 if c=="#d33" else y+11}" stroke="{c}" stroke-width="2"/>')
    for x in COLS:
        rect(x-3, y-3, 6, 6, "#b9b6aa", rx=1)
for x in (BX+BW-10,):
    pass
text(BX+BW-8, TOP_P+5, "+", 16, "#d33", "end", "bold"); text(BX+BW-8, TOP_N+6, "–", 16, "#2a5bd7", "end", "bold")
text(BX+BW-8, BOT_P+5, "+", 16, "#d33", "end", "bold"); text(BX+BW-8, BOT_N+6, "–", 16, "#2a5bd7", "end", "bold")
rect(BX+150, GAP_Y-8, BW-165, 16, "#ecebe5")
for y in ROWS_UP + ROWS_LO:
    for x in COLS:
        rect(x-3, y-3, 6, 6, "#b9b6aa", rx=1)
for i, y in enumerate(ROWS_UP + ROWS_LO):
    text(206, y+4, "abcdefghij"[i], 11, "#999", "end")

# ---------------- Power MB V2 ----------------
MX, MY, MW, MH = 75, 395, 140, 420
rect(MX, MY, MW, MH, "#1f5fb3", "#13427f", 2, 8)
text(MX+MW/2, MY+28, "ELEGOO", 15, "#fff", "middle", "bold")
text(MX+MW/2, MY+46, "Power MB V2", 14, "#fff", "middle")
for jy, lbl in ((TOP_P+11, "5V ◄ jumper"), (BOT_P+11, "5V ◄ jumper")):
    rect(MX+20, jy-16, 26, 14, "#111", rx=2); rect(MX+22, jy-14, 10, 10, "#ffd23f")
    text(MX+52, jy-5, lbl, 11, "#fff")
rect(MX+30, MY+150, 80, 34, "#0e3566", rx=4); text(MX+70, MY+172, "ON / OFF", 12, "#fff", "middle")
# barrel jack + adapter
rect(MX-5, MY+230, 45, 40, "#222", rx=4)
A(f'<path d="M {MX-5} {MY+250} C {MX-60} {MY+250}, {MX-40} {MY+330}, {MX-30} {MY+380}" fill="none" stroke="#222" stroke-width="6"/>')
rect(MX-62, MY+380, 64, 44, "#333", rx=6)
text(MX-30, MY+400, "9 V DC", 12, "#fff", "middle", "bold"); text(MX-30, MY+416, "adapter", 11, "#ddd", "middle")
text(MX+MW/2, MY+MH-14, "pins sit in the rails", 11, "#cfe0ff", "middle")

# ---------------- UNO Q ----------------
UX, UY, UW, UH = 300, 95, 620, 220
rect(UX, UY, UW, UH, "#00595f", "#003c40", 2, 14)
text(UX+UW/2, UY+34, "Arduino UNO Q", 22, "#fff", "middle", "bold")
# LED matrix
for r in range(8):
    for c in range(13):
        A(f'<circle cx="{UX+420+c*11}" cy="{UY+70+r*11}" r="3" fill="#5fb2ff" opacity=".55"/>')
text(UX+486, UY+172, "LED matrix", 11, "#bfe", "middle")
# USB-C port
rect(UX-10, UY+85, 22, 40, "#bbb", "#777", 1, 5); text(UX+20, UY+110, "USB-C", 12, "#fff")
# power header
PWR = {"3.3V": 330, "5V": 364, "GND": 398, "GND ": 432, "VIN": 466}
rect(312, UY+UH-34, 172, 24, "#111", rx=3)
for lbl, x in PWR.items():
    rect(x-5, UY+UH-27, 10, 10, "#d9b64a", rx=1)
    text(x, UY+UH-42, lbl.strip(), 11, "#fff", "middle", "bold" if lbl.strip() in ("5V", "GND") and x < 420 else "normal")
text(398, UY+UH-60, "power header", 11, "#9fd", "middle")
# digital header (real order: D4 left of D3 left of D2)
DIG = {"D7": 565, "D6": 590, "D5": 615, "D4": 640, "D3": 665, "D2": 690, "D1": 715, "D0": 740}
rect(550, UY+UH-34, 205, 24, "#111", rx=3)
for lbl, x in DIG.items():
    rect(x-5, UY+UH-27, 10, 10, "#d9b64a", rx=1)
    text(x, UY+UH-42, lbl, 11, "#fff", "middle", "bold" if lbl in ("D2", "D3", "D4") else "normal")
text(652, UY+UH-60, "digital header", 11, "#9fd", "middle")
PIN_Y = UY + UH - 22

# ---------------- mouse + OTG adapter ----------------
A(f'<path d="M {UX-10} {UY+105} L {UX-60} {UY+105}" stroke="#555" stroke-width="10"/>')
rect(UX-110, UY+88, 55, 34, "#444", rx=5); text(UX-82, UY+80, "OTG adapter", 11, "#444", "middle")
text(UX-82, UY+140, "USB-C → USB-A", 10, "#666", "middle")
A(f'<path d="M {UX-110} {UY+105} C {UX-150} {UY+105}, {UX-150} {UY+40}, {UX-190} {UY+40}" fill="none" stroke="#333" stroke-width="5"/>')
A(f'<ellipse cx="{UX-225}" cy="{UY+80}" rx="40" ry="58" fill="#e8e8e8" stroke="#555" stroke-width="2"/>')
A(f'<line x1="{UX-265}" y1="{UY+62}" x2="{UX-185}" y2="{UY+62}" stroke="#555" stroke-width="2"/>')
A(f'<line x1="{UX-225}" y1="{UY+22}" x2="{UX-225}" y2="{UY+62}" stroke="#555" stroke-width="2"/>')
rect(UX-230, UY+34, 10, 20, "#888", rx=4)
text(UX-225, UY+162, "USB mouse", 13, "#333", "middle", "bold")
text(UX-252, UY+50, "L", 12, "#333", "middle", "bold"); text(UX-198, UY+50, "R", 12, "#333", "middle", "bold")
text(UX-225, UY+180, "wheel = middle click", 10, "#666", "middle")

# ---------------- LEDs + resistors ----------------
LEDS = [  # (LED x column, resistor left column, pin, label, colour, wire y)
    (600, 540, "D4", "LED 3", "#e53935", 405, "#8e24aa"),
    (760, 700, "D3", "LED 2", "#fdd835", 390, "#43a047"),
    (920, 860, "D2", "LED 1", "#1e88e5", 375, "#fb8c00"),
]
for x, rx_, pin, label, colour, wy, wcol in LEDS:
    # resistor on row c, between columns rx_ and x
    ry = ROWS_UP[2]
    A(f'<line x1="{rx_}" y1="{ry}" x2="{x}" y2="{ry}" stroke="#999" stroke-width="3"/>')
    rect((rx_+x)/2-17, ry-7, 34, 14, "#e8d3a8", "#a08a5c", 1, 6)
    for i, bc in enumerate(("#d32f2f", "#d32f2f", "#6d4c41", "#c9a227")):
        rect((rx_+x)/2-11+i*7, ry-7, 4, 14, bc)
    text((rx_+x)/2, ry-12, "220 Ω", 11, "#555", "middle")
    # LED across the gap: long leg (+) in row e, short leg (–) in row f
    A(f'<line x1="{x}" y1="{ROWS_UP[4]}" x2="{x}" y2="{GAP_Y-12}" stroke="#777" stroke-width="2.5"/>')
    A(f'<line x1="{x}" y1="{GAP_Y+10}" x2="{x}" y2="{ROWS_LO[0]}" stroke="#777" stroke-width="2.5"/>')
    A(f'<path d="M {x-13} {GAP_Y+8} L {x-13} {GAP_Y-6} A 13 13 0 0 1 {x+13} {GAP_Y-6} L {x+13} {GAP_Y+8} Z" fill="{colour}" stroke="#555" stroke-width="1.5" opacity=".92"/>')
    rect(x-16, GAP_Y+8, 32, 5, colour, "#555", 1)
    text(x+22, GAP_Y-10, "+ long leg", 10, "#444"); text(x+22, GAP_Y+22, "– short leg", 10, "#444")
    text(x, ROWS_LO[-1]+2, "", 1)
    text(x-24, GAP_Y+4, label, 13, "#111", "end", "bold")
    text(x-24, GAP_Y+19, f"({pin})", 11, "#444", "end")
    # black jumper: LED – column (row j) to bottom – rail
    wire([(x, ROWS_LO[4]), (x+20, ROWS_LO[4]), (x+20, BOT_N)], "#222", 4)
    # signal wire: pin -> resistor column, row a
    px = DIG[pin]
    wire([(px, PIN_Y), (px, wy), (rx_, wy), (rx_, ROWS_UP[0])], wcol)
    text(rx_ + (8 if rx_ < px else -8), wy-7, pin, 12, wcol, "start" if rx_ < px else "end", "bold")

# power wires: 5V -> top + rail, GND -> top – rail
wire([(PWR["5V"], PIN_Y), (PWR["5V"], 345), (240, 345), (240, TOP_P)], "#d32f2f")
text(250, 339, "5V → + rail (red)", 12, "#d32f2f", "start", "bold")
wire([(PWR["GND"], PIN_Y), (PWR["GND"], 368), (270, 368), (270, TOP_N)], "#222")
text(280, 384, "GND → – rail (black)", 12, "#222", "start", "bold")

# ---------------- legend / notes ----------------
LX, LY = 960, 95
rect(LX, LY, 210, 228, "#fff", "#d8d6cc", 1.5, 8)
text(LX+14, LY+26, "Notes", 15, "#111", "start", "bold")
notes = [
    "Each LED: pin → 220 Ω",
    "→ long leg (+); short",
    "leg (–) → – rail (GND).",
    "",
    "Both Power MB V2",
    "jumpers on 5V, not 3.3V.",
    "",
    "Left click → LED 1 (D2)",
    "Middle click → LED 2 (D3)",
    "Right click → LED 3 (D4)",
    "Scroll → LED 2 flashes",
]
for i, n in enumerate(notes):
    text(LX+14, LY+48+i*16, n, 12, "#333")
rect(LX, LY+238, 210, 96, "#fff4e5", "#f0a040", 1.5, 8)
text(LX+14, LY+260, "⚠ Power", 14, "#b35900", "start", "bold")
for i, n in enumerate(["UNO Q wants 5 V / 3 A;", "Power MB V2 gives ~0.7 A.", "If it restarts, power it by", "USB-C (hub with PD) instead."]):
    text(LX+14, LY+280+i*16, n, 11.5, "#6b3a00")

text(W/2, H-14, "LED colours are examples; any colour works. Pin positions follow the UNO layout; check the labels printed on your board.", 12, "#777", "middle")
A("</svg>")
open(sys.argv[1], "w").write("\n".join(out))
print("written", sys.argv[1])
