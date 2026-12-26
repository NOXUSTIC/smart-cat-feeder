"""Angled cut-away of both load-cell mountings, made from the real parts in cat_feeder.py.

  python tools/load_cell_view.py  ->  docs/images/load_cell_mounting_3d.png

Each scale is cut in half on the plane through its screw axes, so the screws show inside the parts.
Screws are drawn at their real sizes (ISO socket cap / countersunk heads).
"""
import base64, json, os, subprocess, sys
import numpy as np
import cadquery as cq
import trimesh

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import cat_feeder as cf  # noqa: E402

IMG = os.path.join(HERE, "docs", "images")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def tri(shape, tol=0.08):
    v, f = shape.tessellate(tol, 0.2)
    return trimesh.Trimesh([(p.x, p.y, p.z) for p in v], f, process=False)


def crop(wp, box):
    s = wp.val() if hasattr(wp, "val") else wp
    try:
        return s.intersect(box)
    except Exception:
        return None


def cyl(x, y, z0, z1, d, n=32):
    return trimesh.creation.cylinder(radius=d / 2, segment=[(x, y, z0), (x, y, z1)], sections=n)


def socket_screw(x, y, z_under_head, L, d, head_d, head_h, up):
    """Socket cap screw. up=True: head below, shaft goes up. up=False: head above, shaft goes down."""
    s = 1 if up else -1
    head = cyl(x, y, z_under_head - s * head_h, z_under_head, head_d)
    shaft = cyl(x, y, z_under_head, z_under_head + s * L, d * 0.92)
    return [head, shaft]


def csk_screw(x, y, z_top, L, d, head_d):
    hh = (head_d - d) / 2                                        # 90 deg head
    cone = trimesh.creation.cone(radius=head_d / 2, height=hh, sections=32)
    cone.apply_transform(trimesh.transformations.rotation_matrix(np.pi, (1, 0, 0)))
    cone.apply_translation((x, y, z_top))
    cap = cyl(x, y, z_top - 0.01, z_top, head_d)
    return [cone, cap, cyl(x, y, z_top - L, z_top - hh + 0.1, d * 0.92)]


def scene(cell_ref, yc, parts, x0, x1, z0, z1, depth, screws):
    box = cq.Solid.makeBox(x1 - x0, depth, z1 - z0, cq.Vector(x0, yc, z0))
    items = []
    for name, col in parts:
        s = crop(cf.PRINT[name](), box)
        if s is not None and s.Volume() > 1:
            items.append([tri(s), col])
    for sol in cq.Compound.makeCompound(cf.ref_parts()[cell_ref].vals()).Solids():
        m = tri(sol).slice_plane((0, yc, 0), (0, 1, 0))       # mesh cut: the vendor model's threads upset the CAD cut
        if len(m.faces):
            items.append([m, "#c4cad2"])
    for m in screws:                    # screws stay whole: they show in the cut holes
        items.append([m, "#59616c"])
    return items


def payload(items):
    out = []
    for m, col in items:
        v = m.vertices[m.faces].reshape(-1, 3).astype(np.float32)
        out.append({"pos": base64.b64encode(v.tobytes()).decode(), "color": col})
    return out


ORANGE, YELLOW, SAGE = "#e8833a", "#f2c14e", "#8fb57e"
PY, BY = cf.PC_Y, cf.BOWL_Y
ZT = cf.PTOP_Z0 + cf.PTOP_T                                       # 40.7 platform walking surface
plat_screws = []
for x in cf.C10_HOLES_FIX:                                        # M5 x 16 from below, head in the 4 mm recess
    plat_screws += socket_screw(x, PY, 4.0, 16, 5, 8.5, 5, True)
for x in cf.C10_HOLES_FREE:                                       # M4 x 20 countersunk from above
    plat_screws += csk_screw(x, PY, ZT, 20, 4, 8.0)
bowl_screws = []
for x in cf.C1_HOLES_FIX:                                         # M4 x 16 from below the shelf
    bowl_screws += socket_screw(x, BY, cf.SH_Z, 16, 4, 7, 4, True)
for x in cf.C1_HOLES_FREE:                                        # M4 x 16 from above, head in the 9 mm well
    bowl_screws += socket_screw(x, BY, cf.BOWL_Z0, 16, 4, 7, 4, False)

V = [
    {"title": "Cat platform: 10 kg load cell", "sub": "cut in half through the screws",
     "items": scene("ref_loadcell_10kg", PY,
                    [("platform_base_far", ORANGE), ("platform_base_near", ORANGE), ("platform_spacer", YELLOW),
                     ("platform_top_far", ORANGE), ("platform_top_near", ORANGE)],
                    -58, 58, -6, 44, 26, plat_screws),
     "target": [0, PY + 10, 19], "half": 52,
     "labels": [["Platform top (the cat stands here)", [50, PY, ZT - 1]],
                ["2 × M4 x 20mm countersunk, from above, through top + spacer", [-27.5, PY, ZT]],
                ["Spacer (free end)", [-40, PY, 33]],
                ["10 kg load cell", [-30, PY, 21]],
                ["Strain gauges: nothing may touch", [0, PY + 3, 27.7]],
                ["Block on the base (fixed end, cable end)", [40, PY, 9]],
                ["Platform base (on the floor)", [50, PY, 1.2]],
                ["2 × M5 x 16mm socket cap from below, heads in recesses", [27.5, PY, -0.5]]]},
    {"title": "Bowl scale: 1 kg load cell", "sub": "cut in half through the screws",
     "items": scene("ref_loadcell_1kg", BY,
                    [("bowl_shelf", ORANGE), ("bowl_spacer", YELLOW), ("bowl_plate", SAGE)],
                    -58, 58, 50, 100, 26, bowl_screws),
     "target": [0, BY + 10, 74], "half": 52,
     "labels": [["Bowl plate (heads sit in 9 mm wells)", [50, BY, cf.BOWL_Z0 - 1]],
                ["2 × M4 x 16mm from above, through plate + spacer", [-28, BY, cf.BOWL_Z0 + 4]],
                ["Spacer (free end)", [-40, BY, 83.6]],
                ["1 kg load cell", [-30, BY, 74]],
                ["Strain gauges: nothing may touch", [0, BY + 3, 80.6]],
                ["Block on the shelf (fixed end, cable end)", [40, BY, 63]],
                ["Bowl shelf (on the wall rails)", [50, BY, 57.2]],
                ["2 × M4 x 16mm from below the shelf", [27.8, BY, 52.5]]]},
]

PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:#f6f4f0;font-family:"Segoe UI",system-ui,sans-serif;overflow:hidden}
.t{position:absolute;font-size:26px;font-weight:700;color:#2c3038}.s{position:absolute;font-size:17px;color:#555}
.lab{position:absolute;font-size:16px;background:rgba(255,255,255,.93);padding:3px 8px;border-radius:5px;
     border-left:5px solid #2c3038;max-width:300px}
.frame{position:absolute;border:1px solid #d8d3ca;border-radius:8px}
.big{position:absolute;font-size:30px;font-weight:700;color:#2c3038}
svg{position:absolute;left:0;top:0}
</style></head><body><svg id="ov" width="__W__" height="__H__"></svg>
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js"}}</script>
<script type="module">
import * as THREE from 'three';
const V = __V__, W = __W__, H = __H__, PW = __PW__, PH = __PH__, TOP = __TOP__, LW = 330;
const r = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true});
r.setSize(W, H); r.setScissorTest(true); document.body.insertBefore(r.domElement, document.body.firstChild);
r.setViewport(0, 0, W, H); r.setScissor(0, 0, W, H); r.setClearColor(0xf6f4f0); r.clear();
const ov = document.getElementById('ov');
function svg(t, a) { const e = document.createElementNS('http://www.w3.org/2000/svg', t); for (const k in a) e.setAttribute(k, a[k]); ov.appendChild(e); return e; }
function div(c, h, x, y) { const d = document.createElement('div'); d.className = c; d.innerHTML = h; d.style.left = x + 'px'; d.style.top = y + 'px'; document.body.appendChild(d); return d; }
const VW = PW - LW - 40, VH = PH - 110;
V.forEach((v, i) => {
  const vx = i * PW, vy = TOP;
  const sc = new THREE.Scene();
  sc.add(new THREE.HemisphereLight(0xffffff, 0x8a8478, 1.5));
  const d1 = new THREE.DirectionalLight(0xffffff, 1.5); d1.position.set(-300, -500, 600); sc.add(d1);
  for (const m of v.meshes) {
    const b = Uint8Array.from(atob(m.pos), c => c.charCodeAt(0));
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(b.buffer), 3));
    g.computeVertexNormals();
    const mesh = new THREE.Mesh(g, new THREE.MeshStandardMaterial({color: m.color, roughness: .65, metalness: .1, flatShading: true, side: THREE.DoubleSide}));
    mesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(g, 30), new THREE.LineBasicMaterial({color: 0x333333, transparent: true, opacity: .4})));
    sc.add(mesh);
  }
  const asp = VW / VH, s = v.half;
  const cam = new THREE.OrthographicCamera(-s * asp, s * asp, s, -s, 1, 3000); cam.up.set(0, 0, 1);
  const C = new THREE.Vector3(...v.target); cam.position.set(C.x - 420, C.y - 800, C.z + 380); cam.lookAt(C); cam.updateMatrixWorld();
  const rx = vx + 20, ry = vy + 90;
  r.setViewport(rx, H - ry - VH, VW, VH); r.setScissor(rx, H - ry - VH, VW, VH); r.render(sc, cam);
  const P = p => { const q = new THREE.Vector3(...p).project(cam); return [rx + (q.x + 1) / 2 * VW, ry + (1 - q.y) / 2 * VH]; };
  const fr = div('frame', '', vx + 8, vy); fr.style.width = (PW - 16) + 'px'; fr.style.height = (PH - 10) + 'px';
  div('t', v.title, vx + 26, vy + 14); div('s', v.sub, vx + 26, vy + 52);
  let y = ry;
  const lab = v.labels.map(([t, p]) => ({t, p: P(p)})).sort((a, b) => a.p[1] - b.p[1]);
  for (const L of lab) {
    y = Math.max(y, L.p[1] - 16);
    const d = div('lab', L.t, vx + PW - LW - 20, y); const hh = d.offsetHeight;
    svg('line', {x1: vx + PW - LW - 20, y1: y + hh / 2, x2: L.p[0], y2: L.p[1], stroke: '#333', 'stroke-width': 1.4});
    svg('circle', {cx: L.p[0], cy: L.p[1], r: 4, fill: '#333'});
    y += hh + 12;
  }
});
div('big', 'How the load cells are screwed in (angled view, cut through the screws)', 30, 18);
document.title = 'done';
</script></body></html>"""

PW, PH, TOP = 1150, 900, 70
W, H = PW * 2, TOP + PH + 10
views = [{k: v[k] for k in ("title", "sub", "half", "target", "labels")} | {"meshes": payload(v["items"])} for v in V]
html = (PAGE.replace("__V__", json.dumps(views)).replace("__W__", str(W)).replace("__H__", str(H))
        .replace("__PW__", str(PW)).replace("__PH__", str(PH)).replace("__TOP__", str(TOP)))
page = os.path.join(HERE, "output", "_load_cell_view.html")
open(page, "w", encoding="utf-8").write(html)
png = os.path.join(IMG, "load_cell_mounting_3d.png")
subprocess.run([CHROME, "--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--hide-scrollbars",
                f"--window-size={W},{H}", "--virtual-time-budget=60000", f"--screenshot={png}",
                "file:///" + page.replace("\\", "/")], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.remove(page)
print("wrote", png)
