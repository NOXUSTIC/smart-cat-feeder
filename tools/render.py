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
    return {"pos": base64.b64encode(v.tobytes()).decode(), "color": color, "kind": kind}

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
  scene.add(new THREE.Mesh(g, m));
}
scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8478, 1.6));
const d1 = new THREE.DirectionalLight(0xffffff, 1.7); d1.position.set(-300, -500, 700); scene.add(d1);
const d2 = new THREE.DirectionalLight(0xffffff, 0.6); d2.position.set(500, 400, 300); scene.add(d2);
const C = new THREE.Vector3(0, -140, 180);
const views = [
  ['Isometric', [-560, -720, 520], false], ['Front (cat side)', [0, -1000, 230], false],
  ['Side', [1000, -20, 230], false], ['Rear', [520, 760, 520], false],
  ['Section X = 0', [900, -520, 380], true], ['Section side', [1000, -20, 230], true]];
let i = 0;
for (const [name, pos, sec] of views) {
  const x = (i % cols) * cw, y = H - ch - Math.floor(i / cols) * ch;
  const cam = new THREE.OrthographicCamera(-390 * cw / ch, 390 * cw / ch, 390, -390, 1, 5000);
  cam.up.set(0, 0, 1); cam.position.set(C.x + pos[0], C.y + pos[1], C.z + pos[2]); cam.lookAt(C);
  for (const m of mats) m.clippingPlanes = sec ? [cut] : [];
  r.setViewport(x, y, cw, ch); r.setScissor(x, y, cw, ch);
  r.setClearColor(0xf4f2ee); r.render(scene, cam);
  const l = document.createElement('div'); l.className = 'l'; l.textContent = name;
  l.style.left = (x + 24) + 'px'; l.style.top = (Math.floor(i / cols) * ch + 18) + 'px';
  document.getElementById('labels').appendChild(l);
  i++;
}
document.title = 'done';
</script></body></html>"""
page = os.path.join(OUT, "_render.html")
with open(page, "w", encoding="utf-8") as f:
    f.write(html.replace("__DATA__", json.dumps(parts)))
png = os.path.join(OUT, "preview.png")
subprocess.run([CHROME, "--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                "--hide-scrollbars", "--window-size=1800,1200", "--virtual-time-budget=60000",
                f"--screenshot={png}", "file:///" + page.replace("\\", "/")], check=True,
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.remove(page)
print("wrote", png)
