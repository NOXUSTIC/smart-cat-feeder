"""Laser-cut version (3 mm hardboard / MDF) of the Smart Cat Feeding Station body + platform.

  python tools/laser.py [--kerf 0.15] [--sheet 600x400]

Outputs (output/laser):
  sheet_<n>_<WxH>.svg / .dxf     nested cutting sheets, mm, kerf-compensated
                                  red  = CUT   (vector cut, full power)
                                  blue = SCORE (light vector score / engrave: part labels + glue marks)
  all_parts.dxf / .svg            every part once, un-nested (for your own nesting)
  sheets_preview.png              picture of all sheets
  LASER_README.txt                settings, part list, hardware, assembly

Joints: finger joints on the box corners, tab-and-slot for floor / partition / lid / shelf, removable back panel
on M3 bolts into laminated corner cleats (captive nut), roof with a glued locating plate, ribbed platform top.
Geometry from cat_feeder.py (v7: bowl inside, 150 x 175 window, 340 mm platform).
"""
import argparse, math, os, sys
from shapely.geometry import Polygon, Point, box as sbox
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import cat_feeder as cf  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--kerf", type=float, default=0.15, help="full kerf width in mm (MDF/hardboard 3 mm: 0.1-0.2)")
ap.add_argument("--sheet", default="600x400", help="sheet / bed size WxH mm")
args = ap.parse_args()
KERF = args.kerf
SW, SH = (float(v) for v in args.sheet.lower().split("x"))
OUT = os.path.join(HERE, "output", "laser")
os.makedirs(OUT, exist_ok=True)

T = 3.0                       # sheet thickness
FW = 15.0                     # target finger width
W, D, H = 2 * cf.HW, cf.CY1, cf.H          # 200 x 200 x 265 outside
IW = W - 2 * T                # 194 inside width

# ------------------------------------------------------------------ helpers
def R(x0, y0, x1, y1):
    return sbox(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def segs(L, start=0.0):
    n = max(3, round(L / FW))
    n += (n % 2 == 0)
    w = L / n
    return [(start + i * w, start + (i + 1) * w, i) for i in range(n)]


def rrect(x0, y0, x1, y1, r, n=10):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return Polygon(pts)


def chamfer_poly(w, h, c):
    return Polygon([(c, 0), (w - c, 0), (w, c), (w, h - c), (w - c, h), (c, h), (0, h - c), (0, c)])


def hexagon(x, y, af):
    r = af / math.sqrt(3)
    return Polygon([(x + r * math.cos(math.radians(30 + 60 * k)), y + r * math.sin(math.radians(30 + 60 * k))) for k in range(6)])


class Part:
    def __init__(self, name, shape, qty=1, label=None):
        self.name, self.shape, self.qty = name, shape, qty
        self.label = label or name.split()[0]
        self.score = []                    # list of shapely geometries (lines/polys) to score
        self.text = []                     # (x, y, size, str)

    def cut(self, g):
        self.shape = self.shape.difference(g); return self

    def add(self, g):
        self.shape = self.shape.union(g); return self

    def hole(self, x, y, d):
        return self.cut(Point(x, y).buffer(d / 2, 48))

    def mark(self, g):
        self.score.append(g); return self


PARTS = []

# ------------------------------------------------------------------ box joints
VSEG = segs(H)                         # vertical front corners: even -> front keeps, odd -> side keeps
FLOOR_X = segs(IW)                     # floor front edge (X), odd -> floor finger
FLOOR_Y = segs(cf.CY1 - 2 * T)         # floor side edges (Y 3..197), odd -> floor finger

# ---- front panel D: u = X + 100, v = z
fr = Part("D front panel", R(0, 0, W, H))
for a, b, i in VSEG:
    if i % 2:                          # side owns -> notch front
        fr.cut(R(0, a, T, b)).cut(R(W - T, a, W, b))
for a, b, i in FLOOR_X:
    if i % 2:
        fr.cut(R(T + a, 0, T + b, T))
z0w, z1w = cf.OPEN_ZC - cf.OPEN_H / 2, cf.OPEN_ZC + cf.OPEN_H / 2
fr.cut(rrect(100 - cf.OPEN_W / 2, z0w, 100 + cf.OPEN_W / 2, z1w, cf.OPEN_R))
fr.cut(R(100 + cf.OLED_X - 11.3, cf.OLED_Z + 3 - 6.1, 100 + cf.OLED_X + 11.3, cf.OLED_Z + 3 + 6.1))
for dx in (-11.75, 11.75):
    for dz in (-11.9, 11.9):
        fr.hole(100 + cf.OLED_X + dx, cf.OLED_Z + dz, 2.2)
fr.hole(100 + cf.TOF_X + cf.TOF_CHIP_DX, cf.TOF_Z + cf.TOF_CHIP_DZ, 8.0)
for dx in (-cf.TOF_HOLE_DX, cf.TOF_HOLE_DX):
    fr.hole(100 + cf.TOF_X + dx, cf.TOF_Z, 2.2)
for s in (-1, 1):
    fr.hole(100 + s * 50, 20, 3.4)                          # L-brackets to the platform
fr.mark(R(100 - 23, cf.RFID_ZC - 16, 100 + 23, cf.RFID_ZC + 16).exterior)   # RFID antenna glue spot (inside)
fr.text.append((100, cf.RFID_ZC, 4, "D ANTENNA INSIDE"))
PARTS.append(fr)

# ---- side panels B (left, outside view: front at right) and C (right, front at left)
def side(name, mirror):
    p = Part(name, R(0, 0, D, H))
    U = (lambda y: D - y) if mirror else (lambda y: y)
    for a, b, i in VSEG:
        if i % 2 == 0:                                       # front owns -> notch the side's front band
            p.cut(R(U(0), a, U(T), b))
    for a, b, i in FLOOR_Y:
        if i % 2:
            p.cut(R(U(T + a), 0, U(T + b), T))
    # partition slots (Y 120..123): z 8..18, 23..33
    for za, zb in ((8, 18), (23, 33)):
        p.cut(R(U(cf.BAY_Y0), za, U(cf.BAY_Y0 + T), zb))
    # bay lid slots (z 38..41): Y 133..148, 173..188
    for ya, yb in ((133, 148), (173, 188)):
        p.cut(R(U(ya), cf.BAY_Z1, U(yb), cf.BAY_Z1 + T))
    # shelf slots (z 56..59): Y 26..46, 121..141
    for ya, yb in ((26, 46), (121, 141)):
        p.cut(R(U(ya), cf.SH_Z, U(yb), cf.SH_Z + T))
    # corner-cleat glue marks (back corners, z 8-28 / 120-140 / 230-250)
    for zc in CLEAT_Z:
        p.mark(R(U(CL_Y0), zc - 10, U(cf.CY1 - T), zc + 10).exterior)
    return p, U


CLEAT_Z = (18.0, 130.0, 240.0)
CL_Y0 = cf.CY1 - T - 4 * T            # cleat stack: 4 layers, Y 185..197
ls, _ = side("B left side", True)
rs, Ur = side("C right side", False)
rs.hole(Ur(cf.GX_Y), cf.GX_Z, cf.GX_HOLE)
ls.text.append((100, 150, 6, "B LEFT  (front ->)"))
rs.text.append((100, 150, 6, "C RIGHT  (<- front)"))
PARTS += [ls, rs]

# ---- floor A: u = X + 97, v = Y - 3  (sits between the walls, fingers into front + sides)
fl = Part("A floor", R(0, 0, IW, cf.CY1 - 2 * T))
FLH = cf.CY1 - 2 * T
for a, b, i in FLOOR_X:
    if i % 2:
        fl.add(R(a, -T, b, 0))
for a, b, i in FLOOR_Y:
    if i % 2:
        fl.add(R(-T, a, 0, b)).add(R(IW, a, IW + T, b))
for xa, xb in ((40, 70), (124, 154)):                       # partition slots
    fl.cut(R(xa, cf.BAY_Y0 - T, xb, cf.BAY_Y0))
for name, (cx, cy, sx, sy, _) in cf.BOARDS.items():
    for dx in (-1, 1):
        for dy in (-1, 1):
            fl.hole(cx + dx * (sx / 2 - 3) + 97, cy + dy * (sy / 2 - 3) - T, 3.2)
    fl.mark(R(cx - sx / 2 + 97, cy - sy / 2 - T, cx + sx / 2 + 97, cy + sy / 2 - T).exterior)
rx, ry = cf.RDM_C
fl.mark(R(rx - 9.5 + 97, ry - 19.25 - T, rx + 9.5 + 97, ry + 19.25 - T).exterior)
fl.text.append((97, 40, 6, "A FLOOR  (front v)"))
PARTS.append(fl)

# ---- back panel E (removable): u = 97 - X, v = z, between the sides, bolted to the cleats
bk = Part("E back panel", R(0, 0, IW, H))
XB = lambda x: IW / 2 - x
A_ = cf.AXIS_Z
bk.hole(XB(0), A_, cf.NEMA_PILOT_D + 0.6)
for dx in (-1, 1):
    for dz in (-1, 1):
        bk.hole(XB(dx * cf.NEMA_HOLE_SP / 2), A_ + dz * cf.NEMA_HOLE_SP / 2, 3.4)
        bk.hole(XB(dx * cf.FL_HOLE), A_ + dz * cf.FL_HOLE, 3.4)
    bk.hole(XB(dx * 43), A_, 3.4)
    bk.hole(XB(dx * 15), cf.DUCT_Z0 + 9, 3.4)
bk.cut(R(XB(7), cf.DUCT_Z0 + 3, XB(-7), cf.BAY_Z1 - 2))
bk.hole(XB(cf.DC_X), cf.PWR_Z, 11.0)
bk.cut(R(XB(cf.SW_X + 6.5), cf.PWR_Z - 9.6, XB(cf.SW_X - 6.5), cf.PWR_Z + 9.6))
bk.cut(R(XB(cf.USB_X + 6.5), cf.USB_Z - 4, XB(cf.USB_X - 6.5), cf.USB_Z + 4))
for k in range(4):
    x = -44 + k * 6
    bk.cut(R(XB(x + 1.5), 8, XB(x - 1.5), 30))
for zc in CLEAT_Z:
    for uu in (6.0, IW - 6.0):
        bk.hole(uu, zc, 3.4)
bk.text.append((97, 120, 6, "E BACK (outside)"))
PARTS.append(bk)

# ---- roof F + locating plate F2 (glued under F, fits inside the walls)
rf = Part("F roof", R(0, 0, W, D))
nw, nl = cf.SLOT_IN[0] + 2 * cf.NECK_WALL + 0.6, cf.SLOT_IN[1] + 2 * cf.NECK_WALL + 0.6
rf.cut(R(100 - nw / 2, cf.INLET_Y - nl / 2, 100 + nw / 2, cf.INLET_Y + nl / 2))
for s in (-1, 1):
    rf.hole(100 + s * 22, cf.TUBE_Y0 + 2, 3.4)
rf.text.append((100, 40, 6, "F ROOF  (front v)"))
PARTS.append(rf)

g = 0.3
f2 = Part("F2 roof locating plate", R(T + g, 16.0, W - T - g, D - T - g))   # front edge 16: two R squares locate the front
f2.cut(R(100 + cf.OLED_X - 17, 0, 100 + cf.OLED_X + 17, 13))          # OLED board clearance
f2.cut(R(100 - nw / 2, cf.INLET_Y - nl / 2, 100 + nw / 2, cf.INLET_Y + nl / 2))
f2.cut(R(100 - 31, cf.TUBE_Y0 + 2 - 9, 100 + 31, cf.TUBE_Y0 + 2 + 9))  # tube-clip flange window
f2.text.append((100, 60, 6, "F2 (glue under F)"))
for s_ in (-1, 1):
    rf.mark(R(100 + s_ * 91 - 6, T + g, 100 + s_ * 91 + 6, T + g + 12).exterior)   # where the R squares go
loc = Part("R roof front locator", R(0, 0, 12, 12), qty=2, label="R")
PARTS.append(loc)
PARTS.append(f2)

# ---- partition G: u = X + 97, v = z - 3; tabs into sides + floor
pa = Part("G partition", R(0, 0, IW, cf.BAY_Z1 - T))
for za, zb in ((8, 18), (23, 33)):
    pa.add(R(-T, za - T, 0, zb - T)).add(R(IW, za - T, IW + T, zb - T))
for xa, xb in ((40, 70), (124, 154)):
    pa.add(R(xa, -T, xb, 0))
pa.cut(R(97 - 90, 0, 97 - 74, 12))
pa.text.append((140, 20, 4, "G"))
PARTS.append(pa)

# ---- bay lid H: u = X + 97, v = Y - 123
LY0 = cf.BAY_Y0 + T
lid = Part("H bay lid", R(0, 0, IW, cf.CY1 - T - LY0 - 0.2))
for ya, yb in ((133, 148), (173, 188)):
    lid.add(R(-T, ya - LY0, 0, yb - LY0)).add(R(IW, ya - LY0, IW + T, yb - LY0))
lid.cut(R(97 - 8, 153 - LY0, 97 + 8, 163 - LY0))
lid.text.append((150, 50, 5, "H LID"))
PARTS.append(lid)

# ---- bowl shelf J: u = X + 97, v = Y - 6
SY0, SY1 = 6.0, 165.0
shf = Part("J bowl shelf", R(0, 0, IW, SY1 - SY0))
for ya, yb in ((26, 46), (121, 141)):
    shf.add(R(-T, ya - SY0, 0, yb - SY0)).add(R(IW, ya - SY0, IW + T, yb - SY0))
for x in cf.C1_HOLES_FIX:
    shf.hole(97 + x, cf.BOWL_Y - SY0, 4.5)
shf.mark(R(97 + 12, cf.BOWL_Y - 10 - SY0, 97 + 43, cf.BOWL_Y + 10 - SY0).exterior)
shf.cut(R(97 - 8, 150 - SY0, 97 + 8, SY1 - SY0 + 1))
shf.text.append((50, 40, 6, "J SHELF (front v)"))
PARTS.append(shf)

# ---- corner cleats (6 stacks x 4 layers, 12 x 20): 3 round + 1 hex-nut layer per stack
cl = Part("Q cleat layer", R(0, 0, 12, 20), qty=18, label="Q")
cl.hole(6, 10, 3.4)
PARTS.append(cl)
cn = Part("N cleat nut layer", R(0, 0, 12, 20), qty=6, label="N")
cn.cut(hexagon(6, 10, 5.7))
PARTS.append(cn)

# ---- platform: top K with rib slots, ribs, base L, stop squares
PL = cf.P_SPEC[3] - cf.P_SPEC[2]
pv = lambda y: y - cf.P_SPEC[2]
RIB_H = 13.7
LONG_U, LONG_V = (13.5, W - 16.5), (25.0, PL - 25.0)
CROSS_V = (60.0, PL - 60.0)
CROSS_U = (LONG_U[0] + T, LONG_U[1])
long_tabs = [(45, 65), (160, 180), (275, 295)]
cross_tabs = [(40, 60), (107, 127)]
pt = Part("K platform top", chamfer_poly(W, PL, 20))
for x in cf.C10_HOLES_FREE:
    pt.hole(100 + x, pv(cf.PC_Y), 4.5)
for u0 in LONG_U:
    for a, b in long_tabs:
        pt.cut(R(u0, a, u0 + T, b))
for v0 in CROSS_V:
    for a, b in cross_tabs:
        pt.cut(R(CROSS_U[0] + a, v0, CROSS_U[0] + b, v0 + T))
pt.mark(R(100 - 43, pv(cf.PC_Y) - 10, 100 - 12, pv(cf.PC_Y) + 10).exterior)
pt.text.append((100, 30, 6, "K TOP (cat side v)"))
PARTS.append(pt)

rl = Part("K1 long rib", R(0, 0, LONG_V[1] - LONG_V[0], RIB_H), qty=2, label="K1")
for a, b in long_tabs:
    rl.add(R(a - LONG_V[0], RIB_H, b - LONG_V[0], RIB_H + T))
PARTS.append(rl)
rc = Part("K2 cross rib", R(0, 0, CROSS_U[1] - CROSS_U[0], RIB_H), qty=2, label="K2")
for a, b in cross_tabs:
    rc.add(R(a, RIB_H, b, RIB_H + T))
PARTS.append(rc)

pb = Part("L platform base", chamfer_poly(W, PL, 20))
for x in cf.C10_HOLES_FIX:
    pb.hole(100 + x, pv(cf.PC_Y), 5.5)
for s in (-1, 1):
    pb.hole(100 + s * 50, PL - 10, 3.4)
pb.mark(R(112, pv(cf.PC_Y) - 10, 143, pv(cf.PC_Y) + 10).exterior)
for u0 in (LONG_U[0] + T / 2, LONG_U[1] + T / 2):
    for v0 in (LONG_V[0] + 6, LONG_V[1] - 6):
        pb.mark(R(u0 - 6, v0 - 6, u0 + 6, v0 + 6).exterior)
for uu in (30, W - 30):
    for vv in (30, PL - 30):
        pb.mark(Point(uu, vv).buffer(9).exterior)
pb.text.append((100, 30, 6, "L BASE (cat side v)"))
PARTS.append(pb)

stops_n = round((LONG_V and (cf.PTOP_Z0 - RIB_H) - T - cf.OVERLOAD_GAP) / T)
sq = Part("S stop square", R(0, 0, 12, 12), qty=4 * stops_n, label="S")
PARTS.append(sq)

# ------------------------------------------------------------------ kerf + export
def comp(geom):
    return geom.buffer(KERF / 2, join_style=2, mitre_limit=3.0) if KERF > 0 else geom


def rings(geom):
    polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    for p in polys:
        yield list(p.exterior.coords)
        for i in p.interiors:
            yield list(i.coords)


def score_lines(g):
    if g.geom_type in ("LineString", "LinearRing"):
        yield list(g.coords)
    elif hasattr(g, "geoms"):
        for q in g.geoms:
            yield from score_lines(q)
    elif g.geom_type == "Polygon":
        yield list(g.exterior.coords)


instances = []
for p in PARTS:
    for k in range(p.qty):
        instances.append(p)

# nest: shelf packing, try rotation so the long side lies along the sheet width
def footprint(p, rot):
    g = affinity.rotate(comp(p.shape), 90, origin=(0, 0)) if rot else comp(p.shape)
    x0, y0, x1, y1 = g.bounds
    return g, x0, y0, x1 - x0, y1 - y0


GAP, MARG = 4.0, 6.0
from rectpack import newPacker, MaxRectsBssf, SORT_AREA
packer = newPacker(rotation=True, pack_algo=MaxRectsBssf, sort_algo=SORT_AREA)
base = []
for i, p in enumerate(instances):
    g, x0, y0, w, h = footprint(p, False)
    if max(w, h) > max(SW, SH) - 2 * MARG or min(w, h) > min(SW, SH) - 2 * MARG:
        sys.exit(f"{p.name} does not fit on a {SW:.0f} x {SH:.0f} sheet")
    base.append((w, h))
    packer.add_rect(w + GAP, h + GAP, rid=i)
for _ in range(len(instances)):
    packer.add_bin(SW - 2 * MARG + GAP, SH - 2 * MARG + GAP)
packer.pack()
sheets = {}
for b_i, x, y, w, h, rid in packer.rect_list():
    p = instances[rid]
    bw, bh = base[rid]
    rot = abs((w - GAP) - bw) > 0.01
    g, x0, y0, _, _ = footprint(p, rot)
    sheets.setdefault(b_i, {"parts": []})["parts"].append((p, rot, MARG + x - x0, MARG + y - y0))
sheets = [sheets[k] for k in sorted(sheets)]


def place(geom, rot, dx, dy):
    if rot:
        geom = affinity.rotate(geom, 90, origin=(0, 0))
    return affinity.translate(geom, dx, dy)


def place_pt(x, y, rot, dx, dy):
    if rot:
        x, y = -y, x
    return x + dx, y + dy


def write_svg(path, w, h, entries):
    L = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.1f}mm" height="{h:.1f}mm" viewBox="0 0 {w:.3f} {h:.3f}">']
    fy = lambda y: h - y
    for p, rot, dx, dy in entries:
        for ring in rings(place(comp(p.shape), rot, dx, dy)):
            d = "M " + " L ".join(f"{x:.3f},{fy(y):.3f}" for x, y in ring) + " Z"
            L.append(f'<path d="{d}" fill="none" stroke="#FF0000" stroke-width="0.05"/>')
        for sg in p.score:
            for ln in score_lines(place(sg, rot, dx, dy)):
                d = "M " + " L ".join(f"{x:.3f},{fy(y):.3f}" for x, y in ln)
                L.append(f'<path d="{d}" fill="none" stroke="#0000FF" stroke-width="0.05"/>')
        for x, y, sz, s in p.text:
            X, Y = place_pt(x, y, rot, dx, dy)
            L.append(f'<text x="{X:.2f}" y="{fy(Y):.2f}" font-family="Arial" font-size="{sz}" fill="#0000FF" '
                     f'text-anchor="middle"{" transform=" + chr(34) + f"rotate(-90 {X:.2f} {fy(Y):.2f})" + chr(34) if rot else ""}>{s}</text>')
        if not p.text:
            g = place(p.shape, rot, dx, dy)
            c = g.representative_point()
            L.append(f'<text x="{c.x:.2f}" y="{fy(c.y) + 1:.2f}" font-family="Arial" font-size="3" fill="#0000FF" text-anchor="middle">{p.label}</text>')
    L.append("</svg>")
    open(path, "w", encoding="utf-8").write("\n".join(L))


def write_dxf(path, entries):
    import ezdxf
    doc = ezdxf.new("R2010"); doc.units = ezdxf.units.MM
    doc.layers.add("CUT", color=1); doc.layers.add("SCORE", color=5)
    msp = doc.modelspace()
    for p, rot, dx, dy in entries:
        for ring in rings(place(comp(p.shape), rot, dx, dy)):
            msp.add_lwpolyline([(x, y) for x, y in ring], close=True, dxfattribs={"layer": "CUT"})
        for sg in p.score:
            for ln in score_lines(place(sg, rot, dx, dy)):
                msp.add_lwpolyline([(x, y) for x, y in ln], dxfattribs={"layer": "SCORE"})
        for x, y, sz, s in p.text:
            X, Y = place_pt(x, y, rot, dx, dy)
            msp.add_text(s, height=sz, rotation=90 if rot else 0, dxfattribs={"layer": "SCORE"}).set_placement(
                (X, Y), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
    doc.saveas(path)


tag = f"{SW:.0f}x{SH:.0f}"
for f in os.listdir(OUT):
    if f.startswith("sheet_"):
        os.remove(os.path.join(OUT, f))
for i, sh in enumerate(sheets, 1):
    write_svg(os.path.join(OUT, f"sheet_{i}_{tag}.svg"), SW, SH, sh["parts"])
    write_dxf(os.path.join(OUT, f"sheet_{i}_{tag}.dxf"), sh["parts"])

# un-nested: one of each part in a row layout
x, y, rowh, flat = 0.0, 0.0, 0.0, []
for p in PARTS:
    g = comp(p.shape); x0, y0, x1, y1 = g.bounds
    if x + (x1 - x0) > 1000:
        x, y, rowh = 0.0, y + rowh + 15, 0.0
    flat.append((p, False, x - x0, y - y0)); x += (x1 - x0) + 15; rowh = max(rowh, y1 - y0)
write_dxf(os.path.join(OUT, "all_parts.dxf"), flat)
write_svg(os.path.join(OUT, "all_parts.svg"), 1010, y + rowh + 10, flat)

# preview
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
n = len(sheets)
fig, axs = plt.subplots(n, 1, figsize=(10, 6.8 * n))
axs = [axs] if n == 1 else axs
for ax, (i, sh) in zip(axs, enumerate(sheets, 1)):
    ax.add_patch(plt.Rectangle((0, 0), SW, SH, fill=False, color="#888", lw=1))
    for p, rot, dx, dy in sh["parts"]:
        for ring in rings(place(comp(p.shape), rot, dx, dy)):
            ax.plot(*zip(*ring), color="red", lw=0.6)
        for sg in p.score:
            for ln in score_lines(place(sg, rot, dx, dy)):
                ax.plot(*zip(*ln), color="blue", lw=0.4)
        c = place(p.shape, rot, dx, dy).representative_point()
        ax.text(c.x, c.y, p.label, fontsize=7, color="blue", ha="center", va="center")
    ax.set_xlim(-10, SW + 10); ax.set_ylim(-10, SH + 10); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(f"Sheet {i} of {n}  ({tag} mm, 3 mm board)  red = cut, blue = score", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "sheets_preview.png"), dpi=120); plt.close(fig)

# readme
lines = [
    "SMART CAT FEEDING STATION - LASER-CUT BODY + PLATFORM",
    "=" * 54,
    f"Material: 3 mm hardboard or MDF.  Sheets: {n} x {tag} mm.  Kerf compensation: {KERF} mm (full kerf).",
    "Re-run with your own kerf/bed:  python tools/laser.py --kerf 0.12 --sheet 900x600",
    "",
    "Laser settings: RED = cut through.  BLUE = score/engrave at low power (labels + glue/board marks) - or skip it.",
    "Files are in mm. Put the GOOD face up: panels are drawn as seen from outside (walls) / from above (floor, roof, shelf).",
    "Do a test cut of one finger joint first; if it is loose lower the kerf value, if it will not go in raise it.",
    "",
    "PARTS",
]
for p in PARTS:
    x0, y0, x1, y1 = p.shape.bounds
    lines.append(f"  {p.name:26s} {x1 - x0:6.1f} x {y1 - y0:6.1f}   qty {p.qty}")
lines += ["",
    "STILL 3D-PRINTED: hopper, hopper_lid, auger_tube, auger_screw, motor_cover (+ duct), bowl_plate, bowl_spacer,",
    "  platform_spacer (output/stl) and from output/hardboard/printed_extras: bowl_fixed_block, platform_fixed_block,",
    "  tube_clip, rdm6300_end_cradle_x2.",
    "",
    "HARDWARE: 6x M3x20 + 6 M3 nuts (back panel into cleats); M3 screws/nuts for motor, flange, covers, L-brackets;",
    "  M2x6 (OLED, VL53L0X); M4x16 (bowl block), M4x20 (platform top - countersink by hand), M5x16 (platform block);",
    "  M3x10 nylon standoffs; 2 steel L-brackets 20x20; 4 rubber feet >= 6 mm; wood glue (PVA).",
    "",
    "ASSEMBLY",
    " 1. Glue the cleat stacks: 3x Q + 1x N (nut layer furthest from the back panel); press an M3 nut into N.",
    "    Glue 3 stacks into each side panel's back corner on the blue marks (Y 185-197).",
    " 2. Dry-fit the box: floor A into the front D and sides B/C, slot in partition G, shelf J and lid H, then glue.",
    "    (Fit the bowl fixed block + 1 kg cell on J and the boards/standoffs on A before closing if that is easier.)",
    " 3. Back panel E: mount the NEMA 17, auger tube, motor cover + duct, then bolt E to the cleats (6x M3x20).",
    " 4. Glue F2 under the roof F, and the two R squares on the blue marks at F's front corners (they locate the front).",
    "    Screw the tube clip under F through the F2 window; set F on top; hopper neck through the slot.",
    " 5. Platform: glue long ribs K1 + cross ribs K2 into the slots under the top K. Build the base L: printed fixed",
    f"    block, 10 kg cell, stop stacks ({stops_n}x S each, 1 mm gap to the ribs), rubber feet. Spacer + top on the cell.",
    " 6. L-brackets: platform base to the front panel. Seal all board with varnish.",
]
open(os.path.join(OUT, "LASER_README.txt"), "w", encoding="utf-8").write("\n".join(lines))

print(f"{len(PARTS)} part types, {len(instances)} pieces, {n} sheet(s) of {tag} mm, kerf {KERF}")
for i, sh in enumerate(sheets, 1):
    print(f"  sheet {i}: " + ", ".join(sorted({p.label for p, *_ in sh['parts']})))
