"""Render output/*.stl with three.js in headless Chrome -> output/preview.png
Usage: .venv/Scripts/python.exe tools/render.py
"""
import base64, json, os, subprocess, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import cat_feeder as cf  # noqa: E402  (colours + part list only)

OUT = os.path.join(HERE, "output")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

def mesh_entry(path, color, kind):
    m = trimesh.load(path)
    v = m.vertices[m.faces].reshape(-1, 3).astype(np.float32)   # unindexed -> flat normals
    return {"name": os.path.basename(path)[:-4], "pos": base64.b64encode(v.tobytes()).decode(), "color": color, "kind": kind}

parts = [mesh_entry(os.path.join(OUT, "stl", n + ".stl"), cf.COLORS[n], "print") for n in cf.PRINT]
refs = sorted(f[:-4] for f in os.listdir(os.path.join(OUT, "reference")) if f.endswith(".stl"))
parts += [mesh_entry(os.path.join(OUT, "reference", n + ".stl"),
                     cf.REF_COLORS.get(n, cf.REF_COLOR), "ref") for n in refs]

html = """<!doctype html><html><head><meta charset="utf-8">
<style>html,body{margin:0;background:#f4f2ee}canvas{display:block}
.l{position:absolute;font:600 22px system-ui,sans-serif;color:#2c3038}</style></head><body>
<div id="labels"></div>
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js"}}</script>
<script type="module">
import * as THREE from 'three';
const DATA = __DATA__;
const W = 1800, H = 1200, cols = 3, rows = 2, cw = W / cols, ch = H / rows;
const r = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true});
r.setSize(W, H); r.localClippingEnabled = true; r.setScissorTest(true);
document.body.appendChild(r.domElement);
const scene = new THREE.Scene();
const cut = new THREE.Plane(new THREE.Vector3(-1, 0, 0), 0.0);   // keep x < 0
const mats = [];
for (const p of DATA) {
  const b = Uint8Array.from(atob(p.pos), c => c.charCodeAt(0));
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(b.buffer), 3));
  g.computeVertexNormals();
  const m = new THREE.MeshStandardMaterial({color: new THREE.Color(...p.color),
      roughness: p.kind === 'ref' ? 0.45 : 0.75, metalness: p.kind === 'ref' ? 0.25 : 0.0,
      side: THREE.DoubleSide, flatShading: true});
  mats.push(m);
  const mesh = new THREE.Mesh(g, m); mesh.userData.name = p.name; scene.add(mesh);
}
scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8478, 1.6));
const d1 = new THREE.DirectionalLight(0xffffff, 1.7); d1.position.set(-300, -500, 700); scene.add(d1);
const d2 = new THREE.DirectionalLight(0xffffff, 0.6); d2.position.set(500, 400, 300); scene.add(d2);
const views = [
  ['Rear: power input + motor cable duct', [520, 700, 260], false, [], [40, 175, 120], 170],
  ['Rear close-up: jack, switch, USB-C, vents', [260, 900, 60], false, [], [10, 200, 30], 75],
  ['Electronics bay, lid on (front panel + shelf hidden)', [-260, -640, 620], false, ['front_panel','platform_top','platform_base','platform_spacer','ref_loadcell_10kg','roof','hopper','hopper_lid','bowl_plate','ref_bowl','bowl_shelf','bowl_spacer','ref_loadcell_1kg','auger_tube','auger_screw'], [0, 120, 60], 150],
  ['Bay layout (lid removed)', [0, 0, 1000], 'top', ['electronics_lid','roof','hopper','hopper_lid','bowl_plate','ref_bowl','bowl_shelf','bowl_spacer','ref_loadcell_1kg','auger_tube','auger_screw','ref_nema17_stepper','platform_top','platform_base','platform_spacer','ref_loadcell_10kg'], [0, 155, 20], 110],
  ['Section: duct into the bay', [1000, -60, 200], true, [], [0, 160, 110], 150],
  ['Section: whole machine', [1000, -60, 230], true, [], [0, -40, 210], 300]];
let i = 0;
for (const [name, pos, sec, hide, ctr, half] of views) {
  const C = new THREE.Vector3(...ctr);
  scene.traverse(o => { if (o.isMesh && o.userData.name) o.visible = !hide.includes(o.userData.name); });
  const x = (i % cols) * cw, y = H - ch - Math.floor(i / cols) * ch;
  const cam = new THREE.OrthographicCamera(-half * cw / ch, half * cw / ch, half, -half, 1, 5000);
  cam.up.set(0, sec === 'top' ? 1 : 0, sec === 'top' ? 0 : 1); cam.position.set(C.x + pos[0], C.y + pos[1], C.z + pos[2]); cam.lookAt(C);
  for (const m of mats) m.clippingPlanes = sec === true ? [cut] : [];
  r.setViewport(x, y, cw, ch); r.setScissor(x, y, cw, ch);
  r.setClearColor(0xf4f2ee); r.render(scene, cam);
  const l = document.createElement('div'); l.className = 'l'; l.textContent = name;
  l.style.left = (x + 24) + 'px'; l.style.top = (Math.floor(i / cols) * ch + 18) + 'px';
  document.getElementById('labels').appendChild(l);
  i++;
}
document.title = 'done';
</script></body></html>"""
page = os.path.join(OUT, "_detail.html")
with open(page, "w", encoding="utf-8") as f:
    f.write(html.replace("__DATA__", json.dumps(parts)))
png = os.path.join(OUT, "electronics_detail.png")
subprocess.run([CHROME, "--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                "--hide-scrollbars", "--window-size=1800,1200", "--virtual-time-budget=60000",
                f"--screenshot={png}", "file:///" + page.replace("\\", "/")], check=True,
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.remove(page)
print("wrote", png)
