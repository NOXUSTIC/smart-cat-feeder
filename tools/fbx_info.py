"""Inspect an FBX with three.js FBXLoader in headless Chrome: size, bones, animations.
Usage: python tools/fbx_info.py <file.fbx>
"""
import base64, json, os, subprocess, sys, tempfile

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
fbx = sys.argv[1]
b64 = base64.b64encode(open(fbx, "rb").read()).decode()
html = """<!doctype html><html><body><pre id="o">loading</pre>
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js",
"three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three';
import {FBXLoader} from 'three/addons/loaders/FBXLoader.js';
const bin = Uint8Array.from(atob('__B64__'), c => c.charCodeAt(0));
try {
  const obj = new FBXLoader().parse(bin.buffer, '');
  obj.updateMatrixWorld(true);
  const bb = new THREE.Box3().setFromObject(obj);
  const out = {bbox: [bb.min.toArray().map(v => +v.toFixed(2)), bb.max.toArray().map(v => +v.toFixed(2))],
               scale: obj.scale.toArray(), meshes: [], bones: [], anims: obj.animations.map(a => [a.name, +a.duration.toFixed(2)])};
  const MIN = a => a.reduce((m, v) => v < m ? v : m, Infinity), MAX = a => a.reduce((m, v) => v > m ? v : m, -Infinity);
  const P = []; obj.traverse(o => { if (o.isMesh) { const a = o.geometry.attributes.position; const v = new THREE.Vector3(); for (let i = 0; i < a.count; i++) { v.fromBufferAttribute(a, i).applyMatrix4(o.matrixWorld); P.push([v.x, v.y, v.z]); } } });
  const feet = P.filter(p => p[1] < 30), zs = feet.map(p => p[2]).sort((a, b) => a - b);
  const front = feet.filter(p => p[2] > 0).map(p => p[2]), hind = feet.filter(p => p[2] <= 0).map(p => p[2]);
  out.feet = {front: [MIN(front), MAX(front)].map(v => +v.toFixed(1)), hind: [MIN(hind), MAX(hind)].map(v => +v.toFixed(1))};
  const slab = (z0, z1) => { const q = P.filter(p => p[2] > z0 && p[2] < z1); return [MIN(q.map(p => p[1])).toFixed(0), MAX(q.map(p => p[1])).toFixed(0)]; };
  out.profile = [-400, -300, -200, -100, 0, 100, 200, 300, 400, 450, 500].map(z => [z, ...slab(z - 25, z + 25)]);
  const head = P.filter(p => p[2] > 300); out.headW = (MAX(head.map(p => p[0])) - MIN(head.map(p => p[0]))).toFixed(0);
  obj.traverse(o => { if (o.isMesh) out.meshes.push([o.name, o.isSkinnedMesh, o.geometry.attributes.position.count]);
                      if (o.isBone) out.bones.push(o.name); });
  document.getElementById('o').textContent = 'RESULT' + JSON.stringify(out);
} catch (e) { document.getElementById('o').textContent = 'RESULT' + JSON.stringify({error: String(e)}); }
</script></body></html>""".replace("__B64__", b64)
page = os.path.join(tempfile.gettempdir(), "fbx_info.html")
open(page, "w", encoding="utf-8").write(html)
dom = subprocess.run([CHROME, "--headless=new", "--virtual-time-budget=30000", "--dump-dom",
                      "file:///" + page.replace("\\", "/")], capture_output=True, text=True).stdout
os.remove(page)
res = dom.split("RESULT", 1)[1].split("</pre>")[0] if "RESULT" in dom else "no result"
res = res.replace("&quot;", '"')
try:
    d = json.loads(res)
    print("bbox:", d.get("bbox"), " root scale:", d.get("scale"))
    print("meshes:", d.get("meshes"))
    print("animations:", d.get("anims"))
    print(len(d.get("bones", [])), "bones");  print("feet", d.get("feet"), "headW", d.get("headW")); [print("  z,ymin,ymax", r) for r in d.get("profile", [])]
    if "error" in d: print("ERROR", d["error"])
except Exception:
    print(res[:2000])
