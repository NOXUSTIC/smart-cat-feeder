"""Hand-cut 3 mm hardboard hopper (v8): same shape as the printed v8 hopper and the laser-cut acrylic one.

  python tools/hardboard_hopper.py

Outputs (output/hardboard_hopper):
  hopper_panels.dxf / .svg   all panels 1:1 (mm), layers CUT / DRILL / MARK / TEXT
  cut_sheets.pdf             cover (cut list, materials, food-safety, assembly) + one dimensioned page per panel
  templates_1to1_A4.pdf      every panel at full size, tiled on A4 - print at 100 % and tape together
  hopper_3d_check.png        the assembled hopper over the printed adapter
  hopper_adapter.stl         printed part: drops into the roof slot, holds the neck

Geometry comes from tools/hopper_v8.py (shared with tools/laser_hopper.py).
"""
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
import cat_feeder as cf  # noqa: E402
import hopper_v8 as hv  # noqa: E402
import hardboard as hb  # noqa: E402  (panel class, drawing, PDF + DXF writers)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402

OUT = os.path.join(HERE, "output", "hardboard_hopper")
os.makedirs(OUT, exist_ok=True)

FUNNEL_TOP = hv.ZT - hv.Z_ROOF          # 139: funnel top edge above the wall bottom

# ------------------------------------------------------------------ panels
P = []
walls = hv.walls()
for i, (nm, w) in enumerate(walls, 1):
    p = hb.Panel(f"W{i}  Wall, {nm}", 1, w, hv.BOX_H,
                 note=f"Outside view, bottom edge at the bottom. Stands on the roof between W{i - 1 or 8} and W{i % 8 + 1}.")
    p.mark(hb.rect(0, FUNNEL_TOP - 0.01, w, FUNNEL_TOP), "funnel top edge (inside)")
    if i == 1:
        p.mark(hb.rect(15, hv.BOX_H - 8.01, w - 15, hv.BOX_H - 8), "FULL line")
    P.append(p)

slopes = {}
for nm, P3 in hv.funnel_faces():
    pts, planar = hv.true_shape(P3)
    assert planar < 1e-6, (nm, planar)
    slopes[nm] = hv.steepness(P3)
    w = max(x for x, _ in pts); h = max(y for _, y in pts)
    code, rest = nm.split(" ", 1)
    p = hb.Panel(f"{code}  {rest.capitalize()} ({slopes[nm]:.0f} deg)", 1, w, h,
                 outline=[(x, y, 0) for x, y in pts],
                 note="Inside face (smooth side) up. Top edge (long) meets the walls; the point/short edge is the outlet.")
    p.list_corners = True
    P.append(p)

P.append(hb.Panel("N1  Neck, long wall", 2, hv.NECK_OUT[1], hv.NH, note="Two needed. The N2 pieces fit between them."))
P.append(hb.Panel("N2  Neck, short wall", 2, hv.SLOT_X, hv.NH, note="Two needed. Glued between the two N1."))

lid_pts = [(x + cf.HW, y, 0) for x, y in cf.PLAN]
lid = hb.Panel("L1  Lid", 1, 2 * cf.HW, cf.CY1, outline=lid_pts, note="Top view, cat side at the bottom. L2 is glued under it.")
lid.list_corners = True
lid.mark(hb.rect(cf.HW - 30, 93, cf.HW + 30, 105), "handle batten (12 x 12 x 60) on top")
P.append(lid)
lp = [(x + cf.HW, y, 0) for x, y in cf.oct_inset(cf.PLAN_SPEC, hv.T + 0.5)]
x0, y0 = min(q[0] for q in lp), min(q[1] for q in lp)
lp = [(x - x0, y - y0, 0) for x, y, _ in lp]
l2 = hb.Panel("L2  Lid locating plate", 1, max(q[0] for q in lp), max(q[1] for q in lp), outline=lp,
              note="Glued centred under L1; drops 0.5 mm clear inside the walls so the lid cannot slide off.")
l2.list_corners = True
P.append(l2)

valleys = hv.valley_angles()
CUTLIST_NOTE = f"about {hv.capacity_l():.1f} L of food; funnel faces {min(slopes.values()):.0f}-{max(slopes.values()):.0f} deg"

AREA = sum(p.w * p.h * p.qty for p in P) / 1e6          # bounding boxes, so it includes offcuts
MATERIALS = [
    f"3 mm hardboard (smooth one side), {AREA:.2f} m2 of panel rectangles - one 600 x 1200 sheet",
    "12 x 12 mm softwood batten, 60 mm (lid handle)",
    "Wood glue (PVA) or 2-part epoxy; masking tape",
    "FOOD-SAFE sealer for the inside: food-contact 2-part epoxy coating, or shellac (3 coats)",
    "Food-grade silicone for the inside seams",
    "Printed: hopper_adapter.stl (in this folder), 1 off, PETG, upright, no supports",
]
SAFETY = [
    "Hardboard is pressed wood fibre with binders: it is NOT food-safe raw and it swells when wet.",
    "Seal every inside face, the funnel and every cut edge before use, and let the sealer fully cure.",
    "Never wash it in water: wipe with a barely damp cloth. The acrylic version (output/laser_hopper) is",
    "the better choice if you can get it cut.",
]
ASSEMBLY = [
    "Print the A4 templates at 100 %, tape them together, stick them on the smooth side, saw out all panels.",
    "Funnel faces: saw just outside the line and sand to it - the long top edges must be straight.",
    "Walls: tape W1..W8 edge to edge on the bench (outside up, in order), turn over, stand them round the",
    "octagon so the taped outside corners close, then run glue / epoxy into the inside V of each corner.",
    "Neck: glue the two N2 between the two N1 -> 28 x 40 inside, 34 x 46 outside, 12 mm tall.",
    "Funnel: tape F1..F8 together on their OUTSIDE (rough) faces along the slanted edges, in order round the",
    "outlet, fold up so the small ends form the 28 x 40 opening, sit it on the neck, glue every seam.",
    f"Lower the funnel into the walls until its top edge is on the pencil line {FUNNEL_TOP:.0f} mm above the bottom;",
    f"the neck's bottom then ends {hv.ADAPT_PLATE:.0f} mm above the wall bottom. Glue all round the top edge.",
    "Lid: glue L2 centred under L1 and the handle batten on top.",
    "Seal (see above), then run food-grade silicone along every inside seam so no food gets trapped.",
    "Drop the printed hopper_adapter into the roof slot (it sits on the auger-tube riser) and set the hopper",
    "on the roof with its neck in the adapter socket. The printed hopper.stl is not needed.",
]


def cover(pdf):
    import textwrap
    fig = plt.figure(figsize=(210 / 25.4, 297 / 25.4))
    fig.text(0.07, 0.95, "Smart Cat Feeder v8 - hardboard hopper", fontsize=17, weight="bold")
    fig.text(0.07, 0.925, f"3 mm hardboard, hand cut  |  all sizes in mm  |  {CUTLIST_NOTE}", fontsize=8.5, color="#555")
    y = [0.89]

    def head(t):
        fig.text(0.07, y[0], t, fontsize=11, weight="bold"); y[0] -= 0.022

    def line(t, size=8.0, mono=False):
        for k, part in enumerate([t] if mono else textwrap.wrap(t, 105)):
            fig.text(0.09 + (0.02 if k else 0), y[0], part, fontsize=size, family="monospace" if mono else None)
            y[0] -= 0.0162
    head("Panels")
    for p in P:
        line(f"{p.name:<44s} {p.w:6.1f} x {p.h:6.1f}   x{p.qty}", 7.6, mono=True)
    y[0] -= 0.008
    head("Materials")
    for m in MATERIALS:
        line("- " + m)
    y[0] -= 0.008
    head("Food safety")
    for s in SAFETY:
        line(s)
    y[0] -= 0.008
    head("Assembly")
    for i, a in enumerate(ASSEMBLY, 1):
        line(a)
    y[0] -= 0.008
    line(f"Funnel seams slope {min(valleys):.0f}-{max(valleys):.0f} deg; the front is the shallowest, the same as the "
         "printed hopper. If kibble hangs there, tap the hopper or add a small vibration motor.", 7.6)
    pdf.savefig(fig); plt.close(fig)


def main():
    xs, ys = hb.layout(P)
    hb.write_dxf(xs, ys, P, os.path.join(OUT, "hopper_panels.dxf"))
    hb.write_svg(xs, ys, P, os.path.join(OUT, "hopper_panels.svg"))
    with PdfPages(os.path.join(OUT, "cut_sheets.pdf")) as pdf:
        cover(pdf)
        for p in P:
            hb.panel_page(pdf, p)
    hb.templates(os.path.join(OUT, "templates_1to1_A4.pdf"), P)
    hv.check_3d(os.path.join(OUT, "hopper_3d_check.png"), "Hardboard hopper v8")
    hv.export_adapter(os.path.join(OUT, "hopper_adapter.stl"))
    for p in P:
        print(f"{p.name:46s} {p.w:6.1f} x {p.h:6.1f}  x{p.qty}")
    print(CUTLIST_NOTE, "->", OUT)


if __name__ == "__main__":
    main()
