"""Step-by-step assembly image of the weighing platform (the stand the cat stands on).

  python tools/platform_steps.py  ->  docs/images/platform_assembly_steps.png

Build order: base halves -> 10 kg load cell -> base bolted to the front panel -> aluminium angles under P1
-> P2 glued on P1 -> spacer + top screwed to the cell -> cable to the GX16 socket -> mat + calibration.
Needs the STLs from cat_feeder.py and tools/laser_panels.py, and Chrome (three.js from a CDN).
"""
import base64, json, os, subprocess, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import cat_feeder as cf  # noqa: E402

OUT = os.path.join(HERE, "output")
IMG = os.path.join(HERE, "docs", "images")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
os.makedirs(IMG, exist_ok=True)

KIND = {  # colour, opacity, legend
    "print": ("#e8833a", 1.0, "3D printed (PLA)"),
    "mdf": ("#c9a46a", 1.0, "Laser-cut 3 mm MDF"),
    "bought": ("#4a4f57", 1.0, "Bought: load cell, socket"),
    "alu": ("#c4cad2", 1.0, "Aluminium angle 20x20x2"),
    "hw": ("#2f6fb5", 1.0, "Screws, nuts"),
    "cable": ("#1d1d1d", 1.0, "Load-cell cable"),
    "mat": ("#55606b", 1.0, "Rubber mat"),
}

GEO = {}  # name -> (trimesh, kind)


def add(name, mesh, kind):
    GEO[name] = (mesh, kind)


for n in ("cabinet_lower", "platform_base_far", "platform_base_near", "platform_spacer"):
    add(n, trimesh.load(os.path.join(OUT, "stl", n + ".stl")), "print")
for n in ("laser_FP", "laser_P1", "laser_P2"):
    add(n, trimesh.load(os.path.join(OUT, "laser_panels", "3d", n + ".stl")), "mdf")
for n in ("ref_loadcell_10kg", "ref_gx16_socket"):
    add(n, trimesh.load(os.path.join(OUT, "reference", n + ".stl")), "bought")

# ---------------------------------------------------------------- aluminium angles (fit-checked, 288 mm)
Z1 = cf.PTOP_Z0
AY0, AY1 = -321.0, cf.P_SPEC[3] - 25          # 27 mm from the far edge, 25 mm from the near edge
ang = []
for s in (-1, 1):
    xa, xb = (60.0, 80.0) if s > 0 else (-80.0, -60.0)
    lx = (xb - 2, xb) if s > 0 else (xa, xa + 2)
    ang.append(trimesh.creation.box(bounds=((xa, AY0, Z1 - 2), (xb, AY1, Z1))))
    ang.append(trimesh.creation.box(bounds=((lx[0], AY0, Z1 - 20), (lx[1], AY1, Z1))))
add("angles", trimesh.util.concatenate(ang), "alu")


# ---------------------------------------------------------------- hardware
def _cyl(r, a, b, sections=20):
    return trimesh.creation.cylinder(radius=r, segment=[a, b], sections=sections)


def screw(p, axis, L, d, head_d, head_h):
    """p = point where the underside of the head bears; axis = direction the shank goes."""
    p, a = np.asarray(p, float), np.asarray(axis, float)
    return trimesh.util.concatenate([_cyl(head_d / 2, p - a * head_h, p), _cyl(d / 2, p, p + a * L, 12)])


def nut(p, axis, af, h):
    p, a = np.asarray(p, float), np.asarray(axis, float)
    return _cyl(af / 2 / np.cos(np.pi / 6), p, p + a * h, 6)


Y = (0, 1, 0)
ZH = cf.PB_T + cf.PBASE_FLANGE_H / 2
yf = cf.PBASE_SPLIT - cf.WALL                                    # far face of the far flange
add("m3_flange", trimesh.util.concatenate([screw((x, yf, ZH), Y, 10, 3, 5.5, 2.4) for x in cf.P_FLANGE_X]), "hw")
add("nut_flange", trimesh.util.concatenate([nut((x, cf.PBASE_SPLIT + cf.WALL, ZH), Y, 5.5, 2.4)
                                            for x in cf.P_FLANGE_X]), "hw")
add("m5_cell", trimesh.util.concatenate([screw((x, cf.PC_Y, 4.0), (0, 0, 1), 20, 5, 9.5, 2.75)
                                         for x in cf.C10_HOLES_FIX]), "hw")
add("m3_lug", trimesh.util.concatenate([screw((s * 50, -cf.WALL, 20), Y, 10, 3, 5.5, 2.4) for s in (-1, 1)]), "hw")
add("nut_lug", trimesh.util.concatenate([nut((s * 50, 2.5, 20), Y, 5.5, 2.4) for s in (-1, 1)]), "hw")
WS = [(s * 69, y) for s in (-1, 1) for y in (-300, -220, -130, -55)]
add("wood_screws", trimesh.util.concatenate([screw((x, y, Z1 - 2), (0, 0, 1), 6, 3, 5.5, 2) for x, y in WS]), "hw")
HT = cf.PTOP_Z0 - 1.0                                          # stop screw head top (0.5 gap + 0.5 washer)
for nm, sel in (("stop_far", lambda y: y < cf.PBASE_SPLIT), ("stop_near", lambda y: y > cf.PBASE_SPLIT)):
    add(nm, trimesh.util.concatenate([screw((x, y, HT - 3), (0, 0, 1), 12, 3, 5.5, 3) for x, y in cf.POSTS if sel(y)]), "hw")
add("stop_washers", trimesh.util.concatenate([_cyl(3.5, (x, y, Z1 - 0.5), (x, y, Z1)) for x, y in cf.POSTS]), "hw")
add("m4_top", trimesh.util.concatenate([screw((x, cf.PC_Y, Z1 + 3), (0, 0, -1), 20, 4, 7.6, 2.8)
                                        for x in cf.C10_HOLES_FREE]), "hw")

# ---------------------------------------------------------------- cable + GX16 plug, mat
gb = GEO["ref_gx16_socket"][0].bounds
gy, gz = (gb[0][1] + gb[1][1]) / 2, (gb[0][2] + gb[1][2]) / 2
PX = gb[1][0]
path = [(45, cf.PC_Y, 24), (93, cf.PC_Y, 24), (108, cf.PC_Y + 10, 6), (110, -30, 6), (112, 10, 6),
        (112, gy - 30, 6), (PX + 34, gy - 10, gz - 4), (PX + 34, gy, gz)]
seg = []
for a, b in zip(path, path[1:]):
    seg.append(_cyl(2.6, a, b, 10)); seg.append(trimesh.creation.icosphere(1, 2.6).apply_translation(a))
add("cable", trimesh.util.concatenate(seg), "cable")
add("gx16_plug", _cyl(9.5, (PX, gy, gz), (PX + 34, gy, gz), 24), "bought")
mat = cf.oct_inset(cf.P_SPEC, 4.0)
mp = np.asarray(mat, float)[:, :2]
add("mat", trimesh.convex.convex_hull(np.vstack([np.c_[mp, np.full(len(mp), Z1 + 6)],
                                                np.c_[mp, np.full(len(mp), Z1 + 9)]])), "mat")

TOP = ["laser_P1", "laser_P2", "angles", "stop_washers"]
BASE = ["platform_base_far", "platform_base_near"]
CELL = BASE + ["stop_far", "stop_near", "ref_loadcell_10kg", "m5_cell"]
PLAT = CELL + ["platform_spacer"] + TOP + ["m4_top"]
CAB = ["cabinet_lower", "laser_FP", "m3_lug", "nut_lug"]

# ---------------------------------------------------------------- the 8 steps
# items: [name, offset, opacity override or None];  guides: dashed lines [p0, p1]
FRONT = [-620, -760, 560]


def it(name, off=(0, 0, 0), op=None):
    return [name, list(off), op]


def vline(x, y, z0, z1):
    return [[x, y, z0], [x, y, z1]]


STEPS = [
    {"t": "Join the two base halves",
     "hw": "4x M3 x 10 + nut through the middle flanges  |  4x M3 x 12 socket cap into the corner posts",
     "note": "Bolt heads inside the outer half, nuts inside the inner half (the one with the 2 lugs).<br>Corner posts: screw the M3 x 12 in until the top of the head is about 5 mm above the post.",
     "items": [it("platform_base_far", (0, -45, 0)), it("platform_base_near"),
               it("m3_flange", (0, -70, 0)), it("nut_flange", (0, 30, 0)), it("stop_far", (0, -45, 40)), it("stop_near", (0, 0, 40))],
     "guides": [[[x, yf - 70, ZH], [x, cf.PBASE_SPLIT + 35, ZH]] for x in cf.P_FLANGE_X] +
              [vline(x, y - (45 if y < cf.PBASE_SPLIT else 0), 30, HT + 40) for x, y in cf.POSTS],
     "cam": {"target": [0, -190, 10], "dir": FRONT, "half": 250},
     "labels": [["platform_base_far", "Base, outer half (cat end)"], ["platform_base_near", "Base, inner half (lugs)"],
                ["m3_flange", "M3 x 10"], ["nut_flange", "M3 nut"], ["stop_near", "Stop screw M3 x 12", {"side": "R"}]]},
    {"t": "Load cell onto the raised block",
     "hw": "2x M5 x 20 BUTTON head, up from underneath",
     "note": "Cable end on the block (right). The arrow on the cell points DOWN.<br>"
             "A normal M5 cap head is 5 mm tall and sticks out under the base.",
     "items": [it("platform_base_far", op=0.33), it("platform_base_near", op=0.33),
               it("ref_loadcell_10kg", (0, 0, 55)), it("m5_cell", (0, 0, -55))],
     "guides": [vline(x, cf.PC_Y, -55, 85) for x in cf.C10_HOLES_FIX],
     "cam": {"target": [0, -180, 20], "dir": [-650, -700, 420], "half": 180},
     "labels": [["ref_loadcell_10kg", "10 kg load cell"], ["m5_cell", "M5 x 20 button head"],
                ["platform_base_near", "Raised block (fixed end)", {"pull": [27, -178, 15]}]]},
    {"t": "Bolt the base to the front panel",
     "hw": "2x M3 x 10 + nut through the 2 lugs",
     "note": "Do it NOW: the lugs are open only from inside the base.<br>"
             "Nuts go on inside the cabinet, behind the front panel.",
     "items": [it("cabinet_lower", op=0.28), it("laser_FP"), it("platform_base_far"), it("platform_base_near"),
               it("ref_loadcell_10kg"), it("m5_cell"),
               it("m3_lug", (0, -40, 0)), it("nut_lug", (0, 30, 0))],
     "guides": [[[s * 50, -45, 20], [s * 50, 35, 20]] for s in (-1, 1)],
     "cam": {"target": [0, -45, 30], "dir": [-650, -700, 650], "half": 150},
     "labels": [["laser_FP", "Front panel (MDF)", {"pull": [-75, -0.5, 60], "side": "L"}], ["m3_lug", "M3 x 10", {"side": "R"}],
                ["nut_lug", "M3 nut (inside)", {"side": "R"}], ["platform_base_near", "Lug", {"pull": [-50, -4, 28]}]]},
    {"t": "Aluminium angles under P1",
     "hw": "2x angle 20x20x2, 288 mm  |  epoxy + 8x 3 x 6 mm wood screws",
     "note": "Seen from UNDERNEATH. Flange flat on P1, leg pointing down on the outside.<br>"
             "60 mm from the centre line, 27 mm from the back edge, 25 mm from the front edge.",
     "items": [it("laser_P1"), it("angles", (0, 0, -45)), it("wood_screws", (0, 0, -90))],
     "guides": [vline(x, y, Z1 - 92, Z1) for x, y in WS],
     "cam": {"target": [0, -178, 0], "dir": [-560, -640, -700], "half": 250},
     "labels": [["laser_P1", "P1 (MDF), underside"], ["angles", "Aluminium angle"],
                ["wood_screws", "3 x 6 wood screw", {"side": "R"}]]},
    {"t": "Glue P2 on top of P1",
     "hw": "Wood glue (PVA), weights on top, overnight",
     "note": "Glue an M3 washer under P1 over each of the 4 small corner holes.<br>P2's engraved face DOWN. Line up the 2 big holes in P2 over the 2 small<br>"
             "holes in P1 (push the M4 screws through while it sets).",
     "items": [it("laser_P1"), it("angles"), it("laser_P2", (0, 0, 55))],
     "guides": [vline(x, cf.PC_Y, Z1, Z1 + 60) for x in cf.C10_HOLES_FREE],
     "cam": {"target": [0, -178, 50], "dir": FRONT, "half": 240},
     "labels": [["laser_P2", "P2 (MDF), on top"], ["laser_P1", "P1 + angles"]]},
    {"t": "Spacer + top onto the load cell",
     "hw": "2x M4 x 20 pan head, down through P2, P1, spacer into the cell",
     "note": "Then SET THE 4 CORNER STOPS from above with a 2.5 mm hex key: up until the reading drops,<br>"
             "then back one full turn = 0.5 mm gap (see overload_stop_closeup.png).",
     "items": [it(n) for n in CELL] + [it("platform_spacer", (0, 0, 45))] +
              [it(n, (0, 0, 100)) for n in TOP] + [it("m4_top", (0, 0, 160))],
     "guides": [vline(x, cf.PC_Y, 20, 205) for x in cf.C10_HOLES_FREE],
     "cam": {"target": [0, -178, 75], "dir": FRONT, "half": 250},
     "labels": [["laser_P2", "Top (P1 + P2 + angles)"], ["platform_spacer", "Spacer (printed)", {"side": "R"}],
                ["m4_top", "M4 x 20", {"side": "R"}],
                ["stop_far", "Corner stop screw", {"pull": [-80, -330, 37], "side": "L"}]]},
    {"t": "Cable to the socket",
     "hw": "Solder a GX16-5 plug on the cell cable (pinout: docs/WIRING.md)",
     "note": "The cable leaves on the right, between base and top, and runs along the<br>"
             "floor to the GX16 socket on the right side of the cabinet. Leave it slack.",
     "items": [it(n) for n in CAB + PLAT] + [it("ref_gx16_socket"), it("gx16_plug"), it("cable")],
     "guides": [],
     "cam": {"target": [40, -60, 40], "dir": [800, -620, 520], "half": 270},
     "labels": [["cable", "Load-cell cable", {"pull": [110, -100, 6]}], ["gx16_plug", "GX16 plug -> socket"],
                ["laser_P2", "Platform top"]]},
    {"t": "Mat on top, then calibrate",
     "hw": "Rubber mat (or non-slip paint) glued on P2",
     "note": "Stops set (step 6)? Power on empty (it tares itself), then send CAL PLAT 2000<br>"
             "with a 2 kg bottle on it. Check the bottle reads the same front, middle and back.",
     "items": [it(n) for n in CAB + PLAT] + [it("ref_gx16_socket"), it("gx16_plug"), it("cable"),
                                             it("mat", (0, 0, 40))],
     "guides": [vline(0, cf.PC_Y, Z1 + 9, Z1 + 45)],
     "cam": {"target": [0, -100, 60], "dir": FRONT, "half": 270},
     "labels": [["mat", "Rubber mat"], ["cabinet_lower", "Cabinet", {"pull": [-100, 100, 120]}]]},
]
for s in STEPS:
    for n, _, _ in s["items"]:
        assert n in GEO, n


def payload():
    data = {}
    for n, (m, kind) in GEO.items():
        v = m.vertices[m.faces].reshape(-1, 3).astype(np.float32)
        data[n] = {"pos": base64.b64encode(v.tobytes()).decode(), "kind": kind}
    return data


PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:#f6f4f0;font-family:"Segoe UI",system-ui,sans-serif;overflow:hidden}
canvas{display:block}
.lab{position:absolute;font-size:16px;color:#222;background:rgba(255,255,255,.9);padding:3px 7px;border-radius:5px;
     border-left:6px solid #999;white-space:nowrap}
.hd{position:absolute;background:rgba(246,244,240,.92);padding:2px 8px 2px 2px;border-radius:6px;font-size:23px;font-weight:700;color:#2c3038}
.hd b{display:inline-block;width:38px;height:38px;border-radius:19px;background:#2c3038;color:#fff;text-align:center;
      line-height:38px;font-size:21px;margin-right:12px}
.hw{position:absolute;background:rgba(246,244,240,.92);padding:1px 6px;border-radius:4px;font-size:16px;color:#2f6fb5;font-weight:600}
.note{position:absolute;font-size:15px;line-height:1.35;color:#333;background:rgba(255,255,255,.85);padding:6px 10px;
      border-radius:6px}
.title{position:absolute;font-size:32px;font-weight:700;color:#2c3038}
.leg{position:absolute;display:flex;gap:28px;font-size:17px;color:#222}
.leg span{display:inline-block;width:22px;height:16px;margin-right:7px;vertical-align:-2px;border:1px solid #777}
.bom{position:absolute;font-size:16px;line-height:1.45;color:#222}
.frame{position:absolute;border:1px solid #d8d3ca;border-radius:8px}
svg{position:absolute;left:0;top:0;pointer-events:none}
</style></head><body><svg id="ov" width="__W__" height="__H__"></svg>
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js"}}</script>
<script type="module">
import * as THREE from 'three';
const GEO = __GEO__, CFG = __CFG__, KIND = __KIND__, W = __W__, H = __H__;
const r = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true});
r.setSize(W, H); r.setScissorTest(true);
document.body.insertBefore(r.domElement, document.body.firstChild);
const geos = {};
for (const [n, p] of Object.entries(GEO)) {
  const b = Uint8Array.from(atob(p.pos), c => c.charCodeAt(0));
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(b.buffer), 3));
  g.computeVertexNormals();
  geos[n] = {g, kind: p.kind, edges: new THREE.EdgesGeometry(g, 30)};
}
const ov = document.getElementById('ov');
function svg(tag, attrs) { const e = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]); ov.appendChild(e); return e; }
function div(cls, html, x, y) { const d = document.createElement('div'); d.className = cls; d.innerHTML = html;
  d.style.left = x + 'px'; d.style.top = y + 'px'; document.body.appendChild(d); return d; }
r.setViewport(0, 0, W, H); r.setScissor(0, 0, W, H); r.setClearColor(0xf6f4f0); r.clear();
for (const v of CFG.views) {
  const [vx, vy, vw, vh] = v.rect;
  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8478, 1.5));
  const d1 = new THREE.DirectionalLight(0xffffff, 1.5); d1.position.set(-300, -500, 700); scene.add(d1);
  const d2 = new THREE.DirectionalLight(0xffffff, 0.8); d2.position.set(500, 300, -200); scene.add(d2);
  const placed = {};
  for (const [n, off, op] of v.items) {
    const G = geos[n], K = KIND[G.kind];
    const o = op ?? K[1];
    const metal = G.kind === 'alu' || G.kind === 'hw' || G.kind === 'bought';
    const m = new THREE.MeshStandardMaterial({color: new THREE.Color(K[0]), roughness: metal ? 0.4 : 0.8,
        metalness: metal ? 0.35 : 0, side: THREE.DoubleSide, flatShading: true, transparent: o < 1, opacity: o,
        depthWrite: o >= 1});
    const mesh = new THREE.Mesh(G.g, m); mesh.position.set(...off); mesh.renderOrder = o < 1 ? 2 : 1;
    if (o >= 1 && G.kind !== 'cable') mesh.add(new THREE.LineSegments(G.edges,
        new THREE.LineBasicMaterial({color: 0x333333, transparent: true, opacity: 0.35})));
    scene.add(mesh); placed[n] = off;
  }
  for (const [a, b] of v.guides) {
    const g = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(...a), new THREE.Vector3(...b)]);
    const l = new THREE.Line(g, new THREE.LineDashedMaterial({color: 0xc0392b, dashSize: 6, gapSize: 4,
        depthTest: false, transparent: true}));
    l.computeLineDistances(); l.renderOrder = 5; scene.add(l);
  }
  const asp = vw / vh, s = v.cam.half;
  const cam = new THREE.OrthographicCamera(-s * asp, s * asp, s, -s, 1, 8000);
  cam.up.set(0, 0, 1);
  const C = new THREE.Vector3(...v.cam.target), D = v.cam.dir;
  cam.position.set(C.x + D[0], C.y + D[1], C.z + D[2]); cam.lookAt(C); cam.updateMatrixWorld();
  r.setViewport(vx, H - vy - vh, vw, vh); r.setScissor(vx, H - vy - vh, vw, vh); r.render(scene, cam);
  const fr = div('frame', '', vx + 6, vy + 6); fr.style.width = (vw - 12) + 'px'; fr.style.height = (vh - 12) + 'px';
  div('hd', `<b>${v.n}</b>${v.t}`, vx + 22, vy + 18);
  div('hw', v.hw, vx + 72, vy + 62);
  const nt = div('note', v.note, vx + 22, 0); nt.style.top = (vy + vh - nt.offsetHeight - 20) + 'px';
  const toCam = new THREE.Vector3(...D).normalize();
  const items = [];
  for (const [n, text, opt] of v.labels) {
    const o = opt || {}, off = new THREE.Vector3(...placed[n]);
    const pos = geos[n].g.attributes.position;
    let best = null, bd = -1e9;
    for (let k = 0; k < pos.count; k += 3) {
      const p = new THREE.Vector3(pos.getX(k), pos.getY(k), pos.getZ(k));
      const d = o.pull ? -p.distanceTo(new THREE.Vector3(...o.pull)) : p.clone().sub(C).dot(toCam);
      if (d > bd) { bd = d; best = p; }
    }
    const q = best.clone().add(off).project(cam);
    const sx = vx + (q.x + 1) / 2 * vw, sy = vy + (1 - q.y) / 2 * vh;
    items.push({sx, sy, text, kind: geos[n].kind, side: o.side || (sx < vx + vw / 2 ? 'L' : 'R')});
  }
  for (const side of ['L', 'R']) {
    const col = items.filter(i => i.side === side).sort((a, b) => a.sy - b.sy);
    let y = vy + 105;
    for (const it of col) {
      y = Math.max(y, it.sy - 16);
      const d = div('lab', it.text, 0, y); d.style.borderLeftColor = KIND[it.kind][0];
      const w = d.offsetWidth, hh = d.offsetHeight, x = side === 'L' ? vx + 22 : vx + vw - w - 22;
      d.style.left = x + 'px';
      svg('line', {x1: side === 'L' ? x + w : x, y1: y + hh / 2, x2: it.sx, y2: it.sy, stroke: '#333', 'stroke-width': 1.5});
      svg('circle', {cx: it.sx, cy: it.sy, r: 4, fill: '#333'});
      y += hh + 8;
    }
  }
}
div('title', CFG.title, 30, 22);
div('leg', Object.values(KIND).map(k => `<div><span style="background:${k[0]}"></span>${k[2]}</div>`).join(''),
    CFG.legend[0], CFG.legend[1]);
div('bom', CFG.bom, CFG.bom_at[0], CFG.bom_at[1]);
document.title = 'done';
</script></body></html>"""

PW, PH, COLS, TOPH = 870, 860, 4, 80
W, H = PW * COLS, TOPH + PH * 2 + 200
views = []
for i, s in enumerate(STEPS):
    c, rw = i % COLS, i // COLS
    views.append({"n": i + 1, "t": s["t"], "hw": s["hw"], "note": s["note"], "items": s["items"],
                  "guides": s["guides"], "cam": s["cam"], "labels": s["labels"],
                  "rect": [c * PW, TOPH + rw * PH, PW, PH]})
BOM = ("<b>Hardware for the platform</b><br>"
       "4x M3 x 10 + nut (base halves) &nbsp;&middot;&nbsp; 2x M3 x 10 + nut (lugs to front panel) &nbsp;&middot;&nbsp; "
       "2x M5 x 20 button head (cell to base) &nbsp;&middot;&nbsp; 2x M4 x 20 pan head (top to cell) &nbsp;&middot;&nbsp; "
       "4x M3 x 12 socket cap + 4x M3 washer (corner stops), 2.5 mm hex key<br>"
       "2x aluminium angle 20 x 20 x 2 mm, 288 mm long &nbsp;&middot;&nbsp; 8x 3 x 6 mm wood screws &nbsp;&middot;&nbsp; "
       "epoxy &nbsp;&middot;&nbsp; wood glue (PVA) &nbsp;&middot;&nbsp; GX16-5 plug &nbsp;&middot;&nbsp; rubber mat about 190 x 330 mm")
cfg = {"views": views, "title": "Weighing platform: assembly step by step  (red dashes = where each part goes)",
       "legend": [30, TOPH + 2 * PH + 22], "bom": BOM, "bom_at": [30, TOPH + 2 * PH + 70]}
kinds = {k: list(v) for k, v in KIND.items()}
html = (PAGE.replace("__GEO__", json.dumps(payload())).replace("__CFG__", json.dumps(cfg))
        .replace("__KIND__", json.dumps(kinds)).replace("__W__", str(W)).replace("__H__", str(H)))
page = os.path.join(OUT, "_platform_steps.html")
open(page, "w", encoding="utf-8").write(html)
png = os.path.join(IMG, "platform_assembly_steps.png")
subprocess.run([CHROME, "--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--hide-scrollbars",
                f"--window-size={W},{H}", "--virtual-time-budget=90000", f"--screenshot={png}",
                "file:///" + page.replace("\\", "/")], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.remove(page)
print("wrote", png)
