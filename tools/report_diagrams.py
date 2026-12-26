"""Diagrams for the CSE360 project report (rendered as PNG through headless Chrome).

  python tools/report_diagrams.py
    -> docs/images/report_block_diagram.png      system block diagram
    -> docs/images/report_flowchart.png          meal decision flowchart (matches mega_master.ino)
    -> docs/images/report_workflow.png           message workflow between cat, Mega, ESP32 and browser
"""
import os, subprocess

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(HERE, "docs", "images")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
INK, QUIET, EDGE, ACC, ACC_BG = "#1f2328", "#59636e", "#6e7781", "#1f6feb", "#ddeafd"
PWR, PWR_BG, NET_BG = "#bc4c00", "#fff1e5", "#eef6ee"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text_lines(cx, cy, lines, size=15, bold_first=True, anchor="middle", x=None):
    n = len(lines); lh = size * 1.3
    y0 = cy - (n - 1) * lh / 2 + size * 0.35
    out = []
    for i, l in enumerate(lines):
        w = "600" if (bold_first and i == 0) else "400"
        col = INK if (bold_first and i == 0) or not bold_first else QUIET
        sz = size if i == 0 else size - 1.5
        out.append(f'<text x="{x if x is not None else cx}" y="{y0 + i * lh:.1f}" text-anchor="{anchor}" '
                   f'font-size="{sz}" font-weight="{w}" fill="{col}">{esc(l)}</text>')
    return "".join(out)


def box(x, y, w, h, lines, fill="#fff", stroke=EDGE, sw=1.4, rx=8, size=15, bold_first=True):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
            + text_lines(x + w / 2, y + h / 2, lines, size, bold_first))


def diamond(cx, cy, w, h, lines):
    pts = f"{cx - w / 2},{cy} {cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2}"
    return f'<polygon points="{pts}" fill="#fffbea" stroke="{EDGE}" stroke-width="1.4"/>' + text_lines(cx, cy, lines, 14, False)


def term(cx, cy, w, h, lines):
    return (f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" rx="{h / 2}" fill="{ACC_BG}" stroke="{ACC}" stroke-width="1.6"/>'
            + text_lines(cx, cy, lines, 15))


def arrow(d, col=EDGE, label=None, lx=None, ly=None, anchor="start", dash=False, mk="a"):
    s = f'<path d="{d}" fill="none" stroke="{col}" stroke-width="1.5" marker-end="url(#{mk})"{" stroke-dasharray=\"6 4\"" if dash else ""}/>'
    if label:
        s += f'<text x="{lx}" y="{ly}" text-anchor="{anchor}" font-size="13" fill="{QUIET}">{esc(label)}</text>'
    return s


DEFS = (f'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0 0L10 5L0 10z" fill="{EDGE}"/></marker>'
        f'<marker id="p" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0 0L10 5L0 10z" fill="{PWR}"/></marker>'
        f'<marker id="b" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0 0L10 5L0 10z" fill="{ACC}"/></marker></defs>')


def render(name, W, H, body):
    html = (f'<!doctype html><html><body style="margin:0;background:#fff">'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'font-family="Segoe UI, Arial, sans-serif">{DEFS}{body}</svg></body></html>')
    page = os.path.join(HERE, "output", f"_{name}.html")
    open(page, "w", encoding="utf-8").write(html)
    png = os.path.join(IMG, f"{name}.png")
    subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--force-device-scale-factor=2",
                    f"--window-size={W},{H}", f"--screenshot={png}", "file:///" + page.replace("\\", "/")],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.remove(page)
    print("wrote", png)


# ------------------------------------------------------------------ 1. block diagram
def block():
    W, H = 1240, 760
    b = []
    b.append(f'<text x="24" y="36" font-size="20" font-weight="600" fill="{INK}">Smart Cat Feeder: system block diagram</text>')
    # power row
    b.append(box(24, 60, 190, 84, ["12 V 2 A adapter", "+ rocker switch"], PWR_BG, PWR))
    b.append(box(300, 100, 190, 52, ["3 x MP1584EN", "fixed 12 V to 5 V"], PWR_BG, PWR))
    b.append(arrow("M214 76H552", PWR, mk="p"))
    b.append(f'<text x="560" y="81" font-size="13" fill="{PWR}">12 V direct: A4988 motor supply (VMOT)</text>')
    b.append(arrow("M214 126H298", PWR, mk="p"))
    b.append(arrow("M490 126H552", PWR, mk="p"))
    b.append(f'<text x="560" y="114" font-size="13" fill="{PWR}">#1: ESP32 VIN  ·  #2: Mega 5V pin (not VIN)</text>')
    b.append(f'<text x="560" y="134" font-size="13" fill="{PWR}">#3: HX711 x2, PN532, OLED, VL53L0X, A4988 logic</text>')
    # inputs
    ins = [(200, ["VL53L0X distance sensor", "wakes the feeder"], "I2C"),
           (300, ["PN532 NFC reader", "reads the collar tag"], "UART2, 115200"),
           (400, ["HX711 #1 + 10 kg load cell", "platform: cat weight"], "2-wire (DT, SCK)"),
           (500, ["HX711 #2 + 1 kg load cell", "bowl: food weight"], "2-wire (DT, SCK)")]
    b.append(f'<text x="24" y="160" font-size="14" font-weight="600" fill="{QUIET}">INPUTS</text>')
    for y, lines, bus in ins:
        b.append(box(24, y - 34, 250, 68, lines))
        b.append(arrow(f"M274 {y}H468", label=bus, lx=371, ly=y - 8, anchor="middle"))
    # mega
    b.append(box(470, 170, 250, 364, ["Arduino Mega 2560", "master controller", "", "reads sensors", "identifies the cat",
                                      "looks up the portion", "drives the auger", "logs events (JSON)"], ACC_BG, ACC, 2.2, size=17))
    # outputs
    b.append(f'<text x="916" y="176" font-size="14" font-weight="600" fill="{QUIET}">OUTPUTS</text>')
    b.append(box(916, 216, 300, 68, ["A4988 driver + NEMA 17", "turns the auger: food to the bowl"]))
    b.append(arrow("M720 250H914", label="STEP, DIR, EN", lx=817, ly=242, anchor="middle"))
    b.append(box(916, 316, 300, 68, ["OLED display 128 x 64", "cat name, weight, portion"]))
    b.append(arrow("M720 350H914", label="I2C", lx=817, ly=342, anchor="middle"))
    # esp32 and network
    b.append(box(470, 600, 250, 76, ["ESP32 DevKit V1", "Wi-Fi, web server, clock"], NET_BG, "#2da44e", 1.8))
    b.append(arrow("M580 534V598", label="UART1, 115200", lx=570, ly=572, anchor="end"))
    b.append(arrow("M610 598V536"))
    b.append(f'<text x="618" y="556" font-size="12" fill="{QUIET}">events up, commands down</text>')
    b.append(box(916, 560, 300, 64, ["Phone / PC browser", "status, daily log, cats (HTTP)"]))
    b.append(box(916, 650, 300, 64, ["Internet time server (NTP)", "daily reset at local midnight"]))
    b.append(arrow("M720 626H914", label="Wi-Fi", lx=817, ly=618, anchor="middle"))
    b.append(arrow("M914 682H760V650H722", label="time", lx=770, ly=700))
    b.append(f'<text x="24" y="{H - 20}" font-size="13" fill="{QUIET}">All grounds are common. Mega TX1 to ESP32 RX2 goes through a resistor divider (5 V to 3.3 V).</text>')
    render("report_block_diagram", W, H, "".join(b))


# ------------------------------------------------------------------ 2. flowchart
def flow():
    W, H = 1140, 1660
    X = 400  # main column
    b = [f'<text x="24" y="36" font-size="20" font-weight="600" fill="{INK}">Meal flowchart (Arduino Mega firmware)</text>']
    b.append(term(X, 84, 300, 52, ["Power on", "load cats from EEPROM, tare scales"]))
    b.append(arrow(f"M{X} 110V140"))
    b.append(box(X - 150, 142, 300, 56, ["IDLE: read distance", "weigh platform in the background"]))
    b.append(arrow(f"M{X} 198V228"))
    b.append(diamond(X, 280, 260, 104, ["Something closer", "than 40 cm?"]))
    b.append(arrow(f"M{X - 130} 280H{X - 260}V170H{X - 152}", label="no", lx=X - 200, ly=272))
    b.append(arrow(f"M{X} 332V362", label="yes", lx=X + 8, ly=352))
    b.append(box(X - 150, 364, 300, 56, ["Wake display, search for the tag", "(platform weighed meanwhile)"]))
    b.append(arrow(f"M{X} 420V450"))
    b.append(diamond(X, 500, 260, 100, ["Tag read?"]))
    b.append(arrow(f"M{X - 130} 500H{X - 280}V160H{X - 152}", label="no, cat left", lx=X - 268, ly=492))
    b.append(arrow(f"M{X} 550V580", label="yes", lx=X + 8, ly=570))
    b.append(diamond(X, 630, 260, 100, ["Known cat?"]))
    b.append(arrow(f"M{X + 130} 630H{X + 230}", label="no", lx=X + 150, ly=622))
    b.append(box(X + 232, 600, 260, 60, ["New cat: save tag and weight", "(not steady: log unknown_tag, retry)"]))
    b.append(arrow(f"M{X + 362} 660V746H{X + 152}"))
    b.append(arrow(f"M{X} 680V710", label="yes", lx=X + 8, ly=700))
    b.append(box(X - 150, 712, 300, 68, ["Weigh the cat", "steady for 0.8 s, 3 s at most", "(else use its last weight)"]))
    b.append(arrow(f"M{X} 780V810"))
    b.append(box(X - 150, 812, 300, 68, ["Food per day from the table", "(overweight: average amount)", "portion = rest of day / meals left"]))
    b.append(arrow(f"M{X} 880V910"))
    b.append(diamond(X, 966, 290, 112, ["Next meal not due yet,", "or 3 meals served?"]))
    b.append(arrow(f"M{X + 145} 966H{X + 230}", label="yes", lx=X + 160, ly=958))
    b.append(box(X + 232, 936, 260, 60, ["Log skip", "(too_soon / daily_limit)"]))
    b.append(arrow(f"M{X} 1022V1052", label="no", lx=X + 8, ly=1042))
    b.append(box(X - 150, 1054, 300, 56, ["Turn the auger half a turn", "then weigh the bowl"]))
    b.append(arrow(f"M{X} 1110V1140"))
    b.append(diamond(X, 1194, 270, 104, ["Bowl gained the", "portion (within 1.5 g)?"]))
    b.append(arrow(f"M{X} 1246V1280", label="yes", lx=X + 8, ly=1268))
    b.append(box(X - 150, 1282, 300, 56, ["Log fed", "target and served grams"]))
    b.append(arrow(f"M{X} 1338V1410"))
    # jam branch on the left
    b.append(arrow(f"M{X - 135} 1194H{X - 210}", label="no", lx=X - 162, ly=1186))
    b.append(diamond(X - 300, 1194, 180, 100, ["4 half turns,", "no gain?"]))
    b.append(arrow(f"M{X - 300} 1144V1082H{X - 152}", label="no", lx=X - 292, ly=1120))
    b.append(arrow(f"M{X - 300} 1244V1280", label="yes", lx=X - 292, ly=1266))
    b.append(box(X - 380, 1282, 160, 56, ["Reverse to", "clear the jam"]))
    b.append(arrow(f"M{X - 380} 1310H{X - 392}V1082H{X - 152}", label="< 3 jams", lx=X - 386, ly=1072, anchor="start"))
    b.append(arrow(f"M{X - 220} 1310H{X - 152}", label=None))
    b.append(f'<text x="{X - 376}" y="1362" font-size="13" fill="{QUIET}">3rd jam: stop, result no_food_or_jam</text>')
    # wait + ate
    b.append(arrow(f"M{X + 362} 996V1440H{X + 152}"))
    b.append(box(X - 150, 1412, 300, 56, ["Wait until the cat is farther", "than 55 cm for 4 s"]))
    b.append(arrow(f"M{X} 1468V1498"))
    b.append(box(X - 150, 1500, 300, 56, ["Log ate", "grams eaten = bowl drop"]))
    b.append(arrow(f"M{X + 150} 1528H{X + 600}V170H{X + 152}", label="back to IDLE", lx=X + 608, ly=860))
    b.append(f'<text x="24" y="{H - 30}" font-size="13" fill="{QUIET}">Every event is sent as one JSON line to the ESP32, which keeps the log and shows it on the web page. '
             f'A status line goes out every 5 s (2 s while a cat is there).</text>')
    render("report_flowchart", W, H, "".join(b))


# ------------------------------------------------------------------ 3. workflow (sequence)
def workflow():
    W = 1240
    lanes = [("Cat", 110), ("Sensors + motor", 330), ("Arduino Mega", 560), ("ESP32", 790), ("Owner's browser", 1060)]
    msgs = [  # (from, to, label, colour key)
        (0, 1, "walks up: distance < 40 cm (VL53L0X, I2C)", "s"),
        (1, 2, "distance reading", "s"),
        (1, 2, "platform weight, all the time (HX711 #1)", "s"),
        (0, 1, "collar tag near the PN532", "s"),
        (1, 2, "tag UID over UART2", "s"),
        (2, 2, "portion = food per day for this weight / 3", "m"),
        (2, 1, "STEP / DIR to A4988: auger turns", "s"),
        (1, 2, "bowl weight (HX711 #2) until portion reached", "s"),
        (2, 3, "{\"t\":\"fed\", name, cat_kg, served_g} over UART1", "e"),
        (3, 4, "GET /api/status, /api/cats, /api/daily", "e"),
        (0, 1, "walks away: distance > 55 cm for 4 s", "s"),
        (2, 3, "{\"t\":\"ate\", eaten_g}", "e"),
        (4, 3, "POST /api/cmd  SETCAT <tag> <name> ...", "c"),
        (3, 2, "SETCAT line over UART1, saved in EEPROM", "c"),
        (3, 2, "DAY <day> <sec> from NTP time", "c"),
    ]
    y0, step = 130, 52
    H = y0 + step * len(msgs) + 70
    col = {"s": EDGE, "m": EDGE, "e": "#2da44e", "c": ACC}
    b = [f'<text x="24" y="36" font-size="20" font-weight="600" fill="{INK}">Workflow: one meal, then a setting change from the web page</text>']
    for name, x in lanes:
        b.append(box(x - 95, 58, 190, 44, [name], ACC_BG if name == "Arduino Mega" else "#fff",
                     ACC if name == "Arduino Mega" else EDGE))
        b.append(f'<line x1="{x}" y1="102" x2="{x}" y2="{H - 50}" stroke="#d0d7de" stroke-width="1.5" stroke-dasharray="5 5"/>')
    for i, (a, c, label, k) in enumerate(msgs):
        y = y0 + i * step
        xa, xc = lanes[a][1], lanes[c][1]
        b.append(f'<text x="18" y="{y + 4}" font-size="12" fill="{QUIET}">{i + 1}</text>')
        if a == c:
            b.append(f'<rect x="{xa - 6}" y="{y - 14}" width="12" height="28" fill="{ACC}" opacity="0.5"/>')
            b.append(f'<text x="{xa + 14}" y="{y + 5}" font-size="13" fill="{INK}">{esc(label)}</text>')
            continue
        d = 1 if xc > xa else -1
        mk = "b" if k == "c" else "a"
        b.append(f'<path d="M{xa + d * 4} {y}H{xc - d * 4}" stroke="{col[k]}" stroke-width="1.6" fill="none" marker-end="url(#{mk})"/>')
        lx = min(xa, xc) + 10
        b.append(f'<text x="{lx}" y="{y - 7}" font-size="13" fill="{INK}">{esc(label)}</text>')
    b.append(f'<text x="24" y="{H - 20}" font-size="13" fill="{QUIET}">Grey: sensor and motor signals. Green: JSON events from the Mega. '
             f'Blue: commands to the Mega (from the web page or the clock).</text>')
    render("report_workflow", W, H, "".join(b))

# ------------------------------------------------------------------ 4. wiring diagram (power + Mega signals)
def wiring():
    W, H = 1340, 1380
    b = [f'<text x="40" y="44" font-size="22" font-weight="600" fill="{INK}">One 12 V supply, three 5 V supplies; '
         f'the Mega wires to every module, the ESP32 on one serial link</text>']
    b.append(f'<text x="40" y="84" font-size="14" fill="{QUIET}">Power: every wire lands on a screw terminal of the controller PCB</text>')
    b.append(box(40, 200, 260, 80, ["12 V 2 A adapter", "5.5 x 2.1 mm DC jack"], PWR_BG, PWR))
    b.append(box(340, 205, 180, 70, ["Rocker switch"], PWR_BG, PWR))
    b.append(box(560, 195, 170, 90, ["PCB J1", "12 V IN"], PWR_BG, PWR))
    b.append(arrow("M300 240H338", PWR, mk="p")); b.append(arrow("M520 240H558", PWR, mk="p"))
    rows = [(110, ["A4988 VMOT", "+ 100 µF on the PCB"], None),
            (200, ["MP1584EN #1", "12 V to 5 V (J2)"], ["ESP32 VIN (J9)", "only the ESP32"]),
            (290, ["MP1584EN #2", "12 V to 5 V (J4)"], ["Mega 5V pin", "direct wire, NOT VIN"]),
            (380, ["MP1584EN #3", "12 V to 5 V (J11)"], ["Devices 5 V (J3)", "2 x HX711, PN532, OLED,", "VL53L0X, A4988 VDD"])]
    b.append(f'<path d="M730 240H770M770 {rows[0][0] + 32}V{rows[-1][0] + 32}" fill="none" stroke="{PWR}" stroke-width="1.5"/>')
    for y, mid, out in rows:
        b.append(arrow(f"M770 {y + 32}H808", PWR, mk="p"))
        b.append(box(810, y, 230, 64, mid, PWR_BG, PWR))
        if out:
            h = 64 if len(out) < 3 else 86
            b.append(arrow(f"M1040 {y + 32}H1068", PWR, mk="p"))
            b.append(box(1070, y + 32 - h / 2 if len(out) < 3 else y, 240, h, out))
    b.append(f'<text x="40" y="510" font-size="14" fill="{QUIET}">All grounds join on the PCB. Measure each MP1584EN '
             f'output (4.9-5.1 V) before connecting a board.</text>')
    b.append(f'<line x1="40" y1="534" x2="{W - 30}" y2="534" stroke="#d0d7de"/>')
    b.append(f'<text x="40" y="570" font-size="14" fill="{QUIET}">Signals: Mega pin numbers above each line; '
             f'PCB header in brackets</text>')
    b.append(f'<rect x="40" y="600" width="390" height="740" rx="10" fill="{ACC_BG}" stroke="{ACC}" stroke-width="2.2"/>')
    for i, (t, sz, w) in enumerate((("Arduino Mega 2560", 22, "600"), ("Runs the feeder on its own", 16, "400"),
                                    ("5 V from MP1584EN #2 on the 5V pin", 16, "400"), ("GND common", 16, "400"),
                                    ("USB port at the left wall", 16, "400"))):
        b.append(f'<text x="68" y="{640 + i * 30 + (0 if i == 0 else 8)}" font-size="{sz}" font-weight="{w}" fill="{INK}">{esc(t)}</text>')
    sig = [("22 DT · 23 SCK  (J10)", ["HX711 #1", "-> 10 kg load cell (platform)"], False),
           ("24 DT · 25 SCK  (J13)", ["HX711 #2", "-> 1 kg load cell (bowl)"], False),
           ("26 STEP · 27 DIR · 28 EN  (J14)", ["A4988 driver (on the PCB)", "-> NEMA 17 auger motor (J12)"], False),
           ("16 TX2 -> RXD · 17 RX2 <- TXD  (J7)", ["PN532 NFC reader", "serial mode, both switches OFF"], True),
           ("20 SDA · 21 SCL  (J8) · 29 XSHUT", ["OLED + VL53L0X", "I2C addresses 0x3C and 0x29"], False),
           ("18 TX1 -> divider -> GPIO16 · 19 RX1 <- GPIO17", ["ESP32 DevKit V1 (on the PCB)", "Wi-Fi web page, log, clock"], True)]
    for i, (lab, out, both) in enumerate(sig):
        y = 660 + i * 128
        b.append(f'<path d="M432 {y}H{W - 452}" fill="none" stroke="{EDGE}" stroke-width="1.5" marker-end="url(#a)"'
                 + (' marker-start="url(#a)"' if both else '') + '/>')
        b.append(f'<text x="{(432 + W - 452) / 2}" y="{y - 12}" text-anchor="middle" font-size="15" fill="{QUIET}">{esc(lab)}</text>')
        b.append(box(W - 450, y - 46, 420, 92, out, size=18))
    b.append(f'<text x="{(432 + W - 452) / 2}" y="{660 + 5 * 128 + 30}" text-anchor="middle" font-size="15" fill="{QUIET}">'
             f'divider on the PCB: 2.2 kΩ in, 2 x 2.2 kΩ to GND</text>')
    render("wiring_diagram", W, H, "".join(b))


block(); flow(); workflow(); wiring()
