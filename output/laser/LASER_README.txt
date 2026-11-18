SMART CAT FEEDING STATION - LASER-CUT BODY + PLATFORM
======================================================
Material: 3 mm hardboard or MDF.  Sheets: 4 x 600x400 mm.  Kerf compensation: 0.15 mm (full kerf).
Re-run with your own kerf/bed:  python tools/laser.py --kerf 0.12 --sheet 900x600

Laser settings: RED = cut through.  BLUE = score/engrave at low power (labels + glue/board marks) - or skip it.
Files are in mm. Put the GOOD face up: panels are drawn as seen from outside (walls) / from above (floor, roof, shelf).
Do a test cut of one finger joint first; if it is loose lower the kerf value, if it will not go in raise it.

PARTS
  D front panel               200.0 x  265.0   qty 1
  B left side                 200.0 x  265.0   qty 1
  C right side                200.0 x  265.0   qty 1
  A floor                     200.0 x  197.0   qty 1
  E back panel                194.0 x  265.0   qty 1
  F roof                      200.0 x  200.0   qty 1
  R roof front locator         12.0 x   12.0   qty 2
  F2 roof locating plate      193.4 x  180.7   qty 1
  G partition                 200.0 x   38.0   qty 1
  H bay lid                   200.0 x   73.8   qty 1
  J bowl shelf                200.0 x  159.0   qty 1
  Q cleat layer                12.0 x   20.0   qty 18
  N cleat nut layer            12.0 x   20.0   qty 6
  K platform top              200.0 x  340.0   qty 1
  K1 long rib                 290.0 x   16.7   qty 2
  K2 cross rib                167.0 x   16.7   qty 2
  L platform base             200.0 x  340.0   qty 1
  S stop square                12.0 x   12.0   qty 24

STILL 3D-PRINTED: hopper, hopper_lid, auger_tube, auger_screw, motor_cover (+ duct), bowl_plate, bowl_spacer,
  platform_spacer (output/stl) and from output/hardboard/printed_extras: bowl_fixed_block, platform_fixed_block,
  tube_clip, rdm6300_end_cradle_x2.

HARDWARE: 6x M3x20 + 6 M3 nuts (back panel into cleats); M3 screws/nuts for motor, flange, covers, L-brackets;
  M2x6 (OLED, VL53L0X); M4x16 (bowl block), M4x20 (platform top - countersink by hand), M5x16 (platform block);
  M3x10 nylon standoffs; 2 steel L-brackets 20x20; 4 rubber feet >= 6 mm; wood glue (PVA).

ASSEMBLY
 1. Glue the cleat stacks: 3x Q + 1x N (nut layer furthest from the back panel); press an M3 nut into N.
    Glue 3 stacks into each side panel's back corner on the blue marks (Y 185-197).
 2. Dry-fit the box: floor A into the front D and sides B/C, slot in partition G, shelf J and lid H, then glue.
    (Fit the bowl fixed block + 1 kg cell on J and the boards/standoffs on A before closing if that is easier.)
 3. Back panel E: mount the NEMA 17, auger tube, motor cover + duct, then bolt E to the cleats (6x M3x20).
 4. Glue F2 under the roof F, and the two R squares on the blue marks at F's front corners (they locate the front).
    Screw the tube clip under F through the F2 window; set F on top; hopper neck through the slot.
 5. Platform: glue long ribs K1 + cross ribs K2 into the slots under the top K. Build the base L: printed fixed
    block, 10 kg cell, stop stacks (6x S each, 1 mm gap to the ribs), rubber feet. Spacer + top on the cell.
 6. L-brackets: platform base to the front panel. Seal all board with varnish.