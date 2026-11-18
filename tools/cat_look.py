"""Quick look at the cat FBX (front / side / top) -> output/_cat_look.png"""
import base64, os, subprocess, sys

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
fbx, tex, out = sys.argv[1], sys.argv[2], sys.argv[3]
b64 = base64.b64encode(open(fbx, "rb").read()).decode()
t64 = base64.b64encode(open(tex, "rb").read()).decode()
html = """<!doctype html><html><body style="margin:0;background:#eee">
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js",
"three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three';
import {FBXLoader} from 'three/addons/loaders/FBXLoader.js';
const bin = Uint8Array.from(atob('__B64__'), c => c.charCodeAt(0));
const obj = new FBXLoader().parse(bin.buffer, '');
const tex = new THREE.TextureLoader().load('data:image/jpeg;base64,__T64__', () => go());
function go() {
  tex.colorSpace = THREE.SRGBColorSpace;
  obj.traverse(o => { if (o.isMesh) o.material = new THREE.MeshStandardMaterial({map: tex, roughness: .9}); });
  const W = 1500, H = 500, r = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true});
  r.setSize(W, H); r.setScissorTest(true); document.body.appendChild(r.domElement);
  const s = new THREE.Scene(); s.add(obj); s.add(new THREE.HemisphereLight(0xffffff, 0x777777, 2.2));
  const d = new THREE.DirectionalLight(0xffffff, 1.5); d.position.set(500, 800, 600); s.add(d);
  const views = [[0, 300, 1500], [1500, 300, 0], [0, 1500, 1]];   // +Z, +X, top
  views.forEach((p, i) => {
    const cam = new THREE.OrthographicCamera(-800, 800, 800, -800, 1, 6000);
    cam.position.set(...p); cam.lookAt(0, 400, -200);
    r.setViewport(i * 500, 0, 500, 500); r.setScissor(i * 500, 0, 500, 500); r.setClearColor(0xeeeeee); r.render(s, cam);
  });
  document.title = 'done';
}
</script></body></html>""".replace("__B64__", b64).replace("__T64__", t64)
page = out + ".html"
open(page, "w", encoding="utf-8").write(html)
subprocess.run([CHROME, "--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                "--hide-scrollbars", "--window-size=1500,500", "--virtual-time-budget=60000",
                f"--screenshot={out}", "file:///" + page.replace("\\", "/")],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.remove(page)
print("wrote", out)
