"""v5 -> v6: bowl moved OUTSIDE onto a front 'porch'; solid front panel; 45-deg chute through the panel;
RFID ring coil around the bowl; platform moved in front of the porch."""
import shutil

p = r"F:\SmartCatFeeder\cat_feeder.py"
shutil.copy(p, r"F:\SmartCatFeeder\original\cat_feeder_v5.py")
s = open(p, encoding="utf-8").read()


def sub(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (s.count(a), a[:100])
    s = s.replace(a, b)


def cut_between(a, b, new):
    """Replace s[a-start : b-start] with new."""
    global s
    i, j = s.index(a), s.index(b)
    s = s[:i] + new + s[j:]


# ------------------------------------------------------------------ parameters
sub('''# cat opening (front panel)
OPEN_W, OPEN_H, OPEN_ZC, OPEN_R = 150.0, 110.0, 145.0, 22.0     # Z 90..200, whisker room
''', '')
sub('''RFID_ZC = 70.0                                   # antenna centre, just under the sill
RFID_ANT = (46.0, 32.0, 3.0)                     # RDM6300 coil PCB
''', '')
sub('TUBE_Y0 = 100.0                 # closed front end (wall 100..103)',
    'TUBE_Y0 = 6.0                   # closed front end (wall 6..9), right behind the panel')
sub('OUTLET_Y = 125.0                # drops on the high back side of the tilted bowl',
    'OUTLET_Y = 26.0                 # drops into the chute sleeve')
sub('OUTLET_D, SPOUT_OD, SPOUT_Z0 = 32.0, 38.0, 166.0   # spout = chute, ends 11 mm above the rim',
    'OUTLET_D, SPOUT_OD, SPOUT_Z0 = 32.0, 38.0, 168.0   # short spout, the chute sleeve slides over it')

a = s.index("# bowl scale (1 kg cell)")
b = s.index("# platform (10 kg cell)")
s = s[:a] + '''# ---- bowl porch: the bowl sits OUTSIDE, in front of the panel, on its own 1 kg cell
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

''' + s[b:]
sub('P_SPEC = (-HW, HW, -258.0, -8.0, 20.0, 20.0)    # 250 deep: crouching cat keeps all paws on',
    'P_SPEC = (-HW, HW, -462.0, -200.0, 20.0, 20.0)  # in front of the porch, 262 deep')
sub('PC_Y = (P_SPEC[2] + P_SPEC[3]) / 2               # -109', 'PC_Y = (P_SPEC[2] + P_SPEC[3]) / 2               # -331')

# ------------------------------------------------------------------ cabinet: no rails
cut_between("    # 45-deg rails for the bowl shelf", "    # roof bosses", "")

# ------------------------------------------------------------------ front panel: solid
cut_between("    # cat opening, bevelled 3 mm on the cat side", "    # VL53L0X: PCB pocket on the inner face",
            '''    # chute pass-through (45 deg) with a bevel on the cat side
    p = p.cut(_incline(CH_OD + 1.5, -40, 60))
    # cable pass for the porch (1 kg cell + RFID coil)
    p = p.cut(cyly(-30, 12, -1, PT + 1, 10))
''')
cut_between("    # RDM6300 antenna pocket (inner face, 2 mm skin to the collar tag)", "    # countersunk M3 into the cabinet bosses", "")
sub('''        # platform lug bolts (M3 + nut inside)
        p = p.cut(cyly(s * 50, 20, -1, PT + 1, M3_CLR))''', '''        # porch bolts (M3 + nut inside the cabinet)
        p = p.cut(cyly(s * 60, 22, -1, PT + 1, M3_CLR))''')

# ------------------------------------------------------------------ chute helper + chute + porch parts
sub("# ============================================================== roof (+ tube clip)", '''def _incline(d, y_lo, y_hi):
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

# ============================================================== roof (+ tube clip)''')

# ------------------------------------------------------------------ bowl parts: drop the shelf, plate gets a skirt
cut_between("def bowl_shelf():", "def bowl_spacer():", "")
sub('''    p = cylz(0, BOWL_Y, z0, BOWL_Z0, 150).faces(">Z").chamfer(1.5).faces("<Z").chamfer(0.6)''',
    '''    p = cylz(0, BOWL_Y, z0, BOWL_Z0, 2 * PLATE_R).faces(">Z").chamfer(1.5)
    skirt = cylz(0, BOWL_Y, PORCH_Z1 - PORCH_T - 1, z0 + 0.01, 2 * PLATE_R).cut(
        cylz(0, BOWL_Y, PORCH_Z1 - PORCH_T - 2, z0 + 1, 2 * PLATE_R - 4))
    p = p.union(skirt)''')

# ------------------------------------------------------------------ electronics lid: no collar now
sub('''    # raised collar where the 1 kg cell cable drops through (keeps crumbs out)
    col = bx(-11, 11, 150, 166, BAY_Z1 + 2.4, BAY_Z1 + 7).edges("|Z").chamfer(2)
    lid = lid.union(col).cut(bx(-8, 8, 153, 163, BAY_Z1 - 1, BAY_Z1 + 8))
''', '')

# ------------------------------------------------------------------ platform lugs -> porch front
sub('''    for s in (-1, 1):                                     # lugs that bolt to the front panel
        lug = bx(s * 50 - 10, s * 50 + 10, P_SPEC[3] - 0.01, 0, 0, 28).edges("|Y").chamfer(3)''',
    '''    for s in (-1, 1):                                     # lugs that bolt to the porch
        lug = bx(s * 50 - 10, s * 50 + 10, P_SPEC[3] - 0.01, PORCH_Y0, 0, 28).edges("|Y").chamfer(3)''')
sub("        lug = lug.cut(cyly(s * 50, 20, P_SPEC[3] - 1, 1, M3_CLR))",
    "        lug = lug.cut(cyly(s * 50, 20, P_SPEC[3] - 1, PORCH_Y0 + 1, M3_CLR))")

# ------------------------------------------------------------------ refs
sub('''    r["ref_rdm6300_antenna"] = bx(-RFID_ANT[0] / 2, RFID_ANT[0] / 2, PT - RFID_ANT[2], PT,
                                  RFID_ZC - RFID_ANT[1] / 2, RFID_ZC + RFID_ANT[1] / 2)''',
    '''    zc = PORCH_Z1 - PORCH_T
    r["ref_rfid_ring_coil"] = cylz(0, BOWL_Y, zc + 0.2, zc + COIL_D - 0.2, 2 * COIL_R1 - 0.6).cut(
        cylz(0, BOWL_Y, zc, zc + COIL_D, 2 * COIL_R0 + 0.6))''')
sub("    # --- steel bowl (100 base, 140 rim, 30 deep), tilted toward the cat",
    "    # --- steel bowl (100 base, 140 rim, 30 deep), outside on the porch")

# ------------------------------------------------------------------ part list + colours
sub('''    "platform_top": platform_top, "bowl_shelf": bowl_shelf,
    "bowl_spacer": bowl_spacer, "bowl_plate": bowl_plate,''',
    '''    "platform_top": platform_top, "chute": chute, "porch_base": porch_base, "porch_top": porch_top,
    "bowl_spacer": bowl_spacer, "bowl_plate": bowl_plate,''')
sub('''    "bowl_shelf": (0.60, 0.62, 0.66), "bowl_spacer": (0.90, 0.75, 0.25),''',
    '''    "porch_base": (0.30, 0.33, 0.38), "porch_top": (0.85, 0.45, 0.28), "bowl_spacer": (0.90, 0.75, 0.25),''')
sub('''REF_COLORS = {"ref_bowl": (0.78, 0.80, 0.82),''', '''REF_COLORS = {"ref_bowl": (0.78, 0.80, 0.82), "ref_rfid_ring_coil": (0.78, 0.45, 0.15),''')

open(p, "w", encoding="utf-8").write(s)
print("patched")
