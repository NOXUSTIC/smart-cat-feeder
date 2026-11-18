"""
Smart Cat Feeding Station - parametric 3D model (CadQuery)  v2
===============================================================
Run:   F:\\SmartCatFeeder\\.venv\\Scripts\\python.exe cat_feeder.py
       (pip install cadquery trimesh matplotlib numpy)

Outputs (./output):
  stl/<part>.stl              printable parts (FDM, PETG recommended)
  reference/<part>.stl        purchased parts, fit-check only (NOT printed)
  cat_feeder_assembly.step    full coloured assembly incl. the real vendor STEP models
  cat_feeder_all.stl          everything merged, quick look
  preview.png                 4-view render
  clash_report.txt            pairwise interference check of every part

Axes (mm): X = left/right, Y = depth (cat side is -Y, front face at Y=0),
           Z = up, floor = Z 0.

Real vendor models used (./components) - all fixed geometry below is taken from them:
  nema17_stepper.step   42.3 sq, body 44 mm, pilot D22 x 2, shaft D5 sticks out 26 mm,
                        M3 holes on a 31 mm square. (GT2 pulley in the file is dropped.)
  loadcell_10kg.step    80 x 12.7 x 12.7 bar. 2x M5 at one end (cable end, fixed),
                        2x M4 at the other (free), holes at +-20 / +-35 from centre.
  loadcell_1kg.step     80 x 12.6 x 12.6 bar, 2x M4 per end, holes at
                        -35.66/-20.66 (free) and +20.34/+35.34 (cable end, fixed).
  gx16_5pin_socket.step GX16-5 panel socket (Rexant 36-3242): M16 thread, D16.2 panel hole.
                        Carries the platform load-cell cable into the cabinet.

Style: one bevel language everywhere - 45 deg chamfered plan (front corners continue
straight from the front face to the hopper top), 1.5 mm accent chamfers at every
joint so each part reads as a separate band, bevelled cat opening and display windows.
"""
import os
import math
import cadquery as cq
from cadquery.selectors import BoxSelector

HERE = os.path.dirname(os.path.abspath(__file__))
COMP = os.path.join(HERE, "components")
OUT = os.path.join(HERE, "output")
for sub in ("stl", "reference"):
    os.makedirs(os.path.join(OUT, sub), exist_ok=True)

# ============================================================== helpers
def bx(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))

def cylz(x, y, z0, z1, d):
    return (cq.Workplane("XY").workplane(offset=z0).center(x, y)
            .circle(d / 2).extrude(z1 - z0))

def cyly(x, z, y0, y1, d):
    return (cq.Workplane("XZ").center(x, z).circle(d / 2)
            .extrude(-(y1 - y0)).translate((0, y0, 0)))

def cylx(y, z, x0, x1, d):
    return (cq.Workplane("YZ").center(y, z).circle(d / 2)
            .extrude(x1 - x0).translate((x0, 0, 0)))

def oct_pts(x0, x1, y0, y1, cf, cb):
    """Rectangle with 45-deg chamfered corners: cf on the y0 side, cb on the y1 side."""
    return [(x0 + cf, y0), (x1 - cf, y0), (x1, y0 + cf), (x1, y1 - cb),
            (x1 - cb, y1), (x0 + cb, y1), (x0, y1 - cb), (x0, y0 + cf)]

K = 2 - math.sqrt(2)          # chamfer shrink factor for an inward offset

def oct_inset(spec, t):
    x0, x1, y0, y1, cf, cb = spec
    return oct_pts(x0 + t, x1 - t, y0 + t, y1 - t, cf - t * K, cb - t * K)

def prism(pts, z0, z1):
    return (cq.Workplane("XY").workplane(offset=z0).polyline(pts).close()
            .extrude(z1 - z0))

def loft(pts_lo, z_lo, pts_hi, z_hi):
    return (cq.Workplane("XY").workplane(offset=z_lo).polyline(pts_lo).close()
            .workplane(offset=z_hi - z_lo).polyline(pts_hi).close().loft(ruled=True))

def csk_down(x, y, z_top, d_hole, d_head, depth):
    """Countersunk (90 deg) hole going down from z_top."""
    h = (d_head - d_hole) / 2
    cone = cq.Solid.makeCone(d_head / 2, d_hole / 2, h,
                             cq.Vector(x, y, z_top + 0.01), cq.Vector(0, 0, -1))
    return cq.Workplane("XY").add(cone).union(cylz(x, y, z_top - depth, z_top + 1, d_hole))

def chamfer_in_box(wp, p0, p1, c):
    """Chamfer the edges whose centre lies inside the box p0..p1."""
    return wp.edges(BoxSelector(p0, p1)).chamfer(c)

# ============================================================== parameters
HW = 100.0                     # half width
T = 3.0                        # wall
PT = 5.0                       # front panel thickness
CY0, CY1 = PT, 200.0           # cabinet front (behind panel) / back
H = 240.0                      # cabinet height
CF, CB = 17.0, 12.0            # plan chamfers (front measured at Y=0, back)
PLAN_SPEC = (-HW, HW, 0.0, CY1, CF, CB)
PLAN = oct_pts(*PLAN_SPEC)
ACC = 1.5                      # accent chamfer at every joint
ROOF_T = 4.0
ROOF_Z0, ROOF_Z1 = H, H + ROOF_T

# sensors on the front panel
TOF_X, TOF_Z = -45.0, 222.0
OLED_X, OLED_Z = 45.0, 222.0
RFID_MOD = (38.5, 19.0, 9.5)                     # RDM6300 reader board

# NEMA 17 (from nema17_stepper.step)
NEMA_FACE, NEMA_BODY = 42.3, 44.0
NEMA_PILOT_D, NEMA_SHAFT_OUT = 22.0, 26.0
NEMA_HOLE_SP = 31.0

# auger / tube  (ID 42 for 8-12 mm kibble: 1.5 mm blade clearance)
AXIS_Z = 204.0
TUBE_OD, TUBE_ID = 48.0, 42.0
TUBE_Y0 = 6.0                   # closed front end (wall 6..9), right behind the panel
FL_Y0, FL_Y1 = 192.0, CY1 - T   # rear flange, clamps to the back wall
FL_HALF, FL_HOLE = 32.0, 26.0   # flange 64 sq, M3 at +-26
OUTLET_Y = 28.0                 # drops into the chute sleeve (sleeve clears the panel)
OUTLET_D, SPOUT_OD, SPOUT_Z0 = 32.0, 38.0, 168.0   # short spout, the chute sleeve slides over it
INLET_Y = 168.0
SLOT_IN = (28.0, 40.0)          # hopper outlet (inner X x Y)
NECK_WALL = 3.0
NECK_Z0 = AXIS_Z + TUBE_ID / 2  # neck tip flush with the bore top (225)

# hopper
HZ0 = ROOF_Z1
HH = 200.0                      # hopper height
FH = 150.0                      # funnel height -> every wall >= 45 deg
HW_T = 2.5                      # hopper wall

# ---- bowl porch: the bowl sits OUTSIDE, in front of the panel, on its own 1 kg cell
PORCH_Y0, PORCH_Z1 = -190.0, 38.0         # porch Y -190..0, top surface z 34..38
PORCH_T = 4.0
BOWL_Y = -95.0                            # bowl centre
C1_H = 12.6
C1_HOLES_FIX = (20.34, 35.34)
C1_HOLES_FREE = (-35.66, -20.66)
SPC_H, PLT_T = 6.0, 4.0
C1_Z = 20.0                               # cell bottom (top of the pedestal)
BOWL_Z0 = C1_Z + C1_H + SPC_H + PLT_T     # 42.6 plate top
PLATE_R = 75.0
WELL_R = 76.5                             # upstand ring around the plate (crumb labyrinth)
BOWL_BASE_R, BOWL_TOP_R, BOWL_H = 50.0, 70.0, 30.0   # 140 rim, 100 base, 30 deep
BOWL_TILT = 0.0                           # flat: rim 34 mm above the platform
SEAT_R = 57.0
SEAT_H = 2.0
BOWL_SEAT = (0.0, BOWL_Y, BOWL_Z0 + SEAT_H)
# RFID: ~10-turn ring coil around the bowl (replaces the 46x32 PCB coil), ~47 uH
COIL_R0, COIL_R1, COIL_D = 82.0, 86.0, 2.5
# chute: 45 deg, axis z = y + 140, from the spout sleeve out through the panel; exit cut level at z 90
CH_ID, CH_OD = 30.0, 37.0
CH_P1 = (0.0, 22.0, 162.0)
CH_P2 = (0.0, -56.0, 84.0)
CH_EXIT_Z = 90.0

# platform (10 kg cell)
P_SPEC = (-HW, HW, -462.0, -200.0, 20.0, 20.0)  # in front of the porch, 262 deep
PC_Y = (P_SPEC[2] + P_SPEC[3]) / 2               # -331
C10 = 12.7
C10_HOLES_FIX = (20.0, 35.0)                     # M5, cable end
C10_HOLES_FREE = (-35.0, -20.0)                  # M4
PB_T, PFB_H, PSP_H, PTOP_T = 5.0, 10.0, 8.0, 5.0
C10_Z = PB_T + PFB_H                             # 15
PTOP_Z0 = C10_Z + C10 + PSP_H                    # 35.7
OVERLOAD_GAP = 1.0                               # stops engage before the cell is overloaded

# GX16 platform-cable socket on the right side wall
GX_Y, GX_Z, GX_HOLE = 134.0, 25.0, 16.2      # inside the bay

M3_CLR, M3_PILOT, M4_CLR, M5_CLR = 3.4, 2.6, 4.5, 5.5

# electronics bay (sealed from food dust): partition + lid, under the bowl shelf
BAY_Y0 = 120.0                  # partition Y 120..122.4
BAY_Z1 = 38.0                   # lid sits on top of this
BOARD_Z = T + 6                 # top of the standoffs
# name: (centre x, centre y, size x, size y, height)  - VERIFY envelopes vs your boards
BOARDS = {
    "esp32s3_devkitc1": (-59.3, 160.0, 25.4, 70.0, 12.0),   # USB-C toward the back wall
    "hx711_platform":   (-20.0, 150.0, 34.0, 21.0, 4.0),
    "hx711_bowl":       (-20.0, 180.0, 34.0, 21.0, 4.0),
    "a4988":            (25.0, 180.0, 20.3, 15.2, 10.0),
    "lm2596":           (68.0, 160.0, 43.0, 21.0, 14.0),
}
USB_X, USB_Z = -59.3, BOARD_Z + 3.5       # USB-C slot in the back wall
DC_X, SW_X, PWR_Z = 75.0, 50.0, 20.0      # 12 V jack (D11) + KCD1 rocker (19 x 13 cut-out)
DUCT_HALF, DUCT_Y1 = 10.0, CY1 + 12.0     # motor cable duct on the outside of the back wall
DUCT_Z0 = 22.0

# VL53L0X (vl53l0x_tof.step, GY-VL53L0XV2): PCB 25.2 x 10.9 x 1.6, 2x D3.1 holes at +-9.7,
# sensor chip 4.4 x 2.4 x 1.0 proud of the front face, centred 1.56 mm above the PCB centre
TOF_PCB = (25.2, 10.9, 1.6)
TOF_CHIP_DX, TOF_CHIP_DZ = -0.05, 1.56
TOF_HOLE_DX = 9.7
TOF_PCB_Y = PT - 1.8                    # PCB front face sits on the pocket floor

# RDM6300 (rdm6300.step): PCB 19 x 38.5 x 1.69, no mounting holes, header pins 8.4 mm below.
# Held by two end cradles; PCB raised so Dupont plugs fit under it.
RDM_C = (25.0, 145.0)
RDM_PCB = (19.0, 38.5, 1.69)
RDM_Z0 = T + 19.0                       # PCB underside

# ============================================================== cabinet body
def wall_boss(xs, y0, y1, z_top, depth=14.0, reach=11.0, hole_z=12.0):
    """Roof-screw boss on a side wall, 45-deg underside (prints without support)."""
    xw = xs * (HW - T + 0.5)
    xi = xs * (HW - T - reach)
    prof = [(xw, z_top), (xi, z_top), (xi, z_top - depth + reach), (xw, z_top - depth - 0.5)]
    b = (cq.Workplane("XZ").polyline(prof).close().extrude(-(y1 - y0))
         .translate((0, y0, 0)))
    xc = xs * (HW - T - reach / 2)
    return b.cut(cylz(xc, (y0 + y1) / 2, z_top - hole_z, z_top + 1, M3_PILOT)), xc

def cabinet_body():
    outer = prism(PLAN, 0, H)
    outer = outer.faces("<Z").edges().chamfer(0.8)          # elephant-foot relief
    outer = outer.faces(">Z").edges().chamfer(ACC)
    body = outer.cut(bx(-HW - 1, HW + 1, -1, CY0, -1, H + 1))   # front panel lives here
    cavity = prism(oct_inset(PLAN_SPEC, T), T, H + 1)
    body = body.cut(cavity)
    inner_solid = prism(oct_inset(PLAN_SPEC, 0.01), 0, H)    # to trim bosses to the skin

    # roof bosses
    for s in (-1, 1):
        for y in (40.0, 160.0):
            b, _ = wall_boss(s, y - 6, y + 6, H)
            body = body.union(b)

    # front-panel bosses (into the chamfered front corners), M3 pilot along Y
    for s in (-1, 1):
        for zc, low in ((15.0, True), (225.0, False)):
            if low:
                blk = bx(s * 70 if s > 0 else -HW, HW if s > 0 else -70, CY0, CY0 + 14, T - 0.5, zc + 7)
            else:
                xa, xb = s * 70, s * HW
                prof = [(xa, zc + 10), (xb, zc + 10), (xb, zc - 40), (xa, zc - 10)]
                blk = (cq.Workplane("XZ").polyline(prof).close().extrude(-14)
                       .translate((0, CY0, 0)))
            blk = blk.intersect(inner_solid)
            body = body.union(blk.cut(cyly(s * 76, zc, CY0 - 1, CY0 + 12, M3_PILOT)))

    # ---- electronics bay: partition (floor notch for the front-panel cables)
    part = bx(-HW + T - 0.5, HW - T + 0.5, BAY_Y0, BAY_Y0 + 2.4, T - 0.5, BAY_Z1)
    part = part.cut(bx(-90, -74, BAY_Y0 - 1, BAY_Y0 + 4, T, T + 12))
    body = body.union(part)
    # lid ledges with 45-deg undersides (right one starts behind the GX16 nut)
    for xs, y0 in ((-1, BAY_Y0 + 2), (1, GX_Y + 11)):
        xw, xi = xs * (HW - T + 0.5), xs * (HW - T - 8.5)
        prof = [(xw, BAY_Z1), (xi, BAY_Z1), (xi, BAY_Z1 - 1.5), (xw, BAY_Z1 - 10)]
        ledge = cq.Workplane("XZ").polyline(prof).close().extrude(-(185 - y0)).translate((0, y0, 0))
        for y in (y0 + 8, 178):
            ledge = ledge.cut(cylz(xs * (HW - T - 4), y, BAY_Z1 - 12, BAY_Z1 + 1, M3_PILOT))
        body = body.union(ledge)
    # standoffs
    for cx, cy, sx, sy, _ in BOARDS.values():
        for dx in (-1, 1):
            for dy in (-1, 1):
                px, py = cx + dx * (sx / 2 - 3), cy + dy * (sy / 2 - 3)
                body = body.union(cylz(px, py, T - 0.5, BOARD_Z, 6)
                                  .cut(cylz(px, py, T + 1, BOARD_Z + 0.5, 2.2)))

    # RDM6300 end cradles: 1.2 mm ledges under the short ends (clear of the header pins)
    rx, ry = RDM_C
    hy = RDM_PCB[1] / 2
    for sy in (-1, 1):
        y_in, y_out = ry + sy * (hy - 1.2), ry + sy * (hy + 3.0)
        cr = bx(rx - 6, rx + 6, min(y_in, y_out), max(y_in, y_out), T - 0.5, RDM_Z0 + 3.0)
        cr = cr.cut(bx(rx - 7, rx + 7, ry - hy - 0.2, ry + hy + 0.2, RDM_Z0, RDM_Z0 + 4))
        cr = cr.edges("|Z").chamfer(1.0)
        body = body.union(cr)

    # ---- back wall
    yb0, yb1 = CY1 - T - 1, CY1 + 1
    body = body.cut(cyly(0, AXIS_Z, yb0, yb1, NEMA_PILOT_D + 0.6))
    for dx in (-1, 1):
        for dz in (-1, 1):
            body = body.cut(cyly(dx * NEMA_HOLE_SP / 2, AXIS_Z + dz * NEMA_HOLE_SP / 2, yb0, yb1, M3_CLR))
            body = body.cut(cyly(dx * FL_HOLE, AXIS_Z + dz * FL_HOLE, yb0, yb1, M3_CLR))
        body = body.cut(cyly(dx * 43, AXIS_Z, yb0, yb1, M3_CLR))            # motor-cover tabs
        body = body.cut(cyly(dx * 15, DUCT_Z0 + 9, yb0, yb1, M3_CLR))        # duct tabs
    body = body.cut(bx(-7, 7, yb0, yb1, DUCT_Z0 + 3, BAY_Z1 - 2))          # motor cable into the bay
    # power input panel: 12 V jack + rocker switch, USB-C for programming, low vents
    body = body.cut(cyly(DC_X, PWR_Z, yb0, yb1, 11.0))
    body = body.cut(bx(SW_X - 6.5, SW_X + 6.5, yb0, yb1, PWR_Z - 9.6, PWR_Z + 9.6))
    body = body.cut(bx(USB_X - 6.5, USB_X + 6.5, yb0, yb1, USB_Z - 4, USB_Z + 4))
    for k in range(4):
        x = -44 + k * 6
        body = body.cut(bx(x - 1.5, x + 1.5, yb0, yb1, 8, 30))
    # right wall: GX16 socket (platform load cell)
    body = body.cut(cylx(GX_Y, GX_Z, HW - T - 1, HW + 1, GX_HOLE))
    return body

# ============================================================== front panel
def front_panel():
    p = prism(PLAN, 0, H).intersect(bx(-HW - 1, HW + 1, 0, PT, -1, H + 1))
    p = p.faces("<Y").edges().chamfer(2.0)             # bevelled face plate
    # chute pass-through (45 deg) with a bevel on the cat side
    p = p.cut(_incline(CH_OD + 1.5, -40, 60))
    # cable pass for the porch (1 kg cell + RFID coil)
    p = p.cut(cyly(-30, 12, -1, PT + 1, 10))
    # VL53L0X: PCB pocket on the inner face, 8 mm window centred on the sensor chip
    wx, wz = TOF_X + TOF_CHIP_DX, TOF_Z + TOF_CHIP_DZ
    p = p.cut(bx(TOF_X - TOF_PCB[0] / 2 - 0.25, TOF_X + TOF_PCB[0] / 2 + 0.25, TOF_PCB_Y, PT + 1,
                 TOF_Z - TOF_PCB[1] / 2 - 0.25, TOF_Z + TOF_PCB[1] / 2 + 0.25))
    p = p.cut(cyly(wx, wz, -1, PT + 1, 8))
    p = chamfer_in_box(p, (wx - 5, -0.1, wz - 5), (wx + 5, 0.1, wz + 5), 1.0)
    for dx in (-TOF_HOLE_DX, TOF_HOLE_DX):          # M2 x 4 self-tapping
        p = p.cut(cyly(TOF_X + dx, TOF_Z, TOF_PCB_Y - 2.8, TOF_PCB_Y + 0.1, 1.7))
    # SSD1306 0.96" OLED (27.3 x 27.8 PCB): pocket, 22.6 x 12.2 window, 4x M2 pilots
    p = p.cut(bx(OLED_X - 13.9, OLED_X + 13.9, PT - 2, PT + 1, OLED_Z - 14.1, OLED_Z + 14.1))
    p = p.cut(bx(OLED_X - 11.3, OLED_X + 11.3, -1, PT + 1, OLED_Z + 3 - 6.1, OLED_Z + 3 + 6.1))
    p = chamfer_in_box(p, (OLED_X - 12, -0.1, OLED_Z + 3 - 7), (OLED_X + 12, 0.1, OLED_Z + 3 + 7), 1.0)
    for dx in (-11.75, 11.75):
        for dz in (-11.9, 11.9):
            p = p.cut(cyly(OLED_X + dx, OLED_Z + dz, 1.0, PT - 1.9, 1.8))
    # countersunk M3 into the cabinet bosses
    for s in (-1, 1):
        for zc in (15.0, 225.0):
            cone = cq.Solid.makeCone(3.3, 1.7, 1.6, cq.Vector(s * 76, -0.01, zc), cq.Vector(0, 1, 0))
            p = p.cut(cyly(s * 76, zc, -1, PT + 1, M3_CLR)).cut(cq.Workplane().add(cone))
        # porch bolts (M3 + nut inside the cabinet)
        p = p.cut(cyly(s * 60, 22, -1, PT + 1, M3_CLR))
    return p

def _incline(d, y_lo, y_hi):
    """Cylinder of diameter d on the chute axis (z = y + 140), between y_lo and y_hi."""
    u = cq.Vector(0, -1, -1).normalized()
    p0 = cq.Vector(0, y_hi, y_hi + 140)
    L = (y_hi - y_lo) * 2 ** 0.5
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(d / 2, L, p0, u))

def chute():
    """Sleeve over the tube spout -> 45-deg slide out through the panel -> level exit over the bowl."""
    y1, y2 = CH_P1[1], CH_P2[1]
    sleeve = cylz(0, OUTLET_Y, 158, SPOUT_Z0 + 9, SPOUT_OD + 6).faces(">Z").chamfer(1.0)
    c = sleeve.union(_incline(CH_OD, y2, y1))
    c = c.cut(cylz(0, OUTLET_Y, SPOUT_Z0, SPOUT_Z0 + 10, SPOUT_OD + 0.4))     # slips over the spout
    c = c.cut(cylz(0, OUTLET_Y, 140, SPOUT_Z0 + 1, OUTLET_D))
    c = c.cut(_incline(CH_ID, y2 - 5, y1 + 4))
    c = c.cut(bx(-40, 40, -120, 0, 0, CH_EXIT_Z))                           # level exit
    return c.cut(cylx(OUTLET_Y, 164, 0, 30, M3_PILOT))                       # grub screw

def porch_base():
    """Floor + walls + 1 kg cell pedestal. Bolts to the front panel, the platform lugs bolt to it."""
    pl = [(-HW + 25, PORCH_Y0), (HW - 25, PORCH_Y0), (HW, PORCH_Y0 + 25), (HW, -17), (HW - 17, 0),
          (-HW + 17, 0), (-HW, -17), (-HW, PORCH_Y0 + 25)]
    outer = prism(pl, 0, PORCH_Z1 - PORCH_T).faces("<Z").edges().chamfer(0.6)
    inner = prism(pl, 3, PORCH_Z1).faces("<Z").edges().chamfer(0.01)
    inner = cq.Workplane("XY").workplane(offset=3).polyline(pl).close().offset2D(-3, "intersection").extrude(PORCH_Z1)
    b = outer.cut(inner)
    ped = bx(12, 43, BOWL_Y - 10, BOWL_Y + 10, 2.99, C1_Z).edges(">Z").chamfer(1.0)
    b = b.union(ped)
    for x in C1_HOLES_FIX:                                    # M4 x 12 from below
        b = b.cut(cylz(x, BOWL_Y, -1, C1_Z + 1, M4_CLR)).cut(cylz(x, BOWL_Y, -1, C1_Z - 8, 8.5))
    for x, y in ((-88, PORCH_Y0 + 30), (88, PORCH_Y0 + 30), (-80, -12), (80, -12)):   # lid bosses
        b = b.union(cylz(x, y, 2.99, PORCH_Z1 - PORCH_T, 9).cut(cylz(x, y, 10, PORCH_Z1, M3_PILOT)))
    for sx in (-1, 1):
        b = b.cut(cyly(sx * 60, 22, -4, 1, M3_CLR))           # to the front panel
        b = b.cut(cyly(sx * 50, 20, PORCH_Y0 - 1, PORCH_Y0 + 4, M3_CLR))   # platform lugs
    return b.cut(cyly(-30, 12, -4, 1, 10))                    # cables into the cabinet

def porch_top():
    pl = [(-HW + 25, PORCH_Y0), (HW - 25, PORCH_Y0), (HW, PORCH_Y0 + 25), (HW, -17), (HW - 17, 0),
          (-HW + 17, 0), (-HW, -17), (-HW, PORCH_Y0 + 25)]
    z0 = PORCH_Z1 - PORCH_T
    t = prism(pl, z0, PORCH_Z1).faces(">Z").edges().chamfer(ACC).faces("<Z").edges().chamfer(0.6)
    up = cylz(0, BOWL_Y, PORCH_Z1 - 0.01, PORCH_Z1 + 3, 2 * WELL_R + 5).faces(">Z").chamfer(1.0)
    t = t.union(up).cut(cylz(0, BOWL_Y, z0 - 1, PORCH_Z1 + 4, 2 * WELL_R))
    # RFID ring-coil groove underneath + exit channel to the cable hole
    t = t.cut(cylz(0, BOWL_Y, z0 - 1, z0 + COIL_D, 2 * COIL_R1).cut(cylz(0, BOWL_Y, z0 - 2, z0 + 3, 2 * COIL_R0)))
    t = t.cut(bx(-34, -26, BOWL_Y + COIL_R0, 1, z0 - 1, z0 + COIL_D))
    for x, y in ((-88, PORCH_Y0 + 30), (88, PORCH_Y0 + 30), (-80, -12), (80, -12)):
        t = t.cut(cylz(x, y, z0 - 1, PORCH_Z1 + 1, M3_CLR))
        t = t.cut(cq.Workplane().add(cq.Solid.makeCone(3.3, 1.7, 1.6, cq.Vector(x, y, PORCH_Z1 + 0.01), cq.Vector(0, 0, -1))))
    return t

# ============================================================== roof (+ tube clip)
def roof():
    r = prism(PLAN, ROOF_Z0, ROOF_Z1)
    r = r.faces(">Z").edges().chamfer(ACC).faces("<Z").edges().chamfer(ACC)
    # hopper neck slot
    neck_out = oct_inset((-SLOT_IN[0] / 2 - NECK_WALL, SLOT_IN[0] / 2 + NECK_WALL,
                          INLET_Y - SLOT_IN[1] / 2 - NECK_WALL, INLET_Y + SLOT_IN[1] / 2 + NECK_WALL,
                          4, 4), -0.3)
    r = r.cut(prism(neck_out, ROOF_Z0 - 1, ROOF_Z1 + 1))
    for s in (-1, 1):
        for y in (40.0, 160.0):
            xc = s * (HW - T - 5.5)
            r = r.cut(cylz(xc, y, ROOF_Z0 - 1, ROOF_Z1 + 1, M3_CLR))
            r = r.cut(cq.Workplane().add(cq.Solid.makeCone(
                3.3, 1.7, 1.6, cq.Vector(xc, y, ROOF_Z1 + 0.01), cq.Vector(0, 0, -1))))
    # snap clip around the tube's front end (open underneath, 250 deg wrap)
    clip = bx(-30, 30, TUBE_Y0, TUBE_Y0 + 4, AXIS_Z - 18, ROOF_Z0 + 0.5)
    clip = clip.edges("|Y").chamfer(4)
    clip = clip.cut(cyly(0, AXIS_Z, TUBE_Y0 - 1, TUBE_Y0 + 5, TUBE_OD + 0.4))
    clip = clip.cut(bx(-16.2, 16.2, TUBE_Y0 - 1, TUBE_Y0 + 5, AXIS_Z - 30, AXIS_Z - 10))
    return r.union(clip)

# ============================================================== auger tube + chute
def auger_tube():
    t = cyly(0, AXIS_Z, TUBE_Y0, FL_Y1, TUBE_OD)
    fl = (cq.Workplane("XZ").center(0, AXIS_Z)
          .polyline(oct_pts(-FL_HALF, FL_HALF, -FL_HALF, FL_HALF, 6, 6)).close()
          .extrude(-(FL_Y1 - FL_Y0)).translate((0, FL_Y0, 0)))
    fl = fl.faces("<Y").edges().chamfer(1.0)
    t = t.union(fl)
    t = t.union(cylz(0, OUTLET_Y, SPOUT_Z0, AXIS_Z - 10, SPOUT_OD).faces("<Z").chamfer(1.5))
    t = t.cut(cyly(0, AXIS_Z, TUBE_Y0 + 3, FL_Y1 + 1, TUBE_ID))         # front end closed
    t = t.cut(cylz(0, OUTLET_Y, SPOUT_Z0 - 1, AXIS_Z, OUTLET_D))         # outlet
    t = t.cut(bx(-SLOT_IN[0] / 2 - NECK_WALL - 0.2, SLOT_IN[0] / 2 + NECK_WALL + 0.2,
                 INLET_Y - SLOT_IN[1] / 2 - NECK_WALL - 0.2, INLET_Y + SLOT_IN[1] / 2 + NECK_WALL + 0.2,
                 AXIS_Z, AXIS_Z + 30))                                   # inlet for the neck
    for dx in (-1, 1):
        for dz in (-1, 1):
            t = t.cut(cyly(dx * FL_HOLE, AXIS_Z + dz * FL_HOLE, FL_Y0 - 1, FL_Y1 + 1, M3_CLR))
            # pockets for the NEMA screw heads (M3 SHCS, D5.5 x 3)
            t = t.cut(cyly(dx * NEMA_HOLE_SP / 2, AXIS_Z + dz * NEMA_HOLE_SP / 2,
                           FL_Y1 - 3.5, FL_Y1 + 1, 6.5))
    return t

# ============================================================== hopper + lid
SLOT_SPEC_IN = (-SLOT_IN[0] / 2, SLOT_IN[0] / 2,
                INLET_Y - SLOT_IN[1] / 2, INLET_Y + SLOT_IN[1] / 2, 4.0, 4.0)

def hopper():
    slot_in = oct_pts(*SLOT_SPEC_IN)
    slot_out = oct_inset(SLOT_SPEC_IN, -NECK_WALL)
    plan_in = oct_inset(PLAN_SPEC, HW_T)
    outer = prism(PLAN, HZ0, HZ0 + HH)
    outer = outer.faces("<Z").edges().chamfer(ACC).faces(">Z").edges().chamfer(1.0)
    h = outer.cut(prism(plan_in, HZ0 + FH, HZ0 + HH + 1))               # bin
    void = prism(plan_in, HZ0 - 1, HZ0 + FH - 0.01).cut(loft(slot_out, HZ0, PLAN, HZ0 + FH))
    h = h.cut(void)                                                      # open underneath
    h = h.cut(loft(slot_in, HZ0 - 0.01, plan_in, HZ0 + FH + 0.01))       # funnel
    neck = prism(slot_out, NECK_Z0, HZ0 + 1).cut(prism(slot_in, NECK_Z0 - 1, HZ0 + 2))
    neck = neck.faces("<Z").edges().chamfer(0.8)
    h = h.union(neck)
    return h.cut(prism(slot_in, NECK_Z0 - 1, HZ0 + 3))

def hopper_lid():
    z = HZ0 + HH
    lid = prism(PLAN, z, z + 3).faces(">Z").edges().chamfer(ACC)
    lip = prism(oct_inset(PLAN_SPEC, HW_T + 0.4), z - 5, z + 0.01)
    lip = lip.cut(prism(oct_inset(PLAN_SPEC, HW_T + 2.4), z - 6, z + 1))
    lid = lid.union(lip)
    handle = bx(-30, 30, 93, 107, z + 3 - 0.01, z + 12).edges(">Z").chamfer(4.5)
    return lid.union(handle)


# ============================================================== electronics bay lid
def electronics_lid():
    g = 0.25
    yb, xh = CY1 - T - g, HW - T - g
    cb = 12.0                                  # clears the back-corner chamfer
    pts = [(-xh, BAY_Y0 + g), (xh, BAY_Y0 + g), (xh, yb - cb), (xh - cb, yb), (-xh + cb, yb), (-xh, yb - cb)]
    lid = prism(pts, BAY_Z1, BAY_Z1 + 2.5).faces(">Z").edges().chamfer(0.8)
    for xs, y in ((-1, BAY_Y0 + 10), (-1, 178), (1, GX_Y + 19), (1, 178)):
        xc = xs * (HW - T - 4)
        lid = lid.cut(cylz(xc, y, BAY_Z1 - 1, BAY_Z1 + 3, M3_CLR))
        lid = lid.cut(cq.Workplane().add(cq.Solid.makeCone(
            3.3, 1.7, 1.6, cq.Vector(xc, y, BAY_Z1 + 2.51), cq.Vector(0, 0, -1))))
    return lid

# ============================================================== motor cover
MC_HALF, MC_Y1 = 35.0, 252.0

def motor_cover():
    def sq(h, c):
        return oct_pts(-h, h, -h, h, c, c)
    out = (cq.Workplane("XZ").center(0, AXIS_Z).polyline(sq(MC_HALF, 8)).close()
           .extrude(-(MC_Y1 - CY1)).translate((0, CY1, 0)))
    out = out.faces(">Y").edges().chamfer(2.0)
    inn = (cq.Workplane("XZ").center(0, AXIS_Z).polyline(oct_inset((-MC_HALF, MC_HALF, -MC_HALF, MC_HALF, 8, 8), 3)).close()
           .extrude(-(MC_Y1 - 3 - CY1 + 1)).translate((0, CY1 - 1, 0)))
    c = out.cut(inn)
    for s in (-1, 1):
        tab = bx(min(s * (MC_HALF - 1), s * 50), max(s * (MC_HALF - 1), s * 50), CY1, CY1 + 4,
                 AXIS_Z - 9, AXIS_Z + 9).edges("|Y").chamfer(3)
        c = c.union(tab.cut(cyly(s * 43, AXIS_Z, CY1 - 1, CY1 + 5, M3_CLR)))
    # cable duct: the motor wires run down the back wall into the electronics bay
    ztop = AXIS_Z - MC_HALF + 4
    duct = bx(-DUCT_HALF, DUCT_HALF, CY1, DUCT_Y1, DUCT_Z0, ztop)
    duct = duct.edges("|Z and >Y").chamfer(2.5).faces("<Z").edges(">Y").chamfer(2.5)
    c = c.union(duct)
    c = c.cut(bx(-7, 7, CY1 - 1, DUCT_Y1 - 3, DUCT_Z0 + 3, ztop - 0.5))
    for s_ in (-1, 1):
        tab = bx(min(s_ * (DUCT_HALF - 1), s_ * 21), max(s_ * (DUCT_HALF - 1), s_ * 21), CY1, CY1 + 4,
                 DUCT_Z0 + 2, DUCT_Z0 + 16).edges("|Y").chamfer(2.5)
        c = c.union(tab.cut(cyly(s_ * 15, DUCT_Z0 + 9, CY1 - 1, CY1 + 5, M3_CLR)))
    for k in range(-2, 3):                                   # vents in the back face
        c = c.cut(bx(-15, 15, MC_Y1 - 4, MC_Y1 + 1, AXIS_Z + k * 9 - 1.5, AXIS_Z + k * 9 + 1.5))
    return c

# ============================================================== auger screw
AUG_Y0, AUG_Y1 = TUBE_Y0 + 4.0, FL_Y1 - 2.0      # 74 .. 195

def auger_screw(pitch=32.0, r_core=6.0, r_out=19.5, blade_t=2.5):
    length = AUG_Y1 - AUG_Y0
    core = cq.Workplane("XY").circle(r_core + 0.5).extrude(length)
    helix = cq.Wire.makeHelix(pitch, length - blade_t, r_core)
    prof = (cq.Workplane("XZ").center((r_core + r_out) / 2, blade_t / 2)
            .rect(r_out - r_core, blade_t))
    blade = prof.sweep(cq.Workplane(obj=helix), isFrenet=True)
    screw = core.union(blade).intersect(cylz(0, 0, -1, length + 1, 2 * r_out))
    # D-bore for the 5 mm shaft (shaft enters from the motor end, z = length)
    bore_d = 5.15
    engage = (CY1 - NEMA_SHAFT_OUT)                        # shaft tip in Y (174)
    depth = AUG_Y1 - engage + 2.0
    bore = cylz(0, 0, length - depth, length + 1, bore_d).intersect(
        bx(-3, 2.05, -3, 3, length - depth - 1, length + 2))
    screw = screw.cut(bore)
    # Z -> +Y : the bored motor end (z=length) ends up at AUG_Y1, next to the motor
    return screw.rotate((0, 0, 0), (1, 0, 0), -90).translate((0, AUG_Y0, AXIS_Z))

# ============================================================== weighing platform
def platform_base():
    pl = oct_pts(*P_SPEC)
    b = prism(pl, 0, PB_T).faces(">Z").edges().chamfer(ACC).faces("<Z").edges().chamfer(0.6)
    blk = bx(12, 43, PC_Y - 10, PC_Y + 10, PB_T - 0.01, C10_Z).edges(">Z").chamfer(1.0)
    b = b.union(blk)
    for x in C10_HOLES_FIX:                               # M5 from below, counterbored
        b = b.cut(cylz(x, PC_Y, -1, C10_Z + 1, M5_CLR)).cut(cylz(x, PC_Y, -1, 4.0, 10.0))
    for x in (-80, 80):                                   # overload stops
        for y in (P_SPEC[2] + 18, P_SPEC[3] - 18):
            post = cylz(x, y, PB_T - 0.01, PTOP_Z0 - OVERLOAD_GAP, 10).faces(">Z").chamfer(0.8)
            b = b.union(post)
    for s in (-1, 1):                                     # lugs that bolt to the porch
        lug = bx(s * 50 - 10, s * 50 + 10, P_SPEC[3] - 0.01, PORCH_Y0, 0, 28).edges("|Y").chamfer(3)
        lug = lug.cut(cyly(s * 50, 20, P_SPEC[3] - 1, PORCH_Y0 + 1, M3_CLR))
        b = b.union(lug)
    return b

def platform_spacer():
    s_ = bx(-43, -12, PC_Y - 10, PC_Y + 10, C10_Z + C10, PTOP_Z0).edges("|Z").chamfer(1.0)
    for x in C10_HOLES_FREE:
        s_ = s_.cut(cylz(x, PC_Y, C10_Z, PTOP_Z0 + 1, M4_CLR))
    return s_

def platform_top():
    pl = oct_pts(*P_SPEC)
    z1 = PTOP_Z0 + PTOP_T
    t = prism(pl, PTOP_Z0, z1).faces(">Z").edges().chamfer(2.0).faces("<Z").edges().chamfer(0.6)
    t = t.cut(prism(oct_inset(P_SPEC, 12), z1 - 1.0, z1 + 1))          # 1 mm rubber-mat recess
    for x in C10_HOLES_FREE:
        t = t.cut(csk_down(x, PC_Y, z1 - 1.0, M4_CLR, 8.6, 10))
    return t

# ============================================================== bowl scale
def bowl_spacer():
    z0 = C1_Z + C1_H
    s_ = bx(-43, -12, BOWL_Y - 10, BOWL_Y + 10, z0, z0 + SPC_H).edges("|Z").chamfer(1.0)
    for x in C1_HOLES_FREE:
        s_ = s_.cut(cylz(x, BOWL_Y, z0 - 1, z0 + SPC_H + 1, M4_CLR))
    return s_

def bowl_plate():
    """Flat plate on the 1 kg cell + a seat tilted BOWL_TILT toward the cat."""
    z0 = BOWL_Z0 - PLT_T
    p = cylz(0, BOWL_Y, z0, BOWL_Z0, 2 * PLATE_R).faces(">Z").chamfer(1.5)
    skirt = cylz(0, BOWL_Y, PORCH_Z1 - PORCH_T - 1, z0 + 0.01, 2 * PLATE_R).cut(
        cylz(0, BOWL_Y, PORCH_Z1 - PORCH_T - 2, z0 + 1, 2 * PLATE_R - 4))
    p = p.union(skirt)
    ring_id = 2 * (BOWL_BASE_R + (BOWL_TOP_R - BOWL_BASE_R) * 4 / BOWL_H + 0.3)   # clears the flared wall
    seat = cylz(0, 0, -60, 0, 2 * SEAT_R).faces(">Z").chamfer(1.0)
    ring = cylz(0, 0, -0.01, 4, ring_id + 8).faces(">Z").chamfer(1.0)
    ring = ring.cut(cylz(0, 0, -1, 5, ring_id))
    seat = (seat.union(ring).rotate((0, 0, 0), (1, 0, 0), BOWL_TILT).translate(BOWL_SEAT))
    seat = seat.cut(bx(-100, 100, BOWL_Y - 100, BOWL_Y + 100, z0 - 100, z0))
    p = p.union(seat)
    for x in C1_HOLES_FREE:                 # M4 x16, head drops into a D9 well under the bowl
        p = p.cut(cylz(x, BOWL_Y, z0 - 1, z0 + 1, M4_CLR)).cut(cylz(x, BOWL_Y, z0 + PLT_T, z0 + 80, 9.0))
        p = p.cut(cylz(x, BOWL_Y, z0 - 1, z0 + PLT_T + 0.01, M4_CLR))
    return p

# ============================================================== reference parts
def _step(name):
    return cq.importers.importStep(os.path.join(COMP, name))

def ref_parts():
    r = {}
    # --- NEMA 17 (vendor STEP). Dropped: GT2 pulley + set screw (14/15) and the
    #     front bolt stubs (6-9) - the real M3 screws come through the wall from inside.
    m = _step("nema17_stepper.step").solids().vals()
    motor = cq.Workplane("XY").add(cq.Compound.makeCompound([s for i, s in enumerate(m) if i not in (6, 7, 8, 9, 14, 15)]))
    motor = (motor.translate((12.03, -5.54, -40.80))            # axis at origin, face at z=0
             .rotate((0, 0, 0), (1, 0, 0), 90)                 # shaft +Z -> -Y
             .translate((0, CY1, AXIS_Z)))
    r["ref_nema17_stepper"] = motor
    # --- 10 kg cell: STEP X=long, Y=vertical, Z=lateral -> rotate Y up
    c10 = (_step("loadcell_10kg.step").rotate((0, 0, 0), (1, 0, 0), 90)
           .translate((0, PC_Y, C10_Z + C10 / 2)))
    r["ref_loadcell_10kg"] = c10
    # --- 1 kg cell: STEP already Z-up; bar centre (0.36, 6.52)
    c1 = _step("loadcell_1kg.step").translate((-0.36, BOWL_Y - 6.52, C1_Z))
    r["ref_loadcell_1kg"] = c1
    # --- GX16-5 panel socket in the right wall; nut moved behind a 3 mm wall
    g = _step("gx16_5pin_socket.step").solids().vals()
    nut_shift = -(T - 0.6)          # nut 14.2..17.0 -> against the inner wall face
    parts = [s.translate(cq.Vector(0, nut_shift, 0)) if i == 8 else s for i, s in enumerate(g)]
    gx = (cq.Workplane("XY").add(cq.Compound.makeCompound(parts))
          .rotate((0, 0, 0), (0, 0, 1), -90)                   # local +Y -> +X (outwards)
          .translate((HW - 17.6, GX_Y, GX_Z)))
    r["ref_gx16_socket"] = gx
    # --- electronics (envelopes, VERIFY against your boards)
    for n, (cx, cy, sx, sy, hz) in BOARDS.items():
        r["ref_" + n] = bx(cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, BOARD_Z, BOARD_Z + hz)
    r["ref_dc_jack"] = cyly(DC_X, PWR_Z, CY1 - 17, CY1 + 2, 10.8).union(
        cyly(DC_X, PWR_Z, CY1 - T - 2.5, CY1 - T, 14.0))
    r["ref_rocker_switch"] = bx(SW_X - 6.3, SW_X + 6.3, CY1 - 19, CY1, PWR_Z - 9.4, PWR_Z + 9.4).union(
        bx(SW_X - 7.5, SW_X + 7.5, CY1, CY1 + 2.5, PWR_Z - 10.5, PWR_Z + 10.5))
    # VL53L0X: STEP +Z (chip side) -> -Y (looking at the cat), STEP Y -> up
    r["ref_vl53l0x"] = (_step("vl53l0x_tof.step").rotate((0, 0, 0), (1, 0, 0), 90)
                        .translate((TOF_X, TOF_PCB_Y, TOF_Z)))
    # RDM6300 reader: STEP already Z-up, long axis along Y
    r["ref_rdm6300_board"] = _step("rdm6300.step").translate((RDM_C[0], RDM_C[1], RDM_Z0 + RDM_PCB[2]))
    r["ref_oled_ssd1306"] = bx(OLED_X - 13.65, OLED_X + 13.65, PT - 1.7, PT - 0.1, OLED_Z - 13.9, OLED_Z + 13.9)
    zc = PORCH_Z1 - PORCH_T
    r["ref_rfid_ring_coil"] = cylz(0, BOWL_Y, zc + 0.2, zc + COIL_D - 0.2, 2 * COIL_R1 - 0.6).cut(
        cylz(0, BOWL_Y, zc, zc + COIL_D, 2 * COIL_R0 + 0.6))
    # --- steel bowl (100 base, 140 rim, 30 deep), outside on the porch
    o = cq.Solid.makeCone(BOWL_BASE_R, BOWL_TOP_R, BOWL_H, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))
    i = cq.Solid.makeCone(BOWL_BASE_R - 1.5, BOWL_TOP_R - 1.5, BOWL_H, cq.Vector(0, 0, 1.5), cq.Vector(0, 0, 1))
    r["ref_bowl"] = (cq.Workplane("XY").add(o).cut(cq.Workplane("XY").add(i))
                     .rotate((0, 0, 0), (1, 0, 0), BOWL_TILT).translate(BOWL_SEAT))
    return r

# ============================================================== build + export
PRINT = {
    "cabinet_body": cabinet_body, "front_panel": front_panel, "roof": roof,
    "auger_tube": auger_tube, "auger_screw": auger_screw,
    "hopper": hopper, "hopper_lid": hopper_lid, "motor_cover": motor_cover,
    "electronics_lid": electronics_lid,
    "platform_base": platform_base, "platform_spacer": platform_spacer,
    "platform_top": platform_top, "chute": chute, "porch_base": porch_base, "porch_top": porch_top,
    "bowl_spacer": bowl_spacer, "bowl_plate": bowl_plate,
}

COLORS = {   # warm white shell, terracotta face, slate-blue food path, sage scales
    "cabinet_body": (0.92, 0.90, 0.86), "front_panel": (0.85, 0.45, 0.28),
    "roof": (0.30, 0.33, 0.38), "auger_tube": (0.42, 0.55, 0.72),
    "auger_screw": (0.25, 0.38, 0.60), "chute": (0.42, 0.55, 0.72),
    "hopper": (0.92, 0.90, 0.86), "hopper_lid": (0.30, 0.33, 0.38),
    "motor_cover": (0.30, 0.33, 0.38), "electronics_lid": (0.36, 0.40, 0.46), "platform_base": (0.30, 0.33, 0.38),
    "platform_spacer": (0.90, 0.75, 0.25), "platform_top": (0.47, 0.62, 0.50),
    "porch_base": (0.30, 0.33, 0.38), "porch_top": (0.85, 0.45, 0.28), "bowl_spacer": (0.90, 0.75, 0.25),
    "bowl_plate": (0.47, 0.62, 0.50),
}
REF_COLORS = {"ref_bowl": (0.78, 0.80, 0.82), "ref_rfid_ring_coil": (0.78, 0.45, 0.15), "ref_loadcell_10kg": (0.75, 0.76, 0.78),
              "ref_loadcell_1kg": (0.75, 0.76, 0.78), "ref_gx16_socket": (0.70, 0.70, 0.72)}
REF_COLOR = (0.12, 0.13, 0.15)

def export_stl(shape, path):
    cq.exporters.export(shape, path, tolerance=0.1, angularTolerance=0.15)

def solid_of(wp):
    vals = wp.vals()
    return vals[0] if len(vals) == 1 else cq.Compound.makeCompound(vals)

def clash_report(shapes, path):
    names = list(shapes)
    bbs = {n: solid_of(shapes[n]).BoundingBox() for n in names}
    lines, n_hit = [], 0
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            A, B = bbs[a], bbs[b]
            if (A.xmax < B.xmin or B.xmax < A.xmin or A.ymax < B.ymin or B.ymax < A.ymin
                    or A.zmax < B.zmin or B.zmax < A.zmin):
                continue
            try:
                v = solid_of(shapes[a]).intersect(solid_of(shapes[b])).Volume()
            except Exception as exc:
                lines.append(f"  ??  {a} x {b}: {exc}")
                continue
            if v > 0.5:
                n_hit += 1
                lines.append(f"  CLASH {a:24s} x {b:24s} {v:9.1f} mm3")
    head = f"Interference check, {len(names)} parts: {n_hit} clash(es) > 0.5 mm3\n"
    with open(path, "w") as f:
        f.write(head + "\n".join(lines) + "\n")
    print(head + "\n".join(lines))

def main():
    parts = {}
    for name, fn in PRINT.items():
        print("building", name)
        parts[name] = fn()
        export_stl(parts[name], os.path.join(OUT, "stl", name + ".stl"))
    refs = ref_parts()
    for name, shp in refs.items():
        export_stl(shp, os.path.join(OUT, "reference", name + ".stl"))

    assy = cq.Assembly(name="smart_cat_feeder")
    for name, shp in {**parts, **refs}.items():
        col = COLORS.get(name) or REF_COLORS.get(name, REF_COLOR)
        assy.add(shp, name=name, color=cq.Color(*col))
    assy.save(os.path.join(OUT, "cat_feeder_assembly.step"))

    print("\nPart sizes (mm):")
    for name, shp in parts.items():
        bb = solid_of(shp).BoundingBox()
        print(f"  {name:18s} {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:6.1f}")

    clash_report({**parts, **refs}, os.path.join(OUT, "clash_report.txt"))
    render(list(PRINT), list(refs))

def render(print_names, ref_names):
    import numpy as np
    import trimesh
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    meshes = [(trimesh.load(os.path.join(OUT, "stl", n + ".stl")), COLORS[n]) for n in print_names]
    meshes += [(trimesh.load(os.path.join(OUT, "reference", n + ".stl")),
                REF_COLORS.get(n, REF_COLOR)) for n in ref_names]
    allm = trimesh.util.concatenate([m for m, _ in meshes])
    allm.export(os.path.join(OUT, "cat_feeder_all.stl"))
    lo, hi = allm.bounds
    ctr, rad = (lo + hi) / 2, (hi - lo).max() / 2

    tris = np.concatenate([m.triangles for m, _ in meshes])
    nrm = np.concatenate([m.face_normals for m, _ in meshes])
    base = np.concatenate([np.tile(c, (len(m.faces), 1)) for m, c in meshes])
    views = [("Isometric", 24, -58), ("Front (cat side)", 4, -90),
             ("Side", 4, 0), ("Rear isometric", 24, 125)]
    fig = plt.figure(figsize=(16, 13), facecolor="white")
    for k, (title, elev, azim) in enumerate(views):
        e, a = math.radians(elev), math.radians(azim)
        eye = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
        light = eye + np.array([0.25, -0.35, 0.6]); light /= np.linalg.norm(light)
        shade = np.clip(nrm @ light, 0, 1) * 0.6 + 0.4
        cols = np.c_[base * shade[:, None], np.ones(len(shade))]
        vis = (nrm @ eye) > -0.05                                  # back-face cull
        ax = fig.add_subplot(2, 2, k + 1, projection="3d")
        ax.add_collection3d(Poly3DCollection(tris[vis], facecolors=cols[vis],
                                             edgecolors="none", linewidths=0))
        ax.set_xlim(ctr[0] - rad, ctr[0] + rad); ax.set_ylim(ctr[1] - rad, ctr[1] + rad)
        ax.set_zlim(ctr[2] - rad, ctr[2] + rad); ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=elev, azim=azim); ax.set_title(title, fontsize=14); ax.set_axis_off()
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "preview.png"), dpi=110)
    print("preview.png written")

if __name__ == "__main__":
    main()
