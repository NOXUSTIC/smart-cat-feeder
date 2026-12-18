"""Smart Cat Feeder v9 - schematic for the single-layer controller PCB, linked to the board (KiCad 10).

Run AFTER tools/pcb_v9.py, with KiCad's own Python:
    "C:/Program Files/KiCad/10.0/bin/python.exe" tools/sch_v9.py

What it does
 1. Reads output/pcb_v9/cat_feeder_v9.kicad_pcb: every footprint, its value, footprint id and pad nets.
 2. Writes cat_feeder_v9.kicad_sch (A3, one sheet): one symbol per footprint with the same reference,
    value and footprint, a global label on every connected pin (label text = PCB net name) and a
    no-connect flag on every unused pin. PWR_FLAGs mark where the power comes in.
 3. Writes the project (cat_feeder_v9.kicad_pro, sym-lib-table, cat_feeder.kicad_sym).
 4. Exports the netlist from the schematic and writes it back into the board: each footprint gets
    the path of its symbol (so KiCad pairs them) and the unused pads get KiCad's own
    "unconnected-(...)" net names. Any named net that differs between the two stops the script.
Check afterwards: kicad-cli sch erc  and  kicad-cli pcb drc --schematic-parity  (both 0 errors).
"""
import datetime
import json
import os
import re
import subprocess
import uuid

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "output", "pcb_v9"))
NAME = "cat_feeder_v9"
PCB = os.path.join(OUT, NAME + ".kicad_pcb")
SCH = os.path.join(OUT, NAME + ".kicad_sch")
KICAD = r"C:/Program Files/KiCad/10.0"
CLI = os.path.join(KICAD, "bin", "kicad-cli.exe")
SYMDIR = os.path.join(KICAD, "share", "kicad", "symbols")
NS = uuid.UUID("6b1f3c0e-8a2d-4f4e-9c51-5ca7feedde09")


def uid(*key):
    return str(uuid.uuid5(NS, "/".join(key)))


ROOT = uid("root-sheet")


# ------------------------------------------------------------------ tiny s-expression reader / writer
class Q(str):
    """a quoted string token"""


def parse(text):
    tok = re.finditer(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', text)
    stack = [[]]
    for m in tok:
        if m.group(1):
            stack.append([])
        elif m.group(2):
            done = stack.pop()
            stack[-1].append(done)
        elif m.group(3) is not None:
            stack[-1].append(Q(m.group(3).replace('\\"', '"').replace("\\\\", "\\")))
        elif m.group(4):
            stack[-1].append(m.group(4))
    return stack[0][0]


def dump(e, ind=1):
    if not isinstance(e, list):
        if isinstance(e, Q):
            return '"' + e.replace("\\", "\\\\").replace('"', '\\"') + '"'
        return e
    if all(not isinstance(c, list) for c in e):
        return "(" + " ".join(dump(c) for c in e) + ")"
    pad = "\t" * ind
    head = []
    i = 0
    while i < len(e) and not isinstance(e[i], list):
        head.append(dump(e[i]))
        i += 1
    return "(" + " ".join(head) + "".join("\n" + pad + dump(c, ind + 1) for c in e[i:]) + "\n" + "\t" * (ind - 1) + ")"


def lib_symbol(lib, name):
    with open(os.path.join(SYMDIR, lib + ".kicad_sym"), encoding="utf-8") as f:
        tree = parse(f.read())
    for e in tree:
        if isinstance(e, list) and e[0] == "symbol" and e[1] == name:
            e[1] = Q(f"{lib}:{name}")
            return e
    raise SystemExit(f"{lib}:{name} not found")


# ------------------------------------------------------------------ project symbols (ESP32, A4988)
F = "(effects (font (size 1.27 1.27)))"
FH = "(effects (font (size 1.27 1.27)) (hide yes))"


def make_symbol(name, ref, fpid, descr, half_w, left, right, top):
    """left/right: [(number, name, type)] top to bottom, 2.54 mm pitch, pins 5.08 long."""
    n = max(len(left), len(right))
    y0 = top
    bot = y0 - 2.54 * (n - 1)
    s = [f'(symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
         f'(property "Reference" "{ref}" (at {-half_w} {y0 + 3.81} 0) (effects (font (size 1.27 1.27)) (justify left)))',
         f'(property "Value" "{name}" (at {-half_w} {bot - 3.81} 0) (effects (font (size 1.27 1.27)) (justify left)))',
         f'(property "Footprint" "{fpid}" (at 0 0 0) {FH})',
         f'(property "Datasheet" "" (at 0 0 0) {FH})',
         f'(property "Description" "{descr}" (at 0 0 0) {FH})',
         f'(symbol "{name}_0_1" (rectangle (start {-half_w} {y0 + 2.54}) (end {half_w} {bot - 2.54}) '
         '(stroke (width 0.254) (type default)) (fill (type background))))',
         f'(symbol "{name}_1_1"']
    for side, pins in ((-1, left), (1, right)):
        for i, (num, pname, typ) in enumerate(pins):
            x = side * (half_w + 5.08)
            ang = 0 if side < 0 else 180
            s.append(f'(pin {typ} line (at {x} {y0 - 2.54 * i:.2f} {ang}) (length 5.08) '
                     f'(name "{pname}" {F}) (number "{num}" {F}))')
    s.append(") (embedded_fonts no))")
    return "\n".join(s)


ESP_L = [("1", "VIN", "power_in"), ("2", "GND", "power_in"), ("3", "D13", "bidirectional"),
         ("4", "D12", "bidirectional"), ("5", "D14", "bidirectional"), ("6", "D27", "bidirectional"),
         ("7", "D26", "bidirectional"), ("8", "D25", "bidirectional"), ("9", "D33", "bidirectional"),
         ("10", "D32", "bidirectional"), ("11", "D35", "input"), ("12", "D34", "input"),
         ("13", "VN", "input"), ("14", "VP", "input"), ("15", "EN", "input")]
ESP_R = [("16", "3V3", "power_out"), ("17", "GND", "power_in"), ("18", "D15", "bidirectional"),
         ("19", "D2", "bidirectional"), ("20", "D4", "bidirectional"), ("21", "RX2/GPIO16", "input"),
         ("22", "TX2/GPIO17", "output"), ("23", "D5", "bidirectional"), ("24", "D18", "bidirectional"),
         ("25", "D19", "bidirectional"), ("26", "D21", "bidirectional"), ("27", "RX0", "input"),
         ("28", "TX0", "output"), ("29", "D22", "bidirectional"), ("30", "D23", "bidirectional")]
A49_L = [("1", "~{EN}", "input"), ("2", "MS1", "input"), ("3", "MS2", "input"), ("4", "MS3", "input"),
         ("5", "~{RST}", "input"), ("6", "~{SLP}", "passive"), ("7", "STEP", "input"), ("8", "DIR", "input")]
A49_R = [("9", "VMOT", "power_in"), ("10", "GND", "power_in"), ("11", "2B", "output"), ("12", "2A", "output"),
         ("13", "1A", "output"), ("14", "1B", "output"), ("15", "VDD", "power_in"), ("16", "GND", "power_in")]
CUSTOM = {
    "ESP32_DevKit_V1": make_symbol("ESP32_DevKit_V1", "U", "cat_feeder:ESP32_DevKit_V1_30pin",
                                   "ESP32 DevKit V1 30-pin module on female headers", 10.16, ESP_L, ESP_R, 17.78),
    "A4988": make_symbol("A4988", "U", "cat_feeder:A4988_Module",
                         "A4988 stepper driver carrier (Pololu pinout) on female headers", 7.62, A49_L, A49_R, 8.89),
}

# ------------------------------------------------------------------ read the board
board = pcbnew.LoadBoard(PCB)
PARTS = {}
for fp in board.GetFootprints():
    nets = {}
    for p in fp.Pads():
        if p.GetNumber():
            n = p.GetNetname()
            if n.startswith("unconnected-"):                # written by an earlier run: an unused pin
                n = ""
            nets[p.GetNumber()] = nets.get(p.GetNumber()) or n
    PARTS[fp.GetReference()] = dict(value=fp.GetValue(), fpid=fp.GetFPIDAsString(), nets=nets,
                                    in_bom=not fp.IsExcludedFromBOM())


def symbol_for(ref, part):
    if ref == "U1":
        return "cat_feeder", "ESP32_DevKit_V1"
    if ref == "U2":
        return "cat_feeder", "A4988"
    if ref[0] == "H":
        return "Mechanical", "MountingHole"
    if ref[0] in "RW":
        return "Device", "R"
    if ref[0] == "C":
        return "Device", "C_Polarized"
    if "TerminalBlock" in part["fpid"]:
        return "Connector", "Screw_Terminal_01x02"
    return "Connector", f"Conn_01x{len(part['nets']):02d}_Pin"


# ------------------------------------------------------------------ sheet layout (A3, mm, y down)
POS = {
    # power entry: 12 V in and out, the 5 V inputs, bulk caps, the 0R link
    "J1": (45.72, 48.26), "J2": (45.72, 63.5), "J4": (45.72, 78.74), "J11": (45.72, 93.98),
    "J9": (45.72, 116.84), "J3": (45.72, 132.08),
    "C1": (91.44, 55.88), "C2": (91.44, 86.36), "W1": (91.44, 124.46, 270),
    # ESP32 + Mega TX1 -> ESP32 RX2 divider (drawn with wires, see WIRES)
    "U1": (167.64, 88.9), "R1": (220.98, 83.82, 90), "R2": (213.36, 93.98, 180), "R3": (213.36, 101.6),
    # stepper
    "U2": (330.2, 78.74), "J12": (370.84, 68.58), "J14": (370.84, 99.06),
    # bottom-edge signal connectors
    "J7": (30.48, 182.88), "J6": (78.74, 182.88), "J8": (127.0, 182.88),
    "J10": (175.26, 182.88), "J5": (223.52, 182.88), "J13": (271.78, 182.88),
    # mounting holes
    "H1": (35.56, 233.68), "H2": (50.8, 233.68), "H3": (66.04, 233.68), "H4": (81.28, 233.68),
}
# The divider is drawn as a circuit: ESP32 RX2 -> node N; R1 from N to Mega TX1; R2 + R3 from N to GND.
N = (213.36, 83.82)
WIRED = {("U1", "21"), ("R1", "1"), ("R2", "1"), ("R2", "2"), ("R3", "1")}
WIRES = [((182.88, 83.82), N), (N, (217.17, 83.82)), (N, (213.36, 90.17)), ((213.36, 97.79), (218.44, 97.79))]
JUNCTIONS = [N, (213.36, 97.79)]
NET_LABELS = [("ESP_RX2", N, 90), ("DIV_MID", (218.44, 97.79), 0)]
FLAGS = [("+12V", (66.04, 33.02)), ("GND", (76.2, 33.02)), ("+5V_ESP", (66.04, 109.22)),
         ("+5V_DEV_IN", (66.04, 139.7)), ("+5V_DEV", (106.68, 139.7))]
BOXES = [((15.24, 22.86), (119.38, 157.48), "POWER ENTRY  (top edge of the board)"),
         ((127.0, 22.86), (284.48, 157.48), "ESP32 + SERIAL LEVEL DIVIDER  (Mega TX1 5 V -> ESP32 RX2 3.3 V)"),
         ((292.1, 22.86), (406.4, 157.48), "STEPPER DRIVER + MOTOR"),
         ((15.24, 165.1), (309.88, 210.82), "SIGNAL CONNECTORS  (bottom edge, one row, left to right)"),
         ((15.24, 218.44), (96.52, 243.84), "MOUNTING  (M3, 10 mm standoffs)")]
NOTES = [
    "NOTES",
    "1. Three MP1584EN fixed 5 V buck modules sit OFF the board, each fed 12 V from J2 / J4 / J11:",
    "   #1 OUT -> J9 (ESP32 VIN only)   #2 OUT -> Arduino Mega 5V/GND pins direct   #3 OUT -> J3 (all 5 V devices).",
    "   Measure each module 4.9 - 5.1 V before connecting. All grounds are common.",
    "2. W1 is a 0 R wire link that carries +5V_DEV_IN over the four motor traces (single-layer board).",
    "3. R1/R2+R3 divide the Mega TX1 (5 V) to about 3.3 V for ESP32 RX2. ESP32 TX2 (3.3 V) drives Mega RX1 directly.",
    "4. A4988: MS1 + MS2 high = 1/8 step, RST tied to SLP. Set the current limit before connecting the motor.",
    "5. U1 has a second row of pads for 0.9 in wide ESP32 boards (same pins, duplicate pad numbers).",
    "6. Arduino Mega pins are on J5, J6, J14 (Dupont wires). Labels = PCB net names.",
]


def eff(size=1.27, hide=False, just=None, bold=False):
    j = f" (justify {just})" if just else ""
    return (f"(effects (font (size {size} {size}){' (bold yes)' if bold else ''}){j}"
            f"{' (hide yes)' if hide else ''})")


def pins_of(sym):
    out = []
    for sub in sym:
        if isinstance(sub, list) and sub[0] == "symbol":
            m = re.search(r"_(\d+)_(\d+)$", sub[1])
            if m and m.group(1) in ("0", "1"):
                for e in sub:
                    if isinstance(e, list) and e[0] == "pin":
                        at = next(c for c in e if isinstance(c, list) and c[0] == "at")
                        num = next(c for c in e if isinstance(c, list) and c[0] == "number")[1]
                        out.append((str(num), float(at[1]), float(at[2]), float(at[3])))
    return out


def prop_at(sym, key):
    for e in sym:
        if isinstance(e, list) and e[0] == "property" and e[1] == key:
            at = next(c for c in e if isinstance(c, list) and c[0] == "at")
            return float(at[1]), float(at[2])
    return 0.0, 0.0


LIBSYMS = {}


def get_sym(lib, name):
    key = f"{lib}:{name}"
    if key not in LIBSYMS:
        if lib == "cat_feeder":
            e = parse(CUSTOM[name])
            e[1] = Q(key)
        else:
            e = lib_symbol(lib, name)
        LIBSYMS[key] = e
    return LIBSYMS[key]


items = []
labels = 0
ncs = 0


def label(text, x, y, ang):
    global labels
    just = "left" if ang in (0, 90) else "right"
    items.append(f'(global_label "{text}" (shape passive) (at {x:.2f} {y:.2f} {ang}) (fields_autoplaced yes) '
                 f'{eff(just=just)} (uuid "{uid("lab", text, f"{x:.2f}", f"{y:.2f}")}"))')
    labels += 1


def rotate(px, py, rot):
    """library point (y up) -> offset on the sheet (y down) for a symbol turned rot degrees CCW"""
    c, s_ = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[rot]
    return px * c - py * s_, -(px * s_ + py * c)


def place_symbol(ref, lib_id, value, fpid, x, y, rot=0, in_bom=True, on_board=True, nets=None, power=False):
    global ncs
    lib, name = lib_id.split(":")
    sym = get_sym(lib, name)
    su = uid("sym", ref)
    pins = pins_of(sym)
    if lib == "Device":                                  # R / C: ref + value beside the body, upright
        if rot in (90, 270):
            rp, vp = (x, y - 2.54, None), (x, y + 2.54, None)
        else:                    # KiCad mirrors field justification with the symbol: flip it for 180 deg
            dx = 3.81 if name.startswith("C") else 2.54
            j = "right" if rot == 180 else "left"
            rp, vp = (x + dx, y - 1.27, j), (x + dx, y + 1.27, j)
    else:
        (rx, ry), (vx, vy) = prop_at(sym, "Reference"), prop_at(sym, "Value")
        rp, vp = (x + rx, y - ry, None), (x + vx, y - vy, None)
    fa = 90 if rot in (90, 270) else 0                   # field angle is relative to the symbol: keep text level
    s = [f'(symbol (lib_id "{lib_id}") (at {x:.2f} {y:.2f} {rot}) (unit 1) (exclude_from_sim no) '
         f'(in_bom {"yes" if in_bom else "no"}) (on_board {"yes" if on_board else "no"}) (dnp no) '
         f'(uuid "{su}")',
         f'(property "Reference" "{ref}" (at {rp[0]:.2f} {rp[1]:.2f} {fa}) {eff(hide=power, just=rp[2])})',
         f'(property "Value" "{value}" (at {vp[0]:.2f} {vp[1]:.2f} {fa}) {eff(just=vp[2])})',
         f'(property "Footprint" "{fpid}" (at {x:.2f} {y:.2f} 0) {eff(hide=True)})',
         f'(property "Datasheet" "" (at {x:.2f} {y:.2f} 0) {eff(hide=True)})',
         f'(property "Description" "" (at {x:.2f} {y:.2f} 0) {eff(hide=True)})']
    for num, *_ in pins:
        s.append(f'(pin "{num}" (uuid "{uid("pin", ref, num)}"))')
    s.append(f'(instances (project "{NAME}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')
    items.append("\n".join(s))
    if nets is None:
        return su, pins
    for num, px, py, pa in pins:
        ox, oy = rotate(px, py, rot)
        X, Y = x + ox, y + oy
        n = nets.get(num, "")
        if (ref, num) in WIRED:
            continue
        if n:
            label(n, X, Y, int((pa + rot + 180) % 360))
        else:
            items.append(f'(no_connect (at {X:.2f} {Y:.2f}) (uuid "{uid("nc", ref, num)}"))')
            ncs += 1
    return su, pins


SYMUUID = {}
missing = sorted(set(PARTS) - set(POS))
if missing:
    raise SystemExit(f"no sheet position for {missing}")
for ref, part in sorted(PARTS.items()):
    lib, name = symbol_for(ref, part)
    x, y, *r = POS[ref]
    su, pins = place_symbol(ref, f"{lib}:{name}", part["value"], part["fpid"], x, y, r[0] if r else 0,
                            in_bom=part["in_bom"],
                           nets=part["nets"])
    pin_nums = {p[0] for p in pins}
    if pin_nums != set(part["nets"]):
        raise SystemExit(f"{ref}: symbol pins {sorted(pin_nums)} != pads {sorted(part['nets'])}")
    SYMUUID[ref] = su
for i, (n, (x, y)) in enumerate(FLAGS):
    place_symbol(f"#FLG0{i + 1}", "power:PWR_FLAG", "PWR_FLAG", "", x, y, in_bom=False, on_board=False,
                 nets={"1": n}, power=True)

for a, b in WIRES:
    items.append(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) '
                 f'(uuid "{uid("wire", str(a), str(b))}"))')
for j in JUNCTIONS:
    items.append(f'(junction (at {j[0]} {j[1]}) (diameter 0) (color 0 0 0 0) (uuid "{uid("junc", str(j))}"))')
for n, (x, y), ang in NET_LABELS:
    label(n, x, y, ang)

for (a, b, title) in BOXES:
    items.append(f'(rectangle (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (stroke (width 0.254) (type dash)) '
                 f'(fill (type none)) (uuid "{uid("box", title)}"))')
    items.append(f'(text "{title}" (exclude_from_sim no) (at {a[0] + 2.54} {a[1] + 3.81} 0) '
                 f'{eff(2.0, just="left", bold=True)} (uuid "{uid("boxt", title)}"))')
for i, line in enumerate(NOTES):
    items.append(f'(text "{line}" (exclude_from_sim no) (at 106.68 {223.52 + 3.3 * i:.2f} 0) '
                 f'{eff(1.778 if i else 2.0, just="left", bold=(i == 0))} (uuid "{uid("note", str(i))}"))')

today = datetime.date.today().isoformat()
sch = ["(kicad_sch", "(version 20260306)", '(generator "eeschema")', '(generator_version "10.0")',
       f'(uuid "{ROOT}")', '(paper "A3")',
       f'(title_block (title "Smart Cat Feeder v9 - Controller Board") (date "{today}") (rev "D") '
       '(comment 1 "Single-layer PCB 153 x 56 mm, copper bottom: cat_feeder_v9.kicad_pcb") '
       '(comment 2 "Generated by tools/sch_v9.py from the board nets"))',
       "(lib_symbols"]
sch += [dump(e, 2) for e in LIBSYMS.values()]
sch.append(")")
sch += [dump(parse(it), 1) for it in items]
sch += ['(sheet_instances (path "/" (page "1")))', "(embedded_fonts no)", ")"]
with open(SCH, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(sch) + "\n")
print(f"schematic: {len(PARTS)} parts, {labels} labels, {ncs} no-connects -> {SCH}")

# ------------------------------------------------------------------ project files
with open(os.path.join(OUT, "cat_feeder.kicad_sym"), "w", encoding="utf-8", newline="\n") as f:
    f.write('(kicad_symbol_lib (version 20251024) (generator "kicad_symbol_editor") (generator_version "10.0")\n')
    for v in CUSTOM.values():
        f.write(dump(parse(v), 2) + "\n")
    f.write(")\n")
with open(os.path.join(OUT, "sym-lib-table"), "w", newline="\n") as f:
    f.write('(sym_lib_table\n\t(version 7)\n'
            '\t(lib (name "cat_feeder") (type "KiCad") (uri "${KIPRJMOD}/cat_feeder.kicad_sym") (options "") '
            '(descr "Smart Cat Feeder modules"))\n)\n')
pro = {
    "meta": {"filename": NAME + ".kicad_pro", "version": 3},
    "net_settings": {"meta": {"version": 4}, "classes": [{
        "name": "Default", "clearance": 0.4, "track_width": 0.6, "via_diameter": 1.2, "via_drill": 0.6,
        "microvia_diameter": 0.5, "microvia_drill": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
        "diff_pair_width": 0.2, "bus_width": 12, "wire_width": 6, "line_style": 0, "priority": 2147483647,
        "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"}],
        "net_colors": None, "netclass_assignments": None, "netclass_patterns": []},
    "sheets": [[ROOT, "Root"]],
    "boards": [], "text_variables": {},
}
with open(os.path.join(OUT, NAME + ".kicad_pro"), "w", newline="\n") as f:
    json.dump(pro, f, indent=2)

# ------------------------------------------------------------------ schematic netlist -> board
net_file = os.path.join(OUT, NAME + ".net")
subprocess.run([CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", net_file, SCH],
               check=True, capture_output=True)
with open(net_file, encoding="utf-8") as f:
    tree = parse(f.read())
os.remove(net_file)
NODE = {}
for sec in tree:
    if isinstance(sec, list) and sec[0] == "nets":
        for n in sec[1:]:
            nm = next(c for c in n if isinstance(c, list) and c[0] == "name")[1]
            for c in n:
                if isinstance(c, list) and c[0] == "node":
                    r = next(d for d in c if isinstance(d, list) and d[0] == "ref")[1]
                    pn = next(d for d in c if isinstance(d, list) and d[0] == "pin")[1]
                    NODE[(str(r), str(pn))] = str(nm)

nets = {}
bad = []
added = 0
for fp in board.GetFootprints():
    ref = fp.GetReference()
    fp.SetPath(pcbnew.KIID_PATH("/" + SYMUUID[ref]))
    fp.SetSheetname("/")
    fp.SetSheetfile(NAME + ".kicad_sch")
    for p in fp.Pads():
        if not p.GetNumber():
            continue
        want = NODE.get((ref, p.GetNumber()), "")
        have = p.GetNetname()
        if have.startswith("unconnected-"):
            have = ""
        if have:
            if have != want:
                bad.append(f"{ref}.{p.GetNumber()}: board {have} / schematic {want}")
        elif want:
            if want not in nets:
                ni = board.FindNet(want)
                if ni is None:
                    ni = pcbnew.NETINFO_ITEM(board, want)
                    board.Add(ni)
                nets[want] = ni
            p.SetNet(nets[want])
            added += 1
if bad:
    raise SystemExit("schematic and board disagree:\n  " + "\n  ".join(bad))
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(PCB, board)
print(f"board linked: {len(SYMUUID)} footprints, {added} unused pads named from the schematic")
