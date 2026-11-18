import sys, cadquery as cq
for p in sys.argv[1:]:
    s = cq.importers.importStep(p)
    v = s.val(); bb = v.BoundingBox()
    import os; print(os.path.basename(p))
    print(f"  bbox X {bb.xmin:.2f}..{bb.xmax:.2f} ({bb.xlen:.2f})  Y {bb.ymin:.2f}..{bb.ymax:.2f} ({bb.ylen:.2f})  Z {bb.zmin:.2f}..{bb.zmax:.2f} ({bb.zlen:.2f})")
    print("  solids", len(s.solids().vals()))
    # cylindrical faces (holes) radii + centres
    from collections import Counter
    cyl = []
    for f in v.Faces():
        if f.geomType()=="CYLINDER":
            r = f._geomAdaptor().Cylinder().Radius()
            c = f.Center(); ax = f._geomAdaptor().Cylinder().Axis().Direction()
            cyl.append((round(2*r,2), round(c.x,1), round(c.y,1), round(c.z,1), (round(ax.X(),2),round(ax.Y(),2),round(ax.Z(),2))))
    for c in sorted(set(cyl))[:60]: print("  cyl d=",c)
