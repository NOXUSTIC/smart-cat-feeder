"""Laser-cut hopper (v8) in 3 mm CLEAR CAST ACRYLIC (food-safe for dry food once the cement has cured).

  python tools/laser_hopper.py [--kerf 0.12] [--sheet 600x400]

Same shape as the printed v8 hopper (geometry in tools/hopper_v8.py): 8 clear walls on the cabinet's chamfered
outline, 150 mm tall, an 8-face funnel down to the 28 x 40 outlet, and a 12 mm neck that stands in the printed
hopper_adapter (in the roof slot, on the auger-tube riser).
Outputs in output/laser_hopper: sheet_<n>_<WxH>.svg/.dxf (red = cut, blue = engrave), all_parts.*, preview,
hopper_adapter.stl, README.
"""
import argparse, math, os, sys
import numpy as np
from shapely.geometry import Polygon, Point, box as sbox  # noqa: F401
from shapely import affinity

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
import cat_feeder as cf  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--kerf", type=float, default=0.12, help="full kerf, mm (3 mm cast acrylic: 0.08-0.15)")
ap.add_argument("--sheet", default="600x400")
ap.add_argument("--only", default="", help="cut only parts whose label starts with these, e.g. L (lid) or W,F")
ap.add_argument("--prefix", default="", help="file-name prefix for an --only run, e.g. lid_")
args = ap.parse_args()
KERF = args.kerf
SW, SH = (float(v) for v in args.sheet.lower().split("x"))
OUT = os.path.join(HERE, "output", "laser_hopper")
os.makedirs(OUT, exist_ok=True)

import hopper_v8 as hv  # noqa: E402
from shapely.geometry import Polygon as _P

T = hv.T
BOX_H = hv.BOX_H


def R(x0, y0, x1, y1):
    return sbox(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


class Part:
    def __init__(self, name, shape, qty=1, label=None):
        self.name, self.shape, self.qty = name, shape, qty
        self.label = label or name.split()[0]
        self.score, self.text = [], []


PARTS = []

# ------------------------------------------------------------------ walls: 8 panels round the octagon (butt joints)
for i, (nm, w) in enumerate(hv.walls(), 1):
    p = Part(f"W{i} wall {nm}", R(0, 0, w, BOX_H), label=f"W{i}")
    p.text.append((w / 2, 6, 3.5 if w > 40 else 2.5, f"W{i}" + (" (outside)" if w > 40 else "")))
    if i == 1:
        p.score.append(R(15, BOX_H - 8, w - 15, BOX_H - 7.99).exterior)       # fill line
        p.text.append((w / 2, BOX_H - 5.5, 3.5, "FULL"))
    PARTS.append(p)

# ------------------------------------------------------------------ funnel: true shapes of the 8 planar faces
slopes = {}
for nm, P3 in hv.funnel_faces():
    pts, planar = hv.true_shape(P3)
    assert planar < 1e-6, (nm, planar)
    slopes[nm] = hv.steepness(P3)
    poly = _P(pts)
    pt = Part(nm, poly)
    c = poly.representative_point()
    pt.text.append((c.x, c.y, 3.5 if poly.area > 8000 else 2.5, f"{nm.split()[0]} {slopes[nm]:.0f} deg"))
    pt.text.append((c.x, c.y - 6, 2.5, "inside face up"))
    PARTS.append(pt)

# ------------------------------------------------------------------ neck (stands in the printed adapter socket)
nl = Part("N1 neck long wall", R(0, 0, hv.NECK_OUT[1], hv.NH), qty=2, label="N1")
ns = Part("N2 neck short wall", R(0, 0, hv.SLOT_X, hv.NH), qty=2, label="N2")
PARTS += [nl, ns]

# ------------------------------------------------------------------ lid (same octagon as the cabinet)
# handle: 3 layers (L3) cemented side by side = a 9 mm fin, 14 mm tall, 60 long; two tabs drop into
# two slots in the centre of L1 (tabs = lid thickness, so they stop on L2 underneath)
HANDLE_L, HANDLE_H = 60.0, 14.0
TABS = ((12.0, 22.0), (38.0, 48.0))                  # along the handle, from its left end
SLOT_CLR = 0.1                                       # per side, on top of the kerf compensation
LID_C = (0.0, cf.CY1 / 2)                            # lid centre (cabinet coords)
lid_shape = _P([tuple(q) for q in cf.PLAN])
for a, b in TABS:
    x0 = LID_C[0] - HANDLE_L / 2
    lid_shape = lid_shape.difference(R(x0 + a - SLOT_CLR, LID_C[1] - 1.5 * T - SLOT_CLR,
                                       x0 + b + SLOT_CLR, LID_C[1] + 1.5 * T + SLOT_CLR))
lid = Part("L1 hopper lid", lid_shape)
lid.text.append((0, 20, 4, "L1 LID (top)"))
lid.text.append((0, LID_C[1] - 12, 3, "handle slots"))
lip = Part("L2 lid locating plate", _P([tuple(q) for q in cf.oct_inset(cf.PLAN_SPEC, T + 0.4)]))
lip.text.append((0, 25, 4, "L2 (cement under L1, centred)"))
hd_pts = [(6, 0)]
for a, b in TABS:
    hd_pts += [(a, 0), (a, -T), (b, -T), (b, 0)]
hd_pts += [(54, 0), (60, 6), (60, HANDLE_H), (0, HANDLE_H), (0, 6)]
hd = Part("L3 handle layer", _P(hd_pts), qty=3, label="L3")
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


if args.only:
    PARTS = [p for p in PARTS if p.label.startswith(tuple(args.only.split(",")))]
PRE = args.prefix or ("" if not args.only else args.only.replace(",", "") + "_")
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
    if f.startswith(PRE + "sheet_") and tag in f:
        os.remove(os.path.join(OUT, f))
for i, sh in enumerate(sheets, 1):
    svg(os.path.join(OUT, f"{PRE}sheet_{i}_{tag}.svg"), SW, SH, sh)
    dxf(os.path.join(OUT, f"{PRE}sheet_{i}_{tag}.dxf"), sh)
if not args.only:                        # the full part list, only for a complete run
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
fig.tight_layout(); fig.savefig(os.path.join(OUT, f"{PRE}sheets_preview_{tag}.png"), dpi=120); plt.close(fig)
if args.only:
    print(f"{len(inst)} pieces on {len(sheets)} sheet(s) of {tag} -> {PRE}sheet_*_{tag}")
    sys.exit(0)

hv.check_3d(os.path.join(OUT, "hopper_3d_check.png"), "Acrylic hopper v8")
hv.export_adapter(os.path.join(OUT, "hopper_adapter.stl"))

valleys = hv.valley_angles()
info = ["ACRYLIC HOPPER v8 - LASER CUT", "=" * 29,
        f"Material: 3 mm CLEAR CAST acrylic (not extruded - cast cuts cleaner and cements better). Kerf {KERF} mm.",
        f"Sheets: {len(sheets)} x {tag} mm.  Red = cut, blue = engrave (labels, FULL line).",
        "Re-run with your kerf / bed:  python tools/laser_hopper.py --kerf 0.1 --sheet 900x600",
        f"Fits the printed v8 cabinet + roof. Outline = cabinet plan (200 x 200, 45-deg corners), {BOX_H:.0f} mm tall,",
        f"about {hv.capacity_l():.1f} L.", "",
        "PARTS"]
for p in PARTS:
    x0, y0, x1, y1 = p.shape.bounds
    info.append(f"  {p.name:34s} {x1 - x0:6.1f} x {y1 - y0:6.1f}  qty {p.qty}")
info += ["  + hopper_adapter.stl (print 1, PETG, upright, no supports)", "",
         "FUNNEL FACES (deg from horizontal): " + ", ".join(f"{k.split()[0]} {v:.0f}" for k, v in slopes.items()),
         f"Corner seams: {min(valleys):.0f}-{max(valleys):.0f} deg. The front is the shallowest part, the same as the printed hopper.",
         "", "ASSEMBLY (acrylic cement, e.g. Weld-On 3 / 4 or Tensol 12; peel the film only at the joints)",
         " 1. Walls: stand W1..W8 round the octagon on a flat sheet, labels OUTSIDE and at the bottom. The panels are",
         "    as wide as the outside edges, so their outside corners meet and a small V is left inside each corner.",
         "    Tape them round, cement every corner, then fill the inside Vs with thick cement (e.g. Weld-On 16).",
         " 2. Neck: cement the two N2 between the two N1 -> 28 x 40 inside, 34 x 46 outside, 12 mm tall.",
         " 3. Funnel: tape F1..F8 together on their INSIDE faces (labels up) along the slanted edges (F1, F2, F3 ...",
         "    round the outlet), fold them up so the small ends form the 28 x 40 opening, sit it on the neck and",
         "    cement every seam (thick cement fills the small V gaps). Check the neck sits square under the opening.",
         f" 4. Lower the funnel into the walls: its top edge meets the walls {hv.ZT - hv.Z_ROOF:.0f} mm above the bottom edge",
         f"    and the neck's bottom ends {hv.ADAPT_PLATE:.0f} mm above the wall bottom (it stands on the adapter plate).",
         "    Cement all round.",
         " 5. Lid: cement L2 centred under L1. Cement the 3 L3 layers face to face (a 9 mm fin), push its two",
         "    tabs into the two slots in the middle of L1 (they stop on L2) and cement from underneath and round.",
         " 6. Cure 48 h, wash with warm soapy water, and run a bead of FOOD-GRADE silicone along the inside funnel",
         "    seams and wall corners so no food gets trapped.",
         " 7. Print hopper_adapter.stl, drop it into the roof slot (it sits on the auger-tube riser), and set the",
         "    hopper on the roof with its neck in the adapter socket. The printed hopper.stl is not needed."]
open(os.path.join(OUT, "HOPPER_README.txt"), "w", encoding="utf-8").write("\n".join(info))
print(f"{len(inst)} pieces on {len(sheets)} sheet(s) of {tag}; slopes:", {k.split()[0]: round(v, 1) for k, v in slopes.items()})
for p in PARTS:
    x0, y0, x1, y1 = p.shape.bounds
    print(f"  {p.name:34s} {x1 - x0:6.1f} x {y1 - y0:6.1f}  qty {p.qty}")
