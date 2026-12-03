"""Shared geometry for the v8 sheet hoppers (laser-cut acrylic and hand-cut hardboard).

Both sheet hoppers copy the printed v8 hopper (cat_feeder.hopper): the same 8-sided outline as the cabinet
(45-deg corner chamfers), 150 mm tall, and an 8-face funnel (4 trapezoids + 4 corner triangles) whose top
meets the walls 137 mm above the roof and whose bottom is the 28 x 40 outlet.

A 3 mm sheet neck cannot pass the printed roof's 2.5 mm slot, so a small printed part, hopper_adapter.stl, drops
into the roof slot, sits on the auger-tube riser and holds the sheet neck in a socket:

    riser (tube, bore 28 x 40) -> adapter through the roof slot -> 2 mm plate on the roof -> 10 mm socket
    -> sheet neck (28 x 40 inside, 34 x 46 outside, 12 mm tall) -> funnel
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import cat_feeder as cf  # noqa: E402

T = 3.0                                   # sheet thickness (acrylic or hardboard)
BOX_H = cf.HH                             # 150: same height as the printed hopper body
Z_ROOF = cf.HZ0                           # 267.5: top of the printed roof
SLOT_X, SLOT_Y = cf.SLOT_IN               # 28 x 40 outlet
YC = cf.INLET_Y                           # 168

ADAPT_PLATE = 2.0                         # adapter plate on the roof, the neck stands on it
SOCKET_H = 10.0                           # socket walls around the neck
SOCKET_CLR = 0.4                          # per side: 3 mm sheet varies 2.7..3.3 mm
NH = 12.0                                 # sheet neck height
Z_NECK0 = Z_ROOF + ADAPT_PLATE
ZB = Z_NECK0 + NH                         # funnel bottom (top of the neck)
ZT = ZB + cf.FH                           # funnel top, meets the walls
assert ZT < Z_ROOF + BOX_H - 5, "funnel must end below the box top"

NECK_OUT = (SLOT_X + 2 * T, SLOT_Y + 2 * T)                         # 34 x 46
SOCKET_IN = (NECK_OUT[0] + 2 * SOCKET_CLR, NECK_OUT[1] + 2 * SOCKET_CLR)

# ------------------------------------------------------------------ box walls (outer octagon = cabinet plan)
OUTER = [np.array(p, float) for p in cf.PLAN]                       # 8 corners, Y=0 is the cat side
INNER = [np.array(p, float) for p in cf.oct_inset(cf.PLAN_SPEC, T)]
WALL_NAMES = ["front", "front-right corner", "right side", "back-right corner",
              "back", "back-left corner", "left side", "front-left corner"]


def walls():
    """(name, outside width) of the 8 wall panels, in order round the box. Each panel is as wide as its
    OUTSIDE edge; square-cut ends meet at the outside corner and leave a small V inside (fill it)."""
    out = []
    for i, nm in enumerate(WALL_NAMES):
        a, b = OUTER[i], OUTER[(i + 1) % 8]
        out.append((nm, float(np.linalg.norm(b - a))))
    return out


# ------------------------------------------------------------------ funnel faces (inside surfaces)
def _p3(p, z):
    return np.array([p[0], p[1], z], float)


S_FL, S_FR = (-SLOT_X / 2, YC - SLOT_Y / 2), (SLOT_X / 2, YC - SLOT_Y / 2)
S_BR, S_BL = (SLOT_X / 2, YC + SLOT_Y / 2), (-SLOT_X / 2, YC + SLOT_Y / 2)


def funnel_faces():
    """8 planar faces, each a list of 3D points (inside surface), top edge first."""
    o = [_p3(p, ZT) for p in INNER]
    fl, fr, br, bl = (_p3(p, ZB) for p in (S_FL, S_FR, S_BR, S_BL))
    return [
        ("F1 funnel front", [o[0], o[1], fr, fl]),
        ("F2 funnel front-right corner", [o[1], o[2], fr]),
        ("F3 funnel right", [o[2], o[3], br, fr]),
        ("F4 funnel back-right corner", [o[3], o[4], br]),
        ("F5 funnel back", [o[4], o[5], bl, br]),
        ("F6 funnel back-left corner", [o[5], o[6], bl]),
        ("F7 funnel left", [o[6], o[7], fl, bl]),
        ("F8 funnel front-left corner", [o[7], o[0], fl]),
    ]


def true_shape(P):
    """Flatten a planar 3D polygon. Returns (2D points with the top edge along +x, out-of-plane error)."""
    P = [np.asarray(p, float) for p in P]
    u = P[1] - P[0]; u /= np.linalg.norm(u)
    n = np.cross(P[1] - P[0], P[-1] - P[0]); n /= np.linalg.norm(n)
    v = np.cross(n, u)
    pts = [(float(np.dot(p - P[0], u)), float(np.dot(p - P[0], v))) for p in P]
    planar = max(abs(float(np.dot(p - P[0], n))) for p in P)
    ys = [q[1] for q in pts]                          # top edge at the top of the drawing
    if max(ys) > 1e-9:
        pts = [(x, -y) for x, y in pts]
    xm, ym = min(q[0] for q in pts), min(q[1] for q in pts)
    return [(x - xm, y - ym) for x, y in pts], planar


def steepness(P):
    """Angle of the face from horizontal, degrees."""
    P = [np.asarray(p, float) for p in P]
    n = np.cross(P[1] - P[0], P[-1] - P[0]); n /= np.linalg.norm(n)
    return math.degrees(math.acos(abs(n[2])))


def valley_angles():
    """Angle from horizontal of the 8 corner seams (where kibble slides slowest)."""
    o = [_p3(p, ZT) for p in INNER]
    slot = {0: S_FL, 1: S_FR, 2: S_FR, 3: S_BR, 4: S_BR, 5: S_BL, 6: S_BL, 7: S_FL}
    out = []
    for i in range(8):
        b = _p3(slot[i], ZB)
        d = o[i] - b
        out.append(math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))))
    return out


def capacity_l():
    """Food volume inside the walls (funnel + bin above it), litres."""
    import cadquery as cq  # noqa: F401
    plan_in = [tuple(p) for p in INNER]
    slot = [S_FL, S_FR, S_BR, S_BL]
    v = cf.loft(slot, ZB, plan_in, ZT).val().Volume()
    v += cf.prism(plan_in, ZT, Z_ROOF + BOX_H).val().Volume()
    return v / 1e6


# ------------------------------------------------------------------ printed adapter
def adapter():
    import cadquery as cq
    slot_in = cf.oct_pts(*cf.SLOT_SPEC_IN)
    slot_out = cf.oct_inset(cf.SLOT_SPEC_IN, -cf.NECK_WALL)
    plug = cf.prism(slot_out, cf.NECK_Z0, Z_ROOF + 0.01)                       # through the roof slot
    sx, sy = SOCKET_IN
    ox, oy = sx + 2 * cf.WALL, sy + 2 * cf.WALL
    plate = cf.bx(-ox / 2 - 3, ox / 2 + 3, YC - oy / 2 - 3, YC + oy / 2 + 3, Z_ROOF, Z_NECK0)
    plate = plate.edges("|Z").chamfer(3.0)
    sock = cf.bx(-ox / 2, ox / 2, YC - oy / 2, YC + oy / 2, Z_NECK0 - 0.01, Z_ROOF + SOCKET_H)
    sock = sock.cut(cf.bx(-sx / 2, sx / 2, YC - sy / 2, YC + sy / 2, Z_NECK0, Z_ROOF + SOCKET_H + 1))
    sock = sock.faces(">Z").edges().chamfer(0.6)
    a = plug.union(plate).union(sock)
    a = a.cut(cf.prism(slot_in, cf.NECK_Z0 - 1, Z_NECK0 + 0.01))             # bore = riser bore
    return a


def export_adapter(path):
    import cadquery as cq
    cq.exporters.export(adapter(), path, tolerance=0.05, angularTolerance=0.1)


def check_3d(path, title):
    """Assembled sheet hopper (walls, funnel, neck) over the adapter, for a quick visual check."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(8, 8)); ax = fig.add_subplot(projection="3d")
    ztop = Z_ROOF + BOX_H
    walls_q = [[(*OUTER[i], Z_ROOF), (*OUTER[(i + 1) % 8], Z_ROOF), (*OUTER[(i + 1) % 8], ztop), (*OUTER[i], ztop)]
               for i in range(8)]
    ax.add_collection3d(Poly3DCollection(walls_q, facecolors="#d6eaf8", edgecolors="#5d6d7e", alpha=0.12))
    ax.add_collection3d(Poly3DCollection([[tuple(p) for p in P] for _, P in funnel_faces()],
                                         facecolors="#7fb3d5", edgecolors="k", alpha=0.6))
    nx, ny0, ny1 = SLOT_X / 2, YC - SLOT_Y / 2, YC + SLOT_Y / 2
    neck = [[(-nx, ny0, Z_NECK0), (nx, ny0, Z_NECK0), (nx, ny0, ZB), (-nx, ny0, ZB)],
            [(-nx, ny1, Z_NECK0), (nx, ny1, Z_NECK0), (nx, ny1, ZB), (-nx, ny1, ZB)],
            [(-nx, ny0, Z_NECK0), (-nx, ny1, Z_NECK0), (-nx, ny1, ZB), (-nx, ny0, ZB)],
            [(nx, ny0, Z_NECK0), (nx, ny1, Z_NECK0), (nx, ny1, ZB), (nx, ny0, ZB)]]
    ax.add_collection3d(Poly3DCollection(neck, facecolors="#f5b041", edgecolors="k", alpha=0.8))
    sx, sy = SOCKET_IN[0] / 2 + cf.WALL, SOCKET_IN[1] / 2 + cf.WALL
    sock = [[(-sx, YC - sy, Z_ROOF), (sx, YC - sy, Z_ROOF), (sx, YC - sy, Z_ROOF + SOCKET_H), (-sx, YC - sy, Z_ROOF + SOCKET_H)],
            [(-sx, YC + sy, Z_ROOF), (sx, YC + sy, Z_ROOF), (sx, YC + sy, Z_ROOF + SOCKET_H), (-sx, YC + sy, Z_ROOF + SOCKET_H)]]
    ax.add_collection3d(Poly3DCollection(sock, facecolors="#58d68d", edgecolors="k", alpha=0.8))
    ax.set_xlim(-110, 110); ax.set_ylim(-10, 210); ax.set_zlim(Z_ROOF - 5, ztop + 5)
    ax.set_box_aspect((220, 220, BOX_H + 10)); ax.view_init(22, -60)
    ax.set_title(title + "\nwalls (pale), funnel (blue), sheet neck (orange), printed adapter socket (green)", fontsize=9)
    fig.savefig(path, dpi=110); plt.close(fig)
