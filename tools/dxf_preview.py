"""Render each inch DXF in a folder to a PNG preview (read back from the DXF itself).

usage: python tools/dxf_preview.py <dir>
CUT lines red, MARK (labels / outlines, not cut) blue, sheet edge grey, 1-inch grid.
"""
import glob, os, sys
import ezdxf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = sys.argv[1]
for f in sorted(glob.glob(os.path.join(d, "sheet_*_inch.dxf"))):
    name = os.path.basename(f)[:-4]
    mm = name.split("_")[2]                                   # e.g. 600x400
    sw, sh = (float(v) / 25.4 for v in mm.split("x"))
    doc = ezdxf.readfile(f); msp = doc.modelspace()
    n_cut = n_txt = 0
    if sw > 40:                                               # big board: show only the strip used
        from ezdxf import bbox
        b = bbox.extents(msp); vw, vh = sw, b.extmax.y + 1.0
    else:
        vw, vh = sw, sh
    fig, ax = plt.subplots(figsize=(min(16, vw * 0.55 + 1), min(16, vw * 0.55 + 1) * vh / vw + 0.6))
    ax.plot([0, sw, sw, 0, 0], [0, 0, sh, sh, 0], color="0.6", lw=1.2)
    for e in msp:
        if e.dxftype() == "LWPOLYLINE":
            pts = [(p[0], p[1]) for p in e.get_points()]
            if e.closed: pts.append(pts[0])
            xs, ys = zip(*pts)
            if e.dxf.layer == "CUT":
                ax.plot(xs, ys, color="#c62828", lw=0.6); n_cut += 1
            else:
                ax.plot(xs, ys, color="#1e63c4", lw=0.6, ls="--")
        elif e.dxftype() == "TEXT":
            ax.text(e.dxf.insert.x, e.dxf.insert.y, e.dxf.text, ha="center", va="center",
                    fontsize=8, color="#1e63c4", weight="bold"); n_txt += 1
    ax.set_xlim(-0.5, vw + 0.5); ax.set_ylim(-0.5, vh + 0.5); ax.set_aspect("equal")
    ax.set_xticks(range(0, int(vw) + 1, 2 if vw < 30 else 4)); ax.set_yticks(range(0, int(vh) + 1, 2 if vw < 30 else 4))
    ax.grid(True, color="0.9", lw=0.5); ax.set_axisbelow(True)
    ax.set_xlabel("inches"); ax.set_ylabel("inches")
    note = "" if sw < 40 else f"   (only the used {vw:.1f} x {vh:.1f} in strip shown)"
    ax.set_title(f"{name}.dxf  -  sheet {sw:.2f} x {sh:.2f} in  -  {n_txt} parts, {n_cut} cut outlines{note}\n"
                 "red = cut (router, 3 mm PVC)    blue = labels / outlines, NOT cut", fontsize=10)
    fig.tight_layout(); out = os.path.join(d, f"{name}_preview.png")
    fig.savefig(out, dpi=110); plt.close(fig); print("wrote", out)
