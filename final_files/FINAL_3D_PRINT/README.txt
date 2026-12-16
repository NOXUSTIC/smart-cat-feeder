SMART CAT FEEDER - FINAL 3D PRINT SET (everything printed, no laser cutting)
==========================================================================

Food-box version (no hopper), distance sensor centred. Every part fits a 200 x 200 x 200 mm bed,
and each STL is already turned the way it should lie on the bed. Print each file once.

TO PRINT (16 files, in this folder)
  Cabinet      roof (upside down; if you already printed it, see already_printed/roof.3mf)
  Front        front_panel_lower, front_panel_upper (outer face down)
  Electronics  electronics_lid
  Food path    motor_cover, cable_duct
  Platform     platform_base_far, platform_base_near, platform_top_far, platform_top_near (walking face
               down, ribs up), platform_spacer
  Bowl         bowl_shelf, bowl_spacer, bowl_plate
  NFC          nfc_holder, nfc_clips (one file, 2 clips)

already_printed/   cabinet_lower, cabinet_upper, auger_tube, auger_screw (done; their M3 clearance holes are
                   3.0 mm - see SCREW HOLES below), roof.3mf (Bambu Studio project of the roof)
optional/expansion_plate.stl        only if you add parts to the side rails later
PART_NOTES.txt     what each part is, sizes, food box, PCB mounting

Settings: PLA, 0.2 mm layers, 3 walls, 15-20 % gyroid infill.
4 walls and 25 % infill for auger_tube, auger_screw and all four platform parts (screws must grip).
If a part looks unstable on the bed (cable_duct is tall and thin), use Bambu Studio's Auto-orient.

JOINTS
  Cabinet halves: 8x M3 x 16 from inside the upper half (see docs/images/cabinet_joint.png).
  Front panel halves: each half screws to the cabinet on its own (M3 x 10); no joint between them.
  Platform top halves and base halves: flanges under the seam, 4x M3 x 10 + nut each.
  Food box: 4x M3 x 10 + washers + nuts through the box floor and the roof (box is PP: don't glue).

SCREW HOLES (updated 2026-12-16)
  M3 clearance holes are now 3.4 mm in every file in this folder (were 3.0 mm, too tight once printed).
  M3 holes a screw threads into stay 2.6 mm - don't drill those.
  Parts in already_printed/ still have 3.0 mm clearance holes: open them with a 3.2-3.5 mm drill by hand.
