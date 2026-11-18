# Smart Cat Feeding Station

ESP32-S3 feeder that identifies each cat by its collar tag, weighs it, and serves a portion based on its weight.
Hardware: VL53L0X wake-up sensor, RDM6300 + EM4100 collar tag, 10 kg platform load cell + HX711, NEMA 17 + A4988
auger, 1 kg bowl load cell + HX711, SSD1306 OLED.
Feeding amounts are guidelines only, not veterinary advice.

## Three ways to build it

| Build | Files | Notes |
|---|---|---|
| 3D-printed | `output/stl/` | Bevelled design; needs a 256 mm bed for the platform (or cut the platform top from sheet) |
| Laser-cut 3 mm hardboard/MDF | `output/laser/` | Finger joints, kerf-compensated, 4 sheets of 600 x 400 mm |
| Hand-cut 3 mm hardboard | `output/hardboard/` | Dimensioned PDF cut sheets + 1:1 A4 templates, battens |
| Hopper in clear acrylic (laser) | `output/laser_hopper/` | 1 sheet of 900 x 600 or 4 of 600 x 400 |

All builds still 3D-print the auger, auger tube, motor cover and duct, bowl plate, spacers and the small blocks in
`output/hardboard/printed_extras/`.

## Key dimensions (current version, v7)

- Cabinet 200 x 200 x 265 mm, hopper on top (about 3 L), total height about 470 mm.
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
.venv\Scripts\python tools\hardboard.py
```

## Folders

- `cat_feeder.py`: parametric CadQuery model. Every dimension is a parameter.
- `components/`: vendor STEP models (NEMA 17, both load cells, GX16-5, VL53L0X, RDM6300) and the cat model used
  for the renders.
- `output/`: generated files. The clash check leaves one known 18.6 mm³ overlap: the auger's D-flat bore against
  the motor shaft, which is modelled round in the vendor STEP.
- `original/`: earlier versions. v1 is the original upload. v6_porch is the bowl-outside variant.
- `tools/`: renderers, the cat-pose search, laser/hardboard generators, and the one-off patch scripts used during
  the redesign.

## Before you build

- Check the board sizes (ESP32-S3 DevKitC-1, HX711, LM2596) against your actual boards.
- RFID: the RDM6300 reads only about 1.5-3 cm with a collar coin tag. Test your tag at the sill before gluing the
  antenna. It can't read implanted FDX-B microchips.
- Calibrate the 10 kg platform with a known weight at the front, middle and back of the platform.
