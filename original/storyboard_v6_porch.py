"""Feeding-process storyboard: cut-away side views with a cat, 6 steps.
Usage: .venv/Scripts/python.exe tools/storyboard.py  -> output/feeding_process.png
"""
import base64, json, os, subprocess, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import cat_feeder as cf  # noqa: E402

OUT = os.path.join(HERE, "output")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

def entry(path, name, color, kind):
    m = trimesh.load(path)
    v = m.vertices[m.faces].reshape(-1, 3).astype(np.float32)
    return {"name": name, "pos": base64.b64encode(v.tobytes()).decode(), "color": color, "kind": kind}

data = [entry(os.path.join(OUT, "stl", n + ".stl"), n, cf.COLORS[n], "print") for n in cf.PRINT]
for f in sorted(os.listdir(os.path.join(OUT, "reference"))):
    if f.endswith(".stl"):
        n = f[:-4]
        data.append(entry(os.path.join(OUT, "reference", f), n, cf.REF_COLORS.get(n, cf.REF_COLOR), "ref"))

G = cf.PTOP_Z0 + cf.PTOP_T          # platform walking surface
CAT_DIR = os.path.join(HERE, "components", "cat")
CAT_B64 = base64.b64encode(open(os.path.join(CAT_DIR, "cat.fbx"), "rb").read()).decode()
TEX_B64 = base64.b64encode(open(os.path.join(CAT_DIR, "Cat_diffuse.jpeg"), "rb").read()).decode()
CAT_SCALE = 250.0 / 632.0          # model back height 632 units -> 250 mm shoulder
geo = {"G": G, "bowlY": cf.BOWL_Y, "bowlZ": cf.BOWL_Z0, "outY": cf.OUTLET_Y,
       "seatZ": cf.BOWL_SEAT[2], "tilt": cf.BOWL_TILT, "spoutZ": cf.SPOUT_Z0, "axisZ": cf.AXIS_Z, "tofX": cf.TOF_X, "tofZ": cf.TOF_Z,
       "ringR": (cf.COIL_R0 + cf.COIL_R1) / 2, "ringZ": cf.PORCH_Z1 - cf.PORCH_T + 1,
       "exitY": cf.CH_EXIT_Z - 140, "exitZ": cf.CH_EXIT_Z, "platY": cf.PC_Y}

html = r"""<!doctype html><html><head><meta charset="utf-8">
<style>
html,body{margin:0;background:#f4f2ee;font-family:"Segoe UI",system-ui,sans-serif}
canvas{display:block}
.cap{position:absolute;width:860px;color:#2c3038}
.cap b{display:block;font-size:25px;margin-bottom:4px}
.cap span{font-size:18px;line-height:1.35;color:#4a505a}
.num{display:inline-block;width:34px;height:34px;border-radius:50%;background:#d1663c;color:#fff;
     text-align:center;line-height:34px;font-size:20px;margin-right:10px}
.oled{position:absolute;width:190px;height:96px;background:#05070a;border:6px solid #2f333a;border-radius:6px;
      color:#7fe3ff;font:600 17px Consolas,monospace;padding:8px 10px;box-sizing:border-box;line-height:1.3}
.oled small{display:block;color:#9aa3ad;font:500 12px system-ui;position:absolute;top:-22px;left:0}
.tag{position:absolute;font:600 15px system-ui;color:#fff;padding:3px 8px;border-radius:4px}
</style></head><body><div id="ov"></div>
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js",
"three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three';
import {FBXLoader} from 'three/addons/loaders/FBXLoader.js';
const DATA = __DATA__, GEO = __GEO__;
const PW = 900, PH3 = 640, PCAP = 130, PH = PH3 + PCAP, COLS = 3, ROWS = 2, W = PW * COLS, H = PH * ROWS;
const r = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true});
r.setSize(W, H); r.localClippingEnabled = true; r.setScissorTest(true);
document.body.appendChild(r.domElement);
const scene = new THREE.Scene();
const cut = new THREE.Plane(new THREE.Vector3(-1, 0, 0), 0);
const M = {};
for (const p of DATA) {
  const b = Uint8Array.from(atob(p.pos), c => c.charCodeAt(0));
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(b.buffer), 3));
  g.computeVertexNormals();
  const m = new THREE.MeshStandardMaterial({color: new THREE.Color(...p.color), roughness: p.kind === 'ref' ? .45 : .75,
    metalness: p.kind === 'ref' ? .25 : 0, side: THREE.DoubleSide, flatShading: true, clippingPlanes: [cut]});
  M[p.name] = m; scene.add(new THREE.Mesh(g, m));
}
scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8478, 1.6));
const d1 = new THREE.DirectionalLight(0xffffff, 1.6); d1.position.set(600, -500, 800); scene.add(d1);
const d2 = new THREE.DirectionalLight(0xffffff, .5); d2.position.set(-400, 300, 300); scene.add(d2);
// floor line
const floor = new THREE.Mesh(new THREE.PlaneGeometry(2000, 2000), new THREE.MeshStandardMaterial({color: 0xe4e0d8}));
floor.position.z = -0.5; scene.add(floor);

// ---------------------------------------------------------------- cat (components/cat/cat.fbx)
// Static mesh, Y-up, faces +Z, units ~2.5 per mm. Posed by bending the vertices:
//   crouch: front of the body lowered by d (legs shortened, paws stay on the ground)
//   bend:   head/neck rotated down about the base of the neck
const SPH = new THREE.SphereGeometry(1, 32, 20);
const CS = __CATSCALE__;                                  // 250 mm at the shoulder
const catObj = new FBXLoader().parse(Uint8Array.from(atob('__CAT__'), c => c.charCodeAt(0)).buffer, '');
catObj.updateMatrixWorld(true);
let CATGEO = null;
catObj.traverse(o => { if (o.isMesh && !CATGEO) { CATGEO = o.geometry.clone(); CATGEO.applyMatrix4(o.matrixWorld); } });
const catTex = await new Promise(res => new THREE.TextureLoader().load('data:image/jpeg;base64,__TEX__', res));
catTex.colorSpace = THREE.SRGBColorSpace;
const CATMAT = new THREE.MeshStandardMaterial({map: catTex, roughness: .85});
const COLLAR = new THREE.MeshStandardMaterial({color: 0x2a6fdb, roughness: .5});
const TAGM = new THREE.MeshStandardMaterial({color: 0xf3c64a, roughness: .3, metalness: .4});
const PAW_FRONT = 290.5;                                   // model z of the front-paw toes
const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
function pose(x, y, z, P) {
  const y0 = y, d = P.crouch * ss(-250, 150, z), YL = 270;
  y = y < YL ? y * (YL - d) / YL : y - d;
  if (P.bend) {
    const py = 560 - P.crouch, pz = P.pz, a = P.bend * ss(pz - 50, pz + 90, z) * ss(300, 400, y0);
    const w = ss(pz - 50, pz + 90, z) * ss(300, 400, y0);
    const dy = y - py, dz = z - pz;
    y = py + dy * Math.cos(a) - dz * Math.sin(a);
    z = pz + dy * Math.sin(a) + dz * Math.cos(a) + P.stretch * w;
  }
  return [-x * CS, z * CS, y * CS];                         // model -> machine (proper rotation)
}
function bent(geo, P) {
  const g = geo.clone(), a = g.attributes.position;
  for (let i = 0; i < a.count; i++) { const q = pose(a.getX(i), a.getY(i), a.getZ(i), P); a.setXYZ(i, q[0], q[1], q[2]); }
  g.computeVertexNormals(); return g;
}
// collar + EM4100 tag, built in model space so they bend with the neck
const COLLAR_GEO = new THREE.TorusGeometry(74, 9, 12, 48)
  .applyMatrix4(new THREE.Matrix4().makeRotationX(-0.64)).translate(0, 540, 330);
const TAG_GEO = new THREE.CylinderGeometry(28, 28, 7, 28)
  .applyMatrix4(new THREE.Matrix4().makeRotationX(Math.PI / 2)).translate(0, 440, 392);
// collision-free poses from tools/cat_fit.py (nothing passes through the panel, bowl or spout)
const POSES = {stand: {crouch: 0, bend: 0, pz: 250, stretch: 0},
               peek: {crouch: 200, bend: 1.1, pz: 250, stretch: 60},
               eat: {crouch: 280, bend: 1.5, pz: 250, stretch: 100}};   // eat: zero contacts, nose in the kibble
function cat(name, toesY, Z0, turn) {
  const P = POSES[name], g = new THREE.Group();
  g.add(new THREE.Mesh(bent(CATGEO, P), CATMAT));
  g.add(new THREE.Mesh(bent(COLLAR_GEO, P), COLLAR));
  g.add(new THREE.Mesh(bent(TAG_GEO, P), TAGM));
  g.position.set(0, toesY - PAW_FRONT * CS, Z0);
  if (turn) { g.rotation.z = Math.PI; g.position.y = toesY + PAW_FRONT * CS; }
  scene.add(g); return g;
}

// ---------------------------------------------------------------- props
const KIB = new THREE.MeshStandardMaterial({color: 0x8a5426, roughness: .8});
const KG = new THREE.SphereGeometry(4.6, 10, 8);
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const TT = Math.tan(GEO.tilt * Math.PI / 180);
const floorZ = y => GEO.seatZ + 1.5 + (y - GEO.bowlY) * TT;      // tilted bowl floor
function kibble(n, cy, rad) {
  const g = new THREE.Group();
  for (let i = 0; i < n; i++) {
    const a = rnd() * 6.283, q = Math.sqrt(rnd()) * rad;
    const m = new THREE.Mesh(KG, KIB);
    const y = cy + Math.sin(a) * q * .8;
    m.position.set(Math.cos(a) * q, y, floorZ(y) + 4.6 + (1 - q / rad) * 9 * rnd() + 4 * rnd());
    m.scale.set(1, 1.1, .8); g.add(m);
  }
  scene.add(g); return g;
}
function falling() {
  const g = new THREE.Group();
  const z0 = floorZ(GEO.exitY) + 8, z1 = GEO.exitZ + 2;
  for (let i = 0; i < 6; i++) {
    const m = new THREE.Mesh(KG, KIB);
    m.position.set((rnd() - .5) * 14, GEO.exitY + (rnd() - .5) * 14, z0 + (z1 - z0) * i / 5);
    g.add(m);
  }
  for (let i = 0; i < 5; i++) {                       // a few still sliding down the chute
    const m = new THREE.Mesh(KG, KIB), t = 8 + i * 12;
    m.position.set((rnd() - .5) * 8, GEO.exitY + t, GEO.exitZ + t + 6);
    g.add(m);
  }
  scene.add(g); return g;
}
function glowBlob(c, rr, color, op) {
  const m = new THREE.Mesh(SPH, new THREE.MeshBasicMaterial({color, transparent: true, opacity: op, depthWrite: false}));
  m.position.set(...c); m.scale.set(...rr); scene.add(m); return m;
}
function tofBeam() {
  const g = new THREE.Group(), L = 420;
  const m = new THREE.Mesh(new THREE.ConeGeometry(Math.tan(.22) * L, L, 32, 1, true),
    new THREE.MeshBasicMaterial({color: 0x34c27a, transparent: true, opacity: .28, side: THREE.DoubleSide, depthWrite: false}));
  m.position.set(GEO.tofX, -L / 2, GEO.tofZ); g.add(m);   // apex at the sensor, opens toward -Y
  scene.add(g); return g;
}
function rfidField() {
  const g = new THREE.Group();
  const ring = new THREE.Mesh(new THREE.TorusGeometry(GEO.ringR, 4, 10, 64),
    new THREE.MeshBasicMaterial({color: 0x8b5cf6, transparent: true, opacity: .8}));
  ring.position.set(0, GEO.bowlY, GEO.ringZ); g.add(ring);
  for (const [s, op] of [[1, .22], [1.25, .12]]) {
    const m = new THREE.Mesh(SPH, new THREE.MeshBasicMaterial({color: 0x8b5cf6, transparent: true, opacity: op, depthWrite: false}));
    m.position.set(0, GEO.bowlY, GEO.ringZ); m.scale.set(GEO.ringR * s, GEO.ringR * s, 55 * s); g.add(m);
  }
  scene.add(g); return g;
}
function arrow(from, to, color) {
  const dir = new THREE.Vector3(...to).sub(new THREE.Vector3(...from));
  const a = new THREE.ArrowHelper(dir.clone().normalize(), new THREE.Vector3(...from), dir.length(), color, 22, 14);
  a.line.material.linewidth = 3; scene.add(a); return a;
}

// ---------------------------------------------------------------- frames
const G = GEO.G;
const frames = [
 {t: 'Cat walks up', d: 'System asleep. The VL53L0X time-of-flight sensor above the chute watches the area in front of the feeder.',
  oled: ['  zzz', 'sleeping'], make: () => [cat('stand', -475, 0)]},
 {t: 'Steps onto the platform: wake-up', d: 'VL53L0X sees the cat (green beam), the ESP32-S3 wakes up and the 10 kg cell starts weighing. The bowl is right in front of the cat, outside the cabinet.',
  oled: ['Hello!', 'weighing...'], make: () => [cat('stand', -204, G), tofBeam(), arrow([150, GEO.platY, G + 120], [150, GEO.platY, G + 10], 0x34c27a)],
  hi: {platform_top: 0x34c27a}},
 {t: 'Head over the bowl: tag read + steady weight', d: 'The ring coil around the bowl (purple) reads the EM4100 collar tag as soon as the head is over the bowl. All four paws are on the platform, so the steady weight is valid: 4.2 kg.',
  oled: ['MILO', '4.20 kg  OK'], make: () => [cat('peek', -204, G), rfidField()], hi: {platform_top: 0x34c27a}},
 {t: 'Portion is dispensed', d: 'The auger pushes kibble to the front of the cabinet; it slides down the 45-degree chute and drops into the back of the bowl, until the 1 kg cell under the bowl reads the portion.',
  oled: ['Serving', '18 g  [####  ]'], make: () => [cat('peek', -204, G), falling(), kibble(14, GEO.exitY - 8, 18)],
  hi: {auger_screw: 0x3b82f6, bowl_plate: 0xf3c64a}},
 {t: 'Cat eats from the open bowl', d: 'Like eating from a raised floor bowl: rim 34 mm above the platform, no tunnel, no whisker contact. Checked pose: nothing touches the machine and the nose is in the kibble.',
  oled: ['MILO', 'eating...'], make: () => [cat('eat', -204, G), kibble(22, -88, 28)]},
 {t: 'Cat leaves: bowl weighed + log', d: 'Leftovers weighed (3 g), so the cat ate 15 g. Session saved to flash and logged over Wi-Fi with an NTP timestamp; tomorrow\'s amount is adjusted.',
  oled: ['Ate 15 g', 'saved  WiFi'], make: () => [cat('stand', -715, 0, true), kibble(5, -80, 20)],
  hi: {bowl_plate: 0xf3c64a}},
];

const C = new THREE.Vector3(0, -300, 215), HALF = 400;
const ov = document.getElementById('ov');
frames.forEach((f, i) => {
  const col = i % COLS, row = Math.floor(i / COLS);
  const x = col * PW, yTop = row * PH, yGL = H - yTop - PH3;
  const objs = f.make();
  for (const [n, m] of Object.entries(M)) m.emissive = new THREE.Color(0x000000);
  for (const [n, c] of Object.entries(f.hi || {})) { M[n].emissive = new THREE.Color(c); M[n].emissiveIntensity = .45; }
  const cam = new THREE.OrthographicCamera(-HALF * PW / PH3, HALF * PW / PH3, HALF, -HALF, 1, 6000);
  cam.up.set(0, 0, 1); cam.position.set(C.x + 1400, C.y - 260, C.z + 330); cam.lookAt(C);
  r.setViewport(x, yGL, PW, PH3); r.setScissor(x, yGL, PW, PH3);
  r.setClearColor(0xf4f2ee); r.render(scene, cam);
  r.setViewport(x, H - yTop - PH, PW, PCAP); r.setScissor(x, H - yTop - PH, PW, PCAP);
  r.setClearColor(0xffffff); r.clear();
  for (const o of objs) scene.remove(o);
  ov.insertAdjacentHTML('beforeend',
    `<div class="cap" style="left:${x + 22}px;top:${yTop + PH3 + 14}px"><b><span class="num">${i + 1}</span>${f.t}</b><span>${f.d}</span></div>
     <div class="oled" style="left:${x + PW - 222}px;top:${yTop + 44}px"><small>OLED</small>${f.oled[0]}<br>${f.oled[1]}</div>`);
});
// thin separators
ov.insertAdjacentHTML('beforeend', `<div style="position:absolute;left:0;top:${PH - 1}px;width:${W}px;height:2px;background:#d9d4cb"></div>
  <div style="position:absolute;left:${PW - 1}px;top:0;width:2px;height:${H}px;background:#d9d4cb"></div>
  <div style="position:absolute;left:${2 * PW - 1}px;top:0;width:2px;height:${H}px;background:#d9d4cb"></div>`);
document.title = 'done';
</script></body></html>"""
page = os.path.join(OUT, "_story.html")
with open(page, "w", encoding="utf-8") as f:
    f.write(html.replace("__DATA__", json.dumps(data)).replace("__GEO__", json.dumps(geo))
            .replace("__CAT__", CAT_B64).replace("__TEX__", TEX_B64).replace("__CATSCALE__", repr(CAT_SCALE)))
png = os.path.join(OUT, "feeding_process.png")
subprocess.run([CHROME, "--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                "--hide-scrollbars", "--window-size=2700,1540", "--virtual-time-budget=90000",
                f"--screenshot={png}", "file:///" + page.replace("\\", "/")], check=True,
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.remove(page)
print("wrote", png)
