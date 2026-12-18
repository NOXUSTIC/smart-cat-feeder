"""Smart Cat Feeder v9 - single-layer controller PCB (KiCad 10).

Run with KiCad's own Python:
    "C:/Program Files/KiCad/10.0/bin/python.exe" tools/pcb_v9.py
Writes output/pcb_v9/cat_feeder_v9.kicad_pcb (+ .kicad_pro).

Rev D: the board is 153 x 56 mm. Its 4 x M3 holes are exactly where rev C's were (135 x 50 mm apart), so it
fits the 4 standoffs already printed in cabinet_lower; the outline grew 0.75 mm left, 7.25 mm right and lost
2 mm top and bottom. Same 10 mm standoffs. Copper on the BOTTOM only, components on top.
It carries the ESP32 DevKit V1 (30-pin) and the A4988 in female headers, the Mega-to-ESP32 serial
divider, the two 100 uF capacitors, and a labelled connector for every wire in the drawer.

Coordinates below are the rev C board millimetres (x right, y down) so the holes stay put: the rev D board
runs from x -0.75 to 152.25 and y 2 to 58 (BX0..BX1, BY0..BY1); its top-left corner is (50, 50) on the KiCad
page. The top edge
faces the Arduino Mega / drawer door, the bottom edge faces the partition (front).
Rev C layout: TOP EDGE = power. One row of six 2-pin 5.08 mm screw terminals, wire openings facing out:
J9 ESP32 5V (MP1584 #1 out), J3 devices 5V (MP1584 #3 out), J1 12V in, J2/J4/J11 12V out to MP1584 #1/#2/#3 in.
MP1584 #2 out is wired straight to the Mega's 5V/GND pins (not through the board).
BOTTOM EDGE = signals. Every other connector in one straight row: NFC, Mega D16-21, I2C (OLED + ToF),
HX711 platform, Mega D22-25, HX711 bowl, Mega D26-28, motor (JST-XH).
The A4988 is turned 180 deg (VMOT under the 12 V feed). One wire link (W1) carries 5 V over the motor traces.

The matching schematic is made by tools/sch_v9.py (run it after this script).
"""
import math
import os
import pcbnew

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "pcb_v9")
os.makedirs(OUT, exist_ok=True)
LIB = r"C:/Program Files/KiCad/10.0/share/kicad/footprints"
BX0, BY0, BX1, BY1 = -0.75, 2.0, 152.25, 58.0   # rev D outline, 153 x 56 mm
OX, OY = 50.0 - BX0, 50.0 - BY0                  # puts the board's top-left corner at (50, 50) on the KiCad page
W, H = BX1 - BX0, BY1 - BY0
HOLES = [(5, 5), (140, 5), (5, 55), (140, 55)]   # = 5.75 / 3 mm from the rev D edges, same place as rev C

mm = pcbnew.FromMM


def V(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


board = pcbnew.BOARD()
board.SetCopperLayerCount(2)
ds = board.GetDesignSettings()
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetClearance(mm(0.4))
nc.SetTrackWidth(mm(0.6))

NETS = {}


def net(name):
    if name not in NETS:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        NETS[name] = ni
    return NETS[name]


BCU = pcbnew.LSET.AllCuMask()                 # KiCad keeps through-hole pads on *.Cu; only B.Cu is etched,
BCU.AddLayer(pcbnew.B_Mask)                    # and the solder-mask opening is on the bottom only


def single_side(fp, pad_d=None):
    """Pads etched on B.Cu only; optionally enlarge round pads for easy hand soldering / etching."""
    for p in fp.Pads():
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            continue
        p.SetLayerSet(BCU)
        if pad_d:
            p.SetSize(pcbnew.F_Cu, pcbnew.VECTOR2I(mm(pad_d), mm(pad_d)))
            if p.GetShape(pcbnew.F_Cu) != pcbnew.PAD_SHAPE_RECT:
                p.SetShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_CIRCLE)


FPS = []

# ------------------------------------------------------------------ project footprint library (cat_feeder.pretty)
# The ESP32 and the A4988 are single parts with one footprint each, so the schematic has one symbol per module.
MYLIB = "cat_feeder"
MYLIB_DIR = os.path.join(OUT, MYLIB + ".pretty")


def _kmod(name, descr, pads, silk, crt, fab, jumpers=False, models=()):
    """pads: (number, x, y, square); silk/crt/fab: rectangles (x0, y0, x1, y1). B.Cu-only pads, parts on top."""
    def rect(r, layer, w):
        return (f'\t(fp_rect (start {r[0]:.3f} {r[1]:.3f}) (end {r[2]:.3f} {r[3]:.3f})\n'
                f'\t\t(stroke (width {w}) (type solid)) (fill no) (layer "{layer}"))\n')
    s = (f'(footprint "{name}"\n\t(version 20260206)\n\t(generator "pcbnew")\n\t(layer "F.Cu")\n'
         f'\t(descr "{descr}")\n'
         '\t(property "Reference" "U**" (at 0 -3 0) (layer "F.SilkS") (hide yes)\n'
         '\t\t(effects (font (size 1 1) (thickness 0.15))))\n'
         f'\t(property "Value" "{name}" (at 0 -4.5 0) (layer "F.Fab") (hide yes)\n'
         '\t\t(effects (font (size 1 1) (thickness 0.15))))\n'
         '\t(attr through_hole)\n'
         f'\t(duplicate_pad_numbers_are_jumpers {"yes" if jumpers else "no"})\n')
    s += "".join(rect(r, "F.SilkS", 0.12) for r in silk)
    s += "".join(rect(r, "F.CrtYd", 0.05) for r in crt)
    s += "".join(rect(r, "F.Fab", 0.1) for r in fab)
    for num, x, y, sq in pads:
        s += (f'\t(pad "{num}" thru_hole {"rect" if sq else "circle"} (at {x:.3f} {y:.3f}) (size 1.8 1.8) (drill 1)\n'
              '\t\t(layers "*.Cu" "B.Mask") (remove_unused_layers no))\n')
    for mdl, dy in models:                              # female header 3D models, turned to run along +x
        s += (f'\t(model "${{KICAD10_3DMODEL_DIR}}/Connector_PinSocket_2.54mm.3dshapes/{mdl}.step"\n'
              f'\t\t(offset (xyz 0 {-dy} 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 -90)))\n')
    return s + ")\n"


def build_library():
    os.makedirs(MYLIB_DIR, exist_ok=True)
    for f in os.listdir(MYLIB_DIR):                     # rebuilt from scratch on every run
        os.remove(os.path.join(MYLIB_DIR, f))
    P = 2.54
    # ESP32 DevKit V1 (30 pin): pads 1-15 = VIN..EN row, 16-30 = 3V3..D23 row 25.4 mm (1.0 in) away.
    # Pads 1-15 are repeated 2.54 mm lower for the narrow (0.9 in) boards: either row takes the same pin.
    pads = [(str(i + 1), i * P, 0, i == 0) for i in range(15)]
    pads += [(str(i + 1), i * P, P, False) for i in range(15)]
    pads += [(str(i + 16), i * P, 25.4, i == 0) for i in range(15)]
    row = lambda y0, y1: (-1.4, y0 - 1.4, 14 * P + 1.4, y1 + 1.4)
    esp = _kmod("ESP32_DevKit_V1_30pin",
                "ESP32 DevKit V1 30-pin on two 1x15 female headers, 1.0 in rows plus alternative 0.9 in row",
                pads, [],                         # the board draws the module outline
                [(-1.6, -1.6, 14 * P + 1.6, P + 1.6), (-1.6, 25.4 - 1.6, 14 * P + 1.6, 25.4 + 1.6)],
                [(-6.0, -1.8, 14 * P + 8.0, 27.2)], jumpers=True,
                models=[("PinSocket_1x15_P2.54mm_Vertical", 0), ("PinSocket_1x15_P2.54mm_Vertical", 25.4)])
    # A4988 carrier: pads 1-8 = EN MS1 MS2 MS3 RST SLP STEP DIR (y 12.7), 9-16 = VMOT GND 2B 2A 1A 1B VDD GND (y 0)
    pads = [(str(i + 9), i * P, 0, i == 0) for i in range(8)]
    pads += [(str(i + 1), i * P, 12.7, i == 0) for i in range(8)]
    a49 = _kmod("A4988_Module", "Pololu-style A4988 stepper driver carrier on two 1x08 female headers, 0.5 in rows",
                pads, [row(0, 0)[:2] + (7 * P + 1.4, 1.4), (-1.4, 11.3, 7 * P + 1.4, 14.1)],
                [(-1.6, -1.6, 7 * P + 1.6, 1.6), (-1.6, 11.1, 7 * P + 1.6, 14.3)],
                [(-1.3, -1.3, 7 * P + 1.3, 14.0)],
                models=[("PinSocket_1x08_P2.54mm_Vertical", 0), ("PinSocket_1x08_P2.54mm_Vertical", 12.7)])
    for name, txt in (("ESP32_DevKit_V1_30pin", esp), ("A4988_Module", a49)):
        with open(os.path.join(MYLIB_DIR, name + ".kicad_mod"), "w", newline="\n") as f:
            f.write(txt)
        pcbnew.FootprintSave(MYLIB_DIR, pcbnew.FootprintLoad(MYLIB_DIR, name))   # KiCad's own formatting
    with open(os.path.join(OUT, "fp-lib-table"), "w", newline="\n") as f:
        f.write('(fp_lib_table\n\t(version 7)\n'
                f'\t(lib (name "{MYLIB}") (type "KiCad") (uri "${{KIPRJMOD}}/{MYLIB}.pretty") (options "") '
                '(descr "Smart Cat Feeder modules"))\n)\n')


build_library()


def place(lib, name, ref, value, x, y, rot=0.0, pad_d=None, show_ref=True):
    """Every footprint comes from the project library. A KiCad library footprint is copied there first,
    already made single-sided (pads on B.Cu, enlarged), so the board matches its library copy."""
    if lib != MYLIB and not os.path.exists(os.path.join(MYLIB_DIR, name + ".kicad_mod")):
        src = pcbnew.FootprintLoad(os.path.join(LIB, lib + ".pretty"), name)
        single_side(src, pad_d)
        if name == T2:                                  # rev D: the pin-1 arrow sits outside the block, past the
            for g in list(src.GraphicalItems()):        # top edge; + / - are printed under every pad instead
                if g.GetLayer() == pcbnew.F_SilkS and g.GetShape() == pcbnew.SHAPE_T_POLY:
                    src.Remove(g)
        src.Reference().SetVisible(False)
        src.Value().SetVisible(False)
        pcbnew.FootprintSave(MYLIB_DIR, src)
    fp = pcbnew.FootprintLoad(MYLIB_DIR, name)
    fp.SetFPID(pcbnew.LIB_ID(MYLIB, name))
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetPosition(V(x, y))
    fp.SetOrientationDegrees(rot)
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    single_side(fp, pad_d)
    board.Add(fp)
    FPS.append(fp)
    return fp


# ------------------------------------------------------------------ parts
PS, PH = "Connector_PinSocket_2.54mm", "Connector_PinHeader_2.54mm"
TB = "TerminalBlock_Phoenix"
T2 = "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"

# TOP EDGE - power entry: one row of 2-pin 5.08 mm screw terminals, wire openings facing out.
# (ref, label, net of left pad, net of right pad); block pitch 11.3 mm
TERM_Y, TERM_X0, TERM_P = 6.9, 13.0, 11.3                # rev D: 1.4 mm lower, room for the two strips above
TERMS = [("J9", "ESP32 5V", "+5V_ESP", "GND"),          # from MP1584 #1 OUT
         ("J3", "DEVICES 5V", "+5V_DEV_IN", "GND"),        # from MP1584 #3 OUT
         ("J1", "12V IN", "+12V", "GND"),               # from the 12 V supply
         ("J2", "12V>BUCK#1", "+12V", "GND"),           # to MP1584 #1 IN
         ("J4", "12V>BUCK#2", "+12V", "GND"),           # to MP1584 #2 IN
         ("J11", "12V>BUCK#3", "+12V", "GND")]          # to MP1584 #3 IN
TX = [TERM_X0 + TERM_P * i for i in range(len(TERMS))]  # x of each left pad (right pad = +5.08)
for (ref, lab, _, _), x in zip(TERMS, TX):
    place(TB, T2, ref, lab, x + 5.08, TERM_Y, 180)      # rot 180: pad 1 at the origin (right), entry to the edge

# BOTTOM EDGE - every signal connector in one straight row (pin headers + the motor JST), y = BY.
# (ref, label, x of pin 1, pin nets left to right, pin labels)
BY = 54.0
HDRS = [("J7", "NFC PN532", 12.00, ["+5V_DEV_IN", "GND", "D17_NFC_TXD", "D16_NFC_RXD"], ["5V", "G", "TX", "RX"]),
        ("J6", "MEGA D16-21", 24.70, ["D16_NFC_RXD", "D17_NFC_TXD", "D18_TX1", "D19_ESP_TX2", "SDA", "SCL"],
         ["16", "17", "18", "19", "20", "21"]),
        ("J8", "I2C: OLED + ToF", 41.21, ["SCL", "SCL", "SDA", "SDA", "+5V_DEV", "+5V_DEV", "GND", "GND"],
         ["CL", "CL", "DA", "DA", "5V", "5V", "G", "G"]),
        ("J10", "HX711 PLATFORM", 62.80, ["+5V_DEV", "GND", "D23_HXP_SCK", "D22_HXP_DT"], ["5V", "G", "CK", "DT"]),
        ("J5", "MEGA D22-25", 74.23, ["D22_HXP_DT", "D23_HXP_SCK", "D24_HXB_DT", "D25_HXB_SCK"], ["22", "23", "24", "25"]),
        ("J13", "HX711 BOWL", 85.66, ["D25_HXB_SCK", "D24_HXB_DT", "GND", "+5V_DEV"], ["CK", "DT", "G", "5V"]),
        ("J14", "MEGA D26-28", 102.0, ["D28_EN", "D26_STEP", "D27_DIR"], ["28", "26", "27"])]
for ref, lab, x0, nets, _ in HDRS:
    place(PH, f"PinHeader_1x0{len(nets)}_P2.54mm_Vertical", ref, lab, x0, BY, 90, 1.8)
J12_X0 = 121.5                                          # motor JST, pins 2.5 mm apart
J12_PINS = ["M_1B", "M_1A", "M_2A", "M_2B"]
place("Connector_JST", "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", "J12", "MOTOR", J12_X0, BY, 0)

ESP_X0, ESP_YU, ESP_YA, ESP_YL = 13.0, 16.0, 18.54, 41.4
place(MYLIB, "ESP32_DevKit_V1_30pin", "U1", "ESP32 DevKit V1", ESP_X0, ESP_YU)

# A4988 turned 180 deg: power row on top (VMOT top-left, under the 12 V feed), logic row below
A_X0, A_YP, A_YL = 100.0, 23.0, 35.7
place(MYLIB, "A4988_Module", "U2", "A4988", A_X0, A_YP)

RES = ("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal")
place(*RES, "R1", "2.2k", 19.62, 45.5, 0, 2.0)
place(*RES, "R2", "2.2k", 25.70, 26.84, -90, 2.0)
place(*RES, "R3", "2.2k", 20.62, 26.84, -90, 2.0)
W1_Y = 29.35                                            # wire link: 5 V over the four motor traces
place("Resistor_THT", "R_Axial_DIN0309_L9.0mm_D3.2mm_P12.70mm_Horizontal", "W1", "0R", 119.3, W1_Y, 0, 2.0)
CP = ("Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm")
C1_Y = 17.0
place(*CP, "C1", "100uF 25V", 100.0, C1_Y, 180, 1.8)     # + 100.0 (12 V), - 97.5 (GND)
place(*CP, "C2", "100uF 25V", 72.0, 26.5, 90, 1.8)       # + 26.5 (5 V), - 24.0 (GND)
for i, (hx, hy) in enumerate(HOLES):
    place("MountingHole", "MountingHole_3.2mm_M3", f"H{i + 1}", "M3", hx, hy)

# ------------------------------------------------------------------ nets by pad position
PINS = {}
up = ["+5V_ESP", "GND"] + [None] * 13                       # ESP32 upper row: VIN, GND, D13 ... EN
lo = [None, "GND", None, None, None, "ESP_RX2", "D19_ESP_TX2"] + [None] * 8   # 3V3 GND D15 D2 D4 RX2 TX2 ...
for i in range(15):
    PINS[(ESP_X0 + 2.54 * i, ESP_YU)] = up[i]
    PINS[(ESP_X0 + 2.54 * i, ESP_YA)] = up[i]
    PINS[(ESP_X0 + 2.54 * i, ESP_YL)] = lo[i]
pw = ["+12V", "GND", "M_2B", "M_2A", "M_1A", "M_1B", "+5V_DEV", None]      # VMOT GND 2B 2A 1A 1B VDD GND
lg = ["D28_EN", "+5V_DEV", "+5V_DEV", None, "RST_SLP", "RST_SLP", "D26_STEP", "D27_DIR"]  # EN MS1 MS2 MS3 RST SLP STEP DIR
for i in range(8):
    PINS[(A_X0 + 2.54 * i, A_YP)] = pw[i]
    PINS[(A_X0 + 2.54 * i, A_YL)] = lg[i]
for (_, _, nl, nr), x in zip(TERMS, TX):
    PINS[(x, TERM_Y)] = nl
    PINS[(x + 5.08, TERM_Y)] = nr
for _, _, x0, nets, _ in HDRS:
    for i, n in enumerate(nets):
        PINS[(x0 + 2.54 * i, BY)] = n
for i, n in enumerate(J12_PINS):
    PINS[(J12_X0 + 2.5 * i, BY)] = n
PINS.update({(19.62, 45.5): "ESP_RX2", (29.78, 45.5): "D18_TX1",
             (25.70, 26.84): "DIV_MID", (25.70, 37.0): "ESP_RX2",
             (20.62, 26.84): "DIV_MID", (20.62, 37.0): "GND",
             (100.0, C1_Y): "+12V", (97.5, C1_Y): "GND",
             (72.0, 26.5): "+5V_DEV", (72.0, 24.0): "GND",
             (119.3, W1_Y): "+5V_DEV", (132.0, W1_Y): "+5V_DEV_IN"})

found = set()
for fp in FPS:
    for p in fp.Pads():
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            continue
        x = pcbnew.ToMM(p.GetPosition().x) - OX
        y = pcbnew.ToMM(p.GetPosition().y) - OY
        key = next((k for k in PINS if abs(k[0] - x) < 0.05 and abs(k[1] - y) < 0.05), None)
        if key is None:
            raise SystemExit(f"pad {fp.GetReference()}.{p.GetNumber()} at ({x:.2f}, {y:.2f}) not in the pin map")
        found.add(key)
        if PINS[key]:
            p.SetNet(net(PINS[key]))
missing = [k for k in PINS if k not in found]
if missing:
    raise SystemExit(f"pin map entries with no pad: {missing}")

# ------------------------------------------------------------------ tracks (all on B.Cu)
# Top edge, above the terminal pads: 5 V devices strip (outer, y 2.9, 0.7 wide) and 12 V strip (inner, y 4.4):
# 0.65 mm apart, easy for home etching.
# Under the terminal row: GND bus (y 11). Bottom edge, under the header row: GND rail (y 56.4).
# Mid-board: GND line (y 27) and 5 V line (y 29.35) running into the A4988 from the left.
Y5, Y12, YG, YR, YGL, Y5L = 2.9, 4.4, 11.0, 56.4, 27.0, 29.35
YA_IN, YA_OUT = 51.8, 50.3                              # header-to-header links above the bottom row


def arc(n, xa, xb, y):
    """pin (xa, BY) -> up to y -> across -> down to pin (xb, BY)"""
    return (n, 0.6, [(xa, BY), (xa, y), (xb, y), (xb, BY)])


def link(n, xa, xb):
    return (n, 0.8, [(xa, BY), (xb, BY)])


def drop(x):
    return ("GND", 0.8, [(x, BY), (x, YR)])


TR = [
    # ---- 5 V devices (MP1584 #3): J3 up to the top strip; left edge -> NFC; right edge -> W1 -> A4988 -> mid line
    ("+5V_DEV_IN", 0.8, [(TX[1], TERM_Y), (TX[1], Y5)]),
    ("+5V_DEV_IN", 0.7, [(12.0, BY), (12.0, 52.5), (10.5, 51.0), (10.5, Y5), (132.0, Y5), (132.0, W1_Y)]),
    ("+5V_DEV", 1.0, [(119.3, W1_Y), (52.64, W1_Y), (52.64, 51.5)]),                     # 5 V line, turns down
    ("+5V_DEV", 0.8, [(115.24, W1_Y), (115.24, A_YP)]),                                  # -> A4988 VDD
    ("+5V_DEV", 0.8, [(105.08, W1_Y), (105.08, A_YL)]),                                  # -> MS2
    ("+5V_DEV", 0.6, [(102.54, A_YL), (105.08, A_YL)]),                                  # MS1 + MS2 = 1/8 step
    ("+5V_DEV", 0.8, [(72.0, 26.5), (72.0, W1_Y)]),                                      # C2 +
    ("+5V_DEV", 0.8, [(52.64, 51.5), (51.37, 52.8), (51.37, BY)]),                       # -> I2C 5V
    ("+5V_DEV", 0.8, [(62.80, W1_Y), (62.80, BY)]),                                      # -> HX711 platform 5V
    ("+5V_DEV", 0.8, [(93.28, W1_Y), (93.28, BY)]),                                      # -> HX711 bowl 5V
    link("+5V_DEV", 51.37, 53.91),
    # ---- 5 V ESP32 (MP1584 #1): J9 straight down to VIN
    ("+5V_ESP", 1.0, [(TX[0], TERM_Y), (13.0, 16.0)]),
    ("+5V_ESP", 0.8, [(13.0, 16.0), (13.0, 18.54)]),
    # ---- 12 V: J1, J2, J4, J11 up to the strip, down to C1 + and A4988 VMOT
    ("+12V", 1.0, [(TX[2], TERM_Y), (TX[2], Y12), (A_X0, Y12), (A_X0, Y12 + 3.0)]),      # strip, rounded turn
    ("+12V", 1.2, [(A_X0, Y12 + 3.0), (A_X0, A_YP)]),                                     # down to VMOT (motor)
    ("+12V", 1.0, [(TX[3], TERM_Y), (TX[3], Y12)]),
    ("+12V", 1.0, [(TX[4], TERM_Y), (TX[4], Y12)]),
    ("+12V", 1.0, [(TX[5], TERM_Y), (TX[5], Y12)]),
    # ---- GND: bus under the terminals -> x 74.58 -> GND line -> C1 - and A4988 GND
    ("GND", 1.5, [(15.54, 16.0), (15.54, YG), (TX[5] + 5.08, YG)]),
    ("GND", 1.5, [(TX[5] + 5.08, TERM_Y), (74.58, YGL), (102.54, YGL), (102.54, A_YP)]),
    ("GND", 1.2, [(97.5, C1_Y), (97.5, YGL)]),                                          # C1 -
    ("GND", 0.8, [(72.0, 24.0), (74.58, 24.0)]),                                         # C2 -
    ("GND", 1.2, [(15.54, 16.0), (15.54, 41.4)]),                                        # ESP32 GND, under module
    ("GND", 1.0, [(15.54, 41.4), (15.54, 44.0), (14.54, 45.0), (14.54, BY)]),
    ("GND", 1.2, [(14.54, BY), (14.54, YR), (90.74, YR), (90.74, BY)]),                   # bottom rail
    drop(56.45), drop(58.99), drop(65.34),
    link("GND", 56.45, 58.99),
    ("GND", 0.6, [(20.62, 37.0), (15.54, 37.0)]),                                        # R3
    # ---- motor: A4988 power row up, over VDD, down the right side to the JST in the bottom row
    ("M_1B", 0.8, [(112.7, A_YP), (112.7, 20.5), (121.5, 20.5), (121.5, BY)]),
    ("M_1A", 0.8, [(110.16, A_YP), (110.16, 19.0), (124.0, 19.0), (124.0, BY)]),
    ("M_2A", 0.8, [(107.62, A_YP), (107.62, 17.5), (126.5, 17.5), (126.5, BY)]),
    ("M_2B", 0.8, [(105.08, A_YP), (105.08, 16.0), (129.0, 16.0), (129.0, BY)]),
    # ---- Mega D26-D28 (J14) -> A4988 logic row
    ("D28_EN", 0.6, [(100.0, A_YL), (100.0, 39.0), (102.0, 41.0), (102.0, BY)]),
    ("D26_STEP", 0.6, [(115.24, A_YL), (115.24, 38.5), (104.54, 46.0), (104.54, BY)]),
    ("D27_DIR", 0.6, [(117.78, A_YL), (117.78, 40.0), (107.08, 47.5), (107.08, BY)]),
    ("RST_SLP", 0.6, [(110.16, A_YL), (112.7, A_YL)]),
    # ---- bottom-row links: NFC <-> Mega D16/D17, Mega D20/D21 -> I2C, Mega D22-D25 -> HX711 x 2
    arc("D16_NFC_RXD", 19.62, 24.70, YA_IN),
    arc("D17_NFC_TXD", 17.08, 27.24, YA_OUT),
    arc("SCL", 37.40, 41.21, YA_IN), link("SCL", 41.21, 43.75),
    arc("SDA", 34.86, 46.29, YA_OUT), link("SDA", 46.29, 48.83),
    arc("D22_HXP_DT", 70.42, 74.23, YA_IN),
    arc("D23_HXP_SCK", 67.88, 76.77, YA_OUT),
    arc("D25_HXB_SCK", 81.85, 85.66, YA_IN),
    arc("D24_HXB_DT", 79.31, 88.20, YA_OUT),
    # ---- Mega D18/D19 -> serial divider / ESP32
    ("D18_TX1", 0.6, [(29.78, BY), (29.78, 45.5)]),
    ("ESP_RX2", 0.6, [(19.62, 45.5), (22.4, 43.35), (25.70, 43.35), (25.70, 37.0)]),        # through the RX2 pad
    ("DIV_MID", 0.6, [(25.70, 26.84), (20.62, 26.84)]),
    ("D19_ESP_TX2", 0.6, [(32.32, BY), (32.32, 43.3), (28.24, 43.3), (28.24, 41.4)]),
]
for x in TX[:5]:                                       # every terminal's GND pad down to the bus
    TR.append(("GND", 1.2, [(x + 5.08, TERM_Y), (x + 5.08, YG)]))


# Rounded corners: every bend becomes a true arc (KiCad PCB_ARC), tangent to both straight runs.
# The arc starts up to CHAMFER mm before the corner (less on short runs: at most 45 % of either run),
# and stops 1 mm short of the nearest pad or track joint, so nothing is cut off. A right-angle bend gets
# a radius of up to 1.5 mm, a 45-degree bend a wider, gentler one. A bend is left sharp only where a pad
# sits on it (the round pad covers that corner).
CHAMFER = 1.5
KEEP = list(PINS) + [p for _, _, pts in TR for p in (pts[0], pts[-1])]


def rounded(pts):
    """Polyline -> list of ("L", a, b) straight pieces and ("A", a, mid, b) arcs."""
    out, cur = [], pts[0]
    for i in range(1, len(pts) - 1):
        p0, p1, p2 = pts[i - 1], pts[i], pts[i + 1]
        ax, ay = p1[0] - p0[0], p1[1] - p0[1]
        bx, by = p2[0] - p1[0], p2[1] - p1[1]
        la, lb = math.hypot(ax, ay), math.hypot(bx, by)
        ux, uy, vx, vy = ax / la, ay / la, bx / lb, by / lb
        turn = math.acos(max(-1.0, min(1.0, ux * vx + uy * vy)))      # 0 = straight on
        near = min([abs(k[0] - p1[0]) + abs(k[1] - p1[1]) for k in KEEP if k != p0 and k != p2] + [99])
        t = min(CHAMFER, 0.45 * la, 0.45 * lb, near - 1.0)             # tangent length
        if turn < math.radians(5) or t < 0.4:
            out.append(("L", cur, p1))
            cur = p1
            continue
        r = t / math.tan(turn / 2)
        s_ = (p1[0] - ux * t, p1[1] - uy * t)
        e_ = (p1[0] + vx * t, p1[1] + vy * t)
        side = 1 if ux * vy - uy * vx > 0 else -1                       # left or right turn
        cx, cy = s_[0] - side * uy * r, s_[1] + side * ux * r          # centre, normal to the first run
        mx, my = (s_[0] + e_[0]) / 2 - cx, (s_[1] + e_[1]) / 2 - cy
        lm = math.hypot(mx, my)
        mid = (cx + mx / lm * r, cy + my / lm * r)
        out.append(("L", cur, s_))
        out.append(("A", s_, mid, e_))
        cur = e_
    out.append(("L", cur, pts[-1]))
    return out


bends = 0
for n, w, pts in TR:
    for piece in rounded(pts):
        if piece[0] == "A":
            bends += 1
            t = pcbnew.PCB_ARC(board)
            t.SetStart(V(*piece[1]))
            t.SetMid(V(*piece[2]))
            t.SetEnd(V(*piece[3]))
        else:
            if abs(piece[1][0] - piece[2][0]) + abs(piece[1][1] - piece[2][1]) < 1e-6:
                continue
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(V(*piece[1]))
            t.SetEnd(V(*piece[2]))
        t.SetWidth(mm(w))
        t.SetLayer(pcbnew.B_Cu)
        t.SetNet(net(n))
        board.Add(t)


# ------------------------------------------------------------------ outline, keep-outs, GND pour
def shape(kind, layer, a, b, w=0.15, fill=False):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(kind)
    s.SetLayer(layer)
    s.SetStart(V(*a))
    s.SetEnd(V(*b))
    s.SetWidth(mm(w))
    if fill:
        s.SetFilled(True)
    board.Add(s)
    return s


shape(pcbnew.SHAPE_T_RECT, pcbnew.Edge_Cuts, (BX0, BY0), (BX1, BY1), 0.1)

CU = pcbnew.LSET()
CU.AddLayer(pcbnew.F_Cu)
CU.AddLayer(pcbnew.B_Cu)
for hx, hy in HOLES:                               # brass standoff + washer: no copper within r = 4 mm
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetLayerSet(CU)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    o = z.Outline()
    o.NewOutline()
    import math
    for k in range(24):
        a = 2 * math.pi * k / 24
        o.Append(mm(OX + hx + 4.0 * math.cos(a)), mm(OY + hy + 4.0 * math.sin(a)))
    board.Add(z)

z = pcbnew.ZONE(board)
z.SetLayer(pcbnew.B_Cu)
z.SetNet(net("GND"))
z.SetLocalClearance(mm(0.8))                       # wide gap round the pour: hand etching
z.SetMinThickness(mm(0.5))
z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
z.SetThermalReliefGap(mm(0.8))
z.SetThermalReliefSpokeWidth(mm(0.8))
z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
o = z.Outline()
o.NewOutline()
for x, y in ((BX0 + 0.5, BY0 + 0.5), (BX1 - 0.5, BY0 + 0.5), (BX1 - 0.5, BY1 - 0.5), (BX0 + 0.5, BY1 - 0.5)):
    o.Append(mm(OX + x), mm(OY + y))
board.Add(z)

# ------------------------------------------------------------------ silkscreen (component side)
SILK, FAB = pcbnew.F_SilkS, pcbnew.F_Fab


def text(s, x, y, h=1.0, layer=SILK, rot=0, bold=False, just=0):
    h = max(h, 0.8)                                  # fab minimum silk text height
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(h), mm(h)))
    t.SetTextThickness(mm(h * (0.2 if bold else 0.15)))
    t.SetPosition(V(x, y))
    if rot:
        t.SetTextAngleDegrees(rot)
    if just < 0:
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    elif just > 0:
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    board.Add(t)


def box(x0, y0, x1, y1, layer=SILK, w=0.15):
    shape(pcbnew.SHAPE_T_RECT, layer, (x0, y0), (x1, y1), w)


def line(a, b, layer=SILK, w=0.15):
    shape(pcbnew.SHAPE_T_SEGMENT, layer, a, b, w)


# ---- top edge: power entry row, polarity + ref under each block, name below
for (ref, lab, nl, nr), x in zip(TERMS, TX):
    for px, n in ((x, nl), (x + 5.08, nr)):
        text("-" if n == "GND" else "+", px, 12.9, 0.9, bold=True)
    text(ref, x + 2.54, 12.9, 0.8)
    text(lab, x + 2.54, 13.95, 0.8, bold=True)

# ---- bottom edge: pin labels under each header, name above it
for ref, lab, x0, nets, labs in HDRS:
    for i, s in enumerate(labs):
        text(s, x0 + 2.54 * i, 56.6, 0.8)
    text(lab, x0 + 1.27 * (len(nets) - 1), 51.7, 0.8, bold=True)
for i, s in enumerate(["1B", "1A", "2A", "2B"]):
    text(s, J12_X0 + 2.5 * i, 51.0, 0.8)
text("MOTOR", J12_X0 + 12.0, 54.0, 0.8, rot=90, bold=True)

# ---- ESP32
box(8.6, 14.7, 60.1, 42.85, FAB)
box(8.6, 14.7, 60.1, 42.85, SILK, 0.12)
text("ESP32 DevKit V1 (30-pin)", 44.0, 29.0, 1.2, SILK, bold=True)
text("<- USB end", 44.0, 32.0, 1.0)
text("RX2", 25.70, 39.0, 0.7)
text("TX2", 28.24, 37.6, 0.7)
text("alt row (0.9 in boards)", 33.0, 20.4, 0.7)

# ---- A4988 (turned 180 deg: VMOT top-left)
box(A_X0 - 1.27, A_YP - 1.27, A_X0 + 7 * 2.54 + 1.27, A_YL + 1.27, FAB)
text("A4988", A_X0 + 8.9, 30.9, 1.2, SILK, bold=True)
text("VMOT top-left", A_X0 + 8.9, 32.7, 0.8)
for i, s in enumerate(["VM", "G", "2B", "2A", "1A", "1B", "VD", "G"]):
    text(s, A_X0 + 2.54 * i, 21.0, 0.8)
for i, s in enumerate(["EN", "M1", "M2", "M3", "RS", "SL", "ST", "DR"]):
    text(s, A_X0 + 2.54 * i, 38.2, 0.8)

# ---- parts
text("R1", 24.7, 47.95, 0.8)
text("R2", 28.3, 31.9, 0.8, rot=90)
text("R3", 18.0, 31.9, 0.8, rot=90)
text("R1-R3 = 2.2k", 23.2, 23.6, 0.8)
text("C1", 93.9, 17.0, 0.8)
text("C2", 68.0, 25.2, 0.8)
text("W1 = 0R link", 125.65, 32.3, 0.8)

# ---- title block (top right, beside the power row)
box(80.5, 4.6, 131.0, 13.0, SILK, 0.12)
text("SMART CAT FEEDER v9  -  CONTROLLER BOARD  rev D", 105.75, 6.1, 0.9, bold=True)
text("1 layer, copper bottom | 153 x 56 mm | M3 x 10 standoffs", 105.75, 7.8, 0.8)
text("3 x MP1584EN fixed 5 V buck:  #1 OUT -> J9 (ESP32)", 105.75, 9.5, 0.8)
text("#2 OUT -> MEGA 5V/GND (direct)   #3 OUT -> J3 (devices)", 105.75, 11.2, 0.8)


out = os.path.join(OUT, "cat_feeder_v9.kicad_pcb")
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
pcbnew.SaveBoard(out, board)
print("saved", out, "footprints", len(FPS), "tracks", len(board.GetTracks()), "nets", len(NETS), "corners rounded", bends)
