"""
Smart Cat Feeding Station - parametric 3D model (CadQuery)
===========================================================
Run:  pip install cadquery trimesh matplotlib numpy
      python cat_feeder.py

Outputs (in ./output):
  stl/<part>.stl         printable parts (FDM, PETG/PLA)
  reference/<part>.stl   purchased electronics / bowl (NOT printed, fit-check only)
  cat_feeder_assembly.step   full assembly (open in Fusion/FreeCAD/SolidWorks)
  cat_feeder_all.stl         everything merged, for a quick look
  preview.png                4-view render

Axes (mm):  X = left/right,  Y = depth (cat side is -Y, front panel at Y=0),
            Z = up, floor = Z 0.
Layout: the cat sits on the weighing platform (Y -205..-5), its head goes
into the opening in the front panel and reaches the bowl. The ToF sensor and
OLED are above the opening, the RFID coil is behind the panel just under the
opening (where the collar tag ends up). Hopper + auger + NEMA 17 sit on top/back.

Every number below is a parameter: change it, rerun, new STLs.
Dimensions come from supplier datasheets/listings (see README_dimensions.md).
Items marked "VERIFY" are typical values: measure your actual part.
"""
import os
import math
import cadquery as cq

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
for sub in ("stl", "reference"):
    os.makedirs(os.path.join(OUT, sub), exist_ok=True)

# ----------------------------------------------------------------- helpers
def bx(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))

def cylz(x, y, z0, z1, d):
    return (cq.Workplane("XY").workplane(offset=z0)
            .center(x, y).circle(d / 2).extrude(z1 - z0))

def cyly(x, z, y0, y1, d):
    # cylinder along +Y from y0 to y1 (XZ plane normal is -Y, so extrude negative)
    return (cq.Workplane("XZ").center(x, z).circle(d / 2)
            .extrude(-(y1 - y0)).translate((0, y0, 0)))

# ----------------------------------------------------------------- parameters
W = 200.0            # cabinet / platform width
T = 3.0              # wall thickness
PT = 5.0                 # front panel thickness
CY0, CY1 = PT, 200.0     # cabinet front / back (front panel fills Y 0..PT)
H = 240.0            # cabinet height (roof sits on top: Z 240..243)
ROOF_Z0, ROOF_Z1 = H, H + 3.0

# face opening (cat-face sized) in the front panel
OPEN_W, OPEN_H, OPEN_ZC = 110.0, 100.0, 140.0     # Z 90..190
RFID_ZC = 70.0       # RDM6300 antenna centre height (behind panel, just under opening)
RFID_ANT = (46.0, 32.0, 3.0)   # RDM6300 antenna PCB coil: W x H x T (listing: 46x32x3)
RFID_MOD = (38.5, 19.0, 9.5)   # RDM6300 reader board (listing: 38.5x19x9)
NEMA_FACE, NEMA_LEN = 42.3, 40.0      # 17HS4401S: 42.3 sq, 40 mm body
NEMA_PILOT_D, NEMA_PILOT_H = 22.0, 2.0
NEMA_SHAFT_D, NEMA_SHAFT_L = 5.0, 24.0 # 5 mm D-shaft, ~24 mm exposed
NEMA_HOLE_SP = 31.0                    # M3 holes, 31 mm square pattern

# auger / hopper
AXIS_Z = 210.0       # auger tube axis height
TUBE_OD, TUBE_ID = 36.0, 30.0
TUBE_Y0, TUBE_Y1 = 52.0, 197.0
OUTLET_Y = 66.0      # food falls here, above the bowl centre
INLET_Y = 165.0      # hopper outlet
BOWL_Y = 66.0

# ----------------------------------------------------------------- cabinet body
def cabinet_body():
    body = bx(-W/2, W/2, CY0, CY1, 0, H)
    cavity = bx(-W/2 + T, W/2 - T, CY0 - 1, CY1 - T, T, H + 1)   # open front + open top
    body = body.cut(cavity)

    # rails that carry the bowl-scale shelf (Z 50..56)
    for s in (-1, 1):
        x0, x1 = (-W/2 + T - 1, -W/2 + T + 7) if s < 0 else (W/2 - T - 7, W/2 - T + 1)
        body = body.union(bx(x0, x1, CY0, 127, 50, 56))

    # screw posts for the front panel (4 corners) and roof (4 posts)
    for x in (-92, 92):
        for z in (12, 228):
            post = cyly(x, z, CY0, CY0 + 12, 8).cut(cyly(x, z, CY0, CY0 + 12, 2.6))
            body = body.union(post)
        for y in (40, 185):
            post = cylz(x, y, H - 25, H, 8).cut(cylz(x, y, H - 14, H, 2.6))
            body = body.union(post)

    # standoff posts under the electronics (centre x, centre y, size x, size y)
    boards = [(-45, 180, 70, 25.4),  # ESP32-S3 dev board (DevKitC-1 style, VERIFY)
              (30, 180, RFID_MOD[0], RFID_MOD[1]),   # RDM6300 reader board
              (-60, 150, 34, 21),    # HX711 (platform) (VERIFY)
              (-20, 150, 34, 21),    # HX711 (bowl)     (VERIFY)
              (20, 150, 20.3, 15.2), # A4988 StepStick 0.8 x 0.6 in
              (62, 150, 43, 21)]     # LM2596 HW-411A (VERIFY)
    for cx, cy, sx, sy in boards:
        for dx in (-1, 1):
            for dy in (-1, 1):
                px, py = cx + dx * (sx/2 - 3), cy + dy * (sy/2 - 3)
                body = body.union(cylz(px, py, T - 0.5, T + 6, 6)
                                  .cut(cylz(px, py, T + 1, T + 6.5, 2.2)))

    # back wall: NEMA 17 boss + 4xM3, DC jack
    body = body.cut(cyly(0, AXIS_Z, CY1 - T - 1, CY1 + 1, NEMA_PILOT_D + 0.6))
    for dx in (-NEMA_HOLE_SP / 2, NEMA_HOLE_SP / 2):
        for dz in (-NEMA_HOLE_SP / 2, NEMA_HOLE_SP / 2):
            body = body.cut(cyly(dx, AXIS_Z + dz, CY1 - T - 1, CY1 + 1, 3.2))
    body = body.cut(cyly(-70, 40, CY1 - T - 1, CY1 + 1, 11))
    return body

# ----------------------------------------------------------------- front panel
def front_panel():
    p = bx(-W/2, W/2, 0, CY0, 0, H)
    # cat-face opening (rounded rectangle)
    op = (cq.Workplane("XZ").center(0, OPEN_ZC)
          .rect(OPEN_W, OPEN_H).extrude(-CY0 - 2).translate((0, -1, 0))
          .edges("|Y").fillet(12))
    p = p.cut(op)
    # VL53L0X GY-VL53L0XV2 (25 x 10.7 mm board): pocket on inner face + 8 mm window
    p = p.cut(bx(-40 - 12.9, -40 + 12.9, CY0 - 2, CY0 + 1, 215 - 5.7, 215 + 5.7))
    p = p.cut(cyly(-40, 215, -1, CY0 + 1, 8))
    # SSD1306 0.96" OLED (27.3 x 27.8 PCB): pocket, window 22.6 x 12.2, 4 x M2 pilot holes
    p = p.cut(bx(45 - 13.9, 45 + 13.9, CY0 - 2, CY0 + 1, 215 - 14.1, 215 + 14.1))
    p = p.cut(bx(45 - 11.3, 45 + 11.3, -1, CY0 + 1, 215 + 3 - 6.1, 215 + 3 + 6.1))
    for dx in (-11.75, 11.75):
        for dz in (-11.9, 11.9):
            p = p.cut(cyly(45 + dx, 215 + dz, 1.0, CY0 - 1.9, 1.8))
    # RDM6300 rectangular antenna (46 x 32 x 3) pocket on the inner face
    p = p.cut(bx(-RFID_ANT[0] / 2 - 0.6, RFID_ANT[0] / 2 + 0.6, CY0 - 3.0, CY0 + 1,
                 RFID_ZC - RFID_ANT[1] / 2 - 0.6, RFID_ZC + RFID_ANT[1] / 2 + 0.6))
    # slot for the platform load-cell cable
    p = p.cut(bx(-78, -62, -1, CY0 + 1, 17, 23))
    # corner screw holes
    for x in (-92, 92):
        for z in (12, 228):
            p = p.cut(cyly(x, z, -1, CY0 + 1, 3.2))
    return p

# ----------------------------------------------------------------- roof + hanger plates
def roof():
    r = bx(-W/2, W/2, CY0, CY1, ROOF_Z0, ROOF_Z1)
    r = r.cut(cylz(0, INLET_Y, ROOF_Z0 - 1, ROOF_Z1 + 1, 25.5))
    for x in (-92, 92):
        for y in (40, 185):
            r = r.cut(cylz(x, y, ROOF_Z0 - 1, ROOF_Z1 + 1, 3.2))
    for y in (95, 139):                       # plates that hold the auger tube
        r = r.union(bx(-28, 28, y, y + 3, 180, ROOF_Z0))
    r = r.cut(cyly(0, AXIS_Z, 90, 150, TUBE_OD + 0.4))
    return r

# ----------------------------------------------------------------- auger tube
def auger_tube():
    t = cyly(0, AXIS_Z, TUBE_Y0, TUBE_Y1, TUBE_OD)
    t = t.cut(cyly(0, AXIS_Z, TUBE_Y0 + 3, TUBE_Y1 + 1, TUBE_ID))     # front end closed
    t = t.cut(cylz(0, INLET_Y, AXIS_Z + 5, AXIS_Z + 25, 24.4))         # inlet (top)
    t = t.cut(cylz(0, OUTLET_Y, AXIS_Z - 25, AXIS_Z - 10.1, 22))       # outlet (bottom)
    return t

def chute():
    c = cylz(0, BOWL_Y, 140, 199, 28)
    return c.cut(cylz(0, BOWL_Y, 139, 200, 22))

# ----------------------------------------------------------------- hopper + lid
HZ0 = ROOF_Z1        # hopper sits on the roof
HH = 160.0           # hopper height

def hopper():
    P = [(CY1, HZ0), (CY1, HZ0 + HH), (CY0, HZ0 + HH), (CY0, HZ0 + 105),
         (150, HZ0 + 6), (150, HZ0)]
    Pext = [(CY1, HZ0), (CY1, HZ0 + HH + 15), (CY0, HZ0 + HH + 15),
            (CY0, HZ0 + 105), (150, HZ0 + 6), (150, HZ0)]
    outer = cq.Workplane("YZ").polyline(P).close().extrude(W / 2, both=True)
    inner = (cq.Workplane("YZ").polyline(Pext).close().offset2D(-2.5)
             .extrude(W / 2 - 2.5, both=True))
    h = outer.cut(inner)
    # neck that plugs into the auger-tube inlet (OD 24, bore 18)
    h = h.union(cylz(0, INLET_Y, AXIS_Z + TUBE_ID / 2, HZ0 + 4, 24))
    h = h.cut(cylz(0, INLET_Y, AXIS_Z + TUBE_ID / 2 - 1, HZ0 + 12, 18))
    return h

def hopper_lid():
    z = HZ0 + HH
    lid = bx(-W/2, W/2, CY0, CY1, z, z + 3)
    lid = lid.union(bx(-W/2 + 4, W/2 - 4, CY0 + 4, CY1 - 4, z - 3, z)
                    .cut(bx(-W/2 + 7, W/2 - 7, CY0 + 7, CY1 - 7, z - 4, z + 1)))
    lid = lid.union(bx(-15, 15, CY0 + 80, CY0 + 90, z + 3, z + 12))   # handle
    return lid

# ----------------------------------------------------------------- auger screw
def auger_screw(length=140.0, pitch=20.0, r_core=4.0, r_out=14.0, blade_t=2.0):
    core = cq.Workplane("XY").circle(r_core + 0.5).extrude(length)
    try:
        helix = cq.Wire.makeHelix(pitch, length - blade_t, r_core)
        prof = (cq.Workplane("XZ").center((r_core + r_out) / 2, 0)
                .rect(r_out - r_core, blade_t))
        blade = prof.sweep(cq.Workplane(obj=helix), isFrenet=True)
        screw = core.union(blade)
    except Exception as exc:                       # fallback: stacked fins
        print("helix sweep failed, using fins:", exc)
        screw = core
        for i in range(int(length // 10)):
            screw = screw.union(cylz(0, 0, i * 10, i * 10 + 2, 2 * r_out))
    screw = screw.cut(cylz(0, 0, length - NEMA_SHAFT_L, length + 1, NEMA_SHAFT_D + 0.2))  # shaft bore
    # rotate Z -> +Y, move into the tube
    return screw.rotate((0, 0, 0), (1, 0, 0), -90).translate((0, 56.5, AXIS_Z))

# ----------------------------------------------------------------- weighing platform
# YZC-133 bar cell: 80 x 12.7 x 12.7 mm (listings). Mounting: tapped M4 holes at each end.
# VERIFY the hole inset on your cell and edit CELL_HOLE_INSET if different.
CELL_L, CELL_W, CELL_H = 80.0, 12.7, 12.7
CELL_HOLE_INSET = 6.0
HOLE_D = 4.3                                    # M4 clearance
P_Y0, P_Y1 = -205.0, -5.0
PC_Y = -105.0                                   # cell centre line (Y)
FB_H, SP_H, PL_T = 10.0, 8.0, 4.0               # fixed block / spacer / top plate
PCX0 = -CELL_L / 2
PF_X = PCX0 + CELL_HOLE_INSET                   # fixed-end hole X
PS_X = PCX0 + CELL_L - CELL_HOLE_INSET          # free-end hole X

def platform_base():
    b = bx(-W/2, W/2, P_Y0, P_Y1, 0, 5)
    b = b.union(bx(PF_X - 8, PF_X + 8, PC_Y - 10, PC_Y + 10, 5, 5 + FB_H))   # fixed block
    b = b.cut(cylz(PF_X, PC_Y, 4, 5 + FB_H + 1, HOLE_D))
    for x in (-90, 90):
        for y in (P_Y0 + 10, P_Y1 - 10):                                     # overload stops
            b = b.union(cylz(x, y, 5, 5 + FB_H + CELL_H + SP_H - 1.7, 8))
    return b

def platform_spacer():
    z0 = 5 + FB_H + CELL_H
    s_ = bx(PS_X - 8, PS_X + 8, PC_Y - 10, PC_Y + 10, z0, z0 + SP_H)
    return s_.cut(cylz(PS_X, PC_Y, z0 - 1, z0 + SP_H + 1, HOLE_D))

def platform_top():
    z0 = 5 + FB_H + CELL_H + SP_H
    t = bx(-W/2, W/2, P_Y0, P_Y1, z0, z0 + PL_T)
    return t.cut(cylz(PS_X, PC_Y, z0 - 1, z0 + PL_T + 1, HOLE_D))

# ----------------------------------------------------------------- bowl scale
SH_Z = 56.0          # shelf bottom (sits on the rails)
BC_L = 75.0          # 1 kg bar cell: 75 x 12.7 x 12.7 (listing, VERIFY)
BX0 = -BC_L / 2
BF_X = BX0 + CELL_HOLE_INSET
BS_X = BX0 + BC_L - CELL_HOLE_INSET

def bowl_shelf():
    s_ = bx(-96, 96, 6, 126, SH_Z, SH_Z + 4)
    s_ = s_.union(bx(BF_X - 8, BF_X + 8, BOWL_Y - 10, BOWL_Y + 10, SH_Z + 4, SH_Z + 12))
    return s_.cut(cylz(BF_X, BOWL_Y, SH_Z + 3, SH_Z + 13, HOLE_D))

def bowl_spacer():
    z0 = SH_Z + 12 + CELL_H
    s_ = bx(BS_X - 8, BS_X + 8, BOWL_Y - 10, BOWL_Y + 10, z0, z0 + 6)
    return s_.cut(cylz(BS_X, BOWL_Y, z0 - 1, z0 + 7, HOLE_D))

def bowl_plate():
    z0 = SH_Z + 12 + CELL_H + 6
    p = cylz(0, BOWL_Y, z0, z0 + 4, 118)
    ring = cylz(0, BOWL_Y, z0 + 4, z0 + 7, 112).cut(cylz(0, BOWL_Y, z0 + 3, z0 + 8, 104))
    return p.union(ring).cut(cylz(BS_X, BOWL_Y, z0 - 1, z0 + 5, HOLE_D))

BOWL_Z0 = SH_Z + 12 + CELL_H + 6 + 4       # top of bowl plate

# ----------------------------------------------------------------- reference parts
def ref_parts():
    r = {}
    h = NEMA_FACE / 2
    # NEMA 17 17HS4401S on the back wall, shaft pointing forward (-Y), with D flat
    motor = (bx(-h, h, CY1, CY1 + NEMA_LEN, AXIS_Z - h, AXIS_Z + h)
             .union(cyly(0, AXIS_Z, CY1 - NEMA_PILOT_H, CY1, NEMA_PILOT_D))
             .union(cyly(0, AXIS_Z, CY1 - NEMA_PILOT_H - NEMA_SHAFT_L, CY1 - NEMA_PILOT_H, NEMA_SHAFT_D)))
    r["ref_nema17_17HS4401S"] = motor
    zc = 5 + FB_H
    r["ref_cell_platform_YZC133_10kg"] = bx(PCX0, PCX0 + CELL_L, PC_Y - CELL_W/2, PC_Y + CELL_W/2, zc, zc + CELL_H)
    zb = SH_Z + 12
    r["ref_cell_bowl_1kg"] = bx(BX0, BX0 + BC_L, BOWL_Y - CELL_W/2, BOWL_Y + CELL_W/2, zb, zb + CELL_H)
    zt = T + 6
    r["ref_esp32s3_core"] = bx(-45 - 35, -45 + 35, 180 - 12.7, 180 + 12.7, zt, zt + 12)
    r["ref_rdm6300_board"] = bx(30 - RFID_MOD[0]/2, 30 + RFID_MOD[0]/2, 180 - RFID_MOD[1]/2, 180 + RFID_MOD[1]/2, zt, zt + RFID_MOD[2])
    r["ref_hx711_platform"] = bx(-60 - 17, -60 + 17, 150 - 10.5, 150 + 10.5, zt, zt + 4)
    r["ref_hx711_bowl"] = bx(-20 - 17, -20 + 17, 150 - 10.5, 150 + 10.5, zt, zt + 4)
    r["ref_a4988"] = bx(20 - 10.15, 20 + 10.15, 150 - 7.6, 150 + 7.6, zt, zt + 10)
    r["ref_lm2596_hw411a"] = bx(62 - 21.5, 62 + 21.5, 150 - 10.5, 150 + 10.5, zt, zt + 14)
    r["ref_vl53l0x_gy_v2"] = bx(-40 - 12.5, -40 + 12.5, CY0 - 1.7, CY0 + 0.3, 215 - 5.35, 215 + 5.35)
    r["ref_oled_ssd1306"] = bx(45 - 13.65, 45 + 13.65, CY0 - 1.7, CY0 - 0.1, 215 - 13.9, 215 + 13.9)
    r["ref_rdm6300_antenna"] = bx(-RFID_ANT[0]/2, RFID_ANT[0]/2, CY0 - RFID_ANT[2], CY0,
                                  RFID_ZC - RFID_ANT[1]/2, RFID_ZC + RFID_ANT[1]/2)
    outer = cq.Solid.makeCone(40, 55, 36, cq.Vector(0, BOWL_Y, BOWL_Z0), cq.Vector(0, 0, 1))
    inner = cq.Solid.makeCone(37, 52, 34, cq.Vector(0, BOWL_Y, BOWL_Z0 + 2), cq.Vector(0, 0, 1))
    r["ref_bowl"] = cq.Workplane("XY").add(outer).cut(cq.Workplane("XY").add(inner))
    return r

# ----------------------------------------------------------------- build + export
PRINT = {
    "cabinet_body": cabinet_body,
    "front_panel": front_panel,
    "roof_with_tube_hangers": roof,
    "auger_tube": auger_tube,
    "auger_screw": auger_screw,
    "chute": chute,
    "hopper": hopper,
    "hopper_lid": hopper_lid,
    "platform_base": platform_base,
    "platform_spacer": platform_spacer,
    "platform_top": platform_top,
    "bowl_shelf": bowl_shelf,
    "bowl_spacer": bowl_spacer,
    "bowl_plate": bowl_plate,
}

COLORS = {
    "cabinet_body": (0.80, 0.80, 0.82), "front_panel": (0.95, 0.60, 0.20),
    "roof_with_tube_hangers": (0.70, 0.72, 0.78), "auger_tube": (0.35, 0.55, 0.85),
    "auger_screw": (0.20, 0.35, 0.70), "chute": (0.35, 0.55, 0.85),
    "hopper": (0.55, 0.80, 0.90), "hopper_lid": (0.40, 0.65, 0.75),
    "platform_base": (0.55, 0.55, 0.55), "platform_spacer": (0.9, 0.9, 0.2),
    "platform_top": (0.30, 0.70, 0.45), "bowl_shelf": (0.60, 0.60, 0.65),
    "bowl_spacer": (0.9, 0.9, 0.2), "bowl_plate": (0.30, 0.70, 0.45),
}
REF_COLOR = (0.15, 0.15, 0.18)

def export_stl(shape, path):
    cq.exporters.export(shape, path, tolerance=0.15, angularTolerance=0.15)

def main():
    parts = {}
    for name, fn in PRINT.items():
        print("building", name)
        parts[name] = fn()
        export_stl(parts[name], os.path.join(OUT, "stl", name + ".stl"))
    refs = ref_parts()
    for name, shp in refs.items():
        export_stl(shp, os.path.join(OUT, "reference", name + ".stl"))

    # STEP assembly
    assy = cq.Assembly(name="smart_cat_feeder")
    for name, shp in {**parts, **refs}.items():
        col = COLORS.get(name, REF_COLOR)
        assy.add(shp, name=name, color=cq.Color(*col))
    try:
        assy.save(os.path.join(OUT, "cat_feeder_assembly.step"))
    except Exception as exc:
        print("STEP export failed:", exc)

    # report
    print("\nPart sizes (mm):")
    for name, shp in parts.items():
        bb = shp.val().BoundingBox()
        print(f"  {name:26s} {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:6.1f}")

    render(list(PRINT.keys()), list(refs.keys()))

def render(print_names, ref_names):
    import numpy as np
    import trimesh
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    meshes = []
    for n in print_names:
        meshes.append((trimesh.load(os.path.join(OUT, "stl", n + ".stl")), COLORS[n]))
    for n in ref_names:
        meshes.append((trimesh.load(os.path.join(OUT, "reference", n + ".stl")), REF_COLOR))
    allm = trimesh.util.concatenate([m for m, _ in meshes])
    allm.export(os.path.join(OUT, "cat_feeder_all.stl"))
    lo, hi = allm.bounds
    ctr = (lo + hi) / 2
    rad = (hi - lo).max() / 2

    views = [("Isometric", 22, -55), ("Front (cat side)", 5, -90),
             ("Side", 5, 0), ("Top", 88, -90)]
    light = np.array([0.4, -0.6, 0.7]); light /= np.linalg.norm(light)
    fig = plt.figure(figsize=(16, 12), facecolor="white")
    for i, (title, elev, azim) in enumerate(views):
        ax = fig.add_subplot(2, 2, i + 1, projection="3d")
        tris, cols = [], []
        for m, col in meshes:
            shade = np.clip(np.abs(m.face_normals @ light), 0, 1) * 0.55 + 0.45
            tris.append(m.triangles)
            cols.append(np.c_[np.outer(shade, col), np.ones(len(shade))])
        tris = np.concatenate(tris)
        cols = np.concatenate(cols)
        pc = Poly3DCollection(tris, facecolors=cols, edgecolors="none", linewidths=0)
        ax.add_collection3d(pc)
        ax.set_xlim(ctr[0] - rad, ctr[0] + rad)
        ax.set_ylim(ctr[1] - rad, ctr[1] + rad)
        ax.set_zlim(ctr[2] - rad, ctr[2] + rad)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(title)
        ax.set_axis_off()
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "preview.png"), dpi=110)
    print("preview.png written")

if __name__ == "__main__":
    main()
