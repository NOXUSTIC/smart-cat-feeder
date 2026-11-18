"""Storyboard for v7 (bowl inside, tall 150 x 175 window, 340 mm platform)."""
p = r"F:\SmartCatFeeder\tools\storyboard.py"
s = open(p, encoding="utf-8").read()


def sub(a, b):
    global s
    assert s.count(a) == 1, a[:100]
    s = s.replace(a, b)


sub('"ringR": (cf.COIL_R0 + cf.COIL_R1) / 2, "ringZ": cf.PORCH_Z1 - cf.PORCH_T + 1,\n'
    '       "exitY": cf.CH_EXIT_Z - 140, "exitZ": cf.CH_EXIT_Z, "platY": cf.PC_Y}',
    '"rfidZ": cf.RFID_ZC, "platY": cf.PC_Y}')
sub("""               peek: {crouch: 200, bend: 1.1, pz: 250, stretch: 60},
               eat: {crouch: 280, bend: 1.5, pz: 250, stretch: 100}};   // eat: zero contacts, nose in the kibble""",
    """               peek: {crouch: 230, bend: 1.0, pz: 250, stretch: 30},
               eat: {crouch: 230, bend: 1.2, pz: 250, stretch: 100}};   // eat: zero contacts (cat_fit.py), nose in the kibble""")

a = s.index("function falling() {"); b = s.index("function glowBlob(")
s = s[:a] + """function falling() {
  const g = new THREE.Group();
  const z0 = floorZ(GEO.outY) + 10, z1 = GEO.spoutZ + 30;
  for (let i = 0; i < 12; i++) {
    const m = new THREE.Mesh(KG, KIB);
    m.position.set((rnd() - .5) * 18, GEO.outY + (rnd() - .5) * 16, z0 + (z1 - z0) * i / 11);
    g.add(m);
  }
  scene.add(g); return g;
}
""" + s[b:]
a = s.index("function rfidField() {"); b = s.index("function arrow(")
s = s[:a] + """function rfidField() {
  const g = new THREE.Group();
  for (const [k, op] of [[1, .35], [1.6, .2], [2.3, .1]]) {
    const m = new THREE.Mesh(SPH, new THREE.MeshBasicMaterial({color: 0x8b5cf6, transparent: true, opacity: op, depthWrite: false}));
    m.position.set(0, 0, GEO.rfidZ); m.scale.set(30 * k, 18 * k, 22 * k); g.add(m);
  }
  scene.add(g); return g;
}
""" + s[b:]
sub("const g = new THREE.Group(), L = 420;", "const g = new THREE.Group(), L = 300;")

a = s.index("const frames = ["); b = s.index("const C = new THREE.Vector3(")
s = s[:a] + """const frames = [
 {t: 'Cat walks up', d: 'System asleep. The VL53L0X time-of-flight sensor above the window watches the area in front of the feeder.',
  oled: ['  zzz', 'sleeping'], make: () => [cat('stand', -360, 0)]},
 {t: 'Steps onto the platform: wake-up', d: 'VL53L0X sees the cat (green beam), the ESP32-S3 wakes up and the 10 kg cell starts weighing.',
  oled: ['Hello!', 'weighing...'], make: () => [cat('stand', -95, G), tofBeam(), arrow([150, GEO.platY, G + 120], [150, GEO.platY, G + 10], 0x34c27a)],
  hi: {platform_top: 0x34c27a}},
 {t: 'Head at the window: tag read + steady weight', d: 'The collar tag hangs in front of the RDM6300 antenna just under the sill (purple). All four paws are on the 340 mm platform, so the steady weight is valid: 4.2 kg.',
  oled: ['MILO', '4.20 kg  OK'], make: () => [cat('peek', -85, G), rfidField()], hi: {platform_top: 0x34c27a}},
 {t: 'Portion is dispensed', d: 'Kibble drops from the spout onto the high back side of the 15-degree tilted bowl and rolls to the front, until the 1 kg cell reads the portion.',
  oled: ['Serving', '18 g  [####  ]'], make: () => [cat('peek', -85, G), falling(), kibble(6, GEO.outY - 12, 12), kibble(14, 46, 22)],
  hi: {auger_screw: 0x3b82f6, bowl_plate: 0xf3c64a}},
 {t: 'Cat eats through the 150 x 175 window', d: 'Window z 60-235 mm (sill 19 mm above the platform). Checked pose: head and neck clear every edge by 9.8 mm or more, nose in the kibble 25 mm behind the face.',
  oled: ['MILO', 'eating...'], make: () => [cat('eat', -85, G), kibble(24, 46, 26)]},
 {t: 'Cat leaves: bowl weighed + log', d: 'Leftovers weighed (3 g), so the cat ate 15 g. Session saved to flash and logged over Wi-Fi with an NTP timestamp; tomorrow\\'s amount is adjusted.',
  oled: ['Ate 15 g', 'saved  WiFi'], make: () => [cat('stand', -620, 0, true), kibble(5, 42, 18)],
  hi: {bowl_plate: 0xf3c64a}},
];

""" + s[b:]
sub("const C = new THREE.Vector3(0, -300, 215), HALF = 400;", "const C = new THREE.Vector3(0, -260, 225), HALF = 380;")
open(p, "w", encoding="utf-8").write(s)
print("patched")
