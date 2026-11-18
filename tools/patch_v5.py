"""One-off patch v4 -> v5: real VL53L0X + RDM6300 STEP models, panel window on the chip, RDM6300 cradle."""
import shutil

p = r"F:\SmartCatFeeder\cat_feeder.py"
shutil.copy(p, r"F:\SmartCatFeeder\original\cat_feeder_v4.py")
s = open(p, encoding="utf-8").read()


def sub(a, b):
    global s
    assert s.count(a) == 1, a[:90]
    s = s.replace(a, b)


# ---------------- parameters
sub('    "rdm6300_board":    (25.0, 140.0, 38.5, 19.0, 9.5),\n', '')
sub('DUCT_Z0 = 22.0', '''DUCT_Z0 = 22.0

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
RDM_Z0 = T + 19.0                       # PCB underside''')

# ---------------- front panel: VL53L0X pocket, window on the chip, M2 pilots
sub('''    # VL53L0X (GY-VL53L0XV2 25 x 10.7): pocket on the inner face + 8 mm window
    p = p.cut(bx(TOF_X - 12.9, TOF_X + 12.9, PT - 2, PT + 1, TOF_Z - 5.7, TOF_Z + 5.7))
    p = p.cut(cyly(TOF_X, TOF_Z, -1, PT + 1, 8))
    p = chamfer_in_box(p, (TOF_X - 5, -0.1, TOF_Z - 5), (TOF_X + 5, 0.1, TOF_Z + 5), 1.0)''',
    '''    # VL53L0X: PCB pocket on the inner face, 8 mm window centred on the sensor chip
    wx, wz = TOF_X + TOF_CHIP_DX, TOF_Z + TOF_CHIP_DZ
    p = p.cut(bx(TOF_X - TOF_PCB[0] / 2 - 0.25, TOF_X + TOF_PCB[0] / 2 + 0.25, TOF_PCB_Y, PT + 1,
                 TOF_Z - TOF_PCB[1] / 2 - 0.25, TOF_Z + TOF_PCB[1] / 2 + 0.25))
    p = p.cut(cyly(wx, wz, -1, PT + 1, 8))
    p = chamfer_in_box(p, (wx - 5, -0.1, wz - 5), (wx + 5, 0.1, wz + 5), 1.0)
    for dx in (-TOF_HOLE_DX, TOF_HOLE_DX):          # M2 x 4 self-tapping
        p = p.cut(cyly(TOF_X + dx, TOF_Z, TOF_PCB_Y - 2.8, TOF_PCB_Y + 0.1, 1.7))''')

# ---------------- cabinet: RDM6300 end cradles
sub('''    # ---- back wall
    yb0, yb1 = CY1 - T - 1, CY1 + 1''', '''    # RDM6300 end cradles: 1.2 mm ledges under the short ends (clear of the header pins)
    rx, ry = RDM_C
    hy = RDM_PCB[1] / 2
    for sy in (-1, 1):
        y_in, y_out = ry + sy * (hy - 1.2), ry + sy * (hy + 3.0)
        cr = bx(rx - 6, rx + 6, min(y_in, y_out), max(y_in, y_out), T - 0.5, RDM_Z0 + 3.0)
        cr = cr.cut(bx(rx - 7, rx + 7, ry - hy - 0.2, ry + hy + 0.2, RDM_Z0, RDM_Z0 + 4))
        cr = cr.edges("|Z").chamfer(1.0)
        body = body.union(cr)

    # ---- back wall
    yb0, yb1 = CY1 - T - 1, CY1 + 1''')

# ---------------- reference parts: vendor STEPs for both boards
sub('''    r["ref_vl53l0x"] = bx(TOF_X - 12.5, TOF_X + 12.5, PT - 1.7, PT + 0.3, TOF_Z - 5.35, TOF_Z + 5.35)''',
    '''    # VL53L0X: STEP +Z (chip side) -> -Y (looking at the cat), STEP Y -> up
    r["ref_vl53l0x"] = (_step("vl53l0x_tof.step").rotate((0, 0, 0), (1, 0, 0), 90)
                        .translate((TOF_X, TOF_PCB_Y, TOF_Z)))
    # RDM6300 reader: STEP already Z-up, long axis along Y
    r["ref_rdm6300_board"] = _step("rdm6300.step").translate((RDM_C[0], RDM_C[1], RDM_Z0 + RDM_PCB[2]))''')

open(p, "w", encoding="utf-8").write(s)
print("patched")
