"""Generate wiring.svg for Mouse LEDs.  Run: python3 tools/make_wiring.py wiring.svg"""
import sys

W, H = 1300, 1080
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

# ---------------- UNO Q (as in Arduino's official pinout, USB-C at the top) ----------------
UX, UY, UW, UH = 300, 190, 330, 425
def uy(f): return UY + f * UH
def ux(f): return UX + f * UW
A(f'<path d="M {UX+14} {UY} H {UX+UW-14} Q {UX+UW} {UY} {UX+UW} {UY+14} V {UY+UH-14} Q {UX+UW} {UY+UH} {UX+UW-14} {UY+UH} '
  f'H {UX+80} L {UX+62} {UY+UH-18} H {UX+14} Q {UX} {UY+UH-18} {UX} {UY+UH-32} V {UY+14} Q {UX} {UY} {UX+14} {UY} Z" '
  f'fill="#0f7d83" stroke="#0a5a5e" stroke-width="2"/>')
for cx, cy in ((ux(.05), uy(.2)), (ux(.93), uy(.22)), (ux(.14), uy(.96)), (ux(.75), uy(.96))):
    A(f'<circle cx="{cx}" cy="{cy}" r="11" fill="#f7f7f4"/>')
rect(ux(.11), uy(.08), ux(.42)-ux(.11), uy(.25)-uy(.08), "#9aa", "#788", 1, 3)      # Wi-Fi module
text((ux(.11)+ux(.42))/2, uy(.18), "Wi-Fi/BT", 10, "#334", "middle")
rect(ux(.44), uy(.41), ux(.66)-ux(.44), uy(.58)-uy(.41), "#111", rx=3)               # QRB2210
text((ux(.44)+ux(.66))/2, uy(.51), "QRB2210", 10, "#ffd23f", "middle", "bold")
rect(ux(.69), uy(.40), ux(.88)-ux(.69), uy(.58)-uy(.40), "#111", rx=3)               # RAM
text((ux(.69)+ux(.88))/2, uy(.50), "RAM", 10, "#ccc", "middle")
rect(ux(.63), uy(.72), ux(.8)-ux(.63), uy(.82)-uy(.72), "#111", rx=3)                # MCU
text((ux(.63)+ux(.8))/2, uy(.785), "MCU", 10, "#ccc", "middle")
# LED matrix: 8 columns x 13 rows in this orientation
for r in range(13):
    for c in range(8):
        A(f'<circle cx="{ux(.205)+c*11}" cy="{uy(.47)+r*11}" r="3.2" fill="#f0b400" opacity=".9"/>')
text(ux(.205)+38, uy(.47)+152, "LED matrix", 10, "#dff", "middle")
# Qwiic connector
rect(ux(.2), uy(.93), 34, 14, "#ddd", "#999", 1, 2); text(ux(.2)+17, uy(.93)-4, "Qwiic", 9, "#dff", "middle")
# power button + power LED + USB-C on the top edge
rect(ux(.88), UY+8, 26, 26, "#ccc", "#888", 1, 4); A(f'<circle cx="{ux(.88)+13}" cy="{UY+21}" r="7" fill="#eee"/>')
text(ux(.88)+13, UY+48, "POWER", 9, "#dff", "middle")
A(f'<circle cx="{ux(.58)}" cy="{UY+16}" r="4" fill="#ffb300"/>')
USBX = ux(.71)
rect(USBX-22, UY-8, 44, 22, "#bbb", "#777", 1, 5)
text(USBX, UY+34, "USB-C", 11, "#fff", "middle", "bold")
text(UX+UW/2, UY+UH+30, "Arduino UNO Q", 18, "#0a5a5e", "middle", "bold")
text(UX+UW/2, UY+UH+48, "(top view, USB-C at the top)", 11, "#666", "middle")

# left header: power, then analog
PIN = 16
LEFT_X = ux(.04)
LEFT = ["BOOT", "IOREF", "RESET", "3.3V", "5V", "GND", "GND", "VIN"]
left_y = {}
rect(LEFT_X-8, uy(.41)-10, 16, PIN*len(LEFT)+4, "#111", rx=2)
for i, lbl in enumerate(LEFT):
    y = uy(.41) + i*PIN
    left_y.setdefault(lbl, y)
    rect(LEFT_X-5, y-5, 10, 10, "#d9b64a", rx=1)
    strong = lbl in ("5V", "GND") and i <= 5
    text(LEFT_X+12, y+4, lbl, 10.5, "#fff" if strong else "#cde", "start", "bold" if strong else "normal")
rect(LEFT_X-8, uy(.74)-10, 16, PIN*6+4, "#111", rx=2)
for i in range(6):
    y = uy(.74) + i*PIN
    rect(LEFT_X-5, y-5, 10, 10, "#d9b64a", rx=1)
    text(LEFT_X+12, y+4, f"A{i}", 10.5, "#cde")
# right header: D21..D8, then D7..D0
RIGHT_X = ux(.95)
R1 = ["D21", "D20", "AREF", "GND", "D13", "D12", "D11", "D10", "D9", "D8"]
R2 = ["D7", "D6", "D5", "D4", "D3", "D2", "D1", "D0"]
right_y = {}
for labels, f0 in ((R1, .27), (R2, .67)):
    rect(RIGHT_X-8, uy(f0)-10, 16, PIN*len(labels)+4, "#111", rx=2)
    for i, lbl in enumerate(labels):
        y = uy(f0) + i*PIN
        right_y[lbl] = y
        rect(RIGHT_X-5, y-5, 10, 10, "#d9b64a", rx=1)
        strong = lbl in ("D2", "D3", "D4")
        text(RIGHT_X-12, y+4, lbl, 10.5, "#fff" if strong else "#cde", "end", "bold" if strong else "normal")

# ---------------- mouse + OTG adapter (into the USB-C port) ----------------
A(f'<line x1="{USBX}" y1="{UY-8}" x2="{USBX}" y2="{UY-30}" stroke="#555" stroke-width="10"/>')
rect(USBX-17, UY-82, 34, 52, "#444", rx=5)
text(USBX+26, UY-60, "OTG adapter", 11, "#444"); text(USBX+26, UY-45, "USB-C → USB-A", 10, "#666")
A(f'<path d="M {USBX} {UY-82} C {USBX} {UY-110}, {USBX-150} {UY-70}, {USBX-250} {UY-90}" fill="none" stroke="#333" stroke-width="5"/>')
MXc, MYc = USBX-300, UY-70
A(f'<ellipse cx="{MXc}" cy="{MYc}" rx="38" ry="55" fill="#e8e8e8" stroke="#555" stroke-width="2"/>')
A(f'<line x1="{MXc-38}" y1="{MYc-18}" x2="{MXc+38}" y2="{MYc-18}" stroke="#555" stroke-width="2"/>')
A(f'<line x1="{MXc}" y1="{MYc-55}" x2="{MXc}" y2="{MYc-18}" stroke="#555" stroke-width="2"/>')
rect(MXc-5, MYc-46, 10, 20, "#888", rx=4)
text(MXc-22, MYc-28, "L", 12, "#333", "middle", "bold"); text(MXc+22, MYc-28, "R", 12, "#333", "middle", "bold")
text(MXc-55, MYc, "USB mouse", 13, "#333", "end", "bold")
text(MXc-55, MYc+16, "wheel = middle click", 10, "#666", "end")

# ---------------- breadboard ----------------
BX, BY, BW, BH = 60, 700, 1190, 350
rect(BX, BY, BW, BH, "#fdfdfb", "#c9c7bd", 2, 10)
TOP_P, TOP_N = BY+25, BY+47
BOT_P, BOT_N = BY+305, BY+327
ROWS_UP = [BY+85 + 20*i for i in range(5)]
GAP_Y = BY+185
ROWS_LO = [BY+205 + 20*i for i in range(5)]
COLS = list(range(240, BX+BW-20, 20))
for y, c in ((TOP_P, "#d33"), (TOP_N, "#2a5bd7"), (BOT_P, "#d33"), (BOT_N, "#2a5bd7")):
    ly = y-11 if c == "#d33" else y+11
    A(f'<line x1="{BX+165}" y1="{ly}" x2="{BX+BW-15}" y2="{ly}" stroke="{c}" stroke-width="2"/>')
    for x in COLS:
        rect(x-3, y-3, 6, 6, "#b9b6aa", rx=1)
for y, sym, c in ((TOP_P, "+", "#d33"), (TOP_N, "–", "#2a5bd7"), (BOT_P, "+", "#d33"), (BOT_N, "–", "#2a5bd7")):
    text(BX+BW-8, y+5, sym, 16, c, "end", "bold")
rect(BX+165, GAP_Y-8, BW-180, 16, "#ecebe5")
for y in ROWS_UP + ROWS_LO:
    for x in COLS:
        rect(x-3, y-3, 6, 6, "#b9b6aa", rx=1)
for i, y in enumerate(ROWS_UP + ROWS_LO):
    text(226, y+4, "abcdefghij"[i], 11, "#999", "end")

# ---------------- Power MB V2 ----------------
MX, MY, MW, MH = 75, BY-25, 150, BH+50
rect(MX, MY, MW, MH, "#1f5fb3", "#13427f", 2, 8)
text(MX+MW/2, MY+20, "ELEGOO", 14, "#fff", "middle", "bold")
text(MX+MW/2, MY+36, "Power MB V2", 13, "#fff", "middle")
for jy in (TOP_P+11, BOT_P+11):
    rect(MX+20, jy-16, 26, 14, "#111", rx=2); rect(MX+22, jy-14, 10, 10, "#ffd23f")
    text(MX+52, jy-5, "5V ◄ jumper", 11, "#fff")
rect(MX+35, MY+150, 80, 34, "#0e3566", rx=4); text(MX+75, MY+172, "ON / OFF", 12, "#fff", "middle")
rect(MX-5, MY+230, 45, 40, "#222", rx=4)
A(f'<path d="M {MX-5} {MY+250} C {MX-60} {MY+250}, {MX-45} {MY+310}, {MX-38} {MY+330}" fill="none" stroke="#222" stroke-width="6"/>')
rect(MX-70, MY+330, 64, 44, "#333", rx=6)
text(MX-38, MY+350, "9 V DC", 12, "#fff", "middle", "bold"); text(MX-38, MY+366, "adapter", 11, "#ddd", "middle")

# ---------------- power wires (left header) ----------------
wire([(LEFT_X, left_y["5V"]), (255, left_y["5V"]), (255, TOP_P)], "#d32f2f")
text(248, left_y["5V"]-8, "5V → + rail", 13, "#d32f2f", "end", "bold")
wire([(LEFT_X, left_y["GND"]), (280, left_y["GND"]), (280, TOP_N)], "#222")
text(246, left_y["GND"]+40, "GND → – rail", 13, "#222", "end", "bold")

# ---------------- LEDs + resistors (digital header) ----------------
LEDS = [  # pin, resistor column, LED column, label, LED colour, wire colour
    ("D2", 720, 780, "LED 1", "#1e88e5", "#fb8c00"),
    ("D3", 880, 940, "LED 2", "#fdd835", "#43a047"),
    ("D4", 1040, 1100, "LED 3", "#e53935", "#8e24aa"),
]
for pin, rx_, x, label, colour, wcol in LEDS:
    ry = ROWS_UP[2]
    A(f'<line x1="{rx_}" y1="{ry}" x2="{x}" y2="{ry}" stroke="#999" stroke-width="3"/>')
    rect((rx_+x)/2-17, ry-7, 34, 14, "#e8d3a8", "#a08a5c", 1, 6)
    for i, bc in enumerate(("#d32f2f", "#d32f2f", "#6d4c41", "#c9a227")):
        rect((rx_+x)/2-11+i*7, ry-7, 4, 14, bc)
    text((rx_+x)/2, ry-12, "220 Ω", 11, "#555", "middle")
    A(f'<line x1="{x}" y1="{ROWS_UP[4]}" x2="{x}" y2="{GAP_Y-12}" stroke="#777" stroke-width="2.5"/>')
    A(f'<line x1="{x}" y1="{GAP_Y+10}" x2="{x}" y2="{ROWS_LO[0]}" stroke="#777" stroke-width="2.5"/>')
    A(f'<path d="M {x-13} {GAP_Y+8} L {x-13} {GAP_Y-6} A 13 13 0 0 1 {x+13} {GAP_Y-6} L {x+13} {GAP_Y+8} Z" fill="{colour}" stroke="#555" stroke-width="1.5" opacity=".92"/>')
    rect(x-16, GAP_Y+8, 32, 5, colour, "#555", 1)
    text(x+20, GAP_Y-10, "+ long leg", 10, "#444"); text(x+20, GAP_Y+24, "– short leg", 10, "#444")
    text(x-22, GAP_Y+4, label, 13, "#111", "end", "bold")
    text(x-22, GAP_Y+19, f"({pin})", 11, "#444", "end")
    wire([(x, ROWS_LO[4]), (x+20, ROWS_LO[4]), (x+20, BOT_N)], "#222", 4)
    py = right_y[pin]
    wire([(RIGHT_X, py), (rx_, py), (rx_, ROWS_UP[0])], wcol)
    text(rx_-8, py-7, pin, 12, wcol, "end", "bold")

# ---------------- notes ----------------
LX, LY = 1050, 95
rect(LX, LY, 215, 228, "#fff", "#d8d6cc", 1.5, 8)
text(LX+14, LY+26, "Notes", 15, "#111", "start", "bold")
notes = ["Each LED: pin → 220 Ω", "→ long leg (+); short", "leg (–) → – rail (GND).", "",
         "Both Power MB V2", "jumpers on 5V, not 3.3V.", "",
         "Left click → LED 1 (D2)", "Middle click → LED 2 (D3)", "Right click → LED 3 (D4)", "Scroll → LED 2 flashes"]
for i, n in enumerate(notes):
    text(LX+14, LY+48+i*16, n, 12, "#333")
rect(LX, LY+238, 215, 96, "#fff4e5", "#f0a040", 1.5, 8)
text(LX+14, LY+260, "⚠ Power", 14, "#b35900", "start", "bold")
for i, n in enumerate(["UNO Q wants 5 V / 3 A;", "Power MB V2 gives ~0.7 A.", "If it restarts, power it by", "USB-C (hub with PD) instead."]):
    text(LX+14, LY+280+i*16, n, 11.5, "#6b3a00")

text(W/2, H-10, "Board drawn from Arduino's UNO Q pinout. LED colours are examples; any colour works.", 12, "#777", "middle")
A("</svg>")
open(sys.argv[1], "w").write("\n".join(out))
print("written", sys.argv[1])
