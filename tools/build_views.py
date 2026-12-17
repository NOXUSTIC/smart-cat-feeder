"""3D images of the final build, coloured by what each part is:
  3D printed (PLA) | bought food box (clear PP) | bought (electronics, load cells, motor, bowl)

  python tools/build_views.py
    -> docs/images/build_3d_materials.png   assembled: front, rear, cut-away, with labels
    -> docs/images/build_assembly_exploded.png   exploded assembly with numbered steps

Needs: cat_feeder.py run first (STLs in output/stl and output/reference), Chrome (three.js from a CDN).
"""
import base64, json, os, subprocess, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

OUT = os.path.join(HERE, "output")
IMG = os.path.join(HERE, "docs", "images")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
os.makedirs(IMG, exist_ok=True)

KIND = {  # colour, opacity, legend text
    "print": ("#e8833a", 1.0, "3D printed (PLA)"),
    "box": ("#7fc4ef", 0.38, "Bought: 1 L clear food box"),
    "bought": ("#4a4f57", 1.0, "Bought: electronics, load cells, motor, bowl, screws"),
}

# ------------------------------------------------------------------ meshes
MESH = {}       # name -> (trimesh, kind)


def load(path, name, kind):
    MESH[name] = (trimesh.load(path), kind)


PRINTED = ["cabinet_lower", "cabinet_upper", "roof", "auger_tube", "auger_screw", "motor_cover", "cable_duct",
           "platform_base_far", "platform_base_near", "platform_spacer", "platform_top_far", "platform_top_near",
           "electronics_lid_left", "electronics_lid_right", "bowl_shelf", "front_panel_lower", "front_panel_upper",
           "bowl_spacer", "bowl_plate", "nfc_holder", "nfc_clips", "expansion_plate"]
for n in PRINTED:
    load(os.path.join(OUT, "stl", n + ".stl"), n, "print")
for f in sorted(os.listdir(os.path.join(OUT, "reference"))):
    load(os.path.join(OUT, "reference", f), f[:-4], "box" if f == "ref_food_box.stl" else "bought")

# ------------------------------------------------------------------ groups (exploded offsets) and step text
GROUPS = [  # step, title, offset, members
    (1, "Platform base + 10 kg load cell + spacer", (0, -360, -40),
     ["platform_base_far", "platform_base_near", "ref_loadcell_10kg", "platform_spacer"]),
    (2, "Platform top (2 printed halves)", (0, -360, 40), ["platform_top_far", "platform_top_near"]),
    (3, "Cabinet lower + electronics bay (Mega, controller PCB, 5 V modules, sockets)", (0, 0, 0),
     ["cabinet_lower", "ref_arduino_mega2560", "ref_controller_pcb", "ref_mp1584_1", "ref_mp1584_2", "ref_mp1584_3",
      "ref_hx711_platform", "ref_hx711_bowl", "ref_dc_jack", "ref_rocker_switch", "ref_gx16_socket"]),
    (4, "Electronics lid (2 halves) + 2 x M3 x 8", (0, 0, 70), ["electronics_lid_left", "electronics_lid_right"]),
    (5, "Bowl shelf + NFC reader under it + 1 kg cell, bowl plate, bowl", (0, 0, 140),
     ["bowl_shelf", "nfc_holder", "nfc_clips", "ref_pn532_nfc", "ref_loadcell_1kg",
      "bowl_spacer", "bowl_plate", "ref_bowl"]),
    (6, "Cabinet upper", (0, 0, 280), ["cabinet_upper", "expansion_plate"]),
    (7, "Auger tube inside the upper cabinet", (0, 0, 280), ["auger_tube"]),
    (8, "Auger screw slides in from the back", (0, 90, 280), ["auger_screw"]),
    (9, "Motor + motor cover + cable duct (back)", (0, 170, 280), ["ref_nema17_stepper", "motor_cover", "cable_duct"]),
    (10, "Front panel (2 printed parts) with distance sensor + display", (0, -190, 0),
     ["front_panel_lower", "front_panel_upper", "ref_vl53l0x", "ref_oled_ssd1306"]),
    (11, "Roof", (0, 0, 360), ["roof"]),
    (12, "Food box + 4 x M3 x 10 screws", (0, 0, 440), ["ref_food_box", "ref_box_screws"]),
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
P, F, B = "3D printed", "bought, clear PP", "bought"
W1, H1 = 2700, 1500
views = [
    {"rect": [0, 0, 1000, 1400], "target": [0, -120, 200], "dir": [-700, -900, 560], "half": 400,
     "title": "Front", "labels": [
        lab(ix, ["ref_food_box"], "Food box (1 L)", F, pull=[-60, 100, 330]),
        lab(ix, ["roof"], "Roof", P, pull=[-95, 120, 266]), lab(ix, ["cabinet_upper"], "Cabinet upper", P, pull=[-100, 100, 190]),
        lab(ix, ["front_panel_upper", "front_panel_lower"], "Front panel", P, side="R"), lab(ix, ["cabinet_lower"], "Cabinet lower", P, pull=[-100, 100, 60]),
        lab(ix, ["platform_top_near", "platform_top_far"], "Platform top", P, zmin=30),
        lab(ix, ["platform_base_near", "platform_base_far"], "Platform base", P, zmax=10),
        lab(ix, ["ref_oled_ssd1306"], "OLED display", B, side="R"),
        lab(ix, ["ref_vl53l0x"], "Distance sensor", B, side="R"),
        lab(ix, ["ref_bowl"], "Food bowl", B, side="R")]},
    {"rect": [1000, 0, 800, 1400], "target": [0, 40, 220], "dir": [700, 900, 520], "half": 360,
     "title": "Rear", "labels": [
        lab(ix, ["ref_food_box"], "Food box (1 L)", F), lab(ix, ["roof"], "Roof", P),
        lab(ix, ["motor_cover"], "Motor cover", P), lab(ix, ["cable_duct"], "Cable duct", P),
        lab(ix, ["cabinet_upper"], "Cabinet upper", P, side="L"), lab(ix, ["cabinet_lower"], "Cabinet lower", P, side="L"),
        lab(ix, ["ref_dc_jack", "ref_rocker_switch"], "12 V jack + switch", B)]},
    {"rect": [1800, 0, 900, 1400], "target": [0, 40, 200], "dir": [1000, -250, 260], "half": 330, "section": True,
     "title": "Cut-away (left half)", "labels": [
        lab(ix, ["ref_food_box"], "Food box (1 L)", F, side="L"), lab(ix, ["ref_box_screws"], "4 x M3 x 10 box screws", B, side="R"),
        lab(ix, ["auger_tube"], "Auger tube", P, side="R"), lab(ix, ["auger_screw"], "Auger screw", P, side="R"),
        lab(ix, ["ref_nema17_stepper"], "Stepper motor", B, side="R"),
        lab(ix, ["bowl_plate"], "Bowl plate", P, side="L"), lab(ix, ["ref_loadcell_1kg"], "1 kg load cell", B, side="R"),
        lab(ix, ["bowl_shelf"], "Bowl shelf", P, side="L"),
        lab(ix, ["nfc_holder"], "NFC holder", P, side="L"), lab(ix, ["ref_pn532_nfc"], "PN532 NFC reader", B, side="L"),
        lab(ix, ["electronics_lid_left", "electronics_lid_right"], "Electronics lid (2 halves)", P, side="R"),
        lab(ix, ["ref_arduino_mega2560"], "Arduino Mega", B, side="L"),
        lab(ix, ["front_panel_lower"], "Front panel", P, side="L", zmax=120)]},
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
    side = "R" if s in (4, 5, 6, 7, 8, 9, 11, 12) else "L"
    ex_labels.append({"ids": [ix[main]], "text": f"<b>{s}</b> &nbsp;" + t.split(" (")[0].split(":")[0],
                      "small": ", ".join(kinds), "kind": MESH[main][1], "side": side})
views = [{"rect": [0, 0, 1900, 1940], "target": [0, -230, 440], "dir": [-750, -950, 520], "half": 700,
          "title": "Assembly (exploded) - build from 1 to 12", "labels": ex_labels}]
render(os.path.join(IMG, "build_assembly_exploded.png"), W2, H2, data,
       {"views": views, "legend": [40, 1950], "steps": steps, "steps_at": [1930, 120],
        "title": "", "title_at": [0, 0]})
