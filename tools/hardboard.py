"""Hardboard (3 mm, hand-cut) version of the Smart Cat Feeding Station body + platform.

Outputs (output/hardboard):
  hardboard_panels.dxf      all panels 1:1 (mm), layers CUT / DRILL / MARK / TEXT
  hardboard_panels.svg      same layout, 1:1
  cut_sheets.pdf            cover (cut list, battens, printed parts, assembly) + one dimensioned page per panel
  templates_1to1_A4.pdf     every panel at full size, tiled on A4 - print at 100 % and tape together
  printed_extras/*.stl      small printed parts needed by the hardboard build

Geometry comes from cat_feeder.py (v7: bowl inside, 150 x 175 window, 340 mm platform).
Each panel is drawn as seen from OUTSIDE (or from above), origin = bottom-left corner.
"""
import math, os, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import cat_feeder as cf  # noqa: E402
import cadquery as cq  # noqa: E402
import ezdxf  # noqa: E402
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402

OUT = os.path.join(HERE, "output", "hardboard")
os.makedirs(os.path.join(OUT, "printed_extras"), exist_ok=True)

TH = 3.0          # hardboard thickness
BAT = 12.0        # batten section (12 x 12 mm softwood)
W = 2 * cf.HW     # 200 outside width
D = cf.CY1        # 200 outside depth (front face Y=0 .. back Y=200)
HT = cf.H         # 265 top of the walls
WALL_H = HT - TH  # walls stand on the floor panel: z 3..265
IN_W = W - 2 * TH  # 194 front/back fit between the sides

# ------------------------------------------------------------------ shape helpers
class Panel:
    def __init__(self, name, qty, w, h, outline=None, note=""):
        self.name, self.qty, self.w, self.h, self.note = name, qty, w, h, note
        self.outline = outline or rect(0, 0, w, h)
        self.cuts, self.holes, self.marks, self.labels = [], [], [], []

    def cut(self, poly, label):
        self.cuts.append((poly, label)); return self

    def hole(self, x, y, d, label):
        self.holes.append((x, y, d, label)); return self

    def mark(self, poly, label=""):
        self.marks.append((poly, label)); return self


def rect(x0, y0, x1, y1):
    return [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]


def rrect(x0, y0, x1, y1, r):
    b = math.tan(math.radians(22.5))
    return [(x0 + r, y0, 0), (x1 - r, y0, b), (x1, y0 + r, 0), (x1, y1 - r, b),
            (x1 - r, y1, 0), (x0 + r, y1, b), (x0, y1 - r, 0), (x0, y0 + r, b)]


def chamfer_rect(w, h, c):
    return [(c, 0, 0), (w - c, 0, 0), (w, c, 0), (w, h - c, 0), (w - c, h, 0), (c, h, 0), (0, h - c, 0), (0, c, 0)]


def notched(w, h, notches):
    """Rectangle with rectangular corner notches: notches = {'tl': (nx, ny), 'tr': ..., 'bl':..., 'br':...}."""
    pts = []
    bl, br, tr, tl = (notches.get(k) for k in ("bl", "br", "tr", "tl"))
    pts += [(0, bl[1]), (bl[0], bl[1]), (bl[0], 0)] if bl else [(0, 0)]
    pts += [(w - br[0], 0), (w - br[0], br[1]), (w, br[1])] if br else [(w, 0)]
    pts += [(w, h - tr[1]), (w - tr[0], h - tr[1]), (w - tr[0], h)] if tr else [(w, h)]
    pts += [(tl[0], h), (tl[0], h - tl[1]), (0, h - tl[1])] if tl else [(0, h)]
    return [(x, y, 0) for x, y in pts]


def to_xy(poly, seg=10):
    """Bulge polyline -> closed list of points."""
    out = []
    n = len(poly)
    for i in range(n):
        x0, y0, b = poly[i]
        x1, y1, _ = poly[(i + 1) % n]
        out.append((x0, y0))
        if abs(b) > 1e-9:
            th = 4 * math.atan(b)
            dx, dy = x1 - x0, y1 - y0
            c = math.hypot(dx, dy)
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            k = (1 - b * b) / (4 * b)
            cx, cy = mx - dy * k, my + dx * k
            r = c / (2 * math.sin(th / 2))
            a0 = math.atan2(y0 - cy, x0 - cx)
            for j in range(1, seg):
                a = a0 + th * j / seg
                out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    out.append(out[0])
    return out


def bbox(poly):
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
    return min(xs), min(ys), max(xs), max(ys)

# ------------------------------------------------------------------ the panels
P = []
Z = lambda z: z - TH                   # wall panel v from cabinet z
rad = cf.OPEN_R

# 1 floor (top view: u = X + 100, v = Y, front edge at the bottom)
f = Panel("A  Floor", 1, W, D, note="Top view. Front edge (cat side) at the bottom.")
for name, (cx, cy, sx, sy, _) in cf.BOARDS.items():
    f.mark(rect(cx - sx / 2 + 100, cy - sy / 2, cx + sx / 2 + 100, cy + sy / 2), name.replace("_", " "))
    for dx in (-1, 1):
        for dy in (-1, 1):
            f.hole(cx + dx * (sx / 2 - 3) + 100, cy + dy * (sy / 2 - 3), 3.2, f"M3 standoff ({name})")
rx, ry = cf.RDM_C
f.mark(rect(rx - 9.5 + 100, ry - 19.25, rx + 9.5 + 100, ry + 19.25), "RDM6300 (glue the 2 printed end cradles)")
for (x0, y0) in ((TH, TH), (W - TH - BAT, TH), (TH, D - TH - BAT), (W - TH - BAT, D - TH - BAT)):
    f.mark(rect(x0, y0, x0 + BAT, y0 + BAT), "corner batten")
f.mark(rect(TH, cf.BAY_Y0, W - TH, cf.BAY_Y0 + TH), "partition H")
P.append(f)

# 2 left side (outside view: front edge on the RIGHT)
ls = Panel("B  Left side", 1, D, WALL_H, note="Outside view. Front edge (cat side) on the RIGHT.")
u = lambda y: D - y
ls.mark(rect(u(TH + BAT), 0, u(TH), WALL_H), "front corner batten")
ls.mark(rect(u(D - TH), 0, u(D - TH - BAT), WALL_H), "back corner batten")
ls.mark(rect(u(165), Z(cf.SH_Z - BAT), u(16), Z(cf.SH_Z)), "shelf rail batten (top = shelf underside)")
ls.mark(rect(u(185), Z(cf.BAY_Z1 - BAT), u(cf.BAY_Y0 + 3), Z(cf.BAY_Z1)), "bay-lid ledge batten")
P.append(ls)

# 3 right side (outside view: front edge on the LEFT)
rs = Panel("C  Right side", 1, D, WALL_H, note="Outside view. Front edge (cat side) on the LEFT.")
rs.hole(cf.GX_Y, Z(cf.GX_Z), cf.GX_HOLE, "GX16 platform-cable socket")
rs.mark(rect(TH, 0, TH + BAT, WALL_H), "front corner batten")
rs.mark(rect(D - TH - BAT, 0, D - TH, WALL_H), "back corner batten")
rs.mark(rect(16, Z(cf.SH_Z - BAT), 165, Z(cf.SH_Z)), "shelf rail batten")
rs.mark(rect(cf.GX_Y + 12, Z(cf.BAY_Z1 - BAT), 185, Z(cf.BAY_Z1)), "bay-lid ledge batten")
P.append(rs)

# 4 front panel (outside/cat view: u = X + 97)
fr = Panel("D  Front panel", 1, IN_W, WALL_H, note="Cat's view. Fits between the side panels.")
X = lambda x: x + IN_W / 2
z0, z1 = cf.OPEN_ZC - cf.OPEN_H / 2, cf.OPEN_ZC + cf.OPEN_H / 2
fr.cut(rrect(X(-cf.OPEN_W / 2), Z(z0), X(cf.OPEN_W / 2), Z(z1), rad), f"Cat window {cf.OPEN_W:.0f} x {cf.OPEN_H:.0f}, R{rad:.0f} corners")
ow, oh = 22.6, 12.2
fr.cut(rect(X(cf.OLED_X) - ow / 2, Z(cf.OLED_Z + 3) - oh / 2, X(cf.OLED_X) + ow / 2, Z(cf.OLED_Z + 3) + oh / 2), "OLED window 22.6 x 12.2")
for dx in (-11.75, 11.75):
    for dz in (-11.9, 11.9):
        fr.hole(X(cf.OLED_X + dx), Z(cf.OLED_Z + dz), 2.2, "M2 OLED screw")
fr.hole(X(cf.TOF_X + cf.TOF_CHIP_DX), Z(cf.TOF_Z + cf.TOF_CHIP_DZ), 8.0, "VL53L0X sensor window")
for dx in (-cf.TOF_HOLE_DX, cf.TOF_HOLE_DX):
    fr.hole(X(cf.TOF_X + dx), Z(cf.TOF_Z), 2.2, "M2 VL53L0X screw")
for s in (-1, 1):
    fr.hole(X(s * 50), Z(20), 3.4, "M3 L-bracket to platform")
fr.mark(rect(X(-23), Z(cf.RFID_ZC - 16), X(23), Z(cf.RFID_ZC + 16)), "RDM6300 antenna (glue inside)")
fr.mark(rect(0, 0, BAT, WALL_H), "corner batten"); fr.mark(rect(IN_W - BAT, 0, IN_W, WALL_H), "corner batten")
P.append(fr)

# 5 back panel (outside view: u = 97 - X), removable
bk = Panel("E  Back panel (removable)", 1, IN_W, WALL_H, note="Outside view. Screwed to the back corner battens; motor + tube stay on it.")
XB = lambda x: IN_W / 2 - x
A = cf.AXIS_Z
bk.hole(XB(0), Z(A), cf.NEMA_PILOT_D + 0.6, "NEMA 17 pilot")
for dx in (-1, 1):
    for dz in (-1, 1):
        bk.hole(XB(dx * cf.NEMA_HOLE_SP / 2), Z(A + dz * cf.NEMA_HOLE_SP / 2), 3.4, "M3 NEMA 17")
        bk.hole(XB(dx * cf.FL_HOLE), Z(A + dz * cf.FL_HOLE), 3.4, "M3 auger-tube flange")
    bk.hole(XB(dx * 43), Z(A), 3.4, "M3 motor-cover tab")
    bk.hole(XB(dx * 15), Z(cf.DUCT_Z0 + 9), 3.4, "M3 cable-duct tab")
bk.cut(rect(XB(7), Z(cf.DUCT_Z0 + 3), XB(-7), Z(cf.BAY_Z1 - 2)), "motor cable slot 14 x 11")
bk.hole(XB(cf.DC_X), Z(cf.PWR_Z), 11.0, "12 V DC jack")
bk.cut(rect(XB(cf.SW_X + 6.5), Z(cf.PWR_Z - 9.6), XB(cf.SW_X - 6.5), Z(cf.PWR_Z + 9.6)), "rocker switch 13 x 19.2")
bk.cut(rect(XB(cf.USB_X + 6.5), Z(cf.USB_Z - 4), XB(cf.USB_X - 6.5), Z(cf.USB_Z + 4)), "USB-C slot 13 x 8")
for k in range(4):
    x = -44 + k * 6
    bk.cut(rect(XB(x + 1.5), Z(8), XB(x - 1.5), Z(30)), "vent 3 x 22")
for uu in (BAT / 2, IN_W - BAT / 2):
    for vv in (20, 130, 240):
        bk.hole(uu, vv, 3.0, "wood screw into corner batten")
bk.mark(rect(0, 0, BAT, WALL_H), "corner batten"); bk.mark(rect(IN_W - BAT, 0, IN_W, WALL_H), "corner batten")
P.append(bk)

# 6 roof (top view: u = X + 100, v = Y), removable
rf = Panel("F  Roof (removable)", 1, W, D, note="Top view. Front edge at the bottom. Hopper neck goes through the slot.")
nw, nl = cf.SLOT_IN[0] + 2 * cf.NECK_WALL + 0.6, cf.SLOT_IN[1] + 2 * cf.NECK_WALL + 0.6
rf.cut(rect(100 - nw / 2, cf.INLET_Y - nl / 2, 100 + nw / 2, cf.INLET_Y + nl / 2), f"hopper neck slot {nw:.1f} x {nl:.1f}")
for uu in (TH + BAT / 2, W - TH - BAT / 2):
    for vv in (TH + BAT / 2, D - TH - BAT / 2):
        rf.hole(uu, vv, 3.0, "wood screw into corner batten")
for s in (-1, 1):
    rf.hole(100 + s * 22, cf.TUBE_Y0 + 2, 3.4, "M3 tube clip (printed)")
P.append(rf)

# 7 partition
pa = Panel("G  Electronics-bay partition", 1, IN_W, cf.BAY_Z1 - TH, note="Stands on the floor at Y 120 (front face).")
pa.cut(rect(X(-90), 0, X(-74), 12), "cable notch 16 x 12 (front-panel wires)")
P.append(pa)

# 8 electronics lid
ly0 = cf.BAY_Y0 + TH
lh = D - TH - ly0
el = Panel("H  Electronics-bay lid", 1, IN_W, lh,
           outline=notched(IN_W, lh, {"tl": (BAT, BAT), "tr": (BAT, BAT)}),
           note="Top view. Back edge at the top (notches clear the back corner battens).")
el.cut(rect(X(-8), 153 - ly0, X(8), 163 - ly0), "1 kg cell cable hole 16 x 10")
el.hole(BAT / 2, 130 - ly0, 3.0, "screw into left ledge"); el.hole(BAT / 2, 178 - ly0, 3.0, "screw into left ledge")
el.hole(IN_W - BAT / 2, 160 - ly0, 3.0, "screw into right ledge"); el.hole(IN_W - BAT / 2, 178 - ly0, 3.0, "screw into right ledge")
P.append(el)

# 9 bowl shelf
sy0, sy1 = TH + BAT + 1, 165.0
sh = Panel("J  Bowl shelf", 1, IN_W, sy1 - sy0, note="Top view. Front edge at the bottom. Rests on the two shelf-rail battens.")
for x in cf.C1_HOLES_FIX:
    sh.hole(X(x), cf.BOWL_Y - sy0, 4.5, "M4 to printed bowl fixed block")
sh.mark(rect(X(12), cf.BOWL_Y - 10 - sy0, X(43), cf.BOWL_Y + 10 - sy0), "printed bowl fixed block")
sh.cut(rect(X(-8), 150 - sy0, X(8), sy1 - sy0 + 0.001), "cable notch 16 x 15")
for uu in (BAT / 2, IN_W - BAT / 2):
    for y in (40, 150):
        sh.hole(uu, y - sy0, 3.0, "screw into rail batten")
P.append(sh)

# 10 + 11 platform
PW, PL = W, cf.P_SPEC[3] - cf.P_SPEC[2]
pv = lambda y: y - cf.P_SPEC[2]
pt = Panel("K  Platform top", 1, PW, PL, outline=chamfer_rect(PW, PL, 20),
           note="Top view. Cat-side edge at the bottom, cabinet side at the top. Battens glued UNDER it.")
for x in cf.C10_HOLES_FREE:
    pt.hole(x + 100, pv(cf.PC_Y), 4.5, "M4 countersunk to spacer + cell")
pt.mark(rect(8, 20, 20, PL - 20), "frame batten (under)"); pt.mark(rect(PW - 20, 20, PW - 8, PL - 20), "frame batten (under)")
pt.mark(rect(20, 8, PW - 20, 20), "frame batten (under)"); pt.mark(rect(20, PL - 20, PW - 20, PL - 8), "frame batten (under)")
pt.mark(rect(20, 100, PW - 20, 112), "cross batten (under)"); pt.mark(rect(20, PL - 112, PW - 20, PL - 100), "cross batten (under)")
pt.mark(rect(100 - 43, pv(cf.PC_Y) - 10, 100 - 12, pv(cf.PC_Y) + 10), "printed spacer (under)")
P.append(pt)

pb = Panel("L  Platform base", 1, PW, PL, outline=chamfer_rect(PW, PL, 20),
           note="Top view. Cat-side edge at the bottom. 4 rubber feet (>= 6 mm) underneath clear the M5 screw heads.")
for x in cf.C10_HOLES_FIX:
    pb.hole(x + 100, pv(cf.PC_Y), 5.5, "M5 to printed fixed block + cell")
pb.mark(rect(112, pv(cf.PC_Y) - 10, 143, pv(cf.PC_Y) + 10), "printed platform fixed block")
for uu in (8, PW - 20):
    for vv in (20, PL - 32):
        pb.mark(rect(uu, vv, uu + 12, vv + 12), "overload stop block")
for s in (-1, 1):
    pb.hole(100 + s * 50, PL - 10, 3.4, "M3 L-bracket to front panel")
for uu in (30, PW - 30):
    for vv in (30, PL - 30):
        pb.mark(to_poly_circle := [(uu + 9 * math.cos(a), vv + 9 * math.sin(a), 0) for a in [i * math.pi / 8 for i in range(16)]], "rubber foot")
P.append(pb)

# ------------------------------------------------------------------ printed extras
def printed_extras():
    ex = {}
    # bowl fixed block: 31 x 20 x 8, 2x M4 (screws from under the hardboard shelf)
    b = cq.Workplane("XY").box(31, 20, 8).edges("|Z").chamfer(1.0)
    for x in cf.C1_HOLES_FIX:
        b = b.cut(cq.Workplane("XY").center(x - 27.5, 0).circle(2.25).extrude(10, both=True))
    ex["bowl_fixed_block"] = b
    # platform fixed block: 31 x 20 x 12 (base 3 mm -> cell at z 15), 2x M5
    pbk = cq.Workplane("XY").box(31, 20, 12).edges("|Z").chamfer(1.0)
    for x in cf.C10_HOLES_FIX:
        pbk = pbk.cut(cq.Workplane("XY").center(x - 27.5, 0).circle(2.75).extrude(10, both=True))
    ex["platform_fixed_block"] = pbk
    # tube clip: 60 x 16 x 4 flange under the roof + 250 deg snap ring around the tube front end
    top = cf.H
    fl = cq.Workplane("XY").box(60, 16, 4, centered=(True, True, False)).translate((0, cf.TUBE_Y0 + 2, top - 4))
    for s in (-1, 1):
        fl = fl.cut(cq.Workplane("XY").center(s * 22, cf.TUBE_Y0 + 2).circle(1.3).extrude(top + 1))
    ring = (cq.Workplane("XZ").center(0, (cf.AXIS_Z - 18 + top - 4) / 2)
            .rect(60, top - 4 - (cf.AXIS_Z - 18)).extrude(-4).translate((0, cf.TUBE_Y0, 0)).edges("|Y").chamfer(4))
    ring = ring.cut(cq.Workplane("XZ").center(0, cf.AXIS_Z).circle((cf.TUBE_OD + 0.4) / 2).extrude(-10).translate((0, cf.TUBE_Y0 - 3, 0)))
    ring = ring.cut(cq.Workplane("XY").box(32.4, 10, 20).translate((0, cf.TUBE_Y0 + 2, cf.AXIS_Z - 20)))
    ex["tube_clip"] = fl.union(ring)
    # RDM6300 end cradle (print 2): holds a short end of the board 19 mm above the floor
    cr = cq.Workplane("XY").box(12, 4.2, cf.RDM_Z0 - TH + 3, centered=(True, False, False))
    cr = cr.cut(cq.Workplane("XY").box(14, 1.2, 4, centered=(True, False, False)).translate((0, 0, cf.RDM_Z0 - TH)))
    ex["rdm6300_end_cradle_x2"] = cr.edges("|Z").chamfer(0.8)
    for n, s in ex.items():
        cq.exporters.export(s, os.path.join(OUT, "printed_extras", n + ".stl"), tolerance=0.05, angularTolerance=0.1)
    return list(ex)

# ------------------------------------------------------------------ battens + lists
BATTENS = [
    ("Cabinet corner posts", 4, WALL_H),
    ("Shelf rails (side walls, top at z 56)", 2, 165 - 16),
    ("Bay-lid ledge, left (top at z 38)", 1, 185 - (cf.BAY_Y0 + 3)),
    ("Bay-lid ledge, right (top at z 38)", 1, 185 - (cf.GX_Y + 12)),
    ("Platform top frame, long sides", 2, PL - 40),
    ("Platform top frame, short ends", 2, PW - 40),
    ("Platform top cross battens", 2, PW - 40),
    ("Platform overload stops (sand for a 1 mm gap)", 4, None),
]
PRINTED_KEPT = ["hopper", "hopper_lid", "auger_tube", "auger_screw", "motor_cover (with cable duct)",
                "bowl_plate", "bowl_spacer", "platform_spacer"]
HARDWARE = ["M3 x 8-16 screws + nuts (motor, tube flange, covers, brackets)", "M2 x 6 screws (OLED, VL53L0X)",
            "M4 x 16 (bowl block), M4 x 20 countersunk (platform top), M5 x 16 (platform block)",
            "3.5 x 16 wood screws (roof, back panel, lid, shelf)", "M3 x 10 nylon standoffs (boards)",
            "2 small steel L-brackets 20 x 20 (platform to front panel)", "4 rubber feet >= 6 mm (platform base)",
            "12 x 12 mm softwood batten, wood glue, sandpaper"]
ASSEMBLY = [
    "Cut all panels; drill holes; cut window/slots (drill corners, then jigsaw). Sand a 1-2 mm bevel on outside edges.",
    "Glue the 4 corner posts to the side panels (B, C) flush with the front/back edges, plus shelf rails and lid ledges.",
    "Glue + pin sides and front panel (D) onto the floor (A) and to the posts. Do NOT glue the back (E) or roof (F).",
    "Glue the partition (G). Fit nylon standoffs, boards, GX16, RDM6300 cradles; wire up. Screw on the lid (H).",
    "Bolt the motor, auger tube, motor cover and duct to the back panel (E); screw E to the back posts.",
    "Bolt the printed bowl block to the shelf (J), the 1 kg cell, spacer and bowl plate; screw J onto the rails.",
    "Screw the tube clip under the roof (F); screw F on; set the hopper's neck through the roof slot.",
    "Platform: glue the batten frame under the top (K); build the base (L) with block, 10 kg cell, stops and feet.",
    "Fix the platform to the front panel with the two L-brackets. Seal hardboard with varnish (cats, crumbs, wiping).",
]

# ------------------------------------------------------------------ DXF + SVG layout
def layout(panels=None):
    order = panels or P
    xs, ys, row_h, x, y, maxw = {}, {}, 0, 0, 0, 900
    for p in order:
        if x + p.w > maxw:
            x, y = 0, y + row_h + 40
            row_h = 0
        xs[p.name], ys[p.name] = x, y
        x += p.w + 30
        row_h = max(row_h, p.h)
    return xs, ys


def write_dxf(xs, ys, panels=None, path=None):
    panels = panels or P
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    for n, c, lt in (("CUT", 7, "CONTINUOUS"), ("DRILL", 5, "CONTINUOUS"), ("MARK", 8, "DASHED"), ("TEXT", 3, "CONTINUOUS")):
        doc.layers.add(n, color=c, linetype=lt)
    msp = doc.modelspace()
    for p in panels:
        ox, oy = xs[p.name], ys[p.name]
        sh = lambda poly: [(x + ox, y + oy, 0, 0, b) for x, y, b in poly]
        msp.add_lwpolyline(sh(p.outline), format="xyseb", close=True, dxfattribs={"layer": "CUT"})
        for poly, _ in p.cuts:
            msp.add_lwpolyline(sh(poly), format="xyseb", close=True, dxfattribs={"layer": "CUT"})
        for x, y, d, _ in p.holes:
            msp.add_circle((x + ox, y + oy), d / 2, dxfattribs={"layer": "DRILL"})
        for poly, _ in p.marks:
            msp.add_lwpolyline(sh(poly), format="xyseb", close=True, dxfattribs={"layer": "MARK"})
        msp.add_text(f"{p.name}  ({p.w:.1f} x {p.h:.1f})  x{p.qty}", height=5,
                     dxfattribs={"layer": "TEXT"}).set_placement((ox, oy - 9))
    doc.saveas(path or os.path.join(OUT, "hardboard_panels.dxf"))


def draw_panel(ax, p, ox=0, oy=0, lw=1.0, numbers=False):
    def plot(poly, **kw):
        pts = to_xy(poly)
        ax.plot([q[0] + ox for q in pts], [q[1] + oy for q in pts], **kw)
    plot(p.outline, color="black", lw=lw * 1.4)
    for poly, _ in p.marks:
        plot(poly, color="#9aa0a6", lw=lw * 0.6, ls=(0, (4, 3)))
    for poly, _ in p.cuts:
        plot(poly, color="#c0392b", lw=lw)
    for x, y, d, _ in p.holes:
        ax.add_patch(plt.Circle((x + ox, y + oy), d / 2, fill=False, color="#1f5fbf", lw=lw * 0.8))
        k = max(d / 2 + 2, 3)
        ax.plot([x + ox - k, x + ox + k], [y + oy, y + oy], color="#1f5fbf", lw=0.3)
        ax.plot([x + ox, x + ox], [y + oy - k, y + oy + k], color="#1f5fbf", lw=0.3)


def write_svg(xs, ys, panels=None, path=None):
    panels = panels or P
    xmax = max(xs[p.name] + p.w for p in panels) + 10
    ymax = max(ys[p.name] + p.h for p in panels) + 10
    fig = plt.figure(figsize=((xmax + 10) / 25.4, (ymax + 20) / 25.4))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(-10, xmax); ax.set_ylim(-20, ymax); ax.set_aspect("equal"); ax.axis("off")
    for p in panels:
        draw_panel(ax, p, xs[p.name], ys[p.name], lw=0.6)
        ax.text(xs[p.name], ys[p.name] - 8, f"{p.name} ({p.w:.1f} x {p.h:.1f})", fontsize=7)
    fig.savefig(path or os.path.join(OUT, "hardboard_panels.svg"))
    plt.close(fig)

# ------------------------------------------------------------------ PDF cut sheets
A4L = (297 / 25.4, 210 / 25.4)


def feature_rows(p):
    rows = []
    for poly, lab in p.cuts:
        x0, y0, x1, y1 = bbox(poly)
        rows.append(("cut-out", lab, f"{x1 - x0:.1f} x {y1 - y0:.1f}", f"{x0:.1f}", f"{y0:.1f}", (x0 + x1) / 2, (y0 + y1) / 2))
    seen = {}
    for x, y, d, lab in sorted(p.holes, key=lambda h: (h[3], h[1], h[0])):
        rows.append(("hole", lab, f"D {d:.1f}", f"{x:.1f}", f"{y:.1f}", x, y))
    if getattr(p, "list_corners", False):                  # non-rectangular outline: give every corner
        for k, (x, y, _) in enumerate(p.outline):
            rows.append(("corner", f"outline corner {chr(65 + k)}", "-", f"{x:.1f}", f"{y:.1f}", x, y))
    return rows


def cover_page(pdf, extras):
    fig = plt.figure(figsize=(210 / 25.4, 297 / 25.4))
    fig.text(0.07, 0.95, "Smart Cat Feeding Station - hardboard build", fontsize=17, weight="bold")
    fig.text(0.07, 0.925, "3 mm hardboard, hand cut  |  all sizes in mm  |  panels drawn from outside / from above",
             fontsize=8.5, color="#555")
    y = 0.89

    def head(t):
        nonlocal y
        fig.text(0.07, y, t, fontsize=11, weight="bold"); y -= 0.022

    def line(t, size=8.2, indent=0.0):
        nonlocal y
        import textwrap
        mono = indent == 0 and t[:1] in "ABCDEFGHJKL"
        for k, part in enumerate(textwrap.wrap(t, 105) if not mono else [t]):
            fig.text(0.08 + indent + (0.02 if k else 0), y, part, fontsize=size, family="monospace" if mono else None)
            y -= 0.0165
    head("Hardboard panels (3 mm)")
    area = 0
    for p in P:
        line(f"{p.name:<32s} {p.w:6.1f} x {p.h:6.1f}   x{p.qty}")
        area += p.w * p.h * p.qty
    line(f"Total {area / 1e6:.2f} m2  -> one 600 x 1200 sheet is enough with offcuts", 8.2, 0.01)
    y -= 0.008
    head("Battens 12 x 12 mm softwood")
    for n, q, L in BATTENS:
        line(f"{q} x {L:.0f} mm  {n}" if L else f"{q} x {(cf.PTOP_Z0 - BAT) - TH - cf.OVERLOAD_GAP:.1f} mm  {n}", 8.2, 0.01)
    y -= 0.008
    head("3D-printed parts")
    line("Keep from output/stl:  " + ", ".join(PRINTED_KEPT), 8.0, 0.01)
    line("New, in output/hardboard/printed_extras:  " + ", ".join(extras), 8.0, 0.01)
    line("Not needed any more: cabinet_body, front_panel, roof, electronics_lid, bowl_shelf, platform_base, platform_top", 8.0, 0.01)
    y -= 0.008
    head("Hardware")
    for h in HARDWARE:
        line("- " + h, 8.0, 0.01)
    y -= 0.008
    head("Assembly order")
    for i, a in enumerate(ASSEMBLY, 1):
        line(f"{i}. {a}", 7.8, 0.01)
    y -= 0.008
    head("Printing the templates")
    for t in ["templates_1to1_A4.pdf: print at 100 % / 'actual size' (no fit-to-page). Check the 50 mm bar on each page.",
              "Trim along the dotted page border, overlap tiles on the grey 10 mm strips, match the +, tape, then spray-mount",
              "or tape onto the board. Saw on the black lines, cut out red shapes, centre-punch and drill the blue holes.",
              "Grey dashed = batten / board positions (pencil marks only)."]:
        line(t, 7.8, 0.01)
    pdf.savefig(fig); plt.close(fig)


def panel_page(pdf, p):
    fig = plt.figure(figsize=A4L)
    ax = fig.add_axes([0.04, 0.12, 0.52, 0.76])
    m = 25
    ax.set_xlim(-m, p.w + m); ax.set_ylim(-m, p.h + m); ax.set_aspect("equal"); ax.axis("off")
    draw_panel(ax, p, lw=0.9)
    rows = feature_rows(p)
    # number labels
    num = {}
    for i, r in enumerate(rows, 1):
        ax.text(r[5] + 3, r[6] + 3, str(i), fontsize=6.5, color="#333", weight="bold")
    # overall dimensions
    ax.annotate("", (0, -12), (p.w, -12), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.text(p.w / 2, -20, f"{p.w:.1f}", ha="center", fontsize=9, weight="bold")
    ax.annotate("", (-12, 0), (-12, p.h), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.text(-20, p.h / 2, f"{p.h:.1f}", va="center", rotation=90, fontsize=9, weight="bold")
    ax.plot([0], [0], marker="o", color="#c0392b", ms=4)
    ax.text(2, 2, "0,0", fontsize=6, color="#c0392b")
    fig.text(0.04, 0.94, p.name, fontsize=16, weight="bold")
    fig.text(0.04, 0.905, f"{p.w:.1f} x {p.h:.1f} mm, 3 mm hardboard, qty {p.qty}.  {p.note}", fontsize=8.5, color="#444")
    fig.text(0.04, 0.06, "Black = saw line   Red = cut-out   Blue = drill (crosshair = centre)   Grey dashed = batten / board position (pencil only)."
             "   Coordinates: from the LEFT edge (x) and the BOTTOM edge (y) of this view.", fontsize=7, color="#444")
    # table
    tx, ty = 0.59, 0.88
    fig.text(tx, ty, "#   type      size          x from left   y from bottom   what", fontsize=7.2, family="monospace", weight="bold")
    ty -= 0.026
    for i, r in enumerate(rows, 1):
        if ty < 0.1:
            fig.text(tx, ty, "... (continued in the DXF)", fontsize=7); break
        fig.text(tx, ty, f"{i:<3d} {r[0]:<9s} {r[2]:<13s} {r[3]:>8s}      {r[4]:>8s}       {r[1][:34]}", fontsize=6.6, family="monospace")
        ty -= 0.0215
    if p.marks:
        ty -= 0.01
        fig.text(tx, ty, "Marks (pencil):", fontsize=7.2, weight="bold"); ty -= 0.022
        seen = []
        for poly, lab in p.marks:
            x0, y0, x1, y1 = bbox(poly)
            s = f"{lab[:30]:<30s} x {x0:6.1f}..{x1:6.1f}  y {y0:6.1f}..{y1:6.1f}"
            if ty < 0.1:
                break
            fig.text(tx, ty, s, fontsize=6.2, family="monospace", color="#555"); ty -= 0.019
    pdf.savefig(fig); plt.close(fig)


def templates(pdfpath, panels=None):
    PWm, PHm, M, OV = 210.0, 297.0, 8.0, 10.0
    tw, th = PWm - 2 * M, PHm - 2 * M
    with PdfPages(pdfpath) as pdf:
        for p in (panels or P):
            nx = max(1, math.ceil((p.w + 2 - OV) / (tw - OV)))
            ny = max(1, math.ceil((p.h + 2 - OV) / (th - OV)))
            for j in range(ny):
                for i in range(nx):
                    x0 = -1 + i * (tw - OV) - M
                    y0 = -1 + j * (th - OV) - M
                    fig = plt.figure(figsize=(PWm / 25.4, PHm / 25.4))
                    ax = fig.add_axes([0, 0, 1, 1])
                    ax.set_xlim(x0, x0 + PWm); ax.set_ylim(y0, y0 + PHm); ax.set_aspect("equal"); ax.axis("off")
                    draw_panel(ax, p, lw=0.7)
                    for poly, lab in p.cuts:
                        bx0, by0, bx1, by1 = bbox(poly)
                        ax.text((bx0 + bx1) / 2, (by0 + by1) / 2, "CUT OUT", ha="center", fontsize=7, color="#c0392b")
                    # printable frame, overlap strips, registration crosses
                    fx0, fy0 = x0 + M, y0 + M
                    ax.add_patch(plt.Rectangle((fx0, fy0), tw, th, fill=False, ls=":", lw=0.5, color="#777"))
                    if i > 0:
                        ax.add_patch(plt.Rectangle((fx0, fy0), OV, th, color="#000", alpha=0.06, lw=0))
                    if j > 0:
                        ax.add_patch(plt.Rectangle((fx0, fy0), tw, OV, color="#000", alpha=0.06, lw=0))
                    for cx in (fx0 + OV / 2, fx0 + tw - OV / 2):
                        for cy in (fy0 + OV / 2, fy0 + th - OV / 2):
                            ax.plot([cx - 3, cx + 3], [cy, cy], color="k", lw=0.4); ax.plot([cx, cx], [cy - 3, cy + 3], color="k", lw=0.4)
                    # scale check + label
                    ax.plot([fx0 + 20, fx0 + 70], [y0 + PHm - M - 6] * 2, color="k", lw=1.2)
                    ax.text(fx0 + 20, y0 + PHm - M - 4, "50 mm check - print at 100 %", fontsize=6)
                    ax.text(fx0 + tw - 2, y0 + PHm - M - 5, f"{p.name}   tile column {i + 1}/{nx}, row {j + 1}/{ny} (row 1 = bottom)",
                            fontsize=7, ha="right", weight="bold")
                    pdf.savefig(fig); plt.close(fig)


def main():
    extras = printed_extras()
    xs, ys = layout()
    write_dxf(xs, ys)
    write_svg(xs, ys)
    with PdfPages(os.path.join(OUT, "cut_sheets.pdf")) as pdf:
        cover_page(pdf, extras)
        for p in P:
            panel_page(pdf, p)
    templates(os.path.join(OUT, "templates_1to1_A4.pdf"))
    for p in P:
        print(f"{p.name:32s} {p.w:6.1f} x {p.h:6.1f}  holes {len(p.holes):2d}  cut-outs {len(p.cuts)}")
    print("written to", OUT)


if __name__ == "__main__":
    main()
