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
geo = dict(G=G, S=250.0 / 632.0, bowlY=cf.BOWL_Y, seatZ=cf.BOWL_SEAT[2], baseR=cf.BOWL_BASE_R,
           rimR=cf.BOWL_TOP_R, bowlH=cf.BOWL_H, porchY0=cf.PORCH_Y0, porchZ=cf.PORCH_Z1, wellR=cf.WELL_R,
           chR=cf.CH_OD / 2, chY0=cf.CH_P2[1], chExit=cf.CH_EXIT_Z, platY1=cf.P_SPEC[3])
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
  let panel = 0, bowl = 0, chute = 0, porch = 0, ny = 0, nz = 0;
  for (let i = 0; i < X.length; i++) {
    const q = pose(X[i], Y[i], Z[i], P), x = q[0] * S, y = q[1] * S + off, z = q[2] * S + GEO.G;
    if (y > -0.5) panel++;
    const r = Math.hypot(x, y - GEO.bowlY), h = z - GEO.seatZ;
    if (r < GEO.baseR && h < 1.5) bowl++;                                   // through the bowl floor
    if (h > -1 && h < GEO.bowlH) { const R = GEO.baseR + (GEO.rimR - GEO.baseR) * h / GEO.bowlH; if (Math.abs(r - R) < 1.5) bowl++; }
    if (y > GEO.porchY0 && y < 0 && r > GEO.wellR && z < GEO.porchZ + 0.5) porch++;
    if (y > GEO.chY0 - 5 && z > GEO.chExit - 1 && Math.hypot(x, (z - y - 140) / Math.SQRT2) < GEO.chR + 2) chute++;
    if (i === nose) { ny = y; nz = z; }
  }
  return {panel, bowl, chute, porch, noseY: +ny.toFixed(1), noseZ: +nz.toFixed(1),
          noseAboveFood: +(nz - GEO.seatZ - 1.5).toFixed(1), noseR: +Math.abs(ny - GEO.bowlY).toFixed(1),
          hindBack: +(off - 349.4 * S).toFixed(1)};
}
const res = [];
for (const crouch of [220, 250, 280])
  for (const bend of [1.5, 1.65, 1.8, 1.95])
    for (const pz of [250, 300])
      for (const stretch of [0, 50, 100])
        for (const toes of [-204, -212]) {
          const P = {crouch, bend, pz, stretch}, e = evalPose(P, toes);
          const bad = (e.panel + e.bowl + e.chute + e.porch) * 5 + Math.max(0, e.noseAboveFood - 12) * 3
                    + Math.max(0, 2 - e.noseAboveFood) * 20 + Math.max(0, e.noseR - 40) * 2;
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
