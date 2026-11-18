import sys, os, cadquery as cq
for p in sys.argv[1:]:
    s = cq.importers.importStep(p)
    print(os.path.basename(p))
    for i, so in enumerate(s.solids().vals()):
        bb = so.BoundingBox()
        print(f"  [{i}] X {bb.xmin:7.2f}..{bb.xmax:7.2f}  Y {bb.ymin:7.2f}..{bb.ymax:7.2f}  Z {bb.zmin:7.2f}..{bb.zmax:7.2f}  vol {so.Volume():9.1f}")
