"""Close-up cut-away of one platform corner stop: the current fixed post vs the proposed adjustable stop.

  python tools/overload_stop_view.py  ->  docs/images/overload_stop_closeup.png

Local coordinates: the post axis is at x=0, y=0 (real position x=+-80, y=-330 / -26); everything is cut in half
on the plane y=0 so the inside shows. Heights are the real ones from cat_feeder.py.
"""
import base64, json, os, subprocess, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import cat_feeder as cf  # noqa: E402

IMG = os.path.join(HERE, "docs", "images")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

COL = {"print": "#e8833a", "mdf": "#c9a46a", "steel": "#8f98a3", "alu": "#c4cad2", "key": "#2b2f36",
       "mat": "#55606b"}

Z0 = cf.PB_T                       # base floor top 2.5
ZT = cf.PTOP_Z0                    # underside of P1, 38.2
POST_R = 5.0
XL, XR, YB = -20.0, 24.0, 22.0     # platform edge is 20 mm left of the post


def hull(pts):
    return trimesh.convex.convex_hull(np.asarray(pts, float))


def half_tube(ri, ro, z0, z1, n=28):
    """Half of a tube (y >= 0), built from convex wedges. ri = 0 gives a half cylinder."""
    out = []
    for k in range(n):
        a0, a1 = np.pi * k / n, np.pi * (k + 1) / n
        ring = [(r * np.cos(a), r * np.sin(a)) for a in (a0, a1) for r in (ri, ro)]
        out.append(hull([(x, y, z) for x, y in ring for z in (z0, z1)]))
    return trimesh.util.concatenate(out)


def box(x0, x1, y0, y1, z0, z1):
    return trimesh.creation.box(bounds=((x0, y0, z0), (x1, y1, z1)))


def plate_with_hole(r, z0, z1):
    if r <= 0:
        return box(XL, XR, 0, YB, z0, z1)
    return trimesh.util.concatenate([box(XL, -r, 0, YB, z0, z1), box(r, XR, 0, YB, z0, z1),
                                     box(-r, r, r, YB, z0, z1), half_tube(r, r * 1.45, z0, z1)])


def post_with_hole(top, r_hole, depth):
    if r_hole <= 0:
        return half_tube(0, POST_R, Z0 - 3, top)
    return trimesh.util.concatenate([half_tube(0, POST_R, Z0 - 3, top - depth),
                                     half_tube(r_hole, POST_R, top - depth, top)])


def screw_half(head_top, L):
    hb = head_top - 3.0
    socket = half_tube(0, 1.45, head_top - 1.6, head_top + 0.01, 6)
    return (trimesh.util.concatenate([half_tube(1.45, 2.75, hb, head_top), half_tube(0, 2.75, hb, head_top - 1.6),
                                      half_tube(0, 1.5, hb - L, hb)]), socket)


def scene_current():
    top = ZT - cf.OVERLOAD_GAP
    return {"items": [[post_with_hole(top, 0, 0), "print"], [plate_with_hole(0, ZT, ZT + 3), "mdf"],
                      [plate_with_hole(0, ZT + 3, ZT + 6), "mdf"], [box(XL, XR, 0, YB, Z0 - 3, Z0), "print"]],
            "gap": [top, ZT], "gap_text": "1.0 mm (fixed)"}


# proposed: post 6 mm shorter, M3 x 12 socket cap self-tapped into a 2.6 mm pilot, washer under P1, 3 mm key hole
POST_TOP = 32.0
WASH = 0.5
HEAD_TOP = ZT - WASH - 0.5         # 0.5 mm gap to the washer


def scene_new(with_key=False):
    s, sock = screw_half(HEAD_TOP, 12)
    items = [[post_with_hole(POST_TOP, cf.M3_PILOT / 2, 12), "print"], [box(XL, XR, 0, YB, Z0 - 3, Z0), "print"],
             [plate_with_hole(1.5, ZT, ZT + 3), "mdf"], [plate_with_hole(1.5, ZT + 3, ZT + 6), "mdf"],
             [half_tube(1.6, 3.5, ZT - WASH, ZT), "steel"], [s, "steel"], [sock, "key"]]
    if with_key:
        items.append([trimesh.util.concatenate([
            trimesh.creation.cylinder(radius=1.1, segment=[(0, 0, HEAD_TOP - 1.5), (0, 0, ZT + 26)], sections=6),
            trimesh.creation.cylinder(radius=1.1, segment=[(0, 0, ZT + 26), (22, 0, ZT + 26)], sections=6)]), "key"])
    return {"items": items, "gap": [HEAD_TOP, ZT - WASH], "gap_text": "0.5 mm (set by hand)"}


def mesh_payload(items):
    out = []
    for m, kind in items:
        v = m.vertices[m.faces].reshape(-1, 3).astype(np.float32)
        out.append({"pos": base64.b64encode(v.tobytes()).decode(), "color": COL[kind]})
    return out


V = [
    {"title": "Now: fixed post", "sub": "Printed post, 1 mm under the top. Not adjustable.",
     **scene_current(), "half": 19, "target": [2, 0, 34],
     "labels": [["Platform top P2 (MDF)", [12, 0, ZT + 4.5], "R"], ["Platform top P1 (MDF)", [12, 0, ZT + 1.5], "R"],
                ["Printed post (part of the base)", [POST_R, 0, 27], "R"]],
     "note": "<b>Problem 1:</b> the load cell bends only about 0.2-0.4 mm at its full 10 kg, so a hard landing "
             "overloads it before the top reaches the post.<br><b>Problem 2:</b> print tolerances, MDF warp and the "
             "cell twisting under a cat on one side can use up 1 mm at a corner, so the cat reads light."},
    {"title": "Proposed: adjustable stop", "sub": "A screw in the post; its head is the stop.",
     **scene_new(), "half": 19, "target": [2, 0, 33],
     "labels": [["3 mm hole through P1 + P2 (for the hex key)", [0, 0, ZT + 6], "R"],
                ["M3 washer glued under P1 (stops the head denting the MDF)", [3.5, 0, ZT - 0.25], "R"],
                ["M3 x 12 socket cap screw: the head is the stop", [2.75, 0, HEAD_TOP - 1.5], "R"],
                ["Screw cuts its own thread in a 2.6 mm hole in the post (friction holds it)", [1.3, 0, 26], "R"],
                ["Post printed 6 mm shorter", [POST_R, 0, POST_TOP - 3], "R"]],
     "note": "The post stops 6 mm lower and the screw head stands up out of it. Turning the screw raises or lowers "
             "the head, so the gap can be set exactly on the finished platform."},
    {"title": "Setting it (after the platform is built)", "sub": "2.5 mm hex key, from above, through the hole.",
     **scene_new(True), "half": 27, "target": [6, 0, 40],
     "labels": [["2.5 mm hex key", [12, 0, ZT + 26], "R"]],
     "note": "<b>1.</b> Platform empty, power on, watch the platform reading on the web page.<br>"
             "<b>2.</b> Turn the screw anticlockwise (head rises) until the reading drops: the head is touching.<br>"
             "<b>3.</b> Turn it back clockwise exactly <b>one full turn</b>. An M3 thread moves 0.5 mm per turn, "
             "so the gap is now 0.5 mm.<br><b>4.</b> Do all 4 corners. Test: 5 kg bag on each corner, all 4 should read "
             "the same. The mat covers the holes."},
]

PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:#f6f4f0;font-family:"Segoe UI",system-ui,sans-serif;overflow:hidden}
.t{position:absolute;font-size:26px;font-weight:700;color:#2c3038}.s{position:absolute;font-size:17px;color:#555}
.lab{position:absolute;font-size:16px;background:rgba(255,255,255,.92);padding:3px 8px;border-radius:5px;
     border-left:5px solid #2c3038;max-width:330px}
.note{position:absolute;font-size:16px;line-height:1.45;color:#222;background:#fff;padding:10px 14px;border-radius:8px;
      border:1px solid #ddd}
.gap{position:absolute;font-size:19px;font-weight:700;color:#c0392b;background:rgba(255,255,255,.9);padding:1px 6px;
     border-radius:4px}
.frame{position:absolute;border:1px solid #d8d3ca;border-radius:8px}
.big{position:absolute;font-size:30px;font-weight:700;color:#2c3038}
svg{position:absolute;left:0;top:0}
</style></head><body><svg id="ov" width="__W__" height="__H__"></svg>
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js"}}</script>
<script type="module">
import * as THREE from 'three';
const V = __V__, W = __W__, H = __H__, PW = __PW__, PH = __PH__, TOP = __TOP__;
const r = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true});
r.setSize(W, H); r.setScissorTest(true); document.body.insertBefore(r.domElement, document.body.firstChild);
r.setViewport(0, 0, W, H); r.setScissor(0, 0, W, H); r.setClearColor(0xf6f4f0); r.clear();
const ov = document.getElementById('ov');
function svg(t, a) { const e = document.createElementNS('http://www.w3.org/2000/svg', t); for (const k in a) e.setAttribute(k, a[k]); ov.appendChild(e); return e; }
function div(c, h, x, y) { const d = document.createElement('div'); d.className = c; d.innerHTML = h; d.style.left = x + 'px'; d.style.top = y + 'px'; document.body.appendChild(d); return d; }
const VH = PH - 250;
V.forEach((v, i) => {
  const vx = i * PW, vy = TOP;
  const sc = new THREE.Scene();
  sc.add(new THREE.HemisphereLight(0xffffff, 0x8a8478, 1.6));
  const d1 = new THREE.DirectionalLight(0xffffff, 1.4); d1.position.set(-200, -600, 500); sc.add(d1);
  for (const m of v.meshes) {
    const b = Uint8Array.from(atob(m.pos), c => c.charCodeAt(0));
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(b.buffer), 3));
    g.computeVertexNormals();
    const mesh = new THREE.Mesh(g, new THREE.MeshStandardMaterial({color: m.color, roughness: .7, metalness: .1, flatShading: true, side: THREE.DoubleSide}));
    mesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(g, 25), new THREE.LineBasicMaterial({color: 0x333333, transparent: true, opacity: .45})));
    sc.add(mesh);
  }
  const asp = (PW - 40) / VH, s = v.half;
  const cam = new THREE.OrthographicCamera(-s * asp, s * asp, s, -s, 1, 3000); cam.up.set(0, 0, 1);
  const C = new THREE.Vector3(...v.target); cam.position.set(C.x - 160, C.y - 900, C.z + 170); cam.lookAt(C); cam.updateMatrixWorld();
  const rx = vx + 20, ry = vy + 90;
  r.setViewport(rx, H - ry - VH, PW - 40, VH); r.setScissor(rx, H - ry - VH, PW - 40, VH); r.render(sc, cam);
  const P = p => { const q = new THREE.Vector3(...p).project(cam); return [rx + (q.x + 1) / 2 * (PW - 40), ry + (1 - q.y) / 2 * VH]; };
  const fr = div('frame', '', vx + 8, vy); fr.style.width = (PW - 16) + 'px'; fr.style.height = (PH - 10) + 'px';
  div('t', v.title, vx + 26, vy + 14); div('s', v.sub, vx + 26, vy + 52);
  // gap dimension
  const [ax, ay] = P([-8, 0, v.gap[0]]), [bx, by] = P([-8, 0, v.gap[1]]);
  const [hx, hy] = P([-2.75, 0, v.gap[0]]), [tx, ty] = P([-2.75, 0, v.gap[1]]);
  svg('line', {x1: hx, y1: hy, x2: ax - 60, y2: ay, stroke: '#c0392b', 'stroke-width': 1.5});
  svg('line', {x1: tx, y1: ty, x2: bx - 60, y2: by, stroke: '#c0392b', 'stroke-width': 1.5});
  svg('line', {x1: ax - 50, y1: ay + 40, x2: ax - 50, y2: ay, stroke: '#c0392b', 'stroke-width': 2.5});
  svg('line', {x1: bx - 50, y1: by - 40, x2: bx - 50, y2: by, stroke: '#c0392b', 'stroke-width': 2.5});
  svg('path', {d: `M${ax-50},${ay} l-6,10 l12,0 z`, fill: '#c0392b'});
  svg('path', {d: `M${bx-50},${by} l-6,-10 l12,0 z`, fill: '#c0392b'});
  const gd = div('gap', 'gap ' + v.gap_text, 0, by - 82); gd.style.left = (ax - 50 - gd.offsetWidth / 2) + 'px';
  let y = ry + 20;
  const lab = v.labels.map(([t, p, side]) => ({t, p: P(p)})).sort((a, b) => a.p[1] - b.p[1]);
  for (const L of lab) {
    y = Math.max(y, L.p[1] - 16);
    const d = div('lab', L.t, 0, y); const w = d.offsetWidth, hh = d.offsetHeight, x = vx + PW - w - 30;
    d.style.left = x + 'px';
    svg('line', {x1: x, y1: y + hh / 2, x2: L.p[0], y2: L.p[1], stroke: '#333', 'stroke-width': 1.4});
    svg('circle', {cx: L.p[0], cy: L.p[1], r: 4, fill: '#333'});
    y += hh + 10;
  }
  const n = div('note', v.note, vx + 26, 0); n.style.width = (PW - 82) + 'px'; n.style.top = (vy + PH - n.offsetHeight - 26) + 'px';
});
div('big', 'Platform corner stop (one of 4), cut in half', 30, 18);
document.title = 'done';
</script></body></html>"""

PW, PH, TOP = 1150, 1150, 70
W, H = PW * 3, TOP + PH + 10
views = [{k: v[k] for k in ("title", "sub", "half", "target", "labels", "note", "gap", "gap_text")} | {
    "meshes": mesh_payload(v["items"])} for v in V]
html = (PAGE.replace("__V__", json.dumps(views)).replace("__W__", str(W)).replace("__H__", str(H))
        .replace("__PW__", str(PW)).replace("__PH__", str(PH)).replace("__TOP__", str(TOP)))
page = os.path.join(HERE, "output", "_stop_view.html")
open(page, "w", encoding="utf-8").write(html)
png = os.path.join(IMG, "overload_stop_closeup.png")
subprocess.run([CHROME, "--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--hide-scrollbars",
                f"--window-size={W},{H}", "--virtual-time-budget=60000", f"--screenshot={png}",
                "file:///" + page.replace("\\", "/")], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.remove(page)
print("wrote", png)
