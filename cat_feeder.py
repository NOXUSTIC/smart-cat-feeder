"""
Smart Cat Feeding Station - parametric 3D model (CadQuery)  v8 (Bambu Lab P2S)
==============================================================================
Run:   F:\\SmartCatFeeder\\.venv\\Scripts\\python.exe cat_feeder.py
       (pip install cadquery trimesh matplotlib numpy)

v8 print rules (checked at the end of every build):
  * every printed body fits a 200 x 200 x 200 mm box (BED), so it prints on the P2S bed
    with room to spare.  The cat window (150 x 175) is unchanged.
  * every wall / plate is at most 2.5 mm (WALL).  Load-carrying plates are a 2.5 mm skin
    with 2.5 mm ribs.  Blocks, bosses, posts and spacers are not walls.
  * M3 holes are 3.4 mm (M3_HOLE) for clearance.  Holes a screw threads into are 2.6 mm
    pilots (M3_PILOT).
  * Bodies over 200 mm are split: cabinet (Z 130), front panel (Z 150), platform top and base
    (two halves each, bolted flanges).  The hopper neck moved into a riser on the auger
    tube.  The motor-wire duct is its own part.
  * NFC: a PN532 module (13.56 MHz, built-in antenna) lies flat under the front of the bowl shelf,
    antenna up, right below the cat's neck. Printed holder ring + 2 corner clips, 2x M3 x 16 into
    bosses on top of the shelf.
  * Space for new parts: vertical M3 rails (10 mm pitch) on both inner side walls behind
    the bowl, plus an expansion plate with a 10 mm M3 grid.  A knock-out for a second
    GX16 socket is on the left wall of the electronics bay.

Outputs (./output):
  stl/<part>.stl              printable parts (FDM, PETG recommended)
  reference/<part>.stl        purchased parts, fit-check only (NOT printed)
  cat_feeder_assembly.step    full coloured assembly incl. the real vendor STEP models
  cat_feeder_all.stl          everything merged, quick look
  preview.png                 4-view render
  clash_report.txt            pairwise interference check of every part
  print_check.txt             size of every printed part vs the 200 mm box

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
  PN532_NFC_Assembly.STEP  PN532 NFC module V3: 42.7 x 40.4 x 2.1 board, mode switch 4.5 mm tall on the
                        parts side, pin headers on the other side.

Style: one bevel language everywhere - 45 deg chamfered plan, accent chamfers at every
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

def xz_prism(prof, y0, y1):
    """Profile in the XZ plane, extruded from y0 to y1."""
    return cq.Workplane("XZ").polyline(prof).close().extrude(-(y1 - y0)).translate((0, y0, 0))

def csk_down(x, y, z_top, d_hole, d_head, depth):
    """Countersunk (90 deg) hole going down from z_top."""
    h = (d_head - d_hole) / 2
    cone = cq.Solid.makeCone(d_head / 2, d_hole / 2, h,
                             cq.Vector(x, y, z_top + 0.01), cq.Vector(0, 0, -1))
    return cq.Workplane("XY").add(cone).union(cylz(x, y, z_top - depth, z_top + 1, d_hole))

def csk_cone(x, y, z, direction):
    """M3 countersink cone (90 deg) opening against `direction`."""
    h = (M3_HEAD - M3_HOLE) / 2
    return cq.Workplane().add(cq.Solid.makeCone(M3_HEAD / 2, M3_HOLE / 2, h,
                                                cq.Vector(x, y, z), cq.Vector(*direction)))

def chamfer_in_box(wp, p0, p1, c):
    """Chamfer the edges whose centre lies inside the box p0..p1."""
    return wp.edges(BoxSelector(p0, p1)).chamfer(c)

def zcut(wp, z0, z1):
    return wp.intersect(bx(-400, 400, -400, 400, z0, z1))

def ycut(wp, y0, y1):
    return wp.intersect(bx(-400, 400, y0, y1, -400, 400))

# ============================================================== parameters
BED = 200.0                    # every printed body fits BED x BED x BED
WALL = 2.5                     # maximum wall / plate thickness

HW = 100.0                     # half width
T = WALL                       # cabinet wall
PT = WALL                      # front panel thickness
CY0, CY1 = PT, 200.0           # cabinet front (behind panel) / back
H = 265.0                      # cabinet height (sensor strip above the tall window)
CF, CB = 17.0, 12.0            # plan chamfers (front measured at Y=0, back)
PLAN_SPEC = (-HW, HW, 0.0, CY1, CF, CB)
PLAN = oct_pts(*PLAN_SPEC)
ACC = 1.5                      # accent chamfer at every joint
ROOF_T = WALL
ROOF_Z0, ROOF_Z1 = H, H + ROOF_T

# print splits (each piece <= BED)
Z_SPLIT = 130.0                # cabinet: lower 0..130, upper 130..265
P_SPLIT = 150.0                # front panel: lower 0..150, upper 150..265 (bridges the cabinet joint)

# fasteners
M3_HOLE, M3_PILOT, M3_HEAD = 3.4, 2.6, 6.6   # 3.4 clearance: printed holes come out ~0.2 small
M3_CLR = M3_HOLE
M2_PILOT, M4_CLR, M5_CLR = 1.8, 4.5, 5.5

# cat opening (front panel) - unchanged
OPEN_W, OPEN_H, OPEN_ZC, OPEN_R = 150.0, 175.0, 147.5, 22.0     # Z 60..235: head 91x61x44 + ears, checked with cat_fit.py
# sensors on the front panel
TOF_X, TOF_Z = 0.0, 250.0                        # centred above the window
OLED_X, OLED_Z = 45.0, 250.0
OLED_STANDOFF = 1.7                              # display glass sits between the panel and the PCB
NFC_C = (0.0, 30.5)                              # PN532 centre (x, y), under the front of the bowl shelf
NFC_PCB = (43.0, 40.6, 2.1)                      # PN532 NFC module V3 (PN532_NFC_Assembly.STEP): 42.7 x 40.4 x 2.1
NFC_PAD = 5.0                                    # corner pads: room for the parts side (mode switch 4.5 tall) under the shelf
NFC_FRAME_W, NFC_GAP = 1.2, 0.4                  # holder ring wall / clearance
NFC_CLIPS = ((1, 1), (-1, -1))                   # corner clips (x side, y side): M3 x 16 up into the shelf bosses

# NEMA 17 (from nema17_stepper.step)
NEMA_FACE, NEMA_BODY = 42.3, 44.0
NEMA_PILOT_D, NEMA_SHAFT_OUT = 22.0, 26.0
NEMA_HOLE_SP = 31.0

# auger / tube  (ID 42 for 8-12 mm kibble: 1.5 mm blade clearance)
AXIS_Z = 204.0
TUBE_ID = 42.0
TUBE_OD = TUBE_ID + 2 * WALL    # 47
TUBE_Y0 = 100.0                 # closed front end (wall 100..102.5)
FL_Y0, FL_Y1 = 192.0, CY1 - T   # rear flange, clamps to the back wall
FL_HALF, FL_HOLE = 32.0, 26.0   # flange 64 sq, M3 at +-26
OUTLET_Y = 125.0                # drops on the high back side of the tilted bowl
OUTLET_D = 32.0
SPOUT_OD, SPOUT_Z0 = OUTLET_D + 2 * WALL, 166.0   # spout = chute, ends above the rim
INLET_Y = 168.0
SLOT_IN = (28.0, 40.0)          # hopper outlet (inner X x Y)
NECK_WALL = WALL
NECK_Z0 = H                     # hopper neck = roof thickness; the tube riser comes up to H

# food container. "box": a bought PP food box (1 L) stands on the roof, its floor screwed to it (4x M3), and
# drains through a hole in its floor straight into the auger-tube riser. "printed": the printed hopper + lid.
HOPPER = "box"
BOX_BOT, BOX_TOP, BOX_H = (147.0, 95.0), (175.0, 120.0), 70.0   # measured: floor, rim (lid), height incl. lid
BOX_HOLE_END = 25.0             # hole edge to the box's back end (as marked on the box)
BOX_WALL = 1.0
BOX_Y1 = INLET_Y + SLOT_IN[1] / 2 + NECK_WALL + BOX_HOLE_END    # back end of the box floor (215.5)
BOX_Y0 = BOX_Y1 - BOX_BOT[0]
BOX_SCREWS = [(sx * 28.0, y) for sx in (-1, 1) for y in (BOX_Y0 + 20.0, 180.0)]   # M3 x 10 + washer + nut

# hopper
HZ0 = ROOF_Z1
HH = 150.0                      # hopper body; + 2.5 neck = 152.5 tall, about 2.8 L
FH = 125.0                      # funnel height -> front wall 41 deg, sides/back steeper
HW_T = WALL                     # hopper wall

# bowl scale (1 kg cell)
BOWL_Y = 84.0
SH_Z = 56.0                     # shelf underside (on rails)
SH_T, BLK_H, SPC_H, PLT_T = WALL, 9.5, 6.0, 4.0  # bowl plate is a 4 mm plate under a bowl seat, not a wall
C1_H = 12.6
C1_HOLES_FIX = (20.34, 35.34)
C1_HOLES_FREE = (-35.66, -20.66)
C1_Z = SH_Z + SH_T + BLK_H                       # 68.0  cell bottom
BOWL_Z0 = C1_Z + C1_H + SPC_H + PLT_T            # 90.6  bowl sits here
BOWL_BASE_R, BOWL_TOP_R, BOWL_H = 50.0, 70.0, 30.0   # 140 rim, 100 base, 30 deep
BOWL_TILT = 15.0                # deg, front low: kibble rolls to the cat
SEAT_R = 57.0
SEAT_H = SEAT_R * math.tan(math.radians(BOWL_TILT)) + 2.0
BOWL_SEAT = (0.0, BOWL_Y, BOWL_Z0 + SEAT_H)   # bowl base centre
SHELF_RIB_H = 6.0

# platform (10 kg cell)
P_SPEC = (-HW, HW, -348.0, -8.0, 20.0, 20.0)    # 340 deep: eating cat keeps all four paws on (cat_fit.py)
PC_Y = (P_SPEC[2] + P_SPEC[3]) / 2               # -178
C10 = 12.7
C10_HOLES_FIX = (20.0, 35.0)                     # M5, cable end
C10_HOLES_FREE = (-35.0, -20.0)                  # M4
PB_T, PFB_H, PSP_H, PTOP_T = WALL, 12.5, 10.5, WALL
C10_Z = PB_T + PFB_H                             # 15
PTOP_Z0 = C10_Z + C10 + PSP_H                    # 38.2 (walking surface stays at 40.7)
OVERLOAD_GAP = 1.0                               # old fixed-post gap (legacy v7 laser / hardboard tools)
# adjustable corner stops: M3 x 12 socket cap self-tapped into the post, head = stop, gap set to 0.5 mm
# from above with a 2.5 mm hex key through a 3 mm hole in the top (1 turn of M3 = 0.5 mm)
STOP_POST_TOP = PTOP_Z0 - 6.2                    # 32.0: post 6 mm shorter than the old fixed stop
STOP_PILOT_DEPTH = 12.0
STOP_KEY_HOLE = 3.0
PTOP_RIB_H, PTOP_FLANGE_H = 10.0, 20.0
PBASE_SKIRT_H, PBASE_FLANGE_H = 8.0, 12.0
PTOP_SPLIT = PC_Y + 25.0                         # -153: far half 195, near half 145 deep
PBASE_SPLIT = PC_Y - 17.0                        # -195: far half 153, near half 195 deep (incl. lugs)
P_FLANGE_X = (-75.0, -30.0, 30.0, 75.0)          # M3 bolts + nuts through the split flanges

# GX16 platform-cable socket on the right side wall
GX_Y, GX_Z, GX_HOLE = 134.0, 25.0, 16.2      # inside the bay
KO_Y, KO_Z = 134.0, 18.0                     # knock-out for a 2nd GX16 on the left wall

# electronics bay (sealed from food dust): partition + lid, under the bowl shelf
BAY_Y0 = 60.0                   # partition Y 60..62.4: bay is 195 x 135 for the Arduino Mega + controller PCB
BAY_Z1 = 38.0                   # lid sits on top of this
BOARD_Z = T + 6                 # top of the standoffs
# small boards on 4 corner standoffs. name: (centre x, centre y, size x, size y, height) - VERIFY vs your boards
BOARDS = {
    "hx711_platform":   (67.5, 141.0, 21.0, 34.0, 4.0),     # turned 90 deg, beside the GX16 platform-cable socket
    "hx711_bowl":       (74.0, 170.5, 34.0, 21.0, 4.0),     # in front of the 12 V jack and the rocker switch
}
# 3 x MP1584EN fixed 5 V buck (22.2 x 17, no holes): foam tape on the floor, right of the Mega.
# #1 -> PCB J9 (ESP32), #2 -> Mega 5V/GND pins, #3 -> PCB J3 (devices). name: (centre x, centre y, size x, size y, height)
PADS = {f"mp1584_{i + 1}": (71.1, 74.5 + 20.0 * i, 22.2, 17.0, 5.5) for i in range(3)}
# Arduino Mega 2560 R3 (master): 101.6 x 53.34, M3 holes from the official drawing. Local origin = the corner at
# the USB/power-jack end on the power-header edge; local +x runs to the far end, +y to the digital-header edge.
MEGA_O = (-90.0, BAY_Y0 + 4.4)           # USB-B end at the LEFT wall (slot for programming)
MEGA_PCB = (101.6, 53.34, 1.6)
MEGA_HOLES = ((13.97, 2.54), (15.24, 50.8), (66.04, 7.62), (66.04, 35.56), (90.17, 50.8), (96.52, 2.54))
MEGA_USB = (-6.35, 9.9, 32.4, 44.4, 10.9)       # USB-B socket: local x0, x1, y0, y1, height (VERIFY)
MEGA_JACK = (-1.8, 12.5, 3.3, 12.3, 11.0)        # DC jack (unused: the Mega is fed 5 V from MP1584 #2)
MEGA_USB_Y = MEGA_O[1] + (MEGA_USB[2] + MEGA_USB[3]) / 2
MEGA_USB_Z = BOARD_Z + MEGA_PCB[2] + MEGA_USB[4] / 2
# Controller PCB (output/pcb_v9, KiCad, rev D): 153 x 56 x 1.6, ESP32 DevKit V1 + A4988 in female headers, all screw
# terminals and signal headers. It sits behind the Mega on 4 printed M3 standoffs (same height as the Mega's).
# Board coords (u right, v down from the power-terminal edge) -> world: x = CTRL_X0 + u, y = CTRL_YT - v.
# The power terminals face the back wall (12 V jack), the signal headers face the Mega, the ESP32 USB the left wall.
CTRL_PCB = (153.0, 56.0, 1.6)
CTRL_X0, CTRL_YT = -96.75, 178.0                # 0.75 mm clear of the left wall and of the HX711 boards
CTRL_HOLES = ((5.75, 3.0), (140.75, 3.0), (5.75, 53.0), (140.75, 53.0))   # same spots as on the 145 x 60 rev C board
CTRL_STEP = "controller_pcb_v9.step"            # kicad-cli pcb export step --user-origin 50x50mm (board corner = 0,0)
SOCKET_H, MODULE_PINS_H = 8.5, 2.5              # female header height, plastic spacer of a module's own pins
MODULE_Z0 = BOARD_Z + CTRL_PCB[2] + SOCKET_H + MODULE_PINS_H     # underside of the ESP32 / A4988 module
ESP_PCB = (28.3, 51.5, 1.6)                     # ESP32 DevKit V1 30-pin, long axis along x, USB end to the left
ESP_C = (CTRL_X0 + 31.53, CTRL_YT - 26.70)      # centre of the two 1.0 in pin rows on the PCB
ESP_Z0 = MODULE_Z0
ESP_ROWS = 25.4                                 # pin-row spacing on the PCB (alt 0.9 in row also drilled)
A4988_C = (CTRL_X0 + 109.64, CTRL_YT - 27.35)   # A4988 carrier 20.3 x 15.2, + heatsink
USB_X, USB_Y = -HW, ESP_C[1]                    # ESP32 micro-USB slot in the LEFT wall (programming)
USB_Z = ESP_Z0 + ESP_PCB[2] + 1.5
DC_X, SW_X, PWR_Z = 75.0, 50.0, 20.0      # 12 V jack (D11) + KCD1 rocker (19 x 13 cut-out)
DUCT_HALF, DUCT_Y1 = 10.0, CY1 + 12.0     # motor cable duct on the outside of the back wall
DUCT_Z0 = 22.0

# VL53L0X (vl53l0x_tof.step, GY-VL53L0XV2): PCB 25.2 x 10.9 x 1.6, 2x D3.1 holes at +-9.7,
# sensor chip 4.4 x 2.4 x 1.0 proud of the front face, centred 1.56 mm above the PCB centre
TOF_PCB = (25.2, 10.9, 1.6)
TOF_CHIP_DX, TOF_CHIP_DZ = -0.05, 1.56
TOF_HOLE_DX = 9.7
TOF_STANDOFF = 1.2                      # PCB on two M3 bosses, chip pokes into the window
TOF_PCB_Y = PT + TOF_STANDOFF           # PCB front face


# expansion rails (space for new parts), both inner side walls, upper cabinet + lower
RAIL_Y = (135.0, 175.0)
RAIL_D, RAIL_W = 8.0, 6.0
RAIL_Z0, RAIL_Z1 = 64.0, 240.0
RAIL_HOLES_Z = [z for z in range(80, 236, 10) if abs(z - Z_SPLIT) > 6]
EXP_PLATE = (128.0, 182.0, 145.0, 225.0)       # y0, y1, z0, z1 (shown on the left upper rails)

# cabinet joint
SPLIT_BOSS_Y = (25.0, 95.0, 150.0)       # side walls
SPLIT_BOSS_X = (-50.0, 50.0)             # back wall
SLEEVE_T, SLEEVE_H, SLEEVE_GAP = 1.6, 5.0, 0.2
PANEL_MID_X = 79.5                       # front-panel screws beside the window, near P_SPLIT
PANEL_MID_Z = (P_SPLIT - 12.0, P_SPLIT + 12.0)

# ============================================================== cabinet body
def wall_boss(xs, y0, y1, z_top, depth=14.0, reach=11.0, hole_z=12.0):
    """Screw boss on a side wall, 45-deg underside (prints without support)."""
    xw = xs * (HW - T + 0.5)
    xi = xs * (HW - T - reach)
    prof = [(xw, z_top), (xi, z_top), (xi, z_top - depth + reach), (xw, z_top - depth - 0.5)]
    b = xz_prism(prof, y0, y1)
    xc = xs * (HW - T - reach / 2)
    return b.cut(cylz(xc, (y0 + y1) / 2, z_top - hole_z, z_top + 1, M3_PILOT)), xc

def wall_pad(xs, y0, y1, z0, z1, reach=11.0):
    """Flat screw pad on a side wall (its underside is the print bed), M3 clearance hole."""
    xw, xi = xs * (HW - T + 0.5), xs * (HW - T - reach)
    b = bx(min(xw, xi), max(xw, xi), y0, y1, z0, z1)
    xc = xs * (HW - T - reach / 2)
    return b.cut(cylz(xc, (y0 + y1) / 2, z0 - 1, z1 + 1, M3_HOLE)), xc

def to_back_wall(wp):
    """A right-side-wall feature (+X wall) moved onto the back wall (+Y)."""
    return wp.rotate((0, 0, 0), (0, 0, 1), 90).translate((0, CY1 - HW, 0))

def split_joint():
    """Bosses that screw the two cabinet halves together (vertical M3 x 16, from above)."""
    j = None
    feats = []
    for s in (-1, 1):
        for y in SPLIT_BOSS_Y:
            feats.append(wall_boss(s, y - 6, y + 6, Z_SPLIT)[0])
            feats.append(wall_pad(s, y - 6, y + 6, Z_SPLIT, Z_SPLIT + 6)[0])
    for x in SPLIT_BOSS_X:                       # back wall: side-wall feature at y=-x, rotated
        feats.append(to_back_wall(wall_boss(1, -x - 6, -x + 6, Z_SPLIT)[0]))
        feats.append(to_back_wall(wall_pad(1, -x - 6, -x + 6, Z_SPLIT, Z_SPLIT + 6)[0]))
    for f in feats:
        j = f if j is None else j.union(f)
    return j

def expansion_rails():
    """Vertical M3 rails (10 mm pitch) on both side walls for new modules."""
    r = None
    for s in (-1, 1):
        xw, xi = s * (HW - T + 0.5), s * (HW - T - RAIL_D)
        for y in RAIL_Y:
            prof = [(xw, RAIL_Z1), (xi, RAIL_Z1), (xi, RAIL_Z0 + RAIL_D), (xw, RAIL_Z0)]
            rail = xz_prism(prof, y - RAIL_W / 2, y + RAIL_W / 2)
            for z in RAIL_HOLES_Z:
                xa, xb = sorted((xi - s * 1.0, s * (HW - 1.0)))
                rail = rail.cut(cylx(y, z, xa, xb, M3_PILOT))
            r = rail if r is None else r.union(rail)
    return r

def joint_sleeve():
    """Alignment sleeve on top of the lower cabinet, slides inside the upper half."""
    zs = Z_SPLIT
    o_up = oct_inset(PLAN_SPEC, T + SLEEVE_GAP)
    inner = oct_inset(PLAN_SPEC, T + SLEEVE_GAP + SLEEVE_T)
    up = prism(o_up, zs - 0.01, zs + SLEEVE_H).cut(prism(inner, zs - 1, zs + SLEEVE_H + 1))
    band = prism(oct_inset(PLAN_SPEC, T - 0.3), zs - 8, zs)
    band = band.cut(loft(oct_inset(PLAN_SPEC, T), zs - 8.01,
                         oct_inset(PLAN_SPEC, T + SLEEVE_GAP + SLEEVE_T), zs - 6)
                    .union(prism(inner, zs - 6, zs + 1)))
    s_ = up.union(band)
    zc0, zc1 = zs - 9, zs + SLEEVE_H + 1
    s_ = s_.cut(bx(-HW - 1, HW + 1, -1, 32, zc0, zc1))                       # open front
    for y in SPLIT_BOSS_Y:
        s_ = s_.cut(bx(-HW - 1, HW + 1, y - 7.5, y + 7.5, zc0, zc1))
    for y in RAIL_Y:
        s_ = s_.cut(bx(-HW - 1, HW + 1, y - RAIL_W / 2 - 1, y + RAIL_W / 2 + 1, zc0, zc1))
    for x in SPLIT_BOSS_X:
        s_ = s_.cut(bx(x - 7.5, x + 7.5, CY1 - 30, CY1 + 1, zc0, zc1))
    return s_

def cabinet_full():
    outer = prism(PLAN, 0, H)
    outer = outer.faces("<Z").edges().chamfer(0.8)          # elephant-foot relief
    outer = outer.faces(">Z").edges().chamfer(ACC)
    body = outer.cut(bx(-HW - 1, HW + 1, -1, CY0, -1, H + 1))   # front panel lives here
    cavity = prism(oct_inset(PLAN_SPEC, T), T, H + 1)
    body = body.cut(cavity)
    inner_solid = prism(oct_inset(PLAN_SPEC, 0.01), 0, H)    # to trim bosses to the skin

    # 45-deg rails for the bowl shelf
    for s in (-1, 1):
        xw, xi = s * (HW - T + 0.5), s * (HW - T - 8.5)
        prof = [(xw, SH_Z), (xi, SH_Z), (xi, SH_Z - 2.5), (xw, SH_Z - 11.5)]
        rail = xz_prism(prof, 20, 165)
        rail = rail.cut(cylz(s * (HW - T - 4), 40, SH_Z - 10, SH_Z + 1, M3_PILOT))
        rail = rail.cut(cylz(s * (HW - T - 4), 150, SH_Z - 10, SH_Z + 1, M3_PILOT))
        body = body.union(rail)

    # roof bosses
    for s in (-1, 1):
        for y in (40.0, 160.0):
            b, _ = wall_boss(s, y - 6, y + 6, H)
            body = body.union(b)

    # front-panel bosses (into the chamfered front corners), M3 pilot along Y
    for s in (-1, 1):
        lo = bx(s * 70 if s > 0 else -HW, HW if s > 0 else -70, CY0, CY0 + 14, T - 0.5, 22.0)
        xa, xb, zc = s * 70, s * HW, H - 13.0
        hi = xz_prism([(xa, zc + 10), (xb, zc + 10), (xb, zc - 40), (xa, zc - 10)], CY0, CY0 + 14)
        xm0 = s * (OPEN_W / 2 + 1.5)                         # mid block stays beside the window
        mid = bx(min(xm0, s * HW), max(xm0, s * HW), CY0, CY0 + 14, Z_SPLIT, P_SPLIT + 22)
        for blk, holes in ((lo, [(s * 76, 15.0)]), (hi, [(s * 76, zc)]),
                           (mid, [(s * PANEL_MID_X, z) for z in PANEL_MID_Z])):
            blk = blk.intersect(inner_solid)
            for hx, hz in holes:
                blk = blk.cut(cyly(hx, hz, CY0 - 1, CY0 + 12, M3_PILOT))
            body = body.union(blk)

    # ---- cabinet joint + expansion rails
    body = body.union(split_joint().intersect(inner_solid))
    body = body.union(expansion_rails())

    # ---- electronics bay: partition (floor notch for the front-panel cables)
    part = bx(-HW + T - 0.5, HW - T + 0.5, BAY_Y0, BAY_Y0 + 2.4, T - 0.5, BAY_Z1)
    part = part.cut(bx(55, 65, BAY_Y0 - 1, BAY_Y0 + 4, T, T + 12))      # front-panel wires
    body = body.union(part)
    # lid ledges with 45-deg undersides (right one starts behind the GX16 nut)
    for xs, y0 in ((-1, BAY_Y0 + 2), (1, GX_Y + 11)):
        xw, xi = xs * (HW - T + 0.5), xs * (HW - T - 8.5)
        prof = [(xw, BAY_Z1), (xi, BAY_Z1), (xi, BAY_Z1 - 1.5), (xw, BAY_Z1 - 10)]
        ledge = xz_prism(prof, y0, 185)
        for y in (y0 + 8, 178):
            ledge = ledge.cut(cylz(xs * (HW - T - 4), y, BAY_Z1 - 12, BAY_Z1 + 1, M3_PILOT))
        body = body.union(ledge)
    # board standoffs: M3 pilot
    for cx, cy, sx, sy, _ in BOARDS.values():
        for dx in (-1, 1):
            for dy in (-1, 1):
                px, py = cx + dx * (sx / 2 - 3), cy + dy * (sy / 2 - 3)
                body = body.union(cylz(px, py, T - 0.5, BOARD_Z, 6)
                                  .cut(cylz(px, py, T + 1, BOARD_Z + 0.5, M3_PILOT)))
    # Arduino Mega standoffs on its own 6 holes
    for hx_, hy_ in MEGA_HOLES:
        px, py = MEGA_O[0] + hx_, MEGA_O[1] + hy_
        body = body.union(cylz(px, py, T - 0.5, BOARD_Z, 6)
                          .cut(cylz(px, py, T + 1, BOARD_Z + 0.5, M3_PILOT)))
    # controller PCB standoffs: 4 x M3 pilot, same height as the Mega's
    for u, v in CTRL_HOLES:
        px, py = CTRL_X0 + u, CTRL_YT - v
        body = body.union(cylz(px, py, T - 0.5, BOARD_Z, 7.0)
                          .cut(cylz(px, py, T + 1, BOARD_Z + 0.5, M3_PILOT)))

    # ---- back wall
    yb0, yb1 = CY1 - T - 1, CY1 + 1
    body = body.cut(cyly(0, AXIS_Z, yb0, yb1, NEMA_PILOT_D + 0.6))
    for dx in (-1, 1):
        for dz in (-1, 1):
            body = body.cut(cyly(dx * NEMA_HOLE_SP / 2, AXIS_Z + dz * NEMA_HOLE_SP / 2, yb0, yb1, M3_HOLE))
            body = body.cut(cyly(dx * FL_HOLE, AXIS_Z + dz * FL_HOLE, yb0, yb1, M3_HOLE))
        body = body.cut(cyly(dx * 43, AXIS_Z, yb0, yb1, M3_HOLE))            # motor-cover tabs
        body = body.cut(cyly(dx * 15, DUCT_Z0 + 9, yb0, yb1, M3_HOLE))       # duct tabs, low
        body = body.cut(cyly(dx * 15, DUCT_TAB_Z_TOP, yb0, yb1, M3_HOLE))    # duct tabs, high
    body = body.cut(bx(-7, 7, yb0, yb1, DUCT_Z0 + 3, BAY_Z1 - 2))          # motor cable into the bay
    # power input panel: 12 V jack + rocker switch, USB-C for programming, low vents
    body = body.cut(cyly(DC_X, PWR_Z, yb0, yb1, 11.0))
    body = body.cut(bx(SW_X - 6.5, SW_X + 6.5, yb0, yb1, PWR_Z - 9.6, PWR_Z + 9.6))
    for k in range(4):
        x = -84 + k * 6
        body = body.cut(bx(x - 1.5, x + 1.5, yb0, yb1, 8, 30))
    # left wall: Arduino Mega USB-B and ESP32 micro-USB (programming)
    body = body.cut(bx(-HW - 1, -HW + T + 1, USB_Y - 6, USB_Y + 6, USB_Z - 4.5, USB_Z + 4.5))
    body = body.cut(bx(-HW - 1, -HW + T + 1, MEGA_USB_Y - 8, MEGA_USB_Y + 8, MEGA_USB_Z - 7, MEGA_USB_Z + 7))
    # right wall: GX16 socket (platform load cell)
    body = body.cut(cylx(GX_Y, GX_Z, HW - T - 1, HW + 1, GX_HOLE))
    # left wall: knock-out for a 2nd GX16 (0.4 mm skin, push out when needed)
    body = body.cut(cylx(KO_Y, KO_Z, -HW + 0.4, -HW + T + 1, GX_HOLE))
    return body

_CACHE = {}

def _cab():
    if "cab" not in _CACHE:
        _CACHE["cab"] = cabinet_full()
    return _CACHE["cab"]

def cabinet_lower():
    return zcut(_cab(), -1, Z_SPLIT).union(joint_sleeve())

def cabinet_upper():
    return zcut(_cab(), Z_SPLIT, H + 1)

# ============================================================== front panel
def front_panel_full():
    p = prism(PLAN, 0, H).intersect(bx(-HW - 1, HW + 1, 0, PT, -1, H + 1))
    p = p.faces("<Y").edges().chamfer(1.0)             # bevelled face plate
    # cat opening, bevelled on the cat side
    op = (cq.Workplane("XZ").center(0, OPEN_ZC).rect(OPEN_W, OPEN_H)
          .extrude(-(PT + 2)).translate((0, -1, 0)).edges("|Y").fillet(OPEN_R))
    p = p.cut(op)
    p = chamfer_in_box(p, (-OPEN_W / 2 - 1, -0.1, OPEN_ZC - OPEN_H / 2 - 1),
                       (OPEN_W / 2 + 1, 0.1, OPEN_ZC + OPEN_H / 2 + 1), 1.0)
    # VL53L0X: two M3 bosses on the inner face, 8 mm window centred on the sensor chip
    wx, wz = TOF_X + TOF_CHIP_DX, TOF_Z + TOF_CHIP_DZ
    for dx in (-TOF_HOLE_DX, TOF_HOLE_DX):
        p = p.union(cyly(TOF_X + dx, TOF_Z, PT - 0.01, TOF_PCB_Y, 6.0))
    p = p.cut(cyly(wx, wz, -1, PT + 1, 8))
    p = chamfer_in_box(p, (wx - 5, -0.1, wz - 5), (wx + 5, 0.1, wz + 5), 1.0)
    for dx in (-TOF_HOLE_DX, TOF_HOLE_DX):          # M3 x 5 self-tapping (board holes are D3.1)
        p = p.cut(cyly(TOF_X + dx, TOF_Z, 0.5, TOF_PCB_Y + 0.1, M3_PILOT))
    # SSD1306 0.96" OLED (27.3 x 27.8 PCB, M2 holes): 22.6 x 12.2 window, 4 standoffs, M2 pilots
    for dx in (-11.75, 11.75):
        for dz in (-11.9, 11.9):
            p = p.union(cyly(OLED_X + dx, OLED_Z + dz, PT - 0.01, PT + OLED_STANDOFF, 4.5))
    p = p.cut(bx(OLED_X - 11.3, OLED_X + 11.3, -1, PT + 1, OLED_Z + 3 - 6.1, OLED_Z + 3 + 6.1))
    p = chamfer_in_box(p, (OLED_X - 12, -0.1, OLED_Z + 3 - 7), (OLED_X + 12, 0.1, OLED_Z + 3 + 7), 1.0)
    for dx in (-11.75, 11.75):
        for dz in (-11.9, 11.9):
            p = p.cut(cyly(OLED_X + dx, OLED_Z + dz, 0.5, PT + OLED_STANDOFF + 0.1, M2_PILOT))
    # M3 into the cabinet bosses: countersunk at the corners, pan head beside the window
    for s in (-1, 1):
        for zc in (15.0, H - 13.0):
            p = p.cut(cyly(s * 76, zc, -1, PT + 1, M3_HOLE)).cut(csk_cone(s * 76, -0.01, zc, (0, 1, 0)))
        for zc in PANEL_MID_Z:
            p = p.cut(cyly(s * PANEL_MID_X, zc, -1, PT + 1, M3_HOLE))
        # platform lug bolts (M3 + nut inside)
        p = p.cut(cyly(s * 50, 20, -1, PT + 1, M3_HOLE))
    return p

def _panel():
    if "panel" not in _CACHE:
        _CACHE["panel"] = front_panel_full()
    return _CACHE["panel"]

def front_panel_lower():
    return zcut(_panel(), -1, P_SPLIT)

def front_panel_upper():
    return zcut(_panel(), P_SPLIT, H + 1)

def _nfc_pts():
    """Clip / screw points: beside two diagonal corners of the board."""
    hx, hy = NFC_PCB[0] / 2, NFC_PCB[1] / 2
    return [(NFC_C[0] + sx * (hx + 3.5), NFC_C[1] + sy * (hy - 1.0), sx, sy) for sx, sy in NFC_CLIPS]

def nfc_holder():
    """Ring under the bowl shelf. The PN532 sits on 4 corner pads with its parts side up, against the shelf."""
    cx, cy = NFC_C
    ax, ay = NFC_PCB[0] / 2 + NFC_GAP, NFC_PCB[1] / 2 + NFC_GAP
    fw, zt = NFC_FRAME_W, SH_Z
    z_pcb = zt - NFC_PAD - NFC_PCB[2]                      # board underside
    h = bx(cx - ax - fw, cx + ax + fw, cy - ay - fw, cy + ay + fw, z_pcb, zt)
    h = h.cut(bx(cx - ax, cx + ax, cy - ay, cy + ay, z_pcb - 1, zt + 1))
    h = h.cut(bx(cx - 6, cx + 6, cy + ay - 0.1, cy + ay + fw + 1, z_pcb - 1, zt - 1.5))   # wires, toward the bay
    for sx in (-1, 1):
        for sy in (-1, 1):
            xa, xb = sorted((cx + sx * ax, cx + sx * (ax - 4.5)))
            ya, yb = sorted((cy + sy * ay, cy + sy * (ay - 4.5)))
            h = h.union(bx(xa, xb, ya, yb, zt - NFC_PAD, zt))
    for x, y, _, _ in _nfc_pts():
        h = h.union(cylz(x, y, z_pcb, zt, 7.0)).cut(cylz(x, y, z_pcb - 1, zt + 1, M3_HOLE))
    return h

def nfc_clips():
    """Two clips (one STL), each holding one PN532 corner up against its pads."""
    hx, hy = NFC_PCB[0] / 2, NFC_PCB[1] / 2
    z1 = SH_Z - NFC_PAD - NFC_PCB[2]
    out = None
    for x, y, sx, sy in _nfc_pts():
        xa, xb = sorted((NFC_C[0] + sx * (hx - 2.0), x + sx * 3.5))
        ya, yb = sorted((NFC_C[1] + sy * (hy - 4.5), NFC_C[1] + sy * (hy + 2.0)))
        c = bx(xa, xb, ya, yb, z1 - WALL, z1).edges("|Z").chamfer(1.0)
        c = c.cut(cylz(x, y, z1 - WALL - 1, z1 + 1, M3_HOLE))
        out = c if out is None else out.union(c)
    return out

# ============================================================== roof (+ tube clip)
def roof():
    r = prism(PLAN, ROOF_Z0, ROOF_Z1)
    r = r.faces(">Z").edges().chamfer(1.0).faces("<Z").edges().chamfer(0.8)
    if HOPPER == "box":
        # opening = the riser's bore; the top stays flat so the roof prints upside down with no supports.
        # The 4 screws locate the box.
        r = r.cut(prism(oct_inset(SLOT_SPEC_IN, -0.25), ROOF_Z0 - 1, ROOF_Z1 + 1))
        for x, y in BOX_SCREWS:
            r = r.cut(cylz(x, y, ROOF_Z0 - 1, ROOF_Z1 + 1, 3.3))
    else:
        # hopper neck slot
        neck_out = oct_inset(SLOT_SPEC_IN, -NECK_WALL - 0.3)
        r = r.cut(prism(neck_out, ROOF_Z0 - 1, ROOF_Z1 + 1))
    for s in (-1, 1):
        for y in (40.0, 160.0):
            xc = s * (HW - T - 5.5)
            r = r.cut(cylz(xc, y, ROOF_Z0 - 1, ROOF_Z1 + 1, M3_HOLE))
            r = r.cut(csk_cone(xc, y, ROOF_Z1 + 0.01, (0, 0, -1)))
    # snap clip around the tube's front end (open underneath, 250 deg wrap)
    clip = bx(-30, 30, TUBE_Y0, TUBE_Y0 + WALL, AXIS_Z - 18, ROOF_Z0 + 0.5)
    clip = clip.edges("|Y").chamfer(4)
    clip = clip.cut(cyly(0, AXIS_Z, TUBE_Y0 - 1, TUBE_Y0 + 5, TUBE_OD + 0.4))
    clip = clip.cut(bx(-16.2, 16.2, TUBE_Y0 - 1, TUBE_Y0 + 5, AXIS_Z - 30, AXIS_Z - 10))
    return r.union(clip)

# ============================================================== auger tube + chute + riser
SLOT_SPEC_IN = (-SLOT_IN[0] / 2, SLOT_IN[0] / 2,
                INLET_Y - SLOT_IN[1] / 2, INLET_Y + SLOT_IN[1] / 2, 4.0, 4.0)

def auger_tube():
    slot_in = oct_pts(*SLOT_SPEC_IN)
    slot_out = oct_inset(SLOT_SPEC_IN, -NECK_WALL)
    t = cyly(0, AXIS_Z, TUBE_Y0, FL_Y1, TUBE_OD)
    fl = (cq.Workplane("XZ").center(0, AXIS_Z)
          .polyline(oct_pts(-FL_HALF, FL_HALF, -FL_HALF, FL_HALF, 6, 6)).close()
          .extrude(-(FL_Y1 - FL_Y0)).translate((0, FL_Y0, 0)))
    fl = fl.faces("<Y").edges().chamfer(1.0)
    t = t.union(fl)
    t = t.union(cylz(0, OUTLET_Y, SPOUT_Z0, AXIS_Z - 10, SPOUT_OD).faces("<Z").chamfer(1.0))
    t = t.union(prism(slot_out, AXIS_Z, H))                              # riser up to the roof
    t = t.cut(cyly(0, AXIS_Z, TUBE_Y0 + WALL, FL_Y1 + 1, TUBE_ID))       # front end closed
    t = t.cut(cylz(0, OUTLET_Y, SPOUT_Z0 - 1, AXIS_Z, OUTLET_D))         # outlet
    t = t.cut(prism(slot_in, AXIS_Z, H + 1))                             # inlet from the hopper
    for dx in (-1, 1):
        for dz in (-1, 1):
            t = t.cut(cyly(dx * FL_HOLE, AXIS_Z + dz * FL_HOLE, FL_Y0 - 1, FL_Y1 + 1, M3_HOLE))
            # pockets for the NEMA screw heads (M3 SHCS, D5.5 x 3)
            t = t.cut(cyly(dx * NEMA_HOLE_SP / 2, AXIS_Z + dz * NEMA_HOLE_SP / 2,
                           FL_Y1 - 3.5, FL_Y1 + 1, 6.5))
    return t

# ============================================================== hopper + lid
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
    neck = neck.faces("<Z").edges().chamfer(0.5)
    h = h.union(neck)
    return h.cut(prism(slot_in, NECK_Z0 - 1, HZ0 + 3))

def hopper_lid():
    z = HZ0 + HH
    lid = prism(PLAN, z, z + WALL).faces(">Z").edges().chamfer(1.0)
    lip = prism(oct_inset(PLAN_SPEC, HW_T + 0.4), z - 5, z + 0.01)
    lip = lip.cut(prism(oct_inset(PLAN_SPEC, HW_T + 2.4), z - 6, z + 1))
    lid = lid.union(lip)
    handle = bx(-30, 30, 93, 107, z + WALL - 0.01, z + 11).edges(">Z").chamfer(4.5)
    return lid.union(handle)

# ============================================================== electronics bay lid
# Two halves: the bowl-shelf rails (8.5 mm in from each wall, y 20..165) sit above the lid ledges, so the gap
# between them is only 178 mm and a one-piece 195 mm lid cannot get down past them. Each half is lowered flat
# between the rails, then slid 8.5 mm out under its rail onto the ledge. Fit the right half first; rest the left
# half's seam edge on it, slide it out and it drops in. The rails hold the halves down and the halves block each
# other; one M3 x 8 socket cap per half, in the ledge's back pilot hole (y 178), stops it sliding. The front pilot
# holes sit under the shelf rails and are not used. Drive the screw with the short end of a 2.5 mm hex key: the
# expansion rail above leaves about 25 mm. Seam at x = LID_SEAM keeps the cable collar whole on the left half.
LID_G, LID_SEAM, LID_SEAM_GAP = 0.6, 14.0, 0.6

def _lid_half(side):
    g = LID_G
    yb, xh = CY1 - T - g, HW - T - g
    cb = 12.0                                  # clears the back-corner chamfer
    pts = [(-xh, BAY_Y0 + g), (xh, BAY_Y0 + g), (xh, yb - cb), (xh - cb, yb), (-xh + cb, yb), (-xh, yb - cb)]
    sx = LID_SEAM - LID_SEAM_GAP / 2 if side < 0 else LID_SEAM + LID_SEAM_GAP / 2
    x0, x1 = (-HW, sx) if side < 0 else (sx, HW)
    lid = prism(pts, BAY_Z1, BAY_Z1 + WALL).intersect(bx(x0, x1, 0, CY1, BAY_Z1 - 1, BAY_Z1 + WALL + 1))
    lid = lid.faces(">Z").edges().chamfer(0.8)
    lid = lid.cut(cylz(side * (HW - T - 4), 178, BAY_Z1 - 1, BAY_Z1 + WALL + 1, M3_HOLE))   # back screw
    # finger grip by the seam, to lift the seam edge when taking a half out
    gx = sx - 14 if side < 0 else sx + 14      # clear of where the left half rests while fitting
    lid = lid.union(bx(gx - 1.25, gx + 1.25, 100, 120, BAY_Z1 + WALL - 0.01, BAY_Z1 + WALL + 5).edges(">Z").chamfer(1.0))
    if side < 0:   # raised collar where the 1 kg cell cable drops through (keeps crumbs out)
        col = bx(-10.5, 10.5, 150.5, 165.5, BAY_Z1 + 2.4, BAY_Z1 + 7).edges("|Z").chamfer(2)
        lid = lid.union(col).cut(bx(-8, 8, 153, 163, BAY_Z1 - 1, BAY_Z1 + 8))
    return lid

def electronics_lid_left():
    return _lid_half(-1)

def electronics_lid_right():
    return _lid_half(1)

# ============================================================== motor cover + cable duct
MC_HALF, MC_Y1 = 35.0, 252.0
DUCT_Z1 = AXIS_Z - MC_HALF                 # 169: duct top = underside of the motor cover
DUCT_TAB_Z_TOP = DUCT_Z1 - 14.0

def motor_cover():
    def sq(h, c):
        return oct_pts(-h, h, -h, h, c, c)
    out = (cq.Workplane("XZ").center(0, AXIS_Z).polyline(sq(MC_HALF, 8)).close()
           .extrude(-(MC_Y1 - CY1)).translate((0, CY1, 0)))
    out = out.faces(">Y").edges().chamfer(2.0)
    inn = (cq.Workplane("XZ").center(0, AXIS_Z)
           .polyline(oct_inset((-MC_HALF, MC_HALF, -MC_HALF, MC_HALF, 8, 8), WALL)).close()
           .extrude(-(MC_Y1 - WALL - CY1 + 1)).translate((0, CY1 - 1, 0)))
    c = out.cut(inn)
    for s in (-1, 1):
        tab = bx(min(s * (MC_HALF - 1), s * 50), max(s * (MC_HALF - 1), s * 50), CY1, CY1 + WALL,
                 AXIS_Z - 9, AXIS_Z + 9).edges("|Y").chamfer(3)
        c = c.union(tab.cut(cyly(s * 43, AXIS_Z, CY1 - 1, CY1 + 5, M3_HOLE)))
    # motor wires drop into the cable duct below
    c = c.cut(bx(-DUCT_HALF + WALL, DUCT_HALF - WALL, CY1 - 1, DUCT_Y1 - WALL,
                 DUCT_Z1 - 1, DUCT_Z1 + WALL + 1))
    for k in range(-2, 3):                                   # vents in the back face
        c = c.cut(bx(-15, 15, MC_Y1 - 4, MC_Y1 + 1, AXIS_Z + k * 9 - 1.5, AXIS_Z + k * 9 + 1.5))
    return c

def cable_duct():
    """Motor wires run down the back wall into the electronics bay (separate print)."""
    d = bx(-DUCT_HALF, DUCT_HALF, CY1, DUCT_Y1, DUCT_Z0, DUCT_Z1)
    d = d.edges("|Z and >Y").chamfer(2.5).faces("<Z").edges(">Y").chamfer(2.5)
    d = d.cut(bx(-DUCT_HALF + WALL, DUCT_HALF - WALL, CY1 - 1, DUCT_Y1 - WALL, DUCT_Z0 + WALL, DUCT_Z1 + 1))
    for s_ in (-1, 1):
        for zt in (DUCT_Z0 + 9, DUCT_TAB_Z_TOP):
            tab = bx(min(s_ * (DUCT_HALF - 1), s_ * 21), max(s_ * (DUCT_HALF - 1), s_ * 21), CY1, CY1 + WALL,
                     zt - 7, zt + 7).edges("|Y").chamfer(2.5)
            d = d.union(tab.cut(cyly(s_ * 15, zt, CY1 - 1, CY1 + 5, M3_HOLE)))
    return d

# ============================================================== auger screw
AUG_Y0, AUG_Y1 = TUBE_Y0 + 4.0, FL_Y1 - 2.0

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
POSTS = [(x, y) for x in (-80, 80) for y in (P_SPEC[2] + 18, P_SPEC[3] - 18)]

def _flange(y_split, side, z0, z1):
    """Split flange of one platform half: side -1 = far half (y < split), +1 = near half."""
    ya, yb = (y_split - WALL, y_split) if side < 0 else (y_split, y_split + WALL)
    x0, x1 = P_SPEC[0] + WALL - 0.01, P_SPEC[1] - WALL + 0.01
    f = bx(x0, x1, ya, yb, z0, z1)
    zh = (z0 + z1) / 2
    for x in P_FLANGE_X:
        f = f.cut(cyly(x, zh, ya - 1, yb + 1, M3_HOLE))
    return f

def _platform_base_full():
    pl = oct_pts(*P_SPEC)
    b = prism(pl, 0, PB_T).faces("<Z").edges().chamfer(0.6)
    z1 = PB_T + PBASE_SKIRT_H
    skirt = prism(pl, PB_T - 0.01, z1).cut(prism(oct_inset(P_SPEC, WALL), PB_T - 1, z1 + 1))
    b = b.union(skirt.faces(">Z").edges().chamfer(0.6))
    blk = bx(12, 43, PC_Y - 10, PC_Y + 10, PB_T - 0.01, C10_Z).edges(">Z").chamfer(1.0)
    b = b.union(blk)
    for x in C10_HOLES_FIX:                               # M5 from below, counterbored
        b = b.cut(cylz(x, PC_Y, -1, C10_Z + 1, M5_CLR)).cut(cylz(x, PC_Y, -1, 4.0, 10.0))
    for x, y in POSTS:                                    # overload stops
        post = cylz(x, y, PB_T - 0.01, STOP_POST_TOP, 10).faces(">Z").chamfer(0.8)
        post = post.cut(cylz(x, y, STOP_POST_TOP - STOP_PILOT_DEPTH, STOP_POST_TOP + 1, M3_PILOT))
        b = b.union(post)
    for s in (-1, 1):                                     # lugs that bolt to the front panel
        lug = bx(s * 50 - 10, s * 50 + 10, P_SPEC[3] - 0.01, 0, 0, 28).edges("|Y").chamfer(3)
        lug = lug.cut(cyly(s * 50, 20, P_SPEC[3] - 1, 1, M3_HOLE))
        lug = lug.cut(bx(s * 50 - 7.5, s * 50 + 7.5, P_SPEC[3] - 0.02, -WALL, WALL, 25.5))  # hollow, 2.5 walls
        b = b.union(lug)
    return b

def _platform_top_full():
    pl = oct_pts(*P_SPEC)
    z1 = PTOP_Z0 + PTOP_T
    t = prism(pl, PTOP_Z0, z1).faces(">Z").edges().chamfer(1.0)
    zr = PTOP_Z0 - PTOP_RIB_H
    skirt = prism(pl, zr, PTOP_Z0 + 0.01).cut(prism(oct_inset(P_SPEC, WALL), zr - 1, PTOP_Z0 + 1))
    t = t.union(skirt)
    x0, x1 = P_SPEC[0] + 1, P_SPEC[1] - 1
    ribs = None
    for y in (-310.0, -270.0, -230.0, -120.0, -85.0, -50.0):
        r = bx(x0, x1, y - WALL / 2, y + WALL / 2, zr, PTOP_Z0 + 0.01)
        ribs = r if ribs is None else ribs.union(r)
    for x in (-60.0, 60.0):
        ribs = ribs.union(bx(x - WALL / 2, x + WALL / 2, P_SPEC[2] + 1, P_SPEC[3] - 1, zr, PTOP_Z0 + 0.01))
    ribs = ribs.intersect(prism(oct_inset(P_SPEC, 1.0), zr - 1, PTOP_Z0 + 1))
    ribs = ribs.cut(bx(-46, 46, PC_Y - 12, PC_Y + 12, zr - 1, PTOP_Z0))        # load cell + spacer
    for x, y in POSTS:
        ribs = ribs.cut(cylz(x, y, zr - 1, PTOP_Z0, 16))
    t = t.union(ribs)
    for x in C10_HOLES_FREE:
        t = t.cut(csk_down(x, PC_Y, z1, M4_CLR, 8.6, 10))
    for x, y in POSTS:                                    # hex-key access to the stop screws
        t = t.cut(cylz(x, y, PTOP_Z0 - 1, z1 + 1, STOP_KEY_HOLE))
    return t

def platform_base_far():
    return ycut(_platform_base_full(), -400, PBASE_SPLIT).union(
        _flange(PBASE_SPLIT, -1, PB_T - 0.01, PB_T + PBASE_FLANGE_H))

def platform_base_near():
    return ycut(_platform_base_full(), PBASE_SPLIT, 400).union(
        _flange(PBASE_SPLIT, 1, PB_T - 0.01, PB_T + PBASE_FLANGE_H))

def platform_top_far():
    return ycut(_platform_top_full(), -400, PTOP_SPLIT).union(
        _flange(PTOP_SPLIT, -1, PTOP_Z0 - PTOP_FLANGE_H, PTOP_Z0 + 0.01))

def platform_top_near():
    return ycut(_platform_top_full(), PTOP_SPLIT, 400).union(
        _flange(PTOP_SPLIT, 1, PTOP_Z0 - PTOP_FLANGE_H, PTOP_Z0 + 0.01))

def platform_spacer():
    s_ = bx(-43, -12, PC_Y - 10, PC_Y + 10, C10_Z + C10, PTOP_Z0).edges("|Z").chamfer(1.0)
    for x in C10_HOLES_FREE:
        s_ = s_.cut(cylz(x, PC_Y, C10_Z, PTOP_Z0 + 1, M4_CLR))
    return s_

# ============================================================== bowl scale
def bowl_shelf():
    pl = oct_pts(-96, 96, 6, 165, 19, 4)
    z1 = SH_Z + SH_T
    s_ = prism(pl, SH_Z, z1).faces("<Z").edges().chamfer(0.6)
    ribs = None
    for x in (-80.0, -40.0, 40.0, 80.0):                 # stiffening ribs on top (print upright)
        r = bx(x - WALL / 2, x + WALL / 2, 20, 160, z1 - 0.01, z1 + SHELF_RIB_H)
        ribs = r if ribs is None else ribs.union(r)
    for y in (30.0, 130.0):
        ribs = ribs.union(bx(-85, 85, y - WALL / 2, y + WALL / 2, z1 - 0.01, z1 + SHELF_RIB_H))
    ribs = ribs.intersect(prism(oct_inset((-96, 96, 6, 165, 19, 4), 2), z1 - 1, z1 + SHELF_RIB_H + 1))
    s_ = s_.union(ribs)
    blk = bx(12, 43, BOWL_Y - 10, BOWL_Y + 10, z1 - 0.01, C1_Z).edges(">Z").chamfer(1.0)
    s_ = s_.union(blk)
    for x in C1_HOLES_FIX:
        s_ = s_.cut(cylz(x, BOWL_Y, SH_Z - 1, C1_Z + 1, M4_CLR))
    for s in (-1, 1):
        for y in (40, 150):
            s_ = s_.cut(cylz(s * (HW - T - 4), y, SH_Z - 1, z1 + 1, M3_HOLE))
    # NFC holder screws: M3 x 16 up through clip + ring into these bosses (blind, 1 mm cap)
    for x, y, _, _ in _nfc_pts():
        s_ = s_.union(cylz(x, y, z1 - 0.01, z1 + SHELF_RIB_H, 7.0))
        s_ = s_.cut(cylz(x, y, SH_Z - 1, z1 + SHELF_RIB_H - 1.0, M3_PILOT))
    # wire pass for the 1 kg cell
    return s_.cut(bx(-8, 8, 150, 166, SH_Z - 1, z1 + SHELF_RIB_H + 1))

def bowl_spacer():
    z0 = C1_Z + C1_H
    s_ = bx(-43, -12, BOWL_Y - 10, BOWL_Y + 10, z0, z0 + SPC_H).edges("|Z").chamfer(1.0)
    for x in C1_HOLES_FREE:
        s_ = s_.cut(cylz(x, BOWL_Y, z0 - 1, z0 + SPC_H + 1, M4_CLR))
    return s_

def bowl_plate():
    """Flat plate on the 1 kg cell + a seat tilted BOWL_TILT toward the cat."""
    z0 = BOWL_Z0 - PLT_T
    p = cylz(0, BOWL_Y, z0, BOWL_Z0, 150).faces(">Z").chamfer(1.5).faces("<Z").chamfer(0.6)
    ring_id = 2 * (BOWL_BASE_R + (BOWL_TOP_R - BOWL_BASE_R) * 4 / BOWL_H + 0.3)   # clears the flared wall
    seat = cylz(0, 0, -60, 0, 2 * SEAT_R).faces(">Z").chamfer(1.0)
    ring = cylz(0, 0, -0.01, 4, ring_id + 2 * WALL).faces(">Z").chamfer(1.0)
    ring = ring.cut(cylz(0, 0, -1, 5, ring_id))
    seat = (seat.union(ring).rotate((0, 0, 0), (1, 0, 0), BOWL_TILT).translate(BOWL_SEAT))
    seat = seat.cut(bx(-100, 100, BOWL_Y - 100, BOWL_Y + 100, z0 - 100, z0))
    p = p.union(seat)
    for x in C1_HOLES_FREE:                 # M4 x16, head drops into a D9 well under the bowl
        p = p.cut(cylz(x, BOWL_Y, z0 - 1, z0 + 1, M4_CLR)).cut(cylz(x, BOWL_Y, z0 + PLT_T, z0 + 80, 9.0))
        p = p.cut(cylz(x, BOWL_Y, z0 - 1, z0 + PLT_T + 0.01, M4_CLR))
    return p

# ============================================================== expansion plate
def expansion_plate():
    """Adapter for new modules: screws to two rails (M3 at 40 mm), 10 mm M3 grid. Shown on
    the left upper rails; print one per side as needed."""
    y0, y1, z0, z1 = EXP_PLATE
    x0 = -(HW - T - RAIL_D)
    p = bx(x0, x0 + WALL, y0, y1, z0, z1).edges("|X").chamfer(3.0)
    for y in range(int(RAIL_Y[0]), int(RAIL_Y[1]) + 1, 10):
        for z in range(int(z0) + 5, int(z1) - 4, 10):
            p = p.cut(cylx(y, z, x0 - 1, x0 + WALL + 1, M3_HOLE))
    return p

# ============================================================== reference parts
def _step(name):
    return cq.importers.importStep(os.path.join(COMP, name))

def _pin_rows(x0, y_rows, n, z0, pitch=2.54):
    """Male pin headers under a plug-in module: black plastic spacer (2.5) + pins reaching 6 mm into the socket."""
    out = None
    for y in y_rows:
        sp = bx(x0 - 1.27, x0 + (n - 1) * pitch + 1.27, y - 1.25, y + 1.25, z0 - MODULE_PINS_H, z0)
        for k in range(n):
            x = x0 + k * pitch
            sp = sp.union(bx(x - 0.32, x + 0.32, y - 0.32, y + 0.32, z0 - MODULE_PINS_H - 6.0, z0 + 1.6 + 2.5))
        out = sp if out is None else out.union(sp)
    return out

def controller_modules(x0, y_top, z_under):
    """The plug-in modules on the controller PCB, each standing in its soldered female headers.
    Returns {name: shape}: the ESP32 DevKit V1 and the A4988 carrier with its finned heatsink."""
    z0 = z_under + CTRL_PCB[2] + SOCKET_H + MODULE_PINS_H                 # module underside
    zt = z0 + 1.6                                                          # module top face
    # ESP32 DevKit V1 30-pin: 51.5 x 28.3, USB at the left (toward the wall), antenna to the right
    ex, ey = x0 + 30.78, y_top - 28.70
    l, w = ESP_PCB[1], ESP_PCB[0]
    esp = bx(ex - l / 2, ex + l / 2, ey - w / 2, ey + w / 2, z0, zt)
    esp = esp.union(bx(ex + l / 2 - 25.5, ex + l / 2, ey - 9, ey + 9, zt, zt + 0.8))          # WROOM-32 module
    esp = esp.union(bx(ex + l / 2 - 25.0, ex + l / 2 - 7.5, ey - 8, ey + 8, zt + 0.8, zt + 3.2))  # its metal can
    esp = esp.union(bx(ex - l / 2 - 1.0, ex - l / 2 + 4.6, ey - 3.8, ey + 3.8, zt, zt + 2.6))     # micro-USB
    for s_ in (-1, 1):
        esp = esp.union(bx(ex - l / 2 + 2.5, ex - l / 2 + 6.0, ey + s_ * 9.5 - 1.75, ey + s_ * 9.5 + 1.75,
                           zt, zt + 1.5))                                                       # EN / BOOT
    esp = esp.union(bx(ex - 12, ex - 5.5, ey - 2, ey + 1.5, zt, zt + 1.6))                    # 3.3 V regulator
    esp_pins = _pin_rows(x0 + 13.0, (y_top - 16.0, y_top - 41.4), 15, z0)
    # A4988 carrier 20.3 x 15.2, chip in the middle, stick-on heatsink 9 x 9 with 5 fins
    ax_, ay_ = x0 + 108.89, y_top - 29.35
    a49 = bx(ax_ - 10.15, ax_ + 10.15, ay_ - 7.6, ay_ + 7.6, z0, zt)
    a49 = a49.union(bx(ax_ - 2.5, ax_ + 2.5, ay_ - 2.5, ay_ + 2.5, zt, zt + 0.9))              # driver chip
    a49 = a49.union(cylz(ax_ + 7.0, ay_ + 4.5, zt, zt + 2.0, 3.2))                            # current-limit pot
    a49_pins = _pin_rows(x0 + 100.0, (y_top - 23.0, y_top - 35.7), 8, z0)
    hz = zt + 0.9
    hs = bx(ax_ - 4.5, ax_ + 4.5, ay_ - 4.5, ay_ + 4.5, hz, hz + 1.2)
    for k in range(5):
        fx = ax_ - 4.5 + 0.35 + k * 2.075
        hs = hs.union(bx(fx, fx + 0.7, ay_ - 4.5, ay_ + 4.5, hz + 1.2, hz + 6.0))
    return {"esp32_devkit_v1": esp.union(esp_pins), "a4988_driver": a49.union(a49_pins), "a4988_heatsink": hs}

def hx711_model(cx, cy, sx, sy, z):
    """HX711 load-cell amp, 34 x 21 board on standoffs: chip, 4-pin (cell) + 4-pin (Mega) male headers at the
    two short ends, pins standing up for Dupont plugs."""
    long_x = sx > sy
    b = bx(cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, z, z + 1.6)
    b = b.union(bx(cx - 3, cx + 3, cy - 3, cy + 3, z + 1.6, z + 3.1))                         # HX711 chip
    for e in (-1, 1):
        for k in range(4):
            o = (k - 1.5) * 2.54
            px, py = ((cx + e * (sx / 2 - 1.8), cy + o) if long_x else (cx + o, cy + e * (sy / 2 - 1.8)))
            b = b.union(bx(px - 1.27, px + 1.27, py - 1.27, py + 1.27, z + 1.6, z + 4.1))      # plastic
            b = b.union(bx(px - 0.32, px + 0.32, py - 0.32, py + 0.32, z + 1.6, z + 1.6 + 11.0))  # pin
    return b

def mp1584_model(cx, cy, sx, sy, z):
    """MP1584EN fixed 5 V buck, 22.2 x 17 on 1 mm foam tape: shielded inductor, chip, IN/OUT pads."""
    z1 = z + 1.0
    b = bx(cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, z1, z1 + 1.2)
    b = b.union(bx(cx - 3.0, cx + 3.0, cy - 3.0, cy + 3.0, z1 + 1.2, z1 + 4.2))                # inductor
    b = b.union(bx(cx + 4.5, cx + 7.5, cy - 1.5, cy + 1.5, z1 + 1.2, z1 + 2.2))                # MP1584 chip
    return b

def controller_pcb(x0, y_top, z_under):
    """The populated controller PCB placed with its corner at (x0, y_top), underside at z_under:
    KiCad STEP (board, soldered female headers, screw terminals, pin headers, R, C) + the plug-in modules."""
    sol = _step(CTRL_STEP).solids().vals()
    sol = [s_.translate(cq.Vector(x0, y_top, z_under)) for s_ in sol]
    for m in controller_modules(x0, y_top, z_under).values():
        sol += m.solids().vals()
    return cq.Workplane("XY").add(cq.Compound.makeCompound(sol))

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
    # --- GX16-5 panel socket in the right wall; nut moved behind the wall
    g = _step("gx16_5pin_socket.step").solids().vals()
    nut_shift = -(T - 0.6)          # nut 14.2..17.0 -> against the inner wall face
    parts = [s.translate(cq.Vector(0, nut_shift, 0)) if i == 8 else s for i, s in enumerate(g)]
    gx = (cq.Workplane("XY").add(cq.Compound.makeCompound(parts))
          .rotate((0, 0, 0), (0, 0, 1), -90)                   # local +Y -> +X (outwards)
          .translate((HW - 17.6, GX_Y, GX_Z)))
    r["ref_gx16_socket"] = gx
    # --- electronics (envelopes, VERIFY against your boards)
    for n, (cx, cy, sx, sy, hz) in BOARDS.items():
        r["ref_" + n] = hx711_model(cx, cy, sx, sy, BOARD_Z)
    for n, (cx, cy, sx, sy, hz) in PADS.items():
        r["ref_" + n] = mp1584_model(cx, cy, sx, sy, T)
    r["ref_controller_pcb"] = controller_pcb(CTRL_X0, CTRL_YT, BOARD_Z)
    # Arduino Mega: PCB, USB-B, DC jack, female headers along both long edges + the double row at the far end
    mx, my = MEGA_O
    zt = BOARD_Z + MEGA_PCB[2]
    mega = bx(mx, mx + MEGA_PCB[0], my, my + MEGA_PCB[1], BOARD_Z, zt)
    for x0, x1, y0, y1, h in (MEGA_USB, MEGA_JACK):
        mega = mega.union(bx(mx + x0, mx + x1, my + y0, my + y1, zt, zt + h))
    for y0, y1 in ((0.5, 3.0), (MEGA_PCB[1] - 3.0, MEGA_PCB[1] - 0.5)):
        mega = mega.union(bx(mx + 27.0, mx + 99.0, my + y0, my + y1, zt, zt + 8.5))
    mega = mega.union(bx(mx + 92.5, mx + 99.0, my + 5.0, my + 48.0, zt, zt + 8.5))
    for hx_, hy_ in MEGA_HOLES:
        mega = mega.cut(cylz(mx + hx_, my + hy_, BOARD_Z - 1, zt + 1, 3.2))
    r["ref_arduino_mega2560"] = mega
    r["ref_dc_jack"] = cyly(DC_X, PWR_Z, CY1 - 17, CY1 + 2, 10.8).union(
        cyly(DC_X, PWR_Z, CY1 - T - 2.5, CY1 - T, 14.0))
    r["ref_rocker_switch"] = bx(SW_X - 6.3, SW_X + 6.3, CY1 - 19, CY1, PWR_Z - 9.4, PWR_Z + 9.4).union(
        bx(SW_X - 7.5, SW_X + 7.5, CY1, CY1 + 2.5, PWR_Z - 10.5, PWR_Z + 10.5))
    # VL53L0X: STEP +Z (chip side) -> -Y (looking at the cat), STEP Y -> up
    r["ref_vl53l0x"] = (_step("vl53l0x_tof.step").rotate((0, 0, 0), (1, 0, 0), 90)
                        .translate((TOF_X, TOF_PCB_Y, TOF_Z)))
    yo = PT + OLED_STANDOFF
    r["ref_oled_ssd1306"] = bx(OLED_X - 13.65, OLED_X + 13.65, yo, yo + 1.6, OLED_Z - 13.9, OLED_Z + 13.9)
    zb = SH_Z - NFC_PAD - NFC_PCB[2]   # PN532 under the shelf: board on the pads, parts side up
    cx, cy = NFC_C
    # STEP: board in XZ, parts side +Y -> rotate so parts face up; headers end up on the back edge (wire notch)
    r["ref_pn532_nfc"] = _step("PN532_NFC_Assembly.STEP").rotate((0, 0, 0), (1, 0, 0), 90).translate((cx, cy, zb))
    # --- steel bowl (100 base, 140 rim, 30 deep), tilted toward the cat
    o = cq.Solid.makeCone(BOWL_BASE_R, BOWL_TOP_R, BOWL_H, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))
    i = cq.Solid.makeCone(BOWL_BASE_R - 1.5, BOWL_TOP_R - 1.5, BOWL_H, cq.Vector(0, 0, 1.5), cq.Vector(0, 0, 1))
    r["ref_bowl"] = (cq.Workplane("XY").add(o).cut(cq.Workplane("XY").add(i))
                     .rotate((0, 0, 0), (1, 0, 0), BOWL_TILT).translate(BOWL_SEAT))
    if HOPPER == "box":
        r["ref_food_box"] = food_box()
        hw = None
        for x, y in BOX_SCREWS:      # M3 x 10 from inside the box, washer + nut under the roof
            sc = cylz(x, y, ROOF_Z1 + BOX_WALL - 10, ROOF_Z1 + BOX_WALL + 2.2, 3.0).union(
                cylz(x, y, ROOF_Z1 + BOX_WALL, ROOF_Z1 + BOX_WALL + 2.2, 5.5)).union(
                cylz(x, y, ROOF_Z0 - 3.0, ROOF_Z0, 7.0))
            hw = sc if hw is None else hw.union(sc)
        r["ref_box_screws"] = hw
    return r

def food_box():
    """The bought 1 L PP box (tapered, lid on top) with the hole cut round the spigot."""
    z0, z1 = ROOF_Z1, ROOF_Z1 + BOX_H
    (bl, bw), (tl, tw) = BOX_BOT, BOX_TOP
    yc_b, yc_t = BOX_Y0 + bl / 2, BOX_Y0 + bl / 2
    lo = oct_pts(-bw / 2, bw / 2, yc_b - bl / 2, yc_b + bl / 2, 8, 8)
    hi = oct_pts(-tw / 2, tw / 2, yc_t - tl / 2, yc_t + tl / 2, 10, 10)
    w = BOX_WALL
    lo_i = oct_pts(-bw / 2 + w, bw / 2 - w, yc_b - bl / 2 + w, yc_b + bl / 2 - w, 8, 8)
    hi_i = oct_pts(-tw / 2 + w, tw / 2 - w, yc_t - tl / 2 + w, yc_t + tl / 2 - w, 10, 10)
    b = loft(lo, z0, hi, z1).cut(loft(lo_i, z0 + w, hi_i, z1 - 3 + 0.01).union(prism(hi_i, z1 - 3, z1 - 2)))
    b = b.union(prism(hi, z1 - 2, z1))                                 # lid
    b = b.cut(prism(oct_inset(SLOT_SPEC_IN, -NECK_WALL), z0 - 1, z0 + w + 1))
    for x, y in BOX_SCREWS:
        b = b.cut(cylz(x, y, z0 - 1, z0 + w + 1, 3.3))
    return b

# ============================================================== build + export
PRINT = {
    "cabinet_lower": cabinet_lower, "cabinet_upper": cabinet_upper,
    "front_panel_lower": front_panel_lower, "front_panel_upper": front_panel_upper,
    "roof": roof, "auger_tube": auger_tube, "auger_screw": auger_screw,
    "motor_cover": motor_cover, "cable_duct": cable_duct,
    "electronics_lid_left": electronics_lid_left, "electronics_lid_right": electronics_lid_right,
    "platform_base_far": platform_base_far, "platform_base_near": platform_base_near,
    "platform_top_far": platform_top_far, "platform_top_near": platform_top_near,
    "platform_spacer": platform_spacer, "bowl_shelf": bowl_shelf,
    "bowl_spacer": bowl_spacer, "bowl_plate": bowl_plate,
    "nfc_holder": nfc_holder, "nfc_clips": nfc_clips,
    "expansion_plate": expansion_plate,
}

if HOPPER == "printed":
    PRINT.update({"hopper": hopper, "hopper_lid": hopper_lid})

_SHELL, _FACE, _DARK, _BLUE, _SAGE = (0.92, 0.90, 0.86), (0.85, 0.45, 0.28), (0.30, 0.33, 0.38), (0.42, 0.55, 0.72), (0.47, 0.62, 0.50)
COLORS = {   # warm white shell, terracotta face, slate-blue food path, sage scales
    "cabinet_lower": _SHELL, "cabinet_upper": (0.88, 0.86, 0.82),
    "front_panel_lower": _FACE, "front_panel_upper": (0.80, 0.42, 0.26),
    "roof": _DARK, "auger_tube": _BLUE, "auger_screw": (0.25, 0.38, 0.60), "chute": _BLUE,
    "hopper": _SHELL, "hopper_lid": _DARK,
    "motor_cover": _DARK, "cable_duct": _DARK, "electronics_lid_left": (0.36, 0.40, 0.46), "electronics_lid_right": (0.40, 0.44, 0.50),
    "platform_base_far": _DARK, "platform_base_near": (0.34, 0.37, 0.42),
    "platform_spacer": (0.90, 0.75, 0.25),
    "platform_top_far": _SAGE, "platform_top_near": (0.52, 0.66, 0.55),
    "bowl_shelf": (0.60, 0.62, 0.66), "bowl_spacer": (0.90, 0.75, 0.25), "bowl_plate": _SAGE,
    "nfc_holder": (0.90, 0.75, 0.25), "nfc_clips": (0.90, 0.75, 0.25), "expansion_plate": (0.55, 0.70, 0.85),
}
REF_COLORS = {"ref_food_box": (0.80, 0.86, 0.92), "ref_controller_pcb": (0.15, 0.40, 0.22), "ref_bowl": (0.78, 0.80, 0.82), "ref_loadcell_10kg": (0.75, 0.76, 0.78),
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

MULTI_BODY = {"nfc_clips"}                     # two clips printed together

def print_check(parts, path):
    lines = [f"Build-volume check: every printed body must fit {BED:.0f} x {BED:.0f} x {BED:.0f} mm",
             f"(Bambu Lab P2S bed 256 x 256 x 256). Wall / plate max {WALL} mm, M3 holes {M3_HOLE} mm.", ""]
    import trimesh
    bad = 0
    for name, shp in parts.items():
        m = trimesh.load(os.path.join(OUT, "stl", name + ".stl"))   # exact extents (OCC boxes are loose on lofts)
        dx, dy, dz = m.extents
        n_sol = len(shp.solids().vals())
        ok = max(dx, dy, dz) <= BED + 0.01 and (n_sol == 1 or name in MULTI_BODY)
        bad += not ok
        lines.append(f"  {'OK  ' if ok else 'FAIL'} {name:20s} {dx:6.1f} x {dy:6.1f} x {dz:6.1f}"
                     + ("" if n_sol == 1 else f"   {n_sol} pieces" + ("" if name in MULTI_BODY else " - UNEXPECTED")))
    lines.insert(2, f"{len(parts) - bad} of {len(parts)} parts fit.")
    txt = "\n".join(lines) + "\n"
    with open(path, "w") as f:
        f.write(txt)
    print(txt)
    return bad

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

    print_check(parts, os.path.join(OUT, "print_check.txt"))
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
