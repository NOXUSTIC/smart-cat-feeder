"""Laser-cut flat parts (v8) in 3 mm MDF / plywood, for the printed v8 cabinet.

  python tools/laser_panels.py [--kerf 0.15] [--sheet 600x400]

Replaces these printed parts with flat laser-cut ones (everything else stays printed):
  front_panel_lower + front_panel_upper -> FP   one piece, full height (no split needed on a laser bed)
  electronics_lid                        -> EL + C1/C2 (2-layer collar round the cable hole)
  bowl_shelf                             -> S1 + S2 (2 layers glued = 6 mm) + B1/B2 (load-cell riser, 2 layers)
  platform_top_far + platform_top_near   -> P1 + P2 (2 layers glued = 6 mm, one piece 200 x 340)

Heights are kept where they matter: the 1 kg cell still sits at Z 68 (6 mm shelf + 6 mm riser), the platform
top's underside stays at Z 38.2 (so the printed base, spacer and overload stops are unchanged; the walking
surface is 3.5 mm higher). The front panel's back face stays at Y 2.5; it is 0.5 mm thicker toward the cat.
Outputs in output/laser_panels: sheet_<n>_<WxH>.svg/.dxf (red = cut, blue = engrave), preview, 3D clash check,
README.  Labels are engraved on faces that end up hidden.
"""
import argparse, os, sys
import numpy as np
from shapely.geometry import Polygon, Point, box as sbox
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import cat_feeder as cf  # noqa: E402
import cadquery as cq  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--kerf", type=float, default=0.15, help="full kerf, mm (3 mm MDF: 0.12-0.2)")
ap.add_argument("--sheet", default="600x400")
ap.add_argument("--no-check", action="store_true", help="skip the 3D clash check (slow)")
args = ap.parse_args()
KERF, S = args.kerf, 3.0                      # sheet thickness
SW, SH = (float(v) for v in args.sheet.lower().split("x"))
OUT = os.path.join(HERE, "output", "laser_panels")
os.makedirs(OUT, exist_ok=True)


def R(x0, y0, x1, y1):
    return sbox(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def C(x, y, d):
    return Point(x, y).buffer(d / 2, quad_segs=16)


def poly(pts):
    return Polygon([tuple(p) for p in pts])


def rrect(x0, y0, x1, y1, r):
    return R(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=12)


class Part:
    """shape: 2D in world coords of its plane. plane: 'XZ' (front panel, seen from the cat) or 'XY' (seen from
    above). z0/y0: where the sheet sits. engrave_down: labels go on the underside / back (drawing is mirrored)."""
    def __init__(self, label, name, shape, plane, pos, qty=1, engrave_back=False, texts=()):
        self.label, self.name, self.shape, self.plane, self.pos, self.qty = label, name, shape, plane, pos, qty
        self.engrave_back = engrave_back
        self.texts = list(texts)              # (x, y, size, text) in world-plane coords

    def drawing(self, g):
        return affinity.scale(g, -1, 1, origin=(0, 0)) if self.engrave_back else g

    def draw_shape(self):
        return self.drawing(self.shape)

    def draw_texts(self):
        return [((-x if self.engrave_back else x), y, sz, s) for x, y, sz, s in self.texts]


PARTS = []

# ------------------------------------------------------------------ FP front panel, (x, z) seen from the cat
hx = cf.HW - cf.CF + cf.PT                          # 85.5: same width as the printed panel's back face
fp = R(-hx, 0, hx, cf.H)
fp = fp.difference(rrect(-cf.OPEN_W / 2, cf.OPEN_ZC - cf.OPEN_H / 2, cf.OPEN_W / 2, cf.OPEN_ZC + cf.OPEN_H / 2,
                         cf.OPEN_R))
wx, wz = cf.TOF_X + cf.TOF_CHIP_DX, cf.TOF_Z + cf.TOF_CHIP_DZ
fp = fp.difference(C(wx, wz, 8.0))                                   # VL53L0X window
for dx in (-cf.TOF_HOLE_DX, cf.TOF_HOLE_DX):
    fp = fp.difference(C(cf.TOF_X + dx, cf.TOF_Z, 3.2))              # M3 through, nut as the 1.2 mm standoff
fp = fp.difference(R(cf.OLED_X - 11.3, cf.OLED_Z + 3 - 6.1, cf.OLED_X + 11.3, cf.OLED_Z + 3 + 6.1))  # OLED window
for dx in (-11.75, 11.75):
    for dz in (-11.9, 11.9):
        fp = fp.difference(C(cf.OLED_X + dx, cf.OLED_Z + dz, 2.2))  # M2 through, nut as the standoff
for s in (-1, 1):
    for zc in (15.0, cf.H - 13.0):
        fp = fp.difference(C(s * 76, zc, 3.2))
    for zc in cf.PANEL_MID_Z:
        fp = fp.difference(C(s * cf.PANEL_MID_X, zc, 3.2))
    fp = fp.difference(C(s * 50, 20, 3.2))                           # platform lug bolts
PARTS.append(Part("FP", "front panel", fp, "XZ", cf.PT, engrave_back=True,
                  texts=[(0, 40, 5, "FP front panel - INSIDE"), (0, 32, 3.5, "this face toward the bowl")]))

# ------------------------------------------------------------------ EL electronics lid + C collar, (x, y) from above
g = 0.25
yb, xh, cb = cf.CY1 - cf.T - g, cf.HW - cf.T - g, 12.0
el = poly([(-xh, cf.BAY_Y0 + g), (xh, cf.BAY_Y0 + g), (xh, yb - cb), (xh - cb, yb), (-xh + cb, yb), (-xh, yb - cb)])
cable = R(-8, 153, 8, 163)
el = el.difference(cable)
for xs, y in ((-1, cf.BAY_Y0 + 10), (-1, 178), (1, cf.GX_Y + 19), (1, 178)):
    el = el.difference(C(xs * (cf.HW - cf.T - 4), y, 3.2))
PARTS.append(Part("EL", "electronics lid", el, "XY", cf.BAY_Z1,
                  texts=[(0, 110, 5, "EL electronics lid - TOP"), (0, 102, 3.5, "cable hole at the back")]))
collar = R(-10.5, 150.5, 10.5, 165.5).difference(cable)
PARTS.append(Part("C", "cable collar (glue 2 on the lid)", collar, "XY", cf.BAY_Z1 + S, qty=2))

# ------------------------------------------------------------------ S1/S2 bowl shelf (2 layers) + B riser, from above
shelf = poly(cf.oct_pts(-96, 96, 6, 165, 19, 4))
shelf = shelf.difference(R(-8, 150, 8, 170))                         # 1 kg cell cable
for x in cf.C1_HOLES_FIX:
    shelf = shelf.difference(C(x, cf.BOWL_Y, 4.5))                  # M4 up into the cell
for s in (-1, 1):
    for y in (40, 150):
        shelf = shelf.difference(C(s * (cf.HW - cf.T - 4), y, 3.2))   # M3 x 12 into the cabinet rails
for x, y, _, _ in cf._nfc_pts():
    shelf = shelf.difference(C(x, y, 3.2))                           # NFC holder: M3 x 16 + nut on top
PARTS.append(Part("S1", "bowl shelf, lower layer", shelf, "XY", cf.SH_Z,
                  texts=[(-50, 100, 5, "S1 shelf LOWER"), (-50, 92, 3.5, "glue S2 on this face")]))
PARTS.append(Part("S2", "bowl shelf, upper layer", shelf, "XY", cf.SH_Z + S,
                  texts=[(-50, 100, 5, "S2 shelf UPPER"), (-50, 92, 3.5, "riser B goes on the block outline"),
                         (-50, 84, 3.5, "front (cat side)  v")]))
blk = R(12, cf.BOWL_Y - 10, 43, cf.BOWL_Y + 10)
PARTS[-1].outline = blk                                              # engraved outline: where the riser goes
riser = blk
for x in cf.C1_HOLES_FIX:
    riser = riser.difference(C(x, cf.BOWL_Y, 4.5))
PARTS.append(Part("B", "load-cell riser (2 layers)", riser, "XY", cf.SH_Z + 2 * S, qty=2))

# ------------------------------------------------------------------ P1/P2 platform top (2 layers), from above
ptop = poly(cf.oct_pts(*cf.P_SPEC))
p_lo = ptop.difference(unary_union([C(x, cf.PC_Y, 4.5) for x in cf.C10_HOLES_FREE]))
p_hi = ptop.difference(unary_union([C(x, cf.PC_Y, 8.6) for x in cf.C10_HOLES_FREE]))   # M4 heads sink in
keyholes = unary_union([C(x, y, cf.STOP_KEY_HOLE) for x, y in cf.POSTS])   # hex key to the corner-stop screws
p_lo, p_hi = p_lo.difference(keyholes), p_hi.difference(keyholes)
PARTS.append(Part("P1", "platform top, lower layer", p_lo, "XY", cf.PTOP_Z0,
                  texts=[(0, -240, 6, "P1 platform LOWER"), (0, -250, 4, "glue P2 on this face"),
                         (0, -30, 4, "front panel side  ^")]))
PARTS.append(Part("P2", "platform top, upper layer (walking surface)", p_hi, "XY", cf.PTOP_Z0 + S, engrave_back=True,
                  texts=[(0, -240, 6, "P2 platform UPPER - underside"), (0, -250, 4, "front panel side  ^")]))


# ------------------------------------------------------------------ kerf, nesting, export
def comp(geom):
    return geom.buffer(KERF / 2, join_style=2, mitre_limit=3.0) if KERF > 0 else geom


def rings(geom):
    for p in ([geom] if geom.geom_type == "Polygon" else list(geom.geoms)):
        yield list(p.exterior.coords)
        for i in p.interiors:
            yield list(i.coords)


inst = [p for p in PARTS for _ in range(p.qty)]
GAP, MARG = 5.0, 6.0
from rectpack import newPacker, MaxRectsBssf, SORT_AREA  # noqa: E402
pk = newPacker(rotation=True, pack_algo=MaxRectsBssf, sort_algo=SORT_AREA)
base = []
for i, p in enumerate(inst):
    x0, y0, x1, y1 = comp(p.draw_shape()).bounds
    base.append((x1 - x0, y1 - y0))
    if max(x1 - x0, y1 - y0) > max(SW, SH) - 2 * MARG or min(x1 - x0, y1 - y0) > min(SW, SH) - 2 * MARG:
        sys.exit(f"{p.label} ({x1 - x0:.0f} x {y1 - y0:.0f}) does not fit a {SW:.0f} x {SH:.0f} sheet")
    pk.add_rect(x1 - x0 + GAP, y1 - y0 + GAP, rid=i)
for _ in inst:
    pk.add_bin(SW - 2 * MARG + GAP, SH - 2 * MARG + GAP)
pk.pack()
sheets = {}
for b_i, x, y, w, h, rid in pk.rect_list():
    p = inst[rid]
    rot = abs((w - GAP) - base[rid][0]) > 0.01
    gm = affinity.rotate(comp(p.draw_shape()), 90, origin=(0, 0)) if rot else comp(p.draw_shape())
    bx0, by0, _, _ = gm.bounds
    sheets.setdefault(b_i, []).append((p, rot, MARG + x - bx0, MARG + y - by0))
sheets = [sheets[k] for k in sorted(sheets)]
assert sum(len(s) for s in sheets) == len(inst), "some parts were not placed"


def place(gm, rot, dx, dy):
    return affinity.translate(affinity.rotate(gm, 90, origin=(0, 0)) if rot else gm, dx, dy)


def place_pt(x, y, rot, dx, dy):
    X, Y = (-y, x) if rot else (x, y)
    return X + dx, Y + dy


def entry_geo(p, rot, dx, dy):
    cut = list(rings(place(comp(p.draw_shape()), rot, dx, dy)))
    score = []
    if getattr(p, "outline", None) is not None:
        score.append(list(place(p.drawing(p.outline), rot, dx, dy).exterior.coords))
    txt = [(*place_pt(x, y, rot, dx, dy), sz, s) for x, y, sz, s in p.draw_texts()]
    if not txt:
        c = p.draw_shape().representative_point()
        txt = [(*place_pt(c.x, c.y, rot, dx, dy), 4, p.label)]
    return cut, score, txt


def svg(path, w, h, entries):
    L = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.1f}mm" height="{h:.1f}mm" viewBox="0 0 {w:.3f} {h:.3f}">']
    fy = lambda y: h - y
    for p, rot, dx, dy in entries:
        cut, score, txt = entry_geo(p, rot, dx, dy)
        for rg in cut:
            L.append('<path d="M ' + " L ".join(f"{x:.3f},{fy(y):.3f}" for x, y in rg) + ' Z" fill="none" stroke="#FF0000" stroke-width="0.05"/>')
        for ln in score:
            L.append('<path d="M ' + " L ".join(f"{x:.3f},{fy(y):.3f}" for x, y in ln) + '" fill="none" stroke="#0000FF" stroke-width="0.05"/>')
        for X, Y, sz, s in txt:
            tr = f' transform="rotate(-90 {X:.2f} {fy(Y):.2f})"' if rot else ""
            L.append(f'<text x="{X:.2f}" y="{fy(Y):.2f}" font-family="Arial" font-size="{sz}" fill="#0000FF" text-anchor="middle"{tr}>{s}</text>')
    L.append("</svg>")
    open(path, "w", encoding="utf-8").write("\n".join(L))


def dxf(path, entries):
    import ezdxf
    doc = ezdxf.new("R2010"); doc.units = ezdxf.units.MM
    doc.layers.add("CUT", color=1); doc.layers.add("ENGRAVE", color=5)
    msp = doc.modelspace()
    for p, rot, dx, dy in entries:
        cut, score, txt = entry_geo(p, rot, dx, dy)
        for rg in cut:
            msp.add_lwpolyline(rg, close=True, dxfattribs={"layer": "CUT"})
        for ln in score:
            msp.add_lwpolyline(ln, dxfattribs={"layer": "ENGRAVE"})
        for X, Y, sz, s in txt:
            msp.add_text(s, height=sz, rotation=90 if rot else 0, dxfattribs={"layer": "ENGRAVE"}).set_placement(
                (X, Y), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
    doc.saveas(path)


tag = f"{SW:.0f}x{SH:.0f}"
for f in os.listdir(OUT):
    if f.startswith("sheet_") and tag in f:
        os.remove(os.path.join(OUT, f))
for i, sh in enumerate(sheets, 1):
    svg(os.path.join(OUT, f"sheet_{i}_{tag}.svg"), SW, SH, sh)
    dxf(os.path.join(OUT, f"sheet_{i}_{tag}.dxf"), sh)

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
fig, axs = plt.subplots(len(sheets), 1, figsize=(10, 6.8 * len(sheets) * SH / 400 * 400 / SH + 0.0))
axs = np.atleast_1d(axs)
for ax, (i, sh) in zip(axs, enumerate(sheets, 1)):
    ax.add_patch(plt.Rectangle((0, 0), SW, SH, fill=False, color="#888"))
    for p, rot, dx, dy in sh:
        cut, score, txt = entry_geo(p, rot, dx, dy)
        for rg in cut:
            ax.plot(*zip(*rg), color="red", lw=0.6)
        for ln in score:
            ax.plot(*zip(*ln), color="blue", lw=0.5)
        c = place(p.draw_shape(), rot, dx, dy).representative_point()
        ax.text(c.x, c.y, p.label, fontsize=9, color="blue", ha="center", va="center")
    ax.set_xlim(-10, SW + 10); ax.set_ylim(-10, SH + 10); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(f"Flat parts, sheet {i} of {len(sheets)}  ({tag} mm, 3 mm MDF)  red = cut, blue = engrave", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(OUT, f"sheets_preview_{tag}.png"), dpi=120); plt.close(fig)

area = sum(p.shape.area * p.qty for p in PARTS)
print(f"{len(inst)} pieces on {len(sheets)} sheet(s) of {tag}; parts area {area / 1e6:.3f} m2")
for p in PARTS:
    x0, y0, x1, y1 = p.shape.bounds
    print(f"  {p.label:3s} {p.name:44s} {x1 - x0:6.1f} x {y1 - y0:6.1f}  qty {p.qty}")


# ------------------------------------------------------------------ 3D: put every piece where it goes, check clashes
def solid(p):
    sh = p.shape
    wp = cq.Workplane("XY").polyline(list(sh.exterior.coords)[:-1]).close().extrude(S)
    for h in sh.interiors:
        wp = wp.cut(cq.Workplane("XY").polyline(list(h.coords)[:-1]).close().extrude(S + 2).translate((0, 0, -1)))
    if p.plane == "XZ":           # (x, z) drawn in XY, extruded +Z -> rotate so the extrusion runs toward -Y
        return wp.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, p.pos, 0))
    return wp.translate((0, 0, p.pos))


laser = {}
for p in PARTS:
    laser[f"laser_{p.label}" + ("1" if p.qty > 1 else "")] = solid(p)
    if p.qty > 1:
        laser[f"laser_{p.label}2"] = solid(p).translate((0, 0, S)) if p.plane == "XY" else solid(p)
os.makedirs(os.path.join(OUT, "3d"), exist_ok=True)               # in-place 3D parts, for the renders
for n, s_ in laser.items():
    cq.exporters.export(s_, os.path.join(OUT, "3d", n + ".stl"), tolerance=0.1, angularTolerance=0.2)

if not args.no_check:
    keep = ["cabinet_lower", "cabinet_upper", "roof", "auger_tube", "motor_cover", "cable_duct",
            "platform_base_far", "platform_base_near", "platform_spacer", "bowl_spacer", "bowl_plate",
            "nfc_holder", "nfc_clips", "esp32_tray", "esp32_clips", "expansion_plate"]
    others = {k: cf.PRINT[k]() for k in keep}
    others.update(cf.ref_parts())
    names = list(laser)
    lines_, hits = [], 0
    allsh = {**laser, **others}
    bbs = {n: cf.solid_of(s).BoundingBox() for n, s in allsh.items()}
    for i, a in enumerate(names):
        for b in list(names[i + 1:]) + list(others):
            A, B = bbs[a], bbs[b]
            if (A.xmax < B.xmin or B.xmax < A.xmin or A.ymax < B.ymin or B.ymax < A.ymin
                    or A.zmax < B.zmin or B.zmax < A.zmin):
                continue
            v = cf.solid_of(allsh[a]).intersect(cf.solid_of(allsh[b])).Volume()
            if v > 0.5:
                hits += 1
                lines_.append(f"  CLASH {a:12s} x {b:26s} {v:8.1f} mm3")
    head = f"Laser flat parts in place, checked against {len(others)} printed / reference parts: {hits} clash(es) > 0.5 mm3"
    open(os.path.join(OUT, "clash_check.txt"), "w").write(head + "\n" + "\n".join(lines_) + "\n")
    print(head); print("\n".join(lines_))
