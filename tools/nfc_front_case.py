"""NFC reader case for the front window sill: a case (with the sill clip) and a back cover.

    python tools/nfc_front_case.py            write the STL / STEP files
    python tools/nfc_front_case.py --check    also check the gaps to the feeder and the meshes

Same axes as cat_feeder.py (mm): x across, y = 0 at the cat side of the front panel, z up.
The PN532 stands upright, antenna side against the 0.7 mm front wall, parts side to the back.
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import cadquery as cq
import cat_feeder as cf
bx, cyly = cf.bx, cf.cyly

OUT = os.path.join(ROOT, "final_files", "FINAL_3D_PRINT", "nfc_front")
SILL = cf.OPEN_ZC - cf.OPEN_H / 2                  # top of the window sill
FRONT, FRONT_T = -13.1, 0.7                        # front face, wall the tag reads through
DEPTH = 7.5                                        # 0.4 gap + 2.1 board + 5.0 parts and wires
COVER_T, POST = 1.5, 4.7                           # back cover, posts that hold the board corners
CAV_W, CAV_H, WALL = 44.0, 42.0, 2.0               # board is 42.7 x 40.4
SLOT, LEG, CLIP_H = (-0.3, cf.PT + 0.3), 2.0, 10.0 # slot over the sill, inner leg, clip depth
SLOT_TOP, BRIDGE = SILL + 0.3, 2.7
EAR_X, EAR_R = 27.8, 4.0                           # M3 x 8 pan head, one each side

RIM = FRONT + FRONT_T + DEPTH                      # y of the case's open back
W = CAV_W / 2 + WALL
Z0 = SLOT_TOP + BRIDGE                             # underside of the cover
ZC0, ZC1 = Z0 + WALL, Z0 + WALL + CAV_H            # cavity
Z1, ZM = ZC1 + WALL, (ZC0 + ZC1) / 2


def _ears(y0, y1):
    e = None
    for s in (-1, 1):
        xa, xb = sorted((s * (W - 1), s * EAR_X))
        q = bx(xa, xb, y0, y1, ZM - EAR_R, ZM + EAR_R).union(cyly(s * EAR_X, ZM, y0, y1, 2 * EAR_R))
        e = q if e is None else e.union(q)
    return e


def case():
    zb = SILL - CLIP_H
    c = bx(-W, W, FRONT, RIM, zb, Z1).edges("|Y").fillet(4.0)
    c = c.union(_ears(FRONT, RIM)).faces("<Y").edges().chamfer(0.4)
    c = c.union(bx(-W, W, RIM - 1, SLOT[1] + LEG, zb, Z0)
                .edges("|Y and <Z").fillet(4.0))              # clip block behind the case
    c = c.cut(bx(-W - 1, W + 1, SLOT[0], SLOT[1], zb - 1, SLOT_TOP))
    c = c.cut(bx(-CAV_W / 2, CAV_W / 2, FRONT + FRONT_T, RIM + 0.01, ZC0, ZC1))
    for s in (-1, 1):
        c = c.cut(cyly(s * EAR_X, ZM, RIM - 7.2, RIM + 1, cf.M3_PILOT))
    return c


def cover():
    c = bx(-W, W, RIM, RIM + COVER_T, Z0 + 0.2, Z1).edges("|Y and >Z").fillet(4.0)
    c = c.union(_ears(RIM, RIM + COVER_T))
    g, p = 0.3, 4.5
    for sx in (-1, 1):
        xa, xb = sorted((sx * (CAV_W / 2 - g), sx * (CAV_W / 2 - p)))
        for za, zb in ((ZC0 + g, ZC0 + p), (ZC1 - p, ZC1 - g)):
            c = c.union(bx(xa, xb, RIM - POST, RIM + 0.5, za, zb))
        c = c.cut(cyly(sx * EAR_X, ZM, RIM - 1, RIM + COVER_T + 1, cf.M3_HOLE))
    return c.cut(bx(-4, 4, RIM - 1, RIM + COVER_T + 1, Z0 - 1, ZC0 + 4.5))   # wires


def board():
    """PN532 stand-in: board + the 4.5 mm mode switch."""
    y = FRONT + FRONT_T + 0.4
    return bx(-21.35, 21.35, y, y + 2.1, ZM - 20.2, ZM + 20.2).union(bx(-15, -8, y + 2, y + 6.6, ZM + 8, ZM + 14))


def on_bed(w, back_down):
    w = w.rotate((0, 0, 0), (1, 0, 0), -90 if back_down else 90)
    b = w.val().BoundingBox()
    return w.translate((-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin))


def check():
    import trimesh
    c, k, b = case(), cover(), board()
    v = lambda a, q: sum(a.val().intersect(x).Volume() for x in q.vals())
    print("overlap case/cover %.2f, board/case %.2f, board/cover %.2f" % (v(c, k), v(c, b), v(k, b)))
    o = {n: cf.PRINT[n]() for n in ("front_panel_lower", "bowl_shelf", "bowl_plate", "platform_top_near", "cabinet_lower")}
    o["bowl"] = cf.ref_parts()["ref_bowl"]
    for n, w in o.items():
        print("%-18s case gap %5.1f  cover gap %5.1f  overlap %.2f" % (n, min(c.val().distance(x) for x in w.vals()),
              min(k.val().distance(x) for x in w.vals()), v(c, w) + v(k, w)))
    for n in ("nfc_front_case", "nfc_front_cover"):
        m = trimesh.load(os.path.join(OUT, n + ".stl"))
        print(n, "watertight", m.is_watertight, "bodies", m.body_count, "size", m.extents.round(1), "grams PLA %.0f solid" % (m.volume * 1.24e-3))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    cf.export_stl(on_bed(case(), False), os.path.join(OUT, "nfc_front_case.stl"))
    cf.export_stl(on_bed(cover(), True), os.path.join(OUT, "nfc_front_cover.stl"))
    a = cq.Assembly(name="nfc_front").add(case(), name="case").add(cover(), name="cover")
    a.export(os.path.join(OUT, "nfc_front_assembly.step"))
    print("case x +-%.1f  y %.1f..%.1f  z %.1f..%.1f" % (EAR_X + EAR_R, FRONT, SLOT[1] + LEG, SILL - CLIP_H, Z1))
    if "--check" in sys.argv:
        check()
