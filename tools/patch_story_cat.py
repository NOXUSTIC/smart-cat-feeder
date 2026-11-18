"""Swap the cartoon cat in storyboard.py for the real cat FBX (components/cat), posed by mesh bending."""
p = r"F:\SmartCatFeeder\tools\storyboard.py"
s = open(p, encoding="utf-8").read()


def sub(a, b):
    global s
    assert s.count(a) == 1, a[:90]
    s = s.replace(a, b)


a = s.index("// ---------------------------------------------------------------- cat")
b = s.index("// ---------------------------------------------------------------- props")
s = s[:a] + r"""// ---------------------------------------------------------------- cat (components/cat/cat.fbx)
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
  const y0 = y;
  const d = P.crouch * ss(-250, 150, z), YL = 270;
  y = y < YL ? y * (YL - d) / YL : y - d;
  if (P.bend) {
    const py = 560 - P.crouch, pz = 250;
    const a = P.bend * ss(200, 340, z) * ss(300, 400, y0);
    const dy = y - py, dz = z - pz;
    y = py + dy * Math.cos(a) - dz * Math.sin(a);
    z = pz + dy * Math.sin(a) + dz * Math.cos(a);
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
const POSES = {stand: {crouch: 0, bend: 0}, peek: {crouch: 95, bend: 0.8}, eat: {crouch: 170, bend: 1.39}};
function cat(name, toesY, Z0, turn) {
  const P = POSES[name], g = new THREE.Group();
  g.add(new THREE.Mesh(bent(CATGEO, P), CATMAT));
  g.add(new THREE.Mesh(bent(COLLAR_GEO, P), COLLAR));
  g.add(new THREE.Mesh(bent(TAG_GEO, P), TAGM));
  g.position.set(0, toesY - PAW_FRONT * CS, Z0);
  if (turn) { g.rotation.z = Math.PI; g.position.y = toesY + PAW_FRONT * CS; }
  scene.add(g); return g;
}

""" + s[b:]

sub('<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js"}}</script>',
    '<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js",\n'
    '"three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script>')
sub("import * as THREE from 'three';\nconst DATA", "import * as THREE from 'three';\nimport {FBXLoader} from 'three/addons/loaders/FBXLoader.js';\nconst DATA")

# frames: real-cat poses; frame 2 is now standing (the mesh can't sit)
sub("make: () => [cat('walk', -290, 0)]}", "make: () => [cat('stand', -268, 0)]}")
sub("{t: 'Sits on the platform: wake-up', d: 'The cat is in range of the VL53L0X (green beam), so the ESP32-S3 wakes up. The 10 kg cell starts weighing.',",
    "{t: 'Steps onto the platform: wake-up', d: 'The cat is in range of the VL53L0X (green beam), so the ESP32-S3 wakes up. The 10 kg cell starts weighing.',")
sub("make: () => [cat('sit', -40, G), tofBeam(), arrow([150, -110, G + 120], [150, -110, G + 10], 0x34c27a)],",
    "make: () => [cat('stand', -10, G), tofBeam(), arrow([150, -110, G + 120], [150, -110, G + 10], 0x34c27a)],")
sub("make: () => [cat('peek', -58, G), rfidField()]", "make: () => [cat('peek', -10, G), rfidField()]")
sub("make: () => [cat('peek', -58, G), falling(),", "make: () => [cat('peek', -10, G), falling(),")
sub("make: () => [cat('eat', -58, G), kibble(24, 46, 26)]}", "make: () => [cat('eat', -10, G), kibble(24, 46, 26)]}")
sub("const c = cat('walk', -540, 0); c.rotation.z = Math.PI; return [c, kibble(5, 42, 18)];",
    "return [cat('stand', -545, 0, true), kibble(5, 42, 18)];")
sub("All four paws are on the 250 mm platform, so the steady weight is right: 4.2 kg.",
    "The weight is stored once the reading is steady: 4.2 kg.")
sub("const C = new THREE.Vector3(0, -195, 215), HALF = 320;", "const C = new THREE.Vector3(0, -240, 215), HALF = 355;")

# python side: embed the cat + texture
sub('geo = {"G": G,', '''CAT_DIR = os.path.join(HERE, "components", "cat")
CAT_B64 = base64.b64encode(open(os.path.join(CAT_DIR, "cat.fbx"), "rb").read()).decode()
TEX_B64 = base64.b64encode(open(os.path.join(CAT_DIR, "Cat_diffuse.jpeg"), "rb").read()).decode()
CAT_SCALE = 250.0 / 632.0          # model back height 632 units -> 250 mm shoulder
geo = {"G": G,''')
sub('f.write(html.replace("__DATA__", json.dumps(data)).replace("__GEO__", json.dumps(geo)))',
    'f.write(html.replace("__DATA__", json.dumps(data)).replace("__GEO__", json.dumps(geo))\n'
    '            .replace("__CAT__", CAT_B64).replace("__TEX__", TEX_B64).replace("__CATSCALE__", repr(CAT_SCALE)))')
open(p, "w", encoding="utf-8").write(s)
print("patched")
