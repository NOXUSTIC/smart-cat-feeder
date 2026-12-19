"""Convert the KiCad controller board to an EasyEDA Standard PCB source file (JSON).

  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools\\pcb_to_easyeda_std.py
    -> final_files/PCB_EASYEDA/cat_feeder_pcb_revD_EasyEDA_Std.json

Open it in EasyEDA Standard with File > Open > EasyEDA Source... (or drag the file onto the editor).
Copper, pads, holes, outline, silkscreen and the GND pour outline are converted; text is converted to
silkscreen strokes. The pour comes in unfilled: rebuild it in EasyEDA (Shift+B).
EasyEDA Standard stores lengths in units of 10 mil (0.254 mm), y down, like KiCad.
"""
import json, math, os, re, time, uuid
import pcbnew

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(HERE, "output", "pcb_v9", "cat_feeder_v9.kicad_pcb")
DST = os.path.join(HERE, "final_files", "PCB_EASYEDA", "cat_feeder_pcb_revD_EasyEDA_Std.json")

U = 0.254                      # mm per EasyEDA unit
OX, OY = 4000.0, 3000.0        # where the board's top-left corner goes on the EasyEDA canvas
L_TOP, L_BOT, L_TSILK, L_OUTLINE, L_MULTI = 1, 2, 3, 10, 11
STAMP = int(time.time())
OBJECTS = ["All~true~false", "Component~true~true", "Prefix~true~true", "Name~true~false", "Track~true~true",
           "Pad~true~true", "Via~true~true", "Hole~true~true", "Copper_Area~true~true", "Circle~true~true",
           "Arc~true~true", "Solid_Region~true~true", "Text~true~true", "Image~true~true", "Rect~true~true",
           "Dimension~true~true", "Protractor~true~true"]
SEG_RE = re.compile(r"SHAPE_SEGMENT\(\s*VECTOR2I\(\s*(-?\d+),\s*(-?\d+)\),\s*VECTOR2I\(\s*(-?\d+),\s*(-?\d+)\),\s*(\d+)\)")

board = pcbnew.LoadBoard(SRC)
bb = board.GetBoardEdgesBoundingBox()
BX, BY = pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY())

_gid = [0]
def gid():
    _gid[0] += 1
    return f"gge{_gid[0]}"

def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")

def xy(p):
    """KiCad point (nm) -> EasyEDA units, board corner at (OX, OY)."""
    return OX + (pcbnew.ToMM(p.x) - BX) / U, OY + (pcbnew.ToMM(p.y) - BY) / U

def u(nm):
    return pcbnew.ToMM(nm) / U

def pts(points):
    return " ".join(f"{f(x)} {f(y)}" for x, y in points)

LAYER = {pcbnew.F_Cu: L_TOP, pcbnew.B_Cu: L_BOT, pcbnew.F_SilkS: L_TSILK, pcbnew.Edge_Cuts: L_OUTLINE}

def track(w, layer, net, a, b):
    return f"TRACK~{f(w)}~{layer}~{net}~{pts([a, b])}~{gid()}~0"

def arc(w, layer, net, a, m, b):
    """SVG arc through a, m, b (all EasyEDA units)."""
    ax, ay = a; mx, my = m; bx, by = b
    d = 2 * (ax * (my - by) + mx * (by - ay) + bx * (ay - my))
    if abs(d) < 1e-9:
        return track(w, layer, net, a, b)
    cx = ((ax**2 + ay**2) * (my - by) + (mx**2 + my**2) * (by - ay) + (bx**2 + by**2) * (ay - my)) / d
    cy = ((ax**2 + ay**2) * (bx - mx) + (mx**2 + my**2) * (ax - bx) + (bx**2 + by**2) * (mx - ax)) / d
    r = math.hypot(ax - cx, ay - cy)
    cross = (mx - ax) * (by - my) - (my - ay) * (bx - mx)
    sweep = 1 if cross > 0 else 0                      # y down: positive cross = clockwise on screen
    a0 = math.atan2(ay - cy, ax - cx); a1 = math.atan2(by - cy, bx - cx)
    span = (a1 - a0) % (2 * math.pi) if sweep else (a0 - a1) % (2 * math.pi)
    large = 1 if span > math.pi else 0
    path = f"M {f(ax)} {f(ay)} A {f(r)} {f(r)} 0 {large} {sweep} {f(bx)} {f(by)}"
    return f"ARC~{f(w)}~{layer}~{net}~{path}~~{gid()}~0"

def shape_strokes(item, layer):
    """PCB_SHAPE -> list of EasyEDA strings."""
    w = u(item.GetWidth()) or 0.4
    t = item.GetShape()
    if t == pcbnew.SHAPE_T_SEGMENT:
        return [track(w, layer, "", xy(item.GetStart()), xy(item.GetEnd()))]
    if t == pcbnew.SHAPE_T_RECT:
        c = [xy(p) for p in item.GetRectCorners()]
        return [track(w, layer, "", c[i], c[(i + 1) % 4]) for i in range(4)]
    if t == pcbnew.SHAPE_T_CIRCLE:
        cx, cy = xy(item.GetCenter())
        return [f"CIRCLE~{f(cx)}~{f(cy)}~{f(u(item.GetRadius()))}~{f(w)}~{layer}~{gid()}~0~~"]
    if t == pcbnew.SHAPE_T_ARC:
        return [arc(w, layer, "", xy(item.GetStart()), xy(item.GetArcMid()), xy(item.GetEnd()))]
    if t == pcbnew.SHAPE_T_POLY:
        out = []
        poly = item.GetPolyShape()
        for o in range(poly.OutlineCount()):
            ol = poly.Outline(o)
            p = [xy(ol.CPoint(i)) for i in range(ol.PointCount())]
            if item.IsSolidFill():
                out.append(f"SOLIDREGION~{layer}~~M {pts(p[:1])} L {pts(p[1:])} Z~solid~{gid()}~~~~0")
            else:
                out += [track(w, layer, "", p[i], p[(i + 1) % len(p)]) for i in range(len(p))]
        return out
    return []

def text_strokes(t, layer):
    """Stroke-font text -> silkscreen track segments (so it shows without EasyEDA re-rendering it)."""
    if not t.IsVisible() or not t.GetShownText(False).strip():
        return []
    out = []
    # the compound's sub-shapes are not iterable from Python, so read its text form:
    # SHAPE_SEGMENT( VECTOR2I( x1, y1), VECTOR2I( x2, y2), width)
    for x1, y1, x2, y2, w in SEG_RE.findall(t.GetEffectiveTextShape().Format()):
        out.append(track(u(int(w)), layer, "", xy(pcbnew.VECTOR2I(int(x1), int(y1))), xy(pcbnew.VECTOR2I(int(x2), int(y2)))))
    return out

def text_obj(t, kind, layer, shown=True):
    """KiCad text -> EasyEDA TEXT (kind L = free text, P = footprint prefix, N = footprint name).
    The glyphs go in as an SVG path built from KiCad's own stroke font, so EasyEDA shows them as drawn."""
    txt = t.GetShownText(False).strip()
    if not txt:
        return None
    segs = SEG_RE.findall(t.GetEffectiveTextShape().Format())
    path, w = [], 0.6
    for x1, y1, x2, y2, sw in segs:
        a = xy(pcbnew.VECTOR2I(int(x1), int(y1))); b = xy(pcbnew.VECTOR2I(int(x2), int(y2)))
        path.append(f"M {f(a[0])} {f(a[1])} L {f(b[0])} {f(b[1])}")
        w = u(int(sw))
    x, y = xy(t.GetTextPos())
    size = u(t.GetTextHeight())
    rot = t.GetTextAngleDegrees() % 360
    disp = "" if (shown and t.IsVisible()) else "none"
    return f"TEXT~{kind}~{f(x)}~{f(y)}~{f(w)}~{f(rot)}~0~{layer}~~{f(size)}~{txt}~{' '.join(path)}~{disp}~{gid()}~~0~"

def pad_str(pad):
    layer = L_MULTI if pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) else L_BOT
    cx, cy = xy(pad.GetPosition())
    try:
        size = pad.GetSize(pcbnew.B_Cu); shape = pad.GetShape(pcbnew.B_Cu)
    except TypeError:
        size = pad.GetSize(); shape = pad.GetShape()
    w, h = u(size.x), u(size.y)
    rot = pad.GetOrientationDegrees()
    drill = pad.GetDrillSize()
    hole_r = u(drill.x) / 2
    net = pad.GetNetname()
    num = pad.GetNumber()
    if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
        return f"HOLE~{f(cx)}~{f(cy)}~{f(hole_r)}~{gid()}~0"
    if shape in (pcbnew.PAD_SHAPE_RECT, pcbnew.PAD_SHAPE_ROUNDRECT):
        a = math.radians(rot)
        corners = []
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            x, y = sx * w / 2, sy * h / 2
            corners.append((cx + x * math.cos(a) + y * math.sin(a), cy - x * math.sin(a) + y * math.cos(a)))
        return f"PAD~RECT~{f(cx)}~{f(cy)}~{f(w)}~{f(h)}~{layer}~{net}~{num}~{f(hole_r)}~{pts(corners)}~{f(rot)}~{gid()}~0~~Y~0~0~0.2~{f(cx)},{f(cy)}"
    if shape == pcbnew.PAD_SHAPE_OVAL and abs(w - h) > 1e-6:
        a = math.radians(rot); d = (max(w, h) - min(w, h)) / 2
        ux, uy = (math.cos(a), -math.sin(a)) if w >= h else (math.sin(a), math.cos(a))
        ends = [(cx - ux * d, cy - uy * d), (cx + ux * d, cy + uy * d)]
        return f"PAD~OVAL~{f(cx)}~{f(cy)}~{f(w)}~{f(h)}~{layer}~{net}~{num}~{f(hole_r)}~{pts(ends)}~{f(rot)}~{gid()}~0~~Y~0~0~0.2~{f(cx)},{f(cy)}"
    return f"PAD~ELLIPSE~{f(cx)}~{f(cy)}~{f(w)}~{f(h)}~{layer}~{net}~{num}~{f(hole_r)}~~{f(rot)}~{gid()}~0~~Y~0~0~0.2~{f(cx)},{f(cy)}"

shapes = []
counts = {"footprints": 0, "pads": 0, "holes": 0, "tracks": 0, "arcs": 0, "silk": 0, "outline": 0, "zones": 0}

# ---- footprints: one LIB each, children joined with #@$
for fp in board.GetFootprints():
    px, py = xy(fp.GetPosition())
    kids = []
    for pad in fp.Pads():
        s = pad_str(pad); kids.append(s)
        counts["holes" if s.startswith("HOLE") else "pads"] += 1
    for g in fp.GraphicalItems():
        lay = LAYER.get(g.GetLayer())
        if lay is None:
            continue
        if isinstance(g, pcbnew.PCB_SHAPE):
            kids += shape_strokes(g, lay)
        elif isinstance(g, pcbnew.PCB_TEXT):
            kids += text_strokes(g, lay)
    # every EasyEDA footprint carries its prefix (P) and name (N) as TEXT; the name is hidden
    ref = text_obj(fp.Reference(), "P", L_TSILK, fp.Reference().GetLayer() == pcbnew.F_SilkS)
    val = text_obj(fp.Value(), "N", L_TSILK, False)
    kids = [k for k in (ref, val) if k] + kids
    uid = uuid.uuid5(uuid.NAMESPACE_URL, "catfeeder-" + fp.GetReference()).hex
    head = (f"LIB~{f(px)}~{f(py)}~package`{fp.GetFPID().GetLibItemName()}`Contributor`catfeeder`"
            f"~{f(fp.GetOrientationDegrees())}~~{gid()}~1~{uid}~{STAMP}~0~~yes~~")
    shapes.append("#@$".join([head] + kids))
    counts["footprints"] += 1

# ---- tracks and arcs (all on the bottom copper)
for t in board.GetTracks():
    lay = LAYER.get(t.GetLayer(), L_BOT)
    if t.Type() == pcbnew.PCB_ARC_T:
        shapes.append(arc(u(t.GetWidth()), lay, t.GetNetname(), xy(t.GetStart()), xy(t.GetMid()), xy(t.GetEnd())))
        counts["arcs"] += 1
    elif t.Type() == pcbnew.PCB_TRACE_T:
        shapes.append(track(u(t.GetWidth()), lay, t.GetNetname(), xy(t.GetStart()), xy(t.GetEnd())))
        counts["tracks"] += 1

# ---- board drawings: outline, silkscreen lines and text
for d in board.GetDrawings():
    lay = LAYER.get(d.GetLayer())
    if lay is None:
        continue
    if isinstance(d, pcbnew.PCB_SHAPE):
        s = shape_strokes(d, lay)
    elif isinstance(d, pcbnew.PCB_TEXT):
        o = text_obj(d, "L", lay)
        s = [o] if o else []
    else:
        s = []
    shapes += s
    counts["outline" if lay == L_OUTLINE else "silk"] += len(s)

# ---- copper pour outline (unfilled: EasyEDA rebuilds it)
for z in board.Zones():
    if z.GetIsRuleArea():
        continue
    ol = z.Outline().Outline(0)
    p = [xy(ol.CPoint(i)) for i in range(ol.PointCount())]
    lay = LAYER.get(z.GetFirstLayer(), L_BOT)
    zid = gid()
    shapes.append(f"COPPERAREA~1~{lay}~{z.GetNetname()}~M {pts(p[:1])} L {pts(p[1:])} Z~"
                  f"{f(u(z.GetLocalClearance() or pcbnew.FromMM(0.8)))}~solid~{zid}~spoke~none~[]~0~{zid}~1~1~2~0.787~yes~1.181")
    counts["zones"] += 1

W, H = pcbnew.ToMM(bb.GetWidth()) / U, pcbnew.ToMM(bb.GetHeight()) / U
LAYERS_SPEC = [(1, "TopLayer", "#FF0000"), (2, "BottomLayer", "#0000FF"), (3, "TopSilkLayer", "#FFCC00"),
               (4, "BottomSilkLayer", "#66CC33"), (5, "TopPasteMaskLayer", "#808080"), (6, "BottomPasteMaskLayer", "#800000"),
               (7, "TopSolderMaskLayer", "#800080"), (8, "BottomSolderMaskLayer", "#AA00FF"), (9, "Ratlines", "#6464FF"),
               (10, "BoardOutLine", "#FF00FF"), (11, "Multi-Layer", "#C0C0C0"), (12, "Document", "#FFFFFF"),
               (13, "TopAssembly", "#33CC99"), (14, "BottomAssembly", "#5555FF"), (15, "Mechanical", "#F022F0"),
               (19, "3DModel", "#66CCFF")]
layers = []
for i, n, c in LAYERS_SPEC:
    vis = "true" if i in (1, 2, 3, 4, 9, 10, 11) else "false"
    act = "true" if i == 2 else "false"
    extra = "0.3" if i in (7, 8) else ""
    layers.append(f"{i}~{n}~{c}~{vis}~{act}~{'true' if i <= 12 else 'false'}~{extra}")
layers += ["99~ComponentShapeLayer~#00CCCC~false~false~false~", "100~LeadShapeLayer~#CC9999~false~false~false~",
           "101~ComponentPolarityLayer~#66FFCC~false~false~false~", "Hole~Hole~#222222~false~false~true~",
           "DRCError~DRCError~#FAD609~false~false~true~"]
doc = {
    "head": {"docType": "3", "editorVersion": "6.5.40", "newgId": True, "c_para": {},
             "x": f(OX), "y": f(OY), "hasIdFlag": True, "importFlag": 0, "transformList": ""},
    "canvas": f"CA~1000~1000~#000000~yes~#FFFFFF~10~1000~1000~line~0.5~mm~1~45~visible~0.5~{f(OX)}~{f(OY)}~1~none",
    "shape": shapes,
    "layers": layers,
    "objects": OBJECTS,
    "BBox": {"x": OX, "y": OY, "width": round(W, 3), "height": round(H, 3)},
    "preference": {"hideFootprints": "", "hideNets": ""},
    "DRCRULE": {"Default": {"trackWidth": 0.6 / U, "clearance": 0.65 / U, "viaHoleDiameter": 2.4,
                            "viaHoleD": 1.2}, "isRealtime": True, "isDrcOnRoutingOrPlaceVia": False,
                "checkObjectToCopperarea": True, "showDRCRangeLine": True},
    "netColors": {},
}
os.makedirs(os.path.dirname(DST), exist_ok=True)
with open(DST, "w", encoding="utf-8") as fh:
    json.dump(doc, fh, ensure_ascii=False)
print("board", f"{pcbnew.ToMM(bb.GetWidth()):.2f} x {pcbnew.ToMM(bb.GetHeight()):.2f} mm", counts)
print("wrote", DST)
