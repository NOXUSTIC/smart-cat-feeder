"""One-off patch: electronics bay, power input panel, motor cable duct (v3 -> v4)."""
import shutil

p = r"F:\SmartCatFeeder\cat_feeder.py"
shutil.copy(p, r"F:\SmartCatFeeder\original\cat_feeder_v3.py")
s = open(p, encoding="utf-8").read()


def sub(a, b):
    global s
    assert s.count(a) == 1, a[:80]
    s = s.replace(a, b)


# ---------- 1. global bay parameters + board layout
anchor = "M3_CLR, M3_PILOT, M4_CLR, M5_CLR = 3.4, 2.6, 4.5, 5.5"
sub(anchor, anchor + '''

# electronics bay (sealed from food dust): partition + lid, under the bowl shelf
BAY_Y0 = 120.0                  # partition Y 120..122.4
BAY_Z1 = 38.0                   # lid sits on top of this
BOARD_Z = T + 6                 # top of the standoffs
# name: (centre x, centre y, size x, size y, height)  - VERIFY envelopes vs your boards
BOARDS = {
    "esp32s3_devkitc1": (-59.3, 160.0, 25.4, 70.0, 12.0),   # USB-C toward the back wall
    "hx711_platform":   (-20.0, 150.0, 34.0, 21.0, 4.0),
    "hx711_bowl":       (-20.0, 180.0, 34.0, 21.0, 4.0),
    "rdm6300_board":    (25.0, 140.0, 38.5, 19.0, 9.5),
    "a4988":            (25.0, 180.0, 20.3, 15.2, 10.0),
    "lm2596":           (68.0, 160.0, 43.0, 21.0, 14.0),
}
USB_X, USB_Z = -59.3, BOARD_Z + 3.5       # USB-C slot in the back wall
DC_X, SW_X, PWR_Z = 75.0, 50.0, 20.0      # 12 V jack (D11) + KCD1 rocker (19 x 13 cut-out)
DUCT_HALF, DUCT_Y1 = 10.0, CY1 + 12.0     # motor cable duct on the outside of the back wall
DUCT_Z0 = 22.0''')
sub("GX_Y, GX_Z, GX_HOLE = 30.0, 25.0, 16.2", "GX_Y, GX_Z, GX_HOLE = 134.0, 25.0, 16.2      # inside the bay")

# ---------- 2. cabinet: standoffs + back wall section replaced
a = s.index("    # standoffs under the electronics")
b = s.index("    # front panel/platform lug nuts reach through here - nothing to cut\n")
s = s[:a] + '''    # ---- electronics bay: partition (floor notch for the front-panel cables)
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
''' + s[b + len("    # front panel/platform lug nuts reach through here - nothing to cut\n"):]

# ---------- 3. electronics lid + motor cable duct
lid = '''
# ============================================================== electronics bay lid
def electronics_lid():
    g = 0.25
    yb, xh = CY1 - T - g, HW - T - g
    cb = 12.0                                  # clears the back-corner chamfer
    pts = [(-xh, BAY_Y0 + g), (xh, BAY_Y0 + g), (xh, yb - cb), (xh - cb, yb), (-xh + cb, yb), (-xh, yb - cb)]
    lid = prism(pts, BAY_Z1, BAY_Z1 + 2.5).faces(">Z").edges().chamfer(0.8)
    # raised collar where the 1 kg cell cable drops through (keeps crumbs out)
    col = bx(-11, 11, 150, 166, BAY_Z1 + 2.4, BAY_Z1 + 7).edges("|Z").chamfer(2)
    lid = lid.union(col).cut(bx(-8, 8, 153, 163, BAY_Z1 - 1, BAY_Z1 + 8))
    for xs, y in ((-1, BAY_Y0 + 10), (-1, 178), (1, GX_Y + 19), (1, 178)):
        xc = xs * (HW - T - 4)
        lid = lid.cut(cylz(xc, y, BAY_Z1 - 1, BAY_Z1 + 3, M3_CLR))
        lid = lid.cut(cq.Workplane().add(cq.Solid.makeCone(
            3.3, 1.7, 1.6, cq.Vector(xc, y, BAY_Z1 + 2.51), cq.Vector(0, 0, -1))))
    return lid

'''
sub("# ============================================================== motor cover", lid + "# ============================================================== motor cover")
old = "    for k in range(-2, 3):                                   # vents in the back face"
sub(old, '''    # cable duct: the motor wires run down the back wall into the electronics bay
    ztop = AXIS_Z - MC_HALF + 4
    duct = bx(-DUCT_HALF, DUCT_HALF, CY1, DUCT_Y1, DUCT_Z0, ztop)
    duct = duct.edges("|Z and >Y").chamfer(2.5).faces("<Z").edges(">Y").chamfer(2.5)
    c = c.union(duct)
    c = c.cut(bx(-7, 7, CY1 - 1, DUCT_Y1 - 3, DUCT_Z0 + 3, ztop - 0.5))
    for s_ in (-1, 1):
        tab = bx(min(s_ * (DUCT_HALF - 1), s_ * 21), max(s_ * (DUCT_HALF - 1), s_ * 21), CY1, CY1 + 4,
                 DUCT_Z0 + 2, DUCT_Z0 + 16).edges("|Y").chamfer(2.5)
        c = c.union(tab.cut(cyly(s_ * 15, DUCT_Z0 + 9, CY1 - 1, CY1 + 5, M3_CLR)))
''' + old)
sub('"hopper_lid": hopper_lid, "motor_cover": motor_cover,',
    '"hopper_lid": hopper_lid, "motor_cover": motor_cover,\n    "electronics_lid": electronics_lid,')
sub('"motor_cover": (0.30, 0.33, 0.38),', '"motor_cover": (0.30, 0.33, 0.38), "electronics_lid": (0.36, 0.40, 0.46),')

# ---------- 4. reference electronics from BOARDS + power parts
a = s.index("    zt = T + 6\n")
b = s.index('    r["ref_vl53l0x"]')
s = s[:a] + '''    for n, (cx, cy, sx, sy, hz) in BOARDS.items():
        r["ref_" + n] = bx(cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, BOARD_Z, BOARD_Z + hz)
    r["ref_dc_jack"] = cyly(DC_X, PWR_Z, CY1 - 17, CY1 + 2, 10.8).union(
        cyly(DC_X, PWR_Z, CY1 - T - 2.5, CY1 - T, 14.0))
    r["ref_rocker_switch"] = bx(SW_X - 6.3, SW_X + 6.3, CY1 - 19, CY1, PWR_Z - 9.4, PWR_Z + 9.4).union(
        bx(SW_X - 7.5, SW_X + 7.5, CY1, CY1 + 2.5, PWR_Z - 10.5, PWR_Z + 10.5))
''' + s[b:]
open(p, "w", encoding="utf-8").write(s)
print("patched")
