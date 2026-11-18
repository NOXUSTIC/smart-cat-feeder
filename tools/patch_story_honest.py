"""Storyboard: use the collision-free poses found by cat_fit.py and caption what really happens."""
p = r"F:\SmartCatFeeder\tools\storyboard.py"
s = open(p, encoding="utf-8").read()


def sub(a, b):
    global s
    assert s.count(a) == 1, a[:90]
    s = s.replace(a, b)


sub("const POSES = {stand: {crouch: 0, bend: 0}, peek: {crouch: 95, bend: 0.8}, eat: {crouch: 170, bend: 1.39}};",
    "// collision-free poses from tools/cat_fit.py (nothing passes through the panel, bowl or spout)\n"
    "const POSES = {stand: {crouch: 0, bend: 0}, peek: {crouch: 150, bend: 0.9}, eat: {crouch: 230, bend: 1.4}};")
sub("make: () => [cat('stand', -10, G), tofBeam(),", "make: () => [cat('stand', -95, G), tofBeam(),")
sub("make: () => [cat('peek', -10, G), rfidField()]", "make: () => [cat('peek', -85, G), rfidField()]")
sub("make: () => [cat('peek', -10, G), falling(),", "make: () => [cat('peek', -85, G), falling(),")
sub("make: () => [cat('eat', -10, G), kibble(24, 46, 26)]}", "make: () => [cat('eat', -85, G), kibble(24, 46, 26)]}")
sub("{t: 'Steps onto the platform: wake-up', d: 'The cat is in range of the VL53L0X (green beam), so the ESP32-S3 wakes up. The 10 kg cell starts weighing.',",
    "{t: 'Steps onto the platform: wake-up', d: 'VL53L0X sees the cat (green beam) and the ESP32-S3 wakes up. PROBLEM: with its head at the face plate, the hind paws of a 250 mm-shoulder cat hang ~80 mm off the 250 mm platform.',")
sub("{t: 'Head in: tag read + steady weight', d: 'The collar tag hangs in front of the RDM6300 antenna under the sill (purple field), so the cat is identified. The weight is stored once the reading is steady: 4.2 kg.',",
    "{t: 'Head lowered: tag read', d: 'The tag hangs near the RDM6300 antenna under the sill (purple field) and is read. The weight is NOT reliable here: the back feet are off the platform.',")
sub("{t: 'Portion is dispensed', d: 'The spout is at the back, well behind the head of the cat. Kibble lands on the high back side of the 15-degree tilted bowl and rolls down to the front, until the 1 kg cell reads the portion.',",
    "{t: 'Portion is dispensed', d: 'Auger runs; kibble lands on the high back of the 15-degree tilted bowl and rolls to the front, until the 1 kg cell reads the portion. This part works.',")
sub("{t: 'Cat eats', d: 'Food collects at the low front of the bowl, 3-6 cm behind the face. The head only goes in a little, through a 150 x 110 mm opening with room for the whiskers, and is well clear of the spout.',",
    "{t: 'PROBLEM: cat cannot reach the food', d: 'Closest collision-free pose: the nose stops ~30 mm in front of the panel. Head + neck are too big for the 150 x 110 opening with its sill 49 mm up. Needs a doorway-type opening (see notes).',")
sub("oled: ['MILO', 'eating...'],", "oled: ['MILO', 'waiting...'],")
sub("{t: 'Cat leaves: bowl weighed + log', d: 'Leftovers weighed (3 g), so the cat ate 15 g. The session is saved to flash and logged over Wi-Fi with an NTP timestamp. Tomorrow\\'s amount is adjusted.',",
    "{t: 'Cat leaves: bowl weighed + log', d: 'Bowl re-weighed, session saved to flash and logged over Wi-Fi with an NTP timestamp. In the current design the cat would leave with the portion uneaten.',")
sub("oled: ['Ate 15 g', 'saved  WiFi'],", "oled: ['Ate 0 g', 'saved  WiFi'],")
sub("make: () => [cat('peek', -85, G), falling(), kibble(6, GEO.outY - 12, 12), kibble(14, 46, 22)],",
    "make: () => [cat('peek', -85, G), falling(), kibble(6, GEO.outY - 12, 12), kibble(14, 46, 22)],")
sub("return [cat('stand', -545, 0, true), kibble(5, 42, 18)];", "return [cat('stand', -545, 0, true), kibble(24, 46, 26)];")
open(p, "w", encoding="utf-8").write(s)
print("patched")
