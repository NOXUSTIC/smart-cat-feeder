# Smart Cat Feeding Station

ESP32-S3 feeder that identifies each cat by its collar tag, weighs it, and serves a portion based on its weight.
Hardware: VL53L0X wake-up sensor, RDM6300 + EM4100 collar tag, 10 kg platform load cell + HX711, NEMA 17 + A4988
auger, 1 kg bowl load cell + HX711, SSD1306 OLED.
Feeding amounts are guidelines only, not veterinary advice.

## Three ways to build it

| Build | Files | Notes |
|---|---|---|
| 3D-printed (v8, Bambu Lab P2S) | `output/stl/` | Every part fits 200 x 200 x 200 mm. Walls 2.5 mm max. See `output/print_check.txt` |
| Laser-cut 3 mm hardboard/MDF | `output/laser/` | Finger joints, kerf-compensated, 4 sheets of 600 x 400 mm |
| Hand-cut 3 mm hardboard | `output/hardboard/` | Dimensioned PDF cut sheets + 1:1 A4 templates, battens |
| Hopper in clear acrylic (laser, v8) | `output/laser_hopper/` | 1 sheet of 900 x 600 or 2 of 600 x 400 + printed `hopper_adapter` |
| Hopper in hand-cut 3 mm hardboard (v8) | `output/hardboard_hopper/` | Cut sheets + 1:1 A4 templates + printed `hopper_adapter`. Must be sealed food-safe |

The laser and hardboard **cabinet** folders (`output/laser/`, `output/hardboard/`) are still v7. Both sheet
**hoppers** are v8. They use the same 8-sided shape and 150 mm height as the printed hopper (geometry in
`tools/hopper_v8.py`) and fit the printed v8 roof through a small printed `hopper_adapter`. It sits in the roof
slot on the auger-tube riser and holds the sheet hopper's 3 mm neck. Each holds about 2.3 L.
All builds still 3D-print the auger, auger tube, motor cover and duct, bowl plate, spacers and the small blocks in
`output/hardboard/printed_extras/`.

## v8 print rules (Bambu Lab P2S)

- Every printed body fits a 200 x 200 x 200 mm box. `cat_feeder.py` measures each STL and writes
  `output/print_check.txt`. The cat window (150 x 175) is unchanged.
- Walls and plates are 2.5 mm max. The platform and bowl shelf are a 2.5 mm skin with 2.5 mm ribs.
- M3 clearance holes are 3.0 mm (`M3_HOLE`). Holes that an M3 screw threads into are 2.6 mm pilots
  (`M3_PILOT`). The OLED keeps M2 pilots because its board has M2 holes.
- Split parts:
  - Cabinet at Z 130 (`cabinet_lower`, `cabinet_upper`): 6 side and 2 back bosses, M3 x 16 from above, and an
    alignment sleeve.
  - Front panel at Z 150: the lower half also screws into the upper cabinet, so it bridges the cabinet joint.
  - Platform top and base in two halves each, joined by flanges with 4x M3 + nut.
  - The hopper neck is now a riser on the auger tube, so the hopper is one part,
    152.5 mm tall (about 2.8 L, funnel front wall 41 degrees).
  - The motor-wire duct is its own part (`cable_duct`).
- RFID: the antenna sits in a frame on the panel's inner face and is held by `rfid_antenna_clamp` (2x M3).
  The RDM6300 reader goes in `rfid_reader_tray`, screwed to two bay-floor bosses (2x M3). Two clips
  (`rfid_reader_clips`, 2x M3 x 8) hold the board's corners.
- Space for new parts: vertical M3 rails (pilots every 10 mm) on both inner side walls at Y 135/175, Z 64-240,
  in the space beside the auger. `expansion_plate` (10 mm M3 grid) screws to a rail pair. A 0.4 mm knock-out
  for a second GX16 socket is on the left wall of the electronics bay.
- Print orientation: the cabinet halves upright, the hopper upside down, the platform tops upside down
  (ribs up), the panels face down. The auger tube stands on its flange and needs supports under the
  spout and riser.

## Key dimensions (v7, unchanged in v8)

- Cabinet 200 x 200 x 265 mm (printed in two halves), hopper on top (about 2.8 L), total height about 430 mm.
- Cat window 150 x 175 mm, 60-235 mm above the floor (sill 19 mm above the platform).
  Checked with a real cat model (`tools/cat_fit.py`): head and neck clear every edge by 9.8 mm or more, and the
  nose reaches the food.
- Bowl inside the cabinet on the 1 kg cell, tilted 15 degrees toward the cat. Auger spout at the back of the bowl.
- Platform 200 x 340 mm on the 10 kg cell. The eating cat keeps all four paws on it.
- Electronics bay at the back under the bowl shelf. 12 V jack, rocker switch, USB-C and vents on the back.
  The motor wires run in a duct in the motor cover.

## Regenerating

```
python -m venv .venv && .venv\Scripts\pip install cadquery trimesh matplotlib numpy ezdxf shapely rectpack
.venv\Scripts\python cat_feeder.py          # STL + STEP assembly + clash report
.venv\Scripts\python tools\render.py        # 6-view preview (headless Chrome)
.venv\Scripts\python tools\storyboard.py    # feeding-process storyboard with the cat
.venv\Scripts\python tools\hero.py          # angled hero image
.venv\Scripts\python tools\laser.py --kerf 0.15 --sheet 600x400
.venv\Scripts\python tools\laser_hopper.py --kerf 0.12 --sheet 900x600
.venv\Scripts\python tools\hardboard_hopper.py
.venv\Scripts\python tools\hardboard.py
```

## Folders

- `cat_feeder.py`: parametric CadQuery model. Every dimension is a parameter.
- `components/`: vendor STEP models (NEMA 17, both load cells, GX16-5, VL53L0X, RDM6300) and the cat model used
  for the renders.
- `output/`: generated files. The clash check leaves one known 18.6 mm³ overlap: the auger's D-flat bore against
  the motor shaft, which is modelled round in the vendor STEP.
- `original/`: earlier versions. v1 is the original upload, v7 is the last single-piece-cabinet version. v6_porch is the bowl-outside variant.
- `tools/`: renderers, the cat-pose search, laser/hardboard generators, and the one-off patch scripts used during
  the redesign.

## Before you build

- Check the board sizes (ESP32-S3 DevKitC-1, HX711, LM2596) against your actual boards.
- RFID: the RDM6300 reads only about 1.5-3 cm with a collar coin tag. Test your tag at the sill before gluing the
  antenna. It can't read implanted FDX-B microchips.
- Calibrate the 10 kg platform with a known weight at the front, middle and back of the platform.
