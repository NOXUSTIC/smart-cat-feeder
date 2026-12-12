SMART CAT FEEDER - FILES TO PRINT (Bambu Lab P2S, PLA)
=======================================================

25 STL files. Print each file once; the two "clips" files already hold both clips.
Every part fits 200 x 200 x 200 mm. Sizes are in mm (X x Y x Z as modelled).
Filament: about 2 kg of PLA in total (estimate - slice for the exact figure).

Suggested settings: 0.2 mm layers, 3 walls, 15-20 % gyroid infill.
Use 4 walls and 25 % infill for the auger, auger tube and platform parts.

CABINET
  cabinet_lower.stl          200 x 198 x 135   print upright
  cabinet_upper.stl          200 x 198 x 135   print upright
  front_panel_lower.stl      171 x 3 x 150     print face down
  front_panel_upper.stl      171 x 4 x 115     print face down
  roof.stl                   200 x 200 x 82
  electronics_lid.stl        195 x 137 x 7

FOOD PATH
  hopper.stl                 200 x 200 x 153   print upside down
  hopper_lid.stl             200 x 200 x 16
  auger_tube.stl             64 x 98 x 99      stand it on its flange, supports under the spout and riser
  auger_screw.stl            39 x 92 x 39
  motor_cover.stl            100 x 52 x 70
  cable_duct.stl             42 x 12 x 147

PLATFORM (cat scale, 10 kg cell)
  platform_base_far.stl      200 x 153 x 32
  platform_base_near.stl     200 x 195 x 32
  platform_top_far.stl       200 x 195 x 23    print upside down (ribs up)
  platform_top_near.stl      200 x 145 x 23    print upside down (ribs up)
  platform_spacer.stl        31 x 20 x 11
    The 4 corner posts of the base are stops: each takes an M3 x 12 socket cap screw (adjustable gap,
    see laser_files/flat_parts_MDF/README.txt). Print the posts solid (4 walls) so the screw bites.

BOWL (bowl scale, 1 kg cell)
  bowl_shelf.stl             192 x 159 x 12    flat side down, ribs up
  bowl_spacer.stl            31 x 20 x 6
  bowl_plate.stl             150 x 150 x 39

ELECTRONICS MOUNTS
  nfc_holder.stl             57 x 46 x 5       PN532 holder, under the bowl shelf
  nfc_clips.stl              2 clips           M3 x 12
  esp32_tray.stl             44 x 58 x 22      ESP32 DevKit V1 tray in the bay
  esp32_clips.stl            2 clips           M3 x 8

OPTIONAL
  expansion_plate.stl        54 x 80 x 3       10 mm M3 grid for extra parts on the side rails

IF YOU LASER-CUT THE FLAT PARTS (laser_files/flat_parts_MDF), DON'T PRINT THESE 6:
  front_panel_lower, front_panel_upper, electronics_lid, bowl_shelf, platform_top_far, platform_top_near
IF YOU LASER-CUT THE HOPPER (laser_files), DON'T PRINT hopper.stl or hopper_lid.stl - print hopper_adapter.stl
(in laser_files) instead.

The Arduino Mega needs no printed part: its standoffs are built into cabinet_lower.
These are copies of output/stl. If the model changes (python cat_feeder.py), copy them again.
