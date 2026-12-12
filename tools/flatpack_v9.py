"""v9 FLAT-PACK cabinet: every part is a flat 3 mm sheet except the auger tube + auger screw (still printed).

  python tools/flatpack_v9.py [--thick 3.0] [--bit 3.175] [--kerf 0] [--all] [--no-check]

Why: the v8 printed cabinet, platform base, bowl plate, holders and covers are complex prints. v9 replaces them with
plain flat panels that locate each other with TABS and SLOTS and are glued with PVC solvent cement:

  * cabinet  = a plain 200 x 200 x 265 box (2 side walls, front panel, floor, upper back), all tab-and-slot
  * roof     = a LIFT-OFF lid (locator strips underneath), no screws: lift it off to reach inside
  * electronics = on a pull-out DRAWER at the back (tray + door, 2 screws); dust lid above it
  * bowl shelf sits on 2 glued ledges; tube cradle under the auger tube; motor cover = small glued box
  * platform base, load-cell blocks, bowl plate, NFC holder, hopper socket = stacks of flat layers
  * overload stops = brass M3 standoffs + the same adjustable M3 socket screws (set from above)

Material: designed for 3 mm PVC sheet, to be cut on a CNC ROUTER (default --bit 3.175: inside corners of every
slot and tab root get a relief hole so the tabs seat fully). Use --bit 0 for a laser, but NEVER laser-cut PVC:
it gives off chlorine / hydrochloric acid gas. Acrylic or MDF can be laser cut with these same files.

Reuses parts that are already cut (the v8 flat parts): P1 + P2 platform top, S1 + S2 bowl shelf, B riser x2, and
the acrylic hopper + lid. They are not on the sheets unless --all.

Outputs in output/flatpack_v9: sheet_<n>_<WxH>.svg/.dxf (CUT layer red, MARK layer blue: labels + glue
outlines), sheets preview, 3d/<part>.stl (in place, for the renders), clash_check.txt, parts.txt.
"""
import argparse, math, os, sys
import numpy as np
from shapely.geometry import Polygon, Point, box as sbox
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import cat_feeder as cf  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--thick", type=float, default=3.0, help="sheet thickness, mm (measure your sheet)")
ap.add_argument("--clear", type=float, default=0.15, help="slot clearance per side, mm")
ap.add_argument("--bit", type=float, default=3.175, help="router bit diameter for corner reliefs (0 = laser)")
ap.add_argument("--kerf", type=float, default=0.0, help="laser kerf to add (router: leave 0, CAM offsets the tool)")
ap.add_argument("--sheets", default="1220x2440,600x400", help="sheet sizes to lay out")
ap.add_argument("--all", action="store_true", help="also put the reused v8 parts (P1 P2 S1 S2 B) on the sheets")
ap.add_argument("--no-check", action="store_true")
args = ap.parse_args() if __name__ == "__main__" else ap.parse_args([])
S, CLR, RB = args.thick, args.clear, args.bit / 2
OUT = os.path.join(HERE, "output", "flatpack_v9")
os.makedirs(os.path.join(OUT, "3d"), exist_ok=True)


def R(x0, y0, x1, y1):
    return sbox(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def C(x, y, d):
    return Point(x, y).buffer(d / 2, quad_segs=12)


def poly(pts):
    return Polygon([tuple(p) for p in pts])


def rrect(x0, y0, x1, y1, r):
    return R(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=10)


# ============================================================== layout (mm, same axes as cat_feeder.py)
HO = cf.HW                      # 100: outside half width
HI = HO - S                     # 97: inside half width
H = cf.H                        # 265: walls
YB0 = cf.FL_Y1                  # 197.5: the auger-tube flange bolts to the back panel's inner face
YB1 = YB0 + S                   # back face of the box
D = YB1                         # box depth
AX = cf.AXIS_Z                  # 204: auger axis

DOOR_Z1, BU_Z0 = 58.0, 58.5     # drawer door 0..58, fixed upper back 58.5..265
PT_Y0 = 57.0                    # partition between the NFC space and the drawer
DL_Z0 = 44.0                    # dust lid over the drawer
TRAY_Y0 = 62.0
TRAY_Z0 = 2 * S                 # tray rides on runners
RUN_X = (72.0, 82.0)            # runners under the tray (x, both sides)
GUIDE_X = (82.5, 87.5)          # guides glued on the floor, outside the runners
TRAY_HX = 83.5
DS_X = 84.0                     # door-stop strips x 84..97, just inside the door
LG_X, LG_Y = 84.0, (20.0, 165.0)
SH_Z = cf.SH_Z                  # 56: bowl shelf underside (v8 S1/S2, reused)
LG_Z = (SH_Z - 2 * S, SH_Z)     # ledges: 2 layers under the shelf edges
TC_Y, TC_Z = (103.0, 103.0 + S), (177.0, 200.0)   # tube cradle (front end of the auger tube)
MCH, MC_DEPTH = 45.0, 58.0      # motor cover: 90 x 90 outside, 58 deep
MF_HALF = 55.0                  # motor-cover flange (frame) half width

# platform
P_SPEC = cf.P_SPEC
PC_Y = cf.PC_Y
PB_T = 2 * S                    # base: 2 layers
C10_Z = PB_T + 3 * S            # 15: 3-layer block under the cell's fixed end (same as v8)
PTOP_Z0 = C10_Z + cf.C10 + 3 * S   # 36.7: 3-layer spacer on the free end, then P1 + P2
STANDOFF_L = 25.0               # brass M3 F-F standoff = overload post
LUG_X = 50.0
TOF_X = 0.0                     # v9: distance sensor centred above the window (v8: -45)

# bowl
C1_Z = cf.C1_Z                  # 68 (shelf 6 + riser 6, as v8)
BOWL_Z0 = C1_Z + 12.6 + 2 * S + 2 * S   # cell, 2-layer spacer, 2-layer plate
BOWL_Y = cf.BOWL_Y

KIND = {}                       # part name -> "pvc" | "reuse" for the renders


# ============================================================== panels + joints
PLANE = {"XY": ("x", "y", "z"), "XZ": ("x", "z", "y"), "YZ": ("y", "z", "x")}


class Panel:
    def __init__(self, label, name, plane, pos, shape, qty=1, group="", reuse=False, note=""):
        self.label, self.name, self.plane, self.pos, self.base = label, name, plane, pos, shape
        self.qty, self.group, self.reuse, self.note = qty, group, reuse, note
        self.add, self.sub, self.relief, self.marks, self.texts = [], [], [], [], []
        self.mirror = False      # draw mirrored (label goes on the hidden face)

    def ax(self, axis):
        return PLANE[self.plane].index(axis)

    def pt(self, vals):
        a1, a2, _ = PLANE[self.plane]
        return vals[a1], vals[a2]

    def rect(self, ranges):
        a1, a2, _ = PLANE[self.plane]
        return R(ranges[a1][0], ranges[a2][0], ranges[a1][1], ranges[a2][1])

    @property
    def shape(self):
        g = unary_union([self.base] + self.add)
        if self.sub:
            g = g.difference(unary_union(self.sub))
        if self.relief:
            g = g.difference(unary_union(self.relief))
        return g

    def slab(self):
        return (self.pos, self.pos + S)


PARTS = []


def panel(*a, **k):
    p = Panel(*a, **k)
    PARTS.append(p)
    return p


def spans(lo, hi, n, w):
    step = (hi - lo) / n
    return [(lo + (i + 0.5) * step - w / 2, lo + (i + 0.5) * step + w / 2) for i in range(n)]


def joint(A, B, sp, root_relief=True):
    """Tabs on A's edge go into slots in B. A and B are perpendicular; sp = [(t0, t1)] along their common axis."""
    na, nb = PLANE[A.plane][2], PLANE[B.plane][2]
    u = ({"x", "y", "z"} - {na, nb}).pop()
    b0, b1 = B.slab()
    a0, a1 = A.slab()
    cen = A.base.centroid
    c_nb = (cen.x, cen.y)[A.ax(nb)]
    root = b0 if c_nb < b0 else b1
    for t0, t1 in sp:
        A.add.append(A.rect({u: (t0, t1), nb: (b0, b1)}))
        s0, s1, q0, q1 = t0 - CLR, t1 + CLR, a0 - CLR, a1 + CLR
        B.sub.append(B.rect({u: (s0, s1), na: (q0, q1)}))
        if RB > 0:
            for uu in (s0, s1):
                for qq in (q0, q1):
                    B.relief.append(C(*B.pt({u: uu, na: qq}), 2 * RB))
                if root_relief:
                    A.relief.append(C(*A.pt({u: uu + (CLR if uu == s0 else -CLR), nb: root}), 2 * RB))


# ------------------------------------------------------------------ cabinet box
SL = panel("SL", "side wall, left", "YZ", -HO, R(0, 0, D, H), group="box")
SR = panel("SR", "side wall, right", "YZ", HI, R(0, 0, D, H), group="box")
FL = panel("FL", "floor", "XY", 0.0, R(-HI, S, HI, YB0), group="box")

fp = R(-HI, 0, HI, H).difference(rrect(-cf.OPEN_W / 2, cf.OPEN_ZC - cf.OPEN_H / 2, cf.OPEN_W / 2,
                                       cf.OPEN_ZC + cf.OPEN_H / 2, cf.OPEN_R))
wx, wz = TOF_X + cf.TOF_CHIP_DX, cf.TOF_Z + cf.TOF_CHIP_DZ
fp = fp.difference(C(wx, wz, 8.0))                                       # VL53L0X window
for dx in (-cf.TOF_HOLE_DX, cf.TOF_HOLE_DX):
    fp = fp.difference(C(TOF_X + dx, cf.TOF_Z, 3.2))                  # M3 + nut as the standoff
fp = fp.difference(R(cf.OLED_X - 11.3, cf.OLED_Z + 3 - 6.1, cf.OLED_X + 11.3, cf.OLED_Z + 3 + 6.1))
for dx in (-11.75, 11.75):
    for dz in (-11.9, 11.9):
        fp = fp.difference(C(cf.OLED_X + dx, cf.OLED_Z + dz, 2.2))       # M2 + nut as the standoff
for s in (-1, 1):
    fp = fp.difference(C(s * LUG_X, 20, 3.2))                            # platform lugs (nut glued inside)
FP = panel("FP", "front panel", "XZ", 0.0, fp, group="box")
FP.mirror = True

bu = R(-HI, BU_Z0, HI, H)
bu = bu.difference(C(0, AX, cf.NEMA_PILOT_D + 0.6))
for dx in (-1, 1):
    for dz in (-1, 1):
        bu = bu.difference(C(dx * cf.NEMA_HOLE_SP / 2, AX + dz * cf.NEMA_HOLE_SP / 2, 3.2))
        bu = bu.difference(C(dx * cf.FL_HOLE, AX + dz * cf.FL_HOLE, 3.2))
    bu = bu.difference(C(dx * (MCH + 5), AX, 3.2))                       # motor-cover flange screws
bu = bu.difference(rrect(-8, AX - MCH + 3.5, 8, AX - 32.5, 2))           # motor wires, inside the cover
BU = panel("BU", "upper back (motor + tube flange)", "XZ", YB0, bu, group="box")

# drawer zone: partition, dust lid, door stops, guides
pt = R(-HI, S, HI, DL_Z0)
for x0, x1 in ((-75, -55), (55, 75), (-10, 10)):
    pt = pt.difference(R(x0, S - 1, x1, S + 15))                         # wire notches
PT = panel("PT", "partition (front of the drawer)", "XZ", PT_Y0, pt, group="drawer_fixed")
dl = R(-HI, PT_Y0, HI, YB0 - 0.3)
dl = dl.difference(rrect(-8, 150, 8, 170, 2))                            # 1 kg cell cable
dl = dl.difference(rrect(-12, 186, 12, 195, 2))                          # motor wires
DL = panel("DL", "dust lid over the drawer", "XY", DL_Z0, dl, group="drawer_fixed")
DSL = panel("DS", "door stop strip", "XZ", YB0 - S, R(-HI, S, -DS_X, DL_Z0), group="drawer_fixed")
DSR = panel("DS", "door stop strip", "XZ", YB0 - S, R(DS_X, S, HI, DL_Z0), group="drawer_fixed")
for d_ in (DSL, DSR):
    d_.sub.append(C(math.copysign(90.5, d_.base.centroid.x), 25, 3.2))  # M3 + glued nut for the door screw
GL = panel("G", "drawer guide (glue on the floor)", "XY", S, R(-GUIDE_X[1], TRAY_Y0, -GUIDE_X[0], YB0 - S - 0.5),
           group="drawer_fixed")
GR = panel("G", "drawer guide (glue on the floor)", "XY", S, R(GUIDE_X[0], TRAY_Y0, GUIDE_X[1], YB0 - S - 0.5),
           group="drawer_fixed")

# shelf ledges (2 layers each side) and tube cradle
LGS = []
for s in (-1, 1):
    for k in range(2):
        LGS.append(panel("LG", "shelf ledge", "XY", LG_Z[0] + k * S,
                         R(s * LG_X, LG_Y[0], s * HI, LG_Y[1]), group="box"))
for g in LGS:
    for y in (40.0, 150.0):
        g.sub.append(C(math.copysign(cf.HW - cf.T - 4, g.base.centroid.x), y, 2.5))   # self-tapping 3 x 16 pilot
tc = R(-HI, TC_Z[0], HI, TC_Z[1]).difference(C(0, AX, cf.TUBE_OD + 0.6))
TC = panel("TC", "tube cradle (under the auger tube)", "XZ", TC_Y[0], tc, group="box")

# joints of the box
for side in (SL, SR):
    joint(FP, side, spans(10, H - 10, 5, 20))
    joint(BU, side, spans(BU_Z0 + 10, H - 10, 4, 20))
    joint(FL, side, spans(S + 12, YB0 - 12, 4, 20))
    joint(PT, side, [(S + 14, DL_Z0 - 10)])
    joint(DL, side, spans(PT_Y0 + 10, YB0 - 10, 2, 20))
    joint(TC, side, [(TC_Z[0] + 3, TC_Z[1] - 3)])
    for g in LGS:
        if (g.base.centroid.x < 0) == (side is SL):
            joint(g, side, spans(LG_Y[0] + 10, LG_Y[1] - 10, 2, 20))
joint(FL, FP, spans(-HI + 15, HI - 15, 4, 20))
joint(PT, FL, [(-45, -25), (25, 45)])
joint(DSL, SL, [(S + 10, DL_Z0 - 10)])
joint(DSR, SR, [(S + 10, DL_Z0 - 10)])
joint(DSL, FL, [(-HI + 2, -DS_X - 2)])
joint(DSR, FL, [(DS_X + 2, HI - 2)])

# ------------------------------------------------------------------ the drawer
door = R(-(HI - 0.3), 0, HI - 0.3, DOOR_Z1)
door = door.difference(C(52, 30, 11.0))                                  # 12 V jack
door = door.difference(R(32 - 6.5, 30 - 9.6, 32 + 6.5, 30 + 9.6))        # rocker switch
door = door.difference(C(72, 30, cf.GX_HOLE))                            # GX16 platform-cable socket
door = door.difference(rrect(-45, 40, -15, 51, 5))                       # finger pull
for x in range(-80, -55, 6):
    door = door.difference(rrect(x - 1.5, 12, x + 1.5, 32, 1.5))          # vents
for s in (-1, 1):
    door = door.difference(C(s * 90.5, 25, 3.2))                         # 2 x M3 into the door stops
DOOR = panel("DR", "drawer door", "XZ", YB0, door, group="drawer")

tray = R(-TRAY_HX, TRAY_Y0, TRAY_HX, YB0)
MEGA_O = (-83.0, 136.0)                  # 13 mm behind the PCB: wiring gap for its screw terminals
for hx_, hy_ in cf.MEGA_HOLES:
    tray = tray.difference(C(MEGA_O[0] + hx_, MEGA_O[1] + hy_, 3.2))     # Mega on 10 mm standoffs
PERF = (-72.5, 63.0, 72.5, 123.0)                                        # 145 x 60 perfboard: ESP32 + A4988 in headers
for x in (PERF[0] + 5, PERF[2] - 5):
    for y in (PERF[1] + 5, PERF[3] - 5):
        tray = tray.difference(C(x, y, 3.2))
MPS = [(21.0, 127.0 + 20.0 * i, 43.2, 144.0 + 20.0 * i) for i in range(3)]  # 3 x MP1584EN fixed 5 V, 22.2 x 17, foam tape
HXB = [(47.0, 127.0, 81.0, 148.0), (47.0, 151.0, 81.0, 172.0)]           # 2 x HX711, 34 x 21
ZIP = 3.5
for (x0, y0, x1, y1), xs in zip(HXB, (58.0, 70.0)):
    tray = tray.difference(C(xs, y0 - 2.5, ZIP)).difference(C(xs, y1 + 2.5, ZIP))
TRAY = panel("TR", "drawer tray", "XY", TRAY_Z0, tray, group="drawer")
TRAY.marks += [R(*PERF), *[R(*m) for m in MPS], *[R(*b) for b in HXB],
               R(MEGA_O[0], MEGA_O[1], MEGA_O[0] + cf.MEGA_PCB[0], MEGA_O[1] + cf.MEGA_PCB[1])]
RNL = panel("RN", "drawer runner (glue under the tray)", "XY", S, R(-RUN_X[1], TRAY_Y0, -RUN_X[0], YB0), group="drawer")
RNR = panel("RN", "drawer runner (glue under the tray)", "XY", S, R(RUN_X[0], TRAY_Y0, RUN_X[1], YB0), group="drawer")
joint(TRAY, DOOR, spans(-60, 60, 3, 20))
joint(RNL, DOOR, [(-RUN_X[1] + 1, -RUN_X[0] - 1)])
joint(RNR, DOOR, [(RUN_X[0] + 1, RUN_X[1] - 1)])
FL.marks += [GL.base, GR.base]

# ------------------------------------------------------------------ roof lid + hopper socket
slot_bore = poly(cf.oct_pts(*cf.SLOT_SPEC_IN))
RF = panel("RF", "roof (lift-off lid)", "XY", H, R(-HO, 0, HO, D).difference(slot_bore), group="roof")
riser = poly(cf.oct_inset(cf.SLOT_SPEC_IN, -cf.NECK_WALL - 0.5))
RL1 = panel("RL", "roof locator strip, side", "XY", H - S, R(-(HI - 0.4), 14, -(HI - 10.4), YB0 - 0.4), group="roof")
RL2 = panel("RL", "roof locator strip, side", "XY", H - S, R(HI - 10.4, 14, HI - 0.4, YB0 - 0.4), group="roof")
RL3 = panel("RLB", "roof locator strip, back", "XY", H - S,
            R(-(HI - 10.6), YB0 - 10.4, HI - 10.6, YB0 - 0.4).difference(riser), group="roof")
SOCK_IN = (34.0 + 0.8, 46.0 + 0.8)
sk = R(-SOCK_IN[0] / 2 - 6, cf.INLET_Y - SOCK_IN[1] / 2 - 6, SOCK_IN[0] / 2 + 6, cf.INLET_Y + SOCK_IN[1] / 2 + 6)
sk = sk.difference(R(-SOCK_IN[0] / 2, cf.INLET_Y - SOCK_IN[1] / 2, SOCK_IN[0] / 2, cf.INLET_Y + SOCK_IN[1] / 2))
SKS = [panel("SK", "hopper socket layer (glue on the roof)", "XY", H + S + k * S, sk, group="roof") for k in range(3)]
RF.marks += [RL1.base, RL2.base, RL3.base, sk]

# ------------------------------------------------------------------ motor cover (glued box + flange)
Y0m = YB1 + S
mf = R(-MF_HALF, AX - MCH, MF_HALF, AX + MCH).difference(R(-(MCH - S), AX - (MCH - S), MCH - S, AX + (MCH - S)))
for s in (-1, 1):
    mf = mf.difference(C(s * (MCH + 5), AX, 3.2))
MF = panel("MF", "motor cover flange", "XZ", YB1, mf, group="motor")
MS = [panel("MS", "motor cover side", "YZ", x0, R(Y0m, AX - MCH, Y0m + MC_DEPTH, AX + MCH), group="motor")
      for x0 in (-MCH, MCH - S)]
MT = panel("MT", "motor cover top", "XY", AX + MCH - S, R(-(MCH - S), Y0m, MCH - S, Y0m + MC_DEPTH - S), group="motor")
MB = panel("MT", "motor cover bottom", "XY", AX - MCH, R(-(MCH - S), Y0m, MCH - S, Y0m + MC_DEPTH - S), group="motor")
mk = R(-(MCH - S), AX - (MCH - S), MCH - S, AX + (MCH - S))
for k in range(-2, 3):
    mk = mk.difference(rrect(-20, AX + k * 12 - 2, 20, AX + k * 12 + 2, 2))   # vents
MK = panel("MK", "motor cover back", "XZ", Y0m + MC_DEPTH - S, mk, group="motor")
for m in MS:
    joint(m, MF, spans(AX - MCH + 8, AX + MCH - 8, 2, 20))
for m in (MT, MB):
    joint(m, MF, spans(-30, 30, 2, 16))
    for side in MS:
        joint(m, side, [(Y0m + 18, Y0m + 38)])
for side in MS:
    joint(MK, side, [(AX - 15, AX + 15)])
joint(MK, MT, [(-15, 15)])
joint(MK, MB, [(-15, 15)])

# ------------------------------------------------------------------ platform base, block, spacer, lugs
pl = poly(cf.oct_pts(*P_SPEC))
tongues = unary_union([R(s * (LUG_X - 10), P_SPEC[3] - 1, s * (LUG_X + 10), -0.3) for s in (-1, 1)])
pb = unary_union([pl, tongues])
pb1, pb2 = pb, pb
for x in cf.C10_HOLES_FIX:
    pb1 = pb1.difference(C(x, PC_Y, 10.5))                               # M5 button head sinks in
    pb2 = pb2.difference(C(x, PC_Y, 5.5))
for x, y in cf.POSTS:
    pb1 = pb1.difference(C(x, y, 6.5))                                   # M3 x 8 head under the standoff
    pb2 = pb2.difference(C(x, y, 3.2))
PB1 = panel("PB1", "platform base, lower layer", "XY", 0.0, pb1, group="platform")
PB2 = panel("PB2", "platform base, upper layer", "XY", S, pb2, group="platform")
LUS = []
for s in (-1, 1):
    lu = R(s * (LUG_X - 10), PB_T, s * (LUG_X + 10), 30).difference(C(s * LUG_X, 20, 3.2))
    LUS.append(panel("LU", "platform lug (bolts to the front panel)", "XZ", -0.3 - S, lu, group="platform"))
for lu in LUS:
    xs = math.copysign(1, lu.base.centroid.x)
    sp_ = [tuple(sorted((xs * (LUG_X - 6), xs * (LUG_X + 6))))]
    joint(lu, PB1, sp_, root_relief=False)
    joint(lu, PB2, sp_)
blk = R(12, PC_Y - 10, 43, PC_Y + 10)
for x in cf.C10_HOLES_FIX:
    blk = blk.difference(C(x, PC_Y, 5.5))
PKS = [panel("PK", "load-cell block (fixed end)", "XY", PB_T + k * S, blk, group="platform") for k in range(3)]
spc = R(-43, PC_Y - 10, -12, PC_Y + 10)
for x in cf.C10_HOLES_FREE:
    spc = spc.difference(C(x, PC_Y, 4.5))
PSS = [panel("PS", "load-cell spacer (free end)", "XY", C10_Z + cf.C10 + k * S, spc, group="platform") for k in range(3)]
PB2.marks += [blk]

# reused v8 platform top (already cut)
ptop = pl
p_lo = ptop.difference(unary_union([C(x, PC_Y, 4.5) for x in cf.C10_HOLES_FREE]))
p_hi = ptop.difference(unary_union([C(x, PC_Y, 8.6) for x in cf.C10_HOLES_FREE]))
keyholes = unary_union([C(x, y, cf.STOP_KEY_HOLE) for x, y in cf.POSTS])
P1 = panel("P1", "platform top, lower layer (v8, reuse)", "XY", PTOP_Z0, p_lo.difference(keyholes), group="platform", reuse=True)
P2 = panel("P2", "platform top, upper layer (v8, reuse)", "XY", PTOP_Z0 + S, p_hi.difference(keyholes), group="platform", reuse=True)

# ------------------------------------------------------------------ bowl shelf (v8 reuse) + bowl stack + NFC holder
shelf = poly(cf.oct_pts(-96, 96, 6, 165, 19, 4)).difference(R(-8, 150, 8, 170))
for x in cf.C1_HOLES_FIX:
    shelf = shelf.difference(C(x, BOWL_Y, 4.5))
for s in (-1, 1):
    for y in (40, 150):
        shelf = shelf.difference(C(s * (cf.HW - cf.T - 4), y, 3.2))
for x, y, _, _ in cf._nfc_pts():
    shelf = shelf.difference(C(x, y, 3.2))
S1 = panel("S1", "bowl shelf, lower layer (v8, reuse)", "XY", SH_Z, shelf, group="shelf", reuse=True)
S2 = panel("S2", "bowl shelf, upper layer (v8, reuse)", "XY", SH_Z + S, shelf, group="shelf", reuse=True)
riser_b = R(12, BOWL_Y - 10, 43, BOWL_Y + 10)
for x in cf.C1_HOLES_FIX:
    riser_b = riser_b.difference(C(x, BOWL_Y, 4.5))
BRS = [panel("B", "load-cell riser (v8, reuse)", "XY", SH_Z + 2 * S + k * S, riser_b, group="shelf", reuse=True)
       for k in range(2)]
bs = R(-43, BOWL_Y - 10, -12, BOWL_Y + 10)
for x in cf.C1_HOLES_FREE:
    bs = bs.difference(C(x, BOWL_Y, 4.5))
z_cell_top = C1_Z + 12.6
BSS = [panel("BS", "bowl spacer (free end of the 1 kg cell)", "XY", z_cell_top + k * S, bs, group="shelf") for k in range(2)]
BP_D = 130.0
bp1 = C(0, BOWL_Y, BP_D)
bp2 = C(0, BOWL_Y, BP_D)
for x in cf.C1_HOLES_FREE:
    bp1 = bp1.difference(C(x, BOWL_Y, 4.5))
    bp2 = bp2.difference(C(x, BOWL_Y, 9.0))                              # M4 heads sink into the top layer
BP1 = panel("BP1", "bowl plate, lower layer", "XY", z_cell_top + 2 * S, bp1, group="shelf")
BP2 = panel("BP2", "bowl plate, upper layer", "XY", z_cell_top + 3 * S, bp2, group="shelf")
ring_id = 2 * (cf.BOWL_BASE_R + (cf.BOWL_TOP_R - cf.BOWL_BASE_R) * S / cf.BOWL_H) + 1.0
BR = panel("BR", "bowl locating ring", "XY", BOWL_Z0, C(0, BOWL_Y, ring_id + 12).difference(C(0, BOWL_Y, ring_id)),
           group="shelf")
BP2.marks += [C(0, BOWL_Y, ring_id + 12).exterior]

ncx, ncy = cf.NFC_C
bxh, byh = cf.NFC_PCB[0] / 2 + 0.4, cf.NFC_PCB[1] / 2 + 0.4
lugs = [(x, y) for x, y, _, _ in cf._nfc_pts()]
nf_out = unary_union([R(ncx - bxh - 3, ncy - byh - 3, ncx + bxh + 3, ncy + byh + 3)] + [C(x, y, 9) for x, y in lugs])
nf = nf_out.difference(R(ncx - bxh, ncy - byh, ncx + bxh, ncy + byh)).difference(R(ncx - 6, ncy + byh - 1, ncx + 6, ncy + byh + 4))
nc = nf_out.difference(R(ncx - bxh + 2.4, ncy - byh + 2.4, ncx + bxh - 2.4, ncy + byh - 2.4))
for x, y in lugs:
    nf, nc = nf.difference(C(x, y, 3.2)), nc.difference(C(x, y, 3.2))
NFS = [panel("NF", "NFC frame (board pocket)", "XY", SH_Z - (k + 1) * S, nf, group="shelf") for k in range(2)]
NC = panel("NC", "NFC support plate (rim under the board)", "XY", SH_Z - 3 * S, nc, group="shelf")

for p in PARTS:
    KIND[p.label] = "reuse" if p.reuse else "pvc"

# merge identical parts into qty (same label + same outline)
def signature(p):
    g = p.shape
    return (p.label, round(g.area, 1), tuple(round(v, 1) for v in g.bounds))


# ============================================================== 3D (in place) + clash check
import cadquery as cq  # noqa: E402


def solid(p):
    g = p.shape
    geoms = [g] if g.geom_type == "Polygon" else list(g.geoms)
    wp = None
    for gg in geoms:
        w = cq.Workplane("XY").polyline(list(gg.exterior.coords)[:-1]).close().extrude(S)
        for h in gg.interiors:
            w = w.cut(cq.Workplane("XY").polyline(list(h.coords)[:-1]).close().extrude(S + 2).translate((0, 0, -1)))
        wp = w if wp is None else wp.union(w)
    if p.plane == "XY":
        return wp.translate((0, 0, p.pos))
    if p.plane == "XZ":      # (x, z) drawn in XY, extruded +Z -> rotate so the extrusion runs along +Y
        return wp.rotate((0, 0, 0), (1, 0, 0), 90).mirror("XZ").translate((0, p.pos, 0))
    # YZ: (y, z) drawn in XY, extruded +Z -> map (a, b, c) to (c, a, b)
    return wp.rotate((0, 0, 0), (1, 0, 0), 90).rotate((0, 0, 0), (0, 0, 1), 90).translate((p.pos, 0, 0))


def names():
    seen, out = {}, []
    for p in PARTS:
        k = seen.get(p.label, 0) + 1
        seen[p.label] = k
        out.append(f"{p.label}{k}" if sum(q.label == p.label for q in PARTS) > 1 else p.label)
    return out


NAMES = names()


def refs():
    """Bought parts and the 2 printed auger parts, placed for v9."""
    r = {}
    base = cf.ref_parts()
    r["ref_nema17_stepper"] = base["ref_nema17_stepper"].translate((0, YB1 - cf.CY1, 0))
    r["ref_loadcell_10kg"] = base["ref_loadcell_10kg"]
    r["ref_loadcell_1kg"] = base["ref_loadcell_1kg"]
    r["ref_vl53l0x"] = base["ref_vl53l0x"].translate((TOF_X - cf.TOF_X, S - cf.PT, 0))
    r["ref_oled_ssd1306"] = base["ref_oled_ssd1306"].translate((0, S - cf.PT, 0))
    r["auger_tube"] = cf.auger_tube()
    r["auger_screw"] = cf.auger_screw()
    tz = TRAY_Z0 + S
    mx, my = MEGA_O
    zt = tz + 10 + cf.MEGA_PCB[2]
    mega = cf.bx(mx, mx + cf.MEGA_PCB[0], my, my + cf.MEGA_PCB[1], tz + 10, zt)
    for x0, x1, y0, y1, h in (cf.MEGA_USB, cf.MEGA_JACK):
        mega = mega.union(cf.bx(mx + x0, mx + x1, my + y0, my + y1, zt, zt + h))
    for y0, y1 in ((0.5, 3.0), (cf.MEGA_PCB[1] - 3.0, cf.MEGA_PCB[1] - 0.5)):
        mega = mega.union(cf.bx(mx + 27.0, mx + 99.0, my + y0, my + y1, zt, zt + 8.5 + 12))   # headers + Dupont
    r["ref_arduino_mega2560"] = mega
    for hx_, hy_ in cf.MEGA_HOLES:
        r.setdefault("ref_standoffs", None)
        so = cf.cylz(mx + hx_, my + hy_, tz, tz + 10, 5.5)
        r["ref_standoffs"] = so if r["ref_standoffs"] is None else r["ref_standoffs"].union(so)
    x0, y0, x1, y1 = PERF
    pz = tz + 10
    perf = cf.bx(x0, x1, y0, y1, pz, pz + 1.6)
    perf = perf.union(cf.bx(-60, -60 + cf.ESP_PCB[1], 75, 75 + cf.ESP_PCB[0], pz + 1.6 + 8.5, pz + 1.6 + 8.5 + 4.8))  # ESP32
    perf = perf.union(cf.bx(30, 50.3, 80, 95.2, pz + 1.6, pz + 1.6 + 10))   # A4988 in its socket
    for x in (x0 + 5, x1 - 5):
        for y in (y0 + 5, y1 - 5):
            r["ref_standoffs"] = r["ref_standoffs"].union(cf.cylz(x, y, tz, tz + 10, 5.5))
    r["ref_perfboard_esp32_a4988"] = perf
    for i, (x0, y0, x1, y1) in enumerate(MPS):
        r[f"ref_mp1584_{i + 1}"] = cf.bx(x0, x1, y0, y1, tz, tz + 5)
    r["ref_hx711_platform"] = cf.bx(HXB[0][0], HXB[0][2], HXB[0][1], HXB[0][3], tz, tz + 4)
    r["ref_hx711_bowl"] = cf.bx(HXB[1][0], HXB[1][2], HXB[1][1], HXB[1][3], tz, tz + 4)
    r["ref_dc_jack"] = cf.cyly(52, 30, YB0 - 17, YB1 + 2, 10.8).union(cf.cyly(52, 30, YB0 - 2.5, YB0, 14.0))
    r["ref_rocker_switch"] = cf.bx(32 - 6.3, 32 + 6.3, YB0 - 19, YB0, 30 - 9.4, 30 + 9.4).union(
        cf.bx(32 - 7.5, 32 + 7.5, YB1, YB1 + 2.5, 30 - 10.5, 30 + 10.5))
    r["ref_gx16_socket"] = cf.cyly(72, 30, YB0 - 17.6, YB1 + 3, 16.0).union(cf.cyly(72, 30, YB1, YB1 + 3, 22.0)).union(
        cf.cyly(72, 30, YB0 - 2.4, YB0, 21.0))
    zb = SH_Z - 2 * S                     # board on the NC rim, parts side down
    r["ref_pn532_nfc"] = cf.bx(ncx - cf.NFC_PCB[0] / 2, ncx + cf.NFC_PCB[0] / 2, ncy - cf.NFC_PCB[1] / 2,
                               ncy + cf.NFC_PCB[1] / 2, zb, zb + cf.NFC_PCB[2]).union(
        cf.bx(ncx + 2, ncx + 12, ncy - 5, ncy + 5, zb - 2.0, zb))
    o = cq.Solid.makeCone(cf.BOWL_BASE_R, cf.BOWL_TOP_R, cf.BOWL_H, cq.Vector(0, BOWL_Y, BOWL_Z0), cq.Vector(0, 0, 1))
    i = cq.Solid.makeCone(cf.BOWL_BASE_R - 1.5, cf.BOWL_TOP_R - 1.5, cf.BOWL_H, cq.Vector(0, BOWL_Y, BOWL_Z0 + 1.5),
                          cq.Vector(0, 0, 1))
    r["ref_bowl"] = cq.Workplane("XY").add(o).cut(cq.Workplane("XY").add(i))
    ang = None
    for xs in (-1, 1):
        xa, xb = sorted((xs * 60, xs * 80))
        a = cf.bx(xa, xb, -321, -33, PTOP_Z0 - 2, PTOP_Z0).union(
            cf.bx(xs * 60 - (1 if xs > 0 else 1), xs * 60 + 1, -321, -33, PTOP_Z0 - 20, PTOP_Z0))
        ang = a if ang is None else ang.union(a)
    r["ref_alu_angles"] = ang
    posts = None
    for x, y in cf.POSTS:
        pz0 = PB_T + STANDOFF_L
        so = cf.cylz(x, y, PB_T, pz0, 5.5).union(cf.cylz(x, y, PTOP_Z0 - 0.5 - 3, PTOP_Z0 - 0.5, 5.5))
        posts = so if posts is None else posts.union(so)
    r["ref_stop_standoffs"] = posts
    return r


# ============================================================== sheets: nest, SVG / DXF, preview, parts list
def comp(geom):
    return geom.buffer(args.kerf / 2, join_style=2, mitre_limit=3.0) if args.kerf > 0 else geom


def rings(geom):
    for p in ([geom] if geom.geom_type == "Polygon" else list(geom.geoms)):
        yield list(p.exterior.coords)
        for i in p.interiors:
            yield list(i.coords)


def mark_lines(p):
    out = []
    for g in p.marks:
        if g.geom_type == "Polygon":
            out.append(list(g.exterior.coords))
        elif g.geom_type == "LineString" or g.geom_type == "LinearRing":
            out.append(list(g.coords))
    return out


def nest(inst, SW, SH, gap=6.0, marg=8.0):
    from rectpack import newPacker, MaxRectsBssf, SORT_AREA
    pk = newPacker(rotation=True, pack_algo=MaxRectsBssf, sort_algo=SORT_AREA)
    base = []
    for i, (p, n) in enumerate(inst):
        x0, y0, x1, y1 = comp(p.shape).bounds
        base.append((x1 - x0, y1 - y0))
        pk.add_rect(x1 - x0 + gap, y1 - y0 + gap, rid=i)
    for _ in inst:
        pk.add_bin(SW - 2 * marg + gap, SH - 2 * marg + gap)
    pk.pack()
    sheets = {}
    for b_i, x, y, w, h, rid in pk.rect_list():
        p, n = inst[rid]
        rot = abs((w - gap) - base[rid][0]) > 0.01
        g = comp(p.shape)
        g = affinity.rotate(g, 90, origin=(0, 0)) if rot else g
        bx0, by0, _, _ = g.bounds
        sheets.setdefault(b_i, []).append((p, n, rot, marg + x - bx0, marg + y - by0))
    out = [sheets[k] for k in sorted(sheets)]
    assert sum(len(s_) for s_ in out) == len(inst), "some parts were not placed"
    return out


def place(g, rot, dx, dy):
    return affinity.translate(affinity.rotate(g, 90, origin=(0, 0)) if rot else g, dx, dy)


def entry(p, n, rot, dx, dy):
    cut = list(rings(place(comp(p.shape), rot, dx, dy)))
    mk = []
    for ln in mark_lines(p):
        from shapely.geometry import LineString
        mk.append(list(place(LineString(ln), rot, dx, dy).coords))
    c = place(p.shape, rot, dx, dy).representative_point()
    return cut, mk, (c.x, c.y, n)


def write_svg(path, SW, SH, sh):
    L = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{SW:.1f}mm" height="{SH:.1f}mm" viewBox="0 0 {SW:.3f} {SH:.3f}">']
    fy = lambda y: SH - y
    for e in sh:
        cut, mk, (tx, ty, n) = entry(*e)
        for rg in cut:
            L.append('<path d="M ' + " L ".join(f"{x:.3f},{fy(y):.3f}" for x, y in rg) + ' Z" fill="none" stroke="#FF0000" stroke-width="0.1"/>')
        for ln in mk:
            L.append('<path d="M ' + " L ".join(f"{x:.3f},{fy(y):.3f}" for x, y in ln) + '" fill="none" stroke="#0000FF" stroke-width="0.1"/>')
        L.append(f'<text x="{tx:.2f}" y="{fy(ty):.2f}" font-family="Arial" font-size="7" fill="#0000FF" text-anchor="middle">{n}</text>')
    L.append("</svg>")
    open(path, "w", encoding="utf-8").write("\n".join(L))


def write_dxf(path, sh):
    import ezdxf
    doc = ezdxf.new("R2010"); doc.units = ezdxf.units.MM
    doc.layers.add("CUT", color=1); doc.layers.add("MARK", color=5)
    msp = doc.modelspace()
    for e in sh:
        cut, mk, (tx, ty, n) = entry(*e)
        for rg in cut:
            msp.add_lwpolyline(rg, close=True, dxfattribs={"layer": "CUT"})
        for ln in mk:
            msp.add_lwpolyline(ln, dxfattribs={"layer": "MARK"})
        msp.add_text(n, height=7, dxfattribs={"layer": "MARK"}).set_placement(
            (tx, ty), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
    doc.saveas(path)


def export_sheets():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    inst = [(p, n) for p, n in zip(PARTS, NAMES) if args.all or not p.reuse]
    for f in os.listdir(OUT):
        if f.startswith("sheet_") or f.startswith("sheets_preview"):
            os.remove(os.path.join(OUT, f))
    summary = []
    for spec in args.sheets.split(","):
        SW, SH = (float(v) for v in spec.lower().split("x"))
        tag = f"{SW:.0f}x{SH:.0f}"
        sheets = nest(inst, SW, SH)
        for i, sh in enumerate(sheets, 1):
            write_svg(os.path.join(OUT, f"sheet_{i}_{tag}.svg"), SW, SH, sh)
            write_dxf(os.path.join(OUT, f"sheet_{i}_{tag}.dxf"), sh)
        k = len(sheets)
        landscape = SW >= SH
        fig, axs = plt.subplots(k, 1, figsize=(12, 12 * SH / SW * k + 0.4)) if landscape else \
            plt.subplots(1, k, figsize=(6.5 * k, 6.5 * SH / SW + 0.6))
        axs = np.atleast_1d(axs)
        for ax, (i, sh) in zip(axs, enumerate(sheets, 1)):
            ax.add_patch(plt.Rectangle((0, 0), SW, SH, fill=False, color="#888"))
            for e in sh:
                cut, mk, (tx, ty, n) = entry(*e)
                for rg in cut:
                    ax.plot(*zip(*rg), color="red", lw=0.5)
                for ln in mk:
                    ax.plot(*zip(*ln), color="blue", lw=0.4)
                ax.text(tx, ty, n, fontsize=7, color="blue", ha="center", va="center")
            ax.set_xlim(-10, SW + 10); ax.set_ylim(-10, SH + 10); ax.set_aspect("equal"); ax.axis("off")
            ax.set_title(f"v9 flat-pack, sheet {i} of {k} ({tag} mm, 3 mm PVC)  red = cut, blue = mark", fontsize=9)
        fig.tight_layout(); fig.savefig(os.path.join(OUT, f"sheets_preview_{tag}.png"), dpi=130); plt.close(fig)
        summary.append(f"{len(inst)} pieces on {k} sheet(s) of {tag} mm")
    area = sum(p.shape.area for p, _ in inst)
    lines_ = [f"v9 flat-pack parts ({'all' if args.all else 'new only; P1 P2 S1 S2 B reused'}), sheet {S} mm, "
              f"parts area {area / 1e6:.3f} m2"] + summary + [""]
    for p, n in zip(PARTS, NAMES):
        x0, y0, x1, y1 = p.shape.bounds
        lines_.append(f"  {n:6s} {p.name:46s} {x1 - x0:6.1f} x {y1 - y0:6.1f}  {'REUSE (already cut)' if p.reuse else ''}")
    open(os.path.join(OUT, "parts.txt"), "w", encoding="utf-8").write("\n".join(lines_) + "\n")
    print("\n".join(lines_[:len(summary) + 1]))


if __name__ == "__main__":
    export_sheets()
    solids = {n: solid(p) for n, p in zip(NAMES, PARTS)}
    for n, s_ in solids.items():
        cq.exporters.export(s_, os.path.join(OUT, "3d", n + ".stl"), tolerance=0.1, angularTolerance=0.2)
    REF = refs()
    os.makedirs(os.path.join(OUT, "3d_ref"), exist_ok=True)
    for n, s_ in REF.items():
        cq.exporters.export(s_, os.path.join(OUT, "3d_ref", n + ".stl"), tolerance=0.1, angularTolerance=0.2)

    if not args.no_check:
        allsh = {**solids, **REF}
        keys = list(allsh)
        bbs = {n: cf.solid_of(s).BoundingBox() for n, s in allsh.items()}
        hits, lines_ = 0, []
        for i, a in enumerate(keys):
            for b in keys[i + 1:]:
                A, B = bbs[a], bbs[b]
                if (A.xmax < B.xmin or B.xmax < A.xmin or A.ymax < B.ymin or B.ymax < A.ymin
                        or A.zmax < B.zmin or B.zmax < A.zmin):
                    continue
                v = cf.solid_of(allsh[a]).intersect(cf.solid_of(allsh[b])).Volume()
                if v > 0.5:
                    hits += 1
                    lines_.append(f"  CLASH {a:28s} x {b:28s} {v:9.1f} mm3")
        head = f"v9 flat-pack: {len(solids)} sheet parts + {len(REF)} bought / printed parts, {hits} clash(es) > 0.5 mm3"
        open(os.path.join(OUT, "clash_check.txt"), "w").write(head + "\n" + "\n".join(lines_) + "\n")
        print(head)
        print("\n".join(lines_))
