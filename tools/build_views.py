"""3D images of the final build, coloured by how each part is made:
  3D printed (PLA) | laser-cut MDF | laser-cut clear acrylic | bought (electronics, load cells, motor, bowl)

  python tools/build_views.py
    -> docs/images/build_3d_materials.png   assembled: front, rear, cut-away, with labels
    -> docs/images/build_assembly_exploded.png   exploded assembly with numbered steps

Needs: cat_feeder.py and tools/laser_panels.py run first (STLs in output/), Chrome (three.js from a CDN).
"""
import base64, json, os, subprocess, sys
import numpy as np
import trimesh
from shapely.geometry import Polygon

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
import cat_feeder as cf  # noqa: E402
import hopper_v8 as hv  # noqa: E402

OUT = os.path.join(HERE, "output")
IMG = os.path.join(HERE, "docs", "images")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
os.makedirs(IMG, exist_ok=True)

KIND = {  # colour, opacity, legend text
    "print": ("#e8833a", 1.0, "3D printed (PLA)"),
    "mdf": ("#c9a46a", 1.0, "Laser-cut 3 mm MDF"),
    "acrylic": ("#7fc4ef", 0.38, "Laser-cut 3 mm clear acrylic"),
    "bought": ("#4a4f57", 1.0, "Bought: electronics, load cells, motor, bowl"),
}

# ------------------------------------------------------------------ meshes
MESH = {}       # name -> (trimesh, kind)


def load(path, name, kind):
    MESH[name] = (trimesh.load(path), kind)


PRINTED = ["cabinet_lower", "cabinet_upper", "roof", "auger_tube", "auger_screw", "motor_cover", "cable_duct",
           "platform_base_far", "platform_base_near", "platform_spacer", "bowl_spacer", "bowl_plate",
           "nfc_holder", "nfc_clips", "expansion_plate"]
for n in PRINTED:
    load(os.path.join(OUT, "stl", n + ".stl"), n, "print")
if os.path.exists(os.path.join(OUT, "laser_hopper", "hopper_adapter.stl")):     # old sheet hopper (removed)
    load(os.path.join(OUT, "laser_hopper", "hopper_adapter.stl"), "hopper_adapter", "print")
for f in sorted(os.listdir(os.path.join(OUT, "laser_panels", "3d"))):
    load(os.path.join(OUT, "laser_panels", "3d", f), f[:-4], "mdf")
for f in sorted(os.listdir(os.path.join(OUT, "reference"))):
    load(os.path.join(OUT, "reference", f), f[:-4], "bought")


def slab(pts, z0, z1):
    """Convex plate (every outline used here is convex)."""
    p = np.asarray(pts, float)[:, :2]
    return trimesh.convex.convex_hull(np.vstack([np.c_[p, np.full(len(p), z0)], np.c_[p, np.full(len(p), z1)]]))


# acrylic hopper: 8 walls, 8 funnel faces, neck; lid L1 + L2 + handle
zt = hv.Z_ROOF + hv.BOX_H
walls = [slab([hv.OUTER[i], hv.OUTER[(i + 1) % 8], hv.INNER[(i + 1) % 8], hv.INNER[i]], hv.Z_ROOF, zt)
         for i in range(8)]
faces = []
for _, P in hv.funnel_faces():
    P = np.asarray(P, float)
    nrm = np.cross(P[1] - P[0], P[2] - P[0]); nrm /= np.linalg.norm(nrm)
    if nrm[2] < 0:
        nrm = -nrm
    faces.append(trimesh.convex.convex_hull(np.vstack([P, P - nrm * hv.T])))
nx, ny0, ny1, T = hv.SLOT_X / 2, hv.YC - hv.SLOT_Y / 2, hv.YC + hv.SLOT_Y / 2, hv.T
neck = [trimesh.creation.box(bounds=b) for b in (
    ((-nx - T, ny0 - T, hv.Z_NECK0), (nx + T, ny0, hv.ZB)), ((-nx - T, ny1, hv.Z_NECK0), (nx + T, ny1 + T, hv.ZB)),
    ((-nx - T, ny0, hv.Z_NECK0), (-nx, ny1, hv.ZB)), ((nx, ny0, hv.Z_NECK0), (nx + T, ny1, hv.ZB)))]
MESH["acrylic_hopper"] = (trimesh.util.concatenate(walls + faces + neck), "acrylic")
lid = [slab(cf.PLAN, zt, zt + T), slab(cf.oct_inset(cf.PLAN_SPEC, T + 0.4), zt - T, zt)]
MESH["acrylic_lid"] = (trimesh.util.concatenate(lid), "acrylic")
MESH["acrylic_lid_handle"] = (trimesh.creation.box(bounds=((-30, cf.CY1 / 2 - 4.5, zt + T), (30, cf.CY1 / 2 + 4.5, zt + T + 14))),
                              "acrylic")

# ------------------------------------------------------------------ groups (exploded offsets) and step text
GROUPS = [  # step, title, offset, members
    (1, "Platform base + 10 kg load cell + spacer", (0, -360, -40),
     ["platform_base_far", "platform_base_near", "ref_loadcell_10kg", "platform_spacer"]),
    (2, "Platform top: 2 MDF layers glued", (0, -360, 40), ["laser_P1", "laser_P2"]),
    (3, "Cabinet lower + electronics bay (Mega, controller PCB, 5 V modules, sockets)", (0, 0, 0),
     ["cabinet_lower", "ref_arduino_mega2560", "ref_controller_pcb", "ref_mp1584_1", "ref_mp1584_2", "ref_mp1584_3",
      "ref_hx711_platform", "ref_hx711_bowl", "ref_dc_jack", "ref_rocker_switch", "ref_gx16_socket"]),
    (4, "Electronics lid (MDF) + cable collar", (0, 0, 70), ["laser_EL", "laser_C1", "laser_C2"]),
    (5, "Bowl shelf (2 MDF layers) + NFC reader under it + 1 kg cell, bowl plate, bowl", (0, 0, 140),
     ["laser_S1", "laser_S2", "laser_B1", "laser_B2", "nfc_holder", "nfc_clips", "ref_pn532_nfc", "ref_loadcell_1kg",
      "bowl_spacer", "bowl_plate", "ref_bowl"]),
    (6, "Cabinet upper", (0, 0, 280), ["cabinet_upper", "expansion_plate"]),
    (7, "Auger tube inside the upper cabinet", (0, 0, 280), ["auger_tube"]),
    (8, "Auger screw slides in from the back", (0, 90, 280), ["auger_screw"]),
    (9, "Motor + motor cover + cable duct (back)", (0, 170, 280), ["ref_nema17_stepper", "motor_cover", "cable_duct"]),
    (10, "Front panel (MDF) with distance sensor + display", (0, -190, 0), ["laser_FP", "ref_vl53l0x", "ref_oled_ssd1306"]),
    (11, "Roof", (0, 0, 360), ["roof"]),
    (12, "Hopper adapter (in the roof slot)", (0, 0, 400), ["hopper_adapter"]),
    (13, "Hopper (clear acrylic)", (0, 0, 460), ["acrylic_hopper"]),
    (14, "Hopper lid (acrylic)", (0, 0, 560), ["acrylic_lid", "acrylic_lid_handle"]),
]
grouped = {m for g in GROUPS for m in g[3]}
missing = set(MESH) - grouped
assert not missing, f"meshes not in a group: {missing}"


def payload(explode):
    data, index = [], {}
    shade = {}
    for step, _, off, members in GROUPS:
        for n in members:
            m, kind = MESH[n]
            v = m.vertices[m.faces].reshape(-1, 3).astype(np.float32)
            if explode:
                v = v + np.array(off, np.float32)
            col, op, _ = KIND[kind]
            k = shade.get(kind, 0); shade[kind] = k + 1
            index[n] = len(data)
            data.append({"name": n, "pos": base64.b64encode(v.tobytes()).decode(), "color": col, "opacity": op,
                         "kind": kind, "tone": (k % 3)})
    return data, index


PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:#f6f4f0;font-family:"Segoe UI",system-ui,sans-serif;overflow:hidden}
canvas{display:block}
.lab{position:absolute;font-size:17px;line-height:1.15;color:#222;background:rgba(255,255,255,.88);
     padding:3px 7px;border-radius:5px;border-left:6px solid #999;white-space:nowrap}
.lab small{display:block;font-size:13px;color:#555}
.title{position:absolute;font-size:24px;font-weight:700;color:#2c3038}
.sub{position:absolute;font-size:15px;color:#555}
.leg{position:absolute;display:flex;gap:26px;font-size:17px;color:#222}
.leg span{display:inline-block;width:22px;height:16px;margin-right:7px;vertical-align:-2px;border:1px solid #777}
.steps{position:absolute;font-size:16px;line-height:1.5;color:#222}
.steps b{display:inline-block;width:26px;height:26px;border-radius:13px;background:#2c3038;color:#fff;text-align:center;
         line-height:26px;font-size:14px;margin-right:8px}
svg{position:absolute;left:0;top:0;pointer-events:none}
</style></head><body><svg id="ov" width="__W__" height="__H__"></svg>
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js"}}</script>
<script type="module">
import * as THREE from 'three';
const DATA = __DATA__, CFG = __CFG__, KIND = __KIND__;
const W = __W__, H = __H__;
const r = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true});
r.setSize(W, H); r.localClippingEnabled = true; r.setScissorTest(true);
document.body.insertBefore(r.domElement, document.body.firstChild);
const scene = new THREE.Scene(), mats = [], meshes = [];
const TONES = [1.0, 0.88, 1.1];
for (const p of DATA) {
  const b = Uint8Array.from(atob(p.pos), c => c.charCodeAt(0));
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(b.buffer), 3));
  g.computeVertexNormals(); g.computeBoundingBox();
  const c = new THREE.Color(p.color); c.multiplyScalar(TONES[p.tone]);
  const m = new THREE.MeshStandardMaterial({color: c, roughness: p.kind === 'bought' ? 0.45 : 0.8,
      metalness: p.kind === 'bought' ? 0.25 : 0.0, side: THREE.DoubleSide, flatShading: true,
      transparent: p.opacity < 1, opacity: p.opacity, depthWrite: p.opacity >= 1});
  mats.push(m);
  const mesh = new THREE.Mesh(g, m); mesh.renderOrder = p.opacity < 1 ? 2 : 1;
  if (p.opacity >= 1) {           // dark edges make the parts readable
    const e = new THREE.LineSegments(new THREE.EdgesGeometry(g, 30),
        new THREE.LineBasicMaterial({color: 0x333333, transparent: true, opacity: 0.35}));
    mesh.add(e); mats.push(e.material);
  }
  scene.add(mesh); meshes.push(mesh);
}
scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8478, 1.5));
const d1 = new THREE.DirectionalLight(0xffffff, 1.6); d1.position.set(-300, -500, 700); scene.add(d1);
const d2 = new THREE.DirectionalLight(0xffffff, 0.7); d2.position.set(500, 400, 300); scene.add(d2);
const cut = new THREE.Plane(new THREE.Vector3(-1, 0, 0), 0.0);
const ov = document.getElementById('ov');
function line(x1, y1, x2, y2, col) {
  const l = document.createElementNS('http://www.w3.org/2000/svg', 'line');
  l.setAttribute('x1', x1); l.setAttribute('y1', y1); l.setAttribute('x2', x2); l.setAttribute('y2', y2);
  l.setAttribute('stroke', col); l.setAttribute('stroke-width', 1.6); ov.appendChild(l);
  const c = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
  c.setAttribute('cx', x2); c.setAttribute('cy', y2); c.setAttribute('r', 4); c.setAttribute('fill', col); ov.appendChild(c);
}
function div(cls, html, x, y) {
  const d = document.createElement('div'); d.className = cls; d.innerHTML = html;
  d.style.left = x + 'px'; d.style.top = y + 'px'; document.body.appendChild(d); return d;
}
for (const v of CFG.views) {
  const [vx, vy, vw, vh] = v.rect;                     // top-left based
  const asp = vw / vh, s = v.half;
  const cam = new THREE.OrthographicCamera(-s * asp, s * asp, s, -s, 1, 6000);
  cam.up.set(0, 0, 1);
  const C = new THREE.Vector3(...v.target);
  cam.position.set(C.x + v.dir[0], C.y + v.dir[1], C.z + v.dir[2]); cam.lookAt(C); cam.updateMatrixWorld();
  for (const m of mats) m.clippingPlanes = v.section ? [cut] : [];
  r.setViewport(vx, H - vy - vh, vw, vh); r.setScissor(vx, H - vy - vh, vw, vh);
  r.setClearColor(0xf6f4f0); r.render(scene, cam);
  if (v.title) div('title', v.title, vx + 20, vy + 12);
  if (v.sub) div('sub', v.sub, vx + 20, vy + 46);
  // labels: anchor = the part's vertex nearest the camera (inside the kept half for a section)
  const toCam = new THREE.Vector3(...v.dir).normalize();
  const items = [];
  for (const L of (v.labels || [])) {
    let best = null, bd = -1e9;
    for (const i of L.ids) {
      const pos = meshes[i].geometry.attributes.position;
      for (let k = 0; k < pos.count; k += 3) {
        const p = new THREE.Vector3(pos.getX(k), pos.getY(k), pos.getZ(k));
        if (v.section && p.x > -1) continue;
        if (L.zmin !== undefined && p.z < L.zmin) continue;
        if (L.zmax !== undefined && p.z > L.zmax) continue;
        const d = p.clone().sub(C).dot(toCam) * (L.pull ? 0.05 : 0.35) - p.clone().sub(new THREE.Vector3(...(L.pull || [p.x, p.y, p.z]))).length() * (L.pull ? 1.0 : 0.0);
        if (d > bd) { bd = d; best = p; }
      }
    }
    if (!best) continue;
    const q = best.clone().project(cam);
    const sx = vx + (q.x + 1) / 2 * vw, sy = vy + (1 - q.y) / 2 * vh;
    items.push({sx, sy, L, side: L.side || (sx < vx + vw / 2 ? 'L' : 'R')});
  }
  for (const side of ['L', 'R']) {
    const col = items.filter(i => i.side === side).sort((a, b) => a.sy - b.sy);
    let y = vy + 80;
    for (const it of col) {
      y = Math.max(y, it.sy - 18);
      const k = KIND[it.L.kind];
      const d = div('lab', it.L.text + (it.L.small ? '<small>' + it.L.small + '</small>' : ''), 0, y);
      d.style.borderLeftColor = k[0];
      const w = d.offsetWidth, hh = d.offsetHeight;
      const x = side === 'L' ? vx + 14 : vx + vw - w - 14;
      d.style.left = x + 'px';
      line(side === 'L' ? x + w : x, y + hh / 2, it.sx, it.sy, '#333');
      y += hh + 8;
    }
  }
}
// legend + steps
const lg = div('leg', Object.values(KIND).map(k => `<div><span style="background:${k[0]};opacity:${Math.max(k[1], .6)}"></span>${k[2]}</div>`).join(''),
               CFG.legend[0], CFG.legend[1]);
if (CFG.steps) div('steps', CFG.steps.map(s => `<div><b>${s[0]}</b>${s[1]}</div>`).join(''), CFG.steps_at[0], CFG.steps_at[1]);
if (CFG.title) div('title', CFG.title, CFG.title_at[0], CFG.title_at[1]).style.fontSize = '30px';
document.title = 'done';
</script></body></html>"""


def render(png, W, H, data, cfg):
    kinds = {k: [v[0], v[1], v[2]] for k, v in KIND.items()}
    html = (PAGE.replace("__DATA__", json.dumps(data)).replace("__CFG__", json.dumps(cfg))
            .replace("__KIND__", json.dumps(kinds)).replace("__W__", str(W)).replace("__H__", str(H)))
    page = os.path.join(OUT, "_views.html")
    open(page, "w", encoding="utf-8").write(html)
    subprocess.run([CHROME, "--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                    "--hide-scrollbars", f"--window-size={W},{H}", "--virtual-time-budget=90000",
                    f"--screenshot={png}", "file:///" + page.replace("\\", "/")], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.remove(page)
    print("wrote", png)


def lab(index, names, text, small="", **kw):
    kind = MESH[names[0]][1]
    return {"ids": [index[n] for n in names], "text": text, "small": small, "kind": kind, **kw}


# ------------------------------------------------------------------ 1: assembled, three views
data, ix = payload(False)
P, M, A, B = "3D printed", "laser-cut MDF", "laser-cut acrylic", "bought"
W1, H1 = 2700, 1500
views = [
    {"rect": [0, 0, 1000, 1400], "target": [0, -120, 200], "dir": [-700, -900, 560], "half": 400,
     "title": "Front", "labels": [
        lab(ix, ["acrylic_lid"], "Hopper lid", A, pull=[-60, 40, 421]), lab(ix, ["acrylic_hopper"], "Hopper", A, pull=[-95, 20, 330]),
        lab(ix, ["roof"], "Roof", P, pull=[-95, 120, 266]), lab(ix, ["cabinet_upper"], "Cabinet upper", P, pull=[-100, 100, 190]),
        lab(ix, ["laser_FP"], "Front panel", M, side="R"), lab(ix, ["cabinet_lower"], "Cabinet lower", P, pull=[-100, 100, 60]),
        lab(ix, ["laser_P2"], "Platform top", M + " (2 layers)"),
        lab(ix, ["platform_base_near", "platform_base_far"], "Platform base", P, zmax=10),
        lab(ix, ["ref_oled_ssd1306"], "OLED display", B, side="R"),
        lab(ix, ["ref_vl53l0x"], "Distance sensor", B, side="R"),
        lab(ix, ["ref_bowl"], "Food bowl", B, side="R")]},
    {"rect": [1000, 0, 800, 1400], "target": [0, 40, 220], "dir": [700, 900, 520], "half": 360,
     "title": "Rear", "labels": [
        lab(ix, ["acrylic_hopper"], "Hopper", A), lab(ix, ["roof"], "Roof", P),
        lab(ix, ["motor_cover"], "Motor cover", P), lab(ix, ["cable_duct"], "Cable duct", P),
        lab(ix, ["cabinet_upper"], "Cabinet upper", P, side="L"), lab(ix, ["cabinet_lower"], "Cabinet lower", P, side="L"),
        lab(ix, ["ref_dc_jack", "ref_rocker_switch"], "12 V jack + switch", B)]},
    {"rect": [1800, 0, 900, 1400], "target": [0, 40, 200], "dir": [1000, -250, 260], "half": 330, "section": True,
     "title": "Cut-away (left half)", "labels": [
        lab(ix, ["acrylic_hopper"], "Hopper", A, side="L"), lab(ix, ["hopper_adapter"], "Hopper adapter", P, side="R"),
        lab(ix, ["auger_tube"], "Auger tube", P, side="R"), lab(ix, ["auger_screw"], "Auger screw", P, side="R"),
        lab(ix, ["ref_nema17_stepper"], "Stepper motor", B, side="R"),
        lab(ix, ["bowl_plate"], "Bowl plate", P, side="L"), lab(ix, ["ref_loadcell_1kg"], "1 kg load cell", B, side="R"),
        lab(ix, ["laser_S2", "laser_S1"], "Bowl shelf", M + " (2 layers)", side="L"),
        lab(ix, ["nfc_holder"], "NFC holder", P, side="L"), lab(ix, ["ref_pn532_nfc"], "PN532 NFC reader", B, side="L"),
        lab(ix, ["laser_EL"], "Electronics lid", M, side="R"),
        lab(ix, ["ref_arduino_mega2560"], "Arduino Mega", B, side="L"),
        lab(ix, ["laser_FP"], "Front panel", M, side="L", zmax=120)]},
]
render(os.path.join(IMG, "build_3d_materials.png"), W1, H1, data,
       {"views": views, "legend": [40, 1440], "title": "", "title_at": [0, 0]})

# ------------------------------------------------------------------ 2: exploded assembly
data, ix = payload(True)
W2, H2 = 2700, 2000
steps = [(s, t) for s, t, _, _ in GROUPS]
ex_labels = []
for s, t, off, members in GROUPS:
    kinds = sorted({KIND[MESH[n][1]][2].split(" (")[0].split(":")[0] for n in members})
    main = members[0]
    side = "R" if s in (8, 9, 11, 12, 13, 14, 6, 7, 4, 5) else "L"
    ex_labels.append({"ids": [ix[main]], "text": f"<b>{s}</b> &nbsp;" + t.split(" (")[0].split(":")[0],
                      "small": ", ".join(kinds), "kind": MESH[main][1], "side": side})
views = [{"rect": [0, 0, 1900, 1940], "target": [0, -230, 440], "dir": [-750, -950, 520], "half": 700,
          "title": "Assembly (exploded) - build from 1 to 14", "labels": ex_labels}]
render(os.path.join(IMG, "build_assembly_exploded.png"), W2, H2, data,
       {"views": views, "legend": [40, 1950], "steps": steps, "steps_at": [1930, 120],
        "title": "", "title_at": [0, 0]})
