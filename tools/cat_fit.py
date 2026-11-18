"""Search crouch / neck-bend / paw position so the real cat eats without passing through the machine.
Prints the best poses and the clearances.  Usage: python tools/cat_fit.py
"""
import base64, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import cat_feeder as cf  # noqa: E402

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
cat64 = base64.b64encode(open(os.path.join(HERE, "components", "cat", "cat.fbx"), "rb").read()).decode()
G = cf.PTOP_Z0 + cf.PTOP_T
geo = dict(G=G, S=250.0 / 632.0, openW=cf.OPEN_W, openZ0=cf.OPEN_ZC - cf.OPEN_H / 2, openZ1=cf.OPEN_ZC + cf.OPEN_H / 2,
           PT=cf.PT, platY0=cf.P_SPEC[2], platY1=cf.P_SPEC[3], bowlY=cf.BOWL_Y, seatZ=cf.BOWL_SEAT[2],
           tilt=cf.BOWL_TILT, spoutY=cf.OUTLET_Y, spoutZ=cf.SPOUT_Z0, spoutR=cf.SPOUT_OD / 2,
           rimR=cf.BOWL_TOP_R, rfidZ=cf.RFID_ZC)
if len(sys.argv) > 1:
    geo.update(json.loads(sys.argv[1]))
    print('override', sys.argv[1])
html = """<!doctype html><html><body><pre id="o">x</pre>
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js",
"three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three';
import {FBXLoader} from 'three/addons/loaders/FBXLoader.js';
const GEO = __GEO__;
const obj = new FBXLoader().parse(Uint8Array.from(atob('__CAT__'), c => c.charCodeAt(0)).buffer, '');
obj.updateMatrixWorld(true);
let geo; obj.traverse(o => { if (o.isMesh && !geo) { geo = o.geometry.clone(); geo.applyMatrix4(o.matrixWorld); } });
const A = geo.attributes.position, N = A.count, step = 3;
const X = [], Y = [], Z = [];
for (let i = 0; i < N; i += step) { X.push(A.getX(i)); Y.push(A.getY(i)); Z.push(A.getZ(i)); }
let nose = 0; for (let i = 1; i < Z.length; i++) if (Z[i] > Z[nose]) nose = i;
const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
function pose(x, y, z, P) {
  const y0 = y, d = P.crouch * ss(-250, 150, z), YL = 270;
  y = y < YL ? y * (YL - d) / YL : y - d;
  const py = 560 - P.crouch, pz = P.pz, a = P.bend * ss(P.pz - 50, P.pz + 90, z) * ss(300, 400, y0);
  const dy = y - py, dz = z - pz;
  const w = ss(P.pz - 50, P.pz + 90, z) * ss(300, 400, y0);
  return [-x, pz + dy * Math.sin(a) + dz * Math.cos(a) + P.stretch * w, py + dy * Math.cos(a) - dz * Math.sin(a)];
}
const S = GEO.S, TT = Math.tan(GEO.tilt * Math.PI / 180);
const floorZ = y => GEO.seatZ + 1.5 + (y - GEO.bowlY) * TT;
function evalPose(P, toes) {
  const off = toes - 290.5 * S;
  let wall = 0, bowl = 0, spout = 0, minHole = 1e9, above = 0, below = 0, side = 0;
  let nz = 0, ny = 0;
  for (let i = 0; i < X.length; i++) {
    const q = pose(X[i], Y[i], Z[i], P), x = q[0] * S, yy = q[1] * S + off, zz = q[2] * S + GEO.G;
    if (yy > -0.5 && yy < GEO.PT + 0.5) {                     // inside the panel slab
      const inHole = Math.abs(x) < GEO.openW / 2 - 3 && zz > GEO.openZ0 + 2 && zz < GEO.openZ1 - 2;
      if (!inHole) { wall++; if (zz >= GEO.openZ1 - 2) above++; else if (zz <= GEO.openZ0 + 2) below++; else side++; }
      minHole = Math.min(minHole, zz - GEO.openZ0, GEO.openZ1 - zz, GEO.openW / 2 - Math.abs(x));
    }
    if (yy > GEO.PT) {
      const r = Math.hypot(x, yy - GEO.bowlY);
      if (r < GEO.rimR - 4 && zz < floorZ(yy) + 1) bowl++;           // through the bowl floor
      if (Math.hypot(x, yy - GEO.spoutY) < GEO.spoutR + 2 && zz > GEO.spoutZ - 3) spout++;
    }
    if (i === nose) { ny = yy; nz = zz; }
  }
  const hindBack = off - 349.4 * S;
  return {wall, above, below, side, bowl, spout, minHole: +minHole.toFixed(1), noseY: +ny.toFixed(1), noseZ: +nz.toFixed(1),
          noseAboveFood: +(nz - floorZ(ny)).toFixed(1), hindBack: +hindBack.toFixed(1)};
}
const res = [];
for (const crouch of [150, 190, 230])
  for (const bend of [0.8, 1.0, 1.2, 1.4, 1.6])
    for (const pz of [250, 300, 340])
      for (const stretch of [0, 50, 100, 150])
        for (const toes of [-40, -55, -70, -85, -100]) {
        const P = {crouch, bend, pz, stretch}, e = evalPose(P, toes);
        // score: no wall/bowl/spout hits, nose 3-15 mm above the bowl floor, nose 25-70 mm behind the face
        const bad = e.wall * 5 + e.bowl * 5 + e.spout * 5 + Math.max(0, e.noseAboveFood - 15) * 3
                  + Math.max(0, 3 - e.noseAboveFood) * 20 + Math.max(0, 25 - e.noseY) * 3 + Math.max(0, e.noseY - 70) * 3;
        res.push({P, toes, e, bad: +bad.toFixed(1)});
      }
res.sort((a, b) => a.bad - b.bad);
document.getElementById('o').textContent = 'RESULT' + JSON.stringify(res.slice(0, 12));
</script></body></html>""".replace("__CAT__", cat64).replace("__GEO__", json.dumps(geo))
page = os.path.join(tempfile.gettempdir(), "cat_fit.html")
open(page, "w", encoding="utf-8").write(html)
dom = subprocess.run([CHROME, "--headless=new", "--virtual-time-budget=120000", "--dump-dom",
                      "file:///" + page.replace("\\", "/")], capture_output=True, text=True).stdout
os.remove(page)
out = dom.split("RESULT", 1)[1].split("</pre>")[0].replace("&quot;", '"') if "RESULT" in dom else "[]"
for r in json.loads(out):
    print(r["bad"], r["P"], "toes", r["toes"], r["e"])
