"""Storyboard for v6 (bowl outside on the porch): poses from tools/cat_fit_porch.py, new props + captions."""
p = r"F:\SmartCatFeeder\tools\storyboard.py"
s = open(p, encoding="utf-8").read()


def sub(a, b):
    global s
    assert s.count(a) == 1, a[:100]
    s = s.replace(a, b)


# python geo
sub('"rfidZ": cf.RFID_ZC}', '"ringR": (cf.COIL_R0 + cf.COIL_R1) / 2, "ringZ": cf.PORCH_Z1 - cf.PORCH_T + 1,\n'
    '       "exitY": cf.CH_EXIT_Z - 140, "exitZ": cf.CH_EXIT_Z, "platY": cf.PC_Y}')

# pose function = the one used by the collision search (pz + stretch)
a = s.index("function pose(x, y, z, P) {"); b = s.index("function bent(geo, P) {")
s = s[:a] + """function pose(x, y, z, P) {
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
""" + s[b:]
sub("const POSES = {stand: {crouch: 0, bend: 0}, peek: {crouch: 150, bend: 0.9}, eat: {crouch: 230, bend: 1.4}};",
    "const POSES = {stand: {crouch: 0, bend: 0, pz: 250, stretch: 0},\n"
    "               peek: {crouch: 200, bend: 1.1, pz: 250, stretch: 60},\n"
    "               eat: {crouch: 280, bend: 1.5, pz: 250, stretch: 100}};   // eat: zero contacts, nose in the kibble")

# props: falling kibble from the chute exit, RFID ring field
a = s.index("function falling() {"); b = s.index("function glowBlob(")
s = s[:a] + """function falling() {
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
""" + s[b:]
a = s.index("function rfidField() {"); b = s.index("function arrow(")
s = s[:a] + """function rfidField() {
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
""" + s[b:]
sub("const g = new THREE.Group(), L = 230;", "const g = new THREE.Group(), L = 420;")

# frames
a = s.index("const frames = ["); b = s.index("const C = new THREE.Vector3(")
s = s[:a] + """const frames = [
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
 {t: 'Cat leaves: bowl weighed + log', d: 'Leftovers weighed (3 g), so the cat ate 15 g. Session saved to flash and logged over Wi-Fi with an NTP timestamp; tomorrow\\'s amount is adjusted.',
  oled: ['Ate 15 g', 'saved  WiFi'], make: () => [cat('stand', -715, 0, true), kibble(5, -80, 20)],
  hi: {bowl_plate: 0xf3c64a}},
];

""" + s[b:]
sub("const C = new THREE.Vector3(0, -240, 215), HALF = 355;", "const C = new THREE.Vector3(0, -330, 215), HALF = 400;")
open(p, "w", encoding="utf-8").write(s)
print("patched")
