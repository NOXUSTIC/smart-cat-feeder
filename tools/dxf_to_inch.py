"""Convert the v9 flat-pack sheet DXFs (mm) to inch DXFs, and report areas in square inches.

usage: python tools/dxf_to_inch.py <src_dir> <dst_dir>
Every *.dxf in src_dir is scaled by 1/25.4, its $INSUNITS set to inches, and written to dst_dir
as <name>_inch.dxf. areas_sq_in.txt lists, per sheet: sheet size, part material area, and the
bounding area actually used.
"""
import glob, os, sys
import ezdxf
from ezdxf.math import Matrix44
from shapely.geometry import Polygon
from shapely.ops import unary_union

MM = 25.4
src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
lines = ["Smart Cat Feeder v9 - CNC sheet areas in SQUARE INCHES (3 mm PVC)", "",
         "1 in = 25.4 mm, 1 sq in = 645.16 mm2. Inch DXFs: units set to inches ($INSUNITS = 1).", ""]
tot_part = 0.0
for f in sorted(glob.glob(os.path.join(src, "sheet_*.dxf"))):
    doc = ezdxf.readfile(f)
    msp = doc.modelspace()
    polys = [Polygon([(x, y) for x, y, *_ in e.get_points()])
             for e in msp.query('LWPOLYLINE[layer=="CUT"]') if e.closed]
    polys = [p.buffer(0) for p in polys if len(p.exterior.coords) > 3]
    # outlines = polygons not inside another; holes = polygons inside an outline
    outer = [p for p in polys if not any(q is not p and q.area > p.area and q.contains(p) for q in polys)]
    holes = [p for p in polys if p not in outer]
    mat = unary_union(outer).difference(unary_union(holes)) if holes else unary_union(outer)
    minx, miny, maxx, maxy = unary_union(outer).bounds
    name = os.path.splitext(os.path.basename(f))[0]
    sw, sh = (float(v) for v in name.split("_")[-1].split("x"))
    part_in2 = mat.area / MM**2
    tot_part += part_in2 if "1220x2440" not in name else 0
    lines.append(f"{name}_inch.dxf")
    lines.append(f"  sheet        {sw / MM:6.2f} x {sh / MM:6.2f} in  = {sw * sh / MM**2:8.1f} sq in")
    lines.append(f"  parts used   {(maxx - minx) / MM:6.2f} x {(maxy - miny) / MM:6.2f} in  = "
                 f"{(maxx - minx) * (maxy - miny) / MM**2:8.1f} sq in (bounding box of the cut parts)")
    lines.append(f"  part area    {part_in2:8.1f} sq in (actual PVC in the finished parts, holes removed)")
    lines.append("")
    # scale to inches
    m = Matrix44.scale(1 / MM, 1 / MM, 1)
    for e in msp:
        e.transform(m)
    doc.units = ezdxf.units.IN
    doc.header["$INSUNITS"] = 1
    doc.header["$MEASUREMENT"] = 0
    doc.saveas(os.path.join(dst, f"{name}_inch.dxf"))
open(os.path.join(dst, "areas_sq_in.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
