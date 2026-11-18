"""Laser-cut hopper in 3 mm CLEAR CAST ACRYLIC (food-safe for dry food once the cement has cured).

  python tools/laser_hopper.py [--kerf 0.12] [--sheet 600x400]

Same shape as the printed hopper: clear outer box 200 x 200 x 200 standing on the roof, a 4-panel funnel inside
(every wall >= 45 deg) down to the 28 x 40 outlet, and a neck that drops through the roof slot into the auger tube.
Outputs in output/laser_hopper: sheet_<n>_<WxH>.svg/.dxf (red = cut, blue = engrave), all_parts.*, preview, README.
"""
import argparse, math, os, sys
import numpy as np
from shapely.geometry import Polygon, Point, box as sbox
from shapely import affinity

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import cat_feeder as cf  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--kerf", type=float, default=0.12, help="full kerf, mm (3 mm cast acrylic: 0.08-0.15)")
ap.add_argument("--sheet", default="600x400")
args = ap.parse_args()
KERF = args.kerf
SW, SH = (float(v) for v in args.sheet.lower().split("x"))
OUT = os.path.join(HERE, "output", "laser_hopper")
os.makedirs(OUT, exist_ok=True)

T = 3.0
W = 2 * cf.HW                     # 200
BOX_H = 200.0                     # hopper height above the roof
FH = cf.FH                        # funnel height 150
Z_ROOF = cf.H + 3.0               # laser roof top (265 + 3)
SLOT_X, SLOT_Y = cf.SLOT_IN       # 28 x 40 outlet
YC = cf.INLET_Y                   # 168
NECK_Z0 = cf.NECK_Z0              # 225 (flush with the bore top)


def R(x0, y0, x1, y1):
    return sbox(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def segs(L, fw=15.0):
    n = max(3, round(L / fw)); n += (n % 2 == 0)
    return [(i * L / n, (i + 1) * L / n, i) for i in range(n)]


class Part:
    def __init__(self, name, shape, qty=1, label=None):
        self.name, self.shape, self.qty = name, shape, qty
        self.label = label or name.split()[0]
        self.score, self.text = [], []


PARTS = []

# ------------------------------------------------------------------ outer box (clear walls)
VS = segs(BOX_H)
front = Part("H1 hopper front wall", R(0, 0, W, BOX_H))
back = Part("H2 hopper back wall", R(0, 0, W, BOX_H))
for p in (front, back):
    for a, b, i in VS:
        if i % 2:
            p.shape = p.shape.difference(R(0, a, T, b)).difference(R(W - T, a, W, b))
front.score.append(R(20, 190, W - 20, 190.01).exterior)                   # fill line
front.text.append((W / 2, 192.5, 4, "FULL"))
front.text.append((W / 2, 8, 4, "H1 FRONT (outside)"))
back.text.append((W / 2, 8, 4, "H2 BACK"))
PARTS += [front, back]
for nm in ("H3 hopper left wall", "H4 hopper right wall"):
    sd = Part(nm, R(0, 0, W, BOX_H))
    for a, b, i in VS:
        if i % 2 == 0:
            sd.shape = sd.shape.difference(R(0, a, T, b)).difference(R(W - T, a, W, b))
    sd.text.append((W / 2, 8, 4, nm.split()[0]))
    PARTS.append(sd)

# ------------------------------------------------------------------ funnel: true shapes of the 4 planar faces
zt, zb = Z_ROOF + FH, Z_ROOF
xi, y0i, y1i = W / 2 - T, T, cf.CY1 - T                      # inner box: X +-97, Y 3..197
FL, FR, BR, BL = (np.array(v, float) for v in ((-xi, y0i, zt), (xi, y0i, zt), (xi, y1i, zt), (-xi, y1i, zt)))
fl, fr, br, bl = (np.array(v, float) for v in ((-SLOT_X / 2, YC - SLOT_Y / 2, zb), (SLOT_X / 2, YC - SLOT_Y / 2, zb),
                                                 (SLOT_X / 2, YC + SLOT_Y / 2, zb), (-SLOT_X / 2, YC + SLOT_Y / 2, zb)))


def true_shape(P):
    P = [np.asarray(p) for p in P]
    u = P[1] - P[0]; u /= np.linalg.norm(u)
    n = np.cross(P[1] - P[0], P[3] - P[0]); n /= np.linalg.norm(n)
    v = np.cross(n, u)
    pts = [(float(np.dot(p - P[0], u)), float(np.dot(p - P[0], v))) for p in P]
    poly = Polygon(pts)
    if not poly.is_valid or poly.area <= 0:
        poly = Polygon(pts[::-1])
    planar = max(abs(float(np.dot(p - P[0], n))) for p in P)
    return poly, planar


FACES = [("F1 funnel front", [FL, FR, fr, fl]), ("F2 funnel back", [BR, BL, bl, br]),
         ("F3 funnel left", [BL, FL, fl, bl]), ("F4 funnel right", [FR, BR, br, fr])]
slopes = {}
for nm, P in FACES:
    poly, planar = true_shape(P)
    assert planar < 1e-6, (nm, planar)
    top_mid = (P[0] + P[1]) / 2; bot_mid = (P[2] + P[3]) / 2
    run = math.hypot(*(top_mid - bot_mid)[:2]); drop = top_mid[2] - bot_mid[2]
    slopes[nm] = math.degrees(math.atan2(drop, run))
    pt = Part(nm, poly)
    c = poly.representative_point()
    pt.text.append((c.x, c.y, 4, f"{nm.split()[0]} {slopes[nm]:.0f} deg  (inside face up)"))
    PARTS.append(pt)

# ------------------------------------------------------------------ neck (through the roof slot into the tube)
NH = zb - NECK_Z0                                                    # 43
nl = Part("N1 neck long wall", R(0, 0, SLOT_Y + 2 * T, NH), qty=2, label="N1")
ns = Part("N2 neck short wall", R(0, 0, SLOT_X, NH), qty=2, label="N2")
PARTS += [nl, ns]

# ------------------------------------------------------------------ lid
lid = Part("L1 hopper lid", Polygon([(8, 0), (W - 8, 0), (W, 8), (W, W - 8), (W - 8, W), (8, W), (0, W - 8), (0, 8)]))
lid.text.append((W / 2, 20, 4, "L1 LID"))
g = 0.4
lip = Part("L2 lid locating plate", R(0, 0, W - 2 * T - 2 * g, W - 2 * T - 2 * g))
lip.text.append(((W - 2 * T) / 2, 20, 4, "L2 (glue under L1, centred)"))
hd = Part("L3 handle layer", Polygon([(6, 0), (54, 0), (60, 6), (60, 14), (0, 14), (0, 6)]), qty=3, label="L3")
PARTS += [lid, lip, hd]

# ------------------------------------------------------------------ kerf, nest, export (same scheme as tools/laser.py)
def comp(geom):
    return geom.buffer(KERF / 2, join_style=2, mitre_limit=3.0) if KERF > 0 else geom


def rings(geom):
    for p in ([geom] if geom.geom_type == "Polygon" else list(geom.geoms)):
        yield list(p.exterior.coords)
        for i in p.interiors:
            yield list(i.coords)


def lines(gm):
    if gm.geom_type in ("LineString", "LinearRing"):
        yield list(gm.coords)
    elif hasattr(gm, "geoms"):
        for q in gm.geoms:
            yield from lines(q)


inst = [p for p in PARTS for _ in range(p.qty)]
GAP, MARG = 4.0, 6.0
from rectpack import newPacker, MaxRectsBssf, SORT_AREA
pk = newPacker(rotation=True, pack_algo=MaxRectsBssf, sort_algo=SORT_AREA)
base = []
for i, p in enumerate(inst):
    x0, y0, x1, y1 = comp(p.shape).bounds
    base.append((x1 - x0, y1 - y0))
    pk.add_rect(x1 - x0 + GAP, y1 - y0 + GAP, rid=i)
for _ in inst:
    pk.add_bin(SW - 2 * MARG + GAP, SH - 2 * MARG + GAP)
pk.pack()
sheets = {}
for b_i, x, y, w, h, rid in pk.rect_list():
    p = inst[rid]
    rot = abs((w - GAP) - base[rid][0]) > 0.01
    gm = affinity.rotate(comp(p.shape), 90, origin=(0, 0)) if rot else comp(p.shape)
    bx0, by0, _, _ = gm.bounds
    sheets.setdefault(b_i, []).append((p, rot, MARG + x - bx0, MARG + y - by0))
sheets = [sheets[k] for k in sorted(sheets)]


def place(gm, rot, dx, dy):
    return affinity.translate(affinity.rotate(gm, 90, origin=(0, 0)) if rot else gm, dx, dy)


def place_pt(x, y, rot, dx, dy):
    return ((-y, x) if rot else (x, y))[0] + dx, ((-y, x) if rot else (x, y))[1] + dy


def svg(path, w, h, entries):
    L = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.1f}mm" height="{h:.1f}mm" viewBox="0 0 {w:.3f} {h:.3f}">']
    fy = lambda y: h - y
    for p, rot, dx, dy in entries:
        for rg in rings(place(comp(p.shape), rot, dx, dy)):
            L.append('<path d="M ' + " L ".join(f"{x:.3f},{fy(y):.3f}" for x, y in rg) + ' Z" fill="none" stroke="#FF0000" stroke-width="0.05"/>')
        for sg in p.score:
            for ln in lines(place(sg, rot, dx, dy)):
                L.append('<path d="M ' + " L ".join(f"{x:.3f},{fy(y):.3f}" for x, y in ln) + '" fill="none" stroke="#0000FF" stroke-width="0.05"/>')
        txt = p.text or [(*place_pt(0, 0, False, 0, 0), 3, p.label)]
        if not p.text:
            c = p.shape.representative_point(); txt = [(c.x, c.y, 3, p.label)]
        for x, y, sz, s in txt:
            X, Y = place_pt(x, y, rot, dx, dy)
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
        for rg in rings(place(comp(p.shape), rot, dx, dy)):
            msp.add_lwpolyline(rg, close=True, dxfattribs={"layer": "CUT"})
        for sg in p.score:
            for ln in lines(place(sg, rot, dx, dy)):
                msp.add_lwpolyline(ln, dxfattribs={"layer": "ENGRAVE"})
        for x, y, sz, s in p.text:
            X, Y = place_pt(x, y, rot, dx, dy)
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
flat, x = [], 0.0
for p in PARTS:
    x0, y0, x1, y1 = comp(p.shape).bounds
    flat.append((p, False, x - x0, -y0)); x += (x1 - x0) + 15
dxf(os.path.join(OUT, "all_parts.dxf"), flat)
svg(os.path.join(OUT, "all_parts.svg"), x + 10, 230, flat)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, axs = plt.subplots(len(sheets), 1, figsize=(10, 6.8 * len(sheets)))
axs = np.atleast_1d(axs)
for ax, (i, sh) in zip(axs, enumerate(sheets, 1)):
    ax.add_patch(plt.Rectangle((0, 0), SW, SH, fill=False, color="#888"))
    for p, rot, dx, dy in sh:
        for rg in rings(place(comp(p.shape), rot, dx, dy)):
            ax.plot(*zip(*rg), color="red", lw=0.6)
        for sg in p.score:
            for ln in lines(place(sg, rot, dx, dy)):
                ax.plot(*zip(*ln), color="blue", lw=0.5)
        c = place(p.shape, rot, dx, dy).representative_point()
        ax.text(c.x, c.y, p.label, fontsize=8, color="blue", ha="center", va="center")
    ax.set_xlim(-10, SW + 10); ax.set_ylim(-10, SH + 10); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(f"Hopper sheet {i} of {len(sheets)}  ({tag} mm, 3 mm clear cast acrylic)  red = cut, blue = engrave", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(OUT, f"sheets_preview_{tag}.png"), dpi=120); plt.close(fig)

# 3D check: draw the assembled panels
fig = plt.figure(figsize=(8, 8)); ax = fig.add_subplot(projection="3d")
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
quads = [[FL, FR, fr, fl], [BR, BL, bl, br], [BL, FL, fl, bl], [FR, BR, br, fr]]
ax.add_collection3d(Poly3DCollection(quads, facecolors="#7fb3d5", edgecolors="k", alpha=0.6))
o = W / 2
box = [[(-o, 0, zb), (o, 0, zb), (o, 0, zb + BOX_H), (-o, 0, zb + BOX_H)], [(-o, W, zb), (o, W, zb), (o, W, zb + BOX_H), (-o, W, zb + BOX_H)],
       [(-o, 0, zb), (-o, W, zb), (-o, W, zb + BOX_H), (-o, 0, zb + BOX_H)], [(o, 0, zb), (o, W, zb), (o, W, zb + BOX_H), (o, 0, zb + BOX_H)]]
ax.add_collection3d(Poly3DCollection(box, facecolors="#d6eaf8", edgecolors="#5d6d7e", alpha=0.12))
nx, ny0, ny1 = SLOT_X / 2, YC - SLOT_Y / 2, YC + SLOT_Y / 2
neck = [[(-nx, ny0, NECK_Z0), (nx, ny0, NECK_Z0), (nx, ny0, zb), (-nx, ny0, zb)], [(-nx, ny1, NECK_Z0), (nx, ny1, NECK_Z0), (nx, ny1, zb), (-nx, ny1, zb)],
        [(-nx, ny0, NECK_Z0), (-nx, ny1, NECK_Z0), (-nx, ny1, zb), (-nx, ny0, zb)], [(nx, ny0, NECK_Z0), (nx, ny1, NECK_Z0), (nx, ny1, zb), (nx, ny0, zb)]]
ax.add_collection3d(Poly3DCollection(neck, facecolors="#f5b041", edgecolors="k", alpha=0.8))
ax.set_xlim(-110, 110); ax.set_ylim(-10, 210); ax.set_zlim(NECK_Z0 - 5, zb + BOX_H + 5); ax.set_box_aspect((220, 220, BOX_H + 50))
ax.view_init(22, -60); ax.set_title("Acrylic hopper: box (pale), funnel (blue), neck (orange)")
fig.savefig(os.path.join(OUT, "hopper_3d_check.png"), dpi=110); plt.close(fig)

info = ["ACRYLIC HOPPER - LASER CUT", "=" * 26,
        f"Material: 3 mm CLEAR CAST acrylic (not extruded - cast cuts cleaner and cements better). Kerf {KERF} mm.",
        f"Sheets: {len(sheets)} x {tag} mm.  Red = cut, blue = engrave (labels, FULL line).",
        "Re-run with your kerf / bed:  python tools/laser_hopper.py --kerf 0.1 --sheet 900x600", "",
        "PARTS"]
for p in PARTS:
    x0, y0, x1, y1 = p.shape.bounds
    info.append(f"  {p.name:26s} {x1 - x0:6.1f} x {y1 - y0:6.1f}  qty {p.qty}")
info += ["", "FUNNEL SLOPES (kibble needs >= 45 deg): " + ", ".join(f"{k.split()[0]} {v:.0f} deg" for k, v in slopes.items()), "",
         "ASSEMBLY (acrylic cement, e.g. Weld-On 3 / 4 or Tensol 12; peel the film only at the joints)",
         " 1. Box: cement H1-H4 at the finger joints, standing on a flat surface. Labels/engraving on the OUTSIDE.",
         " 2. Neck: cement N2 between the two N1 walls -> 28 x 40 inside, 34 x 46 outside, 43 mm tall.",
         " 3. Funnel: tape F1-F4 together on their INSIDE faces (labels up) along the slanted edges, fold up so the",
         "    small ends form the 28 x 40 opening, sit it on the neck, run cement along every seam (thick cement",
         "    e.g. Weld-On 16 fills the small V gaps). Check the neck sits square under the opening.",
         " 4. Lower the funnel into the box: its top edges meet the box walls 150 mm above the bottom; cement all round.",
         "    The neck sticks out 43 mm below the box bottom and drops through the roof slot into the auger tube.",
         " 5. Lid: cement L2 centred under L1, and the 3 L3 layers stacked as a handle on top.",
         " 6. Let the cement cure 48 h, wash with warm soapy water, and run a bead of FOOD-GRADE silicone along the",
         "    inside funnel/neck seams so no food gets trapped.",
         "The hopper sits loose on the roof (neck in the slot). The printed hopper.stl is no longer needed."]
open(os.path.join(OUT, "HOPPER_README.txt"), "w", encoding="utf-8").write("\n".join(info))
print(f"{len(inst)} pieces on {len(sheets)} sheet(s) of {tag}; slopes:", {k.split()[0]: round(v, 1) for k, v in slopes.items()})
for p in PARTS:
    x0, y0, x1, y1 = p.shape.bounds
    print(f"  {p.name:26s} {x1 - x0:6.1f} x {y1 - y0:6.1f}  qty {p.qty}")
