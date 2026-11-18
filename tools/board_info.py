import sys, os, cadquery as cq
for p in sys.argv[1:]:
    s = cq.importers.importStep(p); v = s.val(); bb = v.BoundingBox()
    sol = s.solids().vals()
    print(os.path.basename(p), f"solids={len(sol)}  bbox X {bb.xmin:.2f}..{bb.xmax:.2f}  Y {bb.ymin:.2f}..{bb.ymax:.2f}  Z {bb.zmin:.2f}..{bb.zmax:.2f}")
    big = sorted(sol, key=lambda x: -x.Volume())[:12]
    for so in big:
        b = so.BoundingBox(); print(f"   vol {so.Volume():8.1f}  X {b.xmin:7.2f}..{b.xmax:7.2f}  Y {b.ymin:7.2f}..{b.ymax:7.2f}  Z {b.zmin:7.2f}..{b.zmax:7.2f}")
    pcb = big[0]; holes = set()
    for f in pcb.Faces():
        if f.geomType() == "CYLINDER":
            c = f._geomAdaptor().Cylinder(); r = c.Radius()
            if r > 0.6: holes.add((round(2*r, 2), round(c.Location().X(), 2), round(c.Location().Y(), 2)))
    print("   PCB holes (d, x, y):", sorted(holes))
